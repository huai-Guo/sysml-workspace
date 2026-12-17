"""Read-only three-valued semantic checks (satisfied / conflict / unknown).

Built directly on Pilot 0.63.1 authored graphs, `fidelity_graph.project`, and
`dependencies.trace_limits`. Partial or invalid graphs always yield `unknown`.
No sample IDs, model names, reference ASTs, or online rejection side effects.
"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

from research.thesis_agent.dependencies import (
    _NAME,
    _NUMBER,
    _REVERSE,
    trace_limits,
)
from research.thesis_agent.fidelity_graph import COVERAGE, _tokens, project
from research.thesis_agent.structural_evidence import _parse_multiplicity, _source_text

_RELATION_KINDS = {
    "BindingConnectorAsUsage",
    "AllocationUsage",
    "FlowUsage",
    "SuccessionFlowUsage",
    "ConnectionUsage",
    "InterfaceUsage",
}
_DIRECTED_RELATIONS = {"AllocationUsage", "FlowUsage", "SuccessionFlowUsage"}
_INVOCATION_KINDS = {
    "PerformActionUsage",
    "ActionUsage",
    "CalculationUsage",
    "ExhibitStateUsage",
}


def _verdict(
    spec_id: str,
    family: str,
    status: str,
    reason: str,
    *,
    witness: Any = None,
    counterexample: Any = None,
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "spec_id": spec_id,
        "family": family,
        "status": status,
        "reason": reason,
    }
    if witness is not None:
        row["witness"] = witness
    if counterexample is not None:
        row["counterexample"] = counterexample
    return row


def _resolve_unique_scope(
    entities: list[dict[str, Any]], scope: str
) -> dict[str, Any] | None:
    """Resolve an owner by exact qualified name or unique leaf name."""
    if "::" in scope:
        matches = [e for e in entities if e.get("qualified_name") == scope]
    else:
        matches = [
            e
            for e in entities
            if e.get("name") == scope
            and e.get("qualified_name")
            and e["kind"]
            not in {
                "FeatureTyping",
                "Redefinition",
                "Subsetting",
                "ReferenceSubsetting",
            }
        ]
    return matches[0] if len(matches) == 1 else None


def _path_matches(observed_path: tuple[str, ...], expected: str) -> bool:
    """Match a chained Pilot endpoint path against a dot-separated or leaf path."""
    parts = tuple(expected.split("."))
    if not observed_path or len(observed_path) < len(parts):
        return False
    leaves = tuple(seg.split("::")[-1] for seg in observed_path)
    if leaves == parts or leaves[-len(parts) :] == parts:
        return True
    if len(parts) == 1 and len(observed_path) == 1:
        return observed_path[0] == expected or observed_path[0].endswith(
            "::" + expected
        )
    return False


def _relation_matches_pair(
    ends: tuple[tuple[str, ...], ...], a: str, b: str, *, directed: bool
) -> tuple[bool, bool]:
    """Return (forward_match, backward_match) for a binary relation's endpoint paths."""
    if len(ends) != 2:
        return False, False
    fwd = _path_matches(ends[0], a) and _path_matches(ends[1], b)
    bwd = _path_matches(ends[0], b) and _path_matches(ends[1], a)
    if not directed:
        return (fwd or bwd), False
    return fwd, bwd


