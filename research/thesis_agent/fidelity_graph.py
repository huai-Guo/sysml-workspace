"""Observable authored facts only. A changed fact is never a semantic verdict."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from research.thesis_agent.patch_engine import _strip_comments_and_strings
from research.thesis_agent.structural_evidence import _parse_multiplicity, _source_text

COVERAGE = "authored_elements_and_semantic_relationships"
_LINKS = {
    "ConnectionUsage",
    "InterfaceUsage",
    "AllocationUsage",
    "BindingConnectorAsUsage",
    "FlowUsage",
    "SuccessionFlowUsage",
    "SuccessionAsUsage",
    "TransitionUsage",
    "SatisfyRequirementUsage",
    "ConnectionDefinition",
    "InterfaceDefinition",
}
_SPECIALIZATIONS = {
    "Redefinition",
    "Subsetting",
    "Subclassification",
    "FeatureTyping",
    "ConjugatedPortTyping",
}
_MARKERS = re.compile(r":>>|\b(?:redefines|first|then|assert|require)\b")
_TOKEN = re.compile(
    r"""//[^\n]*|/\*.*?\*/|'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|\w+|::|<=|>=|==|!=|[^\s]""",
    re.DOTALL,
)


def markers(source):
    """Fallback for parser recovery. Count spellings, never infer legal edges."""
    masked = _strip_comments_and_strings(source)
    result = defaultdict(list)
    for line, text in enumerate(masked.splitlines(), 1):
        for m in _MARKERS.finditer(text):
            token = m.group()
            result["redefines" if token == ":>>" else token].append(line)
    return dict(result)


def _tokens(text):
    return [t for t in _TOKEN.findall(text) if not t.startswith(("//", "/*"))]


def _constraint(text):
    # Keep quoted operands intact. Normalize only a single elementary comparison.
    tokens = _tokens(text)
    if tokens and tokens[-1] == ";":
        tokens.pop()
    if len(tokens) >= 5 and tokens[-5] == "{" and tokens[-1] == "}":
        x, op, y = tokens[-4:-1]
        if op in (">", ">="):
            tokens[-4:-1] = [y, "<" if op == ">" else "<=", x]
    return tuple(tokens)


@dataclass
class Facts:
    # Multiset per (family, qualified owner, optional qualified declaration).
    # Locations are witnesses only. Pilot IDs and line numbers are revision-local.
    rows: dict = field(default_factory=lambda: defaultdict(list))
    skipped: Counter = field(default_factory=Counter)
    identities: dict = field(default_factory=dict)

    def add(self, family, owner, name, value, entity):
        line = (entity.get("location") or {}).get("line")
        if not owner or not line or not value:
            self.skipped[family] += 1
            return
        self.rows[family, owner, name or ""].append((value, line))


