"""Unseal and compute H2b 38-pair Lossless V2 Dual-Blind Analysis (ChatGPT vs Gemini).

Reads the completed lossless blind responses (`responses_chatgpt/`, `responses_gemini/`)
and their independent sealed keys (`private_key_chatgpt.json`, `private_key_gemini.json`)
from the external local review directory, canonicalizes A/B ratings back to
`before` vs `candidate` (`candidate_better`, `before_better`, `equal`, `mixed`, `unknown`, `NA`),
computes exact agreement, Cohen's kappa, Gwet's AC1, per-stratum directional outcomes,
and writes reproducible summary artifacts into `research/results/phase3_thesis_agent/h2b_dual_blind_review/`.
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REVIEW_DIR = Path(r"C:\Users\gjy\Documents\ChatGPT\sysml\review-local\lossless_v2\h2b_38_lossless")
OUT_DIR = ROOT / "research/results/phase3_thesis_agent/h2b_dual_blind_review"
DIMS = ("elements", "relations", "constraints", "behavior")
CANON_LABELS = ("candidate_better", "before_better", "equal", "mixed", "unknown", "NA")


def canonicalize(raw_label: str, candidate_letter: str) -> str:
    s = str(raw_label).strip()
    if s in {"A", "B"}:
        return "candidate_better" if s == candidate_letter else "before_better"
    if s in {"equal", "mixed", "unknown", "NA"}:
        return s
    raise ValueError(f"Unexpected rating label: {raw_label!r}")


def cohen_kappa(y1: list[str], y2: list[str]) -> float | None:
    n = len(y1)
    if n == 0:
        return None
    po = sum(a == b for a, b in zip(y1, y2)) / n
    c1, c2 = Counter(y1), Counter(y2)
    cats = set(c1) | set(c2)
    pe = sum((c1[c] / n) * (c2[c] / n) for c in cats)
    if abs(1.0 - pe) < 1e-12:
        return 1.0 if abs(po - 1.0) < 1e-12 else 0.0
    return (po - pe) / (1.0 - pe)


def gwet_ac1(y1: list[str], y2: list[str], *, categories: tuple[str, ...] | None = None) -> float | None:
    n = len(y1)
    if n == 0:
        return None
    po = sum(a == b for a, b in zip(y1, y2)) / n
    cats = list(categories) if categories is not None else sorted(set(y1) | set(y2))
    q = len(cats)
    if q <= 1:
        return 1.0
    c1, c2 = Counter(y1), Counter(y2)
    pe = sum(((c1[c] + c2[c]) / (2.0 * n)) * (1.0 - (c1[c] + c2[c]) / (2.0 * n)) for c in cats) / (q - 1)
    if abs(1.0 - pe) < 1e-12:
        return 1.0 if abs(po - 1.0) < 1e-12 else 0.0
    return (po - pe) / (1.0 - pe)


def pair_overall_verdict(dim_map: dict[str, str]) -> str:
    """Summarize 4 canonical dimension ratings into a single pair-level verdict (never canceling gain vs loss)."""
    vals = {dim_map[d] for d in DIMS if dim_map[d] != "NA"}
    if not vals:
        return "all_NA"
    if "mixed" in vals or ("candidate_better" in vals and "before_better" in vals):
        return "mixed"
    if "before_better" in vals:
        return "before_better"
    if "candidate_better" in vals:
        return "candidate_better"
    if "unknown" in vals:
        return "unknown"
    return "equal"


def verify_canary_against_prompt(prompt_text: str, canary_readback: dict[str, Any] | None) -> dict[str, Any]:
    """Independently verify `sample_asterisk_line` verbatim against the actual prompt file."""
    cb = canary_readback or {}
    quote = str(cb.get("sample_asterisk_line") or "").strip()
    saw_wc = bool(cb.get("saw_wildcard_import_intact"))
    code_part = prompt_text.split("~~~sysml", 1)[1] if "~~~sysml" in prompt_text else prompt_text
    star_lines = [ln.strip() for ln in code_part.splitlines() if ln.startswith("L") and "*" in ln]
    has_star = bool(star_lines)
    has_wildcard = "::*" in code_part

    if not has_star:
        exact = quote == "NONE"
        ignore_space = quote.upper() == "NONE"
        star_ok = exact
    else:
        exact = quote in star_lines
        norm_quote = " ".join(quote.split())
        norm_lines = {" ".join(ln.split()) for ln in star_lines}
        ignore_space = norm_quote in norm_lines
        star_ok = "*" in quote

    return {
        "has_star_in_prompt": has_star,
        "wildcard_bool_match": saw_wc == has_wildcard,
        "exact_quote_match": exact,
        "quote_ignore_spacing_match": ignore_space,
        "asterisk_present_in_quote": star_ok,
        "formatting_only_diff": bool(has_star and star_ok and not exact),
        "asterisk_missing_in_quote": bool(has_star and not star_ok),
        "sample_asterisk_line": quote,
    }


def load_rater(rater: str) -> dict[str, dict[str, Any]]:
    key_map = json.loads((REVIEW_DIR / f"private_key_{rater}.json").read_text(encoding="utf-8"))
    resp_dir = REVIEW_DIR / f"responses_{rater}"
    prompt_dir = REVIEW_DIR / f"prompts_{rater}"
    by_old_pair: dict[str, dict[str, Any]] = {}
    for pid, meta in sorted(key_map.items()):
        rf = resp_dir / f"{pid}.json"
        if not rf.exists():
            raise FileNotFoundError(f"Missing response: {rf}")
        rec = json.loads(rf.read_text(encoding="utf-8"))
        ptext = (prompt_dir / f"{pid}.txt").read_text(encoding="utf-8")
        canary_check = verify_canary_against_prompt(ptext, rec.get("canary_readback"))
        cand_letter = meta["candidate_letter"]
        canon = {d: canonicalize(rec[d], cand_letter) for d in DIMS}
        old_id = meta["old_pair_id"]
        by_old_pair[old_id] = {
            "v2_id": pid,
            "old_pair_id": old_id,
            "meta": meta,
            "raw": rec,
            "canon": canon,
            "overall": pair_overall_verdict(canon),
            "canary_check": canary_check,
            "canary_verified": canary_check["exact_quote_match"],
            "saw_wildcard_import_intact": bool((rec.get("canary_readback") or {}).get("saw_wildcard_import_intact")),
            "sample_asterisk_line": canary_check["sample_asterisk_line"],
        }
    return by_old_pair


def main() -> None:
    cg = load_rater("chatgpt")
    gm = load_rater("gemini")
    assert set(cg) == set(gm) and len(cg) == 38, f"Expected 38 matching pairs, got cg={len(cg)}, gm={len(gm)}"

    # Cross-check metadata alignment
    paired_rows: list[dict[str, Any]] = []
    all_cg, all_gm = [], []
    by_dim_cg: dict[str, list[str]] = defaultdict(list)
    by_dim_gm: dict[str, list[str]] = defaultdict(list)
    overall_cg, overall_gm = [], []
    by_stratum: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for old_id in sorted(cg):
        c, g = cg[old_id], gm[old_id]
        mc, mg = c["meta"], g["meta"]
        assert mc["sample"] == mg["sample"] and mc["stratum"] == mg["stratum"] and mc["model"] == mg["model"]
        overall_cg.append(c["overall"])
        overall_gm.append(g["overall"])

        row: dict[str, Any] = {
            "old_pair_id": old_id,
            "chatgpt_v2_id": c["v2_id"],
            "gemini_v2_id": g["v2_id"],
            "sample": mc["sample"],
            "model": mc["model"],
            "arm": mc["arm"],
            "round": mc["round"],
            "stratum": mc["stratum"],
            "guard_on_decision": mc.get("on"),
            "guard_off_decision": mc.get("off"),
            "had_v1_asterisk_anomaly": bool(mc.get("had_round1_asterisk_anomaly")),
            "chatgpt_canary_ok": c["canary_verified"],
            "gemini_canary_ok": g["canary_verified"],
            "chatgpt_overall": c["overall"],
            "gemini_overall": g["overall"],
            "overall_agree": c["overall"] == g["overall"],
        }
        dim_disagrees = []
        for d in DIMS:
            vc, vg = c["canon"][d], g["canon"][d]
            all_cg.append(vc)
            all_gm.append(vg)
            by_dim_cg[d].append(vc)
            by_dim_gm[d].append(vg)
            row[f"chatgpt_{d}"] = vc
            row[f"gemini_{d}"] = vg
            row[f"agree_{d}"] = vc == vg
            if vc != vg:
                dim_disagrees.append(f"{d}:{vc}/{vg}")
        row["disagree_dims"] = "; ".join(dim_disagrees)
        paired_rows.append(row)
        by_stratum[mc["stratum"]].append(row)

    # Compute agreement metrics (disclosing both fixed-category q=6 and observed-category q_obs AC1)
    def _metrics(y1: list[str], y2: list[str], *, fixed_cats: tuple[str, ...] = CANON_LABELS) -> dict[str, Any]:
        agree = sum(a == b for a, b in zip(y1, y2))
        n = len(y1)
        obs_cats = sorted(set(y1) | set(y2))
        return {
            "n": n,
            "agree": agree,
            "exact_agreement": round(agree / n, 4) if n else None,
            "cohen_kappa": round(cohen_kappa(y1, y2), 4) if n else None,
            "gwet_ac1_fixed_q": round(gwet_ac1(y1, y2, categories=fixed_cats), 4) if n else None,
            "gwet_ac1_fixed_q_count": len(fixed_cats),
            "gwet_ac1_observed_q": round(gwet_ac1(y1, y2, categories=None), 4) if n else None,
            "gwet_ac1_observed_q_count": len(obs_cats),
        }

    # Non-NA directional/applicable cells
    non_na_pairs = [(a, b) for a, b in zip(all_cg, all_gm) if a != "NA" or b != "NA"]
    both_non_na = [(a, b) for a, b in zip(all_cg, all_gm) if a != "NA" and b != "NA"]
    strict_dir_conflicts = sum(
        (a == "candidate_better" and b == "before_better") or (a == "before_better" and b == "candidate_better")
        for a, b in zip(all_cg, all_gm)
    )
    overall_dir_conflicts = sum(
        (a == "candidate_better" and b == "before_better") or (a == "before_better" and b == "candidate_better")
        for a, b in zip(overall_cg, overall_gm)
    )

    stratum_summary: dict[str, Any] = {}
    for st, rows in sorted(by_stratum.items()):
        c_ov = Counter(r["chatgpt_overall"] for r in rows)
        g_ov = Counter(r["gemini_overall"] for r in rows)
        joint_ov = Counter(r["chatgpt_overall"] for r in rows if r["chatgpt_overall"] == r["gemini_overall"])
        stratum_summary[st] = {
            "n_pairs": len(rows),
            "overall_exact_agree": sum(1 for r in rows if r["overall_agree"]),
            "chatgpt_overall_counts": dict(sorted(c_ov.items())),
            "gemini_overall_counts": dict(sorted(g_ov.items())),
            "unanimous_overall_counts": dict(sorted(joint_ov.items())),
        }

    followups = sorted(
        g["v2_id"] for g in gm.values()
        if g["raw"].get("review_selection") == "opposite_overall_verdict"
    )
    readback_followups = sorted(
        g["v2_id"] for g in gm.values()
        if g["raw"].get("review_selection") == "asterisk_readback"
    )
    opposite_pairs = sum(
        any({row[f"chatgpt_{d}"], row[f"gemini_{d}"]} == {"candidate_better", "before_better"}
            for d in DIMS)
        for row in paired_rows
    )
    cg_checks = [c["canary_check"] for c in cg.values()]
    gm_checks = [g["canary_check"] for g in gm.values()]
    summary = {
        "n_pairs": 38,
        "n_cells": len(all_cg),
        "canary_audit": {
            "chatgpt_exact_quote_match": sum(1 for x in cg_checks if x["exact_quote_match"]),
            "chatgpt_ignore_spacing_match": sum(1 for x in cg_checks if x["quote_ignore_spacing_match"]),
            "chatgpt_asterisk_missing_ids": sorted(c["v2_id"] for c in cg.values() if c["canary_check"]["asterisk_missing_in_quote"]),
            "chatgpt_formatting_diff_ids": sorted(c["v2_id"] for c in cg.values() if c["canary_check"]["formatting_only_diff"]),
            "chatgpt_wildcard_bool_match": sum(1 for x in cg_checks if x["wildcard_bool_match"]),
            "gemini_exact_quote_match": sum(1 for x in gm_checks if x["exact_quote_match"]),
            "gemini_ignore_spacing_match": sum(1 for x in gm_checks if x["quote_ignore_spacing_match"]),
            "gemini_asterisk_missing_ids": sorted(g["v2_id"] for g in gm.values() if g["canary_check"]["asterisk_missing_in_quote"]),
            "gemini_formatting_diff_ids": sorted(g["v2_id"] for g in gm.values() if g["canary_check"]["formatting_only_diff"]),
            "gemini_wildcard_bool_match": sum(1 for x in gm_checks if x["wildcard_bool_match"]),
            "note": (
                "Independently recomputed verbatim against each prompt file (never trusting stored canary_verified flags). "
                "A matching quote verifies the selected example only."
            ),
        },
        "cell_level_all_152": _metrics(all_cg, all_gm),
        "cell_level_any_non_na": _metrics([a for a, _ in non_na_pairs], [b for _, b in non_na_pairs]),
        "cell_level_both_non_na": _metrics([a for a, _ in both_non_na], [b for _, b in both_non_na], fixed_cats=("candidate_better", "before_better", "equal", "mixed", "unknown")),
        "strict_opposite_direction_cells": strict_dir_conflicts,
        "by_dimension": {d: _metrics(by_dim_cg[d], by_dim_gm[d]) for d in DIMS},
        "pair_level_overall": {
            **_metrics(overall_cg, overall_gm, fixed_cats=("candidate_better", "before_better", "equal", "mixed", "unknown")),
            "strict_opposite_direction_pairs": overall_dir_conflicts,
            "chatgpt_counts": dict(sorted(Counter(overall_cg).items())),
            "gemini_counts": dict(sorted(Counter(overall_gm).items())),
            "unanimous_counts": dict(sorted(Counter(a for a, b in zip(overall_cg, overall_gm) if a == b).items())),
        },
        "by_stratum": stratum_summary,
        "gemini_followups_after_opposite_verdict": followups,
        "gemini_followups_after_readback_issue": readback_followups,
        "pairs_with_opposite_dimension": opposite_pairs,
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_DIR / "H2B_LOSSLESS_V2_PAIRED_RATINGS.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(paired_rows[0].keys()))
        w.writeheader()
        w.writerows(paired_rows)

    (OUT_DIR / "H2B_LOSSLESS_V2_SUMMARY.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    ca = summary["canary_audit"]
    lines = [
        "# H2b 38-Pair Lossless V2 Dual-Blind Review Report (ChatGPT vs Gemini)",
        "",
        "## 1. Delivery-Chain & Blinding Integrity (Independently Recomputed Against Prompts)",
        "",
        "- Each of the 38 pairs contributes one rating per judge. Pair order and A/B orientation were randomized separately for ChatGPT and Gemini.",
        *([f"- Gemini follow-ups replaced the ratings for {len(followups)} pairs selected because the judges preferred opposite versions ({', '.join(followups)}). Agreement describes this updated set, which includes targeted reassessments."] if followups else []),
        *([f"- Gemini follow-ups for missing asterisks in saved quotes replaced the ratings for {', '.join(readback_followups)}. Each pair still contributes once."] if readback_followups else []),
        f"- **ChatGPT verbatim quote verification**: `{ca['chatgpt_exact_quote_match']} / 38` exact match (`{ca['chatgpt_ignore_spacing_match']} / 38` ignoring whitespace), `{len(ca['chatgpt_asterisk_missing_ids'])}` missing `*`, `{len(ca['chatgpt_formatting_diff_ids'])}` formatting-only diffs (`{', '.join(ca['chatgpt_formatting_diff_ids']) or 'none'}` — all preserve `*`), wildcard boolean match `{ca['chatgpt_wildcard_bool_match']} / 38`.",
        f"- **Gemini verbatim quote verification**: `{ca['gemini_exact_quote_match']} / 38` exact match (`{ca['gemini_ignore_spacing_match']} / 38` ignoring whitespace), **`{len(ca['gemini_asterisk_missing_ids'])}` readbacks missing `*`** (`{', '.join(ca['gemini_asterisk_missing_ids']) or 'none'}`), wildcard boolean match `{ca['gemini_wildcard_bool_match']} / 38`. This check covers the selected quotes and wildcard indicators only.",
        "",
        "## 2. Inter-Rater Reliability (Canonicalized to `before` vs `candidate`)",
        "",
        "> Note: Agreement reflects stratified model-judge consistency, NOT ground-truth accuracy. Gwet's AC1 is reported under BOTH fixed full label space (`q=6` or `q=5` non-NA) and subset-observed categories (`q_obs`).",
        "",
        "| Scope | N | Exact Agree | Agreement | Cohen's κ | Gwet's AC1 (fixed `q`) | Gwet's AC1 (`q_obs`) |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| **All 4 dimensions (152 cells)** | {summary['cell_level_all_152']['n']} | {summary['cell_level_all_152']['agree']} | {summary['cell_level_all_152']['exact_agreement']:.4f} | {summary['cell_level_all_152']['cohen_kappa']:.4f} | {summary['cell_level_all_152']['gwet_ac1_fixed_q']:.4f} (q={summary['cell_level_all_152']['gwet_ac1_fixed_q_count']}) | {summary['cell_level_all_152']['gwet_ac1_observed_q']:.4f} (q={summary['cell_level_all_152']['gwet_ac1_observed_q_count']}) |",
        f"| Non-NA cells (either rater ≠ NA) | {summary['cell_level_any_non_na']['n']} | {summary['cell_level_any_non_na']['agree']} | {summary['cell_level_any_non_na']['exact_agreement']:.4f} | {summary['cell_level_any_non_na']['cohen_kappa']:.4f} | {summary['cell_level_any_non_na']['gwet_ac1_fixed_q']:.4f} (q={summary['cell_level_any_non_na']['gwet_ac1_fixed_q_count']}) | {summary['cell_level_any_non_na']['gwet_ac1_observed_q']:.4f} (q={summary['cell_level_any_non_na']['gwet_ac1_observed_q_count']}) |",
        f"| Both-applicable cells (both ≠ NA) | {summary['cell_level_both_non_na']['n']} | {summary['cell_level_both_non_na']['agree']} | {summary['cell_level_both_non_na']['exact_agreement']:.4f} | {summary['cell_level_both_non_na']['cohen_kappa']:.4f} | {summary['cell_level_both_non_na']['gwet_ac1_fixed_q']:.4f} (q={summary['cell_level_both_non_na']['gwet_ac1_fixed_q_count']}) | {summary['cell_level_both_non_na']['gwet_ac1_observed_q']:.4f} (q={summary['cell_level_both_non_na']['gwet_ac1_observed_q_count']}) |",
        f"| **Pair-level overall verdict (38 pairs)** | {summary['pair_level_overall']['n']} | {summary['pair_level_overall']['agree']} | {summary['pair_level_overall']['exact_agreement']:.4f} | {summary['pair_level_overall']['cohen_kappa']:.4f} | {summary['pair_level_overall']['gwet_ac1_fixed_q']:.4f} (q={summary['pair_level_overall']['gwet_ac1_fixed_q_count']}) | {summary['pair_level_overall']['gwet_ac1_observed_q']:.4f} (q={summary['pair_level_overall']['gwet_ac1_observed_q_count']}) |",
        "",
        f"- **Strict opposite-direction conflicts (`candidate_better` vs `before_better`)**: `{strict_dir_conflicts} / 152` cells (`{overall_dir_conflicts} / 38` pairs). {opposite_pairs} pairs have at least one opposite-direction dimension.",
        "- **Pilot 0.63.1 factual cross-check on opposite-direction pairs**: `PAIR_030` (`H2BV2_006`, `dev_src04_067`) and `PAIR_011` (`H2BV2_021`, `dev_src04_007`) contain confirmed Pilot 0.63.1 static-typing errors in the candidate despite Gemini rating typing valid; `PAIR_029` (`H2BV2_001`, `dev_src04_041`) compiles after switching `allocation2` to positional mapping, which still requires requirement-level fidelity review.",
        "",
        "### Per-Dimension Reliability",
        "",
        "| Dimension | N | Exact Agree | Agreement | Cohen's κ | Gwet's AC1 (q=6) | Gwet's AC1 (`q_obs`) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for d in DIMS:
        m = summary["by_dimension"][d]
        lines.append(
            f"| `{d}` | {m['n']} | {m['agree']} | {m['exact_agreement']:.4f} | {m['cohen_kappa']:.4f} | "
            f"{m['gwet_ac1_fixed_q']:.4f} | {m['gwet_ac1_observed_q']:.4f} (q={m['gwet_ac1_observed_q_count']}) |"
        )

    lines.extend([
        "",
        "## 3. Per-Stratum Pair-Level Directional Verdicts",
        "",
        "| Stratum | N | Exact Agree | ChatGPT Verdicts | Gemini Verdicts | Unanimous Verdicts |",
        "|---|---:|---:|---|---|---|",
    ])
    for st, vals in stratum_summary.items():
        lines.append(
            f"| `{st}` | {vals['n_pairs']} | {vals['overall_exact_agree']}/{vals['n_pairs']} | "
            f"`{vals['chatgpt_overall_counts']}` | `{vals['gemini_overall_counts']}` | `{vals['unanimous_overall_counts']}` |"
        )

    lines.extend([
        "",
        "## 4. Pair-Level Disagreements (Priority Targets for 3rd-Rater Claude Blind Adjudication)",
        "",
        "| Pair | Stratum | Sample | Model | ChatGPT Overall | Gemini Overall | Disagreeing Dimensions |",
        "|---|---|---|---|---|---|---|",
    ])
    for r in paired_rows:
        if not r["overall_agree"] or r["disagree_dims"]:
            lines.append(
                f"| `{r['old_pair_id']}` | `{r['stratum']}` | `{r['sample']}` | `{r['model']}` | "
                f"`{r['chatgpt_overall']}` | `{r['gemini_overall']}` | `{r['disagree_dims']}` |"
            )

    (OUT_DIR / "H2B_LOSSLESS_V2_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
