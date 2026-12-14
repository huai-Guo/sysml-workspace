"""Domain-agnostic Pilot-AST evidence checkers for five SysML v2 construct families.

Families covered here (next-state transitions live in `behavior.py`):
  1. Ownership & containment (`named_container`, `direct_member`,
     `specialization_link`, `explicit_typing`)
  2. Endpoints & multiplicities (`endpoint_multiplicity`, `interface_ends`,
     `connection_endpoints`, `requirement_satisfaction`)
  3. Direction & port conjugation (`port_conjugation`, `feature_direction`)
  4. Constraint enforcement (`asserted_constraint`, `constraint_inequality`)

Soundness invariants:
  - Obligation extraction depends ONLY on the requirement clause text, never on
    the candidate model, guaranteeing stable clause keys across `(before, after)`.
  - Zero domain vocabulary, zero sample IDs, zero reference models.
  - Equivalent writings (e.g. `a <= b` vs `b >= a`, `[*]` vs `[0..*]`) are
    recognized as `covered`; renamed/inherited/ambiguous cases report
    `unverifiable`, never false `missing`.
  - `missing` is reported only with an explicit Pilot AST witness proving a
    direct violation or absence without an inheritance/rename escape hatch.
"""

from __future__ import annotations

import re
from typing import Any

_ID = r"[A-Za-z_][A-Za-z_0-9]*"
_PATH = rf"{_ID}(?:\.{_ID})*"

# Generic English function/specification words that must never be mistaken for
# authored SysML identifiers.
_STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "an", "and", "any", "are", "as", "at", "be", "both", "by", "can",
        "each", "either", "else", "every", "for", "from", "has", "have", "if",
        "in", "into", "is", "it", "its", "may", "more", "must", "no", "not",
        "of", "on", "one", "only", "or", "other", "same", "shall", "should",
        "some", "such", "than", "that", "the", "their", "then", "these", "this",
        "those", "to", "two", "three", "four", "five", "until", "via", "when",
        "where", "which", "while", "whose", "will", "with", "within", "without",
        "zero",
        # Generic SysML/modeling category words (not user identifiers)
        "action", "actions", "active", "affected", "annotation", "annotations",
        "architecture", "argument", "arguments", "assembly", "assemblies",
        "atomic", "attribute", "attributes", "base", "behavioral", "binding",
        "bindings", "block", "blocks", "boolean", "branch", "branches", "case",
        "cases", "causal", "cause", "causes", "class", "classes", "clause",
        "clauses", "comment", "comments", "complementary", "component",
        "components", "composite", "concurrent", "condition", "conditions",
        "configuration", "configurations", "conjugated", "connection",
        "connections", "constraint", "constraints", "container", "containers",
        "context", "core", "custom", "data", "default", "definition",
        "definitions", "description", "design", "detailed", "direct",
        "directional", "discrete", "distinct", "domain", "effect", "effects",
        "element", "elements", "end", "endpoint", "endpoints", "ends",
        "entities", "entity", "enumeration", "event", "events", "example",
        "explicit", "external", "feature", "features", "file", "files", "flow",
        "flows", "formal", "framework", "function", "functions", "general",
        "global", "group", "groups", "hierarchy", "identifier",
        "independent", "individual", "inout", "input", "inputs", "instance",
        "instances", "integer", "interface", "interfaces", "internal", "item",
        "items", "kind", "layer", "layers", "level", "levels", "library",
        "line", "lines", "link", "links", "local", "logical", "mandatory",
        "mapping", "mating", "member", "members", "metadata", "method",
        "methods", "mode", "model", "models", "multiple", "multiplicity",
        "named", "namespace", "namespaces", "natural", "nested", "node",
        "nodes", "nonunique", "note", "notes", "number", "objective",
        "occurrence", "occurrences", "operation", "operational", "operations",
        "option", "optional", "options", "ordered", "out", "output", "outputs",
        "owned", "owner", "package", "packages", "parallel", "parameter",
        "parameters", "part", "parts", "path", "paths", "peer", "physical",
        "port", "ports", "primary", "private", "process", "profile",
        "properties", "property", "prototype", "prototypes", "public",
        "quantity", "real", "record", "records", "reference", "referenced",
        "references", "relation", "relations", "relationship", "relationships",
        "required", "requirement", "requirements", "result", "reusable",
        "reversed", "role", "roles", "rule", "rules", "scalar", "scope",
        "secondary", "selected", "semantic", "sequence", "sequential",
        "service", "services", "set", "sets", "shared", "signal", "signals",
        "simple", "single", "singleton", "slice", "slices", "snapshot",
        "snapshots", "source", "sources", "specification", "standard", "state",
        "states", "step", "steps", "string", "structural", "structure",
        "structures", "subject", "subsystem", "subsystems", "system", "systems",
        "target", "targets", "threshold", "time", "times", "timeslice",
        "timeslices", "top", "transition", "transitions", "type", "typed",
        "types", "unique", "unit", "units", "usage", "usages", "value",
        "values", "variable", "variables", "variant", "variants", "workflow",
    }
)

_NUM_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}

_KIND_FAMILIES: dict[str, set[str]] = {
    "part": {"PartUsage", "PartDefinition", "ReferenceUsage"},
    "port": {"PortUsage", "PortDefinition"},
    "attribute": {"AttributeUsage", "AttributeDefinition"},
    "item": {"ItemUsage", "ItemDefinition", "ReferenceUsage"},
    "action": {"ActionUsage", "ActionDefinition", "PerformActionUsage"},
    "state": {"StateUsage", "StateDefinition"},
    "timeslice": {"OccurrenceUsage"},
    "snapshot": {"OccurrenceUsage"},
    "reference": {"ReferenceUsage", "PartUsage", "ItemUsage", "OccurrenceUsage"},
    "event": {"EventOccurrenceUsage", "OccurrenceUsage"},
    "requirement": {"RequirementUsage", "RequirementDefinition"},
}

