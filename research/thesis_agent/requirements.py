"""Check a small, explicit English fragment against authored Pilot elements.

Every result concerns one clause. Unmatched text stays visible to callers.
"""

from __future__ import annotations

import re
from operator import eq, ge, gt, le, lt, ne

from research.thesis_agent.behavior import behavior_checks, behavior_context
from research.thesis_agent.structural_evidence import (
    evaluate_obligation,
    extract_obligations,
)

_NAME = r"[A-Za-z_]\w*"
_ATTRIBUTE = re.compile(
    rf"(?:(?:an?|the|system) )?(?P<kind>component|part|item type) (?P<owner>{_NAME}) "
    rf"(?P<verb>declares|defines|encapsulates) an? (?P<type>integer|real|boolean|string) "
    rf"attribute (?:named )?(?P<name>{_NAME})",
    re.IGNORECASE | re.ASCII,
)
_ORDER = re.compile(
    rf"In (?P<owner>{_NAME}), (?P<left>{_NAME}) must "
    rf"(?P<order>exceed|be greater than|be less than) (?P<right>{_NAME})",
    re.IGNORECASE | re.ASCII,
)
_OPS = {">": gt, ">=": ge, "<": lt, "<=": le, "==": eq, "!=": ne}
_EXPR = rf"({_NAME})\s*(>=|<=|==|!=|>|<)\s*({_NAME})"
_ASSERT = rf"assert\s+constraint\s*\{{\s*{_EXPR}\s*\}}\s*;?"


def _witness(entity):
    return {
        "name": entity.get("qualified_name"),
        "kind": entity["kind"],
        "line": entity["location"]["line"],
    }


def _answer(check, status, entities=(), **detail):
    return {
        "check": check,
        "status": status,
        "evidence": [_witness(e) for e in entities],
        **detail,
    }


def _source_text(entity, utf16):
    loc = entity["location"]
    start, end = loc["offset"], loc["offset"] + loc["length"]
    return utf16[start * 2 : end * 2].decode("utf-16-le")


def _attribute_checks(m, entities):
    kind = "ItemDefinition" if m["kind"].lower() == "item type" else "PartDefinition"
    owners = [e for e in entities if e.get("name") == m["owner"] and e["kind"] == kind]
    attrs = [
        e
        for e in entities
        if e.get("name") == m["name"] and e["kind"] == "AttributeUsage"
    ]
    owner_state = "covered" if len(owners) == 1 else "unverifiable"
    results = [
        _answer("named_owner", owner_state, owners),
        _answer("named_attribute", "covered" if attrs else "unverifiable", attrs),
    ]
    if len(owners) != 1:
        return [*results, _answer("direct_attribute", "unverifiable")]
    owner = owners[0]
    owned = [a for a in attrs if a.get("owner_id") == owner["id"]]
    if len(owned) != 1:
        # This is a direct named declaration obligation. Inherited/renamed features
        # may still realize the concept; a conceptual absence is not established.
        return [
            *results,
            _answer(
                "direct_attribute",
                "missing"
                if not owned and m["verb"].lower() == "declares"
                else "unverifiable",
                [owner, *owned],
                expected_name=m["name"],
            ),
        ]
    attr = owned[0]
    target = "ScalarValues::" + m["type"].capitalize()
    actual = [t["name"] for t in attr.get("types", []) if not t["implied"]]
    return [
        *results,
        _answer("direct_attribute", "covered", [owner, attr]),
        _answer(
            "scalar_type",
            "covered" if target in actual else "unverifiable",
            [attr],
            expected_type=target,
            explicit_types=actual,
        ),
    ]


