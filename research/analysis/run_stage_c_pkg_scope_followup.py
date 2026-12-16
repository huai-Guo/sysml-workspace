"""
Step 3.6 — Isolated targeted followup rerun for the 22 model-sample pairs
(14 unique requirements) that early-aborted with `unscoped_diagnostics_present`
in `stage_c_controlled_v2` (H1 3 arms + H2b `no_content_guard` union).

Restores each pair's exact pre-abort retained source and original consumed
requests (`requests_used`), running ONLY within the remaining budget (`4 - used`)
under the upgraded layered multi-granularity package-level authorization planner.

Leaves all original `stage_c_controlled_v2*` directories completely untouched.
"""
from __future__ import annotations

import asyncio
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend" / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.run_stage_c_controls import (
    _load_dev_diag_samples,
)
from research.eval.llm_client import AsyncEvalLLMClient, load_api_config
from research.thesis_agent.agent import (
    resolve_model_temperature,
    run_thesis_agent_sample,
)
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned
from research.thesis_agent.protocol import assert_protocol

BASE_PHASE3 = REPO_ROOT / "research" / "results" / "phase3_thesis_agent"
OUT_DIR = BASE_PHASE3 / "stage_c_pkg_scope_followup"

MODEL_DIRS: dict[str, tuple[Path, str]] = {
    "dashscope/deepseek-v4.1-flash": (BASE_PHASE3 / "stage_c_controlled_v2", "dashscope__deepseek-v4.1-flash"),
    "qwen4-max": (BASE_PHASE3 / "stage_c_controlled_v2_qwen", "qwen4-max"),
    "zhipu/glm-5.4": (BASE_PHASE3 / "stage_c_controlled_v2_glm_v2", "zhipu__glm-5.4"),
    "moonshot/kimi-k3.1-pro": (BASE_PHASE3 / "stage_c_controlled_v2_kimi", "moonshot__kimi-k3.1-pro"),
}
ARM_ORDER: tuple[tuple[str, str], ...] = (
    ("staged_clustered", "h1_staged_diagnostics/staged_clustered"),
    ("staged_unclustered", "h1_staged_diagnostics/staged_unclustered"),
    ("raw_flat", "h1_staged_diagnostics/raw_flat"),
    ("no_content_guard", "h2b_content_guard/no_content_guard"),
)


def _arm_config(arm: str) -> ThesisAgentConfig:
    if arm == "staged_unclustered":
        return ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False, diagnostic_mode="staged_unclustered")
    if arm == "raw_flat":
        return ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False, diagnostic_mode="raw_flat")
    if arm == "no_content_guard":
        return ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False, enable_content_guard=False)
    return ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False, diagnostic_mode="staged_clustered")


def _verified_prior_http_attempts(rec: dict[str, Any]) -> int:
    """Verify prior HTTP attempt count across nested agent_audit, per-round llm records, and budget_events."""
    audit = rec.get("agent_audit") or {}
    nested_total = audit.get("llm_http_attempts_total")
    rounds = rec.get("rounds") or []
    if nested_total is None or not rounds:
        raise ValueError(f"Missing verified nested llm_http_attempts_total or rounds for {rec.get('sample_id')}")
    nested_int = int(nested_total)
    round_attempts = [
        int((rd.get("llm") or {}).get("http_attempts"))
        for rd in rounds
        if (rd.get("llm") or {}).get("http_attempts") is not None
    ]
    if len(round_attempts) != len(rounds):
        raise ValueError(f"Missing per-round llm.http_attempts for {rec.get('sample_id')}")
    if sum(round_attempts) != nested_int:
        raise ValueError(
            f"Budget mismatch for {rec.get('sample_id')}: nested={nested_int} != sum(rounds)={sum(round_attempts)}"
        )
    events = audit.get("budget_events")
    if not isinstance(events, list) or not events:
        raise ValueError(f"Missing or empty budget_events for {rec.get('sample_id')}: cannot perform 3-way verification")
    event_sum = sum(int(e.get("http_attempts", 1)) for e in events if isinstance(e, dict))
    if event_sum != nested_int:
        raise ValueError(
            f"Budget mismatch for {rec.get('sample_id')}: nested={nested_int} != budget_events={event_sum}"
        )
    return nested_int


def _collect_22_targets() -> list[dict[str, Any]]:
    chosen: dict[tuple[str, str], dict[str, Any]] = {}
    for model, (base, slug) in MODEL_DIRS.items():
        for arm, sub in ARM_ORDER:
            p = base / sub / slug / "thesis_agent.jsonl"
            for line in p.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                if (rec.get("agent_audit") or {}).get("stop_reason") != "ambiguous_authorization_scope_retained":
                    continue
                last = (rec["agent_audit"].get("round_audits") or [])[-1]
                fr = (last.get("decision_details") or {}).get("fallback_reason")
                if fr != "unscoped_diagnostics_present":
                    continue
                key = (model, str(rec["sample_id"]))
                if key not in chosen:
                    used = _verified_prior_http_attempts(rec)
                    chosen[key] = {
                        "model": model,
                        "sample_id": str(rec["sample_id"]),
                        "source_arm": arm,
                        "prior_requests_used": used,
                        "remaining_budget": max(0, 4 - used),
                        "retained_source": str((rec.get("rounds") or [])[-1].get("source") or ""),
                    }
    return [chosen[k] for k in sorted(chosen)]