def project(graph, source):
    result = Facts()
    encoded = source.encode("utf-16-le")
    entities = {e["id"]: e for e in graph["entities"]}
    counts = Counter(e.get("qualified_name") for e in entities.values())

    def unique(entity):
        q = entity.get("qualified_name")
        return q if q and counts[q] == 1 else None

    def owner(entity):
        return unique(entities.get(entity.get("owner_id"), {}))

    # Pilot emits one spoke per target under the same semantic_id for an
    # n-ary link. Never match spokes across connectors or across revisions.
    chains, groups = defaultdict(list), defaultdict(list)
    for rel in graph.get("relations", []):
        kind = rel["kind"]
        src, dst = rel.get("source") or {}, rel.get("target") or {}
        if kind == "FeatureChaining" and src.get("id"):
            chains[src["id"]].append(dst)
        elif kind in _LINKS and rel.get("semantic_id"):
            groups[rel["semantic_id"]].append(rel)
        elif kind in _SPECIALIZATIONS:
            ent = entities.get(src.get("id"), {})
            name = unique(ent)
            target = (
                dst.get("name")
                if dst.get("external")
                else unique(entities.get(dst.get("id"), {}))
            )
            if not name or not target:
                result.skipped[kind] += 1
                continue
            result.add(kind, owner(ent), name, (ent["kind"], target), ent)

    def endpoint(ref):
        parts = chains.get(ref.get("id"), [ref])
        return tuple(unique(entities.get(p.get("id"), {})) for p in parts)

    for key, ent in entities.items():
        kind = ent["kind"]
        name, scope = unique(ent), owner(ent)
        parent = entities.get(ent.get("owner_id"), {})
        if (
            scope
            and parent.get("kind", "").endswith("Usage")
            and (kind.startswith("Literal") or kind.endswith("Expression"))
        ):
            # FeatureValue is not an exported Pilot relation. Only admit
            # expressions directly owned by a declaration with a value operator.
            loc = ent.get("location") or {}
            start = (parent.get("location") or {}).get("offset")
            stop = loc.get("offset")
            if start is not None and stop is not None:
                header = _tokens(
                    encoded[2 * start : 2 * stop].decode("utf-16-le", errors="ignore")
                )
                if header and header[-1] in {"=", "default"}:
                    operator = "default" if "default" in header[-2:] else "="
                    body = _tokens(_source_text(ent, encoded))
                    if body:
                        result.add(
                            "feature_value",
                            owner(parent),
                            scope,
                            (operator, tuple(body)),
                            ent,
                        )
        if ent.get("qualified_name") and not name:
            result.skipped["ambiguous_name"] += 1
            continue
        if name:
            result.identities[name] = (scope, kind)
        if name and (kind.endswith(("Definition", "Usage")) or kind == "Feature"):
            result.add("declaration", scope, name, (kind,), ent)
            if ent.get("multiplicity"):
                bounds = _parse_multiplicity(ent["multiplicity"])
                result.add("multiplicity", scope, name, bounds, ent)
            if ent.get("direction"):
                result.add("direction", scope, name, (ent["direction"],), ent)
        if kind in {"AssertConstraintUsage", "ConstraintUsage", "ConstraintDefinition"}:
            body = _constraint(_source_text(ent, encoded))
            if body:
                role = kind
                if kind == "ConstraintUsage":
                    # Pilot places the requirement membership keyword outside the usage.
                    start = ent["location"]["offset"] * 2
                    prefix = encoded[:start].decode("utf-16-le", errors="ignore")
                    clean = _strip_comments_and_strings(prefix)
                    membership = re.search(r"\b(require|assume)\s*$", clean)
                    if membership:
                        role = membership[1]
                result.add("constraint", scope, name, (role, body), ent)
            else:
                result.skipped["constraint"] += 1
        if kind not in _LINKS:
            continue
        edges = groups.get(key)
        if not edges:
            result.skipped[kind] += 1
            continue
        start = endpoint(edges[0].get("source") or {})
        ends = [start, *(endpoint(e.get("target") or {}) for e in edges)]
        if any(not all(path) for path in ends) or any(
            endpoint(e.get("source") or {}) != start for e in edges[1:]
        ):
            result.skipped[kind] += 1
            continue
        if kind == "BindingConnectorAsUsage":
            ends.sort()
        # Preserve role order, including for typed connections. Swapping ends
        # can be harmless, but assuming commutativity would hide role changes.
        result.add(kind, scope, name, tuple(ends), ent)
    return result


def changes(before, after):
    """Match identical facts first, including duplicates, before reporting edits."""

    def unmatched(rows, other):
        common = Counter(v for v, _ in other)
        out = []
        for value, line in rows:
            if common[value]:
                common[value] -= 1
            else:
                out.append({"value": value, "line": line})
        return out

    for key in sorted(before.rows.keys() | after.rows.keys()):
        a, b = before.rows.get(key, []), after.rows.get(key, [])
        removed, added = unmatched(a, b), unmatched(b, a)
        if removed or added:
            family, owner, name = key
            same_scope = owner in before.identities and before.identities[
                owner
            ] == after.identities.get(owner)
            same_name = name in before.identities and before.identities[
                name
            ] == after.identities.get(name)
            # An unchanged scope alone only anchors an anonymous group, not
            # one particular anonymous link. Never pair edits by list index.
            anchored = same_scope and (same_name if name else True)
            yield {
                "family": family,
                "owner": owner,
                "name": name,
                "anchored": anchored,
                "removed": removed,
                "added": added,
            }
