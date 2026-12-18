"""
Minimal, protocol-driven prompt builders for ThesisAgent v2 (Initial, Path A/B/C, Path D).

Design principle (`THESIS_AGENT_V2_DESIGN.md` Section 2):
  - Prompts convey only the current task, compiler evidence, retrieved syntax cards, and output protocol.
  - Authorization scope, patch parsing/splicing, content protection, and rollback are enforced by code.
"""
from __future__ import annotations

from typing import Any

from research.eval.prompts import BASE_SYSTEM_PROMPT, REPAIR_SYSTEM_PROMPT
from research.thesis_agent.cross_decl_repair import format_cross_decl_prompt_section
from research.thesis_agent.pool0_retriever import pinned_library_guidance_text

_COMPACT_RECOVERY_SYSTEM_PROMPT = (
    "Output complete, compilable OMG SysML v2 source code inside a single ```sysml ... ``` code block. "
    "Keep code concise without lengthy comments or commentary."
)

_BLOCK_PATCH_SYSTEM_PROMPT = (
    "Output ONLY authorized OMG SysML v2 patches using exact markers:\n"
    "<<<BLOCK ExactAuthorizedTargetName>>>\n"
    "<complete updated declaration (or updated/empty import line for __import_L* targets)>\n"
    "<<<END>>>\n"
    "Copy the target name verbatim from Authorized editable targets without adding any prefix.\n"
    "If you need to add new package-level import statements to an authorized package, optionally emit:\n"
    "<<<IMPORTS PackageName>>>\n"
    "private import LibraryOrPackage::*;\n"
    "<<<END>>>\n"
    "Emit sections ONLY for modified authorized targets. Do NOT output commentary or unrelated blocks."
)

_WHOLE_FILE_SCOPED_SYSTEM_PROMPT = (
    "Return ONLY the complete corrected OMG SysML v2 source code in a single ```sysml ... ``` block. "
    "Modify only authorized blocks and keep locked blocks unchanged."
)


def _format_card_examples(cards: list[dict[str, Any]]) -> str:
    if not cards:
        return ""
    blocks: list[str] = []
    for idx, card in enumerate(cards, start=1):
        summary = str(card.get("summary") or card.get("topic") or "").strip()
        src = str(card.get("sysml_source") or "").strip()
        blocks.append(
            f"### Syntax Pattern {idx} ({card.get('card_id')})\n"
            f"{summary}\n"
            f"```sysml\n{src}\n```"
        )
    return "\n\n".join(blocks)


def _format_diags(diags: list[dict[str, Any]]) -> str:
    if not diags:
        return "(no diagnostics listed)"
    rows: list[str] = []
    for idx, d in enumerate(diags, start=1):
        loc = f"line={d.get('line')} col={d.get('column')}" if d.get("line") is not None else "loc=unknown"
        count = int(d.get("count") or 1)
        scope = d.get("scope")
        extra_parts: list[str] = []
        if count > 1:
            lines = d.get("lines") or []
            line_hint = f" lines={','.join(str(x) for x in lines[:5])}" if lines else ""
            extra_parts.append(f"x{count}{line_hint}")
        if scope:
            extra_parts.append(f"scope={scope}")
        extra = f" ({'; '.join(extra_parts)})" if extra_parts else ""
        rows.append(f"{idx}. [{d.get('kind')}] {loc}{extra}: {d.get('message')}")
    return "\n".join(rows)


