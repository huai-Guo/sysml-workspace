"""
Phase 2 Unified Baseline Evaluation Runner & Resumable Checkpointer.

Evaluates Zero-Shot, Few-Shot (Pool 0), CoT, and Vanilla GCR across
deepseek-v4-flash, qwen4-max, and zhipu/glm-5.4 under uniform thinking-enabled settings.
"""
from __future__ import annotations

import argparse
import asyncio
from collections import defaultdict
from dataclasses import asdict
import json
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))
sys.path.insert(0, str(REPO_ROOT))

from sysml_workspace.parser import PilotSubprocessValidator, SysMLValidatorError
from research.eval.llm_client import AsyncEvalLLMClient, EVAL_MODELS, LLMCallResult, RequestBudget
from research.eval.prompts import (
    build_cot_messages,
    build_few_shot_messages,
    build_repair_messages,
    build_zero_shot_messages,
    extract_sysml_source,
    task_prompt,
)
from research.eval.topo_metrics import (
    compute_repair_stability_metrics,
    compute_topology_metrics,
)

DEFAULT_SPLIT = REPO_ROOT / "research" / "data" / "processed" / "split1_dev_diag.jsonl"
DEFAULT_OUT_DIR = REPO_ROOT / "research" / "results" / "phase2_split1_diag"
TOOLING_DIR = REPO_ROOT / "backend" / "tooling" / "sysml-validator"
ALL_BASELINES = ("zero_shot", "few_shot", "cot", "vanilla_gcr")

MODEL_DEFAULT_TEMPERATURES: dict[str, float] = {
    "hy4": 1.0,
    "moonshot/kimi-k3.1-pro": 1.0,
}


def resolve_model_temperature(model: str, temperature_override: float | None = None) -> float:
    if temperature_override is not None:
        return float(temperature_override)
    return MODEL_DEFAULT_TEMPERATURES.get(model, 0.0)


def is_reusable_zero_shot_record(
    zero_shot_rec: dict[str, Any] | None,
    *,
    expected_model: str | None = None,
) -> bool:
    """Only reuse a cached Round-1 zero_shot record if it succeeded, matches the target model
    (when specified), and records explicit integer http_attempts >= 1."""
    if not zero_shot_rec or zero_shot_rec.get("api_error") is not None:
        return False
    if expected_model is not None and zero_shot_rec.get("model") != expected_model:
        return False
    rounds = zero_shot_rec.get("rounds") or []
    if not rounds or not isinstance(rounds[0], dict):
        return False
    r1_llm = rounds[0].get("llm") or {}
    att = r1_llm.get("http_attempts")
    return isinstance(att, int) and not isinstance(att, bool) and att >= 1


def is_reusable_checkpoint_record(
    rec: dict[str, Any] | None,
    *,
    expected_model: str | None = None,
    expected_baseline: str | None = None,
) -> bool:
    """Strictly validate full-resume checkpoint records: must have succeeded, match model/baseline
    when provided, and carry explicit integer http_attempts >= 1 on every recorded round."""
    if not rec or rec.get("api_error") is not None or not rec.get("sample_id"):
        return False
    if expected_model is not None and rec.get("model") != expected_model:
        return False
    if expected_baseline is not None and rec.get("baseline") != expected_baseline:
        return False
    rounds = rec.get("rounds") or []
    if not rounds or not all(isinstance(rd, dict) for rd in rounds):
        return False
    for rd in rounds:
        llm = rd.get("llm") or {}
        att = llm.get("http_attempts")
        if not (isinstance(att, int) and not isinstance(att, bool) and att >= 1):
            return False
    return True


def model_slug(model: str) -> str:
    return model.replace("/", "__").replace(":", "_")


def guard_blind_split(split_path: Path, allow_blind: bool) -> None:
    norm = str(split_path).lower().replace("\\", "/")
    if ("split2" in norm or "split1_dev_val" in norm) and not allow_blind:
        raise RuntimeError(
            f"Refusing to run evaluation on held-out validation or blind Split 2 dataset ({split_path}) without explicit --allow-blind."
        )