_OWNER_KINDS: set[str] = {
    "Package",
    "PartDefinition",
    "PartUsage",
    "ItemDefinition",
    "ItemUsage",
    "PortDefinition",
    "PortUsage",
    "ActionDefinition",
    "ActionUsage",
    "StateDefinition",
    "StateUsage",
    "InterfaceDefinition",
    "ConnectionDefinition",
    "RequirementDefinition",
    "RequirementUsage",
    "MetadataDefinition",
    "OccurrenceDefinition",
    "OccurrenceUsage",
    "EnumerationDefinition",
    "AnalysisCaseDefinition",
    "UseCaseDefinition",
}

_OP_MAP: dict[str, str] = {
    "be less than or equal to": "<=",
    "not exceed": "<=",
    "be greater than or equal to": ">=",
    "be less than": "<",
    "be greater than": ">",
    "exceed": ">",
    "equal": "==",
}
_OP_FLIP: dict[str, str] = {
    "<=": ">=",
    ">=": "<=",
    "<": ">",
    ">": "<",
    "==": "==",
}
_OP_STRICT_INVERSE: dict[str, set[str]] = {
    "<=": {">"},
    ">=": {"<"},
    "<": {">", ">="},
    ">": {"<", "<="},
    "==": {"!=", "<", ">"},
}

# --- Pure-text obligation regexes (domain-agnostic) ---

_RE_NAMED_CONTAINER = re.compile(
    rf"\b(?:(?:model|package|architecture|hierarchy|specification|library|namespace)\s+named\s+(?P<pkg1>{_ID})|"
    rf"The\s+(?P<pkg2>{_ID})\s+(?:behavioral\s+)?(?:model|architecture|specification|package)\s+"
    rf"(?:specifies|defines|models|captures|establishes)|"
    rf"(?:metadata|part|port|item|component|action|state|requirement|interface|connection)\s+"
    rf"(?:structure|type|definition)\s+named\s+(?P<pkg3>{_ID}))\b",
    re.IGNORECASE | re.ASCII,
)

_RE_DIRECT_MEMBER_1 = re.compile(
    rf"\b(?P<owner>{_ID})\s+"
    rf"(?P<verb>contains|owns|comprises|encapsulates|exposes|declares|defines|has|tracks|includes|maintains)\s+"
    rf"(?:an?\s+|the\s+)?"
    rf"(?:(?:direct|owned|internal|nested|referenced|mating|reversed|directional|scalar|natural-number|integer|real|boolean|string)\s+)*"
    rf"(?P<mkind>part|port|attribute|item|action|state|timeslice|snapshot|reference|event|requirement)\s+"
    rf"(?:named\s+)?(?P<member>{_ID})"
    rf"(?:\s+(?:of type|typed as|typed by)\s+(?P<mtype>{_ID}))?\b",
    re.IGNORECASE | re.ASCII,
)

_RE_DIRECT_MEMBER_2 = re.compile(
    rf"\bdefine\s+(?:an?\s+)?(?P<owner>{_ID})\s+(?:class|part|component|block|port)?\s*"
    rf"with\s+(?:an?\s+)?(?:(?:mating|reversed|natural-number|integer|real|boolean|string)\s+)*"
    rf"(?P<mkind>part|port|attribute|item|action|state|timeslice|snapshot|reference)\s+(?P<member>{_ID})"
    rf"(?:\s+(?:of type|typed as|typed by)\s+(?P<mtype>{_ID}))?\b",
    re.IGNORECASE | re.ASCII,
)

_RE_DIRECT_MEMBER_3 = re.compile(
    rf"\b(?P<owner>{_ID})\s+(?:exposing|with)\s+(?:an?\s+)?"
    rf"(?P<mkind>port|part|attribute|item)\s+(?P<member>{_ID})"
    rf"(?:\s+(?:of type|typed as|typed by)\s+(?P<mtype>{_ID}))?\b",
    re.IGNORECASE | re.ASCII,
)

_RE_SPECIALIZATION = re.compile(
    rf"\b(?P<child>{_ID})\s+(?:extends|specializes|refines)\s+(?P<parent>{_ID})\b",
    re.IGNORECASE | re.ASCII,
)

_RE_EXPLICIT_TYPING = re.compile(
    rf"\b(?:part|item|port|action|requirement|use case|component)\s+(?P<inst>{_ID})\s+"
    rf"(?:instantiates|of type|typed by|typed as)\s+(?P<typ>{_ID})\b",
    re.IGNORECASE | re.ASCII,
)

_RE_MULT_PHRASE = re.compile(
    rf"\b(?:(?P<phrase>zero or more|one or more|zero or one)|"
    rf"exactly\s+(?P<exact>one|two|three|four|five|\d+)|"
    rf"(?P<lo>\d+)\s*(?:to|\.\.)\s*(?P<hi>\d+|\*))\s+"
    rf"(?P<feat>{_ID})\b",
    re.IGNORECASE | re.ASCII,
)

_RE_MULT_BRACKET = re.compile(
    rf"\b(?P<feat>{_ID})\s*\[\s*(?P<lo>\d+|\*)\s*(?:\.\.\s*(?P<hi>\d+|\*))?\s*\]",
    re.ASCII,
)

