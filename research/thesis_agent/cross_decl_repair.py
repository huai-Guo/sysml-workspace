"""Stage 2 minimal cross-declaration repair engine (candidate preset `cross_decl_v1`).

Unifies:
1. Rollback-gated deterministic unblock cascade (unique syntax anchor -> unique
   sibling/stdlib/chain reference probe -> binding_repair_v1) within the existing
   pre-repair Pilot probe budget (zero extra LLM calls, strictly no-op on valid drafts).
2. Minimal cross-declaration guidance for multi-solution LLM prompts (root-cause
   groups, related definitions/usages, protected blocks, and satisfaction conditions).
3. Explicit decision taxonomy separating `scope_insufficient`,
   `protected_block_violated`, `target_not_repaired`, and `semantic_evidence_loss`.

Zero sample IDs, model names, or reference models. Never alters C2 default presets.
"""

from __future__ import annotations

import asyncio
import json
from collections import Counter, defaultdict
from typing import Any

from sysml_workspace.parser.ast_blocks import scan_sysml_blocks
from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult

from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.fidelity import diff as fidelity_diff
from research.thesis_agent.fidelity import observe as fidelity_observe
from research.thesis_agent.patch_engine import (
    _strip_comments_and_strings,
    find_package_import_slots,
)
from research.thesis_agent.semantic_checks import (
    compare_semantic_reports,
    evaluate_semantic_specs,
    extract_semantic_specs,
    relation_substitution,
)
from research.thesis_agent.stage1_diagnostics import (
    analyze_semantic_dependencies,
    analyze_syntax_blockers,
    propose_reference_unblock,
    propose_syntax_unblock,
)


def _snapshot_to_val_result(snap: Any) -> SysMLValidationResult:
    diags = tuple(
        SysMLDiagnostic(
            severity=d.get("severity", "error"),
            kind=d.get("kind", "semantic"),
            message=d.get("message", ""),
            line=d.get("line"),
            column=d.get("column"),
            offset=d.get("offset"),
            length=d.get("length"),
            code=d.get("code"),
        )
        for d in (snap.diagnostics or [])
    )
    return SysMLValidationResult(
        valid=snap.valid,
        diagnostics=diags,
        semantic_model=snap.semantic_model,
        partial_model=snap.partial_model,
        source_sha256=snap.source_sha256,
    )


def _error_multiset(val: SysMLValidationResult) -> Counter[tuple[Any, ...]]:
    return Counter(
        (d.kind, d.code, d.message) for d in val.diagnostics if d.severity == "error"
    )


def _count_errors(val: SysMLValidationResult) -> tuple[int, int, int]:
    errs = [d for d in val.diagnostics if d.severity == "error"]
    syn = sum(d.kind == "syntax" for d in errs)
    ref = sum("resolve reference" in d.message.lower() for d in errs)
    return len(errs), syn, ref


def _is_validator_error(val: SysMLValidationResult) -> bool:
    return any(
        d.severity == "error" and "validator failed" in d.message.lower()
        for d in val.diagnostics
    )


def _propose_batched_reference_unblocks(
    source: str, val: SysMLValidationResult
) -> list[tuple[str, dict[str, Any]]]:
    """Batch unique imports targeting the same package, followed by atomic proposals.

    Grouping multiple missing sibling-package or stdlib imports destined for the
    same owning package into a single atomic probe avoids exhausting `max_probes`
    on multi-symbol package imports while preserving strict zero-new-error rollback.
    """
    atomic = propose_reference_unblock(source, val)
    if not atomic:
        return []

    pkg_slots = find_package_import_slots(source)
    clean_src = _strip_comments_and_strings(source, mask_single_quotes=True)
    by_pkg: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for _, op in atomic:
        if op["operation"] in {
            "missing_sibling_package_import",
            "missing_stdlib_import",
        }:
            pq = op.get("package")
            imp = op.get("import")
            if pq and pq in pkg_slots and imp:
                by_pkg[pq].append(op)

    batched: list[tuple[str, dict[str, Any]]] = []
    for pq, ops in sorted(by_pkg.items()):
        if len(ops) < 2:
            continue
        unique_imports = sorted({o["import"] for o in ops})
        insert_lines = [
            f"\n    private import {imp};"
            for imp in unique_imports
            if imp not in clean_src
        ]
        if len(insert_lines) < 2:
            continue
        slot = pkg_slots[pq]
        cand_src = source[:slot] + "".join(insert_lines) + source[slot:]
        batched.append(
            (
                cand_src,
                {
                    "operation": "batched_package_imports",
                    "package": pq,
                    "imports": unique_imports,
                    "count": len(insert_lines),
                },
            )
        )
    return [*batched, *atomic]


