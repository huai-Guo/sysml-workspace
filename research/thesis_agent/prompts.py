"""
Prompt builders for the 4-round ThesisAgent (Initial, Path A/B/C Repair, Path D Polish).

All prompts remain strictly task-instance-agnostic and forbid content deletion.
"""
from __future__ import annotations

from typing import Any

from research.eval.prompts import BASE_SYSTEM_PROMPT, REPAIR_SYSTEM_PROMPT
from research.thesis_agent.pool0_retriever import pinned_library_guidance_text

_TRUNCATION_SYSTEM_PROMPT = """You write concise, valid OMG SysML v2 source code.
Do NOT exhaust output length on repetitive comments or boilerplate prose.
Output ONLY complete, compilable SysML v2 source code inside a single ```sysml ... ``` code block."""

_SCOPED_REPAIR_SYSTEM_PROMPT = """You perform scoped, minimal-perturbation repair on OMG SysML v2 source code.
Return ONLY the complete corrected SysML v2 source code enclosed in a single ```sysml ... ``` code block.
Do NOT explain the changes or add commentary outside the code.
CRITICAL CONTRACT:
1. Keep all LOCKED blocks outside ALLOWED_TO_EDIT completely unchanged (byte-for-byte identical).
2. Restrict your edits to the listed ALLOWED_TO_EDIT block(s), their 1-hop interface/type dependencies, and package imports if needed.
3. NEVER delete required parts, ports, connections, flows, actions, states, transitions, constraints, or requirements just to silence errors."""


def _format_card_examples(cards: list[dict[str, Any]]) -> str:
    blocks: list[str] = []
    for idx, card in enumerate(cards, start=1):
        summary = str(card.get("summary") or card.get("topic") or "").strip()
        src = str(card.get("sysml_source") or "").strip()
        blocks.append(
            f"### Reference Syntax Pattern {idx} ({card.get('card_id')})\n"
            f"Construct focus: {summary}\n"
            f"```sysml\n{src}\n```"
        )
    return "\n\n".join(blocks)


def _format_diags(diags: list[dict[str, Any]]) -> str:
    if not diags:
        return "(no diagnostics listed)"
    rows: list[str] = []
    for idx, d in enumerate(diags, start=1):
        loc = f"line={d.get('line')} column={d.get('column')}" if d.get("line") is not None else "location=unknown"
        rows.append(f"{idx}. [{d.get('severity')}/{d.get('kind')}] {loc}: {d.get('message')}")
    return "\n".join(rows)


def _format_rejection_feedback(rejection_feedback: dict[str, Any] | None) -> str:
    if not rejection_feedback:
        return ""
    reason = str(rejection_feedback.get("reason") or "rejected")
    details = rejection_feedback.get("details") or {}
    rnd = rejection_feedback.get("round")
    lines = [
        f"IMPORTANT — Previous repair attempt (round {rnd}) was REJECTED and rolled back (reason: `{reason}`)."
    ]
    if reason == "out_of_scope_modification":
        violated = details.get("violated_blocks") or []
        lines.append(
            f"Violated locked block(s): {', '.join(str(b) for b in violated)}. "
            "Do NOT touch or reformat any LOCKED block; keep every locked block byte-for-byte identical."
        )
    elif reason == "content_deletion_guard":
        lines.append(
            f"Modeling statements dropped from {details.get('best_modeling_total')} to {details.get('cand_modeling_total')} "
            f"(entities {details.get('best_entity_count')} -> {details.get('cand_entity_count')}). "
            "Fix the errors WITHOUT deleting required elements."
        )
    else:
        lines.append(
            f"Previous candidate still had syntax_errors={rejection_feedback.get('candidate_syntax_errors')}, "
            f"total_errors={rejection_feedback.get('candidate_error_count')}. "
            "Try a materially different minimal fix targeted directly at the listed diagnostics."
        )
    return "\n".join(lines) + "\n\n"


