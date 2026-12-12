"""
H3 Mechanism Control (`D4` ON vs OFF from identical frozen first-valid states)
on `split1_dev_diag` using upgraded M6 v2 (`static_auditor.py`).

Cohort:
  All compiled-valid baseline outputs on `split1_dev_diag` where:
    1. M6 v2 flags >= 1 high-confidence `missing` semantic obligation; AND
    2. `remaining_budget = 4 - verified_http_attempts >= 1` (strictly respects `RequestBudget(4)`).

Protocol (single-variable isolation):
  - Start from the EXACT SAME frozen `first_valid_source` and `requests_used = verified_http_attempts`.
  - Control (`d4_off`): `ThesisAgentConfig(enable_semantic_polish=False)` (0 additional requests).
  - Treatment (`d4_on`): `ThesisAgentConfig(enable_semantic_polish=True)` (1 Path D request + strict S2 gate).
  - Exports:
      * `H3_SEMANTIC_POLISH_REPORT.json` & `H3_SEMANTIC_POLISH_REPORT.md`
      * Randomized, anonymized pairwise blind packets (`blind_before_vs_after/H3_PAIR_XXX.md` +
        `H3_BLIND_KEY.json`) for every S2-accepted completion so external cross-vendor judges can
        independently verify semantic improvement without knowing Before vs After order.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend" / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.run_kimi_semantic_prescreen_323 import (
    _number_source_lines,
    BASELINE_DIR,
)
from research.eval.llm_client import AsyncEvalLLMClient, load_api_config
from research.thesis_agent.agent import (
    resolve_model_temperature,
    run_thesis_agent_sample,
)
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned

DEV_DIAG_PATH = REPO_ROOT / "research" / "data" / "processed" / "split1_dev_diag.jsonl"
M6_AUDIT_PATH = REPO_ROOT / "research" / "results" / "rq1_open_coding" / "M6_OFFLINE_AUDIT_323.json"
HISTORICAL_OUT_DIR = REPO_ROOT / "research" / "results" / "phase3_thesis_agent" / "h3_semantic_polish"

DEFAULT_OUT_DIR = HISTORICAL_OUT_DIR.with_name("h3_controlled_v2")

PAIRWISE_BLIND_SYSTEM_PROMPT = """STRICT CLOSED-BOOK CONSTRAINT: Do NOT use web search, browsing, or any external tools/references. Audit strictly and exclusively from the written specification and two candidate OMG SysML v2 models provided below.

You are a rigorous OMG SysML v2 semantic specification auditor conducting a strictly blind pairwise comparison.
You will receive ONLY:
1. A written engineering specification.
2. Two compiled-valid candidate OMG SysML v2 models: **Model A** and **Model B** (their order is randomized; you do NOT know which is before or after revision).

Evaluate both models against the written specification across Elements, Relations, and Constraints (accepting legitimate equivalent SysML v2 encodings). Determine:
1. Which model has higher semantic fidelity to the written specification (`"A"`, `"B"`, or `"tie"`).
2. What concrete semantic defects were fixed or introduced between Model A and Model B (citing line numbers `Lxxx-Lyyy` from Model A and Model B).
3. Whether the winner preserved all previously satisfied requirements without regressions.

