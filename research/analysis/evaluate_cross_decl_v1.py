"""Stage 2 offline paired evaluation of `cross_decl_v1` vs `binding_repair_v1` vs C2.

Evaluates all 174 unique failed final drafts and all 354 unique historical passing
final drafts from `controlled_v2` via `run_thesis_agent_sample` (zero LLM calls,
exhausted budget), verifying:
- Preservation of all 8 prior `binding_repair_v1` wins + exact net gain
- Exact error strata (0 / 1 / 2-5 / 6+), categories, Pilot calls, and rollbacks
- Zero regressions and zero modifications across all 354 passing final drafts
- Shadow_v2 fidelity audit health (`0` audit_error) on every draft
"""

from __future__ import annotations

import argparse
import asyncio
import difflib
import json
from collections import Counter
from dataclasses import replace
from pathlib import Path
from typing import Any

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.c2_preflight_audit import ScriptedMockLLMClient
from research.analysis.review_joint_bank import requirements
from research.analysis.stage0_benchmark import (
    _cohort_category_table,
    _diag_dict,
    _summarize_diagnostics,
    extract_cohorts,
    sha256_text,
)
from research.thesis_agent.agent import run_thesis_agent_sample
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned
from research.thesis_agent.semantic_checks import (
    evaluate_semantic_specs,
    extract_semantic_specs,
)

STAGE0_DEFAULT = (
    Path(__file__).resolve().parents[1]
    / "results/phase3_thesis_agent/next_stage_m1/stage0_benchmark.json"
)