_RE_INTERFACE_ENDS = re.compile(
    rf"\b(?:interface|connection)\s+(?:type\s+)?(?:named\s+)?(?P<cname>{_ID})\s+"
    rf"whose\s+(?:two\s+)?ends\s+are\s+(?:typed as\s+)?"
    rf"(?P<e1>{_ID})\s+(?:of|typed as)\s+(?P<t1>~?{_ID})\s+and\s+"
    rf"(?P<e2>{_ID})\s+(?:of|typed as)\s+(?P<t2>~?{_ID})\b",
    re.IGNORECASE | re.ASCII,
)

_RE_SATISFY = re.compile(
    rf"\b(?P<req>{_ID})(?:\s+of\s+(?P<rtype>{_ID}))?\s+"
    rf"(?:must be|is)\s+satisfied by\s+(?P<target>{_PATH})\b",
    re.IGNORECASE | re.ASCII,
)

_RE_FLOW_ENDPOINTS = re.compile(
    rf"\bflow(?:s|ing)?\s+from\s+(?P<a>{_PATH})\s+to\s+(?P<b>{_PATH})\b",
    re.IGNORECASE | re.ASCII,
)

_RE_CONNECT_ENDPOINTS = re.compile(
    rf"\b(?:connect(?:s|ing)?|link(?:s|ing)?|bind(?:s|ing)?)\s+(?P<a>{_PATH})\s+to\s+(?P<b>{_PATH})\b",
    re.IGNORECASE | re.ASCII,
)

_RE_PORT_CONJUGATION = re.compile(
    rf"\b(?P<port>{_ID})\s+(?:typed as|of type)\s+(?:a\s+)?"
    rf"(?:(?:mating|complementary)\s+)?(?:reversed|conjugated)\s+(?P<ptype>{_ID})\b",
    re.IGNORECASE | re.ASCII,
)

_RE_MATING_REVERSED_PORTS = re.compile(
    rf"\bmating\s+reversed\s+ports?,\s*(?P<p1>{_ID})(?:\s+and\s+(?P<p2>{_ID}))?\b",
    re.IGNORECASE | re.ASCII,
)

_RE_FEATURE_DIRECTION = re.compile(
    rf"\b(?:an?\s+)?(?P<dir>input|output|in|out|inout)\s+"
    rf"(?:item|attribute|parameter|port|flow|feature|signal)\s+"
    rf"(?:named\s+)?(?P<feat>{_ID})\b",
    re.IGNORECASE | re.ASCII,
)

_RE_ASSERT_NAMED = re.compile(
    rf"\b(?:In\s+(?P<owner>{_ID}),\s+)?assert\s+(?:constraint\s+)?(?P<cname>{_ID})\b",
    re.IGNORECASE | re.ASCII,
)

_RE_INEQUALITY = re.compile(
    rf"\b(?P<left>{_ID})\s+(?:must|shall)\s+"
    rf"(?P<op>be less than or equal to|be greater than or equal to|not exceed|exceed|"
    rf"be less than|be greater than|equal)\s+"
    rf"(?P<right>{_ID}|-?\d+(?:\.\d+)?)\b",
    re.IGNORECASE | re.ASCII,
)


def _is_ident(tok: str | None) -> bool:
    if not tok:
        return False
    clean = tok.lstrip("~")
    if not clean or clean.lower() in _STOPWORDS:
        return False
    return bool(re.fullmatch(_ID, clean, re.ASCII))


def _is_path(tok: str | None) -> bool:
    if not tok:
        return False
    parts = tok.split(".")
    return all(_is_ident(p) for p in parts)


def _witness(entity: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": entity.get("qualified_name"),
        "kind": entity["kind"],
        "line": entity["location"]["line"],
    }


def _answer(check: str, status: str, entities: list[dict[str, Any]] | tuple = (), **detail: Any) -> dict[str, Any]:
    return {
        "check": check,
        "status": status,
        "evidence": [_witness(e) for e in entities if e.get("location")],
        **detail,
    }


def _source_text(entity: dict[str, Any], utf16: bytes) -> str:
    loc = entity.get("location")
    if not loc:
        return ""
    start, end = loc["offset"], loc["offset"] + loc["length"]
    return utf16[start * 2 : end * 2].decode("utf-16-le", errors="ignore")


def _parse_multiplicity(raw: str | None) -> tuple[int, int | None] | None:
    if not raw:
        return None
    m = re.fullmatch(r"\[\s*(\d+|\*)\s*(?:\.\.\s*(\d+|\*))?\s*\]", raw.strip())
    if not m:
        return None
    a, b = m.group(1), m.group(2)
    if a == "*" and b is None:
        return (0, None)
    lo = 0 if a == "*" else int(a)
    if b is None:
        return (lo, lo)
    hi = None if b == "*" else int(b)
    return (lo, hi)


def _explicit_type_labels(entity: dict[str, Any]) -> list[str]:
    out = []
    for t in entity.get("types") or []:
        if not t.get("implied"):
            lbl = t.get("label") or (t.get("name") or "").split("::")[-1]
            if lbl:
                out.append(lbl)
    return out


