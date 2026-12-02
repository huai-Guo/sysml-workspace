"""
Internal static semantic auditor for SysML v2 models (ThesisAgent D4 mechanism).

IMPORTANT:
  - Strictly an INTERNAL bug-finder & repair hint mechanism inside `ThesisAgent`.
  - Never exposed or claimed as an external evaluation metric.
  - Task-instance-agnostic: checks generic SysML v2 structural/behavioral patterns
    on comment-stripped source (`behavior_linearized_branch`, `state_machine_no_transitions`,
    `port_missing_direction`, `requirement_unformalized`, `variation_uncoupled_in_constraints`).
"""
from __future__ import annotations

import re
from typing import Any

from research.thesis_agent.scope_guard import strip_comments_and_strings

_IDENT = r"[A-Za-z_][A-Za-z0-9_]*"

_ACTION_DEF_RE = re.compile(rf"\baction\s+def\s+({_IDENT})\s*\{{")
_STATE_DEF_RE = re.compile(rf"\b(?:exhibit\s+)?state(?:\s+def)?\s+({_IDENT})\s*\{{")
_PORT_DEF_RE = re.compile(rf"\bport\s+def\s+({_IDENT})\b([^{{;]*)(?:\{{|;)")
_REQ_DEF_RE = re.compile(rf"\brequirement\s+def\s+(?:<[^>]+>\s*)?({_IDENT})\s*\{{")
_PART_DEF_RE = re.compile(rf"\bpart\s+def\s+({_IDENT})\b([^{{;]*)\{{")