def _flow_item_leaves(
    graph: dict[str, Any],
) -> dict[tuple[str, int], tuple[str, ...]]:
    """Map (flow_semantic_id, line) -> (src_item_leaf, tgt_item_leaf) when authored."""
    entities = {e["id"]: e for e in graph["entities"]}
    children: dict[str | None, list[dict[str, Any]]] = defaultdict(list)
    for e in graph["entities"]:
        children[e.get("owner_id")].append(e)
    redefs: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in graph.get("relations", []):
        if r["kind"] == "Redefinition":
            sid = (r.get("source") or {}).get("id")
            if sid:
                redefs[sid].append(r.get("target") or {})
    out: dict[tuple[str, int], tuple[str, ...]] = {}
    for e in graph["entities"]:
        if e["kind"] not in {"FlowUsage", "SuccessionFlowUsage"}:
            continue
        line = (e.get("location") or {}).get("line")
        if not line:
            continue
        end_items: list[str] = []
        for end_ent in children.get(e["id"], []):
            if end_ent["kind"] != "FlowEnd":
                continue
            leaf = None
            for sub in children.get(end_ent["id"], []):
                for tgt in redefs.get(sub["id"], []):
                    t_ent = entities.get(tgt.get("id"), {})
                    cand = (
                        tgt.get("name")
                        or t_ent.get("qualified_name")
                        or tgt.get("label")
                    )
                    if cand:
                        leaf = cand
                        break
                if leaf:
                    break
            if leaf:
                end_items.append(leaf)
        if len(end_items) == 2:
            out[(e["kind"], line)] = (end_items[0], end_items[1])
    return out


def _check_relation(
    spec: dict[str, Any],
    graph: dict[str, Any],
    facts: Any,
) -> dict[str, Any]:
    spec_id = spec["id"]
    scope_name = spec["scope"]
    expected_kind = spec["kind"]
    a, b = spec["endpoints"]
    directed = spec.get("directed", expected_kind in _DIRECTED_RELATIONS)

    owner = _resolve_unique_scope(graph["entities"], scope_name)
    if owner is None:
        return _verdict(spec_id, "relation", "unknown", "ambiguous_or_missing_scope")
    owner_q = owner["qualified_name"]
    flow_items = _flow_item_leaves(graph)

    scoped_links: list[dict[str, Any]] = []
    for (kind, row_owner, name), entries in facts.rows.items():
        if kind not in _RELATION_KINDS or row_owner != owner_q:
            continue
        for ends, line in entries:
            alt_ends = [ends]
            if (
                kind in {"FlowUsage", "SuccessionFlowUsage"}
                and (kind, line) in flow_items
            ):
                s_item, t_item = flow_items[(kind, line)]
                if len(ends) == 2:
                    alt_ends.append(((*ends[0], s_item), (*ends[1], t_item)))
            scoped_links.append(
                {
                    "kind": kind,
                    "owner": row_owner,
                    "name": name,
                    "ends": ends,
                    "alt_ends": alt_ends,
                    "line": line,
                }
            )

    def _matches_any(link: dict[str, Any], *, is_directed: bool) -> tuple[bool, bool]:
        fwd_hit = bwd_hit = False
        for candidate_ends in link["alt_ends"]:
            f, r = _relation_matches_pair(candidate_ends, a, b, directed=is_directed)
            fwd_hit = fwd_hit or f
            bwd_hit = bwd_hit or r
        return fwd_hit, bwd_hit

    # 1. Look for exact kind + endpoint + direction match
    exact_hits = []
    reversed_same_kind = []
    wrong_kind_hits = []
    for link in scoped_links:
        view = {k: v for k, v in link.items() if k != "alt_ends"}
        if link["kind"] == expected_kind:
            fwd, bwd = _matches_any(link, is_directed=directed)
            if fwd:
                exact_hits.append(view)
            elif directed and bwd:
                reversed_same_kind.append(view)
        else:
            # Check if a different relation kind connects the same endpoints
            fwd_any, bwd_any = _matches_any(link, is_directed=True)
            if fwd_any or bwd_any:
                wrong_kind_hits.append(view)

    if exact_hits:
        return _verdict(
            spec_id, "relation", "satisfied", "relation_witness", witness=exact_hits[0]
        )

    if reversed_same_kind:
        return _verdict(
            spec_id,
            "relation",
            "conflict",
            "reversed_direction",
            counterexample=reversed_same_kind[0],
        )

    if wrong_kind_hits:
        obs_kind = wrong_kind_hits[0]["kind"]
        if expected_kind == "BindingConnectorAsUsage" and obs_kind == "AllocationUsage":
            reason = "allocation_replaces_binding"
        elif (
            expected_kind == "AllocationUsage" and obs_kind == "BindingConnectorAsUsage"
        ):
            reason = "binding_replaces_allocation"
        elif expected_kind in {"FlowUsage", "SuccessionFlowUsage"} and obs_kind in {
            "ConnectionUsage",
            "InterfaceUsage",
        }:
            reason = "connection_replaces_flow"
        else:
            reason = "relation_kind_mismatch"
        return _verdict(
            spec_id,
            "relation",
            "conflict",
            reason,
            counterexample=wrong_kind_hits[0],
        )

    return _verdict(spec_id, "relation", "unknown", "no_matching_relation_witness")