def build_initial_messages(
    *,
    requirement_prompt: str,
    selected_cards: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Build Round 1 Definition-Usage contract-grounded generation prompt."""
    cards_text = _format_card_examples(selected_cards)
    lib_guide = pinned_library_guidance_text()
    return [
        {"role": "system", "content": BASE_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                "Apply clean SysML v2 Definition-Usage decomposition: lock down shared `port def` directions (`in`/`out`), "
                "interfaces/connections/flows, states/transitions, and formal `assert`/`require constraint` bindings cleanly.\n\n"
                f"{lib_guide}\n\n"
                f"Abstract reference syntax patterns selected for this specification:\n\n{cards_text}\n\n"
                f"Engineering specification:\n\n{requirement_prompt.strip()}\n\n"
                "Generate the complete OMG SysML v2 source code only."
            ),
        },
    ]


def build_path_a_recovery_messages(
    *,
    requirement_prompt: str,
    selected_cards: list[dict[str, Any]],
    rejection_feedback: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """Path A: compact recovery prompt after empty output or token truncation (C1.1 / D2)."""
    cards_text = _format_card_examples(selected_cards[:2])
    fb = _format_rejection_feedback(rejection_feedback)
    return [
        {"role": "system", "content": _TRUNCATION_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"{fb}"
                "The previous generation ran out of token budget before emitting complete code.\n"
                "Write a clean, compact, complete SysML v2 model covering every requirement concisely "
                "(skip verbose doc comments, keep identifiers concise, always import `private import ScalarValues::*;`).\n\n"
                f"{cards_text}\n\n"
                f"Engineering specification:\n\n{requirement_prompt.strip()}\n\n"
                "Return the complete ```sysml ... ``` source code immediately."
            ),
        },
    ]


def build_path_b_syntax_messages(
    *,
    requirement_prompt: str,
    current_source: str,
    route_info: dict[str, Any],
    selected_cards: list[dict[str, Any]],
    rejection_feedback: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """Path B: syntax-unblock prompt highlighting representative syntax windows without downstream noise."""
    diags_text = _format_diags(route_info.get("prompt_diagnostics") or [])
    windows = route_info.get("syntax_windows") or []
    win_text = "\n\n".join(
        f"Lines {w['start_line']}-{w['end_line']} (near error line {w['anchor_line']}):\n```sysml\n{w['snippet']}\n```"
        for w in windows
    )
    suppressed = int(route_info.get("suppressed_downstream_errors") or 0)
    note = (
        f"(Note: {suppressed} downstream semantic diagnostics were suppressed until these syntax errors clear.)\n"
        if suppressed > 0
        else ""
    )
    cards_text = _format_card_examples(selected_cards[:2])
    lib_guide = pinned_library_guidance_text()
    fb = _format_rejection_feedback(rejection_feedback)

    return [
        {"role": "system", "content": REPAIR_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"{fb}"
                f"Original engineering specification:\n{requirement_prompt.strip()}\n\n"
                f"Current SysML v2 source:\n```sysml\n{current_source.strip()}\n```\n\n"
                f"Priority syntax diagnostics from OMG SysML v2 Pilot:\n{diags_text}\n{note}\n"
                f"Error context windows:\n{win_text or '(see full source above)'}\n\n"
                f"{lib_guide}\n\n"
                f"Reference syntax reminder:\n{cards_text}\n\n"
                "Fix the syntax blockers while preserving all required parts, ports, behaviors, and constraints. "
                "Return the complete corrected SysML v2 source code only."
            ),
        },
    ]


def build_path_c_scoped_messages(
    *,
    requirement_prompt: str,
    current_source: str,
    route_info: dict[str, Any],
    rejection_feedback: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """Path C: scoped semantic/contract repair prompt locking unaffected healthy blocks."""
    diags_text = _format_diags(route_info.get("prompt_diagnostics") or [])
    allowed = route_info.get("allowed_blocks") or []
    locked = route_info.get("locked_blocks") or []
    scope_enforced = bool(route_info.get("scope_enforced"))
    lib_guide = pinned_library_guidance_text()
    fb = _format_rejection_feedback(rejection_feedback)

    if scope_enforced and allowed:
        scope_note = (
            f"ALLOWED_TO_EDIT blocks (including 1-hop dependencies): {', '.join(allowed)}\n"
            f"LOCKED_BLOCKS (must remain byte-for-byte unchanged): {', '.join(locked)}"
        )
    else:
        scope_note = (
            "Keep unaffected blocks unchanged and repair only the definitions/usages causing the diagnostics below."
        )

    return [
        {"role": "system", "content": _SCOPED_REPAIR_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"{fb}"
                f"Original engineering specification:\n{requirement_prompt.strip()}\n\n"
                f"Current SysML v2 source (0 syntax errors; remaining semantic/type/contract diagnostics):\n"
                f"```sysml\n{current_source.strip()}\n```\n\n"
                f"{scope_note}\n\n"
                f"Semantic/contract diagnostics:\n{diags_text}\n\n"
                f"{lib_guide}\n\n"
                "Repair ONLY the faulty scopes/imports and return the complete SysML v2 source code."
            ),
        },
    ]


def build_path_d_polish_messages(
    *,
    requirement_prompt: str,
    current_source: str,
    high_findings: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Path D: targeted 1-round completion of high-confidence internal static findings (D4)."""
    findings_text = "\n".join(
        f"{idx}. [{f.get('code')}] ({f.get('target')}): {f.get('message')}"
        for idx, f in enumerate(high_findings, start=1)
    )
    return [
        {"role": "system", "content": REPAIR_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Original engineering specification:\n{requirement_prompt.strip()}\n\n"
                f"Current compilable SysML v2 source:\n```sysml\n{current_source.strip()}\n```\n\n"
                "The model compiles cleanly, but static structural/semantic inspection detected explicit "
                "high-confidence omissions relative to the specification:\n"
                f"{findings_text}\n\n"
                "Add the missing formal constructs (such as explicit branch transitions, directional `in`/`out` port "
                "modifiers, or formal `require constraint` / binding rules) cleanly without breaking compilation or "
                "deleting any existing required elements. Return the complete SysML v2 source code only."
            ),
        },
    ]