def _diag_to_dict(d: Any) -> dict[str, Any]:
    if isinstance(d, dict):
        return d
    return {
        "severity": d.severity,
        "kind": d.kind,
        "message": d.message,
        "line": d.line,
        "column": d.column,
        "offset": d.offset,
        "length": d.length,
        "code": d.code,
        "source": d.source,
    }


def _call_summary(res: LLMCallResult) -> dict[str, Any]:
    return {
        "requested_model": res.requested_model,
        "response_model": res.response_model,
        "has_reasoning": res.has_reasoning,
        "finish_reason": res.finish_reason,
        "truncated": res.truncated,
        "prompt_tokens": res.prompt_tokens,
        "reasoning_tokens": res.reasoning_tokens,
        "completion_tokens": res.completion_tokens,
        "output_tokens": res.output_tokens,
        "total_tokens": res.total_tokens,
        "latency_ms": res.latency_ms,
        "timestamp_utc": res.timestamp_utc,
        "request_params": res.request_params,
        "error": res.error,
        "http_attempts": res.http_attempts,
        "reasoning_chars": len(res.reasoning_content or ""),
        "content_chars": len(res.content or ""),
    }


async def _validate_locked(
    validator: PilotSubprocessValidator,
    lock: asyncio.Lock,
    source: str,
) -> dict[str, Any]:
    if not source.strip():
        return {
            "valid": False,
            "diagnostics": [
                {
                    "severity": "error",
                    "kind": "syntax",
                    "message": "Empty extracted SysML source.",
                    "line": 1,
                    "column": 1,
                    "offset": 0,
                    "length": 0,
                    "code": None,
                    "source": "eval-extractor",
                }
            ],
            "semantic_model": None,
            "partial_model": None,
            "duration_ms": 0.0,
        }
    try:
        async with lock:
            res = await validator.validate(source)
    except SysMLValidatorError as exc:
        return {
            "valid": False,
            "diagnostics": [
                {
                    "severity": "error",
                    "kind": "internal",
                    "message": f"Pilot validator internal failure: {exc}",
                    "line": 1,
                    "column": 1,
                    "offset": 0,
                    "length": 0,
                    "code": None,
                    "source": "sysml-agent-validator",
                }
            ],
            "semantic_model": None,
            "partial_model": None,
            "duration_ms": 0.0,
        }
    return {
        "valid": bool(res.valid and res.semantic_model is not None),
        "diagnostics": [_diag_to_dict(d) for d in res.diagnostics],
        "semantic_model": res.semantic_model,
        "partial_model": res.partial_model,
        "duration_ms": round(res.duration_ms, 2),
    }


def _load_checkpoint(
    path: Path,
    *,
    expected_model: str | None = None,
    expected_baseline: str | None = None,
) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    if not path.is_file():
        return records
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        if is_reusable_checkpoint_record(
            obj,
            expected_model=expected_model,
            expected_baseline=expected_baseline,
        ):
            records[obj["sample_id"]] = obj
    return records


def _compact_record_for_disk(rec: dict[str, Any]) -> dict[str, Any]:
    out = dict(rec)
    compact_rounds: list[dict[str, Any]] = []
    for rd in rec.get("rounds") or []:
        rd_copy = {k: v for k, v in rd.items() if k not in ("semantic_model", "partial_model")}
        compact_rounds.append(rd_copy)
    out["rounds"] = compact_rounds
    return out


def _write_checkpoint(path: Path, records: dict[str, dict[str, Any]], ordered_ids: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps(_compact_record_for_disk(records[sid]), ensure_ascii=False)
        for sid in ordered_ids
        if sid in records
    ]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