def _extract_brace_body(source: str, open_brace_idx: int) -> tuple[str, int] | None:
    if open_brace_idx < 0 or open_brace_idx >= len(source) or source[open_brace_idx] != "{":
        return None
    depth = 0
    for idx in range(open_brace_idx, len(source)):
        ch = source[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return source[open_brace_idx + 1 : idx], idx
    return None


def _check_behavior_flows(
    *,
    requirement_prompt: str,
    clean_source: str,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    req_mentions_branch = bool(
        re.search(
            r"\b(?:either|branch\w*|transition\w*|or\s+(?:advance|return|move|go|resume|exit)|state\s+machine)\b",
            requirement_prompt,
            re.IGNORECASE,
        )
    )

    # 1. Flat action def with accept sub-actions linearized into one bare `first ...; then ...;` chain
    for m in _ACTION_DEF_RE.finditer(clean_source):
        name = m.group(1)
        body_info = _extract_brace_body(clean_source, m.end() - 1)
        if not body_info:
            continue
        body, _ = body_info
        has_accept = bool(re.search(r"\baccept\b", body))
        steps = re.findall(rf"\b(first|then)\s+({_IDENT})\s*;", body)
        has_control_branch = bool(re.search(r"\b(?:decide|fork|if\s+.+\s+then)\b", body))
        has_binary_succession = bool(re.search(rf"\bsuccession\b|\bfirst\s+{_IDENT}\s+then\s+{_IDENT}\b", body))
        if has_accept and steps and not has_control_branch and not has_binary_succession:
            then_targets = [target for kw, target in steps if kw == "then"]
            # Repeated arrival at the same state-like action inside a single unbranched chain
            # indicates serialized paths rather than branching alternatives (e.g., ann_139).
            if any(then_targets.count(t) >= 2 for t in set(then_targets)):
                findings.append(
                    {
                        "code": "behavior_linearized_branch",
                        "confidence": "high",
                        "target": name,
                        "message": (
                            f"`action def {name}` uses a single unbranched `first ...; then ...;` chain where "
                            "multiple `accept` paths revisit the same step sequentially instead of explicit branching "
                            "(`state def` transitions or explicit `first <src> then <dst>` / `decide` branches)."
                        ),
                    }
                )

    # 2. State machine with >=3 states but zero transitions
    if req_mentions_branch:
        for m in _STATE_DEF_RE.finditer(clean_source):
            name = m.group(1)
            body_info = _extract_brace_body(clean_source, m.end() - 1)
            if not body_info:
                continue
            body, _ = body_info
            state_count = len(re.findall(rf"\bstate\s+{_IDENT}\b", body))
            trans_count = len(re.findall(r"\btransition\b|\bfirst\s+\w+\s+(?:accept\s+|if\s+|then\s+)", body))
            if state_count >= 3 and trans_count == 0:
                findings.append(
                    {
                        "code": "state_machine_no_transitions",
                        "confidence": "high",
                        "target": name,
                        "message": (
                            f"State container `{name}` declares {state_count} sub-states with zero explicit transitions, "
                            "whereas the specification describes event-driven transitions/branches."
                        ),
                    }
                )
    return findings


def _check_port_directions(
    *,
    requirement_prompt: str,
    clean_source: str,
) -> list[dict[str, Any]]:
    req_directional_ports = bool(
        re.search(r"\bport(?:s)?\b", requirement_prompt, re.IGNORECASE)
        and re.search(
            r"\b(?:directional|input\s+and\s+output|output\s+and\s+input|in/out|transfer\w*|mating)\b",
            requirement_prompt,
            re.IGNORECASE,
        )
    )
    if not req_directional_ports:
        return []

    port_defs_with_features: list[str] = []
    has_directed_feature = False
    for m in _PORT_DEF_RE.finditer(clean_source):
        pname = m.group(1)
        tail_idx = m.end() - 1
        if clean_source[tail_idx] == "{":
            body_info = _extract_brace_body(clean_source, tail_idx)
            if not body_info:
                continue
            body, _ = body_info
            if re.search(r"\b(?:item|attribute|ref|flow)\b", body):
                port_defs_with_features.append(pname)
            if re.search(r"\b(?:in|out|inout)\s+(?:item|attribute|ref|flow|[A-Za-z_])", body):
                has_directed_feature = True

    has_conjugation = bool(re.search(r":\s*~", clean_source))
    if port_defs_with_features and not has_directed_feature and not has_conjugation:
        return [
            {
                "code": "port_missing_direction",
                "confidence": "high",
                "target": ", ".join(port_defs_with_features),
                "message": (
                    f"Requirement requests directional transfer ports, and `port def` block(s) "
                    f"({', '.join(port_defs_with_features)}) declare features without explicit `in`/`out`/`inout` "
                    "directions or conjugated `~` port usages."
                ),
            }
        ]
    return []


def _check_constraints_and_variations(
    *,
    requirement_prompt: str,
    raw_source: str,
    clean_source: str,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    req_has_formal_rule = bool(
        re.search(
            r"\b(?:must|shall|exceed|greater\s+than|less\s+than|at\s+least|at\s+most|"
            r"constraint|compatible|exclusively|limit|rule|paired|pairs)\b|<=|>=|==",
            requirement_prompt,
            re.IGNORECASE,
        )
    )

    # 1. `requirement def` containing `doc` prose but zero formal `constraint` expressions
    if req_has_formal_rule:
        doc_only_reqs: list[str] = []
        for m in _REQ_DEF_RE.finditer(clean_source):
            rname = m.group(1)
            open_idx = m.end() - 1
            clean_body_info = _extract_brace_body(clean_source, open_idx)
            raw_body_info = _extract_brace_body(raw_source, open_idx)
            if not clean_body_info or not raw_body_info:
                continue
            clean_body, _ = clean_body_info
            raw_body, _ = raw_body_info
            has_doc = bool(re.search(r"\bdoc\b|/\*|//", raw_body))
            has_formal_constraint = bool(
                re.search(
                    r"\b(?:require\s+constraint|assume\s+constraint|assert\s+constraint|constraint)\b"
                    r"|==|!=|<=|>=|<|>",
                    clean_body,
                )
            )
            if has_doc and not has_formal_constraint:
                doc_only_reqs.append(rname)

        # Only flag if the entire model also lacks `require constraint` elsewhere when a requirement def is doc-only.
        if doc_only_reqs and not re.search(r"\brequire\s+constraint\b", clean_source):
            findings.append(
                {
                    "code": "requirement_unformalized",
                    "confidence": "high",
                    "target": ", ".join(doc_only_reqs[:5]),
                    "message": (
                        f"Requirement definition(s) ({', '.join(doc_only_reqs[:5])}) document rules only in `doc` prose "
                        "and omit formal `require constraint { ... }` expressions."
                    ),
                }
            )

    # 2. Optional action/part usages + boolean flags + assert constraints where optional action is never referenced
    for m in _PART_DEF_RE.finditer(clean_source):
        pname = m.group(1)
        body_info = _extract_brace_body(clean_source, m.end() - 1)
        if not body_info:
            continue
        body, _ = body_info
        bool_attrs = re.findall(
            rf"\battribute\s+({_IDENT})\s*:\s*(?:ScalarValues::)?Boolean\b",
            body,
        )
        optional_actions = re.findall(
            rf"\b(?:variation\s+)?action\s+({_IDENT})\s*:\s*{_IDENT}\s*\[\s*0\s*\.\.\s*(?:1|\*)\s*\]",
            body,
        )
        if not bool_attrs or not optional_actions:
            continue

        constraint_bodies: list[str] = []
        for cm in re.finditer(rf"\b(?:assert|require|assume)?\s*constraint(?:\s+{_IDENT})?\s*\{{", body):
            c_info = _extract_brace_body(body, cm.end() - 1)
            if c_info:
                constraint_bodies.append(c_info[0])
        if not constraint_bodies:
            continue

        all_c_text = "\n".join(constraint_bodies)
        bool_used = any(re.search(rf"\b{re.escape(b)}\b", all_c_text) for b in bool_attrs)
        uncoupled = [
            act for act in optional_actions if not re.search(rf"\b{re.escape(act)}\b", all_c_text)
        ]
        if bool_used and uncoupled:
            findings.append(
                {
                    "code": "variation_uncoupled_in_constraints",
                    "confidence": "high",
                    "target": f"{pname}: {', '.join(uncoupled)}",
                    "message": (
                        f"`part def {pname}` constrains boolean flag(s) ({', '.join(bool_attrs)}) without binding "
                        f"them to optional behavioral usage(s) ({', '.join(uncoupled)}); compatibility rules may be "
                        "unenforced on actual action occurrences."
                    ),
                }
            )

    return findings


def audit_valid_model(
    *,
    requirement_prompt: str,
    source: str,
    semantic_model: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """
    Run internal static semantic checks on comment-stripped SysML v2 source.

    Returns high-precision defect hints used only inside ThesisAgent Path D.
    """
    _ = semantic_model  # Reserved for future Pilot graph extensions; pure source audit is fast & self-contained.
    if not source.strip():
        return []
    clean = strip_comments_and_strings(source, mask_single_quotes=True)
    findings: list[dict[str, Any]] = []
    findings.extend(_check_behavior_flows(requirement_prompt=requirement_prompt, clean_source=clean))
    findings.extend(_check_port_directions(requirement_prompt=requirement_prompt, clean_source=clean))
    findings.extend(
        _check_constraints_and_variations(
            requirement_prompt=requirement_prompt,
            raw_source=source,
            clean_source=clean,
        )
    )
    return findings
