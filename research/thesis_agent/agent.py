"""
Full <=4-call SysML v2 ThesisAgent runtime and split1_dev_diag evaluation runner.

Design guarantees:
  - Total LLM API calls <= `config.max_llm_calls` (default 4, including Round 1).
  - External evaluators (`SysMEval`) are NEVER called or fed back during generation/repair.
  - Task-instance-agnostic runtime boundary: uses only input requirement text,
    generated source, live Pilot 0.63.1 output, verified 0.63.1 stdlib map, and 18 Pool 0 cards.
  - Strictly preserves blind isolation for `Split 2A/2B` and sealed `split1_dev_val`
    unless explicit opt-in flags are supplied.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from typing import Any

from sysml_workspace.parser import PilotSubprocessValidator

from research.eval.llm_client import (
    EVAL_MODELS,
    AsyncEvalLLMClient,
    LLMCallResult,
    load_api_config,
)
from research.eval.prompts import extract_sysml_source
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
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned
from research.thesis_agent.pool0_retriever import select_pool0_cards
from research.thesis_agent.prompts import (
    build_initial_messages,
    build_path_a_recovery_messages,
    build_path_b_syntax_messages,
    build_path_c_scoped_messages,
    build_path_d_polish_messages,
)
from research.thesis_agent.scope_guard import (
    CandidateSnapshot,
    build_candidate_snapshot,
    compute_repair_route_and_scope,
    evaluate_candidate_acceptance,
    try_deterministic_pre_repair,
)
from research.thesis_agent.static_auditor import audit_valid_model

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
        res = await compile_pinned(validator, source)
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


def _should_accept_pre_repair(before: CandidateSnapshot, after: CandidateSnapshot) -> bool:
    if after.valid and not before.valid:
        return True
    if before.syntax_errors > 0 and after.syntax_errors == 0:
        return True
    return (not before.valid) and (after.syntax_errors <= before.syntax_errors) and (after.error_count < before.error_count)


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
) -> dict[str, Any]:
    """
    Run the <=4-call ThesisAgent on one specification sample.

    Returns a record fully compatible with `research.eval.run_baselines.summarize_records`,
    augmented with `first_valid_round`, `first_valid_topology`, and `agent_audit`.
    """
    cfg = config or ThesisAgentConfig()
    req_prompt = str(sample["input"]["requirement_prompt"])
    base_model_source = sample["input"].get("base_model_source")
    effective_prompt = (
        f"{req_prompt}\n\nBase model to revise:\n```sysml\n{base_model_source.strip()}\n```"
        if isinstance(base_model_source, str) and base_model_source.strip()
        else req_prompt
    )

    llm_calls: list[LLMCallResult] = []
    rounds: list[dict[str, Any]] = []
    round_audits: list[dict[str, Any]] = []
    best_state: CandidateSnapshot | None = None
    first_valid_state: CandidateSnapshot | None = None
    pilot_calls_used = 0
    polish_attempted = False
    stop_reason = "budget_exhausted"
    last_route_info: dict[str, Any] = {"route": "initial_generation"}
    last_rejection: dict[str, Any] | None = None

    for round_idx in range(1, cfg.max_llm_calls + 1):
        # Decide prompt for this LLM call
        if round_idx == 1:
            cards = select_pool0_cards(
                requirement_prompt=effective_prompt,
                max_cards=cfg.max_pool0_cards,
                dynamic=cfg.enable_dynamic_pool0,
                pool0_path=pool0_path,
            )
            last_route_info = {
                "route": "initial_generation",
                "selected_cards": [c["card_id"] for c in cards],
            }
            messages = build_initial_messages(requirement_prompt=effective_prompt, selected_cards=cards)
        else:
            assert best_state is not None
            if best_state.valid and cfg.enable_semantic_polish and not polish_attempted:
                high_findings = [f for f in best_state.audit_findings if f.get("confidence") == "high"]
                polish_attempted = True
                last_route_info = {
                    "route": "path_d_semantic_polish",
                    "finding_codes": [f.get("code") for f in high_findings],
                }
                messages = build_path_d_polish_messages(
                    requirement_prompt=effective_prompt,
                    current_source=best_state.source,
                    high_findings=high_findings,
                )
            else:
                route_mode = _route_from_snapshot(best_state, cfg)
                last_route_info = route_mode
                if route_mode["route"] == "path_a_truncation_recovery":
                    cards = select_pool0_cards(
                        requirement_prompt=effective_prompt,
                        max_cards=cfg.max_pool0_cards,
                        dynamic=cfg.enable_dynamic_pool0,
                        pool0_path=pool0_path,
                    )
                    messages = build_path_a_recovery_messages(
                        requirement_prompt=effective_prompt,
                        selected_cards=cards,
                        rejection_feedback=last_rejection,
                    )
                elif route_mode["route"] == "path_b_syntax_unblock":
                    cards = select_pool0_cards(
                        requirement_prompt=effective_prompt,
                        diagnostics=route_mode.get("prompt_diagnostics"),
                        max_cards=cfg.max_pool0_cards,
                        dynamic=cfg.enable_dynamic_pool0,
                        pool0_path=pool0_path,
                    )
                    messages = build_path_b_syntax_messages(
                        requirement_prompt=effective_prompt,
                        current_source=best_state.source,
                        route_info=route_mode,
                        selected_cards=cards,
                        rejection_feedback=last_rejection,
                    )
                else:
                    messages = build_path_c_scoped_messages(
                        requirement_prompt=effective_prompt,
                        current_source=best_state.source,
                        route_info=route_mode,
                        rejection_feedback=last_rejection,
                    )

        llm_res = await client.chat(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            seed=seed,
        )
        llm_calls.append(llm_res)
        if llm_res.error is not None:
            return {
                "sample_id": sample["sample_id"],
                "model": model,
                "baseline": "thesis_agent",
                "metadata": sample.get("metadata") or {},
                "relative_path": (sample.get("provenance") or {}).get("relative_path", ""),
                "api_error": llm_res.error,
                "rounds": rounds,
                "valid": False,
                "final_round": len(rounds),
                "extraction_success": False,
                "truncated": llm_res.truncated,
                "calls": [_call_summary(c) for c in llm_calls],
                "agent_audit": {
                    "config": cfg.to_dict(),
                    "llm_calls_used": len(llm_calls),
                    "pilot_calls_used": pilot_calls_used,
                    "stop_reason": "api_error",
                    "round_audits": round_audits,
                },
            }

        extracted, extracted_ok = extract_sysml_source(llm_res.content)
        cand_snap: CandidateSnapshot
        if extracted_ok and extracted.strip():
            val_res = await _validate_pinned_locked(validator, val_lock, extracted, cfg.pinned_pilot_version)
            pilot_calls_used += 1
            cand_snap = build_candidate_snapshot(
                round_idx=round_idx,
                source=extracted,
                extracted_ok=extracted_ok,
                truncated=llm_res.truncated,
                val_result=val_res,
            )

            # Zero-LLM deterministic pre-repair (bare import or unique missing Pilot 0.63.1 stdlib import)
            if cfg.enable_deterministic_pre_repair and not cand_snap.valid:
                pre_src, pre_ops = try_deterministic_pre_repair(extracted, val_res)
                if pre_ops and pre_src != extracted:
                    pre_val = await _validate_pinned_locked(validator, val_lock, pre_src, cfg.pinned_pilot_version)
                    pilot_calls_used += 1
                    pre_snap = build_candidate_snapshot(
                        round_idx=round_idx,
                        source=pre_src,
                        extracted_ok=True,
                        truncated=llm_res.truncated,
                        val_result=pre_val,
                        pre_repair_ops=pre_ops,
                    )
                    if _should_accept_pre_repair(cand_snap, pre_snap):
                        cand_snap = pre_snap

            if cand_snap.valid:
                cand_snap.audit_findings = audit_valid_model(
                    requirement_prompt=effective_prompt,
                    source=cand_snap.source,
                    semantic_model=cand_snap.semantic_model,
                )
        else:
            cand_snap = build_candidate_snapshot(
                round_idx=round_idx,
                source=extracted,
                extracted_ok=False,
                truncated=llm_res.truncated,
                val_result=None,
            )

        decision = evaluate_candidate_acceptance(
            best=best_state,
            cand=cand_snap,
            route_info=last_route_info,
            config=cfg,
        )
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

        round_rec = {
            "round": round_idx,
            "extraction_success": best_state.extracted_ok,
            "source": best_state.source,
            "valid": best_state.valid,
            "diagnostics": best_state.diagnostics,
            "semantic_model": best_state.semantic_model,
            "partial_model": best_state.partial_model,
            "llm": _call_summary(llm_res),
            "candidate_accepted": accepted,
            "decision_reason": decision["reason"],
            "route": last_route_info.get("route"),
        }
        rounds.append(round_rec)
        round_audits.append(
            {
                "round": round_idx,
                "route": last_route_info,
                "candidate_extracted_ok": cand_snap.extracted_ok,
                "candidate_sha256": cand_snap.source_sha256,
                "candidate_source": cand_snap.source,
                "candidate_diagnostics": cand_snap.diagnostics,
                "candidate_valid": cand_snap.valid,
                "candidate_error_count": cand_snap.error_count,
                "candidate_syntax_errors": cand_snap.syntax_errors,
                "candidate_modeling_total": cand_snap.modeling_total,
                "candidate_entity_count": cand_snap.entity_count,
                "pre_repair_ops": cand_snap.pre_repair_ops,
                "audit_findings": cand_snap.audit_findings,
                "accepted": accepted,
                "decision_reason": decision["reason"],
                "decision_details": decision["details"],
                "best_sha256": best_state.source_sha256,
            }
        )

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

    assert best_state is not None
    final_topo = compute_topology_metrics(best_state.semantic_model, ref_model)
    first_valid_topo = (
        compute_topology_metrics(first_valid_state.semantic_model, ref_model)
        if first_valid_state is not None
        else None
    )
    stability = compute_repair_stability_metrics(rounds)
    usage = _accumulate_llm_usage(llm_calls)
    last_call = llm_calls[-1]

    return {
        "sample_id": sample["sample_id"],
        "model": model,
        "baseline": "thesis_agent",
        "metadata": sample.get("metadata") or {},
        "relative_path": (sample.get("provenance") or {}).get("relative_path", ""),
        "api_error": None,
        "valid": best_state.valid,
        "final_round": len(rounds),
        "first_valid_round": first_valid_state.round_idx if first_valid_state is not None else None,
        "extraction_success": best_state.extracted_ok,
        "truncated": any(c.truncated for c in llm_calls),
        "response_model": last_call.response_model,
        "has_reasoning": any(c.has_reasoning for c in llm_calls),
        **usage,
        "topology": final_topo,
        "first_valid_topology": first_valid_topo,
        "stability": stability,
        "rounds": rounds,
        "agent_audit": {
            "config": cfg.to_dict(),
            "llm_calls_used": len(llm_calls),
            "pilot_calls_used": pilot_calls_used,
            "stop_reason": stop_reason,
            "final_source_sha256": best_state.source_sha256,
            "polish_attempted": polish_attempted,
            "round_audits": round_audits,
        },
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


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run or dry-check the <=4-call ThesisAgent.")
    parser.add_argument(
        "--split",
        choices=sorted(SPLIT_PATHS),
        default="split1_dev_diag",
    )
    parser.add_argument("--models", nargs="+", default=list(EVAL_MODELS))
    parser.add_argument(
        "--ablation",
        choices=["full", "no_dynamic_pool0", "no_trunc_recovery", "no_pre_repair", "no_scope_guard", "no_semantic_polish"],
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
        help="Optional temperature override; defaults to per-model protocol (hy4=1.0, others=0.0).",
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
) -> dict[str, Any]:
    """Run formal split evaluation with evaluation-side reference graph construction and split-scoped output."""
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
    validator = PilotSubprocessValidator(tooling_dir=TOOLING, use_daemon=True, timeout_seconds=45)
    await validator.warmup()
    val_lock = asyncio.Lock()
    split_ablation_dir = output_dir / split_name / ablation
    split_ablation_dir.mkdir(parents=True, exist_ok=True)
    all_summaries: dict[str, Any] = {}
    ordered_ids = [str(s["sample_id"]) for s in samples]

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
                    obj_cfg = (obj.get("agent_audit") or {}).get("config")
                    if (
                        obj.get("api_error") is None
                        and obj.get("sample_id")
                        and obj.get("model") == model
                        and (obj_cfg is None or obj_cfg == cfg.to_dict())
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

    extractor_file = REPO_ROOT / "research" / "eval" / "prompts.py"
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
        "extractor_file": "research/eval/prompts.py",
        "extractor_sha256": hashlib.sha256(extractor_file.read_bytes()).hexdigest() if extractor_file.is_file() else None,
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
                        requirement_prompt=str(s["input"]["requirement_prompt"]),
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