async def main() -> None:
    targets = _collect_22_targets()
    if len(targets) != 22:
        raise ValueError(f"Expected 22 affected pairs, found {len(targets)}")

    samples_by_id = {str(s["sample_id"]): s for s in _load_dev_diag_samples()}
    models = sorted({t["model"] for t in targets})
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    assert_protocol(
        OUT_DIR,
        models=models,
        data=[
            {
                "model": t["model"],
                "sample_id": t["sample_id"],
                "source_arm": t["source_arm"],
                "prior_requests_used": t["prior_requests_used"],
                "retained_source": t["retained_source"],
            }
            for t in targets
        ],
        settings={
            "experiment": "stage_c_pkg_scope_followup_22pairs",
            "split": "split1_dev_diag",
            "d4_enabled": False,
            "controlled_v2": True,
            "max_llm_calls": 4,
            "temperature": {m: resolve_model_temperature(m, None) for m in models},
            "seed": 42,
        },
    )

    out_jsonl = OUT_DIR / "followup_22pairs.jsonl"
    done_map: dict[tuple[str, str], dict[str, Any]] = {}
    if out_jsonl.is_file():
        for line in out_jsonl.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            if obj.get("transport_error") is None and obj.get("api_error") is None:
                done_map[(str(obj["model"]), str(obj["sample_id"]))] = obj

    base_url, api_key = load_api_config()
    client = AsyncEvalLLMClient(base_url=base_url, api_key=api_key, timeout_seconds=900.0, tpm_limit=500000, stream=True)
    validator = PilotSubprocessValidator(tooling_dir=TOOLING, use_daemon=True, timeout_seconds=90)
    await validator.warmup()
    val_lock = asyncio.Lock()
    ckpt_lock = asyncio.Lock()
    sem = asyncio.Semaphore(12)

    try:
        # Build reference semantic models once for the 14 unique requirements
        ref_models: dict[str, dict[str, Any]] = {}
        for sid in sorted({t["sample_id"] for t in targets}):
            ref_src = str((samples_by_id[sid].get("reference") or {}).get("sysml_source") or "")
            async with val_lock:
                res = await compile_pinned(validator, ref_src)
            if not res.valid or res.semantic_model is None:
                raise RuntimeError(f"Reference compile failed for {sid}")
            ref_models[sid] = res.semantic_model

        pending = [t for t in targets if (t["model"], t["sample_id"]) not in done_map]

        async def _run_one(item: dict[str, Any]) -> None:
            m = item["model"]
            sid = item["sample_id"]
            cfg = _arm_config(item["source_arm"])
            async with sem:
                rec = await run_thesis_agent_sample(
                    sample=samples_by_id[sid],
                    ref_model=ref_models[sid],
                    model=m,
                    client=client,
                    validator=validator,
                    val_lock=val_lock,
                    config=cfg,
                    temperature=resolve_model_temperature(m, None),
                    max_tokens=65536,
                    initial_state={
                        "source": item["retained_source"],
                        "extracted_ok": True,
                        "truncated": False,
                        "requests_used": item["prior_requests_used"],
                    },
                )
            rec["followup_meta"] = {
                "source_arm": item["source_arm"],
                "prior_requests_used": item["prior_requests_used"],
                "remaining_budget_before_followup": item["remaining_budget"],
            }
            async with ckpt_lock:
                done_map[(m, sid)] = rec
                ordered = [
                    json.dumps(done_map[(t["model"], t["sample_id"])], ensure_ascii=False)
                    for t in targets
                    if (t["model"], t["sample_id"]) in done_map
                ]
                out_jsonl.write_text("\n".join(ordered) + "\n", encoding="utf-8")

        if pending:
            await asyncio.gather(*(_run_one(t) for t in pending))
    finally:
        await client.aclose()
        await validator.aclose()

    # Summarize results
    rows = [done_map[(t["model"], t["sample_id"])] for t in targets]
    by_model: dict[str, Counter[str]] = {m: Counter() for m in models}
    plan_statuses = Counter()
    stop_reasons = Counter()
    reject_reasons = Counter()
    response_models: dict[str, set[str]] = {m: set() for m in models}
    transport_errs = 0
    total_new_http = 0

    per_case: list[dict[str, Any]] = []
    for rec in rows:
        m = str(rec["model"])
        sid = str(rec["sample_id"])
        meta = rec.get("followup_meta") or {}
        if rec.get("transport_error") is not None:
            transport_errs += 1
        audits = (rec.get("agent_audit") or {}).get("round_audits") or []
        stop = str((rec.get("agent_audit") or {}).get("stop_reason") or "")
        stop_reasons[stop] += 1
        new_http = sum(int(a.get("http_attempts") or 0) for a in audits[1:])
        total_new_http += new_http
        first_plan = ((audits[1].get("route") or {}).get("plan_status") if len(audits) > 1 else None) or "none"
        plan_statuses[first_plan] += 1
        oos_rej = 0
        for a in audits[1:]:
            if not a.get("accepted"):
                rr = str(a.get("decision_reason") or "")
                reject_reasons[rr] += 1
                if any(k in rr for k in ("out_of_scope", "unauthorized", "protected", "protocol", "malformed", "boundary")):
                    oos_rej += 1
        for rnd in (rec.get("rounds") or [])[1:]:
            rm = (rnd.get("llm") or {}).get("response_model")
            if rm:
                response_models[m].add(str(rm))

        by_model[m]["n"] += 1
        by_model[m]["recovered_valid"] += int(bool(rec.get("valid")))
        by_model[m]["oos_or_proto_rejects"] += oos_rej
        by_model[m]["new_http"] += new_http

        per_case.append(
            {
                "model": m,
                "sample_id": sid,
                "source_arm": meta.get("source_arm"),
                "prior_used": meta.get("prior_requests_used"),
                "rem_budget": meta.get("remaining_budget_before_followup"),
                "new_http_used": new_http,
                "first_plan_status": first_plan,
                "recovered_valid": bool(rec.get("valid")),
                "stop_reason": stop,
                "oos_or_proto_rejects": oos_rej,
            }
        )

    total_rec = sum(c["recovered_valid"] for c in by_model.values())
    report = {
        "experiment": "stage_c_pkg_scope_followup_22pairs",
        "note": "Developmental validation on the 22 pre-fix early-abort pairs; original stage_c_controlled_v2 untouched.",
        "total_pairs": len(rows),
        "unique_requirements": len({r["sample_id"] for r in rows}),
        "recovered_valid": total_rec,
        "recovery_rate": round(total_rec / max(1, len(rows)), 4),
        "transport_errors": transport_errs,
        "total_new_http_calls": total_new_http,
        "first_step_plan_statuses": dict(plan_statuses),
        "stop_reasons": dict(stop_reasons),
        "rejected_step_reasons": dict(reject_reasons),
        "response_models": {m: sorted(v) for m, v in response_models.items()},
        "by_model": {m: dict(c) for m, c in by_model.items()},
        "per_case": per_case,
    }
    (OUT_DIR / "PKG_SCOPE_FOLLOWUP_REPORT.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    md = [
        "# Step 3.6 — Layered Package-Level Scope Followup (22 Affected Pairs, 14 Requirements)",
        "",
        f"- **Cohort**: `{len(rows)}` unique `(model, sample_id)` pairs (`14` unique requirements) that early-aborted under `unscoped_diagnostics_present` in `stage_c_controlled_v2`",
        f"- **Recovered Valid within Original Remaining Budget**: **{total_rec}/{len(rows)} ({total_rec/len(rows)*100:.1f}%)** | **Transport Errors**: `{transport_errs}` | **New HTTP Calls**: `{total_new_http}`",
        f"- **First-Step Authorization Plans**: `{dict(plan_statuses)}`",
        f"- **Stop Reasons**: `{dict(stop_reasons)}`",
        f"- **Rejected Step Reasons**: `{dict(reject_reasons)}`",
        "",
        "| Model | Pairs | Recovered Valid | New HTTP | OOS/Proto Rejects | Response Models |",
        "| :--- | :---: | :---: | :---: | :---: | :--- |",
    ]
    for m in models:
        c = by_model[m]
        md.append(
            f"| `{m}` | {c['n']} | **{c['recovered_valid']}/{c['n']} ({c['recovered_valid']/max(1, c['n'])*100:.1f}%)** "
            f"| {c['new_http']} | {c['oos_or_proto_rejects']} | `{', '.join(sorted(response_models[m]))}` |"
        )
    md.extend(
        [
            "",
            "| Model | Sample | Arm | Prior/Rem | Plan Status | New HTTP | Recovered | Stop Reason |",
            "| :--- | :--- | :--- | :---: | :--- | :---: | :---: | :--- |",
        ]
    )
    for row in per_case:
        md.append(
            f"| `{row['model']}` | `{row['sample_id']}` | `{row['source_arm']}` | "
            f"{row['prior_used']}/{row['rem_budget']} | `{row['first_plan_status']}` | "
            f"{row['new_http_used']} | **{'PASS' if row['recovered_valid'] else 'FAIL'}** | `{row['stop_reason']}` |"
        )
    (OUT_DIR / "PKG_SCOPE_FOLLOWUP_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    asyncio.run(main())