def _split_literal_unit(raw: str) -> tuple[str | None, str | None]:
    m = re.fullmatch(rf"({_NUMBER})(?:\[([^\]]+)\])?", raw)
    if not m:
        return None, None
    return m.group(1), m.group(2)


def _incompatible_operator(expected_op: str, observed_op: str) -> bool:
    """True when observed operator explicitly contradicts or weakens expected."""
    if expected_op == observed_op:
        return False
    # Strict weakening or direct opposition on the same bound
    contradictions = {
        "<=": {">", ">=", "!="},
        "<": {">", ">=", "==", "<="},
        ">=": {"<", "<=", "!="},
        ">": {"<", "<=", "==", ">="},
        "==": {"!=", "<", ">"},
        "!=": {"=="},
    }
    return observed_op in contradictions.get(expected_op, set())


def _check_constraint(
    spec: dict[str, Any],
    graph: dict[str, Any],
    source: str,
    limits: list[dict[str, Any]],
) -> dict[str, Any]:
    spec_id = spec["id"]
    scope_name = spec["scope"]
    role = spec.get("role", "assert")
    owner = _resolve_unique_scope(graph["entities"], scope_name)
    if owner is None:
        return _verdict(spec_id, "constraint", "unknown", "ambiguous_or_missing_scope")
    owner_q = owner["qualified_name"]

    subject_q = owner_q + "::" + spec["subject"]
    op = spec["operator"]
    unit = spec.get("unit")
    raw_limit = str(spec["limit"])
    expected_limit = raw_limit + (f"[{unit}]" if unit else "")
    is_symbolic = bool(re.fullmatch(_NAME, expected_limit))
    if is_symbolic:
        expected_limit = owner_q + "::" + expected_limit
        if op in (">", ">=") or (op in ("==", "!=") and subject_q > expected_limit):
            subject_q, expected_limit, op = expected_limit, subject_q, _REVERSE[op]

    scoped_rows = [
        r for r in limits if r.get("scope") == owner_q and r.get("role") == role
    ]
    resolved = [r for r in scoped_rows if "unknown" not in r]

    exact = [
        r
        for r in resolved
        if r["subject"] == subject_q
        and r["operator"] == op
        and r["limit"] == expected_limit
    ]
    if exact:
        return _verdict(
            spec_id, "constraint", "satisfied", "constraint_witness", witness=exact[0]
        )

    # Check explicit `assert not constraint` inside this scope mentioning subject
    encoded = source.encode("utf-16-le")
    for ent in graph["entities"]:
        if (
            ent.get("owner_id") == owner["id"]
            and ent["kind"] == "AssertConstraintUsage"
        ):
            toks = _tokens(_source_text(ent, encoded))
            if toks[:3] == ["assert", "not", "constraint"] and spec["subject"] in toks:
                return _verdict(
                    spec_id,
                    "constraint",
                    "conflict",
                    "negated_constraint",
                    counterexample={
                        "scope": owner_q,
                        "line": (ent.get("location") or {}).get("line"),
                        "tokens": toks,
                    },
                )

    # Check resolved assertions on the same subject for threshold/unit/operator conflicts
    same_subject = [r for r in resolved if r["subject"] == subject_q]
    if len(same_subject) == 1:
        obs = same_subject[0]
        obs_symbolic = obs.get("limit_signature") is not None
        if not is_symbolic and not obs_symbolic:
            exp_num, exp_unit = _split_literal_unit(expected_limit)
            obs_num, obs_unit = _split_literal_unit(obs["limit"])
            if exp_num is not None and obs_num is not None:
                if exp_unit != obs_unit:
                    return _verdict(
                        spec_id,
                        "constraint",
                        "conflict",
                        "threshold_unit_mismatch",
                        counterexample=obs,
                    )
                if float(exp_num) != float(obs_num):
                    return _verdict(
                        spec_id,
                        "constraint",
                        "conflict",
                        "threshold_value_mismatch",
                        counterexample=obs,
                    )
                if _incompatible_operator(op, obs["operator"]):
                    return _verdict(
                        spec_id,
                        "constraint",
                        "conflict",
                        "operator_mismatch",
                        counterexample=obs,
                    )
        elif (
            is_symbolic
            and obs_symbolic
            and obs["limit"] == expected_limit
            and _incompatible_operator(op, obs["operator"])
        ):
            return _verdict(
                spec_id,
                "constraint",
                "conflict",
                "operator_mismatch",
                counterexample=obs,
            )

    if any("unknown" in r for r in scoped_rows):
        return _verdict(
            spec_id, "constraint", "unknown", "unresolved_assertion_present"
        )
    return _verdict(spec_id, "constraint", "unknown", "no_matching_constraint_witness")


