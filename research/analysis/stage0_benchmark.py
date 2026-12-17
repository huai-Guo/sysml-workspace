"""Stage 0 fixed Pilot 0.63.1 benchmark and passing-draft regression ledger.

Recompiles all unique failed final drafts and all unique historical passing final
drafts from controlled_v2, reconciles historical vs recompiled diagnostics, and
evaluates the pinned fb3fa48 binding_repair_v1 baseline with zero LLM calls.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import tarfile
from collections import Counter
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.replay_fidelity import verify
from research.analysis.review_joint_bank import requirements
from research.analysis.review_joint_candidates import (
    ARCHIVE as CONTROL_ARCHIVE,
)
from research.analysis.review_joint_candidates import (
    EXPECTED as CONTROL_HASH,
)
from research.analysis.validate_binding_routes import retained_input
from research.thesis_agent.agent import run_thesis_agent_sample
from research.thesis_agent.binding_repair import CODE as OVERRIDE_CODE
from research.thesis_agent.binding_repair import CONNECTOR as CONNECTOR_CODE
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.fidelity import observe
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned

FLOW_SUBSET_CODE = "validateFlowEndSubsetting"
LINKING_CODE = "org.eclipse.xtext.diagnostics.Diagnostic.Linking"
SYNTAX_CODE = "org.eclipse.xtext.diagnostics.Diagnostic.Syntax"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _diag_dict(d: Any) -> dict[str, Any]:
    if isinstance(d, dict):
        return {
            "severity": d.get("severity"),
            "kind": d.get("kind"),
            "code": d.get("code"),
            "line": d.get("line"),
            "column": d.get("column"),
            "offset": d.get("offset"),
            "length": d.get("length"),
            "message": d.get("message", ""),
        }
    return {
        "severity": d.severity,
        "kind": d.kind,
        "code": d.code,
        "line": d.line,
        "column": d.column,
        "offset": d.offset,
        "length": d.length,
        "message": d.message,
    }


def _error_signature(diags: list[dict[str, Any]]) -> Counter[tuple[Any, ...]]:
    return Counter(
        (d.get("kind"), d.get("code"), d.get("line"), d.get("message"))
        for d in diags
        if d.get("severity") == "error"
    )


def classify_error_categories(errors: list[dict[str, Any]]) -> dict[str, int]:
    """Count errors per primary plan category (categories may overlap)."""
    counts = {
        "reference_resolution": 0,
        "syntax": 0,
        "connector_related_features": 0,
        "flow_end_subsetting": 0,
        "feature_value_overriding": 0,
        "other": 0,
    }
    for d in errors:
        matched = False
        msg_lower = (d.get("message") or "").lower()
        code = d.get("code")
        if "resolve reference" in msg_lower:
            counts["reference_resolution"] += 1
            matched = True
        if d.get("kind") == "syntax":
            counts["syntax"] += 1
            matched = True
        if code == CONNECTOR_CODE:
            counts["connector_related_features"] += 1
            matched = True
        if code == FLOW_SUBSET_CODE:
            counts["flow_end_subsetting"] += 1
            matched = True
        if code == OVERRIDE_CODE:
            counts["feature_value_overriding"] += 1
            matched = True
        if not matched:
            counts["other"] += 1
    return counts


def error_stratum(error_count: int) -> str:
    if error_count == 0:
        return "0_valid"
    if error_count == 1:
        return "1"
    if error_count <= 5:
        return "2_to_5"
    return "6_plus"


def extract_cohorts() -> tuple[dict[tuple[str, str], dict[str, Any]], dict[tuple[str, str], dict[str, Any]], dict[str, int]]:
    """Extract all unique failed and passed final drafts with full provenance."""
    verify(CONTROL_ARCHIVE, CONTROL_HASH)
    failed: dict[tuple[str, str], dict[str, Any]] = {}
    passed: dict[tuple[str, str], dict[str, Any]] = {}
    anomalies: Counter[str] = Counter()

    with tarfile.open(CONTROL_ARCHIVE, "r|xz") as tar:
        for member in tar:
            if not member.name.endswith("/thesis_agent.jsonl"):
                continue
            arm = member.name.split("/")[2]
            for raw_line in tar.extractfile(member):
                record = json.loads(raw_line)
                sid = record["sample_id"]
                meta_issues: list[str] = []
                if not record.get("rounds"):
                    anomalies["missing_rounds"] += 1
                    continue
                audit = record.get("agent_audit") or {}
                round_audits = audit.get("round_audits") or []
                if not round_audits:
                    anomalies["missing_round_audits"] += 1
                    continue
                if record.get("transport_error") or record.get("api_error"):
                    meta_issues.append("transport_or_api_error")
                    anomalies["transport_or_api_error"] += 1
                try:
                    end_row, complete = retained_input(record)
                except (KeyError, StopIteration, TypeError, ValueError) as exc:
                    anomalies[f"retained_input_error:{type(exc).__name__}"] += 1
                    continue
                retained_audit = next(
                    a for a in reversed(round_audits) if a["accepted"]
                )
                if "candidate_truncated" not in retained_audit:
                    meta_issues.append("missing_candidate_truncated")
                    anomalies["missing_candidate_truncated"] += 1
                if not complete:
                    meta_issues.append("truncated_or_unextracted")
                    anomalies["truncated_or_unextracted"] += 1

                source = end_row["source"]
                src_hash = sha256_text(source)
                key = (sid, src_hash)
                hist_diags = [_diag_dict(d) for d in (end_row.get("diagnostics") or [])]
                hist_sig = _error_signature(hist_diags)
                bucket = passed if record["valid"] else failed

                origin = {
                    "model": record["model"],
                    "arm": arm,
                    "accepted_round": end_row["round"],
                    "final_round": record["rounds"][-1]["round"],
                    "historical_valid": bool(record["valid"]),
                    "extracted_ok": bool(retained_audit.get("candidate_extracted_ok")),
                    "truncated": bool(
                        retained_audit.get(
                            "candidate_truncated",
                            (end_row.get("llm") or {}).get("truncated", False),
                        )
                    ),
                    "metadata_issues": meta_issues,
                }
                if key not in bucket:
                    bucket[key] = {
                        "sample": sid,
                        "source_sha256": src_hash,
                        "source": source,
                        "historical_valid": bool(record["valid"]),
                        "complete": complete,
                        "historical_diagnostics": hist_diags,
                        "historical_sig": hist_sig,
                        "historical_diag_conflict": False,
                        "origins": [origin],
                    }
                else:
                    if bucket[key]["historical_sig"] != hist_sig:
                        bucket[key]["historical_diag_conflict"] = True
                        anomalies["historical_diag_conflict"] += 1
                    bucket[key]["complete"] = bucket[key]["complete"] and complete
                    bucket[key]["origins"].append(origin)

    return failed, passed, dict(anomalies)


def _summarize_diagnostics(valid: bool, diags: list[dict[str, Any]]) -> dict[str, Any]:
    errors = [d for d in diags if d.get("severity") == "error"]
    cats = classify_error_categories(errors)
    codes = Counter(
        d.get("code") or ("SYNTAX" if d.get("kind") == "syntax" else "NO_CODE")
        for d in errors
    )
    validator_exception = any(
        "validator failed" in (d.get("message") or "").lower() for d in errors
    )
    return {
        "valid": valid,
        "error_count": len(errors),
        "stratum": error_stratum(len(errors)),
        "syntax_errors": cats["syntax"],
        "semantic_errors": len(errors) - cats["syntax"],
        "categories": cats,
        "codes": dict(codes),
        "validator_exception": validator_exception,
    }


def _reconcile(
    historical_valid: bool,
    hist_diags: list[dict[str, Any]],
    recomp_valid: bool,
    recomp_diags: list[dict[str, Any]],
    *,
    complete: bool,
    has_meta_issues: bool,
) -> dict[str, Any]:
    hist_errs = [d for d in hist_diags if d.get("severity") == "error"]
    recomp_errs = [d for d in recomp_diags if d.get("severity") == "error"]
    hist_sig = _error_signature(hist_diags)
    recomp_sig = _error_signature(recomp_diags)
    validator_exception = any(
        "validator failed" in (d.get("message") or "").lower() for d in recomp_errs
    )
    validity_flip = historical_valid != recomp_valid
    error_count_drift = len(hist_errs) != len(recomp_errs)
    signature_drift = hist_sig != recomp_sig
    if validator_exception:
        status = "validator_exception"
    elif validity_flip:
        status = "validity_flip"
    elif error_count_drift:
        status = "error_count_drift"
    elif signature_drift:
        status = "diagnostic_signature_drift"
    else:
        status = "exact_match"
    return {
        "status": status,
        "validity_flip": validity_flip,
        "error_count_drift": error_count_drift,
        "signature_drift": signature_drift,
        "validator_exception": validator_exception,
        "truncated_or_unextracted": not complete,
        "has_metadata_issues": has_meta_issues,
        "historical_error_count": len(hist_errs),
        "recompiled_error_count": len(recomp_errs),
    }


def _cohort_category_table(rows: list[dict[str, Any]], field: str) -> dict[str, Any]:
    cat_names = (
        "reference_resolution",
        "syntax",
        "connector_related_features",
        "flow_end_subsetting",
        "feature_value_overriding",
        "other",
    )
    table = {}
    failing = [r for r in rows if not r[field]["valid"]]
    for cat in cat_names:
        matched = [r for r in failing if r[field]["categories"][cat] > 0]
        only_this = [
            r
            for r in matched
            if r[field]["categories"][cat] == r[field]["error_count"]
        ]
        table[cat] = {
            "drafts": len(matched),
            "requirements": len({r["sample"] for r in matched}),
            "errors": sum(r[field]["categories"][cat] for r in matched),
            "only_this_category_drafts": len(only_this),
        }
    strata = Counter(r[field]["stratum"] for r in rows)
    syntax_blocked = [r for r in failing if r[field]["syntax_errors"] > 0]
    syntax_with_secondary = [
        r for r in syntax_blocked if r[field]["semantic_errors"] > 0
    ]
    syntax_clean_ref = [
        r
        for r in failing
        if r[field]["syntax_errors"] == 0
        and r[field]["categories"]["reference_resolution"] > 0
    ]
    syntax_clean_non_ref = [
        r
        for r in failing
        if r[field]["syntax_errors"] == 0
        and r[field]["categories"]["reference_resolution"] == 0
    ]
    return {
        "total_drafts": len(rows),
        "total_requirements": len({r["sample"] for r in rows}),
        "valid_drafts": sum(r[field]["valid"] for r in rows),
        "valid_requirements": len({r["sample"] for r in rows if r[field]["valid"]}),
        "failing_drafts": len(failing),
        "failing_requirements": len({r["sample"] for r in failing}),
        "total_errors": sum(r[field]["error_count"] for r in rows),
        "strata": dict(strata),
        "categories": table,
        "subcohorts": {
            "syntax_blocked_drafts": len(syntax_blocked),
            "syntax_blocked_requirements": len({r["sample"] for r in syntax_blocked}),
            "syntax_with_secondary_drafts": len(syntax_with_secondary),
            "syntax_clean_reference_drafts": len(syntax_clean_ref),
            "syntax_clean_reference_requirements": len(
                {r["sample"] for r in syntax_clean_ref}
            ),
            "syntax_clean_non_reference_drafts": len(syntax_clean_non_ref),
            "syntax_clean_non_reference_requirements": len(
                {r["sample"] for r in syntax_clean_non_ref}
            ),
        },
    }


async def run_benchmark() -> dict[str, Any]:
    failed_map, passed_map, anomalies = extract_cohorts()
    prompts = requirements()
    lock = asyncio.Lock()
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    cfg_binding = replace(
        ThesisAgentConfig.from_ablation("controlled_v2_unclustered"),
        enable_binding_repair=True,
        enable_semantic_polish=False,
    )

    failed_rows: list[dict[str, Any]] = []
    passed_rows: list[dict[str, Any]] = []

    try:
        # 1. Recompile all 174 failed final drafts + evaluate pinned binding_repair_v1
        for idx, ((sid, h), item) in enumerate(sorted(failed_map.items()), 1):
            source = item["source"]
            recomp = await compile_pinned(pilot, source)
            recomp_diags = [_diag_dict(d) for d in recomp.diagnostics]
            has_meta = any(o["metadata_issues"] for o in item["origins"])
            reconcile = _reconcile(
                item["historical_valid"],
                item["historical_diagnostics"],
                recomp.valid,
                recomp_diags,
                complete=item["complete"],
                has_meta_issues=has_meta,
            )

            # Evaluate binding_repair_v1 (zero LLM calls, identical to terminal replay)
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
                    "requests_used": cfg_binding.max_llm_calls,
                },
                config=cfg_binding,
            )
            br_round = rec["rounds"][0]
            br_audit = rec["agent_audit"]["round_audits"][0]
            br_diags = [_diag_dict(d) for d in br_round["diagnostics"]]
            br_src = br_round["source"]

            # Shadow_v2 health check on recompiled state
            state_ns = SimpleNamespace(
                source=source,
                valid=recomp.valid,
                extracted_ok=item["complete"],
                truncated=not item["complete"],
                semantic_model=recomp.semantic_model,
                partial_model=recomp.partial_model,
            )
            frame = observe(prompts[sid], state_ns)
            limits = frame.limits if frame else None

            failed_rows.append(
                {
                    "sample": sid,
                    "source_sha256": h,
                    "complete": item["complete"],
                    "historical_diag_conflict": item["historical_diag_conflict"],
                    "origins": item["origins"],
                    "historical": _summarize_diagnostics(
                        item["historical_valid"], item["historical_diagnostics"]
                    ),
                    "recompiled": _summarize_diagnostics(recomp.valid, recomp_diags),
                    "reconciliation": reconcile,
                    "binding_repair_v1": {
                        **_summarize_diagnostics(br_round["valid"], br_diags),
                        "changed": sha256_text(br_src) != h,
                        "output_sha256": sha256_text(br_src),
                        "pilot_calls": rec["agent_audit"]["pilot_calls_used"],
                        "trials": br_audit.get("pre_repair_ops", []),
                        "fidelity_audit_error": br_audit.get("fidelity", {}).get(
                            "audit_error"
                        ),
                    },
                    "shadow_v2_baseline": {
                        "stage": frame.stage if frame else None,
                        "limit_total": len(limits) if limits is not None else None,
                        "limit_resolved": sum("unknown" not in x for x in limits)
                        if limits is not None
                        else None,
                        "limit_unresolved": sum("unknown" in x for x in limits)
                        if limits is not None
                        else None,
                    },
                }
            )
            if idx % 30 == 0 or idx == len(failed_map):
                print(
                    f"[stage0] failed_final {idx}/{len(failed_map)}", flush=True
                )

        # 2. Recompile all 354 historical passing final drafts as regression control
        for idx, ((sid, h), item) in enumerate(sorted(passed_map.items()), 1):
            source = item["source"]
            recomp = await compile_pinned(pilot, source)
            recomp_diags = [_diag_dict(d) for d in recomp.diagnostics]
            has_meta = any(o["metadata_issues"] for o in item["origins"])
            reconcile = _reconcile(
                item["historical_valid"],
                item["historical_diagnostics"],
                recomp.valid,
                recomp_diags,
                complete=item["complete"],
                has_meta_issues=has_meta,
            )

            # Confirm binding_repair_v1 leaves passing drafts untouched and valid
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
                    "requests_used": cfg_binding.max_llm_calls,
                },
                config=cfg_binding,
            )
            br_round = rec["rounds"][0]
            br_audit = rec["agent_audit"]["round_audits"][0]
            br_src = br_round["source"]

            passed_rows.append(
                {
                    "sample": sid,
                    "source_sha256": h,
                    "complete": item["complete"],
                    "historical_diag_conflict": item["historical_diag_conflict"],
                    "origins": item["origins"],
                    "historical": _summarize_diagnostics(
                        item["historical_valid"], item["historical_diagnostics"]
                    ),
                    "recompiled": _summarize_diagnostics(recomp.valid, recomp_diags),
                    "reconciliation": reconcile,
                    "binding_repair_v1": {
                        "valid": bool(br_round["valid"]),
                        "changed": sha256_text(br_src) != h,
                        "output_sha256": sha256_text(br_src),
                        "pilot_calls": rec["agent_audit"]["pilot_calls_used"],
                        "trials": br_audit.get("pre_repair_ops", []),
                        "fidelity_audit_error": br_audit.get("fidelity", {}).get(
                            "audit_error"
                        ),
                    },
                }
            )
            if idx % 60 == 0 or idx == len(passed_map):
                print(
                    f"[stage0] passed_final {idx}/{len(passed_map)}", flush=True
                )
    finally:
        await pilot.aclose()

    def _reconcile_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "total": len(rows),
            "by_status": dict(Counter(r["reconciliation"]["status"] for r in rows)),
            "validity_flips": [
                {
                    "sample": r["sample"],
                    "source_sha256": r["source_sha256"][:12],
                    "historical_valid": r["historical"]["valid"],
                    "recompiled_valid": r["recompiled"]["valid"],
                    "historical_errors": r["historical"]["error_count"],
                    "recompiled_errors": r["recompiled"]["error_count"],
                }
                for r in rows
                if r["reconciliation"]["validity_flip"]
            ],
            "truncated_or_unextracted": sum(
                r["reconciliation"]["truncated_or_unextracted"] for r in rows
            ),
            "validator_exceptions": sum(
                r["reconciliation"]["validator_exception"] for r in rows
            ),
            "missing_or_flagged_metadata": sum(
                r["reconciliation"]["has_metadata_issues"] for r in rows
            ),
            "historical_diag_conflicts": sum(
                r["historical_diag_conflict"] for r in rows
            ),
        }

    br_turned_valid = [
        {
            "sample": r["sample"],
            "source_sha256": r["source_sha256"],
            "output_sha256": r["binding_repair_v1"]["output_sha256"],
            "origins": r["origins"],
            "before_errors": r["recompiled"]["error_count"],
        }
        for r in failed_rows
        if not r["recompiled"]["valid"] and r["binding_repair_v1"]["valid"]
    ]

    return {
        "archive": CONTROL_HASH,
        "pilot_version": "0.63.1",
        "extraction_anomalies": anomalies,
        "summary": {
            "failed_final": {
                "reconciliation": _reconcile_summary(failed_rows),
                "historical": _cohort_category_table(failed_rows, "historical"),
                "recompiled": _cohort_category_table(failed_rows, "recompiled"),
                "binding_repair_v1": _cohort_category_table(
                    failed_rows, "binding_repair_v1"
                ),
                "binding_repair_v1_turned_valid": br_turned_valid,
                "fidelity_audit_errors": sum(
                    bool(r["binding_repair_v1"]["fidelity_audit_error"])
                    for r in failed_rows
                ),
            },
            "passed_final_regression_control": {
                "reconciliation": _reconcile_summary(passed_rows),
                "total_drafts": len(passed_rows),
                "total_requirements": len({r["sample"] for r in passed_rows}),
                "recompiled_valid": sum(r["recompiled"]["valid"] for r in passed_rows),
                "binding_repair_v1_valid": sum(
                    r["binding_repair_v1"]["valid"] for r in passed_rows
                ),
                "binding_repair_v1_changed": sum(
                    r["binding_repair_v1"]["changed"] for r in passed_rows
                ),
                "binding_repair_v1_regressions": sum(
                    r["recompiled"]["valid"] and not r["binding_repair_v1"]["valid"]
                    for r in passed_rows
                ),
                "fidelity_audit_errors": sum(
                    bool(r["binding_repair_v1"]["fidelity_audit_error"])
                    for r in passed_rows
                ),
            },
        },
        "failed_final": failed_rows,
        "passed_final": passed_rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = asyncio.run(run_benchmark())
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