async def run_cross_decl_syntax_probe(
    snap: Any,
    validator: Any,
    val_lock: asyncio.Lock,
    config: ThesisAgentConfig,
    *,
    max_probes: int | None = None,
) -> tuple[Any, int]:
    """Phase A: High-confidence localized syntax unblock (up to 2 steps within budget)."""
    from research.thesis_agent.scope_guard import (
        _validate_locked,
        build_candidate_snapshot,
    )

    if (
        not config.enable_cross_decl_repair
        or not config.enable_deterministic_pre_repair
        or snap.valid
        or snap.syntax_errors <= 0
        or not snap.extracted_ok
        or snap.truncated
        or not snap.source.strip()
    ):
        return snap, 0

    budget = (
        config.max_pre_repair_pilot_probes if max_probes is None else max(0, max_probes)
    )
    if budget <= 0:
        return snap, 0

    cur = snap
    cur_val = _snapshot_to_val_result(cur)
    ops_log: list[dict[str, Any]] = list(cur.pre_repair_ops or [])
    probes_used = 0
    syntax_steps = 0

    while cur.syntax_errors > 0 and probes_used < budget and syntax_steps < 2:
        proposal = propose_syntax_unblock(cur.source, cur_val)
        if not proposal:
            break
        cand_src, step_ops = proposal
        if cand_src == cur.source:
            break
        syntax_steps += 1
        cand_val = await _validate_locked(
            validator, val_lock, cand_src, config.pinned_pilot_version
        )
        probes_used += 1
        if _is_validator_error(cand_val):
            ops_log.append(
                {
                    "operation": "cross_decl_syntax_unblock",
                    "accepted": False,
                    "reason": "validator_exception",
                    "steps": step_ops,
                }
            )
            break
        _, cur_syn, _ = _count_errors(cur_val)
        _, cand_syn, _ = _count_errors(cand_val)
        if cand_syn >= cur_syn:
            ops_log.append(
                {
                    "operation": "cross_decl_syntax_unblock",
                    "accepted": False,
                    "reason": f"syntax_not_reduced:{cur_syn}->{cand_syn}",
                    "steps": step_ops,
                }
            )
            break
        ops_log.append(
            {
                "operation": "cross_decl_syntax_unblock",
                "accepted": True,
                "syntax_before": cur_syn,
                "syntax_after": cand_syn,
                "steps": step_ops,
            }
        )
        cur = build_candidate_snapshot(
            round_idx=cur.round_idx,
            source=cand_src,
            extracted_ok=True,
            truncated=False,
            val_result=cand_val,
            pre_repair_ops=list(ops_log),
        )
        cur_val = cand_val
        if cur.valid:
            return cur, probes_used

    cur.pre_repair_ops = list(ops_log)
    return cur, probes_used