def _check_multiplicity(
    spec: dict[str, Any],
    graph: dict[str, Any],
) -> dict[str, Any]:
    spec_id = spec["id"]
    owner = _resolve_unique_scope(graph["entities"], spec["scope"])
    if owner is None:
        return _verdict(
            spec_id, "multiplicity", "unknown", "ambiguous_or_missing_scope"
        )
    expected_bounds = tuple(spec["bounds"])
    children = [
        e
        for e in graph["entities"]
        if e.get("owner_id") == owner["id"] and e.get("name") == spec["feature"]
    ]
    if len(children) != 1:
        return _verdict(
            spec_id, "multiplicity", "unknown", "ambiguous_or_missing_feature"
        )
    feat = children[0]
    observed = _parse_multiplicity(feat.get("multiplicity"))
    if observed == expected_bounds:
        return _verdict(
            spec_id,
            "multiplicity",
            "satisfied",
            "multiplicity_witness",
            witness={
                "qualified_name": feat.get("qualified_name"),
                "multiplicity": feat.get("multiplicity"),
                "line": (feat.get("location") or {}).get("line"),
            },
        )
    if observed is not None:
        return _verdict(
            spec_id,
            "multiplicity",
            "conflict",
            "multiplicity_mismatch",
            counterexample={
                "qualified_name": feat.get("qualified_name"),
                "expected": list(expected_bounds),
                "observed": list(observed),
                "line": (feat.get("location") or {}).get("line"),
            },
        )
    return _verdict(spec_id, "multiplicity", "unknown", "multiplicity_not_explicit")


