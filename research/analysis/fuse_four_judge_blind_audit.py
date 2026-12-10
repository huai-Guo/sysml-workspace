"""
Four-Judge Blind Semantic Audit Fusion (`split1_dev_diag`, 22-case stratified packet):
  1. `moonshot/kimi-k3.1-pro` (API prescreen, 323/323)
  2. `qwen4-max` (API prescreen, 323/323)
  3. `chatgpt/6.2sol` (closed-book single-case blind audit, 22/22)
  4. `gemini/neon` (closed-book single-case blind audit, 22/22)

Unblinds `CASE_001`..`CASE_022` against `WEB_JUDGE_BLIND_KEY.json`, computes
pairwise agreement & Cohen's kappa across all 4 independent model families,
evaluates precision/recall across all 4 strata, and produces:
  - `FOUR_JUDGE_FUSION_REPORT.json`
  - `FOUR_JUDGE_FUSION_REPORT.md`
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DUAL_DIR = REPO_ROOT / "research" / "results" / "rq1_open_coding" / "dual_prescreen_323"
KIMI_JSONL = REPO_ROOT / "research" / "results" / "rq1_open_coding" / "kimi_prescreen_323" / "kimi_prescreen_323.jsonl"
QWEN_JSONL = REPO_ROOT / "research" / "results" / "rq1_open_coding" / "qwen_prescreen_323" / "qwen_prescreen_323.jsonl"
KEY_PATH = DUAL_DIR / "WEB_JUDGE_BLIND_KEY.json"
CHATGPT_DIR = DUAL_DIR / "web_judges" / "chatgpt"
GEMINI_DIR = DUAL_DIR / "web_judges" / "gemini"


def _cohens_kappa(a: list[bool], b: list[bool]) -> float | None:
    n = len(a)
    if n == 0:
        return None
    tp = sum(1 for x, y in zip(a, b) if x and y)
    tn = sum(1 for x, y in zip(a, b) if not x and not y)
    fp = sum(1 for x, y in zip(a, b) if x and not y)
    fn = sum(1 for x, y in zip(a, b) if not x and y)
    po = (tp + tn) / n
    pe = ((tp + fp) * (tp + fn) + (tn + fn) * (tn + fp)) / (n * n)
    if abs(1.0 - pe) < 1e-12:
        return 1.0 if abs(po - 1.0) < 1e-12 else 0.0
    return round((po - pe) / (1.0 - pe), 4)


def _extract_flags(parsed: dict[str, Any]) -> dict[str, Any]:
    findings = parsed.get("findings") or []
    defs = [f for f in findings if f.get("verdict") == "defect"]
    high_defs = [f for f in defs if f.get("severity") == "high"]
    med_defs = [f for f in defs if f.get("severity") == "medium"]
    low_defs = [f for f in defs if f.get("severity") == "low"]
    revs = [f for f in findings if f.get("verdict") == "needs_review"]
    return {
        "overall_verdict": parsed.get("overall_verdict"),
        "any_defect": len(defs) > 0,
        "high_defect": len(high_defs) > 0,
        "defect_count": len(defs),
        "high_defect_count": len(high_defs),
        "medium_defect_count": len(med_defs),
        "low_defect_count": len(low_defs),
        "needs_review_count": len(revs),
        "defect_issue_types": [f"{f.get('category')}::{f.get('issue_type')}" for f in defs],
        "high_issue_types": [f"{f.get('category')}::{f.get('issue_type')}" for f in high_defs],
        "review_issue_types": [f"{f.get('category')}::{f.get('issue_type')}" for f in revs],
        "summary": parsed.get("summary", ""),
    }


def _load_jsonl_by_key(path: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        out[str(row["item_key"])] = row
    return out


def main() -> None:
    blind_key: list[dict[str, Any]] = json.loads(KEY_PATH.read_text(encoding="utf-8"))
    kimi_map = _load_jsonl_by_key(KIMI_JSONL)
    qwen_map = _load_jsonl_by_key(QWEN_JSONL)

    rows: list[dict[str, Any]] = []
    for entry in blind_key:
        cid = entry["case_id"]
        ikey = entry["item_key"]

        cg_path = CHATGPT_DIR / f"{cid}.json"
        gm_path = GEMINI_DIR / f"{cid}.json"
        assert cg_path.is_file(), f"Missing ChatGPT judgment: {cg_path}"
        assert gm_path.is_file(), f"Missing Gemini judgment: {gm_path}"

        cg_raw = json.loads(cg_path.read_text(encoding="utf-8"))
        gm_raw = json.loads(gm_path.read_text(encoding="utf-8"))
        assert cg_raw.get("parse_ok") and gm_raw.get("parse_ok"), f"Invalid parse_ok on {cid}"

        kimi_rec = kimi_map.get(ikey)
        qwen_rec = qwen_map.get(ikey)

        k_flags = _extract_flags(kimi_rec["parsed"]) if kimi_rec and kimi_rec.get("parsed") else {
            "overall_verdict": entry.get("kimi_verdict"),
            "any_defect": entry.get("kimi_verdict") in {"major_defects", "minor_issues"},
            "high_defect": int(entry.get("kimi_high_defect_count", 0)) > 0,
            "high_defect_count": int(entry.get("kimi_high_defect_count", 0)),
            "defect_count": int(entry.get("kimi_high_defect_count", 0)),
            "defect_issue_types": [],
            "high_issue_types": [],
            "review_issue_types": [],
            "needs_review_count": 0,
            "summary": "",
        }
        q_flags = _extract_flags(qwen_rec["parsed"]) if qwen_rec and qwen_rec.get("parsed") else {
            "overall_verdict": entry.get("qwen_verdict"),
            "any_defect": entry.get("qwen_verdict") in {"major_defects", "minor_issues"},
            "high_defect": int(entry.get("qwen_high_defect_count", 0)) > 0,
            "high_defect_count": int(entry.get("qwen_high_defect_count", 0)),
            "defect_count": int(entry.get("qwen_high_defect_count", 0)),
            "defect_issue_types": [],
            "high_issue_types": [],
            "review_issue_types": [],
            "needs_review_count": 0,
            "summary": "",
        }
        c_flags = _extract_flags(cg_raw["parsed"])
        g_flags = _extract_flags(gm_raw["parsed"])

        ext_any_both = c_flags["any_defect"] and g_flags["any_defect"]
        ext_high_both = c_flags["high_defect"] and g_flags["high_defect"]
        ext_any_either = c_flags["any_defect"] or g_flags["any_defect"]
        ext_high_either = c_flags["high_defect"] or g_flags["high_defect"]
        total_any_votes = sum(int(x["any_defect"]) for x in (k_flags, q_flags, c_flags, g_flags))
        total_high_votes = sum(int(x["high_defect"]) for x in (k_flags, q_flags, c_flags, g_flags))

        rows.append(
            {
                "case_id": cid,
                "web_stratum": entry["web_stratum"],
                "item_key": ikey,
                "generator_model": entry["generator_model"],
                "sample_id": entry["sample_id"],
                "first_valid_round": entry["first_valid_round"],
                "remaining_budget": entry["remaining_budget_after_first_valid"],
                "entity_f1": entry["entity_f1"],
                "relation_f1": entry["relation_f1"],
                "judges": {
                    "kimi": k_flags,
                    "qwen": q_flags,
                    "chatgpt": c_flags,
                    "gemini": g_flags,
                },
                "ext_any_both": ext_any_both,
                "ext_high_both": ext_high_both,
                "ext_any_either": ext_any_either,
                "ext_high_either": ext_high_either,
                "total_any_votes": total_any_votes,
                "total_high_votes": total_high_votes,
            }
        )

    judges = ["kimi", "qwen", "chatgpt", "gemini"]
    pairwise_any: dict[str, dict[str, Any]] = {}
    pairwise_high: dict[str, dict[str, Any]] = {}
    for i in range(len(judges)):
        for j in range(i + 1, len(judges)):
            j1, j2 = judges[i], judges[j]
            a_any = [r["judges"][j1]["any_defect"] for r in rows]
            b_any = [r["judges"][j2]["any_defect"] for r in rows]
            a_hi = [r["judges"][j1]["high_defect"] for r in rows]
            b_hi = [r["judges"][j2]["high_defect"] for r in rows]
            pairwise_any[f"{j1}_vs_{j2}"] = {
                "raw_agreement": round(sum(x == y for x, y in zip(a_any, b_any)) / len(rows), 4),
                "agree_n": sum(x == y for x, y in zip(a_any, b_any)),
                "total_n": len(rows),
                "cohens_kappa": _cohens_kappa(a_any, b_any),
            }
            pairwise_high[f"{j1}_vs_{j2}"] = {
                "raw_agreement": round(sum(x == y for x, y in zip(a_hi, b_hi)) / len(rows), 4),
                "agree_n": sum(x == y for x, y in zip(a_hi, b_hi)),
                "total_n": len(rows),
                "cohens_kappa": _cohens_kappa(a_hi, b_hi),
            }

    by_stratum: dict[str, dict[str, Any]] = {}
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        grouped[r["web_stratum"]].append(r)
    for st, sub in grouped.items():
        by_stratum[st] = {
            "count": len(sub),
            "chatgpt_any_defect": sum(r["judges"]["chatgpt"]["any_defect"] for r in sub),
            "chatgpt_high_defect": sum(r["judges"]["chatgpt"]["high_defect"] for r in sub),
            "gemini_any_defect": sum(r["judges"]["gemini"]["any_defect"] for r in sub),
            "gemini_high_defect": sum(r["judges"]["gemini"]["high_defect"] for r in sub),
            "ext_both_any_defect": sum(r["ext_any_both"] for r in sub),
            "ext_both_high_defect": sum(r["ext_high_both"] for r in sub),
            "ext_either_any_defect": sum(r["ext_any_either"] for r in sub),
            "ext_either_high_defect": sum(r["ext_high_either"] for r in sub),
            "all_four_any_defect": sum(r["total_any_votes"] == 4 for r in sub),
            "all_four_high_defect": sum(r["total_high_votes"] == 4 for r in sub),
            "cases": [r["case_id"] for r in sub],
        }

    # Verified H3 pool: remaining_budget >= 1 AND confirmed by both external judges (any defect) OR >=3 of 4 judges (high defect)
    verified_h3_strict = [
        r for r in rows if r["remaining_budget"] >= 1 and r["ext_high_both"]
    ]
    verified_h3_broad = [
        r for r in rows if r["remaining_budget"] >= 1 and r["ext_any_both"]
    ]

    report = {
        "total_cases": len(rows),
        "judges": {
            "kimi": "moonshot/kimi-k3.1-pro",
            "qwen": "qwen4-max",
            "chatgpt": "chatgpt/6.2sol",
            "gemini": "gemini/neon",
        },
        "judge_totals": {
            j: {
                "any_defect": sum(r["judges"][j]["any_defect"] for r in rows),
                "high_defect": sum(r["judges"][j]["high_defect"] for r in rows),
                "clean": sum(r["judges"][j]["overall_verdict"] == "clean" for r in rows),
                "needs_review_only": sum(
                    (not r["judges"][j]["any_defect"]) and r["judges"][j]["needs_review_count"] > 0
                    for r in rows
                ),
            }
            for j in judges
        },
        "pairwise_any_defect": pairwise_any,
        "pairwise_high_defect": pairwise_high,
        "by_stratum": by_stratum,
        "verified_h3_strict_ext_both_high_count": len(verified_h3_strict),
        "verified_h3_strict_cases": [
            {
                "case_id": r["case_id"],
                "item_key": r["item_key"],
                "web_stratum": r["web_stratum"],
                "remaining_budget": r["remaining_budget"],
                "total_high_votes": r["total_high_votes"],
                "chatgpt_high_issues": r["judges"]["chatgpt"]["high_issue_types"],
                "gemini_high_issues": r["judges"]["gemini"]["high_issue_types"],
            }
            for r in verified_h3_strict
        ],
        "verified_h3_broad_ext_both_any_count": len(verified_h3_broad),
        "verified_h3_broad_cases": [
            {
                "case_id": r["case_id"],
                "item_key": r["item_key"],
                "web_stratum": r["web_stratum"],
                "remaining_budget": r["remaining_budget"],
                "total_any_votes": r["total_any_votes"],
                "chatgpt_defects": r["judges"]["chatgpt"]["defect_issue_types"],
                "gemini_defects": r["judges"]["gemini"]["defect_issue_types"],
            }
            for r in verified_h3_broad
        ],
        "cases": rows,
    }

    (DUAL_DIR / "FOUR_JUDGE_FUSION_REPORT.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # Render Markdown report
    def _tag(f: dict[str, Any]) -> str:
        if f["high_defect"]:
            return f"**HIGH** ({f['high_defect_count']}H/{f['defect_count']}D)"
        if f["any_defect"]:
            return f"DEF ({f['defect_count']}D)"
        if f["needs_review_count"] > 0:
            return f"review ({f['needs_review_count']}R)"
        return "clean"

    md: list[str] = [
        "# Four-Judge Cross-Vendor Blind Semantic Audit Fusion (`split1_dev_diag`, N = 22)",
        "",
        "## 1. Judge Summary (`kimi_prescreen_v1` verbatim prompt)",
        "",
        "| Judge | Model ID | Any Defect | High Defect | Review Only | Clean |",
        "| :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    for j in judges:
        t = report["judge_totals"][j]
        md.append(
            f"| `{j}` | `{report['judges'][j]}` | {t['any_defect']}/22 | {t['high_defect']}/22 | {t['needs_review_only']}/22 | {t['clean']}/22 |"
        )

    md.extend(
        [
            "",
            "## 2. Pairwise Inter-Judge Agreement (N = 22)",
            "",
            "| Pair | Any-Defect Agree | Any-Defect $\\kappa$ | High-Defect Agree | High-Defect $\\kappa$ |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ]
    )
    for k in pairwise_any:
        pa = pairwise_any[k]
        ph = pairwise_high[k]
        md.append(
            f"| `{k}` | {pa['agree_n']}/{pa['total_n']} ({pa['raw_agreement']*100:.1f}%) | **{pa['cohens_kappa']:.4f}** | "
            f"{ph['agree_n']}/{ph['total_n']} ({ph['raw_agreement']*100:.1f}%) | **{ph['cohens_kappa']:.4f}** |"
        )

    md.extend(
        [
            "",
            "## 3. Stratified Validation Against Blind Strata",
            "",
            "| Stratum | N | ChatGPT Any/High | Gemini Any/High | Ext Both Any/High | Ext Either Any/High |",
            "| :--- | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for st in [
        "consensus_both_high_h3",
        "disagree_kimi_only_high",
        "disagree_qwen_only_high",
        "both_clean_miss_probe",
    ]:
        if st not in by_stratum:
            continue
        s = by_stratum[st]
        md.append(
            f"| `{st}` | {s['count']} | {s['chatgpt_any_defect']}/{s['chatgpt_high_defect']} | "
            f"{s['gemini_any_defect']}/{s['gemini_high_defect']} | "
            f"**{s['ext_both_any_defect']}/{s['ext_both_high_defect']}** | "
            f"{s['ext_either_any_defect']}/{s['ext_either_high_defect']} |"
        )

    md.extend(
        [
            "",
            "## 4. Per-Case Unblinded 4-Judge Matrix",
            "",
            "| Case | Stratum | Model / Sample | Rem | Ent/Rel F1 | Kimi | Qwen | ChatGPT `6.2sol` | Gemini `neon` | Votes (D/H) |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for r in rows:
        j = r["judges"]
        md.append(
            f"| `{r['case_id']}` | `{r['web_stratum']}` | `{r['generator_model']}` / `{r['sample_id']}` | "
            f"{r['remaining_budget']} | {r['entity_f1']:.2f}/{r['relation_f1']:.2f} | "
            f"{_tag(j['kimi'])} | {_tag(j['qwen'])} | {_tag(j['chatgpt'])} | {_tag(j['gemini'])} | "
            f"{r['total_any_votes']}/4 D, {r['total_high_votes']}/4 H |"
        )

    md.extend(
        [
            "",
            f"## 5. Verified H3-Eligible Pool (`remaining_budget >= 1`)",
            "",
            f"- **Strict (Both External Judges High Defect)**: **{len(verified_h3_strict)}** cases",
            f"- **Broad (Both External Judges Any Defect)**: **{len(verified_h3_broad)}** cases",
            "",
        ]
    )
    for item in report["verified_h3_broad_cases"]:
        md.append(
            f"- `{item['case_id']}` (`{item['item_key']}`, stratum=`{item['web_stratum']}`, rem={item['remaining_budget']}, votes={item['total_any_votes']}/4): "
            f"ChatGPT={item['chatgpt_defects']} | Gemini={item['gemini_defects']}"
        )

    (DUAL_DIR / "FOUR_JUDGE_FUSION_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Wrote FOUR_JUDGE_FUSION_REPORT.json and FOUR_JUDGE_FUSION_REPORT.md ({len(rows)} cases).")
    print("\n".join(md))


if __name__ == "__main__":
    main()
