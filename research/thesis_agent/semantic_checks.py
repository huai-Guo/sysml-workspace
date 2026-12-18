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
from research.thesis_agent.structural_evidence import (
    _OP_MAP,
    _RE_INEQUALITY,
    _parse_multiplicity,
    _source_text,
)

# Strictly grammatical English stopwords (articles, prepositions, auxiliaries,
# quantifiers, and generic prose adjectives — never domain/SysML feature names
# like `component`, `element`, `mass`, `vehicle`, `engine`, or `count`).
_GRAMMAR_STOPWORDS = {
    "an", "and", "another", "any", "are", "as", "at", "be", "both", "by",
    "can", "could", "each", "either", "every", "false", "first", "for",
    "from", "has", "have", "in", "into", "is", "it", "its", "may", "must",
    "neither", "no", "none", "not", "null", "of", "on", "one", "only", "or",
    "other", "same", "second", "shall", "should", "some", "such", "that",
    "the", "their", "then", "there", "these", "third", "this", "those",
    "three", "to", "true", "two", "four", "five", "six", "seven", "eight",
    "nine", "ten", "zero", "using", "via", "when", "where", "which", "while",
    "who", "whose", "will", "with", "within", "without", "would", "also",
    "well", "own", "owned", "new", "all",
    # Generic English modifiers that cannot stand alone as a SysML identifier
    "abstract", "analytical", "arbitrary", "baseline", "behavioral",
    "bidirectional", "bounded", "concrete", "concurrent", "conjugated",
    "constant", "continuous", "corresponding", "default", "derived",
    "direct", "directional", "dynamic", "exact", "explicit", "external",
    "final", "formal", "functional", "general", "generic", "individual",
    "initial", "internal", "local", "logical", "matching", "mating",
    "maximum", "minimum", "multiple", "named", "nested", "operational",
    "optional", "overall", "parallel", "physical", "private", "protected",
    "public", "readonly", "reusable", "reversed", "sequential", "simple",
    "single", "specific", "standalone", "standard", "static", "strict",
    "structural", "typed", "unbounded", "unidirectional", "unique",
}
# Additional prose meta-nouns and article "a" rejected only in unprefixed slots
# (allowed when preceded by an explicit keyword like `instance a` or inside a
# dotted path like `l.component` or `f.a`).
_FREE_ONLY_STOPWORDS = {
    "action", "actions", "activity", "analysis", "assembly", "attribute",
    "attributes", "behavior", "behaviors", "block", "blocks", "branch",
    "branches", "calc", "calculation", "calculations", "component",
    "components", "concern", "concerns", "connection", "connections",
    "connector", "connectors", "constraint", "constraints", "context", "data",
    "definition", "definitions", "domain", "element", "elements", "end",
    "ends", "entity", "entities", "event", "events", "feature", "features",
    "file", "flow", "flows", "group", "in", "inout", "input", "inputs",
    "instance", "instances", "interface", "interfaces", "item", "items",
    "kind", "limit", "link", "links", "machine", "machines", "member",
    "members", "message", "messages", "metadata", "method", "model", "module",
    "namespace", "node", "nodes", "objective", "occurrence", "occurrences",
    "operation", "operations", "out", "output", "outputs", "package",
    "packages", "parameter", "parameters", "parent", "part", "parts", "path",
    "plan", "port", "ports", "process", "property", "properties", "quantity",
    "quantities", "reference", "references", "relation", "relations",
    "rendering", "requirement", "requirements", "result", "results", "role",
    "roles", "rule", "rules", "scope", "sequence", "signal", "signals",
    "snapshot", "source", "specification", "state", "states", "step", "steps",
    "study", "sub", "subject", "subsystem", "system", "target", "threshold",
    "time", "timeslice", "transition", "transitions", "trigger", "triggers",
    "type", "types", "unit", "units", "usage", "usages", "value", "values",
    "variant", "view", "viewpoint", "workflow",
}
_UNIT_ALIAS = {
    "kg": "kg",
    "kilogram": "kg",
    "kilograms": "kg",
    "g": "g",
    "gram": "g",
    "grams": "g",
    "mm": "mm",
    "millimeter": "mm",
    "millimeters": "mm",
    "m": "m",
    "meter": "m",
    "meters": "m",
    "s": "s",
    "sec": "s",
    "second": "s",
    "seconds": "s",
    "km": "km",
    "lb": "lb",
    "pounds": "lb",
    "mph": "mph",
    "mpg": "mpg",
    "hp": "hp",
}
_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_PATH_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$")
_ID = r"[A-Za-z_][A-Za-z0-9_]*"
_PTH = rf"{_ID}(?:\.{_ID})*"
_NLP_OP_MAP = {
    **_OP_MAP,
    "<=": "<=",
    ">=": ">=",
    "==": "==",
    "!=": "!=",
    "<": "<",
    ">": ">",
    "less than or equal to": "<=",
    "greater than or equal to": ">=",
    "strictly less than": "<",
    "strictly greater than": ">",
    "at most": "<=",
    "at least": ">=",
    "less than": "<",
    "greater than": ">",
    "below": "<",
    "above": ">",
    "equals": "==",
    "equal to": "==",
}
_NLP_OP_PAT = (
    r"<=|>=|==|!=|<|>|"
    r"less\s+than\s+or\s+equal\s+to|greater\s+than\s+or\s+equal\s+to|"
    r"strictly\s+less\s+than|strictly\s+greater\s+than|"
    r"at\s+most|at\s+least|less\s+than|greater\s+than|"
    r"below|above|equal\s+to|equals"
)
_CLAUSE = r"(?:[^.;]|\.[A-Za-z_])"
_RE_SCOPED_INEQ = re.compile(
    rf"\bIn\s+(?P<owner>{_ID}),\s+{_RE_INEQUALITY.pattern}"
    rf"(?:\s+(?P<unit>[A-Za-z_][\w:]*)|\s*\[(?P<bracket>[A-Za-z_][\w:]*)\])?",
    re.ASCII | re.IGNORECASE,
)
_RE_REQ_CONSTRAINT = re.compile(
    rf"\brequirement(?:\s+type)?\s+(?:named\s+)?(?P<owner>{_ID})\b{_CLAUSE}{{0,200}}?"
    rf"\brequired\s+constraint\s+stating\s+that\s+(?:the\s+)?(?:attribute\s+)?(?P<left>{_ID})\s+"
    rf"(?:must|shall)\s+(?:be\s+|remain\s+)?(?P<op>{_NLP_OP_PAT})\s+"
    rf"(?P<right>{_NUMBER}|{_ID})"
    rf"(?:\s+(?P<unit>[A-Za-z_][\w:]*)|\s*\[(?P<bracket>[A-Za-z_][\w:]*)\])?",
    re.ASCII | re.IGNORECASE,
)
_RE_ASSERT_CONSTRAINT = re.compile(
    rf"\b(?:item|part|component|block|constraint)(?:\s+type)?\s+(?:named\s+)?(?P<owner>{_ID})\b"
    rf"{_CLAUSE}{{0,200}}?\b(?:enforces?\s+an?\s+asserted\s+constraint|asserts?\s+constraint)"
    rf"(?:{_CLAUSE}{{0,80}}?\.\s+That\s+constraint)?{_CLAUSE}{{0,140}}?"
    rf"(?:specifying|requiring|stating)\s+that\s+(?:the\s+)?(?:attribute\s+)?(?P<left>{_ID})"
    rf"(?:\s+of\s+(?:the\s+)?\w+)?\s+(?:must|shall)\s+(?:be\s+|remain\s+)?(?P<op>{_NLP_OP_PAT})\s+"
    rf"(?P<right>{_NUMBER}|{_ID})"
    rf"(?:\s+(?P<unit>[A-Za-z_][\w:]*)|\s*\[(?P<bracket>[A-Za-z_][\w:]*)\])?",
    re.ASCII | re.IGNORECASE,
)
_RE_FLOW_FROM_TO = re.compile(
    rf"(?:\b(?P<scope>{_ID})\s+(?:routes|establishes|defines)\s+(?:an?\s+)?)?"
    rf"(?:(?:sequential|data|item|signal|continuous|unidirectional|direct|internal|explicit)\s+)*"
    rf"flow(?:s|ing)?\s+(?:(?:of\s+{_ID}\s+|transfers?\s+(?:items?\s+)?|routes?\s+[\w,\s]{{0,60}}?\s+))?"
    rf"from\s+(?P<a>{_PTH})\s+(?:directly\s+)?(?:to|into)\s+(?P<b>{_PTH})\b",
    re.ASCII | re.IGNORECASE,
)
_RE_FLOW_ROUTING = re.compile(
    rf"\brouting\s+[A-Za-z0-9_,\s]{{1,70}}?\s+from\s+(?P<a>{_PTH})\s+(?:directly\s+)?to\s+(?P<b>{_PTH})\b",
    re.ASCII | re.IGNORECASE,
)
_RE_FLOW_TRANSFER = re.compile(
    rf"\bflow(?:s)?\s+transfer(?:s|ring)?\s+(?P<a>{_PTH})\s+(?:directly\s+)?(?:to|into)\s+"
    rf"(?:(?:input|output|port|parameter)\s+(?P<fb>{_ID})\s+of\s+(?:(?:action|part|component|block|state)\s+)?(?P<ob>{_ID})|(?P<b>{_PTH}))"
    rf"(?:\s+and\s+(?P<a2>{_PTH})\s+(?:directly\s+)?(?:to|into)\s+"
    rf"(?:(?:input|output|port|parameter)\s+(?P<fb2>{_ID})\s+of\s+(?:(?:action|part|component|block|state)\s+)?(?P<ob2>{_ID})|(?P<b2>{_PTH})))?\b",
    re.ASCII | re.IGNORECASE,
)
_RE_CONNECT_TO = re.compile(
    rf"\bconnect(?:s|ing)?\s+(?P<a>{_PTH})\s+(?:directly\s+)?to\s+(?P<b>{_PTH})"
    rf"(?:\s+using\s+an?\s+(?P<iface>interface)\b)?",
    re.ASCII | re.IGNORECASE,
)
_RE_CONNECT_PORTS_ON = re.compile(
    rf"(?:\b(?P<iface>interface)\s+(?:connector\s+{_ID}\s+(?:of\s+type\s+{_ID}\s+)?)?links?|"
    rf"\blinks?\s+from)\s+port\s+(?P<pa>{_ID})\s+on\s+(?P<oa>{_ID})\s+(?:directly\s+)?to\s+"
    rf"port\s+(?P<pb>{_ID})\s+on\s+(?P<ob>{_ID})\b",
    re.ASCII | re.IGNORECASE,
)
_RE_CONNECT_BETWEEN = re.compile(
    rf"\b(?:structural\s+)?connection(?:\s+and\s+an?\s+\w+\s+binding)?\s+between\s+"
    rf"(?P<a>{_PTH})\s+and\s+(?P<b>{_PTH})\b",
    re.ASCII | re.IGNORECASE,
)
_RE_ALLOC_TO = re.compile(
    rf"(?:\bIn\s+(?P<scope>{_ID}),\s+)?"
    rf"\b(?:allocat(?:e|es|ing)|direct\s+allocation\s+from)\s+(?P<a>{_PTH})\s+to\s+(?P<b>{_PTH})\b",
    re.ASCII | re.IGNORECASE,
)
_RE_BIND_TO = re.compile(
    rf"(?:\bIn\s+(?P<scope>{_ID}),\s+)?"
    rf"(?:\bbind(?:s|ing)?\s+(?P<a>{_PTH})\s+(?:directly\s+)?(?:to|with|=)\s+(?P<b>{_PTH})\b|"
    rf"\b(?:equivalence\s+)?binding\s+between\s+(?P<a2>{_PTH})\s+and\s+(?P<b2>{_PTH})\b)",
    re.ASCII | re.IGNORECASE,
)
_RE_INTERNAL_BIND = re.compile(
    rf"\b(?P<scope>{_ID})\s+internally\s+binding\s+(?:the\s+)?(?:[a-z]+\s+)?"
    rf"(?P<fa>{_ID})\s+of\s+(?P<oa>{_ID})\s+to\s+(?:its\s+)?(?:local\s+)?"
    rf"(?P<ob>{_ID})\s+(?P<fb>{_ID})\b",
    re.ASCII | re.IGNORECASE,
)
_RE_MULT_EXACT = re.compile(
    rf"\b(?:instance|part|attribute|port|item|component|feature|sub-?part)\s+(?P<feat>{_ID})"
    rf"(?:\s+of\s+(?:type\s+)?{_ID})?\s+(?:has\s+an?\s+exact\s+multiplicity\s+of|holds\s+exactly)\s+(?P<n>\d+)\b",
    re.ASCII | re.IGNORECASE,
)
_RE_MULT_RANGE = re.compile(
    rf"\b(?:instance|part|attribute|port|item|component|feature|sub-?part|rendering|abstract)\s+(?P<feat>{_ID})"
    rf"(?:\s+of\s+(?:type\s+)?{_ID})?\s*"
    rf"(?:(?:ranges\s+from|with\s+multiplicity)\s+(?P<lo>\d+)\s+(?:to|\.\.)\s+(?P<hi>\d+|\*)|"
    rf"\(\s*(?:multiplicity\s+)?(?P<lo2>\d+)\s+(?:to|\.\.)\s+(?P<hi2>\d+|\*)\s*\))",
    re.ASCII | re.IGNORECASE,
)
_RE_MULT_PAIR_PAREN = re.compile(
    rf"\b(?:subcollections?|parts?|attributes?|ports?|items?|features?)\s+"
    rf"(?P<f1>{_ID})\s+and\s+(?P<f2>{_ID})\s*\(\s*(?:multiplicity\s+)?(?P<lo>\d+)\s+(?:to|\.\.)\s+(?P<hi>\d+|\*)\s*\)",
    re.ASCII | re.IGNORECASE,
)
_RE_MULT_UNBOUNDED = re.compile(
    rf"\b(?:instance|part|attribute|port|item|component|feature)\s+(?P<feat>{_ID})"
    rf"(?:\s+of\s+(?:type\s+)?{_ID})?\s+"
    rf"(?:(?:requires|holds)\s+at\s+least\s+(?P<lo>\d+)\s+(?:units\s+)?with\s+no\s+upper\s+bound|"
    rf"(?P<any>allows\s+any\s+arbitrary\s+count))\b",
    re.ASCII | re.IGNORECASE,
)
_RE_MULT_ZERO_OR_MORE_OWNER = re.compile(
    rf"\b(?:requirement|calc(?:ulation)?|part|component|view)(?:\s+type)?\s+(?P<scope>{_ID})\b(?P<body>[^.]+)",
    re.ASCII | re.IGNORECASE,
)
_RE_MULT_ZERO_OR_MORE_ITEM = re.compile(
    rf"\b(?:assumes|requires|frames|nests|accepts)\s+(?:an?\s+unbounded\s+multiplicity\s+of\s+)?"
    rf"zero\s+or\s+more\s+(?:instances\s+of\s+)?"
    rf"(?:constraint|concern|sub-?views?|component\s+mass\s+values\s+in|part|attribute|item)\s+(?P<feat>{_ID})\b",
    re.ASCII | re.IGNORECASE,
)
_RE_MULT_BRACKET_SCOPED = re.compile(
    rf"\b(?P<feat>{_ID})\s*\[\s*(?P<lo>\d+|\*)\s*(?:\.\.\s*(?P<hi>\d+|\*))?\s*\]",
    re.ASCII,
)
_RE_INVOKE_LIST = re.compile(
    rf"\b(?P<scope>{_ID})(?:\s+of\s+type\s+{_ID})?\s+"
    rf"(?:(?:routes|includes|contains|holds|defines|targets|evaluates){_CLAUSE}{{0,120}}?(?:,\s+|\s+and\s+))?"
    rf"(?:performs?|executes?|invokes?|calls?)\s+"
    rf"(?:the\s+)?(?:nested\s+)?(?:continuous\s+state-space\s+dynamics\s+)?"
    rf"(?:actions?|calcs?|calculations?|operations?|study)\s+"
    rf"(?P<c1>{_ID})(?:\s*\([^)]*\))?(?:\s+and\s+(?P<c2>{_ID}))?\b",
    re.ASCII,
)
_RE_INVOKE_DIRECT = re.compile(
    rf"\b(?:(?:calculation|calc|analysis|verification|component|part|context|action)\s+(?:instance\s+)?)?"
    rf"(?P<scope>{_ID})(?:\s+assembly)?\s+(?:invokes|executes)\s+(?P<callee>{_ID})\b",
    re.ASCII,
)
_RE_INVOKE_IN = re.compile(
    rf"\bIn\s+(?P<scope>{_ID}),\s+(?:must\s+|shall\s+)?(?:invoke|call|perform)\s+"
    rf"(?:action\s+|calc\s+)?(?P<callee>{_ID})\b",
    re.ASCII | re.IGNORECASE,
)
_RE_ORDER_PERFORM = re.compile(
    rf"\b(?P<scope>{_ID})\s+(?:performing|executing)\s+(?P<a1>{_ID})\s+(?:then|followed\s+by)\s+(?P<a2>{_ID})\b",
    re.ASCII,
)
_RE_ORDER_IN = re.compile(
    rf"\bIn\s+(?P<scope>{_ID}),\s+first\s+(?P<a1>{_ID})\s+(?:then|followed\s+by)\s+(?P<a2>{_ID})\b",
    re.ASCII | re.IGNORECASE,
)
_RE_ORDER_SEQ = re.compile(
    rf"\b(?:component|part|action|block|workflow)\s+(?P<scope>{_ID})\b{_CLAUSE}{{0,200}}?"
    rf"\benforces?\s+(?:temporal\s+)?sequencing\s+from\s+(?P<a1>{_ID})\s+to\s+(?P<a2>{_ID})\b",
    re.ASCII | re.IGNORECASE,
)
_RE_TRANS_TRIGGER = re.compile(
    rf"\b(?P<src>{_ID})\s+transitions?\s+to\s+(?P<dst>{_ID})\s+when\s+triggered\s+by\s+"
    rf"(?:signal\s+{_ID}\s+of\s+)?(?P<trig>{_ID})\b",
    re.ASCII,
)
_RE_TRANS_FROM_UPON = re.compile(
    rf"\btransition(?:ing|s)?\s+from\s+(?P<src>{_PTH})\s+(?:upon|on)\s+(?:an?\s+)?"
    rf"(?P<trig>{_ID})\s+trigger\s+to\s+(?P<dst>{_PTH})\b",
    re.ASCII,
)
_RE_TRANS_MOVES = re.compile(
    rf"\btransition\s+{_ID}\s+moves?\s+from\s+(?P<src>{_PTH})\s+to\s+(?P<dst>{_PTH})\b",
    re.ASCII | re.IGNORECASE,
)
_RE_TRANS_FROM_TO_STATE = re.compile(
    rf"\btriggers?\s+a\s+transition\s+from\s+(?P<src>{_ID})\s+to\s+(?:the\s+)?(?P<dst>{_ID})\s+state\b",
    re.ASCII | re.IGNORECASE,
)
_RE_TRANS_LINKS = re.compile(
    rf"\b(?:composite\s+)?state\s+(?P<scope>{_ID})\s+links?\s+(?P<src>{_PTH})\s+to\s+(?P<dst>{_PTH})\s+via\s+transition\b",
    re.ASCII | re.IGNORECASE,
)