def _check_invocation(
    spec: dict[str, Any],
    graph: dict[str, Any],
) -> dict[str, Any]:
    spec_id = spec["id"]
    callee = spec["callee"]
    owner = _resolve_unique_scope(graph["entities"], spec["scope"])
    if owner is None:
        return _verdict(spec_id, "invocation", "unknown", "ambiguous_or_missing_scope")

    entities = {e["id"]: e for e in graph["entities"]}
    children = defaultdict(list)
    for e in graph["entities"]:
        children[e.get("owner_id")].append(e)

    # Collect relations for target resolution
    ref_targets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    chains: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in graph.get("relations", []):
        src_id = (r.get("source") or {}).get("id")
        tgt = r.get("target") or {}
        if not src_id:
            continue
        if r["kind"] in {"ReferenceSubsetting", "FeatureTyping", "Redefinition"}:
            ref_targets[src_id].append(tgt)
        elif r["kind"] == "FeatureChaining":
            chains[src_id].append(tgt)

    # Walk descendants inside `owner`, without descending into nested *Definition blocks
    descendants: list[dict[str, Any]] = []
    stack = list(children[owner["id"]])
    while stack:
        node = stack.pop()
        descendants.append(node)
        if not node["kind"].endswith("Definition"):
            stack.extend(children[node["id"]])

    def _ref_hits_callee(ref: dict[str, Any]) -> bool:
        lbl = ref.get("label") or ""
        qname = ref.get("name") or ""
        if lbl == callee or qname == callee or qname.endswith("::" + callee):
            return True
        rid = ref.get("id")
        if rid and rid in chains:
            return any(_ref_hits_callee(part) for part in chains[rid])
        if rid and rid in entities:
            ent = entities[rid]
            if ent.get("name") == callee or (ent.get("qualified_name") or "").endswith(
                "::" + callee
            ):
                return True
        return False

    for node in descendants:
        if node["kind"] in _INVOCATION_KINDS | {
            "InvocationExpression",
            "FeatureReferenceExpression",
        }:
            # Check explicit types on node
            for t in node.get("types") or []:
                if not t.get("implied") and _ref_hits_callee(t):
                    return _verdict(
                        spec_id,
                        "invocation",
                        "satisfied",
                        "typed_invocation_witness",
                        witness={
                            "kind": node["kind"],
                            "qualified_name": node.get("qualified_name"),
                            "line": (node.get("location") or {}).get("line"),
                            "callee": callee,
                        },
                    )
            for tgt in ref_targets.get(node["id"], []):
                if _ref_hits_callee(tgt):
                    return _verdict(
                        spec_id,
                        "invocation",
                        "satisfied",
                        "referenced_invocation_witness",
                        witness={
                            "kind": node["kind"],
                            "qualified_name": node.get("qualified_name"),
                            "line": (node.get("location") or {}).get("line"),
                            "callee": callee,
                        },
                    )
            if node["kind"] == "PerformActionUsage" and node.get("name") == callee:
                return _verdict(
                    spec_id,
                    "invocation",
                    "satisfied",
                    "perform_name_witness",
                    witness={
                        "kind": node["kind"],
                        "qualified_name": node.get("qualified_name"),
                        "line": (node.get("location") or {}).get("line"),
                        "callee": callee,
                    },
                )

    # Detect explicit inline computation replacing the required invocation
    inline_ops = [n for n in descendants if n["kind"] == "OperatorExpression"]
    callee_declared = any(
        e.get("name") == callee
        and e["kind"]
        in {
            "ActionDefinition",
            "ActionUsage",
            "CalculationDefinition",
            "CalculationUsage",
        }
        for e in graph["entities"]
    )
    if inline_ops and callee_declared:
        return _verdict(
            spec_id,
            "invocation",
            "conflict",
            "inline_replaces_invocation",
            counterexample={
                "scope": owner["qualified_name"],
                "expected_callee": callee,
                "inline_operator_lines": sorted(
                    {
                        (n.get("location") or {}).get("line")
                        for n in inline_ops
                        if (n.get("location") or {}).get("line") is not None
                    }
                ),
            },
        )
    return _verdict(spec_id, "invocation", "unknown", "no_invocation_witness")