async def _eval_single_turn(
    *,
    sample: dict[str, Any],
    ref_model: dict[str, Any],
    model: str,
    baseline: str,
    client: AsyncEvalLLMClient,
    validator: PilotSubprocessValidator,
    val_lock: asyncio.Lock,
    temperature: float,
    max_tokens: int,
    seed: int | None,
    budget: RequestBudget | None = None,
) -> dict[str, Any]:
    prompt_text = task_prompt(sample)
    if baseline == "zero_shot":
        messages = build_zero_shot_messages(prompt_text)
    elif baseline == "few_shot":
        messages = build_few_shot_messages(prompt_text)
    elif baseline == "cot":
        messages = build_cot_messages(prompt_text)
    else:
        raise ValueError(f"Unsupported single-turn baseline: {baseline}")

    llm_res = await client.chat(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        seed=seed,
        budget=budget,
    )
    if llm_res.error is not None:
        return {
            "sample_id": sample["sample_id"],
            "model": model,
            "baseline": baseline,
            "metadata": sample.get("metadata") or {},
            "relative_path": (sample.get("provenance") or {}).get("relative_path", ""),
            "api_error": llm_res.error,
            "rounds": [],
            "valid": False,
            "final_round": 0,
            "extraction_success": False,
            "truncated": llm_res.truncated,
            "calls": [_call_summary(llm_res)],
        }

    extracted, extracted_ok = extract_sysml_source(llm_res.content)
    val_out = await _validate_locked(validator, val_lock, extracted)
    topo = compute_topology_metrics(val_out["semantic_model"], ref_model)
    round_rec = {
        "round": 1,
        "extraction_success": extracted_ok,
        "source": extracted,
        "valid": val_out["valid"],
        "diagnostics": val_out["diagnostics"],
        "semantic_model": val_out["semantic_model"],
        "partial_model": val_out["partial_model"],
        "validator_ms": val_out["duration_ms"],
        "llm": _call_summary(llm_res),
    }
    stability = compute_repair_stability_metrics([round_rec])

    return {
        "sample_id": sample["sample_id"],
        "model": model,
        "baseline": baseline,
        "metadata": sample.get("metadata") or {},
        "relative_path": (sample.get("provenance") or {}).get("relative_path", ""),
        "api_error": None,
        "valid": val_out["valid"],
        "final_round": 1,
        "extraction_success": extracted_ok,
        "truncated": llm_res.truncated,
        "response_model": llm_res.response_model,
        "has_reasoning": llm_res.has_reasoning,
        "total_prompt_tokens": llm_res.prompt_tokens or 0,
        "total_reasoning_tokens": llm_res.reasoning_tokens or 0,
        "total_output_tokens": llm_res.output_tokens or 0,
        "total_tokens": llm_res.total_tokens or 0,
        "total_latency_ms": llm_res.latency_ms,
        "topology": topo,
        "stability": stability,
        "rounds": [round_rec],
    }