async def evaluate(stage0_path: Path) -> dict[str, Any]:
    stage0 = json.loads(stage0_path.read_text(encoding="utf-8"))
    s0_failed = {(r["sample"], r["source_sha256"]): r for r in stage0["failed_final"]}
    failed_map, passed_map, _ = extract_cohorts()
    prompts = requirements()
    lock = asyncio.Lock()
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)

    cfg_cd = replace(
        ThesisAgentConfig.from_ablation("cross_decl_v1"),
        enable_semantic_polish=False,
    )
    cfg_cd_normal = replace(
        cfg_cd,
        max_llm_calls=1,
    )

    failed_rows: list[dict[str, Any]] = []
    normal_gen_checked = 0
    normal_gen_valid_parity = 0
    normal_gen_sha_parity = 0
    normal_gen_error_parity = 0
    normal_gen_mismatches: list[dict[str, Any]] = []
    newly_valid_sem_verdicts: Counter[str] = Counter()
    newly_valid_sem_conflicts: list[dict[str, Any]] = []

    passed_checked = 0
    passed_valid = 0
    passed_changed = 0
    passed_regressions = 0
    passed_pilot_calls = 0
    passed_audit_errors = 0
    passed_sem_covered_drafts = 0
    passed_sem_covered_reqs: set[str] = set()
    passed_sem_verdicts: Counter[str] = Counter()
    passed_sem_conflicts: list[dict[str, Any]] = []

    try:
        # 1. All 174 unique failed final drafts
        for idx, ((sid, h), item) in enumerate(sorted(failed_map.items()), 1):
            source = item["source"]
            ref_s0 = s0_failed[(sid, h)]
            rec = await run_thesis_agent_sample(
                sample={
                    "sample_id": sid,
                    "input": {"requirement_prompt": prompts[sid]},
                },
                ref_model=None,
                model="offline",
                client=None,
                validator=pilot,
                val_lock=lock,
                initial_state={
                    "source": source,
                    "requests_used": cfg_cd.max_llm_calls,
                },
                config=cfg_cd,
            )
            r0 = rec["rounds"][0]
            a0 = rec["agent_audit"]["round_audits"][0]
            out_src = r0["source"]
            out_hash = sha256_text(out_src)
            diags = [_diag_dict(d) for d in r0["diagnostics"]]
            changed = out_hash != h

            # Independently revalidate any modified draft with pinned Pilot 0.63.1
            recheck_val = None
            if changed:
                recheck_val = await compile_pinned(pilot, out_src)
                if (
                    recheck_val.valid != bool(r0["valid"])
                    or recheck_val.source_sha256 != out_hash
                ):
                    raise ValueError(
                        f"Independent Pilot revalidation mismatch on {sid}/{h[:8]}"
                    )

            # Dual-entrypoint parity: run the EXACT same round-1 draft through
            # normal generation (`ScriptedMockLLMClient`, max_llm_calls=1).
            norm_rec = await run_thesis_agent_sample(
                sample={
                    "sample_id": sid,
                    "input": {"requirement_prompt": prompts[sid]},
                },
                ref_model=None,
                model="offline",
                client=ScriptedMockLLMClient(
                    [{"content": f"```sysml\n{source}\n```"}]
                ),
                validator=pilot,
                val_lock=lock,
                config=cfg_cd_normal,
            )
            nr0 = norm_rec["rounds"][0]
            norm_src = nr0["source"]
            norm_hash = sha256_text(norm_src)
            norm_valid = bool(nr0["valid"])
            norm_diags = [_diag_dict(d) for d in nr0["diagnostics"]]
            norm_err_cnt = sum(
                d.get("severity") == "error" for d in norm_diags
            )
            shared_err_cnt = sum(d.get("severity") == "error" for d in diags)
            normal_gen_checked += 1
            valid_match = norm_valid == bool(r0["valid"])
            sha_match = (norm_hash == out_hash) or (
                norm_src.strip() == out_src.strip()
            )
            err_match = norm_err_cnt == shared_err_cnt
            if valid_match:
                normal_gen_valid_parity += 1
            if sha_match:
                normal_gen_sha_parity += 1
            if err_match:
                normal_gen_error_parity += 1
            if not (valid_match and sha_match and err_match):
                normal_gen_mismatches.append(
                    {
                        "sample": sid,
                        "source_sha256": h[:12],
                        "shared_valid": bool(r0["valid"]),
                        "normal_valid": norm_valid,
                        "shared_errors": shared_err_cnt,
                        "normal_errors": norm_err_cnt,
                        "sha_match": sha_match,
                    }
                )

            # Evaluate automatic NL semantic specs on newly valid drafts
            sem_report_summary = None
            nl_specs = extract_semantic_specs(prompts[sid])
            if bool(r0["valid"]) and nl_specs:
                if recheck_val is None:
                    recheck_val = await compile_pinned(pilot, out_src)
                sem_state = type(
                    "_SemState",
                    (),
                    {
                        "valid": recheck_val.valid,
                        "source": out_src,
                        "semantic_model": recheck_val.semantic_model,
                    },
                )()
                sem_rep = evaluate_semantic_specs(nl_specs, sem_state)
                sem_report_summary = sem_rep["counts"]
                for sres in sem_rep["results"]:
                    newly_valid_sem_verdicts[sres["status"]] += 1
                    if sres["status"] == "conflict":
                        newly_valid_sem_conflicts.append(
                            {
                                "sample": sid,
                                "source_sha256": h[:12],
                                "spec_id": sres["spec_id"],
                                "reason": sres["reason"],
                            }
                        )

            row: dict[str, Any] = {
                "sample": sid,
                "source_sha256": h,
                "origins": item["origins"],
                "c2_recompiled": ref_s0["recompiled"],
                "binding_repair_v1": ref_s0["binding_repair_v1"],
                "cross_decl_v1": {
                    **_summarize_diagnostics(bool(r0["valid"]), diags),
                    "changed": changed,
                    "output_sha256": out_hash,
                    "pilot_calls": rec["agent_audit"]["pilot_calls_used"],
                    "pre_repair_ops": a0.get("pre_repair_ops", []),
                    "fidelity_audit_error": (a0.get("fidelity") or {}).get(
                        "audit_error"
                    ),
                    "normal_gen_valid": norm_valid,
                    "normal_gen_sha_match": sha_match,
                    "normal_gen_error_match": err_match,
                    "nl_semantic_spec_count": len(nl_specs),
                    "nl_semantic_counts": sem_report_summary,
                },
            }
            if changed:
                row["diff"] = list(
                    difflib.unified_diff(
                        source.splitlines(),
                        out_src.splitlines(),
                        n=0,
                        lineterm="",
                    )
                )
            failed_rows.append(row)
            if idx % 30 == 0 or idx == len(failed_map):
                print(
                    f"[stage2-eval] failed_final {idx}/{len(failed_map)}",
                    flush=True,
                )

        # 2. All 354 historical passing final drafts (zero-regression check)
        for idx, ((sid, h), item) in enumerate(sorted(passed_map.items()), 1):
            source = item["source"]
            rec = await run_thesis_agent_sample(
                sample={
                    "sample_id": sid,
                    "input": {"requirement_prompt": prompts[sid]},
                },
                ref_model=None,
                model="offline",
                client=None,
                validator=pilot,
                val_lock=lock,
                initial_state={
                    "source": source,
                    "requests_used": cfg_cd.max_llm_calls,
                },
                config=cfg_cd,
            )
            r0 = rec["rounds"][0]
            a0 = rec["agent_audit"]["round_audits"][0]
            passed_checked += 1
            if r0["valid"]:
                passed_valid += 1
            else:
                passed_regressions += 1
            if sha256_text(r0["source"]) != h:
                passed_changed += 1
            passed_pilot_calls += rec["agent_audit"]["pilot_calls_used"]
            if (a0.get("fidelity") or {}).get("audit_error"):
                passed_audit_errors += 1
            nl_specs = extract_semantic_specs(prompts[sid])
            if nl_specs and r0["valid"] and r0.get("semantic_model"):
                passed_sem_covered_drafts += 1
                passed_sem_covered_reqs.add(sid)
                sem_state = type(
                    "_SemState",
                    (),
                    {
                        "valid": True,
                        "source": r0["source"],
                        "semantic_model": r0["semantic_model"],
                    },
                )()
                sem_rep = evaluate_semantic_specs(nl_specs, sem_state)
                for sres in sem_rep["results"]:
                    passed_sem_verdicts[sres["status"]] += 1
                    if sres["status"] == "conflict":
                        passed_sem_conflicts.append(
                            {
                                "sample": sid,
                                "source_sha256": h[:12],
                                "models": sorted(
                                    {o["model"] for o in item["origins"]}
                                ),
                                "spec_id": sres["spec_id"],
                                "reason": sres["reason"],
                            }
                        )
            if idx % 90 == 0 or idx == len(passed_map):
                print(
                    f"[stage2-eval] passed_final {idx}/{len(passed_map)}",
                    flush=True,
                )
    finally:
        await pilot.aclose()

    br_valid_keys = {
        (r["sample"], r["source_sha256"])
        for r in failed_rows
        if r["binding_repair_v1"]["valid"]
    }
    cd_valid_keys = {
        (r["sample"], r["source_sha256"])
        for r in failed_rows
        if r["cross_decl_v1"]["valid"]
    }
    preserved_br = sorted(br_valid_keys & cd_valid_keys)
    lost_br = sorted(br_valid_keys - cd_valid_keys)
    net_new_cd = sorted(cd_valid_keys - br_valid_keys)

    op_counts: Counter[str] = Counter()
    rollback_counts: Counter[str] = Counter()
    for r in failed_rows:
        for op in r["cross_decl_v1"]["pre_repair_ops"]:
            name = op.get("operation", "unknown")
            if op.get("accepted"):
                op_counts[name] += 1
            else:
                rollback_counts[f"{name}:{op.get('reason', 'rejected')}"] += 1

    turned_valid_details = [
        {
            "sample": r["sample"],
            "source_sha256": r["source_sha256"][:12],
            "output_sha256": r["cross_decl_v1"]["output_sha256"][:12],
            "prior_binding_repair_valid": r["binding_repair_v1"]["valid"],
            "before_errors": r["c2_recompiled"]["error_count"],
            "accepted_ops": [
                o.get("operation")
                for o in r["cross_decl_v1"]["pre_repair_ops"]
                if o.get("accepted")
            ],
        }
        for r in failed_rows
        if r["cross_decl_v1"]["valid"]
    ]

    summary = {
        "failed_final": {
            "c2_recompiled": _cohort_category_table(failed_rows, "c2_recompiled"),
            "binding_repair_v1": _cohort_category_table(
                failed_rows, "binding_repair_v1"
            ),
            "cross_decl_v1": _cohort_category_table(failed_rows, "cross_decl_v1"),
            "changed_drafts": sum(r["cross_decl_v1"]["changed"] for r in failed_rows),
            "fewer_errors_drafts": sum(
                r["cross_decl_v1"]["error_count"] < r["c2_recompiled"]["error_count"]
                for r in failed_rows
            ),
            "more_errors_drafts": sum(
                r["cross_decl_v1"]["error_count"] > r["c2_recompiled"]["error_count"]
                for r in failed_rows
            ),
            "prior_binding_repair_wins_preserved": len(preserved_br),
            "prior_binding_repair_wins_lost": len(lost_br),
            "net_new_valid_over_binding_repair": len(net_new_cd),
            "net_new_valid_requirements": sorted({k[0] for k in net_new_cd}),
            "total_valid_requirements": sorted({k[0] for k in cd_valid_keys}),
            "pilot_calls_total": sum(
                r["cross_decl_v1"]["pilot_calls"] for r in failed_rows
            ),
            "accepted_ops_by_kind": dict(op_counts.most_common()),
            "rollbacks_by_reason": dict(rollback_counts.most_common()),
            "fidelity_audit_errors": sum(
                bool(r["cross_decl_v1"]["fidelity_audit_error"]) for r in failed_rows
            ),
            "dual_entrypoint_parity": {
                "checked": normal_gen_checked,
                "valid_matches": normal_gen_valid_parity,
                "output_sha_matches": normal_gen_sha_parity,
                "error_count_matches": normal_gen_error_parity,
                "mismatches": normal_gen_mismatches,
            },
            "newly_valid_nl_semantic_audit": {
                "verdicts": dict(newly_valid_sem_verdicts),
                "conflicts": newly_valid_sem_conflicts,
            },
            "turned_valid_details": turned_valid_details,
        },
        "passed_final_regression_control": {
            "checked": passed_checked,
            "valid": passed_valid,
            "changed": passed_changed,
            "regressions": passed_regressions,
            "pilot_calls_total": passed_pilot_calls,
            "fidelity_audit_errors": passed_audit_errors,
            "nl_semantic_audit": {
                "covered_drafts": passed_sem_covered_drafts,
                "covered_requirements": len(passed_sem_covered_reqs),
                "verdicts": dict(passed_sem_verdicts),
                "conflicts": passed_sem_conflicts,
            },
        },
    }

    return {"summary": summary, "failed_final": failed_rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage0", type=Path, default=STAGE0_DEFAULT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = asyncio.run(evaluate(args.stage0))
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
