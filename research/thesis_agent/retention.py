"""Read-only semantic change detector. Never uses references, IDs or model names."""

from hashlib import sha256

from research.thesis_agent.requirements import check_requirement

_PROJECTIONS = (
    "attribute_order",
    "next_state_options",
    "named_behavior_elements",
    "named_container",
    "direct_member",
    "specialization_link",
    "explicit_typing",
    "endpoint_multiplicity",
    "interface_ends",
    "requirement_satisfaction",
    "connection_endpoints",
    "port_conjugation",
    "feature_direction",
    "asserted_constraint",
    "constraint_inequality",
)


def inspect_clauses(requirement, state, *, include_text=False):
    """Track only the supported projection of each clause, preserving unknowns."""
    out = {}
    for i, row in enumerate(check_requirement(requirement, state.source, state)):
        ob_tag = row.get("obligation")
        raw_key = f"{i}|{row['clause']}|{ob_tag}" if ob_tag else f"{i}|{row['clause']}"
        key = sha256(raw_key.encode()).hexdigest()
        checks = {v["check"]: v for v in row["checks"]}
        projection = "unsupported"
        status = "unverifiable"
        if "direct_attribute" in checks:
            projection = "direct_typed_declaration"
            owner = checks["direct_attribute"]
            if owner["status"] == "missing" and owner.get("expected_name") and owner["evidence"]:
                status = "missing"
            elif all(checks.get(k, {}).get("status") == "covered" and checks[k]["evidence"]
                     for k in ("direct_attribute", "scalar_type")):
                status = "covered"
        for name in _PROJECTIONS:
            if name not in checks:
                continue
            projection = name
            c = checks[name]
            if c["status"] == "covered" and c["evidence"]:
                status = "covered"
            if c["status"] == "missing" and (
                c.get("counterexample")
                or c.get("missing")
                or (c.get("reason") and c["evidence"])
            ):
                status = "missing"
        out[key] = {"projection": projection, "status": status, "checks": row["checks"]}
        if include_text:
            out[key]["clause"] = row["clause"]
            out[key]["target"] = ob_tag
    return out


def compare_evidence(requirement, before, after):
    old = inspect_clauses(requirement, before)
    new = inspect_clauses(requirement, after)
    return compare_projections(old, new)


def compare_projections(old, new):
    if old.keys() != new.keys():
        raise ValueError("Unstable clause decomposition")
    changes = {"loss": [], "gain": [], "at_risk": [], "unknown_after": [], "preserved": []}
    for key, item in old.items():
        a, b = item["status"], new[key]["status"]
        if new[key]["projection"] != item["projection"] and a != "unverifiable":
            b = "unverifiable"
        if b == "unverifiable":
            changes["unknown_after"].append(key)
        label = {("covered", "missing"): "loss", ("missing", "covered"): "gain",
                 ("covered", "unverifiable"): "at_risk", ("covered", "covered"): "preserved"}.get((a, b))
        if label:
            changes[label].append(key)
    return dict(changes, before=old, after=new)


def named_anchors(requirement, state):
    """Unique explicit names are inspection leads, never proof of requirement coverage."""
    import re
    from collections import defaultdict

    words = set(re.findall(r"\b[A-Za-z_]\w*\b", requirement))
    graph = state.semantic_model if state.valid else state.partial_model
    index = defaultdict(list)
    for e in (graph or {}).get("entities", []):
        name = e.get("name")
        if name in words and e.get("qualified_name") and e.get("location") and e.get("kind"):
            index[name].append((e["kind"], e["qualified_name"]))
    return {k: sorted(v) for k, v in sorted(index.items())}


def anchor_change(requirement, before, after):
    old, new = named_anchors(requirement, before), named_anchors(requirement, after)
    return {
        "before_complete": before.valid,
        "after_complete": after.valid,
        "changed": {
            k: {"before": v, "after": new.get(k, [])}
            for k, v in old.items()
            if new.get(k) != v
        },
    }


def evidence_tier(requirement, obligation):
    quote = " ".join((obligation.get("requirement_sentence") or "").split())
    if not quote:
        return "rule_only"
    if quote in " ".join(requirement.split()):
        return "verbatim_span"
    return "unmatched_span"