def extract_obligations(body: str) -> list[tuple[str, str, dict[str, Any]]]:
    """Pure-text deterministic extraction of formal obligations from one clause.

    Returns a list of `(check_name, stable_key, params)` tuples. Depends strictly
    on `body` and NEVER inspects any candidate model.
    """
    obs: list[tuple[str, str, dict[str, Any]]] = []
    seen: set[tuple[str, str]] = set()

    def _add(check: str, key: str, params: dict[str, Any]) -> None:
        sig = (check, key)
        if sig not in seen:
            seen.add(sig)
            obs.append((check, key, params))

    # 1a. Named container / package / definition
    for m in _RE_NAMED_CONTAINER.finditer(body):
        pkg = m.group("pkg1") or m.group("pkg2") or m.group("pkg3")
        if _is_ident(pkg):
            _add("named_container", f"pkg:{pkg}", {"pkg": pkg})

    # 1b. Direct owned member
    for pat in (_RE_DIRECT_MEMBER_1, _RE_DIRECT_MEMBER_2, _RE_DIRECT_MEMBER_3):
        for m in pat.finditer(body):
            owner = m.group("owner")
            member = m.group("member")
            mkind = m.group("mkind").lower()
            mtype = m.group("mtype") if "mtype" in m.groupdict() else None
            verb = m.group("verb").lower() if "verb" in m.groupdict() else "defines"
            if _is_ident(owner) and _is_ident(member) and owner != member:
                if mtype and not _is_ident(mtype):
                    mtype = None
                _add(
                    "direct_member",
                    f"{owner}.{member}:{mkind}:{mtype or ''}",
                    {
                        "owner": owner,
                        "member": member,
                        "mkind": mkind,
                        "mtype": mtype,
                        "verb": verb,
                    },
                )

    # 1c. Specialization / refinement
    for m in _RE_SPECIALIZATION.finditer(body):
        child, parent = m.group("child"), m.group("parent")
        if _is_ident(child) and _is_ident(parent) and child != parent:
            _add("specialization_link", f"{child}:>{parent}", {"child": child, "parent": parent})

    # 1d. Explicit typing / instantiation
    for m in _RE_EXPLICIT_TYPING.finditer(body):
        inst, typ = m.group("inst"), m.group("typ")
        if _is_ident(inst) and _is_ident(typ) and inst != typ:
            _add("explicit_typing", f"{inst}:{typ}", {"inst": inst, "typ": typ})

    # 2a. Explicit multiplicity
    for m in _RE_MULT_PHRASE.finditer(body):
        feat = m.group("feat")
        if not _is_ident(feat):
            continue
        if m.group("phrase"):
            p = m.group("phrase").lower()
            bounds = {"zero or more": (0, None), "one or more": (1, None), "zero or one": (0, 1)}[p]
        elif m.group("exact"):
            raw_n = m.group("exact").lower()
            n = _NUM_WORDS.get(raw_n) if raw_n in _NUM_WORDS else int(raw_n)
            bounds = (n, n)
        else:
            lo = int(m.group("lo"))
            hi = None if m.group("hi") == "*" else int(m.group("hi"))
            bounds = (lo, hi)
        _add("endpoint_multiplicity", f"{feat}:{bounds[0]}..{bounds[1]}", {"feat": feat, "bounds": bounds})

    for m in _RE_MULT_BRACKET.finditer(body):
        feat = m.group("feat")
        if not _is_ident(feat):
            continue
        raw = f"[{m.group('lo')}..{m.group('hi')}]" if m.group("hi") else f"[{m.group('lo')}]"
        bounds = _parse_multiplicity(raw)
        if bounds:
            _add("endpoint_multiplicity", f"{feat}:{bounds[0]}..{bounds[1]}", {"feat": feat, "bounds": bounds})

    # 2b. Named interface/connection ends
    for m in _RE_INTERFACE_ENDS.finditer(body):
        cname = m.group("cname")
        e1, t1, e2, t2 = m.group("e1"), m.group("t1"), m.group("e2"), m.group("t2")
        if all(_is_ident(x) for x in (cname, e1, t1, e2, t2)):
            _add(
                "interface_ends",
                f"{cname}:{e1}:{t1},{e2}:{t2}",
                {"cname": cname, "ends": [(e1, t1), (e2, t2)]},
            )

    # 2c. Requirement satisfaction
    for m in _RE_SATISFY.finditer(body):
        req, rtype, target = m.group("req"), m.group("rtype"), m.group("target")
        if _is_ident(req) and _is_path(target):
            if rtype and not _is_ident(rtype):
                rtype = None
            _add(
                "requirement_satisfaction",
                f"{req}<-{target}",
                {"req": req, "rtype": rtype, "target": target},
            )

    # 2d. Directed flows & undirected connections
    for m in _RE_FLOW_ENDPOINTS.finditer(body):
        a, b = m.group("a"), m.group("b")
        if _is_path(a) and _is_path(b) and a != b:
            _add("connection_endpoints", f"flow:{a}->{b}", {"a": a, "b": b, "directed": True})

    for m in _RE_CONNECT_ENDPOINTS.finditer(body):
        a, b = m.group("a"), m.group("b")
        if _is_path(a) and _is_path(b) and a != b:
            _add("connection_endpoints", f"conn:{a}<->{b}", {"a": a, "b": b, "directed": False})

    # 3a. Port conjugation
    for m in _RE_PORT_CONJUGATION.finditer(body):
        port, ptype = m.group("port"), m.group("ptype")
        if _is_ident(port) and _is_ident(ptype):
            _add("port_conjugation", f"{port}:~{ptype}", {"port": port, "ptype": ptype})

    for m in _RE_MATING_REVERSED_PORTS.finditer(body):
        for grp in ("p1", "p2"):
            port = m.group(grp)
            if _is_ident(port):
                _add("port_conjugation", f"{port}:~*", {"port": port, "ptype": None})

    # 3b. Explicit feature direction
    for m in _RE_FEATURE_DIRECTION.finditer(body):
        raw_d = m.group("dir").lower()
        norm_d = {"input": "in", "output": "out"}.get(raw_d, raw_d)
        feat = m.group("feat")
        if _is_ident(feat):
            _add("feature_direction", f"{feat}:{norm_d}", {"feat": feat, "direction": norm_d})

    # 4a. Named asserted constraint
    for m in _RE_ASSERT_NAMED.finditer(body):
        cname = m.group("cname")
        owner = m.group("owner")
        if _is_ident(cname) and (owner is None or _is_ident(owner)):
            _add("asserted_constraint", f"{owner or '*'}:{cname}", {"owner": owner, "cname": cname})

    # 4b. General relational inequality in assert/require constraint
    for m in _RE_INEQUALITY.finditer(body):
        left = m.group("left")
        op = _OP_MAP[m.group("op").lower()]
        right = m.group("right")
        right_is_num = bool(re.fullmatch(r"-?\d+(?:\.\d+)?", right))
        if _is_ident(left) and (right_is_num or _is_ident(right)) and left != right:
            _add(
                "constraint_inequality",
                f"{left}{op}{right}",
                {"left": left, "op": op, "right": right},
            )

    return obs