Return ONLY a single valid JSON object inside ```json ... ``` with this exact schema:
```json
{
  "winner": "A" | "B" | "tie",
  "confidence": "high" | "medium" | "low",
  "model_a_verdict": "clean" | "minor_issues" | "major_defects" | "needs_review",
  "model_b_verdict": "clean" | "minor_issues" | "major_defects" | "needs_review",
  "winner_fixed_real_defect": true | false,
  "winner_introduced_regression": true | false,
  "key_differences": [
    {
      "aspect": "short_snake_case_tag",
      "model_a_evidence": "Lxxx-Lyyy evidence in Model A",
      "model_b_evidence": "Lxxx-Lyyy evidence in Model B",
      "better_model": "A" | "B" | "tie",
      "explanation": "concise technical explanation"
    }
  ],
  "overall_judgment": "1-3 sentence blind comparison verdict"
}
```"""


def _load_h3_cohort(exclusions=None) -> list[dict[str, Any]]:
    dev_samples = {
        str(row["sample_id"]): row
        for row in (
            json.loads(ln)
            for ln in DEV_DIAG_PATH.read_text(encoding="utf-8").splitlines()
            if ln.strip()
        )
    }
    from research.analysis.check_baseline_inputs import check
    from research.thesis_agent.protocol import first_valid_usage
    if not check()["ready"]:
        raise ValueError("Historical baseline inputs not verified")
    if exclusions is None:
        exclusions = []
    records = {}
    for path in sorted(BASELINE_DIR.glob("*/vanilla_gcr.jsonl")):
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec["valid"]:
                key = (rec["model"], rec["sample_id"])
                if key in records:
                    raise ValueError("Duplicate valid baseline")
                records[key] = rec
    audit = json.loads(M6_AUDIT_PATH.read_text(encoding="utf-8"))["per_output"]
    if len(records) != len(audit) or set(records) != {(r["model"], r["sample_id"]) for r in audit}:
        raise ValueError("M6 cohort differs from verified baseline")
    cohort = []
    for row in audit:
        model, sid = row["model"], row["sample_id"]
        key = f"{model}::{sid}"
        src, rnd, used = first_valid_usage(records[model, sid])
        reason = None
        if not row["triggered"]:
            reason = "not_triggered"
        elif row["valid_round"] != rnd:
            reason = "different_audit_round"
        elif used is None:
            reason = "unknown_http_attempts"
        elif used >= 4:
            reason = "budget_exhausted" if used == 4 else "over_budget"
        if reason:
            exclusions.append(dict(item_key=key, reason=reason, requests_used=used))
            continue
        cohort.append(dict(item_key=key, model=model, sample_id=sid, sample=dev_samples[sid],
                           first_valid_round=rnd, requests_used=used, remaining_budget=4-used,
                           first_valid_source=src,
                           m6_missing_codes=sorted({f["code"] for f in row.get("findings", [])})))
    cohort.sort(key=lambda x: (x["model"], x["sample_id"]))
    return cohort


def _load_ckpt(path: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    if not path.is_file():
        return out
    for ln in path.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        rec = json.loads(ln)
        if rec.get("transport_error") is None:
            out[str(rec["item_key"])] = rec
    return out


def _save_ckpt(path: Path, recs_by_key: dict[str, dict[str, Any]], ordered_keys: list[str]) -> None:
    lines = [
        json.dumps(recs_by_key[k], ensure_ascii=False)
        for k in ordered_keys
        if k in recs_by_key
    ]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


async def _build_ref_models(
    cohort: list[dict[str, Any]],
    validator: PilotSubprocessValidator,
    val_lock: asyncio.Lock,
) -> dict[str, dict[str, Any]]:
    ref_models: dict[str, dict[str, Any]] = {}
    for entry in cohort:
        sid = entry["sample_id"]
        if sid in ref_models:
            continue
        ref_obj = entry["sample"].get("reference") or {}
        if isinstance(ref_obj.get("semantic_model"), dict):
            ref_models[sid] = ref_obj["semantic_model"]
            continue
        ref_src = str(ref_obj.get("sysml_source") or "")
        async with val_lock:
            res = await compile_pinned(validator, ref_src)
        if not res.valid or res.semantic_model is None:
            raise RuntimeError(f"Reference compile failed for {sid}")
        ref_models[sid] = res.semantic_model
    return ref_models


def _extract_polish_audit(rec: dict[str, Any]) -> dict[str, Any]:
    audits = rec.get("agent_audit", {}).get("round_audits") or []
    for ra in audits:
        route = ra.get("route") or {}
        if route.get("route") == "path_d_semantic_polish":
            return ra
    return {}


def _generate_reports_and_blind_packets(
    cohort: list[dict[str, Any]],
    off_map: dict[str, dict[str, Any]],
    on_map: dict[str, dict[str, Any]],
    out_dir: Path,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    decision_counts: Counter[str] = Counter()
    by_model: dict[str, dict[str, int]] = defaultdict(
        lambda: {"n": 0, "accepted": 0, "valid_after": 0, "cand_valid": 0, "regressed_covered": 0}
    )
    by_code: dict[str, dict[str, int]] = defaultdict(lambda: {"targeted": 0, "newly_covered": 0, "accepted_cases": 0})

    accepted_pairs: list[dict[str, Any]] = []

    for entry in cohort:
        ikey = entry["item_key"]
        r_off = off_map[ikey]
        r_on = on_map[ikey]
        pa = _extract_polish_audit(r_on)
        accepted = bool(pa.get("accepted"))
        reason = str(pa.get("decision_reason") or "not_attempted")
        details = pa.get("decision_details") or {}
        decision_counts[reason] += 1

        before_valid = bool(r_off.get("valid"))
        after_valid = bool(r_on.get("valid"))
        cand_valid = bool(pa.get("candidate_valid"))
        before_topo = r_on.get("first_valid_topology") or r_off.get("topology") or {}
        after_topo = r_on.get("topology") or {}

        before_ef1 = float(before_topo.get("entity_f1") or 0.0)
        after_ef1 = float(after_topo.get("entity_f1") or 0.0)
        before_rf1 = float(before_topo.get("relation_f1") or 0.0)
        after_rf1 = float(after_topo.get("relation_f1") or 0.0)

        newly_cov = list(details.get("newly_covered_obligations") or [])
        still_miss = list(details.get("still_missing_obligations") or [])
        turned_unv = list(details.get("turned_unverifiable_obligations") or [])
        regressed = list(details.get("regressed_covered_obligations") or [])

        mstat = by_model[entry["model"]]
        mstat["n"] += 1
        mstat["accepted"] += int(accepted)
        mstat["valid_after"] += int(after_valid)
        mstat["cand_valid"] += int(cand_valid)
        mstat["regressed_covered"] += int(bool(regressed))

        for code in entry["m6_missing_codes"]:
            by_code[code]["targeted"] += 1
            if accepted:
                by_code[code]["accepted_cases"] += 1

        before_obs = (r_off.get("agent_audit", {}).get("round_audits") or [{}])[0].get("obligations") or []
        before_src = str(entry["first_valid_source"])
        if accepted and isinstance(pa.get("candidate_source"), str) and pa["candidate_source"].strip():
            final_src = str(pa["candidate_source"])
        else:
            final_src = before_src
        llm_calls = int(r_on.get("agent_audit", {}).get("llm_http_attempts_total") or 0)
        out_tokens = int(r_on.get("total_output_tokens") or 0)
        latency_ms = float(r_on.get("total_latency_ms") or 0.0)

        row_info = {
            "item_key": ikey,
            "model": entry["model"],
            "sample_id": entry["sample_id"],
            "first_valid_round": entry["first_valid_round"],
            "remaining_budget": entry["remaining_budget"],
            "total_http_requests_d4_on": llm_calls,
            "m6_missing_codes": entry["m6_missing_codes"],
            "before_valid": before_valid,
            "after_valid": after_valid,
            "candidate_valid": cand_valid,
            "s2_accepted": accepted,
            "decision_reason": reason,
            "newly_covered_obligations": newly_cov,
            "still_missing_obligations": still_miss,
            "turned_unverifiable_obligations": turned_unv,
            "regressed_covered_obligations": regressed,
            "before_entity_f1": round(before_ef1, 4),
            "after_entity_f1": round(after_ef1, 4),
            "delta_entity_f1": round(after_ef1 - before_ef1, 4),
            "before_relation_f1": round(before_rf1, 4),
            "after_relation_f1": round(after_rf1, 4),
            "delta_relation_f1": round(after_rf1 - before_rf1, 4),
            "polish_output_tokens": out_tokens,
            "polish_latency_ms": round(float(latency_ms or 0.0), 1),
            "transport_error": r_on.get("transport_error"),
            "source_changed": before_src.strip() != final_src.strip(),
            "before_obligations_count": len(before_obs),
        }
        rows.append(row_info)

        if accepted and before_src.strip() != final_src.strip():
            accepted_pairs.append(
                {
                    "item_key": ikey,
                    "model": entry["model"],
                    "sample_id": entry["sample_id"],
                    "requirement_prompt": str(entry["sample"]["input"]["requirement_prompt"]),
                    "before_source": before_src,
                    "after_source": final_src,
                    "m6_missing_codes": entry["m6_missing_codes"],
                    "newly_covered_obligations": newly_cov,
                    "delta_entity_f1": round(after_ef1 - before_ef1, 4),
                    "delta_relation_f1": round(after_rf1 - before_rf1, 4),
                }
            )

    n = len(rows)
    acc_n = sum(1 for r in rows if r["s2_accepted"])
    cand_valid_n = sum(1 for r in rows if r["candidate_valid"])
    after_valid_n = sum(1 for r in rows if r["after_valid"])
    transport_err_n = sum(1 for r in rows if r["transport_error"] is not None)
    mean_d_ef1_all = round(sum(r["delta_entity_f1"] for r in rows) / n, 4) if n else 0.0
    mean_d_rf1_all = round(sum(r["delta_relation_f1"] for r in rows) / n, 4) if n else 0.0
    acc_rows = [r for r in rows if r["s2_accepted"]]
    mean_d_ef1_acc = round(sum(r["delta_entity_f1"] for r in acc_rows) / len(acc_rows), 4) if acc_rows else 0.0
    mean_d_rf1_acc = round(sum(r["delta_relation_f1"] for r in acc_rows) / len(acc_rows), 4) if acc_rows else 0.0

    # Export randomized anonymized Before-vs-After blind packets for external judges
    blind_dir = out_dir / "blind_before_vs_after"
    blind_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)
    blind_key: list[dict[str, Any]] = []
    for idx, pair in enumerate(accepted_pairs, start=1):
        pid = f"H3_PAIR_{idx:03d}"
        flip = rng.choice([True, False])
        model_a_src = pair["after_source"] if flip else pair["before_source"]
        model_b_src = pair["before_source"] if flip else pair["after_source"]
        after_is = "A" if flip else "B"
        blind_key.append(
            {
                "pair_id": pid,
                "item_key": pair["item_key"],
                "generator_model": pair["model"],
                "sample_id": pair["sample_id"],
                "model_a_role": "after_d4" if flip else "before_valid",
                "model_b_role": "before_valid" if flip else "after_d4",
                "after_is": after_is,
                "m6_missing_codes": pair["m6_missing_codes"],
                "newly_covered_obligations": pair["newly_covered_obligations"],
                "delta_entity_f1": pair["delta_entity_f1"],
                "delta_relation_f1": pair["delta_relation_f1"],
            }
        )
        prompt_text = (
            f"{PAIRWISE_BLIND_SYSTEM_PROMPT}\n\n---\n\n"
            f"## Written Engineering Specification\n\n{pair['requirement_prompt'].strip()}\n\n"
            f"## Model A\n\n```sysml\n{_number_source_lines(model_a_src)}\n```\n\n"
            f"## Model B\n\n```sysml\n{_number_source_lines(model_b_src)}\n```\n\n"
            "Compare Model A and Model B against the written specification and return ONLY the JSON report.\n"
        )
        (blind_dir / f"{pid}.md").write_text(prompt_text, encoding="utf-8")

    (blind_dir / "H3_BLIND_KEY.json").write_text(
        json.dumps(blind_key, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    summary = {
        "cohort_size": n,
        "s2_accepted_count": acc_n,
        "s2_acceptance_rate": round(acc_n / n, 4) if n else 0.0,
        "candidate_compile_valid_count": cand_valid_n,
        "candidate_compile_valid_rate": round(cand_valid_n / n, 4) if n else 0.0,
        "final_compile_preserved_count": after_valid_n,
        "final_compile_preservation_rate": round(after_valid_n / n, 4) if n else 0.0,
        "transport_error_count": transport_err_n,
        "max_http_requests_observed": max((r["total_http_requests_d4_on"] for r in rows), default=0),
        "decision_reasons": dict(decision_counts),
        "mean_delta_entity_f1_all": mean_d_ef1_all,
        "mean_delta_relation_f1_all": mean_d_rf1_all,
        "mean_delta_entity_f1_accepted": mean_d_ef1_acc,
        "mean_delta_relation_f1_accepted": mean_d_rf1_acc,
        "by_model": dict(by_model),
        "by_code": dict(by_code),
        "blind_pairwise_packet_count": len(blind_key),
        "per_case": rows,
    }
    (out_dir / "H3_SEMANTIC_POLISH_REPORT.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    md: list[str] = [
        "# H3 Mechanism Control Report: M6 v2 Evidence-Grounded Semantic Polish (`D4` ON vs OFF)",
        "",
        "## 1. Overall Summary (`split1_dev_diag`, identical frozen first-valid start states, `RequestBudget(4)`)",
        "",
        f"- **Triggered H3 Cohort (`rem >= 1`)**: **{n}** compiled-valid baseline outputs",
        f"- **Final Compilation Preservation (`D4` ON)**: **{after_valid_n}/{n} ({after_valid_n/n*100:.1f}%)** (S2 auto-reverts rejected/broken candidates)",
        f"- **Path D Candidate Compilation Rate**: **{cand_valid_n}/{n} ({cand_valid_n/n*100:.1f}%)**",
        f"- **Strict S2 Acceptance Rate (`missing -> covered` with witness & 0 covered regressions)**: **{acc_n}/{n} ({acc_n/n*100:.1f}%)**",
        f"- **Max Outbound HTTP Requests**: **{summary['max_http_requests_observed']} <= 4** (Transport errors: **{transport_err_n}**)",
        f"- **Chen Topology $\\Delta$ (All {n})**: $\\Delta$Ent-F1 = `{mean_d_ef1_all:+.4f}`, $\\Delta$Rel-F1 = `{mean_d_rf1_all:+.4f}`",
        f"- **Chen Topology $\\Delta$ (S2-Accepted {acc_n})**: $\\Delta$Ent-F1 = `{mean_d_ef1_acc:+.4f}`, $\\Delta$Rel-F1 = `{mean_d_rf1_acc:+.4f}`",
        f"- **Decision Breakdown**: `{dict(decision_counts)}`",
        f"- **Blind Pairwise Comparison Packets Exported**: **{len(blind_key)}** (`blind_before_vs_after/H3_PAIR_001..{len(blind_key):03d}.md`)",
        "",
        "## 2. By Generator Model",
        "",
        "| Model | N | Cand Valid | S2 Accepted | Final Valid |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for m, st in sorted(by_model.items()):
        md.append(f"| `{m}` | {st['n']} | {st['cand_valid']}/{st['n']} | **{st['accepted']}/{st['n']}** | {st['valid_after']}/{st['n']} |")

    md.extend(
        [
            "",
            "## 3. By M6 v2 Missing Obligation Code",
            "",
            "| Obligation Code | Targeted Cases | S2 Accepted Cases |",
            "| :--- | :---: | :---: |",
        ]
    )
    for code, st in sorted(by_code.items()):
        md.append(f"| `{code}` | {st['targeted']} | **{st['accepted_cases']}/{st['targeted']}** |")

    md.extend(
        [
            "",
            "## 4. Per-Case Results",
            "",
            "| Model / Sample | Rem | Req | M6 Codes | Cand Valid | S2 Decision | Newly Covered | $\\Delta$Ent-F1 | $\\Delta$Rel-F1 |",
            "| :--- | :---: | :---: | :--- | :---: | :--- | :---: | :---: | :---: |",
        ]
    )
    for r in rows:
        md.append(
            f"| `{r['model']}` / `{r['sample_id']}` | {r['remaining_budget']} | {r['total_http_requests_d4_on']} | "
            f"`{', '.join(r['m6_missing_codes'])}` | {'Yes' if r['candidate_valid'] else 'No'} | "
            f"{'**ACCEPT**' if r['s2_accepted'] else r['decision_reason']} | {len(r['newly_covered_obligations'])} | "
            f"{r['delta_entity_f1']:+.4f} | {r['delta_relation_f1']:+.4f} |"
        )

    (out_dir / "H3_SEMANTIC_POLISH_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return summary


async def main_async(args: argparse.Namespace) -> None:
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if out_dir.resolve() == HISTORICAL_OUT_DIR.resolve():
        raise ValueError("Preserve historical H3 reports")
    from research.thesis_agent.protocol import assert_protocol
    exclusions = []
    cohort = _load_h3_cohort(exclusions)
    models = sorted({c["model"] for c in cohort})
    assert_protocol(out_dir, models=models, data=[cohort, exclusions], settings=dict(
        stage="h3", seed=42, max_tokens=65536, stream=True, concurrency=args.concurrency,
        timeout=args.timeout, tpm=args.tpm_limit, temperature={m: resolve_model_temperature(m) for m in models}))
    (out_dir / "eligibility.json").write_text(json.dumps(dict(excluded=exclusions, eligible=len(cohort)),
                                                      indent=2), encoding="utf-8")
    if not cohort:
        raise ValueError("No verified H3 budget remains. See eligibility.json.")
    print(f"Loaded H3 cohort: {len(cohort)} triggered outputs with remaining_budget >= 1.", flush=True)

    off_jsonl = out_dir / "h3_d4_off.jsonl"
    on_jsonl = out_dir / "h3_d4_on.jsonl"
    off_map = _load_ckpt(off_jsonl)
    on_map = _load_ckpt(on_jsonl)
    ordered_keys = [c["item_key"] for c in cohort]

    base_url, api_key = load_api_config()
    validator = PilotSubprocessValidator(TOOLING, timeout_seconds=90.0)
    val_lock = asyncio.Lock()
    ckpt_lock = asyncio.Lock()

    cfg_off = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False, max_llm_calls=4)
    cfg_on = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=True, max_llm_calls=4)

    client = AsyncEvalLLMClient(
        base_url=base_url,
        api_key=api_key,
        timeout_seconds=args.timeout,
        tpm_limit=args.tpm_limit,
        stream=True,
    )
    sem = asyncio.Semaphore(max(1, args.concurrency))

    try:
        ref_models = await _build_ref_models(cohort, validator, val_lock)
        print(f"Compiled {len(ref_models)} distinct reference models.", flush=True)

        async def _run_entry(entry: dict[str, Any]) -> None:
            ikey = entry["item_key"]
            init_state = {
                "source": entry["first_valid_source"],
                "extracted_ok": True,
                "truncated": False,
                "requests_used": entry["requests_used"],
            }
            temp = resolve_model_temperature(entry["model"])
            ref_m = ref_models.get(entry["sample_id"])

            if ikey not in off_map:
                rec_off = await run_thesis_agent_sample(
                    sample=entry["sample"],
                    ref_model=ref_m,
                    model=entry["model"],
                    client=client,
                    validator=validator,
                    val_lock=val_lock,
                    config=cfg_off,
                    temperature=temp,
                    initial_state=init_state,
                )
                rec_off["item_key"] = ikey
                async with ckpt_lock:
                    off_map[ikey] = rec_off
                    _save_ckpt(off_jsonl, off_map, ordered_keys)

            if ikey not in on_map:
                async with sem:
                    rec_on = await run_thesis_agent_sample(
                        sample=entry["sample"],
                        ref_model=ref_m,
                        model=entry["model"],
                        client=client,
                        validator=validator,
                        val_lock=val_lock,
                        config=cfg_on,
                        temperature=temp,
                        initial_state=init_state,
                    )
                rec_on["item_key"] = ikey
                pa = _extract_polish_audit(rec_on)
                async with ckpt_lock:
                    on_map[ikey] = rec_on
                    _save_ckpt(on_jsonl, on_map, ordered_keys)
                    print(
                        f"  [H3] {len(on_map)}/{len(cohort)} {ikey}: "
                        f"cand_valid={pa.get('candidate_valid')} accepted={pa.get('accepted')} "
                        f"reason={pa.get('decision_reason')}",
                        flush=True,
                    )

        await asyncio.gather(*(_run_entry(e) for e in cohort))
    finally:
        await client.aclose()
        await validator.aclose()

    import hashlib
    for c in cohort:
        for arm, cfg in ((off_map, cfg_off), (on_map, cfg_on)):
            row = arm[c["item_key"]]
            audit = row["agent_audit"]
            steps = audit["round_audits"]
            if (row["model"] != c["model"] or row["sample_id"] != c["sample_id"]
                    or audit["initial_state_sha256"] != hashlib.sha256(c["first_valid_source"].encode()).hexdigest()
                    or audit["config"] != cfg.to_dict() or steps[0]["http_attempts"] != c["requests_used"]
                    or audit["llm_http_attempts_total"] != sum(step["http_attempts"] for step in steps)
                    or audit["llm_http_attempts_total"] > 4
                    or (arm is off_map and audit["llm_http_attempts_total"] != c["requests_used"])):
                raise ValueError("Invalid H3 pair")
    summary = _generate_reports_and_blind_packets(cohort, off_map, on_map, out_dir)
    print("\n=== H3 SUMMARY ===")
    print(
        json.dumps(
            {
                k: summary[k]
                for k in (
                    "cohort_size",
                    "s2_accepted_count",
                    "s2_acceptance_rate",
                    "candidate_compile_valid_count",
                    "final_compile_preserved_count",
                    "transport_error_count",
                    "decision_reasons",
                    "mean_delta_entity_f1_all",
                    "mean_delta_relation_f1_all",
                    "mean_delta_entity_f1_accepted",
                    "mean_delta_relation_f1_accepted",
                    "blind_pairwise_packet_count",
                )
            },
            indent=2,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run H3 D4 ON vs OFF mechanism control on M6 v2 cohort.")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--concurrency", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=300.0)
    parser.add_argument("--tpm-limit", type=int, default=120000)
    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