async def run_cross_decl_semantic_probe(
    snap: Any,
    validator: Any,
    val_lock: asyncio.Lock,
    config: ThesisAgentConfig,
    *,
    max_probes: int | None = None,
) -> tuple[Any, int]:
    """Phase B+C: Syntax-clean zero-new-error reference unblock + binding_repair_v1."""
    from research.thesis_agent.scope_guard import (
        _validate_locked,
        build_candidate_snapshot,
        run_binding_probe,
    )

    if (
        not config.enable_cross_decl_repair
        or not config.enable_deterministic_pre_repair
        or snap.valid
        or snap.syntax_errors > 0
        or not snap.extracted_ok
        or snap.truncated
        or not snap.source.strip()
    ):
        return snap, 0

    budget = (
        config.max_pre_repair_pilot_probes if max_probes is None else max(0, max_probes)
    )
    if budget <= 0:
        return snap, 0

    cur = snap
    cur_val = _snapshot_to_val_result(cur)
    ops_log: list[dict[str, Any]] = list(cur.pre_repair_ops or [])
    probes_used = 0

    tried_keys: set[str] = set()
    while not cur.valid and cur.syntax_errors == 0 and probes_used < budget:
        proposals = _propose_batched_reference_unblocks(cur.source, cur_val)
        chosen = None
        for cand_src, op_meta in proposals:
            key = json.dumps(op_meta, sort_keys=True)
            if key not in tried_keys and cand_src != cur.source:
                tried_keys.add(key)
                chosen = (cand_src, op_meta)
                break
        if chosen is None:
            break
        cand_src, op_meta = chosen
        cand_val = await _validate_locked(
            validator, val_lock, cand_src, config.pinned_pilot_version
        )
        probes_used += 1
        if _is_validator_error(cand_val):
            ops_log.append(
                {
                    "operation": "cross_decl_reference_unblock",
                    "accepted": False,
                    "reason": "validator_exception",
                    "detail": op_meta,
                }
            )
            continue
        cur_ms, cand_ms = _error_multiset(cur_val), _error_multiset(cand_val)
        cur_tot, cur_syn, cur_ref = _count_errors(cur_val)
        cand_tot, cand_syn, cand_ref = _count_errors(cand_val)
        new_errs = sum((cand_ms - cur_ms).values())
        if cand_syn > cur_syn or new_errs > 0:
            ops_log.append(
                {
                    "operation": "cross_decl_reference_unblock",
                    "accepted": False,
                    "reason": (
                        "introduced_syntax"
                        if cand_syn > cur_syn
                        else f"introduced_new_errors:{new_errs}"
                    ),
                    "detail": op_meta,
                }
            )
            continue
        if not (cand_val.valid or cand_ref < cur_ref or cand_tot < cur_tot):
            ops_log.append(
                {
                    "operation": "cross_decl_reference_unblock",
                    "accepted": False,
                    "reason": "no_error_drop",
                    "detail": op_meta,
                }
            )
            continue
        ops_log.append(
            {
                "operation": "cross_decl_reference_unblock",
                "accepted": True,
                "errors_before": cur_tot,
                "errors_after": cand_tot,
                "detail": op_meta,
            }
        )
        cur = build_candidate_snapshot(
            round_idx=cur.round_idx,
            source=cand_src,
            extracted_ok=True,
            truncated=False,
            val_result=cand_val,
            pre_repair_ops=list(ops_log),
        )
        cur_val = cand_val

    cur.pre_repair_ops = list(ops_log)

    if (
        config.enable_binding_repair
        and not cur.valid
        and cur.syntax_errors == 0
        and probes_used < budget
    ):
        cur, bind_used = await run_binding_probe(cur, validator, val_lock, config)
        probes_used += bind_used

    return cur, probes_used


async def run_cross_decl_deterministic_probe(
    snap: Any,
    validator: Any,
    val_lock: asyncio.Lock,
    config: ThesisAgentConfig,
    *,
    max_probes: int | None = None,
) -> tuple[Any, int]:
    """Run full Phase A (syntax) -> Phase B (reference) -> Phase C (binding) cascade."""
    budget = (
        config.max_pre_repair_pilot_probes if max_probes is None else max(0, max_probes)
    )
    cur, used_a = await run_cross_decl_syntax_probe(
        snap, validator, val_lock, config, max_probes=budget
    )
    if cur.valid or cur.syntax_errors > 0 or used_a >= budget:
        return cur, used_a
    cur, used_bc = await run_cross_decl_semantic_probe(
        cur, validator, val_lock, config, max_probes=budget - used_a
    )
    return cur, used_a + used_bc