# --- Pilot AST Evaluators ---


def _eval_named_container(params: dict[str, Any], entities: list[dict[str, Any]]) -> dict[str, Any]:
    pkg = params["pkg"]
    matches = [e for e in entities if e.get("name") == pkg and e["kind"] in _OWNER_KINDS]
    if len(matches) == 1:
        return _answer("named_container", "covered", matches, expected_name=pkg)
    return _answer("named_container", "unverifiable", matches, expected_name=pkg)


def _eval_direct_member(
    params: dict[str, Any],
    entities: list[dict[str, Any]],
    relations: list[dict[str, Any]],
) -> dict[str, Any]:
    owner_name = params["owner"]
    member_name = params["member"]
    mkind = params["mkind"]
    mtype = params["mtype"]
    verb = params["verb"]

    owners = [e for e in entities if e.get("name") == owner_name and e["kind"] in _OWNER_KINDS]
    if len(owners) != 1:
        return _answer("direct_member", "unverifiable", owners, expected_name=member_name)
    owner = owners[0]
    allowed = _KIND_FAMILIES.get(mkind, set())
    children = [e for e in entities if e.get("owner_id") == owner["id"]]
    matching = [c for c in children if c.get("name") == member_name and (not allowed or c["kind"] in allowed)]
    if len(matching) == 1:
        child = matching[0]
        if not mtype:
            return _answer("direct_member", "covered", [owner, child], expected_name=member_name)
        explicit = _explicit_type_labels(child)
        if mtype in explicit or f"~{mtype}" in explicit:
            return _answer("direct_member", "covered", [owner, child], expected_name=member_name, expected_type=mtype)
        return _answer(
            "direct_member",
            "unverifiable",
            [owner, child],
            expected_name=member_name,
            expected_type=mtype,
            explicit_types=explicit,
        )

    # Guard against false `missing` on inherited or renamed equivalent features:
    has_super = any(
        r.get("kind") in {"Subclassification", "Subsetting", "Redefinition"}
        and (r.get("source") or {}).get("id") == owner["id"]
        for r in relations
    )
    has_same_type_peer = bool(
        mtype
        and any(
            (not allowed or c["kind"] in allowed)
            and (mtype in _explicit_type_labels(c) or f"~{mtype}" in _explicit_type_labels(c))
            for c in children
        )
    )
    has_same_kind_peer = any(c["kind"] in allowed for c in children) if not mtype else has_same_type_peer
    strict_verbs = {"declares", "contains", "owns", "exposes", "encapsulates"}
    if not matching and not has_super and not has_same_kind_peer and verb in strict_verbs:
        return _answer(
            "direct_member",
            "missing",
            [owner],
            expected_name=member_name,
            reason="absent_direct_member_no_super_or_peer",
        )
    return _answer("direct_member", "unverifiable", [owner, *matching], expected_name=member_name)


def _eval_specialization(
    params: dict[str, Any],
    entities: list[dict[str, Any]],
    relations: list[dict[str, Any]],
) -> dict[str, Any]:
    child_name, parent_name = params["child"], params["parent"]
    children = [e for e in entities if e.get("name") == child_name and e["kind"] not in {"FeatureTyping", "NamespaceImport"}]
    parents = [e for e in entities if e.get("name") == parent_name and e["kind"] not in {"FeatureTyping", "NamespaceImport"}]
    if len(children) != 1 or len(parents) != 1:
        return _answer("specialization_link", "unverifiable", [*children, *parents])
    child, parent = children[0], parents[0]
    spec_rels = [
        r
        for r in relations
        if r.get("kind") in {"Subclassification", "Subsetting", "Redefinition"}
        and (r.get("source") or {}).get("id") == child["id"]
    ]
    for r in spec_rels:
        tgt = r.get("target") or {}
        if tgt.get("id") == parent["id"] or tgt.get("label") == parent_name:
            return _answer("specialization_link", "covered", [child, parent], relation=r["kind"])
    if not spec_rels:
        return _answer(
            "specialization_link",
            "missing",
            [child, parent],
            expected_parent=parent_name,
            reason="missing_specialization_relation",
        )
    # Child specializes something else (possibly an intermediate supertype): stay unverifiable.
    return _answer("specialization_link", "unverifiable", [child, parent], expected_parent=parent_name)


def _eval_explicit_typing(
    params: dict[str, Any],
    entities: list[dict[str, Any]],
) -> dict[str, Any]:
    inst_name, typ_name = params["inst"], params["typ"]
    insts = [e for e in entities if e.get("name") == inst_name and e["kind"].endswith("Usage")]
    if len(insts) != 1:
        return _answer("explicit_typing", "unverifiable", insts)
    inst = insts[0]
    explicit = _explicit_type_labels(inst)
    if typ_name in explicit or f"~{typ_name}" in explicit:
        return _answer("explicit_typing", "covered", [inst], expected_type=typ_name)
    return _answer("explicit_typing", "unverifiable", [inst], expected_type=typ_name, explicit_types=explicit)