async def _eval_vanilla_gcr(
    *,
    sample: dict[str, Any],
    ref_model: dict[str, Any],
    model: str,
    zero_shot_rec: dict[str, Any] | None,
    client: AsyncEvalLLMClient,
    validator: PilotSubprocessValidator,
    val_lock: asyncio.Lock,
    temperature: float,
    max_tokens: int,
    seed: int | None,
    max_repair_rounds: int,
) -> dict[str, Any]:
    budget = RequestBudget(max_attempts=max_repair_rounds + 1)
    if not is_reusable_zero_shot_record(zero_shot_rec):
        r1_base = await _eval_single_turn(
            sample=sample,
            ref_model=ref_model,
            model=model,
            baseline="zero_shot",
            client=client,
            validator=validator,
            val_lock=val_lock,
            temperature=temperature,
            max_tokens=max_tokens,
            seed=seed,
            budget=budget,
        )
    else:
        r1_base = json.loads(json.dumps(zero_shot_rec))
        r1_llm = ((r1_base.get("rounds") or [{}])[0]).get("llm") or {}
        r1_attempts = int(r1_llm["http_attempts"])
        for _ in range(r1_attempts):
            budget.consume(kind="reused_zero_shot_round1", model=model)

    if r1_base.get("api_error") is not None:
        r1_base["baseline"] = "vanilla_gcr"
        r1_base["llm_budget_cap"] = budget.max_attempts
        r1_base["llm_http_attempts_total"] = budget.used_attempts
        r1_base["budget_events"] = budget.events
        return r1_base

    rounds: list[dict[str, Any]] = list(r1_base["rounds"])
    current = rounds[0]
    if "semantic_model" not in current:
        val_r1 = await _validate_locked(validator, val_lock, str(current.get("source") or ""))
        current["semantic_model"] = val_r1["semantic_model"]
        current["partial_model"] = val_r1["partial_model"]
    prompt_text = task_prompt(sample)
    api_error: str | None = None

    for round_idx in range(2, max_repair_rounds + 2):
        if current["valid"] or budget.remaining <= 0:
            break
        repair_msgs = build_repair_messages(
            requirement_prompt=prompt_text,
            current_source=current["source"],
            diagnostics=current["diagnostics"],
        )
        llm_res = await client.chat(
            model=model,
            messages=repair_msgs,
            temperature=temperature,
            max_tokens=max_tokens,
            seed=seed,
            budget=budget,
        )
        if llm_res.error is not None:
            api_error = llm_res.error
            break
        extracted, extracted_ok = extract_sysml_source(llm_res.content)
        val_out = await _validate_locked(validator, val_lock, extracted)
        next_round = {
            "round": round_idx,
            "extraction_success": extracted_ok,
            "source": extracted,
            "valid": val_out["valid"],
            "diagnostics": val_out["diagnostics"],
            "semantic_model": val_out["semantic_model"],
            "partial_model": val_out["partial_model"],
            "validator_ms": val_out["duration_ms"],
            "llm": _call_summary(llm_res),
        }
        rounds.append(next_round)
        current = next_round

    final_r = rounds[-1]
    topo = compute_topology_metrics(final_r["semantic_model"], ref_model)
    stability = compute_repair_stability_metrics(rounds)

    return {
        "sample_id": sample["sample_id"],
        "model": model,
        "baseline": "vanilla_gcr",
        "metadata": sample.get("metadata") or {},
        "relative_path": (sample.get("provenance") or {}).get("relative_path", ""),
        "api_error": api_error,
        "transport_error": api_error,
        "valid": bool(final_r["valid"]),
        "final_round": final_r["round"],
        "llm_decision_rounds_used": len(rounds),
        "llm_http_attempts_total": budget.used_attempts,
        "llm_budget_cap": budget.max_attempts,
        "budget_events": budget.events,
        "extraction_success": bool(final_r["extraction_success"]),
        "truncated": any(bool((r.get("llm") or {}).get("truncated")) for r in rounds),
        "response_model": (final_r.get("llm") or {}).get("response_model"),
        "has_reasoning": all(bool((r.get("llm") or {}).get("has_reasoning")) for r in rounds),
        "total_prompt_tokens": sum(((r.get("llm") or {}).get("prompt_tokens") or 0) for r in rounds),
        "total_reasoning_tokens": sum(((r.get("llm") or {}).get("reasoning_tokens") or 0) for r in rounds),
        "total_output_tokens": sum(((r.get("llm") or {}).get("output_tokens") or 0) for r in rounds),
        "total_tokens": sum(((r.get("llm") or {}).get("total_tokens") or 0) for r in rounds),
        "total_latency_ms": round(sum(((r.get("llm") or {}).get("latency_ms") or 0.0) for r in rounds), 2),
        "topology": topo,
        "stability": stability,
        "rounds": rounds,
    }


def _mean(vals: list[float]) -> float | None:
    return round(sum(vals) / len(vals), 4) if vals else None