def build_cross_decl_guidance(
    source: str,
    val_result: SysMLValidationResult,
    route_info: dict[str, Any],
) -> dict[str, Any]:
    """Build structured root-cause, related-declaration, and protected-block context."""
    route = route_info.get("route")
    all_spans = {
        s.qualified_name: s
        for s in scan_sysml_blocks(source)
        if s.kind != "Package" and s.is_block
    }

    if route == "path_b_syntax_unblock":
        analysis = analyze_syntax_blockers(source, val_result)
        scope_proto = analysis.get("local_scope_prototype") or {}
        groups = [
            {
                "hypothesis": g["hypothesis"],
                "confidence": g["confidence"],
                "declaration": g["affected_declaration"],
                "lines": sorted(
                    {
                        r["line"]
                        for r in g["affected_references"]
                        if r.get("line") is not None
                    }
                )[:6],
                "unknowns": g["unknowns"],
            }
            for g in (analysis.get("groups") or [])[:6]
        ]
        return {
            "mode": "syntax_localized",
            "scope_status": scope_proto.get("scope_status"),
            "root_cause_groups": groups,
            "related_snippets": [],
            "protected_blocks": scope_proto.get("protected_healthy_siblings") or [],
            "conditions": [
                "Clear the syntax errors inside the affected declaration(s) first.",
                "Keep all listed protected healthy sibling blocks unchanged.",
                "Preserve existing requirements, relations, constraints, and behaviors.",
            ],
            "unknowns": analysis.get("unknowns") or [],
        }

    analysis = analyze_semantic_dependencies(source, val_result)
    min_plan = analysis.get("minimal_authorization_plan") or {}
    groups = []
    for g in (analysis.get("groups") or [])[:8]:
        entry: dict[str, Any] = {
            "group_type": g["group_type"],
            "hypothesis": g["hypothesis"],
            "confidence": g["confidence"],
            "lines": sorted(
                {
                    r["line"]
                    for r in g["affected_references"]
                    if r.get("line") is not None
                }
            )[:6],
            "related_declarations": g.get("related_declarations") or [],
            "unknowns": g.get("unknowns") or [],
        }
        if g.get("symbol"):
            entry["symbol"] = g["symbol"]
        if g.get("code"):
            entry["code"] = g["code"]
        if g.get("details"):
            entry["hint"] = {
                k: v
                for k, v in g["details"].items()
                if k
                in {
                    "candidate_import",
                    "candidate_chain",
                    "definition_targets",
                    "candidate_owners",
                }
            }
        groups.append(entry)

    # Extract concise snippets of dependency-related definitions/usages (not already errored)
    related_snippets = []
    for q in (min_plan.get("dependency_related_blocks") or [])[:4]:
        sp = all_spans.get(q)
        if not sp:
            continue
        snippet = sp.slice_text(source)
        if len(snippet) > 900:
            snippet = snippet[:900] + "\n/* ... truncated ... */"
        related_snippets.append(
            {
                "qualified_name": q,
                "kind": sp.kind,
                "start_line": sp.start_line,
                "end_line": sp.end_line,
                "text": snippet,
            }
        )

    conditions = [
        "Resolve the grouped root causes across the minimal set of errored and related declarations.",
        "Do not modify protected blocks outside the authorized minimal scope.",
        "Do not drop or weaken asserted constraints, relation kinds (bind/allocate/flow), or required action invocations.",
    ]
    if min_plan.get("authorized_import_packages"):
        conditions.append(
            "Verify package imports for: "
            + ", ".join(min_plan["authorized_import_packages"])
        )

    return {
        "mode": "cross_decl_semantic",
        "root_cause_groups": groups,
        "related_snippets": related_snippets,
        "authorized_blocks": min_plan.get("authorized_blocks") or [],
        "dependency_related_blocks": min_plan.get("dependency_related_blocks") or [],
        "protected_blocks": min_plan.get("protected_blocks") or [],
        "protected_block_ratio": min_plan.get("protected_block_ratio"),
        "conditions": conditions,
        "unknowns": analysis.get("unknowns") or [],
    }


def format_cross_decl_prompt_section(guidance: dict[str, Any] | None) -> str:
    """Render concise prompt guidance for multi-solution cross-declaration repair."""
    if not guidance:
        return ""
    lines = ["Cross-declaration diagnostic summary:"]
    for idx, g in enumerate(guidance.get("root_cause_groups") or [], 1):
        label = g.get("symbol") or g.get("code") or g.get("declaration") or "group"
        hint = g.get("hint")
        hint_txt = f"; hint={hint}" if hint else ""
        unk_txt = f"; unknown={','.join(g['unknowns'])}" if g.get("unknowns") else ""
        lines.append(
            f"{idx}. [{g['hypothesis']} ({g['confidence']})] target={label} "
            f"lines={g.get('lines')}{hint_txt}{unk_txt}"
        )

    rel_snips = guidance.get("related_snippets") or []
    if rel_snips:
        lines.append(
            "\nRelated definitions / usages (read context for cross-declaration consistency):"
        )
        for sp in rel_snips:
            lines.append(
                f"- `{sp['qualified_name']}` ({sp['kind']}, lines {sp['start_line']}-{sp['end_line']}):\n"
                f"```sysml\n{sp['text']}\n```"
            )

    protected = guidance.get("protected_blocks") or []
    if protected:
        lines.append(
            f"\nProtected unrelated blocks (keep unchanged): {', '.join(protected[:12])}"
            + (f" (+{len(protected) - 12} more)" if len(protected) > 12 else "")
        )

    conds = guidance.get("conditions") or []
    if conds:
        lines.append("\nConditions to satisfy:")
        for c in conds:
            lines.append(f"- {c}")

    return "\n".join(lines) + "\n\n"


