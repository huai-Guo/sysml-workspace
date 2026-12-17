"""Pilot-guided repair of redundant fixed values and incomplete end bindings.

Keep the base value and the redefining declaration. For a reference to an
independently fixed local feature, retain the link as an explicit binding.
For connector ends, preserve each authored equation and check the resulting
role-to-feature references separately from the ordered connector relation.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from hashlib import sha256

from research.thesis_agent.dependencies import (
    _LITERAL,
    _NAME,
    Unresolved,
    _Index,
    _one,
    compare_limits,
    trace_limits,
)
from research.thesis_agent.fidelity_graph import COVERAGE, changes, project

CODE = "validateFeatureValueOverriding"
CONNECTOR = "validateConnectorRelatedFeatures"
OPERATION = "normalize_explicit_bindings"
_LINKS = {"ConnectionUsage", "AllocationUsage", "InterfaceUsage"}


def _target(index, child, owner):
    explicit = index.edges[child["id"], "Redefinition"]
    if explicit:
        return index.entities.get(_one(explicit, "multiple_redefinitions"), {})
    # Require both positional and name agreement for implicit argument lists.
    if (
        child["kind"] != "ReferenceUsage"
        or child.get("direction") != "in"
        or owner["kind"] not in {"ConstraintUsage", "AssertConstraintUsage"}
    ):
        raise Unresolved("no_redefinition")
    target = _one(index.edges[owner["id"], "FeatureTyping"], "no_single_type")
    if (
        index.entities.get(target, {}).get("kind") != "ConstraintDefinition"
        or index.edges[target, "Subclassification"]
    ):
        raise Unresolved("unsupported_type")

    def params(key):
        return [
            e
            for e in index.children[key]
            if e["kind"] in {"AttributeUsage", "ReferenceUsage"}
        ]

    actual, formal = params(owner["id"]), params(target)

    def roles(group):
        return [(e.get("name"), e.get("direction")) for e in group]

    if roles(actual) != roles(formal) or child not in actual:
        raise Unresolved("positional_mismatch")
    return formal[actual.index(child)]


def _literal(index, entity):
    value = index.value(entity)
    if not value:
        raise Unresolved("no_fixed_value")
    text = "".join(value)
    if not (
        re.fullmatch(_LITERAL, text)
        or text in ("true", "false")
        or (len(value) == 1 and text.startswith('"') and text.endswith('"'))
    ):
        raise Unresolved("non_literal")
    # Do not equate two unit spellings if a local feature could shadow the unit.
    if "[" in value:
        unit = text.split("[", 1)[1][:-1]
        if "::" not in unit and any(
            e.get("name") == unit for e in index.entities.values()
        ):
            raise Unresolved("shadowed_unit")
    return value


def _plan_one(idx, child, d):
    owner = idx.entities[child["owner_id"]]
    name = idx.qname(child)
    idx.qname(owner)
    target = _target(idx, child, owner)
    base = idx.qname(target)
    value = _literal(idx, target)
    start = d["offset"]
    end = start + d["length"]
    raw = idx.encoded[2 * start : 2 * end].decode("utf-16-le")
    if not raw.startswith("=") or "/*" in raw or "//" in raw:
        raise Unresolved("unsafe_value_span")
    loc = child["location"]
    stop = loc["offset"] + loc["length"]
    if idx.encoded[2 * end : 2 * stop].decode("utf-16-le").strip() != ";":
        raise Unresolved("not_simple_declaration")
    plan = {
        "name": name,
        "base": base,
        "line": d["line"],
        "start": start,
        "end": end,
        "value": value,
    }
    actual = idx.value(child)
    if not actual:
        raise Unresolved("no_child_value")
    if actual == value:
        return plan
    # A reference can only be relocated if it resolves to an immediate, fixed
    # sibling of the typed usage. Never relax the parent's '=' to 'default'.
    ref = raw[1:].strip()
    outer = idx.entities[owner["owner_id"]]
    scope = idx.qname(outer)
    # For an unnamed redefinition Pilot provides the inherited name in
    # qualified_name but leaves name null. Require the recorded parent role.
    role = child.get("name") or target.get("name")
    if (
        owner["kind"] not in {"ConstraintUsage", "AssertConstraintUsage"}
        or not re.fullmatch(rf"{_NAME}(?:::{_NAME})*", ref)
        or not re.fullmatch(_NAME, owner.get("name") or "")
        or not re.fullmatch(_NAME, role or "")
        or name != idx.qname(owner) + "::" + role
    ):
        raise Unresolved("unsupported_reference")
    if "::" not in ref and any(e.get("name") == ref for e in idx.children[owner["id"]]):
        raise Unresolved("shadowed_reference")
    supplier = idx.entities[idx.lookup(outer, ref)]
    if _literal(idx, supplier) != value:
        raise Unresolved("different_literal")
    anchor = owner["location"]["offset"] + owner["location"]["length"]
    if idx.encoded[2 * (anchor - 1) : 2 * anchor].decode("utf-16-le") != "}":
        raise Unresolved("no_binding_slot")
    plan.update(
        anchor=anchor,
        scope=scope,
        instance=idx.qname(owner),
        supplier=idx.qname(supplier),
        statement=f"bind {owner['name']}.{role} = {supplier['name']};",
    )
    return plan


def _path(index, scope, raw):
    """Require a unique direct declaration at each path segment."""
    path = []
    parts = raw.split(".")
    for i, part in enumerate(parts):
        feature = _one(
            [e for e in index.children[scope] if e.get("name") == part],
            "unknown_endpoint",
        )
        if not feature["kind"].endswith("Usage"):
            raise Unresolved("not_a_feature")
        path.append(index.qname(feature))
        if i + 1 < len(parts):
            scope = _one(
                index.edges[feature["id"], "FeatureTyping"], "ambiguous_path_type"
            )
            if not scope:
                raise Unresolved("external_path")
    return tuple(path)


def _connector_plan(index, d):
    """Only materialize all ends together. Never infer missing participants."""
    link = _one(
        [
            e
            for e in index.entities.values()
            if e["kind"] in _LINKS
            and (e.get("location") or {}).get("offset") == d["offset"]
        ],
        "unknown_connector",
    )
    scope = index.qname(index.entities[link["owner_id"]])
    name = index.qname(link)
    children = index.children[link["id"]]
    ends = [
        e
        for e in children
        if e["kind"] == "ReferenceUsage" and index.tokens(e)[:1] == ["end"]
    ]
    if len(ends) < 2:
        raise Unresolved("missing_ends")
    types = index.edges[link["id"], "FeatureTyping"]
    if types:
        target = _one(types, "ambiguous_type")
        formal = [e for e in index.children[target] if index.tokens(e)[:1] == ["end"]]
        roles = [e.get("name") for e in formal]
        names = [index.qname(e).split("::")[-1] for e in ends]
        if roles != names or len(set(roles)) != len(roles):
            raise Unresolved("role_mismatch")
        for e, f in zip(ends, formal, strict=True):
            if index.edges[e["id"], "Redefinition"] not in ([], [f["id"]]):
                raise Unresolved("conflicting_role")
    plans = []
    for e in ends:
        role = index.qname(e)
        loc = e["location"]
        start = loc["offset"]
        text = index.encoded[2 * start : 2 * (start + loc["length"])].decode(
            "utf-16-le"
        )
        match = re.fullmatch(
            rf"end\s+([^=;{{}}]+?)\s*=\s*({_NAME}(?:\.{_NAME})*)\s*;", text
        )
        if not match or any(
            tag in text for tag in ("//", "/*", "::>", "default", ":=", "'")
        ):
            raise Unresolved("unsupported_end")
        raw = match[2]
        if any(
            (c.get("qualified_name") or "").split("::")[-1] == raw.split(".")[0]
            for c in children
        ):
            raise Unresolved("shadowed_endpoint")
        path = _path(index, link["owner_id"], raw)
        offset = start + len(text[: text.index("=")].encode("utf-16-le")) // 2
        plans.append({"role": role, "path": path, "target": raw, "offset": offset})
    if len({p["path"] for p in plans}) != len(plans):
        raise Unresolved("repeated_participant")
    return {
        "family": link["kind"],
        "name": name,
        "scope": scope,
        "line": d["line"],
        "ends": plans,
    }


def propose(snap):
    graph = snap.partial_model
    if (
        snap.valid
        or snap.truncated
        or not snap.extracted_ok
        or snap.syntax_errors
        or sha256(snap.source.encode()).hexdigest() != snap.source_sha256
        or not graph
        or graph.get("coverage") != COVERAGE
    ):
        return None
    errors = [
        d
        for d in snap.diagnostics
        if d.get("severity") == "error" and d.get("code") in (CODE, CONNECTOR)
    ]
    if not errors:
        return None
    index = _Index(graph, snap.source)
    declarations = []
    for e in index.entities.values():
        loc = e.get("location") or {}
        if e["kind"] in {"AttributeUsage", "ReferenceUsage"} and "offset" in loc:
            declarations.append((loc["offset"], loc["offset"] + loc["length"], e))
    plans = {}
    for d in errors:
        off, n = d.get("offset"), d.get("length")
        if not isinstance(off, int) or not isinstance(n, int) or off < 0 or n <= 0:
            continue
        try:
            if d["code"] == CONNECTOR:
                plans[off] = _connector_plan(index, d)
                continue
            child = _one(
                [e for a, b, e in declarations if a < off and off + n < b],
                "ambiguous_declaration",
            )
            plans[off] = _plan_one(index, child, d)
        except (Unresolved, KeyError, UnicodeError):
            continue
    if not plans:
        return None
    inserts = defaultdict(list)
    edits = []
    for p in plans.values():
        if "ends" in p:
            for end in p["ends"]:
                edits.append(
                    (end["offset"], end["offset"], "::> " + end["target"] + " ")
                )
            continue
        start = p["start"]
        while start > 0 and index.encoded[2 * (start - 1) : 2 * start] in (
            b" \x00",
            b"\t\x00",
        ):
            start -= 1
        edits.append((start, p["end"], ""))
        if "anchor" in p:
            inserts[p["anchor"]].append(p["statement"])
    for pos, statements in inserts.items():
        indent = re.match(
            r"[ \t]*", index.encoded[: 2 * pos].decode("utf-16-le").split("\n")[-1]
        )[0]
        newline = "\r\n" if "\r\n" in snap.source else "\n"
        edits.append((pos, pos, "".join(newline + indent + s for s in statements)))
    data = index.encoded
    for a, b, text in sorted(edits, reverse=True):
        data = data[: 2 * a] + text.encode("utf-16-le") + data[2 * b :]
    return data.decode("utf-16-le"), list(plans.values())


def _role_targets(graph, source, roles):
    """Resolve each end's own reference, including every step in a feature chain."""
    idx = _Index(graph, source)
    targets = {}
    for e in idx.entities.values():
        if e.get("qualified_name") not in roles:
            continue
        role = idx.qname(e)
        target = _one(idx.edges[e["id"], "ReferenceSubsetting"], "unconfirmed_role")
        chain = idx.edges[target, "FeatureChaining"] or [target]
        targets[role] = tuple(idx.qname(idx.entities.get(t, {})) for t in chain)
    return targets