def summarize_records(records: list[dict[str, Any]], max_repair_rounds: int = 3) -> dict[str, Any]:
    n = len(records)
    if n == 0:
        return {"n": 0}
    valid_recs = [r for r in records if r.get("valid")]
    ext_ok = [r for r in records if r.get("extraction_success")]
    trunc_recs = [r for r in records if r.get("truncated")]
    first_trunc_recs = [
        r
        for r in records
        if r.get("rounds") and bool(((r["rounds"][0]).get("llm") or {}).get("truncated"))
    ]
    final_trunc_recs = [
        r
        for r in records
        if r.get("rounds") and bool(((r["rounds"][-1]).get("llm") or {}).get("truncated"))
    ]
    err_recs = [r for r in records if r.get("api_error") is not None]
    transport_err_recs = [
        r for r in records if r.get("transport_error") is not None or r.get("api_error") is not None
    ]

    response_model_counts: dict[str, int] = defaultdict(int)
    for r in records:
        rounds = r.get("rounds") or []
        found_in_rounds = False
        for rd in rounds:
            rm = (rd.get("llm") or {}).get("response_model")
            if rm:
                response_model_counts[str(rm)] += 1
                found_in_rounds = True
        if not found_in_rounds and r.get("response_model"):
            response_model_counts[str(r["response_model"])] += 1

    csr = {}
    for k in range(1, max_repair_rounds + 2):
        # Count actual observed compilation passes (never erase an already-passed round
        # if a subsequent optional round such as Path D experienced a transport error).
        passed_k = sum(
            1
            for r in records
            if any(bool(rd.get("valid")) and int(rd.get("round", 99)) <= k for rd in (r.get("rounds") or []))
        )
        csr[f"csr_at_{k}"] = round(passed_k / n, 4)

    diag_counts = [
        len([d for d in (r["rounds"][-1].get("diagnostics") or []) if d.get("severity") == "error"])
        for r in records
        if r.get("rounds")
    ]
    dangling_vals = [
        float(r["topology"]["dangling_rate"])
        for r in valid_recs
        if r.get("topology") and r["topology"].get("dangling_rate") is not None
    ]
    unconn_vals = [
        float(r["topology"]["unconnected_port_rate"])
        for r in valid_recs
        if r.get("topology") and r["topology"].get("unconnected_port_rate") is not None
    ]

    return {
        "n": n,
        "api_error_count": len(err_recs),
        "transport_error_count": len(transport_err_recs),
        "extraction_success_rate": round(len(ext_ok) / n, 4),
        "truncated_rate": round(len(trunc_recs) / n, 4),
        "first_round_truncated_rate": round(len(first_trunc_recs) / n, 4),
        "any_round_truncated_rate": round(len(trunc_recs) / n, 4),
        "final_round_truncated_rate": round(len(final_trunc_recs) / n, 4),
        **csr,
        "avg_rounds": _mean([float(r.get("final_round") or 0) for r in records]),
        "avg_final_errors": _mean([float(x) for x in diag_counts]),
        "cross_block_regression_rate": round(
            sum(1 for r in records if (r.get("stability") or {}).get("cross_block_regression")) / n, 4
        ),
        "element_loss_rate": round(
            sum(1 for r in records if (r.get("stability") or {}).get("element_loss")) / n, 4
        ),
        "delete_to_pass_rate": round(
            sum(1 for r in records if (r.get("stability") or {}).get("delete_to_pass")) / n, 4
        ),
        "strict_kind_f1": _mean([float((r.get("topology") or {}).get("kind_f1", 0.0)) for r in records]),
        "strict_entity_precision": _mean([float((r.get("topology") or {}).get("entity_precision", 0.0)) for r in records]),
        "strict_entity_recall": _mean([float((r.get("topology") or {}).get("entity_recall", 0.0)) for r in records]),
        "strict_entity_f1": _mean([float((r.get("topology") or {}).get("entity_f1", 0.0)) for r in records]),
        "strict_relation_kind_f1": _mean([float((r.get("topology") or {}).get("relation_kind_f1", 0.0)) for r in records]),
        "strict_relation_f1": _mean([float((r.get("topology") or {}).get("relation_f1", 0.0)) for r in records]),
        "valid_only_n": len(valid_recs),
        "valid_only_kind_f1": _mean([float((r.get("topology") or {}).get("kind_f1", 0.0)) for r in valid_recs]),
        "valid_only_entity_precision": _mean([float((r.get("topology") or {}).get("entity_precision", 0.0)) for r in valid_recs]),
        "valid_only_entity_recall": _mean([float((r.get("topology") or {}).get("entity_recall", 0.0)) for r in valid_recs]),
        "valid_only_entity_f1": _mean([float((r.get("topology") or {}).get("entity_f1", 0.0)) for r in valid_recs]),
        "valid_only_relation_f1": _mean([float((r.get("topology") or {}).get("relation_f1", 0.0)) for r in valid_recs]),
        "valid_only_dangling_rate": _mean(dangling_vals),
        "valid_only_unconnected_port_rate": _mean(unconn_vals),
        "avg_prompt_tokens": _mean([float(r.get("total_prompt_tokens") or 0) for r in records]),
        "avg_reasoning_tokens": _mean([float(r.get("total_reasoning_tokens") or 0) for r in records]),
        "avg_output_tokens": _mean([float(r.get("total_output_tokens") or 0) for r in records]),
        "avg_total_tokens": _mean([float(r.get("total_tokens") or 0) for r in records]),
        "avg_latency_ms": _mean([float(r.get("total_latency_ms") or 0.0) for r in records]),
        "response_model_counts": dict(sorted(response_model_counts.items())),
        "observed_response_models": sorted(response_model_counts.keys()),
    }


