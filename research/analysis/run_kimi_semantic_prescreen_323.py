"""
Kimi (`moonshot/kimi-k3.1-pro`) blind semantic prescreen over all 323 compiled-valid
`vanilla_gcr` outputs on `split1_dev_diag`.

Protocol guarantees:
  - Strictly blind input: passes ONLY the written specification and line-numbered
    candidate SysML v2 source (generator model, sample_id, reference model, and
    metrics are completely hidden).
  - Checks 3 structured dimensions:
      1. Element completeness/correctness (`element`)
      2. Relation endpoints, direction, payload, and state transitions (`relation`)
      3. Constraint formalization and binding to target objects/behaviors (`constraint`)
  - Every finding requires verbatim `requirement_quote`, concrete `source_evidence`,
    and `judgment`; insufficient evidence or potentially valid equivalent encodings
    must be marked `verdict = "needs_review"`.
  - Offline analysis flags Kimi-reviewing-Kimi (`self_review_kimi`), joins M6 offline
    audit results and remaining request budget (`4 - first_valid_round`), and generates
    a reviewable semantic issue catalog + H3 candidate shortlist.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend" / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))

from research.eval.llm_client import AsyncEvalLLMClient, RequestBudget, load_api_config

DEV_DIAG_PATH = REPO_ROOT / "research" / "data" / "processed" / "split1_dev_diag.jsonl"
BASELINE_DIR = REPO_ROOT / "research" / "results" / "phase2_split1_diag"
M6_AUDIT_PATH = REPO_ROOT / "research" / "results" / "rq1_open_coding" / "M6_OFFLINE_AUDIT_323.json"
DEFAULT_OUT_DIR = REPO_ROOT / "research" / "results" / "rq1_open_coding" / "kimi_prescreen_323"

PRESCREEN_MODEL = "moonshot/kimi-k3.1-pro"
PRESCREEN_PROMPT_VERSION = "kimi_prescreen_v1"

SYSTEM_PROMPT = """You are a rigorous OMG SysML v2 semantic specification auditor.
You will receive ONLY:
1. A written engineering specification.
2. A compiled-valid candidate OMG SysML v2 model (with line numbers).

Your task is to audit whether the candidate SysML v2 model faithfully covers the written specification across three dimensions:
1. `element`: Are explicitly specified structural/behavioral/requirement/port/state/item/attribute elements omitted, stubbed out, or modeled with the wrong kind?
2. `relation`: Do connections, interfaces, flows, bindings, allocations, derivations, satisfaction/verification links, and state transitions match the specified endpoints, directionality, payloads, and trigger/guard conditions? (Recognize legitimate equivalent SysML v2 encodings — e.g., an `interface def` with internal `flow` + `interface ... connect`, conjugated `~` ports, `dependency` vs `#derivation`, or `then done;` for completion — do NOT flag valid equivalent encodings as defects!)
3. `constraint`: Are explicitly specified quantitative/logical rules, bounds, or variation compatibility constraints actually formalized and bound to the intended objects/actions/states (rather than left only in comments or uncoupled boolean flags)? Note: pure stakeholder/traceability/descriptive requirements that do not specify a formal mathematical/logical rule do NOT require a `require constraint` block.

Strict evidence rules:
- Every finding MUST cite a verbatim `requirement_quote` from the specification, concrete `source_evidence` (citing line numbers like `L12-L18` or explicitly stating what was checked and absent), and a concise `judgment`.
- If the specification is ambiguous, evidence is insufficient, or the candidate uses an alternative SysML v2 idiom that might be semantically equivalent, you MUST set `"verdict": "needs_review"` (NEVER `"defect"`).
- Do NOT fabricate issues or nitpick naming/style differences when semantics match. If the model faithfully satisfies the specification, return `"overall_verdict": "clean"` and `"findings": []`.