def _format_rejection_feedback(rejection_feedback: dict[str, Any] | None) -> str:
    if not rejection_feedback:
        return ""
    reason = str(rejection_feedback.get("reason") or "rejected")
    details = rejection_feedback.get("details") or {}
    rnd = rejection_feedback.get("round")
    lines = [f"Previous attempt (round {rnd}) rejected: `{reason}`."]
    violated = details.get("violated_blocks")
    if violated:
        lines.append(f"Violated blocks: {', '.join(str(b) for b in violated)}.")
    elif reason == "content_deletion_guard":
        lines.append(
            f"Statements dropped {details.get('best_modeling_total')} -> {details.get('cand_modeling_total')} "
            f"(trigger={details.get('trigger') or 'drop_guard'}). Preserve required constructs."
        )
    elif reason in {"malformed_patch", "unauthorized_sibling_declaration", "unauthorized_import_patch", "patch_target_out_of_scope"}:
        lines.append(f"Protocol error detail: {details}. Follow the exact output format for authorized targets only.")
    elif reason in {"semantic_evidence_loss", "semantic_relation_substitution"}:
        adv = details.get("semantic_advisory") or {}
        parts = []
        if adv.get("newly_conflicted_specs"):
            parts.append(f"conflicted_specs={adv['newly_conflicted_specs']}")
        if adv.get("relation_substitution_specs"):
            parts.append(f"replaced_relations={adv['relation_substitution_specs']}")
        if adv.get("projection_loss"):
            parts.append(f"projection_loss={adv['projection_loss']}")
        if adv.get("limit_witness_lost_both_valid"):
            parts.append(f"lost_constraints={adv['limit_witness_lost_both_valid']}")
        detail_txt = "; ".join(parts) if parts else "semantic contract violated"
        lines.append(
            f"Semantic conflict detected ({detail_txt}). Preserve the required relation kind, constraint, multiplicity, or invocation instead of altering semantics."
        )
    else:
        lines.append(
            f"Candidate had syntax_errors={rejection_feedback.get('candidate_syntax_errors')}, "
            f"total_errors={rejection_feedback.get('candidate_error_count')}."
        )
    return "\n".join(lines) + "\n\n"