def _eval_multiplicity(
    params: dict[str, Any],
    entities: list[dict[str, Any]],
    relations: list[dict[str, Any]],
) -> dict[str, Any]:
    feat, expected = params["feat"], tuple(params["bounds"])
    matches = [
        e
        for e in entities
        if e.get("name") == feat
        and e["kind"] not in {"Package", "Namespace", "Comment", "Documentation", "FeatureTyping"}
    ]
    if len(matches) != 1:
        return _answer("endpoint_multiplicity", "unverifiable", matches, expected_bounds=list(expected))
    ent = matches[0]
    parsed = _parse_multiplicity(ent.get("multiplicity"))
    if parsed == expected:
        return _answer(
            "endpoint_multiplicity",
            "covered",
            [ent],
            expected_bounds=list(expected),
            observed_multiplicity=ent.get("multiplicity"),
        )
    if parsed is not None and parsed != expected:
        return _answer(
            "endpoint_multiplicity",
            "missing",
            [ent],
            expected_bounds=list(expected),
            observed_multiplicity=ent.get("multiplicity"),
            reason="contradictory_explicit_multiplicity",
        )
    # Multiplicity omitted: check if feature has subsetting/redefinition (could inherit bounds)
    has_spec = any(
        r.get("kind") in {"Subsetting", "Redefinition", "ReferenceSubsetting"}
        and (r.get("source") or {}).get("id") == ent["id"]
        for r in relations
    )
    if not has_spec and expected == (1, 1) and ent["kind"].endswith("Usage"):
        # SysML v2 default multiplicity for unspecialized usages is [1], but stay conservative -> unverifiable.
        return _answer("endpoint_multiplicity", "unverifiable", [ent], expected_bounds=list(expected))
    return _answer("endpoint_multiplicity", "unverifiable", [ent], expected_bounds=list(expected))


def _eval_interface_ends(
    params: dict[str, Any],
    entities: list[dict[str, Any]],
) -> dict[str, Any]:
    cname = params["cname"]
    expected_ends = params["ends"]
    ifaces = [
        e
        for e in entities
        if e.get("name") == cname and e["kind"] in {"InterfaceDefinition", "ConnectionDefinition"}
    ]
    if len(ifaces) != 1:
        return _answer("interface_ends", "unverifiable", ifaces)
    iface = ifaces[0]
    children = [e for e in entities if e.get("owner_id") == iface["id"] and e.get("name")]
    by_name = {c["name"]: c for c in children}
    witnesses = [iface]
    for ename, etype in expected_ends:
        child = by_name.get(ename)
        if not child:
            return _answer("interface_ends", "unverifiable", [iface, *children], missing_end=ename)
        explicit = _explicit_type_labels(child)
        if etype in explicit or (not etype.startswith("~") and f"~{etype}" in explicit):
            witnesses.append(child)
        elif explicit:
            return _answer(
                "interface_ends",
                "missing",
                [iface, child],
                end=ename,
                expected_type=etype,
                observed_types=explicit,
                reason="wrong_end_type",
            )
        else:
            return _answer("interface_ends", "unverifiable", [iface, child], end=ename)
    return _answer("interface_ends", "covered", witnesses)


def _match_endpoint_ref(ref: dict[str, Any] | None, path: str) -> bool:
    if not ref:
        return False
    leaf = path.split(".")[-1]
    lbl = ref.get("label") or ""
    qname = ref.get("name") or ""
    return bool(lbl == leaf or qname.endswith(f"::{leaf}") or qname == path.replace(".", "::"))


def _eval_satisfaction(
    params: dict[str, Any],
    entities: list[dict[str, Any]],
    relations: list[dict[str, Any]],
) -> dict[str, Any]:
    req, rtype, target = params["req"], params["rtype"], params["target"]
    sat_rels = [r for r in relations if r.get("kind") == "SatisfyRequirementUsage"]
    ent_by_id = {e["id"]: e for e in entities}
    for r in sat_rels:
        tgt_ref = r.get("target") or {}
        src_ref = r.get("source") or {}
        req_ok = _match_endpoint_ref(tgt_ref, req) or (rtype and _match_endpoint_ref(tgt_ref, rtype))
        if req_ok and _match_endpoint_ref(src_ref, target):
            sem = ent_by_id.get(r.get("semantic_id"))
            return _answer("requirement_satisfaction", "covered", [sem] if sem else [], req=req, target=target)
    # Check if exact named requirement exists uniquely and is explicitly satisfied by a DIFFERENT target
    for r in sat_rels:
        tgt_ref = r.get("target") or {}
        src_ref = r.get("source") or {}
        if _match_endpoint_ref(tgt_ref, req) and src_ref.get("label") and not _match_endpoint_ref(src_ref, target):
            sem = ent_by_id.get(r.get("semantic_id"))
            return _answer(
                "requirement_satisfaction",
                "missing",
                [sem] if sem else [],
                req=req,
                expected_target=target,
                observed_target=src_ref.get("label"),
                reason="wrong_satisfaction_target",
            )
    return _answer("requirement_satisfaction", "unverifiable", [], req=req, target=target)


def _resolve_endpoint_labels(
    ref: dict[str, Any] | None,
    ent_by_id: dict[str, dict[str, Any]],
    ref_subset_map: dict[str, list[dict[str, Any]]],
    chain_map: dict[str, list[str]],
) -> set[str]:
    """Collect endpoint names/chained-path suffixes reachable from a Pilot relation endpoint."""
    labels: set[str] = set()
    if not ref:
        return labels
    if ref.get("label"):
        labels.add(ref["label"])
    if ref.get("name"):
        q = str(ref["name"])
        labels.add(q.replace("::", "."))
        labels.add(q.split("::")[-1])
    rid = ref.get("id")
    if rid and rid in ent_by_id:
        ent = ent_by_id[rid]
        ch = ent.get("chaining_features") or []
        if ch:
            parts = [str(c.get("label") or (c.get("name") or "").split("::")[-1]) for c in ch if isinstance(c, dict)]
            parts = [p for p in parts if p]
            if parts:
                labels.add(".".join(parts))
                labels.add(parts[-1])
        if rid in chain_map:
            labels.add(".".join(chain_map[rid]))
            labels.add(chain_map[rid][-1])
        for sub_tgt in ref_subset_map.get(rid, []):
            if sub_tgt.get("label"):
                labels.add(sub_tgt["label"])
            if sub_tgt.get("name"):
                q = str(sub_tgt["name"])
                labels.add(q.replace("::", "."))
                labels.add(q.split("::")[-1])
    return labels