_RELATION_KINDS = {
    "BindingConnectorAsUsage",
    "AllocationUsage",
    "FlowUsage",
    "SuccessionFlowUsage",
    "ConnectionUsage",
    "InterfaceUsage",
}
_COMPATIBLE_RELATION_KINDS: dict[str, set[str]] = {
    "BindingConnectorAsUsage": {"BindingConnectorAsUsage"},
    "AllocationUsage": {"AllocationUsage"},
    "FlowUsage": {"FlowUsage", "SuccessionFlowUsage"},
    "SuccessionFlowUsage": {"SuccessionFlowUsage"},
    "ConnectionUsage": {"ConnectionUsage", "InterfaceUsage"},
    "InterfaceUsage": {"InterfaceUsage"},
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
    scope_name = spec.get("scope")
    expected_kind = spec["kind"]
    a, b = spec["endpoints"]
    directed = spec.get("directed", expected_kind in _DIRECTED_RELATIONS)

    owner_q: str | None = None
    if scope_name is not None:
        owner = _resolve_unique_scope(graph["entities"], scope_name)
        if owner is None:
            return _verdict(
                spec_id, "relation", "unknown", "ambiguous_or_missing_scope"
            )
        owner_q = owner["qualified_name"]
    flow_items = _flow_item_leaves(graph)

    scoped_links: list[dict[str, Any]] = []
    for (kind, row_owner, name), entries in facts.rows.items():
        if kind not in _RELATION_KINDS:
            continue
        if owner_q is not None and row_owner != owner_q:
            continue
        for ends, line in entries:
            alt_ends = [ends]
            if (
                kind in {"FlowUsage", "SuccessionFlowUsage"}
                and (kind, line) in flow_items
            ):
                s_item, t_item = flow_items[(kind, line)]
                if len(ends) == 2:
                    s_full = (*ends[0], s_item)
                    t_full = (*ends[1], t_item)
                    alt_ends.extend(
                        [
                            (s_full, ends[1]),
                            (ends[0], t_full),
                            (s_full, t_full),
                        ]
                    )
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

    # 1. Look for compatible kind + endpoint + direction match
    accepted_kinds = _COMPATIBLE_RELATION_KINDS.get(expected_kind, {expected_kind})
    exact_hits = []
    reversed_same_kind = []
    wrong_kind_hits = []
    for link in scoped_links:
        view = {k: v for k, v in link.items() if k != "alt_ends"}
        if link["kind"] in accepted_kinds:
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
        # A connection may be explicitly typed by an InterfaceDefinition.
        # Neither its surface kind nor the type alone proves the entire contract.
        if expected_kind == "InterfaceUsage":
            interface_ids = {e["id"] for e in graph["entities"] if e["kind"] == "InterfaceDefinition"}
            named = {hit["name"] for hit in wrong_kind_hits
                     if hit["kind"] == "ConnectionUsage" and hit["name"]}
            if any(e["kind"] == "ConnectionUsage" and e.get("qualified_name") in named
                   and any(not t.get("implied") and t.get("id") in interface_ids
                           for t in e.get("types") or []) for e in graph["entities"]):
                return _verdict(spec_id, "relation", "unknown", "interface_typed_connection")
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
    scope_name = spec.get("scope")
    expected_bounds = tuple(spec["bounds"])
    if scope_name is not None:
        owner = _resolve_unique_scope(graph["entities"], scope_name)
        if owner is None:
            return _verdict(
                spec_id, "multiplicity", "unknown", "ambiguous_or_missing_scope"
            )
        children = [
            e
            for e in graph["entities"]
            if e.get("owner_id") == owner["id"] and e.get("name") == spec["feature"]
        ]
    else:
        children = [
            e
            for e in graph["entities"]
            if e.get("name") == spec["feature"]
            and e["kind"].endswith("Usage")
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

    # Arithmetic in a named behavior's own implementation does not show
    # that the enclosing scope substituted an expression for that behavior.
    if any(n["kind"] in {"ActionUsage", "CalculationUsage"} and n.get("name") == callee
           for n in descendants):
        return _verdict(spec_id, "invocation", "unknown", "named_behavior_without_call_witness")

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
    scope_name = spec.get("scope")
    owner_id: str | None = None
    if scope_name is not None:
        owner = _resolve_unique_scope(graph["entities"], scope_name)
        if owner is None:
            return _verdict(
                spec_id, "transition", "unknown", "ambiguous_or_missing_scope"
            )
        owner_id = owner["id"]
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
        if owner_id is not None and sem.get("owner_id") != owner_id:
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


def _is_declared_ident(tok: str | None) -> bool:
    """Identifier appearing in an explicitly keyword-introduced slot (allows `a`, `component`, etc.)."""
    if not tok or not _IDENT_RE.fullmatch(tok):
        return False
    return tok.lower() not in _GRAMMAR_STOPWORDS


def _is_code_ident(tok: str | None) -> bool:
    """Identifier appearing in an unprefixed slot (rejects prose meta-nouns and lowercase article `a`)."""
    if not tok or tok == "a" or not _IDENT_RE.fullmatch(tok):
        return False
    low = tok.lower()
    return low not in _GRAMMAR_STOPWORDS and low not in _FREE_ONLY_STOPWORDS


def _is_code_path(tok: str | None) -> bool:
    if not tok or not _PATH_RE.fullmatch(tok):
        return False
    parts = tok.split(".")
    if len(parts) == 1:
        return _is_code_ident(parts[0])
    # Dotted path: every segment must be a declared ident (e.g. `l.component`, `f.a`, `p.assembly.element`)
    return all(_is_declared_ident(p) for p in parts)


def _normalize_unit(raw_unit: str | None) -> str | None:
    if not raw_unit:
        return None
    mapped = _UNIT_ALIAS.get(raw_unit.lower())
    if mapped is not None:
        return mapped
    if re.fullmatch(r"[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*", raw_unit):
        low = raw_unit.lower()
        if low not in _GRAMMAR_STOPWORDS and low not in _FREE_ONLY_STOPWORDS:
            return raw_unit
    return None


def extract_semantic_specs(requirement_prompt: str) -> list[dict[str, Any]]:
    """Deterministically extract structured semantic specs from natural-language text.

    Depends strictly on `requirement_prompt` (never inspects candidate or reference
    models, sample IDs, or model names). Conservative identifier filtering prevents
    English prose words from becoming false specifications.
    """
    text = (requirement_prompt or "").strip()
    if not text:
        return []

    specs: list[dict[str, Any]] = []
    seen: set[str] = set()

    def _add(spec: dict[str, Any]) -> None:
        sid = spec["id"]
        if sid not in seen:
            seen.add(sid)
            specs.append(spec)

    # 1. Relations: internal binding, explicit bind, allocate, flow, interface/connect
    for m in _RE_INTERNAL_BIND.finditer(text):
        scope, oa, fa, ob, fb = (
            m.group("scope"),
            m.group("oa"),
            m.group("fa"),
            m.group("ob"),
            m.group("fb"),
        )
        if (
            _is_code_ident(scope)
            and _is_declared_ident(oa)
            and _is_declared_ident(fa)
            and _is_declared_ident(ob)
            and _is_declared_ident(fb)
        ):
            a, b = f"{oa}.{fa}", f"{ob}.{fb}"
            _add(
                {
                    "id": f"rel:bind:{scope}:{a}={b}",
                    "family": "relation",
                    "scope": scope,
                    "kind": "BindingConnectorAsUsage",
                    "endpoints": (a, b),
                }
            )

    for m in _RE_BIND_TO.finditer(text):
        scope = m.group("scope")
        a = m.group("a") or m.group("a2")
        b = m.group("b") or m.group("b2")
        if scope and not _is_code_ident(scope):
            scope = None
        if _is_code_path(a) and _is_code_path(b) and a != b and ("." in a or "." in b):
            _add(
                {
                    "id": f"rel:bind:{scope or '*'}:{a}={b}",
                    "family": "relation",
                    "scope": scope,
                    "kind": "BindingConnectorAsUsage",
                    "endpoints": (a, b),
                }
            )

    for m in _RE_ALLOC_TO.finditer(text):
        scope, a, b = m.group("scope"), m.group("a"), m.group("b")
        if scope and not _is_code_ident(scope):
            scope = None
        if _is_code_path(a) and _is_code_path(b) and a != b:
            _add(
                {
                    "id": f"rel:alloc:{scope or '*'}:{a}->{b}",
                    "family": "relation",
                    "scope": scope,
                    "kind": "AllocationUsage",
                    "endpoints": (a, b),
                }
            )

    for m in _RE_FLOW_FROM_TO.finditer(text):
        scope, a, b = m.group("scope"), m.group("a"), m.group("b")
        if scope and not _is_code_ident(scope):
            scope = None
        if _is_code_path(a) and _is_code_path(b) and a != b and ("." in a or "." in b):
            _add(
                {
                    "id": f"rel:flow:{scope or '*'}:{a}->{b}",
                    "family": "relation",
                    "scope": scope,
                    "kind": "FlowUsage",
                    "endpoints": (a, b),
                }
            )

    for m in _RE_FLOW_ROUTING.finditer(text):
        a, b = m.group("a"), m.group("b")
        if _is_code_path(a) and _is_code_path(b) and a != b and ("." in a or "." in b):
            _add(
                {
                    "id": f"rel:flow:*:{a}->{b}",
                    "family": "relation",
                    "scope": None,
                    "kind": "FlowUsage",
                    "endpoints": (a, b),
                }
            )

    for m in _RE_FLOW_TRANSFER.finditer(text):
        pairs = [
            (
                m.group("a"),
                (
                    f"{m.group('ob')}.{m.group('fb')}"
                    if m.group("ob") and m.group("fb")
                    else m.group("b")
                ),
            )
        ]
        if m.group("a2"):
            pairs.append(
                (
                    m.group("a2"),
                    (
                        f"{m.group('ob2')}.{m.group('fb2')}"
                        if m.group("ob2") and m.group("fb2")
                        else m.group("b2")
                    ),
                )
            )
        for a, b in pairs:
            if (
                _is_code_path(a)
                and _is_code_path(b)
                and a != b
                and ("." in a or "." in b)
            ):
                _add(
                    {
                        "id": f"rel:flow:*:{a}->{b}",
                        "family": "relation",
                        "scope": None,
                        "kind": "FlowUsage",
                        "endpoints": (a, b),
                    }
                )

    for m in _RE_CONNECT_TO.finditer(text):
        a, b, iface = m.group("a"), m.group("b"), m.group("iface")
        if _is_code_path(a) and _is_code_path(b) and a != b and ("." in a or "." in b):
            kind = "InterfaceUsage" if iface else "ConnectionUsage"
            _add(
                {
                    "id": f"rel:{kind.lower()}:*:{a}-{b}",
                    "family": "relation",
                    "scope": None,
                    "kind": kind,
                    "endpoints": (a, b),
                }
            )

    for m in _RE_CONNECT_PORTS_ON.finditer(text):
        oa, pa, ob, pb = m.group("oa"), m.group("pa"), m.group("ob"), m.group("pb")
        if all(_is_declared_ident(x) for x in (oa, pa, ob, pb)):
            a, b = f"{oa}.{pa}", f"{ob}.{pb}"
            kind = "InterfaceUsage" if m.group("iface") else "ConnectionUsage"
            _add(
                {
                    "id": f"rel:{kind.lower()}:*:{a}-{b}",
                    "family": "relation",
                    "scope": None,
                    "kind": kind,
                    "endpoints": (a, b),
                }
            )

    for m in _RE_CONNECT_BETWEEN.finditer(text):
        a, b = m.group("a"), m.group("b")
        if _is_code_path(a) and _is_code_path(b) and a != b and ("." in a or "." in b):
            _add(
                {
                    "id": f"rel:connectionusage:*:{a}-{b}",
                    "family": "relation",
                    "scope": None,
                    "kind": "ConnectionUsage",
                    "endpoints": (a, b),
                }
            )

    # 2. Scoped constraint inequalities (numeric with optional unit or symbolic)
    for pat, role in (
        (_RE_SCOPED_INEQ, "assert"),
        (_RE_REQ_CONSTRAINT, "require"),
        (_RE_ASSERT_CONSTRAINT, "assert"),
    ):
        for m in pat.finditer(text):
            owner, left, op_raw, right = (
                m.group("owner"),
                m.group("left"),
                m.group("op"),
                m.group("right"),
            )
            if not (_is_code_ident(owner) and _is_declared_ident(left)):
                continue
            if not re.fullmatch(_NUMBER, right) and not _is_declared_ident(right):
                continue
            op_key = re.sub(r"\s+", " ", op_raw.strip().lower())
            op = _NLP_OP_MAP.get(op_key)
            if not op:
                continue
            unit = _normalize_unit(m.group("unit") or m.group("bracket"))
            _add(
                {
                    "id": f"cst:{role}:{owner}:{left}{op}{right}{f'[{unit}]' if unit else ''}",
                    "family": "constraint",
                    "scope": owner,
                    "role": role,
                    "subject": left,
                    "operator": op,
                    "limit": right,
                    "unit": unit,
                }
            )

    # 3. Multiplicities (exact, bounded range, unbounded lower, bracket notation)
    for m in _RE_MULT_EXACT.finditer(text):
        feat, n = m.group("feat"), int(m.group("n"))
        if _is_declared_ident(feat):
            _add(
                {
                    "id": f"mult:{feat}:{n}..{n}",
                    "family": "multiplicity",
                    "scope": None,
                    "feature": feat,
                    "bounds": (n, n),
                }
            )

    for m in _RE_MULT_RANGE.finditer(text):
        feat = m.group("feat")
        lo = int(m.group("lo") or m.group("lo2"))
        hi_raw = m.group("hi") or m.group("hi2")
        hi = None if hi_raw == "*" else int(hi_raw)
        if _is_declared_ident(feat):
            _add(
                {
                    "id": f"mult:{feat}:{lo}..{hi}",
                    "family": "multiplicity",
                    "scope": None,
                    "feature": feat,
                    "bounds": (lo, hi),
                }
            )

    for m in _RE_MULT_PAIR_PAREN.finditer(text):
        lo = int(m.group("lo"))
        hi_raw = m.group("hi")
        hi = None if hi_raw == "*" else int(hi_raw)
        for feat in (m.group("f1"), m.group("f2")):
            if _is_declared_ident(feat):
                _add(
                    {
                        "id": f"mult:{feat}:{lo}..{hi}",
                        "family": "multiplicity",
                        "scope": None,
                        "feature": feat,
                        "bounds": (lo, hi),
                    }
                )

    for m in _RE_MULT_UNBOUNDED.finditer(text):
        feat = m.group("feat")
        if not _is_declared_ident(feat):
            continue
        lo = 0 if m.group("any") else int(m.group("lo"))
        _add(
            {
                "id": f"mult:{feat}:{lo}..None",
                "family": "multiplicity",
                "scope": None,
                "feature": feat,
                "bounds": (lo, None),
            }
        )

    for m in _RE_MULT_ZERO_OR_MORE_OWNER.finditer(text):
        scope = m.group("scope")
        if not _is_code_ident(scope):
            continue
        for im in _RE_MULT_ZERO_OR_MORE_ITEM.finditer(m.group("body")):
            feat = im.group("feat")
            if _is_declared_ident(feat) and feat != scope:
                _add(
                    {
                        "id": f"mult:{scope}.{feat}:0..None",
                        "family": "multiplicity",
                        "scope": scope,
                        "feature": feat,
                        "bounds": (0, None),
                    }
                )

    for m in _RE_MULT_BRACKET_SCOPED.finditer(text):
        feat = m.group("feat")
        if not _is_code_ident(feat):
            continue
        raw = (
            f"[{m.group('lo')}..{m.group('hi')}]"
            if m.group("hi")
            else f"[{m.group('lo')}]"
        )
        bounds = _parse_multiplicity(raw)
        if bounds:
            _add(
                {
                    "id": f"mult:{feat}:{bounds[0]}..{bounds[1]}",
                    "family": "multiplicity",
                    "scope": None,
                    "feature": feat,
                    "bounds": bounds,
                }
            )

    # 4. Action/calc invocations
    for m in _RE_INVOKE_LIST.finditer(text):
        scope = m.group("scope")
        if not _is_code_ident(scope):
            continue
        for c in (m.group("c1"), m.group("c2")):
            if _is_code_ident(c) and c != scope:
                _add(
                    {
                        "id": f"inv:{scope}:{c}",
                        "family": "invocation",
                        "scope": scope,
                        "callee": c,
                    }
                )

    for m in _RE_INVOKE_DIRECT.finditer(text):
        scope, callee = m.group("scope"), m.group("callee")
        if (
            _is_code_ident(scope)
            and _is_code_ident(callee)
            and scope != callee
            and any(ch.isupper() or ch.isdigit() or ch == "_" for ch in callee)
        ):
            _add(
                {
                    "id": f"inv:{scope}:{callee}",
                    "family": "invocation",
                    "scope": scope,
                    "callee": callee,
                }
            )

    for m in _RE_INVOKE_IN.finditer(text):
        scope, callee = m.group("scope"), m.group("callee")
        if _is_code_ident(scope) and _is_code_ident(callee) and scope != callee:
            _add(
                {
                    "id": f"inv:{scope}:{callee}",
                    "family": "invocation",
                    "scope": scope,
                    "callee": callee,
                }
            )

    # 5. Action ordering
    for pat, allow_declared in (
        (_RE_ORDER_PERFORM, False),
        (_RE_ORDER_IN, False),
        (_RE_ORDER_SEQ, True),
    ):
        chk = _is_declared_ident if allow_declared else _is_code_ident
        for m in pat.finditer(text):
            scope, a1, a2 = m.group("scope"), m.group("a1"), m.group("a2")
            if _is_code_ident(scope) and chk(a1) and chk(a2) and a1 != a2:
                _add(
                    {
                        "id": f"ord:{scope}:{a1}->{a2}",
                        "family": "ordering",
                        "scope": scope,
                        "before": a1,
                        "after": a2,
                    }
                )

    # 6. State transitions & triggers
    for m in _RE_TRANS_TRIGGER.finditer(text):
        src, dst, trig = m.group("src"), m.group("dst"), m.group("trig")
        if _is_code_ident(src) and _is_code_ident(dst) and _is_code_ident(trig):
            _add(
                {
                    "id": f"tr:{src}->{dst}:{trig}",
                    "family": "transition",
                    "scope": None,
                    "source_state": src,
                    "target_state": dst,
                    "trigger": trig,
                }
            )

    for m in _RE_TRANS_FROM_UPON.finditer(text):
        src_leaf = m.group("src").split(".")[-1]
        dst_leaf = m.group("dst").split(".")[-1]
        trig = m.group("trig")
        if (
            _is_code_ident(src_leaf)
            and _is_code_ident(dst_leaf)
            and _is_code_ident(trig)
            and src_leaf != dst_leaf
        ):
            _add(
                {
                    "id": f"tr:{src_leaf}->{dst_leaf}:{trig}",
                    "family": "transition",
                    "scope": None,
                    "source_state": src_leaf,
                    "target_state": dst_leaf,
                    "trigger": trig,
                }
            )

    for m in _RE_TRANS_MOVES.finditer(text):
        src_leaf = m.group("src").split(".")[-1]
        dst_leaf = m.group("dst").split(".")[-1]
        if (
            _is_code_ident(src_leaf)
            and _is_code_ident(dst_leaf)
            and src_leaf != dst_leaf
        ):
            _add(
                {
                    "id": f"tr:{src_leaf}->{dst_leaf}:*",
                    "family": "transition",
                    "scope": None,
                    "source_state": src_leaf,
                    "target_state": dst_leaf,
                    "trigger": None,
                }
            )

    for m in _RE_TRANS_FROM_TO_STATE.finditer(text):
        src, dst = m.group("src"), m.group("dst")
        if _is_code_ident(src) and _is_code_ident(dst) and src != dst:
            _add(
                {
                    "id": f"tr:{src}->{dst}:*",
                    "family": "transition",
                    "scope": None,
                    "source_state": src,
                    "target_state": dst,
                    "trigger": None,
                }
            )

    for m in _RE_TRANS_LINKS.finditer(text):
        scope = m.group("scope")
        src_leaf = m.group("src").split(".")[-1]
        dst_leaf = m.group("dst").split(".")[-1]
        if (
            _is_code_ident(scope)
            and _is_code_ident(src_leaf)
            and _is_code_ident(dst_leaf)
            and src_leaf != dst_leaf
        ):
            _add(
                {
                    "id": f"tr:{scope}:{src_leaf}->{dst_leaf}:*",
                    "family": "transition",
                    "scope": scope,
                    "source_state": src_leaf,
                    "target_state": dst_leaf,
                    "trigger": None,
                }
            )

    return specs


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
    if len(b_map) != len(before["results"]) or len(a_map) != len(after["results"]):
        raise ValueError("Duplicate semantic spec ID")
    if b_map.keys() != a_map.keys():
        raise ValueError("Semantic spec key mismatch between before and after")
    buckets: dict[str, list[str]] = {
        "preserved": [],
        "newly_satisfied": [],
        "newly_conflicted": [],
        "first_observed_conflict": [],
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
        elif s0 == "satisfied" and s1 == "conflict":
            buckets["newly_conflicted"].append(sid)
        elif s0 == "unknown" and s1 == "conflict":
            buckets["first_observed_conflict"].append(sid)
        elif s0 == "conflict" and s1 == "conflict":
            buckets["preexisting_conflict"].append(sid)
        elif s0 == "satisfied" and s1 == "unknown":
            buckets["regressed_to_unknown"].append(sid)
        elif s0 == "conflict" and s1 == "unknown":
            buckets["resolved_conflict_to_unknown"].append(sid)
        else:
            buckets["remained_unknown"].append(sid)
    return buckets


def relation_substitution(spec, verdict, before, after):
    """Identify a local edit, not a prior satisfaction claim.

    A broken relation may have unresolvable ends. Require a uniquely located
    authored relation of the requested kind, an identical enclosing context,
    one shared explicit endpoint and a conflicting candidate relation.
    """
    example = verdict.get("counterexample") or {}
    owner = example.get("owner")
    if (spec["family"] != "relation" or verdict["status"] != "conflict"
            or not owner or not spec.get("scope") or not example.get("line")
            or example.get("kind") == spec["kind"] or not after.valid
            or not before.extracted_ok or before.truncated):
        return False

    def locate(state, kind):
        graph = (state.semantic_model if state.valid else state.partial_model) or {}
        entities = graph.get("entities", [])
        parents = [e for e in entities if e.get("qualified_name") == owner]
        if len(parents) != 1 or not parents[0].get("id"):
            return None
        parent = parents[0]
        rels = [e for e in entities if e.get("owner_id") == parent["id"] and e["kind"] == kind]
        if len(rels) != 1:
            return None
        loc = rels[0].get("location") or {}
        if not loc.get("line") or not parent.get("location"):
            return None
        encoded = state.source.encode("utf-16-le")
        parent_tokens = _tokens(_source_text(parent, encoded))
        tokens = _tokens(_source_text(rels[0], encoded))
        if not tokens:
            return None
        positions = [i for i in range(len(parent_tokens)) if parent_tokens[i:i+len(tokens)] == tokens]
        if len(positions) != 1:
            return None
        i = positions[0]
        return (parent_tokens[:i], parent_tokens[i+len(tokens):]), tokens, loc["line"]

    old = locate(before, spec["kind"])
    new = locate(after, example["kind"])
    if not old or not new or old[0] != new[0] or old[1] == new[1] or new[2] != example["line"]:
        return False
    for endpoint in spec["endpoints"]:
        path = _tokens(endpoint)
        if path and all(any(ts[i:i+len(path)] == path for i in range(len(ts))) for ts in (old[1], new[1])):
            return True
    return False
