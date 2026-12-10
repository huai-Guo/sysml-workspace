"""
Second-family blind semantic prescreen over all 323 compiled-valid `vanilla_gcr` outputs
on `split1_dev_diag` using `qwen4-max` (`temperature=0.0`), followed by Kimi x Qwen
dual-prescreen consensus fusion and an anonymized blind evaluation packet ready for
external cross-vendor review in Web ChatGPT and Web Gemini.

Protocol guarantees:
  - Identical blind input & JSON schema to `run_kimi_semantic_prescreen_323.py`
    (passes ONLY written specification + line-numbered candidate SysML v2 source;
    generator model, Kimi verdict, reference model, and metrics are hidden).
  - Flags `self_review_qwen` (`generator_model == "qwen4-max"`) offline.
  - Fuses Kimi (323/323) and Qwen (323/323) into:
      1. `qwen_prescreen_323/QWEN_SEMANTIC_PRESCREEN_323_REPORT.md` & `QWEN_SEMANTIC_ISSUE_CATALOG.json`
      2. `dual_prescreen_323/DUAL_PRESCREEN_KIMI_VS_QWEN_REPORT.md` & `DUAL_PRESCREEN_CONSENSUS.json`
      3. `dual_prescreen_323/WEB_JUDGE_BLIND_PACKET.md` & `WEB_JUDGE_BLIND_KEY.json`
         (strictly anonymized `CASE_001..` prompts ready for Web ChatGPT & Web Gemini).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend" / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))

from research.analysis.run_kimi_semantic_prescreen_323 import (
    SYSTEM_PROMPT,
    _number_source_lines,
    _parse_json_response,
    load_323_valid_items,
)
from research.eval.llm_client import AsyncEvalLLMClient, RequestBudget, load_api_config

KIMI_JSONL = REPO_ROOT / "research" / "results" / "rq1_open_coding" / "kimi_prescreen_323" / "kimi_prescreen_323.jsonl"
DEFAULT_OUT_DIR = REPO_ROOT / "research" / "results" / "rq1_open_coding" / "qwen_prescreen_323"
DUAL_OUT_DIR = REPO_ROOT / "research" / "results" / "rq1_open_coding" / "dual_prescreen_323"

PRESCREEN_MODEL = "qwen4-max"
PRESCREEN_PROMPT_VERSION = "qwen_prescreen_v1"


def _summarize_qwen_reports(records: list[dict[str, Any]], out_dir: Path) -> dict[str, Any]:
    ok_recs = [r for r in records if r.get("parse_ok")]
    err_recs = [r for r in records if not r.get("parse_ok")]

    def _sub(rows: list[dict[str, Any]]) -> dict[str, Any]:
        verdicts = Counter(r["parsed"]["overall_verdict"] for r in rows)
        cat_def = Counter()
        cat_rev = Counter()
        issue_def = Counter()
        any_def = 0
        high_def = 0
        any_rev = 0
        for r in rows:
            fs = r["parsed"]["findings"]
            defs = [f for f in fs if f["verdict"] == "defect"]
            revs = [f for f in fs if f["verdict"] == "needs_review"]
            if defs:
                any_def += 1
            if any(f["severity"] == "high" for f in defs):
                high_def += 1
            if revs:
                any_rev += 1
            for f in defs:
                cat_def[f["category"]] += 1
                issue_def[f"{f['category']}::{f['issue_type']}"] += 1
            for f in revs:
                cat_rev[f["category"]] += 1
        return {
            "count": len(rows),
            "overall_verdicts": dict(verdicts),
            "outputs_with_any_defect": any_def,
            "outputs_with_high_defect": high_def,
            "outputs_with_needs_review": any_rev,
            "defect_findings_by_category": dict(cat_def),
            "needs_review_findings_by_category": dict(cat_rev),
            "top_defect_issue_types": issue_def.most_common(25),
        }

    cross_recs = [r for r in ok_recs if not r["self_review_qwen"]]
    self_recs = [r for r in ok_recs if r["self_review_qwen"]]
    by_gen: dict[str, dict[str, Any]] = {}
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in ok_recs:
        grouped[r["generator_model"]].append(r)
    for gm, rows in sorted(grouped.items()):
        by_gen[gm] = _sub(rows)

    catalog = {
        "prescreen_model": PRESCREEN_MODEL,
        "prompt_version": PRESCREEN_PROMPT_VERSION,
        "total_items": len(records),
        "parsed_ok": len(ok_recs),
        "errors": len(err_recs),
        "all_summary": _sub(ok_recs),
        "cross_model_summary": _sub(cross_recs),
        "qwen_self_review_summary": _sub(self_recs),
        "by_generator_model": by_gen,
    }
    (out_dir / "QWEN_SEMANTIC_ISSUE_CATALOG.json").write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    all_s = catalog["all_summary"]
    cross_s = catalog["cross_model_summary"]
    self_s = catalog["qwen_self_review_summary"]
    md = [
        "# Qwen (`qwen4-max`) 323-Sample Blind Semantic Prescreen Report (`split1_dev_diag`)",
        "",
        f"- **Prescreen model**: `{PRESCREEN_MODEL}` (`temperature=0.0`, generator model & Kimi verdict hidden)",
        f"- **Scope**: `{len(records)}` compiled-valid `vanilla_gcr` outputs (`parsed_ok={len(ok_recs)}`, `errors={len(err_recs)}`)",
        f"- **Overall defect outputs**: `{all_s['outputs_with_any_defect']} / {all_s['count']}` (high-severity: `{all_s['outputs_with_high_defect']}`, needs_review: `{all_s['outputs_with_needs_review']}`)",
        f"- **Cross-model subset (excl. Qwen-on-Qwen)**: `{cross_s['outputs_with_any_defect']} / {cross_s['count']}` (high-severity: `{cross_s['outputs_with_high_defect']}`)",
        f"- **Qwen self-review subset (marked separately)**: `{self_s['outputs_with_any_defect']} / {self_s['count']}` (high-severity: `{self_s['outputs_with_high_defect']}`)",
        "",
        "## Per-Generator-Model Breakdown",
        "",
        "| Generator Model | Self-Review? | Audited | Clean | Any Defect | High Defect | Elem Def | Rel Def | Cons Def | Needs Review |",
        "| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for gm, s in sorted(by_gen.items()):
        sr = "YES (Qwen->Qwen)" if gm == PRESCREEN_MODEL else "no"
        cd = s["defect_findings_by_category"]
        md.append(
            f"| `{gm}` | {sr} | {s['count']} | {s['overall_verdicts'].get('clean', 0)} | "
            f"{s['outputs_with_any_defect']} | {s['outputs_with_high_defect']} | "
            f"{cd.get('element', 0)} | {cd.get('relation', 0)} | {cd.get('constraint', 0)} | "
            f"{s['outputs_with_needs_review']} |"
        )
    (out_dir / "QWEN_SEMANTIC_PRESCREEN_323_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return catalog


def _has_high_defect(rec: dict[str, Any] | None) -> bool:
    if not rec or not rec.get("parse_ok"):
        return False
    return any(
        f.get("verdict") == "defect" and f.get("severity") == "high"
        for f in ((rec.get("parsed") or {}).get("findings") or [])
    )


def _has_any_defect(rec: dict[str, Any] | None) -> bool:
    if not rec or not rec.get("parse_ok"):
        return False
    return any(
        f.get("verdict") == "defect"
        for f in ((rec.get("parsed") or {}).get("findings") or [])
    )


def _cohens_kappa(pairs: list[tuple[bool, bool]]) -> float:
    n = len(pairs)
    if n == 0:
        return 0.0
    a = sum(1 for x, y in pairs if x and y)
    b = sum(1 for x, y in pairs if x and not y)
    c = sum(1 for x, y in pairs if not x and y)
    d = sum(1 for x, y in pairs if not x and not y)
    po = (a + d) / n
    pe = (((a + b) / n) * ((a + c) / n)) + (((c + d) / n) * ((b + d) / n))
    if abs(1.0 - pe) < 1e-9:
        return 1.0 if abs(po - 1.0) < 1e-9 else 0.0
    return round((po - pe) / (1.0 - pe), 4)


def build_dual_fusion_and_web_packet(
    items: list[dict[str, Any]],
    qwen_by_key: dict[str, dict[str, Any]],
    dual_dir: Path,
) -> dict[str, Any]:
    dual_dir.mkdir(parents=True, exist_ok=True)
    kimi_by_key: dict[str, dict[str, Any]] = {}
    if KIMI_JSONL.is_file():
        for ln in KIMI_JSONL.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                obj = json.loads(ln)
                if obj.get("parse_ok") and obj.get("item_key"):
                    kimi_by_key[str(obj["item_key"])] = obj

    paired_items: list[dict[str, Any]] = []
    any_pairs: list[tuple[bool, bool]] = []
    high_pairs: list[tuple[bool, bool]] = []
    cross_only_high_pairs: list[tuple[bool, bool]] = []

    cells_high = Counter()
    cells_any = Counter()

    for it in items:
        k = it["item_key"]
        kr = kimi_by_key.get(k)
        qr = qwen_by_key.get(k)
        if not (kr and kr.get("parse_ok") and qr and qr.get("parse_ok")):
            continue
        k_any, q_any = _has_any_defect(kr), _has_any_defect(qr)
        k_hi, q_hi = _has_high_defect(kr), _has_high_defect(qr)
        any_pairs.append((k_any, q_any))
        high_pairs.append((k_hi, q_hi))
        both_cross = (it["generator_model"] != "moonshot/kimi-k3.1-pro") and (it["generator_model"] != "qwen4-max")
        if both_cross:
            cross_only_high_pairs.append((k_hi, q_hi))

        hi_tag = (
            "both_high_defect"
            if (k_hi and q_hi)
            else "kimi_only_high_defect"
            if (k_hi and not q_hi)
            else "qwen_only_high_defect"
            if (not k_hi and q_hi)
            else "neither_high_defect"
        )
        any_tag = (
            "both_any_defect"
            if (k_any and q_any)
            else "kimi_only_any"
            if (k_any and not q_any)
            else "qwen_only_any"
            if (not k_any and q_any)
            else "both_clean_or_review"
        )
        cells_high[hi_tag] += 1
        cells_any[any_tag] += 1

        paired_items.append(
            {
                "item_key": k,
                "generator_model": it["generator_model"],
                "sample_id": it["sample_id"],
                "first_valid_round": it["first_valid_round"],
                "remaining_budget_after_first_valid": it["remaining_budget_after_first_valid"],
                "entity_f1": it["entity_f1"],
                "relation_f1": it["relation_f1"],
                "both_cross_review": both_cross,
                "kimi_self_review": it["generator_model"] == "moonshot/kimi-k3.1-pro",
                "qwen_self_review": it["generator_model"] == "qwen4-max",
                "high_agreement_bucket": hi_tag,
                "any_agreement_bucket": any_tag,
                "kimi_verdict": kr["parsed"]["overall_verdict"],
                "qwen_verdict": qr["parsed"]["overall_verdict"],
                "kimi_high_defects": [
                    f for f in kr["parsed"]["findings"] if f["verdict"] == "defect" and f["severity"] == "high"
                ],
                "qwen_high_defects": [
                    f for f in qr["parsed"]["findings"] if f["verdict"] == "defect" and f["severity"] == "high"
                ],
                "requirement_prompt": it["requirement_prompt"],
                "source": it["source"],
            }
        )

    # Select a tight, high-signal stratified packet for external Web ChatGPT & Web Gemini evaluation:
    #   1. Consensus high-severity non-stub H3 candidates (`both_high_defect`, rem_budget>=1, Ent-F1>=0.20)
    #   2. Disagreement probes (`kimi_only_high_defect` up to 8 + `qwen_only_high_defect` up to 8, rem_budget>=1, Ent-F1>=0.20)
    #   3. Both-clean miss-rate probes (6 diverse non-stub low Rel-F1 outputs)
    packet_items: list[dict[str, Any]] = []
    seen_p: set[str] = set()

    def _pick(rows: list[dict[str, Any]], stratum: str, max_n: int | None = None) -> None:
        added = 0
        for r in rows:
            if r["item_key"] in seen_p:
                continue
            seen_p.add(r["item_key"])
            packet_items.append({"web_stratum": stratum, **r})
            added += 1
            if max_n is not None and added >= max_n:
                break

    consensus_h3 = sorted(
        [
            r
            for r in paired_items
            if r["high_agreement_bucket"] == "both_high_defect"
            and r["remaining_budget_after_first_valid"] >= 1
            and r["entity_f1"] >= 0.20
        ],
        key=lambda r: (not r["both_cross_review"], -(len(r["kimi_high_defects"]) + len(r["qwen_high_defects"])), r["entity_f1"]),
    )
    _pick(consensus_h3, "consensus_both_high_h3", max_n=None)

    kimi_only_h3 = sorted(
        [
            r
            for r in paired_items
            if r["high_agreement_bucket"] == "kimi_only_high_defect"
            and r["remaining_budget_after_first_valid"] >= 1
            and r["entity_f1"] >= 0.20
        ],
        key=lambda r: (-len(r["kimi_high_defects"]), r["entity_f1"]),
    )
    _pick(kimi_only_h3, "disagree_kimi_only_high", max_n=8)

    qwen_only_h3 = sorted(
        [
            r
            for r in paired_items
            if r["high_agreement_bucket"] == "qwen_only_high_defect"
            and r["remaining_budget_after_first_valid"] >= 1
            and r["entity_f1"] >= 0.20
        ],
        key=lambda r: (-len(r["qwen_high_defects"]), r["entity_f1"]),
    )
    _pick(qwen_only_h3, "disagree_qwen_only_high", max_n=8)

    both_clean_probes = sorted(
        [
            r
            for r in paired_items
            if r["any_agreement_bucket"] == "both_clean_or_review"
            and r["kimi_verdict"] == "clean"
            and r["qwen_verdict"] == "clean"
            and r["remaining_budget_after_first_valid"] >= 1
            and r["entity_f1"] >= 0.25
        ],
        key=lambda r: (r["relation_f1"], r["entity_f1"]),
    )
    _pick(both_clean_probes, "both_clean_miss_probe", max_n=6)

    # Export strictly anonymized blind packet + separate private answer key for Web ChatGPT & Web Gemini
    blind_md: list[str] = [
        "# Anonymized Blind Semantic Audit Packet (For External Web ChatGPT & Web Gemini Evaluation)",
        "",
        "> **Instructions for External Reviewer (Web ChatGPT / Web Gemini)**:",
        "> Each `CASE_XXX` below contains ONLY the written engineering specification and a compiled-valid OMG SysML v2 candidate model (generator identity and prior prescreen verdicts are completely hidden).",
        "> Please evaluate each case across **Elements**, **Relations (endpoints/direction/payload/state transitions/performers/multiplicities)**, and **Constraints**, accepting legitimate equivalent SysML v2 encodings, and return for each `CASE_XXX`:",
        "> `verdict` (`clean` | `confirmed_defect` | `needs_review`), `severity` (`high` | `medium` | `low`), `m6_automatable` (`yes`/`no`), `h3_fixable_1round` (`yes`/`no`), verbatim requirement quote, line-numbered source evidence, and concise judgment.",
        "",
    ]
    key_records: list[dict[str, Any]] = []
    for idx, pitem in enumerate(packet_items, start=1):
        cid = f"CASE_{idx:03d}"
        key_records.append(
            {
                "case_id": cid,
                "web_stratum": pitem["web_stratum"],
                "item_key": pitem["item_key"],
                "generator_model": pitem["generator_model"],
                "sample_id": pitem["sample_id"],
                "first_valid_round": pitem["first_valid_round"],
                "remaining_budget_after_first_valid": pitem["remaining_budget_after_first_valid"],
                "entity_f1": pitem["entity_f1"],
                "relation_f1": pitem["relation_f1"],
                "kimi_verdict": pitem["kimi_verdict"],
                "qwen_verdict": pitem["qwen_verdict"],
                "kimi_high_defect_count": len(pitem["kimi_high_defects"]),
                "qwen_high_defect_count": len(pitem["qwen_high_defects"]),
            }
        )
        numbered = _number_source_lines(pitem["source"])
        blind_md.extend(
            [
                "---",
                f"## {cid}",
                "",
                "### Written Specification",
                pitem["requirement_prompt"].strip(),
                "",
                "### Candidate OMG SysML v2 Model",
                "```sysml",
                numbered,
                "```",
                "",
            ]
        )

    (dual_dir / "WEB_JUDGE_BLIND_PACKET.md").write_text("\n".join(blind_md), encoding="utf-8")
    (dual_dir / "WEB_JUDGE_BLIND_KEY.json").write_text(
        json.dumps(key_records, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Export dual fusion summary report
    kappa_any = _cohens_kappa(any_pairs)
    kappa_hi = _cohens_kappa(high_pairs)
    kappa_hi_cross = _cohens_kappa(cross_only_high_pairs)

    consensus_summary = {
        "paired_valid_outputs": len(paired_items),
        "cohens_kappa_any_defect": kappa_any,
        "cohens_kappa_high_defect": kappa_hi,
        "cohens_kappa_high_defect_both_cross_only": kappa_hi_cross,
        "high_defect_agreement_cells": dict(cells_high),
        "any_defect_agreement_cells": dict(cells_any),
        "consensus_both_high_nonstub_h3_count": len(consensus_h3),
        "web_judge_blind_packet_count": len(packet_items),
        "web_judge_packet_strata": dict(Counter(x["web_stratum"] for x in packet_items)),
        "consensus_h3_list": [
            {k: v for k, v in r.items() if k not in {"requirement_prompt", "source"}}
            for r in consensus_h3
        ],
    }
    (dual_dir / "DUAL_PRESCREEN_CONSENSUS.json").write_text(
        json.dumps(consensus_summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    rep_md = [
        "# Dual-Family Blind Semantic Prescreen Fusion (`Kimi` x `Qwen`, 323 Valid Outputs)",
        "",
        f"- **Paired valid outputs audited by BOTH `moonshot/kimi-k3.1-pro` and `qwen4-max`**: `{len(paired_items)} / 323`",
        "- **Inter-prescreener agreement (Cohen's kappa)**:",
        f"  - Any defect: **`{kappa_any:.4f}`** (`{dict(cells_any)}`)",
        f"  - High-severity defect (all 323): **`{kappa_hi:.4f}`** (`{dict(cells_high)}`)",
        f"  - High-severity defect (strictly cross-model for both judges, N={len(cross_only_high_pairs)}): **`{kappa_hi_cross:.4f}`**",
        f"- **Consensus high-severity non-stub H3 candidates (`both_high_defect`, `rem_budget >= 1`, `Ent-F1 >= 0.20`)**: **`{len(consensus_h3)}`**",
        f"- **Anonymized Web ChatGPT / Web Gemini Blind Packet**: `{len(packet_items)}` cases (`{dict(Counter(x['web_stratum'] for x in packet_items))}`) saved to `WEB_JUDGE_BLIND_PACKET.md` (mapping in `WEB_JUDGE_BLIND_KEY.json`).",
        "",
        "## Consensus High-Severity Non-Stub H3 Candidates (Both Kimi & Qwen Agreed)",
        "",
    ]
    for idx, r in enumerate(consensus_h3, start=1):
        rep_md.append(
            f"### C-{idx}. `{r['generator_model']}` / `{r['sample_id']}` "
            f"(first_valid_r={r['first_valid_round']}, rem_budget={r['remaining_budget_after_first_valid']}, "
            f"Ent-F1={r['entity_f1']}, Rel-F1={r['relation_f1']}, both_cross={r['both_cross_review']})"
        )
        for f in r["kimi_high_defects"][:2]:
            rep_md.append(f"- **[Kimi: {f['category']} / {f['issue_type']}]** {f['judgment']}")
        for f in r["qwen_high_defects"][:2]:
            rep_md.append(f"- **[Qwen: {f['category']} / {f['issue_type']}]** {f['judgment']}")
        rep_md.append("")

    (dual_dir / "DUAL_PRESCREEN_KIMI_VS_QWEN_REPORT.md").write_text("\n".join(rep_md), encoding="utf-8")
    return consensus_summary


async def run_qwen_prescreen(args: argparse.Namespace) -> None:
    items = load_323_valid_items()
    if args.limit is not None:
        items = items[: args.limit]
    out_dir: Path = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "qwen_prescreen_323.jsonl"

    done_by_key: dict[str, dict[str, Any]] = {}
    if jsonl_path.is_file():
        for ln in jsonl_path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            obj = json.loads(ln)
            if (
                obj.get("parse_ok") is True
                and obj.get("prescreen_model") == PRESCREEN_MODEL
                and obj.get("prompt_version") == PRESCREEN_PROMPT_VERSION
                and obj.get("item_key")
            ):
                done_by_key[str(obj["item_key"])] = obj

    pending = [
        it
        for it in items
        if it["item_key"] not in done_by_key
        or done_by_key[it["item_key"]].get("source_sha256") != it["source_sha256"]
    ]
    print(
        f"[Qwen Prescreen] total={len(items)} cached={len(items) - len(pending)} pending={len(pending)}",
        flush=True,
    )

    if pending and not args.report_only:
        base_url, api_key = load_api_config()
        client = AsyncEvalLLMClient(
            base_url=base_url,
            api_key=api_key,
            timeout_seconds=args.timeout,
            tpm_limit=args.tpm_limit,
            stream=True,
        )
        sem = asyncio.Semaphore(max(1, args.concurrency))
        ckpt_lock = asyncio.Lock()
        ordered_keys = [it["item_key"] for it in items]
        completed_now = 0

        async def _one(it: dict[str, Any]) -> None:
            nonlocal completed_now
            numbered = _number_source_lines(it["source"])
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        f"## Written Engineering Specification\n\n{it['requirement_prompt'].strip()}\n\n"
                        f"## Candidate OMG SysML v2 Model\n\n```sysml\n{numbered}\n```\n\n"
                        "Audit the candidate model against the written specification and return ONLY the JSON report."
                    ),
                },
            ]
            async with sem:
                budget = RequestBudget(max_attempts=3)
                res = await client.chat(
                    model=PRESCREEN_MODEL,
                    messages=messages,
                    temperature=0.0,
                    max_tokens=args.max_tokens,
                    seed=42,
                    budget=budget,
                )
            parsed, parse_err = _parse_json_response(res.content) if res.error is None else (None, res.error)
            rec = {
                "item_key": it["item_key"],
                "prescreen_model": PRESCREEN_MODEL,
                "prompt_version": PRESCREEN_PROMPT_VERSION,
                "generator_model": it["generator_model"],
                "sample_id": it["sample_id"],
                "self_review_qwen": it["generator_model"] == PRESCREEN_MODEL,
                "first_valid_round": it["first_valid_round"],
                "final_valid_round": it["final_valid_round"],
                "remaining_budget_after_first_valid": it["remaining_budget_after_first_valid"],
                "entity_f1": it["entity_f1"],
                "relation_f1": it["relation_f1"],
                "m6_triggered": it["m6_triggered"],
                "m6_missing_codes": it["m6_missing_codes"],
                "source_sha256": it["source_sha256"],
                "parse_ok": parsed is not None,
                "error": parse_err,
                "parsed": parsed,
                "raw_content": None if parsed is not None else res.content,
                "llm": {
                    "response_model": res.response_model,
                    "finish_reason": res.finish_reason,
                    "truncated": res.truncated,
                    "http_attempts": res.http_attempts,
                    "prompt_tokens": res.prompt_tokens,
                    "reasoning_tokens": res.reasoning_tokens,
                    "output_tokens": res.output_tokens,
                    "total_tokens": res.total_tokens,
                    "latency_ms": round(res.latency_ms, 2),
                },
            }
            async with ckpt_lock:
                done_by_key[it["item_key"]] = rec
                completed_now += 1
                lines = [json.dumps(done_by_key[k], ensure_ascii=False) for k in ordered_keys if k in done_by_key]
                jsonl_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
                if completed_now % 20 == 0 or completed_now == len(pending):
                    ok_n = sum(1 for r in done_by_key.values() if r.get("parse_ok"))
                    print(
                        f"  [Qwen Prescreen] {completed_now}/{len(pending)} new "
                        f"(done={len(done_by_key)}/{len(items)}, parse_ok={ok_n})",
                        flush=True,
                    )

        try:
            await asyncio.gather(*(_one(it) for it in pending))
        finally:
            await client.aclose()

    final_records = [done_by_key[it["item_key"]] for it in items if it["item_key"] in done_by_key]
    qwen_cat = _summarize_qwen_reports(final_records, out_dir)
    dual_cat = build_dual_fusion_and_web_packet(items, done_by_key, DUAL_OUT_DIR)
    print(
        json.dumps(
            {
                "qwen_total": qwen_cat["total_items"],
                "qwen_parsed_ok": qwen_cat["parsed_ok"],
                "qwen_errors": qwen_cat["errors"],
                "qwen_defect_outputs": qwen_cat["all_summary"]["outputs_with_any_defect"],
                "qwen_high_defect_outputs": qwen_cat["all_summary"]["outputs_with_high_defect"],
                "dual_kappa_any": dual_cat["cohens_kappa_any_defect"],
                "dual_kappa_high": dual_cat["cohens_kappa_high_defect"],
                "consensus_both_high_nonstub_h3_count": dual_cat["consensus_both_high_nonstub_h3_count"],
                "web_judge_blind_packet_count": dual_cat["web_judge_blind_packet_count"],
            },
            indent=2,
            ensure_ascii=False,
        ),
        flush=True,
    )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run Qwen 323 blind prescreen + Kimi x Qwen fusion + Web blind packet.")
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUT_DIR)
    p.add_argument("--concurrency", type=int, default=6)
    p.add_argument("--tpm-limit", type=int, default=450000)
    p.add_argument("--max-tokens", type=int, default=16384)
    p.add_argument("--timeout", type=float, default=600.0)
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--report-only", action="store_true", default=False)
    return p.parse_args()


if __name__ == "__main__":
    asyncio.run(run_qwen_prescreen(parse_args()))
