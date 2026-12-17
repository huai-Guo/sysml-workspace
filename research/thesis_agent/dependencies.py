"""Bounded witnesses for asserted scalar comparisons, independent of the repair policy.

Each assertion gets its own formal variables. Only local equality bindings and
explicit Pilot redefinitions can link them to the enclosing owner's declarations.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from itertools import pairwise

from research.thesis_agent.fidelity_graph import _tokens
from research.thesis_agent.structural_evidence import (
    _OP_MAP,
    _RE_INEQUALITY,
    _source_text,
)

_NAME = r"[A-Za-z_]\w*"
_REF = rf"{_NAME}(?:::{_NAME})*"
_NUMBER = r"-?\d+(?:\.\d+)?"
_LITERAL = rf"{_NUMBER}(?:\[{_REF}\])?"
_OPERAND = rf"(?:{_REF}|{_LITERAL})"
_COMPARISON = re.compile(rf"({_OPERAND})(<=|>=|==|!=|<|>)({_OPERAND})")
_REVERSE = {"<=": ">=", "<": ">", ">=": "<=", ">": "<", "==": "==", "!=": "!="}
_FEATURE = {"AttributeUsage", "ReferenceUsage"}
_DEMAND = re.compile(
    rf"In (?P<owner>{_NAME}),\s+{_RE_INEQUALITY.pattern}(?:\s+(?P<unit>{_REF})|\s*\[(?P<bracket>{_REF})\])?",
    re.ASCII | re.IGNORECASE,
)


class Unresolved(Exception):
    """Expected abstention outside the supported fragment."""


def _one(items, reason):
    if len(items) != 1:
        raise Unresolved(reason)
    return items[0]


def _line(e):
    return (e.get("location") or {}).get("line")


def _compact(tokens):
    # Token concatenation must not turn "a or b" into the identifier "aorb".
    if any(
        (a[-1].isalnum() or a[-1] == "_") and (b[0].isalnum() or b[0] == "_")
        for a, b in pairwise(tokens)
    ):
        raise Unresolved("compound_expression")
    return "".join(tokens)


class _Index:
    def __init__(self, graph, source):
        self.encoded = source.encode("utf-16-le")
        self.entities = {e["id"]: e for e in graph["entities"]}
        self.names = Counter(e.get("qualified_name") for e in self.entities.values())
        self.children = defaultdict(list)
        self.edges = defaultdict(list)
        self.bindings = defaultdict(list)
        for e in self.entities.values():
            self.children[e.get("owner_id")].append(e)
        for r in graph.get("relations", []):
            a, b = (r.get("source") or {}).get("id"), (r.get("target") or {}).get("id")
            self.edges[a, r["kind"]].append(b)
            if r["kind"] == "BindingConnectorAsUsage":
                link = self.entities.get(r.get("semantic_id"), {})
                self.bindings[link.get("owner_id")].append((a, b, _line(link)))

    def tokens(self, e):
        return _tokens(_source_text(e, self.encoded))

    def qname(self, e):
        name = e.get("qualified_name")
        if not name or self.names[name] != 1 or not _line(e):
            raise Unresolved("ambiguous_identity")
        return name

    def lookup(self, scope, ref):
        # Never search another owner by short name or resolve an arbitrary
        # qualified suffix against the entire document.
        prefix, _, leaf = ref.rpartition("::")
        if prefix and prefix not in (scope.get("name"), self.qname(scope)):
            raise Unresolved("foreign_scope")
        e = _one(
            [x for x in self.children[scope["id"]] if x.get("name") == leaf],
            "ambiguous_reference",
        )
        if e["kind"] not in _FEATURE:
            raise Unresolved("unsupported_feature")
        self.qname(e)
        return e["id"]

    def value(self, e):
        children = [
            x
            for x in self.children[e["id"]]
            if x["kind"].endswith("Expression") or x["kind"].startswith("Literal")
        ]
        if not children:
            return None
        expr = _one(children, "multiple_values")
        start = (e.get("location") or {}).get("offset")
        stop = (expr.get("location") or {}).get("offset")
        if start is None or stop is None or stop < start:
            raise Unresolved("missing_location")
        head = _tokens(self.encoded[2 * start : 2 * stop].decode("utf-16-le"))
        if not head or head[-1] != "=" or "default" in head or head[-2:] == [":", "="]:
            raise Unresolved("non_binding_value")
        tokens = tuple(self.tokens(expr))
        if not tokens:
            raise Unresolved("missing_expression")
        return tokens


class _Use:
    def __init__(self, index, usage, owner):
        self.index, self.usage, self.owner = index, usage, owner
        self.body = usage
        self.support = []
        self.redefined = {}
        self.bind = defaultdict(list)
        types = index.edges[usage["id"], "FeatureTyping"]
        if types:
            self.body = index.entities.get(_one(types, "ambiguous_constraint_type"), {})
            if self.body.get("kind") != "ConstraintDefinition":
                raise Unresolved("unknown_constraint_type")
            index.qname(self.body)
            if index.edges[self.body["id"], "Subclassification"]:
                raise Unresolved("inherited_predicate")
            for child in index.children[usage["id"]]:
                if child["kind"] in {"Comment", "Documentation"}:
                    continue
                if child["kind"] not in _FEATURE:
                    raise Unresolved("unsupported_usage_body")
                target = _one(
                    index.edges[child["id"], "Redefinition"], "unmapped_argument"
                )
                if (
                    index.entities.get(target, {}).get("owner_id") != self.body["id"]
                    or target in self.redefined
                ):
                    raise Unresolved("ambiguous_argument")
                self.redefined[target] = child
        for a, b, line in index.bindings[owner["id"]]:
            # Another instance may consume the same local value. Its own
            # parameters are not part of this instance's substitution map.
            chains = [index.edges[key, "FeatureChaining"] for key in (a, b)]
            if any(
                chain
                and chain[0] != usage["id"]
                and index.entities.get(chain[0], {}).get("kind")
                == "AssertConstraintUsage"
                for chain in chains
            ) and not any(chain and chain[0] == usage["id"] for chain in chains):
                continue
            x, y = self.endpoint(a), self.endpoint(b)
            if x is not None:
                self.bind[x].append((y, line))
            if y is not None:
                self.bind[y].append((x, line))

    def endpoint(self, key):
        idx = self.index
        chain = idx.edges[key, "FeatureChaining"]
        if chain:
            if len(chain) != 2 or chain[0] != self.usage["id"]:
                return None
            key = chain[1]
            for target, actual in self.redefined.items():
                if actual["id"] == key:
                    return target
            if idx.entities.get(key, {}).get("owner_id") != self.body["id"]:
                return None
        elif idx.entities.get(key, {}).get("owner_id") != self.owner["id"]:
            return None
        return key

    def resolve(self, token):
        # Walk equality components without recursion. Multiple distinct literal
        # assignments are a conflict, never a "last writer wins" override.
        idx = self.index
        if re.fullmatch(_LITERAL, token):
            return "literal", token
        first = idx.lookup(
            self.body if self.body is not self.usage else self.owner, token
        )
        todo, seen, values, roots = [first], set(), set(), set()
        while todo:
            key = todo.pop()
            if key in seen:
                continue
            seen.add(key)
            e = idx.entities.get(key, {})
            if e.get("kind") not in _FEATURE:
                raise Unresolved("unresolved_binding")
            local = e.get("owner_id") == self.owner["id"]
            if local and any(
                idx.edges[key, k]
                for k in ("Subsetting", "Redefinition", "ReferenceSubsetting")
            ):
                raise Unresolved("inherited_value")
            for peer, line in self.bind[key]:
                self.support.append(("bind", line))
                todo.append(peer)
            sources = [e]
            if key in self.redefined:
                sources.append(self.redefined[key])
            for decl in sources:
                name = idx.qname(decl)
                tokens = idx.value(decl)
                raw = _compact(tokens) if tokens else None
                self.support.append((name, _line(decl)))
                if raw is None:
                    if local:
                        roots.add((name, None))
                elif re.fullmatch(_LITERAL, raw):
                    values.add(raw)
                elif re.fullmatch(_REF, raw):
                    context = self.body if decl is e and not local else self.owner
                    if (
                        decl is not e
                        and "::" not in raw
                        and any(
                            x.get("name") == raw for x in idx.children[self.body["id"]]
                        )
                    ):
                        raise Unresolved("shadowed_argument")
                    todo.append(idx.lookup(context, raw))
                elif local:
                    # Preserve the expression as an opaque dependency. Never
                    # simplify arithmetic or claim equality of computed values.
                    roots.add((name, tokens))
                else:
                    raise Unresolved("computed_parameter")
        if len(values) > 1:
            raise Unresolved("conflicting_literals")
        if values:
            if any(expr for _, expr in roots):
                raise Unresolved("multiple_value_sources")
            return "literal", next(iter(values))
        if not roots:
            raise Unresolved("unbound_or_cycle")
        return "feature", _one(list(roots), "ambiguous_subject")

    def comparison(self):
        idx = self.index
        expr = _one(
            [
                e
                for e in idx.children[self.body["id"]]
                if e["kind"].endswith("Expression")
            ],
            "no_single_predicate",
        )
        self.support.append(("predicate", _line(expr)))
        match = _COMPARISON.fullmatch(_compact(idx.tokens(expr)))
        if not match:
            raise Unresolved("unsupported_predicate")
        left, op, right = match.groups()
        a, b = self.resolve(left), self.resolve(right)
        if a[0] == "literal":
            a, b, op = b, a, _REVERSE[op]
        if a[0] != "feature":
            raise Unresolved("constant_comparison")
        symbolic = b[0] == "feature"
        if symbolic:
            if a[1][0] == b[1][0]:
                raise Unresolved("same_operand")
            if op in (">", ">=") or (op in ("==", "!=") and a[1][0] > b[1][0]):
                a, b, op = b, a, _REVERSE[op]
        return {
            "subject": a[1][0],
            "subject_signature": self.signature(a[1]),
            "operator": op,
            "limit": b[1][0] if symbolic else b[1],
            "limit_signature": self.signature(b[1]) if symbolic else None,
            "support": list(dict.fromkeys(self.support)),
        }

    def signature(self, root):
        subject = _one(
            [
                e
                for e in self.index.children[self.owner["id"]]
                if e.get("qualified_name") == root[0]
            ],
            "ambiguous_subject",
        )
        types = tuple(
            sorted(
                t["name"]
                for t in subject.get("types", [])
                if not t.get("implied") and t.get("name")
            )
        )
        return subject["kind"], types, subject.get("multiplicity"), root[1]


def trace_limits(graph, source):
    """Produce local witnesses. Partial graph evidence is tagged by the caller."""
    idx = _Index(graph, source)
    rows = []
    for e in idx.entities.values():
        if e["kind"] not in {"AssertConstraintUsage", "ConstraintUsage"}:
            continue
        owner = idx.entities.get(e.get("owner_id"), {})
        role = "assert"
        if e["kind"] == "ConstraintUsage":
            if owner.get("kind") not in {"RequirementDefinition", "RequirementUsage"}:
                continue
            start = (e.get("location") or {}).get("offset", 0)
            if _tokens(idx.encoded[: 2 * start].decode("utf-16-le"))[-1:] != [
                "require"
            ]:
                continue
            role = "require"
        row = {
            "scope": owner.get("qualified_name"),
            "role": role,
            "line": _line(e),
            "usage": e.get("qualified_name"),
        }
        try:
            idx.qname(owner)
            if role == "assert" and idx.tokens(e)[:2] != ["assert", "constraint"]:
                raise Unresolved("unsupported_assertion")
            row.update(_Use(idx, e, owner).comparison())
        except Unresolved as exc:
            row["unknown"] = str(exc)
        rows.append(row)
    return rows


def compare_limits(old, new, *, complete):
    """Cancel equal scoped predicates as a multiset without pairing arbitrary replacements."""

    def key(row):
        return tuple(
            row[k]
            for k in (
                "scope",
                "role",
                "subject",
                "subject_signature",
                "operator",
                "limit",
                "limit_signature",
            )
        )

    pending = defaultdict(list)
    for row in new:
        if "unknown" not in row:
            pending[key(row)].append(row)
    result = {
        "both_valid": complete,
        "same_witness": [],
        "no_longer_observed": [],
        "newly_observed": [],
    }
    for row in old:
        if "unknown" in row:
            continue
        bucket = pending[key(row)]
        if bucket:
            result["same_witness"].append({"before": row, "after": bucket.pop()})
        else:
            result["no_longer_observed"].append(row)
    result["newly_observed"] = [r for rows in pending.values() for r in rows]
    return result


def match_demands(clauses, limits, facts):
    """Upgrade only a complete, scoped clause with an exact asserted witness."""
    for row in clauses.values():
        if row["projection"] != "constraint_inequality":
            continue
        check = row["checks"][0]
        demand = _DEMAND.fullmatch(row["clause"].strip().rstrip("."))
        if not demand and not re.fullmatch(_NUMBER, check["right"]):
            continue
        row.update(status="unverifiable", reason="no_unique_scoped_limit")
        if not demand:
            continue
        owners = [q for q in facts.identities if q.split("::")[-1] == demand["owner"]]
        if len(owners) != 1:
            continue
        unit = demand["unit"] or demand["bracket"]
        subject = owners[0] + "::" + demand["left"]
        op = _OP_MAP[demand["op"].lower()]
        expected = demand["right"] + (f"[{unit}]" if unit else "")
        if re.fullmatch(_NAME, expected):
            expected = owners[0] + "::" + expected
            if op in (">", ">=") or (op in ("==", "!=") and subject > expected):
                subject, expected, op = expected, subject, _REVERSE[op]
        matches = [
            r
            for r in limits
            if "unknown" not in r
            and r["role"] == "assert"
            and r["scope"] == owners[0]
            and r["subject"] == subject
            and r["operator"] == op
            and r["limit"] == expected
        ]
        if len(matches) == 1:
            row.update(
                status="covered",
                reason="scoped_assertion_witness",
                limit_witness=matches[0],
            )