def build_summary_report(
    all_runs: dict[str, dict[str, list[dict[str, Any]]]],
    *,
    max_repair_rounds: int,
    run_config: dict[str, Any],
) -> tuple[dict[str, Any], str]:
    overall: dict[str, dict[str, Any]] = {}
    by_subset: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    by_difficulty: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)

    md_lines = [
        "# Phase 2 Baseline Evaluation Summary",
        "",
        f"- Config: `{json.dumps(run_config)}`",
        "",
        "| Model | Baseline | N | Ext% | 1stTrunc% | AnyTrunc% | FinalTrunc% | CSR@1 | CSR@4 | Regress% | Del2Pass% | Kind-F1 | Ent-P | Ent-R | Ent-F1 | Rel-F1 | Val-N | Val-Ent-F1 | ReasonTok | OutTok | Latency(ms) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    snapshot_lines = [
        "",
        "## Observed Response Models (All Rounds)",
        "",
        "| Model | Baseline | Observed Snapshots (All-Round Call Counts) |",
        "| :--- | :--- | :--- |",
    ]

    for model, baselines_map in all_runs.items():
        overall[model] = {}
        for baseline, recs in baselines_map.items():
            s = summarize_records(recs, max_repair_rounds=max_repair_rounds)
            overall[model][baseline] = s

            eng = [r for r in recs if not str(r.get("relative_path", "")).startswith("Simple Tests/")]
            gst = [r for r in recs if str(r.get("relative_path", "")).startswith("Simple Tests/")]
            by_subset[f"{model}::{baseline}"]["engineering_systems"] = summarize_records(eng, max_repair_rounds=max_repair_rounds)
            by_subset[f"{model}::{baseline}"]["grammar_stress_tests"] = summarize_records(gst, max_repair_rounds=max_repair_rounds)
            for diff in ("simple", "medium", "complex"):
                sub = [r for r in recs if (r.get("metadata") or {}).get("difficulty") == diff]
                if sub:
                    by_difficulty[f"{model}::{baseline}"][diff] = summarize_records(sub, max_repair_rounds=max_repair_rounds)

            def _pct(v: Any) -> str:
                return f"{v*100:.1f}%" if isinstance(v, (int, float)) else "-"

            def _f(v: Any) -> str:
                return f"{v:.3f}" if isinstance(v, (int, float)) else "-"

            def _i(v: Any) -> str:
                return f"{v:.0f}" if isinstance(v, (int, float)) else "-"

            md_lines.append(
                f"| `{model}` | `{baseline}` | {s['n']} | {_pct(s.get('extraction_success_rate'))} | "
                f"{_pct(s.get('first_round_truncated_rate'))} | {_pct(s.get('any_round_truncated_rate'))} | "
                f"{_pct(s.get('final_round_truncated_rate'))} | {_pct(s.get('csr_at_1'))} | "
                f"{_pct(s.get(f'csr_at_{max_repair_rounds + 1}'))} | {_pct(s.get('cross_block_regression_rate'))} | "
                f"{_pct(s.get('delete_to_pass_rate'))} | {_f(s.get('strict_kind_f1'))} | "
                f"{_f(s.get('strict_entity_precision'))} | {_f(s.get('strict_entity_recall'))} | "
                f"{_f(s.get('strict_entity_f1'))} | {_f(s.get('strict_relation_f1'))} | "
                f"{s.get('valid_only_n', 0)} | {_f(s.get('valid_only_entity_f1'))} | {_i(s.get('avg_reasoning_tokens'))} | "
                f"{_i(s.get('avg_output_tokens'))} | {_i(s.get('avg_latency_ms'))} |"
            )
            snapshot_lines.append(
                f"| `{model}` | `{baseline}` | `{json.dumps(s.get('response_model_counts', {}))}` |"
            )

    md_lines.extend(snapshot_lines)
    report_json = {
        "config": run_config,
        "overall": overall,
        "by_subset": dict(by_subset),
        "by_difficulty": dict(by_difficulty),
    }
    return report_json, "\n".join(md_lines) + "\n"