def _check_ordering(
    spec: dict[str, Any],
    graph: dict[str, Any],
    facts: Any,
) -> dict[str, Any]:
    spec_id = spec["id"]
    owner = _resolve_unique_scope(graph["entities"], spec["scope"])
    if owner is None:
        return _verdict(spec_id, "ordering", "unknown", "ambiguous_or_missing_scope")
    owner_q = owner["qualified_name"]
    before_name, after_name = spec["before"], spec["after"]

    forward = []
    backward = []
    for (kind, row_owner, _), entries in facts.rows.items():
        if kind != "SuccessionAsUsage" or row_owner != owner_q:
            continue
        for ends, line in entries:
            fwd, bwd = _relation_matches_pair(
                ends, before_name, after_name, directed=True
            )
            if fwd:
                forward.append({"owner": row_owner, "ends": ends, "line": line})
            elif bwd:
                backward.append({"owner": row_owner, "ends": ends, "line": line})

    if forward:
        return _verdict(
            spec_id, "ordering", "satisfied", "succession_witness", witness=forward[0]
        )
    if backward:
        return _verdict(
            spec_id,
            "ordering",
            "conflict",
            "reversed_order",
            counterexample=backward[0],
        )
    return _verdict(spec_id, "ordering", "unknown", "no_succession_witness")


def _transition_triggers(
    trans_id: str,
    children: dict[str | None, list[dict[str, Any]]],
    graph: dict[str, Any],
) -> set[str]:
    triggers: set[str] = set()
    ref_map = defaultdict(list)
    for r in graph.get("relations", []):
        if r["kind"] in {"FeatureTyping", "ReferenceSubsetting"}:
            sid = (r.get("source") or {}).get("id")
            if sid:
                ref_map[sid].append(r.get("target") or {})
    for child in children.get(trans_id, []):
        if child["kind"] != "AcceptActionUsage":
            continue
        # Walk direct children of AcceptActionUsage (payload parameter)
        for sub in [child, *children.get(child["id"], [])]:
            for t in sub.get("types") or []:
                if not t.get("implied"):
                    if t.get("label"):
                        triggers.add(t["label"])
                    if t.get("name"):
                        triggers.add(t["name"].split("::")[-1])
            for ref in ref_map.get(sub["id"], []):
                if ref.get("label"):
                    triggers.add(ref["label"])
                if ref.get("name"):
                    triggers.add(ref["name"].split("::")[-1])
    return triggers


def _check_transition(
    spec: dict[str, Any],
    graph: dict[str, Any],
) -> dict[str, Any]:
    spec_id = spec["id"]
    owner = _resolve_unique_scope(graph["entities"], spec["scope"])
    if owner is None:
        return _verdict(spec_id, "transition", "unknown", "ambiguous_or_missing_scope")
    src_state = spec["source_state"]
    tgt_state = spec["target_state"]
    expected_trigger = spec.get("trigger")

    entities = {e["id"]: e for e in graph["entities"]}
    children: dict[str | None, list[dict[str, Any]]] = defaultdict(list)
    for e in graph["entities"]:
        children[e.get("owner_id")].append(e)

    transitions = []
    for rel in graph.get("relations", []):
        if rel["kind"] != "TransitionUsage":
            continue
        sem = entities.get(rel.get("semantic_id"), {})
        if sem.get("owner_id") != owner["id"]:
            continue
        s_ent = entities.get((rel.get("source") or {}).get("id"), {})
        t_ent = entities.get((rel.get("target") or {}).get("id"), {})
        transitions.append(
            {
                "id": sem["id"],
                "line": (sem.get("location") or {}).get("line"),
                "source": s_ent.get("name"),
                "target": t_ent.get("name"),
                "triggers": sorted(_transition_triggers(sem["id"], children, graph)),
            }
        )

    for tr in transitions:
        if (
            tr["source"] == src_state
            and tr["target"] == tgt_state
            and (expected_trigger is None or expected_trigger in tr["triggers"])
        ):
            return _verdict(
                spec_id, "transition", "satisfied", "transition_witness", witness=tr
            )

    if expected_trigger is not None:
        wrong_target = [
            tr
            for tr in transitions
            if tr["source"] == src_state
            and expected_trigger in tr["triggers"]
            and tr["target"] != tgt_state
        ]
        if wrong_target:
            return _verdict(
                spec_id,
                "transition",
                "conflict",
                "wrong_transition_target",
                counterexample=wrong_target[0],
            )
        wrong_trigger = [
            tr
            for tr in transitions
            if tr["source"] == src_state
            and tr["target"] == tgt_state
            and tr["triggers"]
            and expected_trigger not in tr["triggers"]
        ]
        if wrong_trigger:
            return _verdict(
                spec_id,
                "transition",
                "conflict",
                "wrong_transition_trigger",
                counterexample=wrong_trigger[0],
            )

    return _verdict(spec_id, "transition", "unknown", "no_matching_transition_witness")


