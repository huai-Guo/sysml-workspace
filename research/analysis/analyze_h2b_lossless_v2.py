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


def gwet_ac1(y1: list[str], y2: list[str]) -> float | None:
    n = len(y1)
    if n == 0:
        return None
    po = sum(a == b for a, b in zip(y1, y2)) / n
    cats = sorted(set(y1) | set(y2))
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


def load_rater(rater: str) -> dict[str, dict[str, Any]]:
    key_map = json.loads((REVIEW_DIR / f"private_key_{rater}.json").read_text(encoding="utf-8"))
    resp_dir = REVIEW_DIR / f"responses_{rater}"
    by_old_pair: dict[str, dict[str, Any]] = {}
    for pid, meta in sorted(key_map.items()):
        rf = resp_dir / f"{pid}.json"
        if not rf.exists():
            raise FileNotFoundError(f"Missing response: {rf}")
        rec = json.loads(rf.read_text(encoding="utf-8"))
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
            "canary_verified": bool(rec.get("canary_verified")),
            "saw_wildcard_import_intact": bool((rec.get("canary_readback") or {}).get("saw_wildcard_import_intact")),
            "sample_asterisk_line": (rec.get("canary_readback") or {}).get("sample_asterisk_line", ""),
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

    # Compute agreement metrics
    def _metrics(y1: list[str], y2: list[str]) -> dict[str, Any]:
        agree = sum(a == b for a, b in zip(y1, y2))
        n = len(y1)
        return {
            "n": n,
            "agree": agree,
            "exact_agreement": round(agree / n, 4) if n else None,
            "cohen_kappa": round(cohen_kappa(y1, y2), 4) if n else None,
            "gwet_ac1": round(gwet_ac1(y1, y2), 4) if n else None,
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

    # Load legacy v1 agreement summary for side-by-side comparison if present
    v1_path = OUT_DIR / "AGREEMENT_CHATGPT_VS_GEMINI.json"
    v1_ref = json.loads(v1_path.read_text(encoding="utf-8")) if v1_path.exists() else None

    summary = {
        "n_pairs": 38,
        "n_cells": len(all_cg),
        "canary_audit": {
            "chatgpt_strict_verified": sum(1 for r in paired_rows if r["chatgpt_canary_ok"]),
            "gemini_strict_verified": sum(1 for r in paired_rows if r["gemini_canary_ok"]),
            "gemini_non_strict_ids": [r["gemini_v2_id"] for r in paired_rows if not r["gemini_canary_ok"]],
            "gemini_non_strict_note": (
                "H2BV2_034: Gemini reported saw_wildcard_import_intact=true and quoted '[0..*]' verbatim inside "
                "the same response across two independent runs yielding identical 4-dimension labels (B/mixed/A/NA); "
                "one pair of '*' between ScalarValues::* and 0..* was rendered as Markdown italics when pasted into chat."
            ),
        },
        "cell_level_all_152": _metrics(all_cg, all_gm),
        "cell_level_any_non_na": _metrics([a for a, _ in non_na_pairs], [b for _, b in non_na_pairs]),
        "cell_level_both_non_na": _metrics([a for a, _ in both_non_na], [b for _, b in both_non_na]),
        "strict_opposite_direction_cells": strict_dir_conflicts,
        "by_dimension": {d: _metrics(by_dim_cg[d], by_dim_gm[d]) for d in DIMS},
        "pair_level_overall": {
            **_metrics(overall_cg, overall_gm),
            "strict_opposite_direction_pairs": overall_dir_conflicts,
            "chatgpt_counts": dict(sorted(Counter(overall_cg).items())),
            "gemini_counts": dict(sorted(Counter(overall_gm).items())),
            "unanimous_counts": dict(sorted(Counter(a for a, b in zip(overall_cg, overall_gm) if a == b).items())),
        },
        "by_stratum": stratum_summary,
        "v1_reference_agreement": v1_ref,
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_DIR / "H2B_LOSSLESS_V2_PAIRED_RATINGS.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(paired_rows[0].keys()))
        w.writeheader()
        w.writerows(paired_rows)

    (OUT_DIR / "H2B_LOSSLESS_V2_SUMMARY.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    lines = [
        "# H2b 38-Pair Lossless V2 Dual-Blind Review Report (ChatGPT vs Gemini)",
        "",
        "## 1. Delivery-Chain & Blinding Integrity",
        "",
        f"- **Completed pairs**: `38 / 38` for both independent closed-book raters (`ChatGPT` & `Gemini`), each using independently randomized pair order and A/B orientation.",
        f"- **Canary verification**: ChatGPT `{summary['canary_audit']['chatgpt_strict_verified']} / 38` strict PASS; Gemini `{summary['canary_audit']['gemini_strict_verified']} / 38` strict PASS (`H2BV2_034` repeated twice with identical labels `B / mixed / A / NA` and `saw_wildcard_import_intact=true` + literal `0..*` present; a single pair of `*` was italicized by chat-input Markdown rendering).",
        "",
        "## 2. Inter-Rater Reliability (Canonicalized to `before` vs `candidate`)",
        "",
        "| Scope | N | Exact Agree | Agreement | Cohen's κ | Gwet's AC1 |",
        "|---|---:|---:|---:|---:|---:|",
        f"| **All 4 dimensions (152 cells)** | {summary['cell_level_all_152']['n']} | {summary['cell_level_all_152']['agree']} | {summary['cell_level_all_152']['exact_agreement']:.4f} | {summary['cell_level_all_152']['cohen_kappa']:.4f} | {summary['cell_level_all_152']['gwet_ac1']:.4f} |",
        f"| Non-NA cells (either rater ≠ NA) | {summary['cell_level_any_non_na']['n']} | {summary['cell_level_any_non_na']['agree']} | {summary['cell_level_any_non_na']['exact_agreement']:.4f} | {summary['cell_level_any_non_na']['cohen_kappa']:.4f} | {summary['cell_level_any_non_na']['gwet_ac1']:.4f} |",
        f"| Both-applicable cells (both ≠ NA) | {summary['cell_level_both_non_na']['n']} | {summary['cell_level_both_non_na']['agree']} | {summary['cell_level_both_non_na']['exact_agreement']:.4f} | {summary['cell_level_both_non_na']['cohen_kappa']:.4f} | {summary['cell_level_both_non_na']['gwet_ac1']:.4f} |",
        f"| **Pair-level overall verdict (38 pairs)** | {summary['pair_level_overall']['n']} | {summary['pair_level_overall']['agree']} | {summary['pair_level_overall']['exact_agreement']:.4f} | {summary['pair_level_overall']['cohen_kappa']:.4f} | {summary['pair_level_overall']['gwet_ac1']:.4f} |",
        "",
        f"- **Strict opposite-direction conflicts (`candidate_better` vs `before_better`)**: `{strict_dir_conflicts} / 152` cells (`{overall_dir_conflicts} / 38` pairs).",
        "",
        "### Per-Dimension Reliability",
        "",
        "| Dimension | N | Exact Agree | Agreement | Cohen's κ | Gwet's AC1 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for d in DIMS:
        m = summary["by_dimension"][d]
        lines.append(f"| `{d}` | {m['n']} | {m['agree']} | {m['exact_agreement']:.4f} | {m['cohen_kappa']:.4f} | {m['gwet_ac1']:.4f} |")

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