def _match_resolved_endpoint(labels: set[str], path: str) -> bool:
    if path in labels:
        return True
    if any(lbl.endswith(f".{path}") for lbl in labels):
        return True
    if "." not in path:
        return path in labels
    return False


def _eval_connection_endpoints(
    params: dict[str, Any],
    entities: list[dict[str, Any]],
    relations: list[dict[str, Any]],
) -> dict[str, Any]:
    a, b, directed = params["a"], params["b"], params["directed"]
    ent_by_id = {e["id"]: e for e in entities}
    ref_subset_map: dict[str, list[dict[str, Any]]] = {}
    chain_map: dict[str, list[str]] = {}
    for r in relations:
        rk = r.get("kind")
        sid = (r.get("source") or {}).get("id")
        if not sid:
            continue
        if rk == "ReferenceSubsetting" and r.get("target"):
            ref_subset_map.setdefault(sid, []).append(r["target"])
        elif rk == "FeatureChaining" and r.get("target"):
            lbl = (r["target"].get("label") or (r["target"].get("name") or "").split("::")[-1])
            if lbl:
                chain_map.setdefault(sid, []).append(lbl)

    kinds = (
        {"FlowUsage"}
        if directed
        else {
            "ConnectionUsage",
            "ConnectionDefinition",
            "InterfaceUsage",
            "InterfaceDefinition",
            "FlowUsage",
            "BindingConnectorAsUsage",
            "AllocationUsage",
        }
    )
    reversed_hit = None
    for r in relations:
        if r.get("kind") not in kinds:
            continue
        src_labels = _resolve_endpoint_labels(r.get("source"), ent_by_id, ref_subset_map, chain_map)
        tgt_labels = _resolve_endpoint_labels(r.get("target"), ent_by_id, ref_subset_map, chain_map)
        forward = _match_resolved_endpoint(src_labels, a) and _match_resolved_endpoint(tgt_labels, b)
        backward = _match_resolved_endpoint(src_labels, b) and _match_resolved_endpoint(tgt_labels, a)
        if forward or (not directed and backward):
            sem = ent_by_id.get(r.get("semantic_id"))
            return _answer(
                "connection_endpoints",
                "covered",
                [sem] if sem else [],
                a=a,
                b=b,
                relation=r["kind"],
            )
        if directed and backward:
            reversed_hit = ent_by_id.get(r.get("semantic_id"))
    if directed and reversed_hit is not None:
        return _answer(
            "connection_endpoints",
            "missing",
            [reversed_hit],
            a=a,
            b=b,
            reason="reversed_flow_direction",
        )
    return _answer("connection_endpoints", "unverifiable", [], a=a, b=b)


def _eval_port_conjugation(
    params: dict[str, Any],
    entities: list[dict[str, Any]],
    relations: list[dict[str, Any]],
) -> dict[str, Any]:
    port_name, ptype = params["port"], params["ptype"]
    ports = [e for e in entities if e.get("name") == port_name and e["kind"] == "PortUsage"]
    if len(ports) != 1:
        return _answer("port_conjugation", "unverifiable", ports, port=port_name)
    port = ports[0]
    conj_targets = [
        (r.get("target") or {}).get("label") or ""
        for r in relations
        if r.get("kind") == "ConjugatedPortTyping" and (r.get("source") or {}).get("id") == port["id"]
    ]
    explicit = _explicit_type_labels(port)
    conj_labels = {t for t in [*conj_targets, *explicit] if t.startswith("~")}
    if ptype is None:
        if conj_labels:
            return _answer("port_conjugation", "covered", [port], observed_types=sorted(conj_labels))
        return _answer("port_conjugation", "unverifiable", [port], observed_types=explicit)
    if f"~{ptype}" in conj_labels:
        return _answer("port_conjugation", "covered", [port], expected_type=f"~{ptype}")
    if ptype in explicit and not conj_labels:
        return _answer(
            "port_conjugation",
            "missing",
            [port],
            expected_type=f"~{ptype}",
            observed_types=explicit,
            reason="missing_port_conjugation",
        )
    return _answer("port_conjugation", "unverifiable", [port], expected_type=f"~{ptype}", observed_types=explicit)


def _eval_feature_direction(
    params: dict[str, Any],
    entities: list[dict[str, Any]],
) -> dict[str, Any]:
    feat, expected = params["feat"], params["direction"]
    matches = [e for e in entities if e.get("name") == feat and e.get("direction")]
    if len(matches) != 1:
        return _answer("feature_direction", "unverifiable", matches, feat=feat, expected_direction=expected)
    ent = matches[0]
    actual = ent["direction"]
    if actual == expected:
        return _answer("feature_direction", "covered", [ent], expected_direction=expected)
    if {actual, expected} == {"in", "out"}:
        return _answer(
            "feature_direction",
            "missing",
            [ent],
            expected_direction=expected,
            observed_direction=actual,
            reason="inverted_feature_direction",
        )
    return _answer("feature_direction", "unverifiable", [ent], expected_direction=expected, observed_direction=actual)


