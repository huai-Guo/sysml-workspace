"""
Phase 2 (RQ1): Empirical Failure, Conformance Illusion, and GCR Regression Analyzer.

Reads frozen `split1_dev_diag.jsonl` and `research/results/phase2_split1_diag/*/*.jsonl`
to produce `ERROR_ANALYSIS.json` and `ERROR_ANALYSIS.md` for Open Coding.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from research.eval.llm_client import EVAL_MODELS
from research.eval.run_baselines import model_slug as to_model_slug

DEFAULT_SPLIT = REPO_ROOT / "research" / "data" / "processed" / "split1_dev_diag.jsonl"
DEFAULT_OUT_DIR = REPO_ROOT / "research" / "results" / "phase2_split1_diag"


def normalize_diagnostic_message(msg: str) -> str:
    s = re.sub(r"\s+", " ", msg.strip())
    s = re.sub(r"''[^']*''", "'<ID>'", s)
    s = re.sub(r"(?<![A-Za-z])'[^']*'", "'<ID>'", s)
    s = re.sub(r'"[^"]*"', '"<STR>"', s)
    if len(s) > 120:
        s = s[:117] + "..."
    return s


def percentile(sorted_vals: list[float], pct: float) -> float | None:
    if not sorted_vals:
        return None
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return round(sorted_vals[idx], 2)


def analyze_directory(
    split_path: Path,
    results_dir: Path,
    model_slugs: set[str] | None = None,
) -> tuple[dict[str, Any], str]:
    split_rows = {
        r["sample_id"]: r
        for r in (
            json.loads(l)
            for l in split_path.read_text(encoding="utf-8").splitlines()
            if l.strip()
        )
    }

    pattern_counts: Counter[tuple[str, str]] = Counter()
    pattern_by_model: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    pattern_by_baseline: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    pattern_by_subset: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    pattern_examples: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)

    low_recall_valid: list[dict[str, Any]] = []
    omitted_kind_gaps: Counter[str] = Counter()

    gcr_regressions: list[dict[str, Any]] = []
    gcr_delete_to_pass: list[dict[str, Any]] = []
    gcr_transitions: Counter[str] = Counter()

    overhead_stats: dict[str, dict[str, Any]] = {}

    for model_dir in sorted(p for p in results_dir.iterdir() if p.is_dir()):
        model_slug = model_dir.name
        if model_slugs is not None and model_slug not in model_slugs:
            continue
        for jsonl_path in sorted(model_dir.glob("*.jsonl")):
            baseline = jsonl_path.stem
            rows = [
                json.loads(l)
                for l in jsonl_path.read_text(encoding="utf-8").splitlines()
                if l.strip()
            ]
            reason_toks: list[float] = []
            latencies: list[float] = []
            trunc_count = 0
            ext_fail_count = 0

            for rec in rows:
                sid = rec["sample_id"]
                subset = (
                    "grammar_stress_test"
                    if str(rec.get("relative_path", "")).startswith("Simple Tests/")
                    else "engineering_system"
                )
                if rec.get("truncated"):
                    trunc_count += 1
                if not rec.get("extraction_success"):
                    ext_fail_count += 1
                if rec.get("total_reasoning_tokens") is not None:
                    reason_toks.append(float(rec["total_reasoning_tokens"]))
                if rec.get("total_latency_ms") is not None:
                    latencies.append(float(rec["total_latency_ms"]))

                rounds = rec.get("rounds") or []
                for rd in rounds:
                    if rd.get("valid"):
                        continue
                    for d in rd.get("diagnostics") or []:
                        if d.get("severity") != "error":
                            continue
                        dkind = str(d.get("kind") or "unknown")
                        norm_msg = normalize_diagnostic_message(str(d.get("message") or ""))
                        key = (dkind, norm_msg)
                        pattern_counts[key] += 1
                        pattern_by_model[key][model_slug] += 1
                        pattern_by_baseline[key][baseline] += 1
                        pattern_by_subset[key][subset] += 1
                        if len(pattern_examples[key]) < 3:
                            pattern_examples[key].append(
                                {
                                    "sample_id": sid,
                                    "model": model_slug,
                                    "baseline": baseline,
                                    "round": rd.get("round"),
                                    "line": d.get("line"),
                                    "raw_message": str(d.get("message") or "")[:200],
                                }
                            )

                # Conformance illusion on valid final models
                if rec.get("valid"):
                    topo = rec.get("topology") or {}
                    er = float(topo.get("entity_recall") or 0.0)
                    rf1 = float(topo.get("relation_f1") or 0.0)
                    if er < 0.60 or rf1 < 0.40:
                        ref_ast = ((split_rows.get(sid) or {}).get("reference") or {}).get("ast_summary") or {}
                        for tag in ((split_rows.get(sid) or {}).get("metadata") or {}).get("grammar_tags") or []:
                            omitted_kind_gaps[tag] += 1
                        low_recall_valid.append(
                            {
                                "sample_id": sid,
                                "model": model_slug,
                                "baseline": baseline,
                                "entity_precision": topo.get("entity_precision"),
                                "entity_recall": er,
                                "entity_f1": topo.get("entity_f1"),
                                "relation_f1": rf1,
                                "ref_entities": topo.get("ref_entity_count"),
                                "pred_entities": topo.get("pred_entity_count"),
                                "ref_ast_summary": ref_ast,
                            }
                        )

                # GCR dynamics
                if baseline == "vanilla_gcr" and rounds:
                    r1_valid = bool(rounds[0].get("valid"))
                    final_valid = bool(rec.get("valid"))
                    gcr_transitions[f"r1_{'pass' if r1_valid else 'fail'}__final_{'pass' if final_valid else 'fail'}"] += 1
                    stab = rec.get("stability") or {}
                    if stab.get("cross_block_regression"):
                        gcr_regressions.append(
                            {
                                "sample_id": sid,
                                "model": model_slug,
                                "regressed_block_events": stab.get("regressed_block_events"),
                                "final_valid": final_valid,
                                "rounds": len(rounds),
                            }
                        )
                    if stab.get("delete_to_pass"):
                        gcr_delete_to_pass.append(
                            {
                                "sample_id": sid,
                                "model": model_slug,
                                "round1_entity_count": stab.get("round1_entity_count"),
                                "final_entity_count": stab.get("final_entity_count"),
                                "entity_delta": stab.get("entity_delta"),
                                "entity_recall": (rec.get("topology") or {}).get("entity_recall"),
                            }
                        )

            reason_sorted = sorted(reason_toks)
            lat_sorted = sorted(latencies)
            overhead_stats[f"{model_slug}::{baseline}"] = {
                "n": len(rows),
                "truncated_count": trunc_count,
                "extraction_fail_count": ext_fail_count,
                "reasoning_tokens_p50": percentile(reason_sorted, 50),
                "reasoning_tokens_p90": percentile(reason_sorted, 90),
                "reasoning_tokens_max": max(reason_sorted) if reason_sorted else None,
                "latency_ms_p50": percentile(lat_sorted, 50),
                "latency_ms_p90": percentile(lat_sorted, 90),
                "latency_ms_max": max(lat_sorted) if lat_sorted else None,
            }

    top_patterns = []
    for (dkind, norm_msg), cnt in pattern_counts.most_common(25):
        top_patterns.append(
            {
                "kind": dkind,
                "normalized_message": norm_msg,
                "total_occurrences": cnt,
                "by_model": dict(pattern_by_model[(dkind, norm_msg)]),
                "by_baseline": dict(pattern_by_baseline[(dkind, norm_msg)]),
                "by_subset": dict(pattern_by_subset[(dkind, norm_msg)]),
                "examples": pattern_examples[(dkind, norm_msg)],
            }
        )

    analysis_json = {
        "total_error_diagnostics": sum(pattern_counts.values()),
        "unique_normalized_patterns": len(pattern_counts),
        "top_25_diagnostic_patterns": top_patterns,
        "conformance_illusion": {
            "low_recall_or_low_rel_valid_count": len(low_recall_valid),
            "grammar_tags_in_low_recall_cases": dict(omitted_kind_gaps.most_common()),
            "sample_cases": low_recall_valid[:30],
        },
        "gcr_dynamics": {
            "transition_counts": dict(gcr_transitions),
            "cross_block_regression_count": len(gcr_regressions),
            "cross_block_regressions": gcr_regressions,
            "delete_to_pass_count": len(gcr_delete_to_pass),
            "delete_to_pass_cases": gcr_delete_to_pass,
        },
        "overhead_and_truncation": overhead_stats,
    }

    md = [
        "# Phase 2 Empirical Error & Conformance Illusion Analysis (Split 1 Dev Diag)",
        "",
        f"- Total error diagnostics across all rounds: **{analysis_json['total_error_diagnostics']}** "
        f"(unique normalized patterns: **{analysis_json['unique_normalized_patterns']}**)",
        f"- Conformance Illusion cases (valid model with `Entity-R < 0.60` or `Rel-F1 < 0.40`): **{len(low_recall_valid)}**",
        f"- Vanilla GCR transitions: `{dict(gcr_transitions)}`",
        f"- Vanilla GCR `cross_block_regression` cases: **{len(gcr_regressions)}**; `delete_to_pass` cases: **{len(gcr_delete_to_pass)}**",
        "",
        "## Top 20 Normalized OMG Pilot 0.63.1 Diagnostic Patterns",
        "",
        "| Rank | Kind | Count | Engineering | StressTest | Normalized Message |",
        "| :---: | :--- | :---: | :---: | :---: | :--- |",
    ]
    for i, pat in enumerate(top_patterns[:20], start=1):
        eng_n = pat["by_subset"].get("engineering_system", 0)
        gst_n = pat["by_subset"].get("grammar_stress_test", 0)
        msg_esc = pat["normalized_message"].replace("|", "\\|")
        md.append(f"| {i} | `{pat['kind']}` | {pat['total_occurrences']} | {eng_n} | {gst_n} | `{msg_esc}` |")

    md.extend(
        [
            "",
            "## Reasoning Token & Latency Percentiles (at `max_tokens=65536`, `timeout=900s`)",
            "",
            "| Model::Baseline | N | Trunc | ExtFail | Reason P50 | Reason P90 | Reason Max | Latency P50 (ms) | Latency P90 (ms) |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for k, v in sorted(overhead_stats.items()):
        md.append(
            f"| `{k}` | {v['n']} | {v['truncated_count']} | {v['extraction_fail_count']} | "
            f"{v['reasoning_tokens_p50']} | {v['reasoning_tokens_p90']} | {v['reasoning_tokens_max']} | "
            f"{v['latency_ms_p50']} | {v['latency_ms_p90']} |"
        )

    return analysis_json, "\n".join(md) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description="Analyze Phase 2 baseline errors and repair dynamics.")
    p.add_argument("--split", default=str(DEFAULT_SPLIT))
    p.add_argument("--results-dir", default=str(DEFAULT_OUT_DIR))
    p.add_argument("--models", default=",".join(EVAL_MODELS))
    args = p.parse_args()

    split_path = Path(args.split).resolve()
    results_dir = Path(args.results_dir).resolve()
    raw_models = [m.strip() for m in args.models.split(",") if m.strip()]
    slugs = {to_model_slug(m) for m in raw_models} if raw_models else None
    out_json, out_md = analyze_directory(split_path, results_dir, model_slugs=slugs)
    (results_dir / "ERROR_ANALYSIS.json").write_text(
        json.dumps(out_json, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (results_dir / "ERROR_ANALYSIS.md").write_text(out_md, encoding="utf-8")
    print(out_md, flush=True)


if __name__ == "__main__":
    main()