def adjudicate_cross_decl_candidate(
    *,
    requirement_prompt: str,
    best: Any | None,
    cand: Any,
    base_decision: dict[str, Any],
    route_info: dict[str, Any],
    config: ThesisAgentConfig,
    semantic_specs: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Classify repair failure vs scope insufficiency and check semantic evidence loss.

    Returns `(final_decision, cross_decl_record)`.
    Only overrides `base_decision["accepted"]` to `False` when
    `config.enable_semantic_conflict_rollback` is True AND high-confidence
    evidence loss or a separately identified direct relation substitution is found.
    """
    reason = str(base_decision.get("reason") or "")
    accepted = bool(base_decision.get("accepted"))
    details = base_decision.get("details") or {}

    # 1. Explicit decision category distinguishing scope insufficiency vs repair failure
    if accepted:
        category = "accepted"
    elif (
        reason
        in {
            "ambiguous_authorization_scope",
            "patch_target_out_of_scope",
            "unauthorized_import_patch",
            "unauthorized_sibling_declaration",
        }
        or route_info.get("plan_status") == "fallback_ambiguous_scope"
    ):
        category = "scope_insufficient"
    elif reason in {"locked_block_modified", "protected_bytes_modified"} or details.get(
        "violated_blocks"
    ):
        category = "protected_block_violated"
    elif reason in {
        "content_deletion_guard",
        "member_loss_in_edits",
    }:
        category = "content_or_member_loss"
    else:
        category = "target_not_repaired"

    # 2. Read-only semantic evidence & automatic/explicit spec check
    active_specs = (
        semantic_specs
        if semantic_specs is not None
        else extract_semantic_specs(requirement_prompt)
    )
    semantic_advisory: dict[str, Any] = {
        "active_spec_count": len(active_specs),
        "projection_loss": [],
        "limit_witness_lost_both_valid": [],
        "newly_conflicted_specs": [],
        "first_observed_conflict_specs": [],
        "relation_substitution_specs": [],
        "preexisting_conflict_specs": [],
    }
    if cand.extracted_ok and not cand.truncated:
        if best is not None:
            before_frame = fidelity_observe(requirement_prompt, best)
            after_frame = fidelity_observe(requirement_prompt, cand)
            if before_frame is not None and after_frame is not None:
                fdiff = fidelity_diff(before_frame, after_frame)
                semantic_advisory["projection_loss"] = list(
                    fdiff["projections"].get("loss") or []
                )
                lc = fdiff.get("limit_changes")
                if lc and lc.get("both_valid") and lc.get("no_longer_observed"):
                    semantic_advisory["limit_witness_lost_both_valid"] = list(
                        lc["no_longer_observed"]
                    )

        if active_specs:
            after_sem = evaluate_semantic_specs(active_specs, cand)
            semantic_advisory["candidate_semantic_counts"] = after_sem["counts"]
            semantic_advisory["candidate_conflict_specs"] = [
                r["spec_id"]
                for r in after_sem["results"]
                if r["status"] == "conflict"
            ]
            if best is not None:
                before_sem = evaluate_semantic_specs(active_specs, best)
                comp = compare_semantic_reports(before_sem, after_sem)
                semantic_advisory["newly_conflicted_specs"] = comp["newly_conflicted"]
                observed = comp["first_observed_conflict"]
                semantic_advisory["first_observed_conflict_specs"] = observed
                semantic_advisory["relation_substitution_specs"] = [
                    spec["id"] for spec, result in zip(active_specs, after_sem["results"], strict=True)
                    if spec["id"] in observed and relation_substitution(spec, result, best, cand)
                ]
                semantic_advisory["preexisting_conflict_specs"] = comp[
                    "preexisting_conflict"
                ]

    has_high_conf_loss = bool(
        semantic_advisory["projection_loss"]
        or semantic_advisory["limit_witness_lost_both_valid"]
        or semantic_advisory["newly_conflicted_specs"]
    )

    final_decision = dict(base_decision)
    rolled_back_for_semantics = False
    substitution = bool(semantic_advisory["relation_substitution_specs"])
    if accepted and config.enable_semantic_conflict_rollback and (has_high_conf_loss or substitution):
        category = "semantic_evidence_loss" if has_high_conf_loss else "semantic_relation_substitution"
        final_decision = {
            **base_decision,
            "accepted": False,
            "reason": category,
            "details": {
                **details,
                "semantic_advisory": semantic_advisory,
            },
        }
        rolled_back_for_semantics = True

    record = {
        "decision_category": category,
        "base_reason": reason,
        "final_accepted": bool(final_decision["accepted"]),
        "rolled_back_for_semantics": rolled_back_for_semantics,
        "semantic_advisory": semantic_advisory,
    }
    return final_decision, record