def _eval_asserted_constraint(
    params: dict[str, Any],
    entities: list[dict[str, Any]],
) -> dict[str, Any]:
    owner_name, cname = params["owner"], params["cname"]
    scope_id = None
    if owner_name:
        owners = [e for e in entities if e.get("name") == owner_name and e["kind"] in _OWNER_KINDS]
        if len(owners) != 1:
            return _answer("asserted_constraint", "unverifiable", owners, cname=cname)
        scope_id = owners[0]["id"]

    req_ids = {e["id"] for e in entities if e["kind"] in {"RequirementDefinition", "RequirementUsage"}}

    def _matches_c(e: dict[str, Any]) -> bool:
        if scope_id is not None and e.get("owner_id") != scope_id:
            return False
        return e.get("name") == cname or cname in _explicit_type_labels(e)

    asserted = [e for e in entities if e["kind"] == "AssertConstraintUsage" and _matches_c(e)]
    if asserted:
        return _answer("asserted_constraint", "covered", asserted, cname=cname)
    unasserted = [
        e
        for e in entities
        if e["kind"] == "ConstraintUsage" and e.get("owner_id") not in req_ids and _matches_c(e)
    ]
    if unasserted:
        return _answer(
            "asserted_constraint",
            "missing",
            unasserted,
            cname=cname,
            reason="unasserted_constraint_usage",
        )
    return _answer("asserted_constraint", "unverifiable", [], cname=cname)


def _eval_constraint_inequality(
    params: dict[str, Any],
    entities: list[dict[str, Any]],
    source: str,
) -> dict[str, Any]:
    left, op, right = params["left"], params["op"], params["right"]
    utf16 = source.encode("utf-16-le")
    req_ids = {e["id"] for e in entities if e["kind"] in {"RequirementDefinition", "RequirementUsage"}}

    l_pat = rf"(?:{_ID}\.)*{re.escape(left)}"
    r_pat = rf"(?:{_ID}\.)*{re.escape(right)}"
    expr_re = re.compile(rf"\b({l_pat}|{r_pat})\s*(<=|>=|==|!=|<|>)\s*({l_pat}|{r_pat})\b")

    def _is_enforced(e: dict[str, Any]) -> bool:
        if e["kind"] == "AssertConstraintUsage":
            return True
        if e["kind"] == "ConstraintUsage" and e.get("owner_id") in req_ids:
            # Verify `require` keyword directly precedes this constraint in UTF-16 source
            loc = e.get("location") or {}
            off = loc.get("offset", 0)
            prefix_start = max(0, off - 24)
            prefix = utf16[prefix_start * 2 : off * 2].decode("utf-16-le", errors="ignore")
            return bool(re.search(r"\brequire\s*$", prefix))
        return False

    unasserted_hit = None
    contradictory_hit = None
    for e in entities:
        if e["kind"] not in {"AssertConstraintUsage", "ConstraintUsage"}:
            continue
        txt = _source_text(e, utf16)
        enforced = _is_enforced(e)
        for m in expr_re.finditer(txt):
            a_tok, found_op, b_tok = m.group(1), m.group(2), m.group(3)
            a_leaf = a_tok.split(".")[-1]
            b_leaf = b_tok.split(".")[-1]
            if {a_leaf, b_leaf} != {left, right}:
                continue
            canonical = found_op if a_leaf == left else _OP_FLIP.get(found_op, found_op)
            if canonical == op:
                if enforced:
                    return _answer(
                        "constraint_inequality",
                        "covered",
                        [e],
                        left=left,
                        op=op,
                        right=right,
                    )
                unasserted_hit = e
            elif enforced and canonical in _OP_STRICT_INVERSE.get(op, set()):
                contradictory_hit = e

    if contradictory_hit is not None:
        return _answer(
            "constraint_inequality",
            "missing",
            [contradictory_hit],
            left=left,
            op=op,
            right=right,
            reason="contradictory_enforced_inequality",
        )
    if unasserted_hit is not None:
        return _answer(
            "constraint_inequality",
            "missing",
            [unasserted_hit],
            left=left,
            op=op,
            right=right,
            reason="unasserted_inequality_constraint",
        )
    return _answer("constraint_inequality", "unverifiable", [], left=left, op=op, right=right)


def evaluate_obligation(
    check_name: str,
    params: dict[str, Any],
    model: dict[str, Any] | None,
    source: str,
) -> dict[str, Any]:
    if not model or model.get("coverage") != "authored_elements_and_semantic_relationships":
        return _answer(check_name, "unverifiable", reason="no_valid_authored_graph")
    entities = model.get("entities") or []
    relations = model.get("relations") or []
    if check_name == "named_container":
        return _eval_named_container(params, entities)
    if check_name == "direct_member":
        return _eval_direct_member(params, entities, relations)
    if check_name == "specialization_link":
        return _eval_specialization(params, entities, relations)
    if check_name == "explicit_typing":
        return _eval_explicit_typing(params, entities)
    if check_name == "endpoint_multiplicity":
        return _eval_multiplicity(params, entities, relations)
    if check_name == "interface_ends":
        return _eval_interface_ends(params, entities)
    if check_name == "requirement_satisfaction":
        return _eval_satisfaction(params, entities, relations)
    if check_name == "connection_endpoints":
        return _eval_connection_endpoints(params, entities, relations)
    if check_name == "port_conjugation":
        return _eval_port_conjugation(params, entities, relations)
    if check_name == "feature_direction":
        return _eval_feature_direction(params, entities)
    if check_name == "asserted_constraint":
        return _eval_asserted_constraint(params, entities)
    if check_name == "constraint_inequality":
        return _eval_constraint_inequality(params, entities, source)
    return _answer(check_name, "unverifiable", reason="unknown_check")