def evaluate_semantic_specs(
    specs: list[dict[str, Any]],
    state: Any,
) -> dict[str, Any]:
    """Evaluate a fixed list of semantic specs against a compiled SysML state.

    Partial or invalid states always yield `unknown` across all specs.
    """
    graph = (
        getattr(state, "semantic_model", None)
        if getattr(state, "valid", False)
        else None
    )
    complete = bool(
        getattr(state, "valid", False)
        and graph
        and graph.get("coverage") == COVERAGE
        and graph.get("entities")
    )
    if not complete:
        results = [
            _verdict(
                spec["id"],
                spec["family"],
                "unknown",
                "incomplete_or_invalid_model",
            )
            for spec in specs
        ]
        return {
            "complete": False,
            "results": results,
            "counts": {
                "satisfied": 0,
                "conflict": 0,
                "unknown": len(results),
            },
        }

    source = state.source
    facts = project(graph, source)
    limits = trace_limits(graph, source)
    results = []
    for spec in specs:
        fam = spec["family"]
        if fam == "relation":
            results.append(_check_relation(spec, graph, facts))
        elif fam == "constraint":
            results.append(_check_constraint(spec, graph, source, limits))
        elif fam == "multiplicity":
            results.append(_check_multiplicity(spec, graph))
        elif fam == "invocation":
            results.append(_check_invocation(spec, graph))
        elif fam == "ordering":
            results.append(_check_ordering(spec, graph, facts))
        elif fam == "transition":
            results.append(_check_transition(spec, graph))
        else:
            raise ValueError(f"Unsupported semantic spec family: {fam}")

    return {
        "complete": True,
        "results": results,
        "counts": {
            "satisfied": sum(r["status"] == "satisfied" for r in results),
            "conflict": sum(r["status"] == "conflict" for r in results),
            "unknown": sum(r["status"] == "unknown" for r in results),
        },
    }


def compare_semantic_reports(
    before: dict[str, Any],
    after: dict[str, Any],
) -> dict[str, list[str]]:
    """Separate pre-existing conflicts from repair-introduced conflicts."""
    b_map = {r["spec_id"]: r for r in before["results"]}
    a_map = {r["spec_id"]: r for r in after["results"]}
    if b_map.keys() != a_map.keys():
        raise ValueError("Semantic spec key mismatch between before and after")
    buckets: dict[str, list[str]] = {
        "preserved": [],
        "newly_satisfied": [],
        "newly_conflicted": [],
        "preexisting_conflict": [],
        "regressed_to_unknown": [],
        "resolved_conflict_to_unknown": [],
        "remained_unknown": [],
    }
    for sid in b_map:
        s0, s1 = b_map[sid]["status"], a_map[sid]["status"]
        if s0 == "satisfied" and s1 == "satisfied":
            buckets["preserved"].append(sid)
        elif s0 != "satisfied" and s1 == "satisfied":
            buckets["newly_satisfied"].append(sid)
        elif s0 != "conflict" and s1 == "conflict":
            buckets["newly_conflicted"].append(sid)
        elif s0 == "conflict" and s1 == "conflict":
            buckets["preexisting_conflict"].append(sid)
        elif s0 == "satisfied" and s1 == "unknown":
            buckets["regressed_to_unknown"].append(sid)
        elif s0 == "conflict" and s1 == "unknown":
            buckets["resolved_conflict_to_unknown"].append(sid)
        else:
            buckets["remained_unknown"].append(sid)
    return buckets