def build_initial_messages(
    *,
    requirement_prompt: str,
    selected_cards: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Round 1 generation prompt grounded in retrieved Pool 0 syntax cards and verified Pilot 0.63.1 libraries."""
    cards_text = _format_card_examples(selected_cards)
    lib_guide = pinned_library_guidance_text()
    return [
        {"role": "system", "content": BASE_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"{lib_guide}\n\n"
                f"Reference syntax patterns:\n\n{cards_text}\n\n"
                f"Engineering specification:\n\n{requirement_prompt.strip()}\n\n"
                "Output the complete OMG SysML v2 source code only."
            ),
        },
    ]


def build_path_a_recovery_messages(
    *,
    requirement_prompt: str,
    selected_cards: list[dict[str, Any]],
    rejection_feedback: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """Path A: compact recovery prompt after empty output, extraction failure, or truncation (D2)."""
    cards_text = _format_card_examples(selected_cards)
    lib_guide = pinned_library_guidance_text()
    fb = _format_rejection_feedback(rejection_feedback)
    return [
        {"role": "system", "content": _COMPACT_RECOVERY_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"{fb}"
                "Previous output was incomplete or truncated. Emit a complete, concise SysML v2 model covering all requirements.\n\n"
                f"{lib_guide}\n\n"
                f"{cards_text}\n\n"
                f"Engineering specification:\n\n{requirement_prompt.strip()}\n\n"
                "Return the complete ```sysml ... ``` source code."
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
    """Path B: syntax-unblock prompt with representative clusters, +/-3 line windows, and healthy sibling anchors."""
    diags_text = _format_diags(route_info.get("prompt_diagnostics") or [])
    windows = route_info.get("syntax_windows") or []
    win_text = "\n\n".join(
        f"Lines {w['start_line']}-{w['end_line']} (anchor line {w['anchor_line']}):\n```sysml\n{w['snippet']}\n```"
        for w in windows
    )
    suppressed = int(route_info.get("suppressed_downstream_errors") or 0)
    sup_note = f"({suppressed} downstream semantic diagnostics suppressed until syntax clears.)\n" if suppressed > 0 else ""
    healthy_siblings = route_info.get("healthy_sibling_blocks") or []
    sibling_note = (
        f"Healthy balanced sibling blocks (keep intact): {', '.join(healthy_siblings)}\n\n"
        if healthy_siblings
        else ""
    )
    cards_text = _format_card_examples(selected_cards)
    lib_guide = pinned_library_guidance_text()
    fb = _format_rejection_feedback(rejection_feedback)
    cd_section = format_cross_decl_prompt_section(route_info.get("cross_decl_guidance"))

    return [
        {"role": "system", "content": REPAIR_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"{fb}"
                f"Specification:\n{requirement_prompt.strip()}\n\n"
                f"Current SysML v2 source:\n```sysml\n{current_source.strip()}\n```\n\n"
                f"Diagnostics:\n{diags_text}\n{sup_note}\n"
                f"Context windows:\n{win_text or '(see source above)'}\n\n"
                f"{sibling_note}"
                f"{cd_section}"
                f"{lib_guide}\n\n"
                f"{cards_text}\n\n"
                "Fix the syntax errors while preserving required elements. Return the complete SysML v2 source code."
            ),
        },
    ]


def align_protection_note(route_info: dict[str, Any]) -> dict[str, Any] | None:
    """Keep the heuristic keep-unchanged note consistent with the enforced scope.

    Only remove contradictory advice. Do not grant permissions or remove locks.
    A permission for a parent never authorizes editing a locked child.
    """
    guidance = route_info.get("cross_decl_guidance")
    if not guidance or not route_info.get("scope_enforced"):
        return guidance
    plan = route_info.get("authorization_plan") or {}
    editable = set(route_info.get("allowed_blocks") or []) | set(plan.get("target_spans") or {})
    protected = [
        q for q in guidance.get("protected_blocks", [])
        if not any(q == target or target.startswith(q + "::") for target in editable)
    ]
    return {**guidance, "protected_blocks": protected}


def build_path_c_scoped_messages(
    *,
    requirement_prompt: str,
    current_source: str,
    route_info: dict[str, Any],
    selected_cards: list[dict[str, Any]] | None = None,
    patch_protocol: str = "block_patch",
    controlled_v2: bool = False,
    show_target_snippets: bool = True,
    align_scope_guidance: bool = False,
    rejection_feedback: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """Path C: semantic/contract repair supporting Agentless-style block patches or whole-file control."""
    diags_text = _format_diags(route_info.get("prompt_diagnostics") or [])
    plan = route_info.get("authorization_plan") or {}
    scope_enforced = bool(route_info.get("scope_enforced"))
    block_patch_ready = bool(plan.get("block_patch_compatible")) and patch_protocol == "block_patch" and scope_enforced
    cards_text = _format_card_examples(selected_cards or [])
    cards_section = f"\n\nReference syntax patterns:\n\n{cards_text}" if cards_text else ""
    lib_guide = pinned_library_guidance_text()
    fb = _format_rejection_feedback(rejection_feedback)
    advice = align_protection_note(route_info) if align_scope_guidance else route_info.get("cross_decl_guidance")
    cd_section = format_cross_decl_prompt_section(advice)

    if controlled_v2 and scope_enforced and plan.get("block_patch_compatible"):
        # Only the output contract changes between the two located arms.
        if patch_protocol not in {"whole_file", "block_patch"}:
            raise ValueError("Unknown controlled repair protocol")
        if block_patch_ready and not show_target_snippets:
            raise ValueError("Controlled block patches require target snippets")
        targets = plan["target_spans"]
        names = sorted(targets)
        locations = ""
        if show_target_snippets:
            locations = "\n\n".join(
                f"Target `{q}` ({sp['kind']}, lines {sp['start_line']}-{sp['end_line']}):"
                f"\n```sysml\n{sp['text']}\n```"
                for q in names for sp in [targets[q]]
            ) + "\n\n"
        cd_import_pkgs = (
            sorted((plan.get("cross_decl_authorized_import_slots") or {}).keys())
            if plan.get("authorization_mode") == "graph_cross_decl"
            else []
        )
        import_rule = (
            f"You may optionally emit `<<<IMPORTS PackageName>>>` ONLY for: {', '.join(cd_import_pkgs)}."
            if cd_import_pkgs and block_patch_ready
            else "Do not add package-level imports."
        )
        common = (
            f"{fb}Specification:\n{requirement_prompt.strip()}\n\n"
            f"Current SysML v2 source:\n```sysml\n{current_source}\n```\n\n"
            f"Semantic/contract diagnostics:\n{diags_text}\n\n"
            f"Authorized targets: {', '.join(names)}\n"
            f"Locked blocks: {', '.join(sorted(route_info.get('locked_blocks') or []))}\n"
            f"Only replace authorized declarations. Preserve all other text exactly. "
            f"{import_rule} Preserve the written requirements.\n\n"
            f"{cd_section}{locations}{lib_guide}{cards_section}"
        )
        output = (
            "Return only changed targets using one section per change (copy the exact name from Authorized targets verbatim without adding prefixes):\n"
            "<<<BLOCK ExactAuthorizedTargetName>>>\n<complete declaration or replacement import>\n<<<END>>>"
            + (
                "\nFor authorized packages only, you may add imports using:\n<<<IMPORTS ExactPackageName>>>\nprivate import LibraryOrPackage::Symbol;\n<<<END>>>"
                if cd_import_pkgs
                else ""
            )
            if block_patch_ready
            else "Return only the complete corrected file in a single ```sysml ... ``` block."
        )
        return [{"role": "system", "content": output}, {"role": "user", "content": common}]

    if block_patch_ready:
        target_spans: dict[str, dict[str, Any]] = plan.get("target_spans") or {}
        targets_text = "\n\n".join(
            f"Target `{q}` ({sp.get('kind')}, lines {sp['start_line']}-{sp['end_line']}):\n```sysml\n{sp['text']}\n```"
            for q, sp in target_spans.items()
        )
        auth_import_pkgs = sorted((plan.get("authorized_import_slots") or {}).keys())
        import_note = (
            f"\nAuthorized packages for optional `<<<IMPORTS PackageName>>>` additions: {', '.join(auth_import_pkgs)}\n"
            if auth_import_pkgs
            else ""
        )
        return [
            {"role": "system", "content": _BLOCK_PATCH_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"{fb}"
                    f"Specification:\n{requirement_prompt.strip()}\n\n"
                    f"Current SysML v2 source (read-only context):\n```sysml\n{current_source.strip()}\n```\n\n"
                    f"Semantic/contract diagnostics:\n{diags_text}\n\n"
                    f"Authorized editable targets:\n{targets_text}\n"
                    f"{import_note}\n"
                    f"{lib_guide}{cards_section}\n\n"
                    "Output ONLY <<<BLOCK ExactAuthorizedTargetName>>> ... <<<END>>> (and optional <<<IMPORTS PackageName>>> ... <<<END>>>) for modified authorized targets."
                ),
            },
        ]

    allowed = route_info.get("allowed_blocks") or []
    locked = route_info.get("locked_blocks") or []
    if scope_enforced and allowed:
        scope_note = (
            f"AUTHORIZED blocks: {', '.join(allowed)}\n"
            f"LOCKED blocks (do not alter): {', '.join(locked)}"
        )
    else:
        scope_note = "Repair only the faulty declarations causing the diagnostics below."

    return [
        {"role": "system", "content": _WHOLE_FILE_SCOPED_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"{fb}"
                f"Specification:\n{requirement_prompt.strip()}\n\n"
                f"Current SysML v2 source:\n```sysml\n{current_source.strip()}\n```\n\n"
                f"{scope_note}\n\n"
                f"Semantic/contract diagnostics:\n{diags_text}\n\n"
                f"{cd_section}"
                f"{lib_guide}{cards_section}\n\n"
                "Return the complete corrected SysML v2 source code in a single ```sysml ... ``` block."
            ),
        },
    ]


def build_path_d_polish_messages(
    *,
    requirement_prompt: str,
    current_source: str,
    high_findings: list[dict[str, Any]],
    obligations: list[dict[str, Any]] | None = None,
) -> list[dict[str, str]]:
    """Path D: targeted 1-round completion of evidence-grounded missing obligations (M6)."""
    findings_lines: list[str] = []
    for idx, f in enumerate(high_findings, start=1):
        sent = str(f.get("requirement_sentence") or "").strip()
        sent_note = f' | Spec sentence: "{sent}"' if sent else ""
        findings_lines.append(
            f"{idx}. [{f.get('code')}] ({f.get('target')}): {f.get('message')}{sent_note}"
        )
    findings_text = "\n".join(findings_lines)

    covered_obs = [
        ob for ob in (obligations or []) if ob.get("status") == "covered"
    ]
    covered_note = ""
    if covered_obs:
        covered_items = "\n".join(
            f"- [{ob.get('code')}] {ob.get('target')}"
            for ob in covered_obs[:12]
        )
        covered_note = (
            f"\nAlready-verified obligations (MUST remain satisfied and intact):\n{covered_items}\n"
        )

    return [
        {"role": "system", "content": REPAIR_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Specification:\n{requirement_prompt.strip()}\n\n"
                f"Current compilable SysML v2 source:\n```sysml\n{current_source.strip()}\n```\n\n"
                f"Detected missing verifiable obligations:\n{findings_text}\n"
                f"{covered_note}\n"
                "Repair ONLY the listed missing verifiable semantic obligations using formal OMG SysML v2 "
                "constructs (e.g., formal flows/connections/transitions, `terminate`, `snapshot`/`timeslice`, "
                "`event occurrence`, `if`/`while`/`for`/`assign`, `assert constraint`, `require`, crossing "
                "multiplicities on `end`, or properly nested/`about`-targeted metadata) while preserving "
                "compilation, existing element names, and all already-verified obligations. Return the complete "
                "SysML v2 source code."
            ),
        },
    ]