Return ONLY a single valid JSON object inside ```json ... ``` with this exact schema:
```json
{
  "overall_verdict": "clean" | "minor_issues" | "major_defects" | "needs_review",
  "summary": "1-2 sentence overall semantic assessment",
  "findings": [
    {
      "category": "element" | "relation" | "constraint",
      "verdict": "defect" | "needs_review",
      "severity": "high" | "medium" | "low",
      "issue_type": "short_snake_case_tag",
      "requirement_quote": "verbatim sentence or clause from the specification",
      "source_evidence": "exact line citation(s) / snippet or explicit absence proof in the candidate SysML",
      "judgment": "concise technical explanation of the semantic gap or uncertainty"
    }
  ]
}
```"""


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _number_source_lines(source: str) -> str:
    lines = source.splitlines()
    width = max(3, len(str(len(lines))))
    return "\n".join(f"L{idx:0{width}d}: {line}" for idx, line in enumerate(lines, start=1))


def _extract_first_valid_info(rec: dict[str, Any]) -> tuple[str, int, int]:
    """Return `(final_valid_source, first_valid_round, final_valid_round)`."""
    rounds = rec.get("rounds") or []
    first_valid_round = 0
    final_valid_src = ""
    final_valid_round = 0
    for r in rounds:
        rnd = int(r.get("round") or 0)
        if r.get("valid") and isinstance(r.get("source"), str) and r["source"].strip():
            if first_valid_round == 0:
                first_valid_round = rnd
            final_valid_src = str(r["source"])
            final_valid_round = rnd
    return final_valid_src, first_valid_round, final_valid_round


def _parse_json_response(raw_content: str | None) -> tuple[dict[str, Any] | None, str | None]:
    if not raw_content or not raw_content.strip():
        return None, "empty_content"
    text = re.sub(r"<think>.*?</think>", "", raw_content, flags=re.IGNORECASE | re.DOTALL).strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.IGNORECASE | re.DOTALL)
    cand_str = fence.group(1) if fence else None
    if cand_str is None:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            cand_str = text[start : end + 1]
    if not cand_str:
        return None, "no_json_object_found"
    try:
        obj = json.loads(cand_str)
    except json.JSONDecodeError as exc:
        return None, f"json_decode_error: {exc}"
    if not isinstance(obj, dict):
        return None, "json_not_object"
    findings = obj.get("findings")
    if not isinstance(findings, list):
        return None, "missing_findings_list"
    norm_findings: list[dict[str, Any]] = []
    for item in findings:
        if not isinstance(item, dict):
            continue
        cat = str(item.get("category") or "element").strip().lower()
        if cat not in {"element", "relation", "constraint"}:
            cat = "element"
        verd = str(item.get("verdict") or "needs_review").strip().lower()
        if verd not in {"defect", "needs_review"}:
            verd = "needs_review"
        sev = str(item.get("severity") or "medium").strip().lower()
        if sev not in {"high", "medium", "low"}:
            sev = "medium"
        req_q = str(item.get("requirement_quote") or "").strip()
        src_e = str(item.get("source_evidence") or "").strip()
        judg = str(item.get("judgment") or "").strip()
        # Enforce evidence contract: downgrade ungrounded finding to needs_review
        if verd == "defect" and (not req_q or not src_e):
            verd = "needs_review"
        norm_findings.append(
            {
                "category": cat,
                "verdict": verd,
                "severity": sev,
                "issue_type": re.sub(r"[^a-z0-9_]+", "_", str(item.get("issue_type") or "unspecified").strip().lower()).strip("_")
                or "unspecified",
                "requirement_quote": req_q,
                "source_evidence": src_e,
                "judgment": judg,
            }
        )
    overall = str(obj.get("overall_verdict") or "needs_review").strip().lower()
    if overall not in {"clean", "minor_issues", "major_defects", "needs_review"}:
        overall = "needs_review"
    return {
        "overall_verdict": overall,
        "summary": str(obj.get("summary") or "").strip(),
        "findings": norm_findings,
    }, None


def load_323_valid_items() -> list[dict[str, Any]]:
    prompts_by_sid: dict[str, str] = {}
    for line in DEV_DIAG_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        prompts_by_sid[str(row["sample_id"])] = str(row["input"]["requirement_prompt"])

    m6_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    if M6_AUDIT_PATH.is_file():
        m6_rep = json.loads(M6_AUDIT_PATH.read_text(encoding="utf-8"))
        for r in m6_rep.get("per_output") or []:
            m6_by_key[(str(r["model"]), str(r["sample_id"]))] = r

    items: list[dict[str, Any]] = []
    for model_dir in sorted(BASELINE_DIR.iterdir()):
        if not model_dir.is_dir():
            continue
        jsonl_path = model_dir / "vanilla_gcr.jsonl"
        if not jsonl_path.is_file():
            continue
        for line in jsonl_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if not rec.get("valid"):
                continue
            src, first_v_rnd, final_v_rnd = _extract_first_valid_info(rec)
            if not src.strip():
                continue
            gen_model = str(rec.get("model") or model_dir.name)
            sid = str(rec["sample_id"])
            topo = rec.get("topology") or {}
            m6_info = m6_by_key.get((gen_model, sid)) or {}
            items.append(
                {
                    "item_key": f"{gen_model}::{sid}",
                    "generator_model": gen_model,
                    "sample_id": sid,
                    "self_review_kimi": gen_model == PRESCREEN_MODEL,
                    "first_valid_round": first_v_rnd,
                    "final_valid_round": final_v_rnd,
                    "remaining_budget_after_first_valid": max(0, 4 - first_v_rnd),
                    "entity_f1": round(float(topo.get("entity_f1") or 0.0), 4),
                    "relation_f1": round(float(topo.get("relation_f1") or 0.0), 4),
                    "m6_triggered": bool(m6_info.get("triggered")),
                    "m6_missing_codes": [str(f.get("code")) for f in (m6_info.get("findings") or [])],
                    "m6_summary": m6_info.get("summary") or {},
                    "requirement_prompt": prompts_by_sid[sid],
                    "source": src,
                    "source_sha256": _sha256(src),
                }
            )
    return items


def generate_reports(records: list[dict[str, Any]], out_dir: Path) -> dict[str, Any]:
    """Aggregate prescreen JSONL into human-reviewable semantic issue catalog + H3 candidate shortlist."""
    ok_recs = [r for r in records if r.get("parse_ok")]
    err_recs = [r for r in records if not r.get("parse_ok")]

    def _summarize_subset(sub: list[dict[str, Any]]) -> dict[str, Any]:
        verdicts = Counter(r["parsed"]["overall_verdict"] for r in sub)
        cat_defects = Counter()
        cat_review = Counter()
        issue_defects = Counter()
        issue_review = Counter()
        with_high_defect = 0
        with_any_defect = 0
        with_any_review = 0
        for r in sub:
            fs = r["parsed"]["findings"]
            defs = [f for f in fs if f["verdict"] == "defect"]
            revs = [f for f in fs if f["verdict"] == "needs_review"]
            if defs:
                with_any_defect += 1
            if any(f["severity"] == "high" for f in defs):
                with_high_defect += 1
            if revs:
                with_any_review += 1
            for f in defs:
                cat_defects[f["category"]] += 1
                issue_defects[f"{f['category']}::{f['issue_type']}"] += 1
            for f in revs:
                cat_review[f["category"]] += 1
                issue_review[f"{f['category']}::{f['issue_type']}"] += 1
        return {
            "count": len(sub),
            "overall_verdicts": dict(verdicts),
            "outputs_with_any_defect": with_any_defect,
            "outputs_with_high_defect": with_high_defect,
            "outputs_with_needs_review": with_any_review,
            "defect_findings_by_category": dict(cat_defects),
            "needs_review_findings_by_category": dict(cat_review),
            "top_defect_issue_types": issue_defects.most_common(25),
            "top_needs_review_issue_types": issue_review.most_common(15),
        }

    cross_recs = [r for r in ok_recs if not r["self_review_kimi"]]
    self_recs = [r for r in ok_recs if r["self_review_kimi"]]

    by_gen_model: dict[str, dict[str, Any]] = {}
    grouped_gen: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in ok_recs:
        grouped_gen[r["generator_model"]].append(r)
    for gm, rows in sorted(grouped_gen.items()):
        by_gen_model[gm] = _summarize_subset(rows)

    # Identify H3-eligible candidates: remaining_budget >= 1 AND >=1 high-severity defect with verbatim quote + evidence
    h3_candidates: list[dict[str, Any]] = []
    m6_miss_candidates: list[dict[str, Any]] = []
    for r in ok_recs:
        high_defs = [
            f
            for f in r["parsed"]["findings"]
            if f["verdict"] == "defect" and f["severity"] == "high" and f["requirement_quote"] and f["source_evidence"]
        ]
        if not high_defs:
            continue
        entry = {
            "generator_model": r["generator_model"],
            "sample_id": r["sample_id"],
            "self_review_kimi": r["self_review_kimi"],
            "first_valid_round": r["first_valid_round"],
            "remaining_budget_after_first_valid": r["remaining_budget_after_first_valid"],
            "entity_f1": r["entity_f1"],
            "relation_f1": r["relation_f1"],
            "m6_triggered": r["m6_triggered"],
            "overall_verdict": r["parsed"]["overall_verdict"],
            "high_defect_count": len(high_defs),
            "high_defects": high_defs,
        }
        if not r["m6_triggered"]:
            m6_miss_candidates.append(entry)
        if r["remaining_budget_after_first_valid"] >= 1:
            h3_candidates.append(entry)

    h3_candidates.sort(
        key=lambda x: (
            x["self_review_kimi"],  # cross-model first
            -x["high_defect_count"],
            -x["remaining_budget_after_first_valid"],
            x["entity_f1"],
        )
    )
    m6_miss_candidates.sort(
        key=lambda x: (
            x["self_review_kimi"],
            -x["high_defect_count"],
            x["entity_f1"],
        )
    )

    catalog = {
        "prescreen_model": PRESCREEN_MODEL,
        "prompt_version": PRESCREEN_PROMPT_VERSION,
        "total_items": len(records),
        "parsed_ok": len(ok_recs),
        "errors": len(err_recs),
        "all_summary": _summarize_subset(ok_recs),
        "cross_model_summary": _summarize_subset(cross_recs),
        "kimi_self_review_summary": _summarize_subset(self_recs),
        "by_generator_model": by_gen_model,
        "m6_miss_high_defect_count": len(m6_miss_candidates),
        "h3_eligible_high_defect_count": len(h3_candidates),
        "h3_eligible_cross_model_count": sum(1 for x in h3_candidates if not x["self_review_kimi"]),
        "h3_candidate_shortlist": h3_candidates,
        "m6_miss_candidates": m6_miss_candidates,
    }

    (out_dir / "KIMI_SEMANTIC_ISSUE_CATALOG.json").write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    all_s = catalog["all_summary"]
    cross_s = catalog["cross_model_summary"]
    self_s = catalog["kimi_self_review_summary"]

    md: list[str] = [
        "# Kimi 323-Sample Blind Semantic Prescreen Report (`split1_dev_diag`)",
        "",
        f"- **Prescreen model**: `{PRESCREEN_MODEL}` (prompt `{PRESCREEN_PROMPT_VERSION}`, generator model hidden)",
        f"- **Scope**: `{len(records)}` compiled-valid `vanilla_gcr` outputs (`parsed_ok={len(ok_recs)}`, `errors={len(err_recs)}`)",
        f"- **Overall defect outputs**: `{all_s['outputs_with_any_defect']} / {all_s['count']}` (high-severity: `{all_s['outputs_with_high_defect']}`, needs_review: `{all_s['outputs_with_needs_review']}`)",
        f"- **Cross-model subset (excl. Kimi-on-Kimi)**: `{cross_s['outputs_with_any_defect']} / {cross_s['count']}` defect outputs (high-severity: `{cross_s['outputs_with_high_defect']}`)",
        f"- **Kimi self-review subset (marked separately)**: `{self_s['outputs_with_any_defect']} / {self_s['count']}` defect outputs (high-severity: `{self_s['outputs_with_high_defect']}`)",
        f"- **M6 misses with high-severity Kimi defect**: `{len(m6_miss_candidates)}`",
        f"- **H3-eligible candidates (`first_valid_round <= 3`, budget left >= 1, >=1 high defect)**: **`{len(h3_candidates)}`** (cross-model: `{catalog['h3_eligible_cross_model_count']}`)",
        "",
        "## 1. Per-Generator-Model Breakdown",
        "",
        "| Generator Model | Self-Review? | Audited | Clean | Any Defect | High Defect | Elem Def | Rel Def | Cons Def | Needs Review |",
        "| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for gm, s in sorted(by_gen_model.items()):
        sr = "YES (Kimi->Kimi)" if gm == PRESCREEN_MODEL else "no"
        cd = s["defect_findings_by_category"]
        md.append(
            f"| `{gm}` | {sr} | {s['count']} | {s['overall_verdicts'].get('clean', 0)} | "
            f"{s['outputs_with_any_defect']} | {s['outputs_with_high_defect']} | "
            f"{cd.get('element', 0)} | {cd.get('relation', 0)} | {cd.get('constraint', 0)} | "
            f"{s['outputs_with_needs_review']} |"
        )

    md.extend(["", "## 2. Top Defect Issue Types (All / Cross-Model)", "", "| Category::IssueType | Defect Count (All) |", "| :--- | ---: |"])
    for k, cnt in all_s["top_defect_issue_types"][:20]:
        md.append(f"| `{k}` | {cnt} |")

    md.extend(["", "## 3. Top Reviewable Semantic Issues & H3-Eligible Candidates (First 25, Cross-Model Prioritized)", ""])
    for idx, cand in enumerate(h3_candidates[:25], start=1):
        sr_tag = " [SELF-REVIEW KIMI]" if cand["self_review_kimi"] else ""
        md.append(
            f"### H3-{idx}. `{cand['generator_model']}` / `{cand['sample_id']}`{sr_tag} "
            f"(first_valid_r={cand['first_valid_round']}, rem_budget={cand['remaining_budget_after_first_valid']}, "
            f"Ent-F1={cand['entity_f1']}, Rel-F1={cand['relation_f1']}, M6_trig={cand['m6_triggered']})"
        )
        for f in cand["high_defects"][:3]:
            md.append(f"- **[{f['category']} / {f['issue_type']} / {f['severity']}]** `{f['verdict']}`")
            md.append(f"  - **Requirement quote**: {f['requirement_quote']}")
            md.append(f"  - **Source evidence**: {f['source_evidence']}")
            md.append(f"  - **Judgment**: {f['judgment']}")
        md.append("")

    (out_dir / "KIMI_SEMANTIC_PRESCREEN_323_REPORT.md").write_text("\n".join(md), encoding="utf-8")
    return catalog


async def run_prescreen(args: argparse.Namespace) -> None:
    items = load_323_valid_items()
    if args.limit is not None:
        items = items[: args.limit]
    out_dir: Path = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "kimi_prescreen_323.jsonl"

    done_by_key: dict[str, dict[str, Any]] = {}
    if jsonl_path.is_file():
        for line in jsonl_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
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
    print(f"Loaded {len(items)} valid items; already completed={len(items) - len(pending)}, pending={len(pending)}.")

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

        async def _run_one(it: dict[str, Any]) -> None:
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
                    temperature=1.0,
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
                "self_review_kimi": it["self_review_kimi"],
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
                if completed_now % 15 == 0 or completed_now == len(pending):
                    ok_n = sum(1 for r in done_by_key.values() if r.get("parse_ok"))
                    print(
                        f"  prescreen progress: {completed_now}/{len(pending)} new "
                        f"(total done={len(done_by_key)}/{len(items)}, parse_ok={ok_n})",
                        flush=True,
                    )

        try:
            await asyncio.gather(*(_run_one(it) for it in pending))
        finally:
            await client.aclose()

    final_records = [done_by_key[it["item_key"]] for it in items if it["item_key"] in done_by_key]
    catalog = generate_reports(final_records, out_dir)
    print(
        json.dumps(
            {
                "total_items": catalog["total_items"],
                "parsed_ok": catalog["parsed_ok"],
                "errors": catalog["errors"],
                "all_summary": {
                    k: catalog["all_summary"][k]
                    for k in ("count", "outputs_with_any_defect", "outputs_with_high_defect", "outputs_with_needs_review")
                },
                "h3_eligible_high_defect_count": catalog["h3_eligible_high_defect_count"],
                "h3_eligible_cross_model_count": catalog["h3_eligible_cross_model_count"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run Kimi blind semantic prescreen on 323 valid dev_diag outputs.")
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUT_DIR)
    p.add_argument("--concurrency", type=int, default=5)
    p.add_argument("--tpm-limit", type=int, default=400000)
    p.add_argument("--max-tokens", type=int, default=16384)
    p.add_argument("--timeout", type=float, default=600.0)
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--report-only", action="store_true", default=False)
    return p.parse_args()


if __name__ == "__main__":
    asyncio.run(run_prescreen(parse_args()))