def verify(before, after, plans):
    """Check the recompiled graph against the precisely authorized edit footprint."""
    if sha256(after.source.encode()).hexdigest() != after.source_sha256:
        return "source_mismatch"
    graph = after.semantic_model if after.valid else after.partial_model
    if not graph or graph.get("coverage") != COVERAGE:
        return "no_result_graph"
    old, new = (
        project(before.partial_model, before.source),
        project(graph, after.source),
    )
    allowed = {p["name"] for p in plans if "ends" not in p}
    expected = {
        (p["family"], p["scope"], p["name"]): tuple(e["path"] for e in p["ends"])
        for p in plans
        if "ends" in p
    }
    usages = {p["instance"] for p in plans if "instance" in p}
    # Constraint rows contain the whole nested source, including the usage
    # and the sibling binding inserted into its immediate owner.
    usages.update(p["scope"] for p in plans if "scope" in p)
    if old.identities != new.identities:
        return "declaration_changed"
    roles = {end["role"]: end["path"] for p in plans for end in p.get("ends", [])}
    if roles:
        try:
            if _role_targets(graph, after.source, roles) != roles:
                return "role_target_mismatch"
        except Unresolved:
            return "role_target_unresolved"
    removed_values = set()
    added_bindings = Counter()
    for edit in changes(old, new):
        key = edit["family"], edit["owner"], edit["name"]
        if (
            key in expected
            and not edit["removed"]
            and [e["value"] for e in edit["added"]] == [expected[key]]
        ):
            del expected[key]
            continue
        if (
            edit["family"] == "feature_value"
            and edit["name"] in allowed
            and not edit["added"]
        ):
            removed_values.add(edit["name"])
            continue
        if edit["family"] == "constraint" and edit["name"] in usages:
            continue
        if edit["family"] == "BindingConnectorAsUsage" and not edit["removed"]:
            added_bindings.update((key, row["value"]) for row in edit["added"])
            continue
        return "unexpected_graph_change"
    if expected:
        return "ordered_endpoints_not_confirmed"
    if removed_values != allowed:
        return "value_change_not_confirmed"
    for p in plans:
        if "instance" not in p:
            continue
        key = ("BindingConnectorAsUsage", p["scope"], "")
        for end in (p["name"], p["base"]):
            pair = tuple(sorted(((p["instance"], end), (p["supplier"],))))
            if added_bindings[key, pair]:
                added_bindings[key, pair] -= 1
                break
        else:
            return "binding_not_confirmed"
    if added_bindings.total():
        return "unexpected_binding"
    delta = compare_limits(
        trace_limits(before.partial_model, before.source),
        trace_limits(graph, after.source),
        complete=False,
    )
    if delta["no_longer_observed"]:
        return "lost_comparison_witness"
    return None