async def run_evaluation(args: argparse.Namespace) -> dict[str, Any]:
    split_path = Path(args.split).resolve()
    guard_blind_split(split_path, allow_blind=args.allow_blind)
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    samples = [
        json.loads(line)
        for line in split_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if args.sample_ids:
        wanted = {s.strip() for s in args.sample_ids.split(",") if s.strip()}
        samples = [s for s in samples if s["sample_id"] in wanted]
    if not samples:
        raise RuntimeError("No matching samples found to evaluate.")
    ordered_ids = [s["sample_id"] for s in samples]

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    baselines = [b.strip() for b in args.baselines.split(",") if b.strip()]

    all_runs: dict[str, dict[str, list[dict[str, Any]]]] = {}
    if args.summarize_only:
        for model in models:
            all_runs[model] = {}
            slug = model_slug(model)
            for baseline in baselines:
                ckpt_path = out_dir / slug / f"{baseline}.jsonl"
                records = _load_checkpoint(ckpt_path)
                all_runs[model][baseline] = [records[sid] for sid in ordered_ids if sid in records]
    else:
        validator = PilotSubprocessValidator(tooling_dir=TOOLING_DIR, use_daemon=True, timeout_seconds=45)
        await validator.warmup()
        val_lock = asyncio.Lock()
        client = AsyncEvalLLMClient(
            timeout_seconds=args.timeout,
            max_retries=3,
            tpm_limit=args.tpm_limit,
            stream=args.stream,
        )

        try:
            # Pre-validate references once for semantic_model gold graphs
            ref_models: dict[str, dict[str, Any]] = {}
            for s in samples:
                r_out = await _validate_locked(validator, val_lock, s["reference"]["sysml_source"])
                if not r_out["valid"] or r_out["semantic_model"] is None:
                    raise RuntimeError(f"Reference sample failed Pilot: {s['sample_id']}")
                ref_models[s["sample_id"]] = r_out["semantic_model"]

            sem = asyncio.Semaphore(max(1, args.concurrency))

            for model in models:
                all_runs[model] = {}
                slug = model_slug(model)
                for baseline in baselines:
                    ckpt_path = out_dir / slug / f"{baseline}.jsonl"
                    records = _load_checkpoint(
                        ckpt_path, expected_model=model, expected_baseline=baseline
                    )
                    zs_ckpt = (
                        _load_checkpoint(
                            out_dir / slug / "zero_shot.jsonl",
                            expected_model=model,
                            expected_baseline="zero_shot",
                        )
                        if baseline == "vanilla_gcr"
                        else {}
                    )

                    pending = [s for s in samples if s["sample_id"] not in records]
                    print(
                        f"[eval] model={model} baseline={baseline} total={len(samples)} cached={len(records)} pending={len(pending)}",
                        flush=True,
                    )

                    ckpt_lock = asyncio.Lock()

                    async def _run_one(sample: dict[str, Any]) -> None:
                        sid = sample["sample_id"]
                        eff_temp = resolve_model_temperature(model, args.temperature)
                        async with sem:
                            if baseline == "vanilla_gcr":
                                rec = await _eval_vanilla_gcr(
                                    sample=sample,
                                    ref_model=ref_models[sid],
                                    model=model,
                                    zero_shot_rec=zs_ckpt.get(sid),
                                    client=client,
                                    validator=validator,
                                    val_lock=val_lock,
                                    temperature=eff_temp,
                                    max_tokens=args.max_tokens,
                                    seed=args.seed,
                                    max_repair_rounds=args.max_repair_rounds,
                                )
                            else:
                                rec = await _eval_single_turn(
                                    sample=sample,
                                    ref_model=ref_models[sid],
                                    model=model,
                                    baseline=baseline,
                                    client=client,
                                    validator=validator,
                                    val_lock=val_lock,
                                    temperature=eff_temp,
                                    max_tokens=args.max_tokens,
                                    seed=args.seed,
                                )
                        async with ckpt_lock:
                            records[sid] = rec
                            _write_checkpoint(ckpt_path, records, ordered_ids)
                            done_n = len(records)
                            if done_n % 10 == 0 or done_n == len(samples):
                                valid_n = sum(1 for r in records.values() if r.get("valid"))
                                err_n = sum(1 for r in records.values() if r.get("api_error") is not None)
                                print(
                                    f"[progress] model={model} baseline={baseline} done={done_n}/{len(samples)} valid={valid_n}/{done_n} api_err={err_n}",
                                    flush=True,
                                )

                    if pending:
                        await asyncio.gather(*(_run_one(s) for s in pending))

                    all_runs[model][baseline] = [records[sid] for sid in ordered_ids if sid in records]
        finally:
            await client.aclose()
            await validator.aclose()

    if args.no_summary:
        return {"skipped_summary": True, "models": models, "baselines": baselines}

    observed_temps: dict[str, list[float]] = {}
    observed_max_tokens: dict[str, list[int]] = {}
    for m in models:
        ts: set[float] = set()
        mts: set[int] = set()
        for recs in (all_runs.get(m) or {}).values():
            for rec in recs:
                for rd in rec.get("rounds") or []:
                    rp = (rd.get("llm") or {}).get("request_params") or {}
                    if rp.get("temperature") is not None:
                        ts.add(float(rp["temperature"]))
                    if rp.get("max_tokens") is not None:
                        mts.add(int(rp["max_tokens"]))
        observed_temps[m] = sorted(ts)
        observed_max_tokens[m] = sorted(mts)

    run_config = {
        "split": str(split_path.relative_to(REPO_ROOT)).replace("\\", "/") if split_path.is_relative_to(REPO_ROOT) else str(split_path),
        "sample_count": len(samples),
        "models": models,
        "baselines": baselines,
        "temperature": args.temperature,
        "observed_temperatures_by_model": observed_temps,
        "max_tokens": args.max_tokens,
        "observed_max_tokens_by_model": observed_max_tokens,
        "timeout_seconds": args.timeout,
        "tpm_limit": args.tpm_limit,
        "seed": args.seed,
        "max_repair_rounds": args.max_repair_rounds,
        "stream": args.stream,
        "thinking_mode": "default_enabled",
    }
    report_json, report_md = build_summary_report(
        all_runs,
        max_repair_rounds=args.max_repair_rounds,
        run_config=run_config,
    )
    (out_dir / "SUMMARY.json").write_text(
        json.dumps(report_json, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (out_dir / "SUMMARY.md").write_text(report_md, encoding="utf-8")
    print(report_md, flush=True)
    return report_json


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run unified Phase 2 SysML v2 baseline evaluations.")
    p.add_argument("--split", default=str(DEFAULT_SPLIT))
    p.add_argument("--models", default=",".join(EVAL_MODELS))
    p.add_argument("--baselines", default=",".join(ALL_BASELINES))
    p.add_argument("--sample-ids", default="")
    p.add_argument("--max-tokens", type=int, default=65536)
    p.add_argument("--timeout", type=float, default=900.0)
    p.add_argument("--tpm-limit", type=int, default=500000)
    p.add_argument(
        "--temperature",
        type=float,
        default=None,
        help="Optional temperature override; defaults to per-model protocol (hy4=1.0, kimi=1.0, others=0.0).",
    )
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--max-repair-rounds", type=int, default=3)
    p.add_argument("--concurrency", type=int, default=8)
    p.add_argument(
        "--stream",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Use SSE streaming for LLM calls to prevent idle gateway disconnects.",
    )
    p.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    p.add_argument("--no-summary", action="store_true")
    p.add_argument("--summarize-only", action="store_true")
    p.add_argument("--allow-blind", action="store_true")
    return p.parse_args(argv)


def main() -> None:
    args = parse_args()
    asyncio.run(run_evaluation(args))


if __name__ == "__main__":
    main()