def _order_check(m, entities, source):
    owner_name, left, right = m["owner"], m["left"], m["right"]
    owners = [
        e
        for e in entities
        if e["kind"] == "PartDefinition" and e.get("name") == owner_name
    ]
    if len(owners) != 1 or left == right:
        return _answer("attribute_order", "unverifiable")
    owner = owners[0]
    children = [e for e in entities if e.get("owner_id") == owner["id"]]
    attrs = [
        e
        for e in children
        if e["kind"] == "AttributeUsage" and e.get("name") in {left, right}
    ]
    if len(attrs) != 2 or {e["name"] for e in attrs} != {left, right}:
        return _answer("attribute_order", "unverifiable", [owner])
    if any(
        {t["name"] for t in a.get("types", []) if not t["implied"]}
        not in ({"ScalarValues::Integer"}, {"ScalarValues::Real"})
        for a in attrs
    ):
        return _answer(
            "attribute_order", "unverifiable", attrs, reason="unknown_scalar_order"
        )
    desired = "<" if m["order"].lower() == "be less than" else ">"
    utf16 = source.encode("utf-16-le")
    rules = []
    for e in children:
        if e["kind"] != "AssertConstraintUsage":
            continue
        expr = re.fullmatch(_ASSERT, _source_text(e, utf16).strip())
        if expr and {expr[1], expr[3]} == {left, right}:
            rules.append((expr[1], expr[2], expr[3], e))
    # A counterexample is sound only in the entire bounded fragment: two free
    # integers, one plain part definition, and zero or more local comparisons.
    decl = rf"attribute\s+(?:{left}|{right})\s*:\s*Integer\s*;"
    closed = re.fullmatch(
        rf"\s*package\s+{_NAME}\s*\{{\s*private\s+import\s+ScalarValues::\*\s*;\s*"
        rf"part\s+def\s+{owner_name}\s*\{{\s*(?:(?:{decl}|{_ASSERT})\s*)*\}}\s*\}}\s*",
        source,
        re.ASCII,
    )
    if closed and len(rules) == sum(
        e["kind"] == "AssertConstraintUsage" for e in children
    ):
        feasible = []
        for a, b in ((0, 0), (0, 1), (1, 0)):
            values = {left: a, right: b}
            if all(_OPS[op](values[x], values[y]) for x, op, y, _ in rules):
                feasible.append(values)
        if feasible:
            bad = [p for p in feasible if not _OPS[desired](p[left], p[right])]
            if bad:
                return _answer(
                    "attribute_order",
                    "missing",
                    attrs,
                    counterexample=bad[0],
                    compatible_addition=len(bad) < len(feasible),
                )
            return _answer(
                "attribute_order",
                "covered",
                [r[3] for r in rules],
                basis="all_three_integer_orderings",
            )
        return _answer(
            "attribute_order", "unverifiable", [owner], reason="inconsistent_assertions"
        )
    for x, op, y, e in rules:
        if (x, op, y) in {
            (left, desired, right),
            (right, "<" if desired == ">" else ">", left),
        }:
            return _answer(
                "attribute_order", "covered", [e], basis="direct_local_assertion"
            )
    return _answer("attribute_order", "unverifiable", [owner])


def check_requirement(requirement: str, source: str, result) -> list[dict]:
    """The input is the written requirement, never a reference AST or a case-specific key."""
    model = result.semantic_model if result.valid else None
    clauses = re.split(r"(?<=[.!?])\s+|[\r\n]+", requirement.strip())
    context = behavior_context([c.strip().rstrip(".") for c in clauses], model, source)
    output = []
    for clause in clauses:
        if not clause:
            continue
        # Preserve the unsupported conjunct instead of marking a compound sentence covered.
        parts = re.split(r",\s+and\s+", clause, maxsplit=1)
        for text in (
            parts if len(parts) == 2 and _ATTRIBUTE.fullmatch(parts[0]) else [clause]
        ):
            body = text.strip().rstrip(".")
            attr = _ATTRIBUTE.fullmatch(body)
            order = _ORDER.fullmatch(body)
            has_graph = bool(
                model
                and model.get("coverage")
                == "authored_elements_and_semantic_relationships"
            )
            if attr:
                checks = (
                    _attribute_checks(attr, model["entities"])
                    if has_graph
                    else [_answer("clause", "unverifiable", reason="no_valid_authored_graph")]
                )
                output.append({"clause": text, "checks": checks})
            elif order:
                checks = (
                    [_order_check(order, model["entities"], source)]
                    if has_graph
                    else [_answer("clause", "unverifiable", reason="no_valid_authored_graph")]
                )
                output.append({"clause": text, "checks": checks})
            else:
                beh = behavior_checks(body, context)
                if beh is not None:
                    output.append({"clause": text, "checks": beh})
                    continue
                obs = extract_obligations(body)
                if obs:
                    for check_name, stable_key, params in obs:
                        chk = evaluate_obligation(
                            check_name,
                            params,
                            model if has_graph else None,
                            source,
                        )
                        output.append(
                            {
                                "clause": text,
                                "obligation": f"{check_name}:{stable_key}",
                                "checks": [chk],
                            }
                        )
                else:
                    reason = (
                        "unsupported_wording" if has_graph else "no_valid_authored_graph"
                    )
                    output.append(
                        {
                            "clause": text,
                            "checks": [_answer("clause", "unverifiable", reason=reason)],
                        }
                    )
    return output


def order_probe(source, result, clauses):
    """One local assertion for a solitary explicit, satisfiable two-integer obligation."""
    if len(clauses) != 1 or len(clauses[0]["checks"]) != 1:
        return None
    check = clauses[0]["checks"][0]
    if not check.get("compatible_addition"):
        return None
    match = _ORDER.fullmatch(clauses[0]["clause"].strip().rstrip("."))
    owner = next(
        e
        for e in result.semantic_model["entities"]
        if e["kind"] == "PartDefinition" and e["name"] == match["owner"]
    )
    loc = owner["location"]
    end = len(
        source.encode("utf-16-le")[: 2 * (loc["offset"] + loc["length"])].decode(
            "utf-16-le"
        )
    )
    if source[end - 1 : end] != "}":
        return None
    op = "<" if match["order"].lower() == "be less than" else ">"
    insert = f" assert constraint {{ {match['left']} {op} {match['right']} }} "
    return (
        source[: end - 1] + insert + source[end - 1 :],
        {
            "operation": "insert_order_assertion",
            "insert_at_python_offsets": [end - 1],
            "owner": owner["qualified_name"],
            "insert": insert,
        },
    )
