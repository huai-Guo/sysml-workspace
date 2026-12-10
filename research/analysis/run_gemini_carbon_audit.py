"""
Independent cross-vendor semantic audit using Google `gemini-4-carbon` with strict
one-by-one sequential execution and hard JPY budget enforcement (`<= 1590 JPY`).

Design & Safety Guarantees:
  - Reads API key strictly from environment variable `GEMINI_API_KEY` (never hardcoded
    or saved into any output artifact).
  - Strictly sequential (`1` sample at a time) with live per-call `usageMetadata`
    accounting (`promptTokenCount`, `candidatesTokenCount`, `thoughtsTokenCount`).
  - Conservative pricing model (`$4.00 / 1M` input, `$20.00 / 1M` output+thinking,
    conservative FX `1 USD = 165.0 JPY`) with hard stop BEFORE crossing `--max-budget-jpy`
    (default `1350.0 JPY`, leaving a `240 JPY` buffer under the `1590 JPY` ceiling).
  - Strictly blind input: passes ONLY the written specification and line-numbered
    candidate SysML v2 source (no generator model, no Kimi verdict, no reference model).
  - Stratified audit queue covering:
      1. Cross-model non-stub Kimi H3 defect candidates (`kimi_h3_cross_nonstub`)
      2. Kimi self-review controls (`kimi_self_flagged` + `kimi_self_clean_probe`)
      3. Cross-model Kimi `clean` miss-rate / equivalent-variant probes (`kimi_clean_miss_probe`)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import httpx

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend" / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))

DEV_DIAG_PATH = REPO_ROOT / "research" / "data" / "processed" / "split1_dev_diag.jsonl"
BASELINE_DIR = REPO_ROOT / "research" / "results" / "phase2_split1_diag"
KIMI_JSONL = REPO_ROOT / "research" / "results" / "rq1_open_coding" / "kimi_prescreen_323" / "kimi_prescreen_323.jsonl"
DEFAULT_OUT_DIR = REPO_ROOT / "research" / "results" / "rq1_open_coding" / "gemini_audit"

GEMINI_MODEL = "gemini-4-carbon"
GEMINI_ENDPOINT = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
AUDIT_PROMPT_VERSION = "gemini_carbon_independent_audit_v1"

# Official paid pricing for `gemini-4-carbon` ($4/1M input, $20/1M output+thinking)
INPUT_USD_PER_MTOK = 4.00
OUTPUT_USD_PER_MTOK = 20.00
CONSERVATIVE_JPY_PER_USD = 165.0
ABSOLUTE_HARD_CEILING_JPY = 1590.0

SYSTEM_INSTRUCTION = """You are an independent, authoritative OMG SysML v2 semantic auditor verifying whether a compiled-valid candidate SysML v2 model faithfully satisfies a written engineering specification.

You receive ONLY:
1. The written engineering specification.
2. The line-numbered compiled-valid candidate OMG SysML v2 source.

Evaluate strictly across three dimensions:
1. `element`: Explicitly specified components, parts, items, ports, states, actions, occurrences/snapshots/timeslices, requirements, or attributes that are omitted, stubbed out (empty shells / commented-out bodies), or modeled with the wrong SysML v2 construct kind.
2. `relation`: Explicitly specified connections, interfaces, flows (including directionality & payload), bindings, allocations, derivations, satisfaction/verification links, action performers (`perform`/`exhibit`), view/concern framing, connection-end multiplicities, or specific directed state transitions & control-flow nodes (`entry`, `merge` vs implicit `join`, `decide`, triggers/guards).
   - IMPORTANT: Accept legitimate semantically equivalent OMG SysML v2 idioms (e.g., an `interface def` with internal `flow` + `interface ... connect`, conjugated `~` ports, `dependency` for derivation, `then done;` for completion). Do NOT penalize naming/style differences when semantics match!
3. `constraint`: Explicitly specified quantitative/logical rules, bounds, or variation compatibility constraints left only in prose/comments/strings or left uncoupled from the actual modeled objects/behaviors. (Pure descriptive/traceability requirements without a formal mathematical/logical rule do NOT require `require constraint`.)

