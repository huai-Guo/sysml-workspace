"""
ThesisAgent v2 runtime and evaluation runner (`<= 4` actual outbound LLM API requests).

Design guarantees (`THESIS_AGENT_V2_DESIGN.md` & `PHASE3_DESIGN_SPEC.md` C1-C5):
  - Shared `RequestBudget(max_attempts=cfg.max_llm_calls)` caps ALL outbound LLM API
    requests (initial generation, repair, recovery, D4 polish, transient retries, and
    request-format fallbacks).
  - Subsequent transport failure preserves the latest valid/retained `best_state` and
    `first_valid_state` so observed `CSR@k` is never zeroed out.
  - External evaluators (`SysMEval`) are NEVER called or fed back during generation/repair.
  - Strictly task-instance-agnostic runtime boundary; blind/validation splits remain sealed.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from typing import Any

from sysml_workspace.parser import PilotSubprocessValidator
from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult
from sysml_workspace.parser.validator import SysMLValidatorError

from research.eval.llm_client import (
    EVAL_MODELS,
    AsyncEvalLLMClient,
    LLMCallResult,
    RequestBudget,
    load_api_config,
)
from research.eval.prompts import extract_sysml_source, task_prompt
from research.eval.run_baselines import (
    _call_summary,
    guard_blind_split,
    summarize_records,
)
from research.eval.topo_metrics import (
    compute_repair_stability_metrics,
    compute_topology_metrics,
)
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.cross_decl_repair import (
    adjudicate_cross_decl_candidate,
    build_cross_decl_guidance,
)
from research.thesis_agent.fidelity import FidelityLedger
from research.thesis_agent.patch_engine import apply_block_patch_plan
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned
from research.thesis_agent.pool0_retriever import (
    INDEX_VERSION,
    select_pool0_cards,
    select_pool0_cards_with_provenance,
)
from research.thesis_agent.prompts import (
    build_initial_messages,
    build_path_a_recovery_messages,
    build_path_b_syntax_messages,
    build_path_c_scoped_messages,
    build_path_d_polish_messages,
)
from research.thesis_agent.retention import anchor_change, compare_evidence
from research.thesis_agent.scope_guard import (
    CandidateSnapshot,
    build_candidate_snapshot,
    compute_repair_route_and_scope,
    content_evidence,
    evaluate_candidate_acceptance,
    run_binding_probe,
    run_deterministic_pre_repair,
)
from research.thesis_agent.static_auditor import audit_model_obligations

REPO_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = REPO_ROOT / "research" / "data" / "processed"
DEFAULT_RESULTS_DIR = REPO_ROOT / "research" / "results" / "phase3_thesis_agent"

SPLIT_PATHS: dict[str, Path] = {
    "split1_dev_diag": PROCESSED_DIR / "split1_dev_diag.jsonl",
    "split1_dev_val": PROCESSED_DIR / "split1_dev_val.jsonl",
    "split2a_blind_sysmbench": PROCESSED_DIR / "split2a_blind_sysmbench.jsonl",
    "split2b_blind_revise": PROCESSED_DIR / "split2b_blind_revise.jsonl",
}

MODEL_DEFAULT_TEMPERATURES: dict[str, float] = {
    "hy4": 1.0,
    "moonshot/kimi-k3.1-pro": 1.0,
}

ABLATION_CHOICES: tuple[str, ...] = (
    "full",
    "no_dynamic_pool0",
    "no_trunc_recovery",
    "no_pre_repair",
    "no_scope_guard",
    "no_content_guard",
    "controlled_v2",
    "controlled_v2_unclustered",
    "binding_repair_v1",
    "cross_decl_v1",
    "cross_decl_v1_semantic",
    "cross_decl_v1_aligned",
    "c2_candidate",
    "c2_raw_flat",
    "c2_clustered",
    "c2_d4_off",
    "c2_whole_file",
    "c2_whole_file_basic",
    "c2_no_pool0",
    "c2_no_pre_repair",
    "c2_no_content_guard",
    "no_semantic_polish",
    "raw_flat_diag",
    "staged_unclustered_diag",
    "whole_file_patch",
)


def resolve_model_temperature(model: str, temperature_override: float | None = None) -> float:
    if temperature_override is not None:
        return float(temperature_override)
    return MODEL_DEFAULT_TEMPERATURES.get(model, 0.0)


async def _validate_pinned_locked(
    validator: PilotSubprocessValidator,
    val_lock: asyncio.Lock,
    source: str,
    expected_version: str,
) -> Any:
    async with val_lock:
        try:
            res = await compile_pinned(validator, source)
        except SysMLValidatorError:
            # Daemon was already terminated by PilotSubprocessValidator; retry once on a fresh JVM.
            try:
                res = await compile_pinned(validator, source)
            except SysMLValidatorError as exc:
                return SysMLValidationResult(
                    valid=False,
                    validator_version=expected_version,
                    diagnostics=(
                        SysMLDiagnostic(
                            severity="error",
                            kind="syntax",
                            message=f"OMG Pilot validator failed on candidate: {exc}",
                        ),
                    ),
                    source_sha256=hashlib.sha256(source.encode("utf-8")).hexdigest(),
                )
    if res.validator_version != expected_version:
        raise RuntimeError(f"Expected Pilot {expected_version}, received {res.validator_version!r}")
    return res


def _accumulate_llm_usage(llm_calls: list[LLMCallResult]) -> dict[str, Any]:
    return {
        "total_prompt_tokens": sum(c.prompt_tokens or 0 for c in llm_calls),
        "total_reasoning_tokens": sum(c.reasoning_tokens or 0 for c in llm_calls),
        "total_output_tokens": sum(c.output_tokens or 0 for c in llm_calls),
        "total_tokens": sum(c.total_tokens or 0 for c in llm_calls),
        "total_latency_ms": round(sum(c.latency_ms for c in llm_calls), 2),
    }


def _snapshot_to_validation_result(snap: CandidateSnapshot) -> Any:
    from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult

    diags = tuple(
        SysMLDiagnostic(
            severity=str(d.get("severity") or "error"),
            kind=str(d.get("kind") or "semantic"),
            message=str(d.get("message") or ""),
            line=d.get("line"),
            column=d.get("column"),
            offset=d.get("offset"),
            length=d.get("length"),
            code=d.get("code"),
        )
        for d in snap.diagnostics
    )
    return SysMLValidationResult(
        valid=snap.valid,
        diagnostics=diags,
        semantic_model=snap.semantic_model,
        partial_model=snap.partial_model,
        source_sha256=snap.source_sha256,
    )


def _route_from_snapshot(snap: CandidateSnapshot, cfg: ThesisAgentConfig) -> dict[str, Any]:
    val_res = None if (not snap.extracted_ok or not snap.source.strip()) else _snapshot_to_validation_result(snap)
    return compute_repair_route_and_scope(
        source=snap.source,
        extracted_ok=snap.extracted_ok,
        truncated=snap.truncated,
        val_result=val_res,
        config=cfg,
    )


def _serialize_route_for_audit(route_info: dict[str, Any]) -> dict[str, Any]:
    """Keep compact, replayable route metadata without duplicating full target source texts."""
    out = dict(route_info)
    plan = out.get("authorization_plan")
    if isinstance(plan, dict):
        slim_plan = dict(plan)
        if isinstance(slim_plan.get("target_spans"), dict):
            slim_plan["target_spans"] = {
                q: {k: v for k, v in sp.items() if k != "text"}
                for q, sp in slim_plan["target_spans"].items()
            }
        out["authorization_plan"] = slim_plan
    cd_guide = out.get("cross_decl_guidance")
    if isinstance(cd_guide, dict):
        slim_cd = dict(cd_guide)
        if isinstance(slim_cd.get("related_snippets"), list):
            slim_cd["related_snippets"] = [
                {k: v for k, v in sp.items() if k != "text"}
                for sp in slim_cd["related_snippets"]
            ]
        out["cross_decl_guidance"] = slim_cd
    return out


async def run_thesis_agent_sample(
    *,
    sample: dict[str, Any],
    ref_model: dict[str, Any],
    model: str,
    client: AsyncEvalLLMClient,
    validator: PilotSubprocessValidator,
    val_lock: asyncio.Lock,
    config: ThesisAgentConfig | None = None,
    temperature: float = 0.0,
    max_tokens: int = 65536,
    seed: int | None = 42,
    pool0_path: Path | None = None,
    initial_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Run the <=4-request ThesisAgent v2 on one specification sample.

    Supports optional `initial_state` (`{"source", "extracted_ok", "truncated", "requests_used",
    "llm_summary"?}`) for Stage C shared-start-state mechanism controls (H1/H2/H3), crediting
    consumed requests into the shared `RequestBudget`.
    """
    cfg = config or ThesisAgentConfig()
    req_prompt = str(sample["input"]["requirement_prompt"])
    effective_prompt = task_prompt(sample)
    revision_base = sample["input"].get("base_sysml") or sample["input"].get("base_model_source")
    fidelity = FidelityLedger(req_prompt, revision_base) if cfg.controlled_v2 else None

    budget = RequestBudget(max_attempts=cfg.max_llm_calls)
    llm_calls: list[LLMCallResult] = []
    rounds: list[dict[str, Any]] = []
    round_audits: list[dict[str, Any]] = []
    best_state: CandidateSnapshot | None = None
    first_valid_state: CandidateSnapshot | None = None
    pilot_calls_used = 0
    decision_rounds_used = 0
    polish_attempted = False
    stop_reason = "budget_exhausted"
    transport_error: str | None = None
    last_rejection: dict[str, Any] | None = None
    start_round = 1
    initial_state_sha256: str | None = None

    # Optional frozen shared start state (for Stage C H1 / H2a / H2b / H3 controls)
    if initial_state is not None:
        init_src = str(initial_state.get("source") or "")
        init_ext_ok = bool(initial_state.get("extracted_ok", bool(init_src.strip())))
        init_trunc = bool(initial_state.get("truncated", False))
        init_reqs = max(1, int(initial_state.get("requests_used", 1)))
        for _ in range(init_reqs):
            budget.consume(kind="shared_initial_state", model=model)
        decision_rounds_used += 1
        if init_ext_ok and init_src.strip():
            init_val = await _validate_pinned_locked(validator, val_lock, init_src, cfg.pinned_pilot_version)
            pilot_calls_used += 1
            best_state = build_candidate_snapshot(
                round_idx=1,
                source=init_src,
                extracted_ok=True,
                truncated=init_trunc,
                val_result=init_val,
            )
            if cfg.enable_cross_decl_repair and cfg.enable_deterministic_pre_repair and not best_state.valid:
                best_state, probes = await run_deterministic_pre_repair(
                    snap=best_state,
                    validator=validator,
                    val_lock=val_lock,
                    config=cfg,
                )
                pilot_calls_used += probes
            elif cfg.enable_binding_repair and not best_state.valid:
                best_state, probes = await run_binding_probe(best_state, validator, val_lock, cfg)
                pilot_calls_used += probes
            if best_state.valid:
                audit_rep = audit_model_obligations(
                    requirement_prompt=req_prompt,
                    source=best_state.source,
                    semantic_model=best_state.semantic_model,
                )
                best_state.audit_findings = audit_rep["findings"]
                best_state.obligations = audit_rep["obligations"]
                best_state.inspection_notes = audit_rep["inspection_notes"]
                first_valid_state = best_state
        else:
            best_state = build_candidate_snapshot(
                round_idx=1,
                source=init_src,
                extracted_ok=False,
                truncated=init_trunc,
                val_result=None,
            )
        initial_state_sha256 = hashlib.sha256(init_src.encode()).hexdigest()
        rounds.append(
            {
                "round": 1,
                "extraction_success": best_state.extracted_ok,
                "source": best_state.source,
                "valid": best_state.valid,
                "diagnostics": best_state.diagnostics,
                "semantic_model": best_state.semantic_model,
                "partial_model": best_state.partial_model,
                "llm": dict(initial_state.get("llm_summary") or {"shared_start_requests_used": init_reqs}),
                "candidate_accepted": True,
                "decision_reason": "shared_initial_state",
                "route": "shared_initial_state",
            }
        )
        round_audits.append(
            {
                "round": 1,
                "route": {"route": "shared_initial_state"},
                "candidate_extracted_ok": best_state.extracted_ok,
                "candidate_sha256": best_state.source_sha256,
                "candidate_source": best_state.source,
                "candidate_diagnostics": best_state.diagnostics,
                "candidate_valid": best_state.valid,
                "candidate_error_count": best_state.error_count,
                "candidate_syntax_errors": best_state.syntax_errors,
                "accepted": True,
                "decision_reason": "shared_initial_state",
                "best_sha256": best_state.source_sha256,
                "http_attempts": init_reqs,
            }
        )
        if cfg.enable_binding_repair or cfg.enable_cross_decl_repair:
            round_audits[-1].update(raw_extracted_source=init_src, pre_repair_ops=best_state.pre_repair_ops)
        # An early deterministic success can be the final state. Audit it as
        # an observation, without attributing a change to an unobserved parent.
        if cfg.enable_cross_decl_repair:
            _, initial_audit = adjudicate_cross_decl_candidate(
                requirement_prompt=req_prompt, best=None, cand=best_state,
                base_decision={"accepted": True, "reason": "shared_initial_state"},
                route_info={}, config=cfg,
                semantic_specs=sample.get("input", {}).get("semantic_specs"),
            )
            round_audits[-1]["cross_decl_decision"] = initial_audit
        if fidelity:
            round_audits[-1]["fidelity"] = fidelity.record(best_state, retained=True)
        start_round = 2

        # Check early stopping on valid shared start state
        if best_state.valid and (not cfg.enable_semantic_polish or best_state.audit_high_count == 0):
            stop_reason = "compiled_valid" if not cfg.enable_semantic_polish else "compiled_valid_and_audit_clean"
            start_round = cfg.max_llm_calls + 1

    for round_idx in range(start_round, cfg.max_llm_calls + 1):
        if budget.remaining <= 0:
            stop_reason = "budget_exhausted"
            break

        # 1. Route + M1 card retrieval + M4 authorization plan
        card_provenance: dict[str, Any] | None = None
        if round_idx == 1:
            cards, card_provenance = select_pool0_cards_with_provenance(
                requirement_prompt=effective_prompt,
                max_cards=cfg.max_pool0_cards,
                dynamic=cfg.enable_dynamic_pool0,
                pool0_path=pool0_path,
            )
            last_route_info: dict[str, Any] = {
                "route": "initial_generation",
                "selected_cards": [c["card_id"] for c in cards],
                "card_provenance": card_provenance,
            }
            messages = build_initial_messages(requirement_prompt=effective_prompt, selected_cards=cards)
        else:
            assert best_state is not None
            if best_state.valid and cfg.enable_semantic_polish and not polish_attempted:
                high_findings = [f for f in best_state.audit_findings if f.get("confidence") == "high"]
                targeted_ids = [
                    str(f["obligation_id"]) for f in high_findings if f.get("obligation_id")
                ]
                polish_attempted = True
                last_route_info = {
                    "route": "path_d_semantic_polish",
                    "finding_codes": [f.get("code") for f in high_findings],
                    "targeted_obligation_ids": targeted_ids,
                }
                messages = build_path_d_polish_messages(
                    requirement_prompt=effective_prompt,
                    current_source=best_state.source,
                    high_findings=high_findings,
                    obligations=best_state.obligations,
                )
            else:
                route_mode = _route_from_snapshot(best_state, cfg)
                last_route_info = route_mode
                if route_mode["route"] == "path_a_truncation_recovery":
                    cards, card_provenance = select_pool0_cards_with_provenance(
                        requirement_prompt=effective_prompt,
                        max_cards=cfg.max_path_a_cards,
                        dynamic=cfg.enable_dynamic_pool0,
                        pool0_path=pool0_path,
                    )
                    last_route_info["selected_cards"] = [c["card_id"] for c in cards]
                    last_route_info["card_provenance"] = card_provenance
                    messages = build_path_a_recovery_messages(
                        requirement_prompt=effective_prompt,
                        selected_cards=cards,
                        rejection_feedback=last_rejection,
                    )
                elif route_mode["route"] == "path_b_syntax_unblock":
                    if cfg.enable_cross_decl_repair:
                        route_mode["cross_decl_guidance"] = build_cross_decl_guidance(
                            best_state.source,
                            _snapshot_to_validation_result(best_state),
                            route_mode,
                        )
                    cards, card_provenance = select_pool0_cards_with_provenance(
                        requirement_prompt=effective_prompt,
                        diagnostics=route_mode.get("retrieval_diagnostics", route_mode.get("prompt_diagnostics")),
                        max_cards=cfg.max_path_bc_cards,
                        dynamic=cfg.enable_dynamic_pool0,
                        pool0_path=pool0_path,
                    )
                    last_route_info["selected_cards"] = [c["card_id"] for c in cards]
                    last_route_info["card_provenance"] = card_provenance
                    messages = build_path_b_syntax_messages(
                        requirement_prompt=effective_prompt,
                        current_source=best_state.source,
                        route_info=route_mode,
                        selected_cards=cards,
                        rejection_feedback=last_rejection,
                    )
                else:
                    # If authorization cannot be determined under enabled scope guard, retain previous
                    # state without burning an LLM call on an unauthorizable Path C state (M4).
                    if cfg.enable_scoped_repair_and_rollback and route_mode.get("plan_status") == "fallback_ambiguous_scope":
                        cd_stop_rec = (
                            {
                                "decision_category": "scope_insufficient",
                                "base_reason": "ambiguous_authorization_scope",
                                "final_accepted": False,
                                "rolled_back_for_semantics": False,
                            }
                            if cfg.enable_cross_decl_repair
                            else None
                        )
                        round_audits.append(
                            {
                                "round": round_idx,
                                "route": _serialize_route_for_audit(route_mode),
                                "accepted": False,
                                "decision_reason": "ambiguous_authorization_scope",
                                "decision_details": {
                                    "fallback_reason": (route_mode.get("authorization_plan") or {}).get("fallback_reason")
                                },
                                **({"cross_decl_decision": cd_stop_rec} if cd_stop_rec else {}),
                                "best_sha256": best_state.source_sha256,
                                "http_attempts": 0,
                            }
                        )
                        stop_reason = "ambiguous_authorization_scope_retained"
                        break
                    if cfg.enable_cross_decl_repair:
                        route_mode["cross_decl_guidance"] = build_cross_decl_guidance(
                            best_state.source,
                            _snapshot_to_validation_result(best_state),
                            route_mode,
                        )
                    # Path C now receives M1 BM25 cards driven by specification + semantic/contract diagnostics (P2)
                    cards, card_provenance = select_pool0_cards_with_provenance(
                        requirement_prompt=effective_prompt,
                        diagnostics=route_mode.get("retrieval_diagnostics", route_mode.get("prompt_diagnostics")),
                        max_cards=cfg.max_path_bc_cards,
                        dynamic=cfg.enable_dynamic_pool0,
                        pool0_path=pool0_path,
                    )
                    last_route_info["selected_cards"] = [c["card_id"] for c in cards]
                    last_route_info["card_provenance"] = card_provenance
                    last_route_info["assigned_patch_protocol"] = cfg.patch_protocol
                    messages = build_path_c_scoped_messages(
                        requirement_prompt=effective_prompt,
                        current_source=best_state.source,
                        route_info=route_mode,
                        selected_cards=cards,
                        patch_protocol=cfg.patch_protocol,
                        controlled_v2=cfg.controlled_v2,
                        show_target_snippets=cfg.show_target_snippets,
                        align_scope_guidance=cfg.align_scope_guidance,
                        rejection_feedback=last_rejection,
                    )

                    if cfg.controlled_v2 and route_mode.get("plan_status") == "scoped_patch_ready":
                        last_route_info["context_sha256"] = hashlib.sha256(
                            messages[-1]["content"].encode("utf-8")
                        ).hexdigest()
                        last_route_info["llm_import_slots"] = (
                            sorted(
                                (
                                    (route_mode.get("authorization_plan") or {}).get(
                                        "cross_decl_authorized_import_slots"
                                    )
                                    or {}
                                ).keys()
                            )
                            if cfg.enable_cross_decl_repair
                            else []
                        )

        # 2. Outbound LLM call strictly gated by shared RequestBudget
        decision_rounds_used += 1
        llm_res = await client.chat(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            seed=seed,
            budget=budget,
        )
        llm_calls.append(llm_res)

        if llm_res.error is not None:
            transport_error = llm_res.error
            round_audits.append(
                {
                    "round": round_idx,
                    "route": _serialize_route_for_audit(last_route_info),
                    "transport_error": llm_res.error,
                    "http_attempts": llm_res.http_attempts,
                    "accepted": False,
                    "decision_reason": "transport_error",
                    "best_sha256": best_state.source_sha256 if best_state is not None else None,
                }
            )
            if best_state is not None and best_state.valid:
                stop_reason = "transport_error_after_valid"
            elif best_state is not None:
                stop_reason = "transport_error_after_candidate"
            else:
                stop_reason = "transport_error"
            break

        # 3. Candidate assembly (M4 block patch / fallback / whole-file) + Pilot compile + M2 pre-repair
        patch_meta: dict[str, Any] | None = None
        if last_route_info.get("route") == "path_c_scoped_semantic" and best_state is not None:
            plan = last_route_info.get("authorization_plan") or {}
            extracted, patch_meta = apply_block_patch_plan(
                original_source=best_state.source,
                raw_content=llm_res.content,
                plan=plan,
                truncated=llm_res.truncated,
                patch_protocol=cfg.patch_protocol,
                controlled_v2=cfg.controlled_v2,
            )
            extracted_ok = bool(patch_meta.get("ok")) and bool(extracted.strip())
        else:
            extracted, extracted_ok = extract_sysml_source(llm_res.content)
            patch_meta = {
                "ok": extracted_ok,
                "reason": "extracted_full_source" if extracted_ok else "extraction_failed",
                "patch_mode": "full_source",
                "protected_bytes_verified": False,
            }

        raw_extracted_source = extracted
        cand_snap: CandidateSnapshot
        if extracted_ok and extracted.strip():
            val_res = await _validate_pinned_locked(validator, val_lock, extracted, cfg.pinned_pilot_version)
            pilot_calls_used += 1
            cand_snap = build_candidate_snapshot(
                round_idx=round_idx,
                source=extracted,
                extracted_ok=True,
                truncated=llm_res.truncated,
                val_result=val_res,
            )

            # M2: zero-LLM deterministic pre-repair (zero-new-error gated)
            if cfg.enable_deterministic_pre_repair and not cand_snap.valid:
                is_path_c = last_route_info.get("route") == "path_c_scoped_semantic" and best_state is not None
                cand_snap, pre_probes = await run_deterministic_pre_repair(
                    snap=cand_snap,
                    validator=validator,
                    val_lock=val_lock,
                    config=cfg,
                    authorization_plan=(last_route_info.get("authorization_plan") if is_path_c else None),
                    original_protected_source=(best_state.source if is_path_c and best_state is not None else None),
                )
                pilot_calls_used += pre_probes

            if cand_snap.valid:
                audit_rep = audit_model_obligations(
                    requirement_prompt=req_prompt,
                    source=cand_snap.source,
                    semantic_model=cand_snap.semantic_model,
                )
                cand_snap.audit_findings = audit_rep["findings"]
                cand_snap.obligations = audit_rep["obligations"]
                cand_snap.inspection_notes = audit_rep["inspection_notes"]
        else:
            cand_snap = build_candidate_snapshot(
                round_idx=round_idx,
                source=extracted,
                extracted_ok=False,
                truncated=llm_res.truncated,
                val_result=None,
            )

        # 4. M5 Four-layer acceptance adjudication + global block audit
        decision = evaluate_candidate_acceptance(
            best=best_state,
            cand=cand_snap,
            route_info=last_route_info,
            config=cfg,
            patch_meta=patch_meta,
        )
        cross_decl_decision: dict[str, Any] | None = None
        if cfg.enable_cross_decl_repair:
            decision, cross_decl_decision = adjudicate_cross_decl_candidate(
                requirement_prompt=req_prompt,
                best=best_state,
                cand=cand_snap,
                base_decision=decision,
                route_info=last_route_info,
                config=cfg,
                semantic_specs=sample.get("input", {}).get("semantic_specs"),
            )
        evidence = content_evidence(best_state, cand_snap) if best_state and cand_snap.extracted_ok else None
        # Shadow audit only. Keep both runs on the same acceptance policy.
        if cfg.controlled_v2 and evidence is not None:
            evidence["named_anchor_audit"] = anchor_change(req_prompt, best_state, cand_snap)
        shadow = None
        if cfg.controlled_v2 and best_state and best_state.valid and cand_snap.valid:
            shadow = compare_evidence(req_prompt, best_state, cand_snap)
        accepted = bool(decision["accepted"])
        if accepted or best_state is None:
            best_state = cand_snap
            last_rejection = None
        else:
            last_rejection = {
                "round": round_idx,
                "reason": decision["reason"],
                "details": decision["details"],
                "candidate_error_count": cand_snap.error_count,
                "candidate_syntax_errors": cand_snap.syntax_errors,
            }
        if best_state.valid and first_valid_state is None:
            first_valid_state = best_state

        call_meta = _call_summary(llm_res)
        call_meta["http_attempts"] = llm_res.http_attempts
        round_rec = {
            "round": round_idx,
            "extraction_success": best_state.extracted_ok,
            "source": best_state.source,
            "valid": best_state.valid,
            "diagnostics": best_state.diagnostics,
            "semantic_model": best_state.semantic_model,
            "partial_model": best_state.partial_model,
            "llm": call_meta,
            "candidate_accepted": accepted,
            "decision_reason": decision["reason"],
            "route": last_route_info.get("route"),
            "patch_mode": (patch_meta or {}).get("patch_mode"),
        }
        rounds.append(round_rec)
        round_audits.append(
            {
                "round": round_idx,
                "route": _serialize_route_for_audit(last_route_info),
                "patch_meta": patch_meta,
                "raw_extracted_source": raw_extracted_source,
                "candidate_extracted_ok": cand_snap.extracted_ok,
                "candidate_sha256": cand_snap.source_sha256,
                "candidate_source": cand_snap.source,
                "candidate_diagnostics": cand_snap.diagnostics,
                "candidate_valid": cand_snap.valid,
                "candidate_error_count": cand_snap.error_count,
                "candidate_syntax_errors": cand_snap.syntax_errors,
                "candidate_modeling_total": cand_snap.modeling_total,
                "candidate_truncated": cand_snap.truncated,
                "content_evidence": evidence,
                "clause_change_audit": shadow,
                "candidate_entity_count": cand_snap.entity_count,
                "pre_repair_ops": cand_snap.pre_repair_ops,
                "audit_findings": cand_snap.audit_findings,
                "obligations": cand_snap.obligations,
                "inspection_notes_count": len(cand_snap.inspection_notes),
                "block_audit": decision.get("block_audit"),
                "accepted": accepted,
                "decision_reason": decision["reason"],
                "decision_details": decision["details"],
                **(
                    {"cross_decl_decision": cross_decl_decision}
                    if cross_decl_decision is not None
                    else {}
                ),
                "best_sha256": best_state.source_sha256,
                "http_attempts": llm_res.http_attempts,
            }
        )

        if fidelity:
            round_audits[-1]["fidelity"] = fidelity.record(cand_snap, retained=best_state is cand_snap)

        # Stopping rule
        if best_state.valid:
            if not cfg.enable_semantic_polish:
                stop_reason = "compiled_valid"
                break
            if best_state.audit_high_count == 0:
                stop_reason = "compiled_valid_and_audit_clean"
                break
            if polish_attempted:
                stop_reason = "compiled_valid_after_polish_attempt"
                break

    usage = _accumulate_llm_usage(llm_calls)
    last_call = llm_calls[-1] if llm_calls else None
    final_valid = bool(best_state is not None and best_state.valid)
    final_topo = (
        None
        if ref_model is None
        else compute_topology_metrics(best_state.semantic_model if best_state is not None else None, ref_model)
    )
    first_valid_topo = (
        None
        if ref_model is None or first_valid_state is None
        else compute_topology_metrics(first_valid_state.semantic_model, ref_model)
    )
    stability = compute_repair_stability_metrics(rounds)

    if transport_error is None:
        transport_status = "ok"
    elif final_valid:
        transport_status = "transport_error_after_valid"
    elif best_state is not None:
        transport_status = "transport_error_after_candidate"
    else:
        transport_status = "transport_error"

    return {
        "sample_id": sample["sample_id"],
        "model": model,
        "baseline": "thesis_agent",
        "metadata": sample.get("metadata") or {},
        "relative_path": (sample.get("provenance") or {}).get("relative_path", ""),
        "api_error": transport_error,
        "transport_error": transport_error,
        "transport_status": transport_status,
        "valid": final_valid,
        "final_retained_valid": final_valid,
        "final_round": len(rounds),
        "first_valid_round": first_valid_state.round_idx if first_valid_state is not None else None,
        "extraction_success": bool(best_state is not None and best_state.extracted_ok),
        "truncated": any(c.truncated for c in llm_calls),
        "response_model": last_call.response_model if last_call is not None else None,
        "has_reasoning": any(c.has_reasoning for c in llm_calls),
        **usage,
        "topology": final_topo,
        "first_valid_topology": first_valid_topo,
        "stability": stability,
        "rounds": rounds,
        "agent_audit": {
            "config": cfg.to_dict(),
            "pool0_index_version": INDEX_VERSION,
            "initial_state_sha256": initial_state_sha256,
            "llm_calls_used": decision_rounds_used,
            "llm_decision_rounds_used": decision_rounds_used,
            "llm_http_attempts_total": budget.used_attempts,
            "llm_budget_cap": budget.max_attempts,
            "budget_events": budget.events,
            "pilot_calls_used": pilot_calls_used,
            "stop_reason": stop_reason,
            "final_source_sha256": best_state.source_sha256 if best_state is not None else None,
            "polish_attempted": polish_attempted,
            "round_audits": round_audits,
        },
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run or dry-check the <=4-request ThesisAgent v2.")
    parser.add_argument(
        "--split",
        choices=sorted(SPLIT_PATHS),
        default="split1_dev_diag",
    )
    parser.add_argument("--models", nargs="+", default=list(EVAL_MODELS))
    parser.add_argument(
        "--ablation",
        choices=list(ABLATION_CHOICES),
        default="full",
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--sample-ids", type=str, default="")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument("--tpm-limit", type=int, default=500000)
    parser.add_argument(
        "--temperature",
        type=float,
        default=None,
        help="Optional temperature override; defaults to per-model protocol (hy4=1.0, kimi=1.0, others=0.0).",
    )
    parser.add_argument("--max-tokens", type=int, default=65536)
    parser.add_argument("--timeout", type=float, default=900.0)
    parser.add_argument(
        "--stream",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Use SSE streaming for LLM calls to prevent idle gateway disconnects.",
    )
    parser.add_argument("--dry-run", action="store_true", default=False)
    parser.add_argument("--allow-api-calls", action="store_true", default=False)
    parser.add_argument("--allow-blind-split", action="store_true", default=False)
    return parser.parse_args(argv)


async def run_live_evaluation(
    *,
    samples: list[dict[str, Any]],
    models: list[str],
    split_name: str,
    ablation: str,
    cfg: ThesisAgentConfig,
    output_dir: Path,
    concurrency: int = 6,
    temperature: float | None = None,
    max_tokens: int = 65536,
    timeout: float = 900.0,
    tpm_limit: int = 500000,
    stream: bool = True,
    client: AsyncEvalLLMClient | None = None,
    shared_initial_states: dict[tuple[str, str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run formal split evaluation with evaluation-side reference graph construction and split-scoped output."""
    split_ablation_dir = output_dir / split_name / ablation
    split_ablation_dir.mkdir(parents=True, exist_ok=True)
    from research.thesis_agent.protocol import assert_protocol
    starts = [[m, sid, v] for (m, sid), v in sorted((shared_initial_states or {}).items())]
    assert_protocol(split_ablation_dir, models=models, data=[samples, starts], settings={
        "split": split_name, "ablation": ablation, "config": cfg.to_dict(), "stream": stream,
        "seed": 42, "timeout": timeout, "concurrency": concurrency, "tpm": tpm_limit, "max_tokens": max_tokens,
        "temperature": {m: resolve_model_temperature(m, temperature) for m in models}})
    owns_client = client is None
    if client is None:
        base_url, api_key = load_api_config()
        client = AsyncEvalLLMClient(
            base_url=base_url,
            api_key=api_key,
            timeout_seconds=timeout,
            tpm_limit=tpm_limit,
            stream=stream,
        )

    sem = asyncio.Semaphore(max(1, concurrency))
    validator = PilotSubprocessValidator(tooling_dir=TOOLING, use_daemon=True, timeout_seconds=90)
    await validator.warmup()
    val_lock = asyncio.Lock()
    all_summaries: dict[str, Any] = {}
    ordered_ids = [str(s["sample_id"]) for s in samples]

    extractor_file = REPO_ROOT / "research" / "eval" / "prompts.py"
    extractor_sha = hashlib.sha256(extractor_file.read_bytes()).hexdigest() if extractor_file.is_file() else None
    pool0_file = REPO_ROOT / "research" / "data" / "processed" / "pool0_syntax_cards.jsonl"
    pool0_sha = hashlib.sha256(pool0_file.read_bytes()).hexdigest() if pool0_file.is_file() else None

    try:
        # Build reference semantic graphs strictly on the evaluation side (never exposed to Agent prompts/routing).
        ref_models: dict[str, dict[str, Any]] = {}
        for s in samples:
            sid = str(s["sample_id"])
            ref_obj = s.get("reference") or {}
            if isinstance(ref_obj.get("semantic_model"), dict):
                ref_models[sid] = ref_obj["semantic_model"]
                continue
            ref_src = str(ref_obj.get("sysml_source") or "")
            if not ref_src.strip():
                raise ValueError(f"Sample {sid!r} missing reference.sysml_source")
            ref_res = await _validate_pinned_locked(validator, val_lock, ref_src, cfg.pinned_pilot_version)
            if not ref_res.valid or ref_res.semantic_model is None:
                raise RuntimeError(f"Reference sample failed Pilot {cfg.pinned_pilot_version}: {sid}")
            ref_models[sid] = ref_res.semantic_model

        for model in models:
            model_dir = split_ablation_dir / model.replace("/", "__").replace(":", "_")
            model_dir.mkdir(parents=True, exist_ok=True)
            out_jsonl = model_dir / "thesis_agent.jsonl"
            records_by_sid: dict[str, dict[str, Any]] = {}
            if out_jsonl.is_file():
                for line in out_jsonl.read_text(encoding="utf-8").splitlines():
                    if not line.strip():
                        continue
                    obj = json.loads(line)
                    obj_audit = obj.get("agent_audit") or {}
                    obj_cfg = obj_audit.get("config")
                    if (
                        obj.get("api_error") is None
                        and obj.get("transport_error") is None
                        and obj.get("sample_id")
                        and obj.get("model") == model
                        and obj_cfg == cfg.to_dict()
                    ):
                        records_by_sid[str(obj["sample_id"])] = obj

            ckpt_lock = asyncio.Lock()
            pending = [s for s in samples if str(s["sample_id"]) not in records_by_sid]

            async def _bounded_run(
                sample_obj: dict[str, Any],
                target_model: str = model,
                target_map: dict[str, dict[str, Any]] = records_by_sid,
                target_path: Path = out_jsonl,
                target_lock: asyncio.Lock = ckpt_lock,
            ) -> None:
                sid = str(sample_obj["sample_id"])
                eff_temp = resolve_model_temperature(target_model, temperature)
                init_st = (shared_initial_states or {}).get((target_model, sid))
                async with sem:
                    rec = await run_thesis_agent_sample(
                        sample=sample_obj,
                        ref_model=ref_models[sid],
                        model=target_model,
                        client=client,
                        validator=validator,
                        val_lock=val_lock,
                        config=cfg,
                        temperature=eff_temp,
                        max_tokens=max_tokens,
                        initial_state=init_st,
                    )
                async with target_lock:
                    target_map[sid] = rec
                    lines = [
                        json.dumps(target_map[k], ensure_ascii=False)
                        for k in ordered_ids
                        if k in target_map
                    ]
                    target_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")

            if pending:
                await asyncio.gather(*(_bounded_run(s) for s in pending))

            ordered_records = [records_by_sid[k] for k in ordered_ids if k in records_by_sid]
            all_summaries[model] = summarize_records(ordered_records, max_repair_rounds=cfg.max_llm_calls - 1)
    finally:
        if owns_client:
            await client.aclose()
        await validator.aclose()

    summary_path = split_ablation_dir / "SUMMARY.json"
    summary_path.write_text(json.dumps(all_summaries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    split_file = SPLIT_PATHS.get(split_name)
    run_manifest = {
        "split": split_name,
        "split_sha256": hashlib.sha256(split_file.read_bytes()).hexdigest() if (split_file and split_file.is_file()) else None,
        "ablation": ablation,
        "sample_count": len(samples),
        "models": list(models),
        "temperatures_by_model": {m: resolve_model_temperature(m, temperature) for m in models},
        "max_tokens": max_tokens,
        "timeout_seconds": timeout,
        "stream": stream,
        "pilot_version": cfg.pinned_pilot_version,
        "pool0_index_version": INDEX_VERSION,
        "pool0_sha256": pool0_sha,
        "extractor_file": "research/eval/prompts.py",
        "extractor_sha256": extractor_sha,
        "config": cfg.to_dict(),
    }
    (split_ablation_dir / "RUN_MANIFEST.json").write_text(
        json.dumps(run_manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return all_summaries


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    split_path = SPLIT_PATHS[args.split]
    guard_blind_split(split_path, allow_blind=args.allow_blind_split)
    if args.split == "split1_dev_val" and not args.allow_blind_split:
        raise RuntimeError(f"Refusing to run on sealed validation split ({split_path}) without --allow-blind-split.")

    samples = [
        json.loads(line)
        for line in split_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if args.sample_ids.strip():
        wanted = {x.strip() for x in args.sample_ids.split(",") if x.strip()}
        samples = [s for s in samples if str(s["sample_id"]) in wanted]
    if args.limit is not None:
        samples = samples[: args.limit]
    cfg = ThesisAgentConfig.from_ablation(args.ablation)

    if args.dry_run or not args.allow_api_calls:
        preview = [
            {
                "sample_id": s["sample_id"],
                "selected_cards": [
                    c["card_id"]
                    for c in select_pool0_cards(
                        requirement_prompt=task_prompt(s),
                        max_cards=cfg.max_pool0_cards,
                        dynamic=cfg.enable_dynamic_pool0,
                    )
                ],
            }
            for s in samples[:5]
        ]
        out = {
            "mode": "dry_run_no_external_api_calls",
            "split": args.split,
            "ablation": args.ablation,
            "total_samples": len(samples),
            "models": args.models,
            "config": cfg.to_dict(),
            "preview": preview,
        }
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    summaries = asyncio.run(
        run_live_evaluation(
            samples=samples,
            models=args.models,
            split_name=args.split,
            ablation=args.ablation,
            cfg=cfg,
            output_dir=args.output_dir,
            concurrency=args.concurrency,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            timeout=args.timeout,
            tpm_limit=args.tpm_limit,
            stream=args.stream,
        )
    )
    print(json.dumps(summaries, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