For EVERY finding:
- Cite a verbatim `requirement_quote` from the specification.
- Cite concrete `source_evidence` (exact line numbers `Lxx-Lyy` or explicit absence proof).
- Set `verdict` to `"confirmed_defect"` ONLY when the gap is unambiguous and no valid equivalent SysML v2 encoding is present; otherwise set `"needs_review"`.
- Set `m6_automatable`: `true` if a deterministic static/graph rule over Pilot semantic_model + AST could verify this defect class without an LLM, else `false`.
- Set `h3_fixable_in_1_round`: `true` if this defect can cleanly be fixed in a single focused SysML v2 completion round while preserving compilation and existing elements, else `false`.

Return ONLY a single valid JSON object inside ```json ... ``` matching this schema:
```json
{
  "overall_verdict": "clean" | "minor_issues" | "major_defects" | "needs_review",
  "h3_worthy": true | false,
  "summary": "1-2 sentence independent technical verdict",
  "findings": [
    {
      "category": "element" | "relation" | "constraint",
      "verdict": "confirmed_defect" | "needs_review",
      "severity": "high" | "medium" | "low",
      "defect_family": "short_snake_case_family_tag",
      "requirement_quote": "verbatim specification quote",
      "source_evidence": "exact line numbers / snippet or absence proof",
      "judgment": "concise technical rationale",
      "m6_automatable": true | false,
      "h3_fixable_in_1_round": true | false
    }
  ]
}
```"""


def _number_source_lines(source: str) -> str:
    lines = source.splitlines()
    width = max(3, len(str(len(lines))))
    return "\n".join(f"L{idx:0{width}d}: {line}" for idx, line in enumerate(lines, start=1))


def _compute_cost_jpy(usage: dict[str, Any], *, jpy_per_usd: float = CONSERVATIVE_JPY_PER_USD) -> dict[str, float | int]:
    prompt_toks = int(usage.get("promptTokenCount") or 0)
    cand_toks = int(usage.get("candidatesTokenCount") or 0)
    thought_toks = int(usage.get("thoughtsTokenCount") or 0)
    total_toks = int(usage.get("totalTokenCount") or 0)
    # Conservative billable output tokens: max(candidates + thoughts, total - prompt)
    billable_out = max(cand_toks + thought_toks, max(0, total_toks - prompt_toks))
    in_usd = (prompt_toks / 1_000_000.0) * INPUT_USD_PER_MTOK
    out_usd = (billable_out / 1_000_000.0) * OUTPUT_USD_PER_MTOK
    total_usd = in_usd + out_usd
    total_jpy = total_usd * jpy_per_usd
    return {
        "prompt_tokens": prompt_toks,
        "candidates_tokens": cand_toks,
        "thoughts_tokens": thought_toks,
        "billable_output_tokens": billable_out,
        "total_tokens": total_toks,
        "cost_usd": round(total_usd, 6),
        "cost_jpy": round(total_jpy, 4),
    }


def _parse_gemini_json(text: str) -> tuple[dict[str, Any] | None, str | None]:
    if not text or not text.strip():
        return None, "empty_text"
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.IGNORECASE | re.DOTALL)
    cand = fence.group(1) if fence else None
    if cand is None:
        s, e = text.find("{"), text.rfind("}")
        if s != -1 and e > s:
            cand = text[s : e + 1]
    if not cand:
        return None, "no_json_found"
    try:
        obj = json.loads(cand)
    except json.JSONDecodeError as exc:
        return None, f"json_decode_error: {exc}"
    if not isinstance(obj, dict) or not isinstance(obj.get("findings"), list):
        return None, "invalid_schema"
    norm_findings: list[dict[str, Any]] = []
    for f in obj["findings"]:
        if not isinstance(f, dict):
            continue
        cat = str(f.get("category") or "element").strip().lower()
        if cat not in {"element", "relation", "constraint"}:
            cat = "element"
        verd = str(f.get("verdict") or "needs_review").strip().lower()
        if verd not in {"confirmed_defect", "needs_review"}:
            verd = "needs_review"
        sev = str(f.get("severity") or "medium").strip().lower()
        if sev not in {"high", "medium", "low"}:
            sev = "medium"
        rq = str(f.get("requirement_quote") or "").strip()
        se = str(f.get("source_evidence") or "").strip()
        if verd == "confirmed_defect" and (not rq or not se):
            verd = "needs_review"
        norm_findings.append(
            {
                "category": cat,
                "verdict": verd,
                "severity": sev,
                "defect_family": re.sub(
                    r"[^a-z0-9_]+", "_", str(f.get("defect_family") or "unspecified").strip().lower()
                ).strip("_")
                or "unspecified",
                "requirement_quote": rq,
                "source_evidence": se,
                "judgment": str(f.get("judgment") or "").strip(),
                "m6_automatable": bool(f.get("m6_automatable")),
                "h3_fixable_in_1_round": bool(f.get("h3_fixable_in_1_round")),
            }
        )
    overall = str(obj.get("overall_verdict") or "needs_review").strip().lower()
    if overall not in {"clean", "minor_issues", "major_defects", "needs_review"}:
        overall = "needs_review"
    return {
        "overall_verdict": overall,
        "h3_worthy": bool(obj.get("h3_worthy")),
        "summary": str(obj.get("summary") or "").strip(),
        "findings": norm_findings,
    }, None


def build_stratified_audit_queue() -> list[dict[str, Any]]:
    """
    Build deterministic stratified audit queue (50 items total) covering:
      1. `kimi_h3_cross_nonstub` (all 34 cross-model non-stub H3 candidates flagged by Kimi)
      2. `kimi_self_flagged` (3 Kimi-on-Kimi non-stub flagged H3 candidates)
      3. `kimi_self_clean_probe` (3 Kimi-on-Kimi marked clean with lowest Rel-F1 to test self-review bias)
      4. `kimi_clean_miss_probe` (10 cross-model outputs marked clean by Kimi with lowest Ent/Rel-F1 to test miss rate)
    """
    prompts_by_sid: dict[str, str] = {}
    for ln in DEV_DIAG_PATH.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            row = json.loads(ln)
            prompts_by_sid[str(row["sample_id"])] = str(row["input"]["requirement_prompt"])

    sources_by_key: dict[str, str] = {}
    for md in sorted(BASELINE_DIR.iterdir()):
        f = md / "vanilla_gcr.jsonl"
        if not f.is_file():
            continue
        for ln in f.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            rec = json.loads(ln)
            if not rec.get("valid"):
                continue
            for rnd in reversed(rec.get("rounds") or []):
                if rnd.get("valid") and isinstance(rnd.get("source"), str) and rnd["source"].strip():
                    k = f"{rec.get('model') or md.name}::{rec['sample_id']}"
                    sources_by_key[k] = str(rnd["source"])
                    break

    kimi_rows = [json.loads(ln) for ln in KIMI_JSONL.read_text(encoding="utf-8").splitlines() if ln.strip()]
    queue: list[dict[str, Any]] = []
    seen_keys: set[str] = set()

    def _add(row: dict[str, Any], stratum: str) -> None:
        key = str(row["item_key"])
        if key in seen_keys or key not in sources_by_key:
            return
        seen_keys.add(key)
        src = sources_by_key[key]
        queue.append(
            {
                "item_key": key,
                "stratum": stratum,
                "generator_model": row["generator_model"],
                "sample_id": row["sample_id"],
                "self_review_kimi": bool(row["self_review_kimi"]),
                "first_valid_round": int(row["first_valid_round"]),
                "remaining_budget_after_first_valid": int(row["remaining_budget_after_first_valid"]),
                "entity_f1": float(row["entity_f1"]),
                "relation_f1": float(row["relation_f1"]),
                "kimi_overall_verdict": (row.get("parsed") or {}).get("overall_verdict"),
                "kimi_high_defect_count": sum(
                    1
                    for f in ((row.get("parsed") or {}).get("findings") or [])
                    if f.get("verdict") == "defect" and f.get("severity") == "high"
                ),
                "kimi_findings": (row.get("parsed") or {}).get("findings") or [],
                "requirement_prompt": prompts_by_sid[str(row["sample_id"])],
                "source": src,
                "source_sha256": hashlib.sha256(src.encode("utf-8")).hexdigest(),
            }
        )

    # Stratum 1: Cross-model non-stub H3 candidates flagged by Kimi (34 items)
    s1 = [
        r
        for r in kimi_rows
        if not r["self_review_kimi"]
        and r["remaining_budget_after_first_valid"] >= 1
        and float(r["entity_f1"]) >= 0.20
        and any(
            f.get("verdict") == "defect" and f.get("severity") == "high"
            for f in ((r.get("parsed") or {}).get("findings") or [])
        )
    ]
    s1.sort(key=lambda r: (-sum(1 for f in r["parsed"]["findings"] if f.get("verdict") == "defect" and f.get("severity") == "high"), -r["remaining_budget_after_first_valid"], r["entity_f1"], r["item_key"]))
    for r in s1:
        _add(r, "kimi_h3_cross_nonstub")

    # Stratum 2a: Kimi self-review non-stub flagged H3 candidates (3 items)
    s2a = [
        r
        for r in kimi_rows
        if r["self_review_kimi"]
        and r["remaining_budget_after_first_valid"] >= 1
        and float(r["entity_f1"]) >= 0.20
        and any(
            f.get("verdict") == "defect" and f.get("severity") == "high"
            for f in ((r.get("parsed") or {}).get("findings") or [])
        )
    ]
    s2a.sort(key=lambda r: (r["entity_f1"], r["item_key"]))
    for r in s2a:
        _add(r, "kimi_self_flagged")

    # Stratum 2b: Kimi self-review marked clean (3 lowest Rel-F1 non-stub items to probe self-leniency)
    s2b = [
        r
        for r in kimi_rows
        if r["self_review_kimi"]
        and (r.get("parsed") or {}).get("overall_verdict") == "clean"
        and float(r["entity_f1"]) >= 0.25
        and r["remaining_budget_after_first_valid"] >= 1
    ]
    s2b.sort(key=lambda r: (float(r["relation_f1"]), float(r["entity_f1"]), r["item_key"]))
    for r in s2b[:3]:
        _add(r, "kimi_self_clean_probe")

    # Stratum 3: Cross-model outputs Kimi marked clean (10 diverse non-stub low Rel-F1 items to probe miss rate)
    s3 = [
        r
        for r in kimi_rows
        if not r["self_review_kimi"]
        and (r.get("parsed") or {}).get("overall_verdict") == "clean"
        and float(r["entity_f1"]) >= 0.25
        and r["remaining_budget_after_first_valid"] >= 1
    ]
    s3.sort(key=lambda r: (float(r["relation_f1"]), float(r["entity_f1"]), r["item_key"]))
    seen_s3_sids: set[str] = set()
    added_s3 = 0
    for r in s3:
        if r["sample_id"] in seen_s3_sids:
            continue
        seen_s3_sids.add(str(r["sample_id"]))
        _add(r, "kimi_clean_miss_probe")
        added_s3 += 1
        if added_s3 >= 10:
            break

    return queue


def call_gemini_one(
    *,
    api_key: str,
    item: dict[str, Any],
    thinking_level: str,
    max_output_tokens: int,
    timeout: float,
) -> dict[str, Any]:
    numbered = _number_source_lines(item["source"])
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            f"## Written Engineering Specification\n\n{item['requirement_prompt'].strip()}\n\n"
                            f"## Candidate OMG SysML v2 Model\n\n```sysml\n{numbered}\n```\n\n"
                            "Return ONLY the JSON audit report."
                        )
                    }
                ],
            }
        ],
        "generationConfig": {
            "maxOutputTokens": max_output_tokens,
            "thinkingConfig": {"thinkingLevel": thinking_level},
        },
    }
    t0 = time.perf_counter()
    resp = httpx.post(
        GEMINI_ENDPOINT,
        headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
        json=payload,
        timeout=timeout,
    )
    lat_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    if resp.status_code != 200:
        return {
            "http_status": resp.status_code,
            "error": f"HTTP {resp.status_code}: {resp.text[:400]}",
            "latency_ms": lat_ms,
            "cost": _compute_cost_jpy({}),
            "parsed": None,
            "raw_text": None,
        }
    data = resp.json()
    usage = data.get("usageMetadata") or {}
    cost = _compute_cost_jpy(usage)
    candidates = data.get("candidates") or []
    parts = ((candidates[0].get("content") or {}).get("parts") or []) if candidates else []
    finish_reason = candidates[0].get("finishReason") if candidates else None
    text_parts = [str(p.get("text") or "") for p in parts if not p.get("thought")]
    raw_text = "\n".join(text_parts).strip()
    parsed, parse_err = _parse_gemini_json(raw_text)
    return {
        "http_status": 200,
        "finish_reason": finish_reason,
        "model_version": data.get("modelVersion"),
        "usage_metadata": usage,
        "cost": cost,
        "latency_ms": lat_ms,
        "parse_ok": parsed is not None,
        "error": parse_err,
        "parsed": parsed,
        "raw_text": None if parsed is not None else raw_text[:1000],
    }


def write_summary_report(records: list[dict[str, Any]], out_dir: Path) -> dict[str, Any]:
    ok_recs = [r for r in records if r.get("parse_ok")]
    total_jpy = round(sum(float((r.get("cost") or {}).get("cost_jpy") or 0.0) for r in records), 2)
    total_usd = round(sum(float((r.get("cost") or {}).get("cost_usd") or 0.0) for r in records), 4)

    by_stratum: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in ok_recs:
        by_stratum[str(r["stratum"])].append(r)

    stratum_stats: dict[str, Any] = {}
    for st, rows in sorted(by_stratum.items()):
        verdicts = Counter(r["parsed"]["overall_verdict"] for r in rows)
        confirmed_any = sum(
            1 for r in rows if any(f["verdict"] == "confirmed_defect" for f in r["parsed"]["findings"])
        )
        confirmed_high = sum(
            1
            for r in rows
            if any(f["verdict"] == "confirmed_defect" and f["severity"] == "high" for f in r["parsed"]["findings"])
        )
        h3_worthy = sum(1 for r in rows if r["parsed"].get("h3_worthy"))
        stratum_stats[st] = {
            "audited": len(rows),
            "verdicts": dict(verdicts),
            "gemini_confirmed_any_defect": confirmed_any,
            "gemini_confirmed_high_defect": confirmed_high,
            "gemini_h3_worthy": h3_worthy,
        }

    # Aggregate confirmed defect families & M6-automatable families
    fam_counts = Counter()
    m6_auto_counts = Counter()
    confirmed_h3_pool: list[dict[str, Any]] = []
    for r in ok_recs:
        conf_high = [
            f
            for f in r["parsed"]["findings"]
            if f["verdict"] == "confirmed_defect" and f["severity"] == "high"
        ]
        for f in r["parsed"]["findings"]:
            if f["verdict"] == "confirmed_defect":
                key = f"{f['category']}::{f['defect_family']}"
                fam_counts[key] += 1
                if f.get("m6_automatable"):
                    m6_auto_counts[key] += 1
        if conf_high and r["remaining_budget_after_first_valid"] >= 1:
            confirmed_h3_pool.append(
                {
                    "generator_model": r["generator_model"],
                    "sample_id": r["sample_id"],
                    "stratum": r["stratum"],
                    "first_valid_round": r["first_valid_round"],
                    "remaining_budget": r["remaining_budget_after_first_valid"],
                    "entity_f1": r["entity_f1"],
                    "relation_f1": r["relation_f1"],
                    "kimi_overall_verdict": r["kimi_overall_verdict"],
                    "gemini_overall_verdict": r["parsed"]["overall_verdict"],
                    "gemini_h3_worthy": r["parsed"]["h3_worthy"],
                    "confirmed_high_defects": conf_high,
                }
            )

    summary = {
        "verifier_model": GEMINI_MODEL,
        "prompt_version": AUDIT_PROMPT_VERSION,
        "pricing_assumptions": {
            "input_usd_per_mtok": INPUT_USD_PER_MTOK,
            "output_and_thinking_usd_per_mtok": OUTPUT_USD_PER_MTOK,
            "conservative_jpy_per_usd": CONSERVATIVE_JPY_PER_USD,
        },
        "total_calls_recorded": len(records),
        "parsed_ok": len(ok_recs),
        "cumulative_cost_usd": total_usd,
        "cumulative_cost_jpy_conservative": total_jpy,
        "avg_cost_jpy_per_call": round(total_jpy / max(1, len(records)), 2),
        "stratum_stats": stratum_stats,
        "top_confirmed_defect_families": fam_counts.most_common(25),
        "top_m6_automatable_families": m6_auto_counts.most_common(20),
        "confirmed_h3_pool_count": len(confirmed_h3_pool),
        "confirmed_h3_pool": confirmed_h3_pool,
    }

    (out_dir / "GEMINI_CARBON_AUDIT_SUMMARY.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    md = [
        f"# Independent Cross-Vendor Semantic Audit (`{GEMINI_MODEL}`)",
        "",
        f"- **Verifier model**: `{GEMINI_MODEL}` (strictly blind input: spec + line-numbered candidate SysML only; independent of both generator models and Kimi prescreen)",
        f"- **Audited**: `{len(records)}` calls (`parse_ok={len(ok_recs)}`)",
        f"- **Conservative cumulative cost**: **`¥{total_jpy:.2f} JPY`** (`${total_usd:.4f} USD` @ `165 JPY/USD`; avg `¥{summary['avg_cost_jpy_per_call']:.2f}/sample`, hard ceiling `¥1,590 JPY`)",
        f"- **Gemini-confirmed H3-eligible samples (`remaining_budget >= 1`, `>=1` confirmed high defect)**: **`{len(confirmed_h3_pool)}`**",
        "",
        "## 1. Stratum Breakdown (Kimi Prescreen vs Independent Gemini 4 Carbon)",
        "",
        "| Stratum | Audited | Gemini Clean | Gemini Confirmed Any Defect | Gemini Confirmed High Defect | Gemini `h3_worthy` |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for st, s in sorted(stratum_stats.items()):
        md.append(
            f"| `{st}` | {s['audited']} | {s['verdicts'].get('clean', 0)} | "
            f"{s['gemini_confirmed_any_defect']} | {s['gemini_confirmed_high_defect']} | {s['gemini_h3_worthy']} |"
        )

    md.extend(["", "## 2. Top Gemini-Confirmed Defect Families & M6 Automatability", "", "| Category::Family | Confirmed Count | M6 Automatable Count |", "| :--- | ---: | ---: |"])
    for fam, cnt in fam_counts.most_common(20):
        md.append(f"| `{fam}` | {cnt} | {m6_auto_counts.get(fam, 0)} |")

    md.extend(["", "## 3. Gemini-Confirmed H3 Candidate Shortlist", ""])
    for idx, c in enumerate(confirmed_h3_pool, start=1):
        md.append(
            f"### G-{idx}. `{c['generator_model']}` / `{c['sample_id']}` (`{c['stratum']}`, "
            f"first_valid_r={c['first_valid_round']}, rem_budget={c['remaining_budget']}, "
            f"Ent-F1={c['entity_f1']}, Kimi={c['kimi_overall_verdict']}, Gemini={c['gemini_overall_verdict']}, h3_worthy={c['gemini_h3_worthy']})"
        )
        for f in c["confirmed_high_defects"][:3]:
            md.append(
                f"- **[{f['category']} / {f['defect_family']}]** (m6_auto={f['m6_automatable']}, h3_1rnd={f['h3_fixable_in_1_round']})"
            )
            md.append(f"  - **Quote**: {f['requirement_quote']}")
            md.append(f"  - **Evidence**: {f['source_evidence']}")
            md.append(f"  - **Judgment**: {f['judgment']}")
        md.append("")

    (out_dir / "GEMINI_CARBON_AUDIT_REPORT.md").write_text("\n".join(md), encoding="utf-8")
    return summary


def main() -> None:
    p = argparse.ArgumentParser(description="Sequential budget-capped Gemini 4 Carbon semantic audit.")
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUT_DIR)
    p.add_argument("--thinking-level", choices=["LOW", "MEDIUM", "HIGH"], default="MEDIUM")
    p.add_argument("--max-output-tokens", type=int, default=8192)
    p.add_argument("--max-budget-jpy", type=float, default=1350.0)
    p.add_argument("--limit", type=int, default=None, help="Max NEW items to call in this invocation.")
    p.add_argument("--timeout", type=float, default=300.0)
    args = p.parse_args()

    if args.max_budget_jpy > ABSOLUTE_HARD_CEILING_JPY:
        raise ValueError(f"--max-budget-jpy ({args.max_budget_jpy}) exceeds absolute ceiling {ABSOLUTE_HARD_CEILING_JPY} JPY!")

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY environment variable.")

    out_dir: Path = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "gemini_audit_results.jsonl"

    queue = build_stratified_audit_queue()
    existing: dict[str, dict[str, Any]] = {}
    all_records: list[dict[str, Any]] = []
    if jsonl_path.is_file():
        for ln in jsonl_path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            obj = json.loads(ln)
            all_records.append(obj)
            if obj.get("parse_ok") and obj.get("item_key") and obj.get("prompt_version") == AUDIT_PROMPT_VERSION:
                existing[str(obj["item_key"])] = obj

    cumulative_jpy = sum(float((r.get("cost") or {}).get("cost_jpy") or 0.0) for r in all_records)
    max_observed_jpy = max((float((r.get("cost") or {}).get("cost_jpy") or 0.0) for r in all_records), default=0.0)
    pending = [it for it in queue if it["item_key"] not in existing]
    print(
        f"Queue={len(queue)} cached_ok={len(existing)} pending={len(pending)} "
        f"spent_so_far=¥{cumulative_jpy:.2f} / cap=¥{args.max_budget_jpy:.2f} JPY",
        flush=True,
    )

    called_this_run = 0
    for item in pending:
        if args.limit is not None and called_this_run >= args.limit:
            print(f"Reached --limit={args.limit}; stopping cleanly.", flush=True)
            break

        # Strict pre-call reserve check BEFORE sending the HTTP request!
        reserve_jpy = max(max_observed_jpy * 1.35, 60.0) if max_observed_jpy > 0 else 120.0
        if cumulative_jpy + reserve_jpy > args.max_budget_jpy:
            print(
                f"BUDGET GUARD STOP: cumulative=¥{cumulative_jpy:.2f} + reserve=¥{reserve_jpy:.2f} "
                f"> cap=¥{args.max_budget_jpy:.2f} JPY (ceiling ¥{ABSOLUTE_HARD_CEILING_JPY:.0f}). Stopping safely!",
                flush=True,
            )
            break

        res = call_gemini_one(
            api_key=api_key,
            item=item,
            thinking_level=args.thinking_level,
            max_output_tokens=args.max_output_tokens,
            timeout=args.timeout,
        )
        call_jpy = float((res.get("cost") or {}).get("cost_jpy") or 0.0)
        cumulative_jpy += call_jpy
        max_observed_jpy = max(max_observed_jpy, call_jpy)
        called_this_run += 1

        rec = {
            "item_key": item["item_key"],
            "stratum": item["stratum"],
            "verifier_model": GEMINI_MODEL,
            "prompt_version": AUDIT_PROMPT_VERSION,
            "thinking_level": args.thinking_level,
            "generator_model": item["generator_model"],
            "sample_id": item["sample_id"],
            "self_review_kimi": item["self_review_kimi"],
            "first_valid_round": item["first_valid_round"],
            "remaining_budget_after_first_valid": item["remaining_budget_after_first_valid"],
            "entity_f1": item["entity_f1"],
            "relation_f1": item["relation_f1"],
            "kimi_overall_verdict": item["kimi_overall_verdict"],
            "kimi_high_defect_count": item["kimi_high_defect_count"],
            "source_sha256": item["source_sha256"],
            **res,
        }
        all_records.append(rec)
        with jsonl_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

        cinfo = res["cost"]
        verd = (res.get("parsed") or {}).get("overall_verdict") if res.get("parse_ok") else f"ERR:{res.get('error')}"
        print(
            f"  [{called_this_run}] {item['item_key']} ({item['stratum']}) -> {verd} | "
            f"in={cinfo['prompt_tokens']} out={cinfo['candidates_tokens']} think={cinfo['thoughts_tokens']} | "
            f"cost=¥{call_jpy:.2f} | cum=¥{cumulative_jpy:.2f}/¥{args.max_budget_jpy:.0f} JPY ({res['latency_ms']}ms)",
            flush=True,
        )

    # Deduplicate latest ok record per item_key for summary (while counting ALL call costs!)
    latest_by_key: dict[str, dict[str, Any]] = {}
    for r in all_records:
        latest_by_key[str(r["item_key"])] = r
    summary = write_summary_report(all_records, out_dir)
    print(
        json.dumps(
            {
                "calls_this_run": called_this_run,
                "total_calls_recorded": summary["total_calls_recorded"],
                "parsed_ok": summary["parsed_ok"],
                "cumulative_cost_jpy_conservative": summary["cumulative_cost_jpy_conservative"],
                "avg_cost_jpy_per_call": summary["avg_cost_jpy_per_call"],
                "confirmed_h3_pool_count": summary["confirmed_h3_pool_count"],
                "stratum_stats": summary["stratum_stats"],
            },
            indent=2,
            ensure_ascii=False,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
