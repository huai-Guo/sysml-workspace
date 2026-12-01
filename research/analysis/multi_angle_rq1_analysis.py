"""
Stage 2C-Ext: Multi-Angle Offline Empirical Analysis (Angles A-F) on Split 1 Dev Diag.

Pure offline deterministic analysis (0 external LLM API calls, 0 Split 2 / split1_dev_val reads).
All statistical & subgroup analyses follow exploratory observational discipline with
requirement-clustered bootstrap CIs and no unverified causal claims.

Outputs:
  - research/results/rq1_open_coding/RQ1_MULTI_ANGLE_ANALYSIS.json
  - research/results/rq1_open_coding/RQ1_MULTI_ANGLE_ANALYSIS.md
"""
from __future__ import annotations

import difflib
import hashlib
import json
import sys
from collections import Counter, defaultdict
from typing import Any

from deep_rq1_analysis import (
    ANALYSIS_JSON_OUT,
    DISPLAY_MODEL_MAP,
    cluster_paired_bootstrap_ci,
)
from rq1_common import (
    MODELS,
    OUT,
    ROOT,
    SINGLE,
    dump_json,
    errors,
    key,
    load_inputs,
    load_jsonl,
)

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend/src"))

from sysml_workspace.parser.ast_blocks import scan_sysml_blocks

from research.eval.analyze_errors import normalize_diagnostic_message
from research.eval.prompts import FEW_SHOT_CARD_IDS

MULTI_JSON_OUT = OUT / "RQ1_MULTI_ANGLE_ANALYSIS.json"
MULTI_MD_OUT = OUT / "RQ1_MULTI_ANGLE_ANALYSIS.md"
POOL0_PATH = ROOT / "research/data/processed/pool0_syntax_cards.jsonl"

ALL_BASELINES: tuple[str, ...] = (*SINGLE, "vanilla_gcr")


def _quantile(sorted_vals: list[float], q: float) -> float | None:
    if not sorted_vals:
        return None
    idx = min(len(sorted_vals) - 1, max(0, round(q * (len(sorted_vals) - 1))))
    return round(float(sorted_vals[idx]), 2)


def _mean(vals: list[float]) -> float | None:
    return round(sum(vals) / len(vals), 4) if vals else None


# ---------------------------------------------------------------------------
# Angle A: Construct-Level (grammar_tags) & Scale-Cliff Profiling
# ---------------------------------------------------------------------------


def analyze_angle_a_construct_and_scale(
    rows: list[dict[str, Any]],
    refs: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    ordered_sids = sorted(refs.keys())
    by_mb: dict[str, dict[str, dict[str, dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(dict)
    )
    for r in rows:
        by_mb[r["model"]][r["baseline"]][r["sample_id"]] = r
    disp_models = [DISPLAY_MODEL_MAP[m] for m in MODELS]

    # A1. Per grammar_tag CSR across 3 models and per model
    all_tags = sorted(
        {t for r in refs.values() for t in (r.get("metadata") or {}).get("grammar_tags") or []}
    )
    tag_stats: list[dict[str, Any]] = []
    for tag in all_tags:
        sids = [sid for sid in ordered_sids if tag in ((refs[sid].get("metadata") or {}).get("grammar_tags") or [])]
        pooled_csr: dict[str, float] = {}
        per_model_csr: dict[str, dict[str, float]] = {}
        for m in disp_models:
            per_model_csr[m] = {
                b: round(sum(1 for sid in sids if by_mb[m][b][sid]["valid"]) / len(sids), 4)
                for b in ALL_BASELINES
            }
        for b in ALL_BASELINES:
            pooled_csr[b] = round(
                sum(1 for m in disp_models for sid in sids if by_mb[m][b][sid]["valid"])
                / (len(disp_models) * len(sids)),
                4,
            )
        tag_stats.append(
            {
                "tag": tag,
                "n_requirements": len(sids),
                "pooled_csr": pooled_csr,
                "delta_few_vs_zero_pooled": round(
                    pooled_csr["few_shot"] - pooled_csr["zero_shot"], 4
                ),
                "delta_gcr_vs_zero_pooled": round(
                    pooled_csr["vanilla_gcr"] - pooled_csr["zero_shot"], 4
                ),
                "per_model_csr": per_model_csr,
            }
        )
    tag_stats.sort(key=lambda x: (x["pooled_csr"]["vanilla_gcr"], x["pooled_csr"]["few_shot"]))

    # A2. Reference Scale Buckets (entity_count & loc)
    entity_buckets: tuple[tuple[str, int, int], ...] = (
        ("small (<40 entities)", 0, 39),
        ("medium (40-99 entities)", 40, 99),
        ("large (100-199 entities)", 100, 199),
        ("xlarge (>=200 entities)", 200, 10**9),
    )
    loc_buckets: tuple[tuple[str, int, int], ...] = (
        ("short (<40 loc)", 0, 39),
        ("mid (40-79 loc)", 40, 79),
        ("long (80-149 loc)", 80, 149),
        ("xlong (>=150 loc)", 150, 10**9),
    )

    def _bucket_table(
        buckets: tuple[tuple[str, int, int], ...],
        metric_key: str,
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for label, lo, hi in buckets:
            sids = [
                sid
                for sid in ordered_sids
                if lo <= int((refs[sid].get("metadata") or {}).get(metric_key) or 0) <= hi
            ]
            by_base: dict[str, Any] = {}
            for b in ALL_BASELINES:
                sub_rows = [by_mb[m][b][sid] for m in disp_models for sid in sids]
                n_sub = len(sub_rows)
                final_trunc_n = sum(
                    1
                    for r in sub_rows
                    if (r.get("rounds") or []) and ((r["rounds"][-1].get("llm") or {}).get("truncated"))
                )
                by_base[b] = {
                    "csr": round(sum(1 for r in sub_rows if r["valid"]) / n_sub, 4) if n_sub else 0.0,
                    "any_trunc_rate": round(sum(1 for r in sub_rows if r["truncated"]) / n_sub, 4)
                    if n_sub
                    else 0.0,
                    "final_trunc_rate": round(final_trunc_n / n_sub, 4) if n_sub else 0.0,
                    "mean_reason_tokens": round(
                        sum(float(r.get("total_reasoning_tokens") or 0) for r in sub_rows) / n_sub,
                        1,
                    )
                    if n_sub
                    else 0.0,
                }
            out.append({"bucket": label, "n_requirements": len(sids), "by_baseline": by_base})
        return out

    # A3. Requirement-level difficulty spectrum: 0/12 universally hard vs >=9/12 easy
    req_profiles: list[dict[str, Any]] = []
    solve_hist: Counter[int] = Counter()
    gcr_solve_hist: Counter[int] = Counter()
    for sid in ordered_sids:
        ref_meta = refs[sid].get("metadata") or {}
        pass_12 = sum(
            1 for m in disp_models for b in ALL_BASELINES if by_mb[m][b][sid]["valid"]
        )
        gcr_pass_3 = sum(1 for m in disp_models if by_mb[m]["vanilla_gcr"][sid]["valid"])
        solve_hist[pass_12] += 1
        gcr_solve_hist[gcr_pass_3] += 1

        top_msgs = Counter()
        for m in disp_models:
            for b in SINGLE:
                r = by_mb[m][b][sid]
                if not r["valid"]:
                    for d in errors(r["rounds"][0].get("diagnostics") or []):
                        top_msgs[normalize_diagnostic_message(d.get("message") or "")] += 1

        req_profiles.append(
            {
                "sample_id": sid,
                "domain": ref_meta.get("domain"),
                "difficulty": ref_meta.get("difficulty"),
                "loc": ref_meta.get("loc"),
                "entity_count": ref_meta.get("entity_count"),
                "relation_count": ref_meta.get("relation_count"),
                "grammar_tags": ref_meta.get("grammar_tags") or [],
                "pass_count_of_12": pass_12,
                "gcr_pass_count_of_3": gcr_pass_3,
                "top_single_round_errors": [k for k, _ in top_msgs.most_common(3)],
            }
        )

    hard_zero = [p for p in req_profiles if p["pass_count_of_12"] == 0]
    easy_high = [p for p in req_profiles if p["pass_count_of_12"] >= 9]

    def _profile_summary(grp: list[dict[str, Any]]) -> dict[str, Any]:
        locs = sorted(float(x["loc"] or 0) for x in grp)
        ents = sorted(float(x["entity_count"] or 0) for x in grp)
        return {
            "n": len(grp),
            "median_loc": _quantile(locs, 0.5),
            "median_entity_count": _quantile(ents, 0.5),
            "top_tags": dict(Counter(t for x in grp for t in x["grammar_tags"]).most_common(6)),
        }

    return {
        "by_grammar_tag": tag_stats,
        "by_entity_count_bucket": _bucket_table(entity_buckets, "entity_count"),
        "by_loc_bucket": _bucket_table(loc_buckets, "loc"),
        "solve_count_histogram_of_12": {str(k): solve_hist[k] for k in sorted(solve_hist)},
        "gcr_solve_count_histogram_of_3": {str(k): gcr_solve_hist[k] for k in sorted(gcr_solve_hist)},
        "universally_unsolved_0_of_12": hard_zero,
        "hard_0_of_12_vs_easy_ge9_of_12": {
            "hard_0_of_12": _profile_summary(hard_zero),
            "easy_ge9_of_12": _profile_summary(easy_high),
        },
    }


# ---------------------------------------------------------------------------
# Angle B: Reasoning Token Economics & Truncation Anatomy
# ---------------------------------------------------------------------------


def analyze_angle_b_reasoning_and_truncation(
    rows: list[dict[str, Any]],
    refs: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    ordered_sids = sorted(refs.keys())
    by_mb: dict[str, dict[str, dict[str, dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(dict)
    )
    for r in rows:
        by_mb[r["model"]][r["baseline"]][r["sample_id"]] = r
    disp_models = [DISPLAY_MODEL_MAP[m] for m in MODELS]

    # B1. Valid vs Invalid reasoning & output tokens per (model, baseline)
    valid_vs_invalid: list[dict[str, Any]] = []
    for m in disp_models:
        for b in ALL_BASELINES:
            recs = [by_mb[m][b][sid] for sid in ordered_sids]
            v_r = sorted(float(r.get("total_reasoning_tokens") or 0) for r in recs if r["valid"])
            i_r = sorted(float(r.get("total_reasoning_tokens") or 0) for r in recs if not r["valid"])
            v_o = sorted(float(r.get("total_output_tokens") or 0) for r in recs if r["valid"])
            i_o = sorted(float(r.get("total_output_tokens") or 0) for r in recs if not r["valid"])
            valid_vs_invalid.append(
                {
                    "model": m,
                    "baseline": b,
                    "valid_n": len(v_r),
                    "invalid_n": len(i_r),
                    "valid_reason_median": _quantile(v_r, 0.5),
                    "invalid_reason_median": _quantile(i_r, 0.5),
                    "valid_reason_mean": round(sum(v_r) / len(v_r), 1) if v_r else None,
                    "invalid_reason_mean": round(sum(i_r) / len(i_r), 1) if i_r else None,
                    "valid_out_median": _quantile(v_o, 0.5),
                    "invalid_out_median": _quantile(i_o, 0.5),
                }
            )

    # B2. Paired reasoning token shifts (requirement-clustered bootstrap CI)
    paired_reason_shifts: list[dict[str, Any]] = []
    for m in disp_models:
        for b_new, b_old in (("few_shot", "zero_shot"), ("cot", "zero_shot")):
            va = [float(by_mb[m][b_new][sid].get("total_reasoning_tokens") or 0) for sid in ordered_sids]
            vb = [float(by_mb[m][b_old][sid].get("total_reasoning_tokens") or 0) for sid in ordered_sids]
            ci = cluster_paired_bootstrap_ci(va, vb, n_boot=5000, seed=42)
            paired_reason_shifts.append(
                {
                    "model": m,
                    "pair": f"{b_new} - {b_old}",
                    "delta_reason_tokens_mean": round(ci["diff_mean"], 1),
                    "ci95_low": round(ci["ci95_low"], 1),
                    "ci95_high": round(ci["ci95_high"], 1),
                }
            )

    # B3. Anatomy of truncated individual rounds across all 900 trajectories
    # Note: vanilla_gcr R1 reuses zero_shot, so report both unique-call pool (deduplicated single-round + GCR R2-4) and full-table calls.
    trunc_calls_by_model: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen_unique_round_keys: set[tuple[str, str, str, int]] = set()
    unique_trunc_calls_by_model: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for r in rows:
        m = r["model"]
        b = r["baseline"]
        sid = r["sample_id"]
        for rd in r.get("rounds") or []:
            llm = rd.get("llm") or {}
            if not llm.get("truncated"):
                continue
            rtok = int(llm.get("reasoning_tokens") or 0)
            otok = int(llm.get("output_tokens") or 0)
            ctok = int(llm.get("completion_tokens") or (rtok + otok))
            share = round(rtok / ctok, 4) if ctok > 0 else None
            item = {
                "baseline": b,
                "round": rd.get("round"),
                "extraction_success": bool(rd.get("extraction_success")),
                "reasoning_tokens": rtok,
                "output_tokens": otok,
                "completion_tokens": ctok,
                "reasoning_share": share,
                "near_zero_output_le50": otok <= 50,
            }
            trunc_calls_by_model[m].append(item)
            # Deduplicate reused zero_shot round 1 when counting unique API calls
            dedup_base = "zero_shot" if (b == "vanilla_gcr" and rd.get("round") == 1) else b
            uk = (m, sid, dedup_base, int(rd.get("round") or 0))
            if uk not in seen_unique_round_keys:
                seen_unique_round_keys.add(uk)
                unique_trunc_calls_by_model[m].append(item)

    def _trunc_summary(items: list[dict[str, Any]]) -> dict[str, Any]:
        if not items:
            return {"count": 0}
        shares = sorted(x["reasoning_share"] for x in items if x["reasoning_share"] is not None)
        otoks = sorted(float(x["output_tokens"]) for x in items)
        rtoks = sorted(float(x["reasoning_tokens"]) for x in items)
        return {
            "count": len(items),
            "ext_fail_count": sum(1 for x in items if not x["extraction_success"]),
            "near_zero_output_le50_count": sum(1 for x in items if x["near_zero_output_le50"]),
            "median_reasoning_tokens": _quantile(rtoks, 0.5),
            "median_output_tokens": _quantile(otoks, 0.5),
            "median_reasoning_share": round(shares[len(shares) // 2], 4) if shares else None,
            "mean_reasoning_share": round(sum(shares) / len(shares), 4) if shares else None,
        }

    truncation_anatomy = {
        "note": "Deduped unique truncated API calls excludes vanilla_gcr Round-1 zero_shot reuse overlap.",
        "unique_truncated_calls_by_model": {
            m: _trunc_summary(unique_trunc_calls_by_model[m]) for m in disp_models
        },
        "all_trajectory_round_truncations_by_model": {
            m: _trunc_summary(trunc_calls_by_model[m]) for m in disp_models
        },
    }

    # B4. Compute budget split in vanilla_gcr: r1_pass vs repaired_to_pass vs final_fail
    gcr_compute_split: dict[str, Any] = {}
    for m in disp_models:
        recs = [by_mb[m]["vanilla_gcr"][sid] for sid in ordered_sids]
        tot_tok = sum(int(r.get("total_tokens") or 0) for r in recs)
        tot_rtok = sum(int(r.get("total_reasoning_tokens") or 0) for r in recs)
        tot_ms = sum(float(r.get("total_latency_ms") or 0.0) for r in recs)
        tot_calls = sum(len(r.get("rounds") or []) for r in recs)

        buckets = {"r1_pass": [], "repaired_to_pass": [], "final_fail": []}
        for r in recs:
            rounds = r.get("rounds") or []
            if rounds and rounds[0].get("valid"):
                buckets["r1_pass"].append(r)
            elif r.get("valid"):
                buckets["repaired_to_pass"].append(r)
            else:
                buckets["final_fail"].append(r)

        split_stats = {}
        for bk, grp in buckets.items():
            g_tok = sum(int(r.get("total_tokens") or 0) for r in grp)
            g_rtok = sum(int(r.get("total_reasoning_tokens") or 0) for r in grp)
            g_ms = sum(float(r.get("total_latency_ms") or 0.0) for r in grp)
            g_calls = sum(len(r.get("rounds") or []) for r in grp)
            split_stats[bk] = {
                "n": len(grp),
                "llm_calls": g_calls,
                "calls_share": round(g_calls / tot_calls, 4) if tot_calls else 0.0,
                "total_tokens": g_tok,
                "token_share": round(g_tok / tot_tok, 4) if tot_tok else 0.0,
                "reasoning_tokens": g_rtok,
                "reasoning_token_share": round(g_rtok / tot_rtok, 4) if tot_rtok else 0.0,
                "latency_share": round(g_ms / tot_ms, 4) if tot_ms else 0.0,
            }
        gcr_compute_split[m] = split_stats

    return {
        "valid_vs_invalid_tokens": valid_vs_invalid,
        "paired_reasoning_token_shifts": paired_reason_shifts,
        "truncation_anatomy": truncation_anatomy,
        "vanilla_gcr_compute_allocation": gcr_compute_split,
    }


# ---------------------------------------------------------------------------
# Angle C: Diagnostic Stickiness & Edit-Scope Aggressiveness in vanilla_gcr
# ---------------------------------------------------------------------------


def _block_hashes(source: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for blk in scan_sysml_blocks(source):
        if blk.kind == "Package" or blk.depth < 1:
            continue
        text = blk.slice_text(source)
        out[blk.qualified_name] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return out


def analyze_angle_c_stickiness_and_scope(
    rows: list[dict[str, Any]],
    gcr_audit: list[dict[str, Any]],
) -> dict[str, Any]:
    gcr_rows = [r for r in rows if r["baseline"] == "vanilla_gcr"]

    # Index GCR regression transitions from GCR_SOURCE_AUDIT
    reg_trans_keys: set[tuple[str, str, int, int]] = set()
    reg_changed_trans_keys: set[tuple[str, str, int, int]] = set()
    for item in gcr_audit:
        for tr in item.get("transitions") or []:
            regs = tr.get("regressions") or []
            if regs:
                tk = (item["sample_id"], item["model"], int(tr["from_round"]), int(tr["to_round"]))
                reg_trans_keys.add(tk)
                if any(bool(rg.get("block_source_changed")) for rg in regs):
                    reg_changed_trans_keys.add(tk)

    # C1. Adjacent round transitions: diagnostic pattern persistence & new introduction
    pattern_present_t: Counter[tuple[str, str]] = Counter()
    pattern_persisted: Counter[tuple[str, str]] = Counter()
    pattern_resolved: Counter[tuple[str, str]] = Counter()
    pattern_introduced: Counter[tuple[str, str]] = Counter()
    total_transitions = 0

    # C2. Edit aggressiveness across adjacent transitions
    scope_groups: dict[str, list[dict[str, float]]] = {
        "clean_no_reg_no_del": [],
        "with_rpa_reg_event": [],
        "with_rpa_reg_changed_block": [],
        "in_rpa_del_trajectory": [],
    }

    for r in gcr_rows:
        rounds = r.get("rounds") or []
        is_del_traj = bool((r.get("stability") or {}).get("delete_to_pass"))
        for idx in range(len(rounds) - 1):
            r_prev = rounds[idx]
            r_next = rounds[idx + 1]
            if r_prev.get("valid"):
                continue
            total_transitions += 1

            prev_pats = {
                (str(d.get("kind") or "unknown"), normalize_diagnostic_message(str(d.get("message") or "")))
                for d in errors(r_prev.get("diagnostics") or [])
            }
            next_pats = (
                set()
                if r_next.get("valid")
                else {
                    (str(d.get("kind") or "unknown"), normalize_diagnostic_message(str(d.get("message") or "")))
                    for d in errors(r_next.get("diagnostics") or [])
                }
            )
            for pk in prev_pats:
                pattern_present_t[pk] += 1
                if pk in next_pats:
                    pattern_persisted[pk] += 1
                else:
                    pattern_resolved[pk] += 1
            for pk in next_pats - prev_pats:
                pattern_introduced[pk] += 1

            src_a = r_prev.get("source") or ""
            src_b = r_next.get("source") or ""
            if src_a.strip() and src_b.strip():
                la = src_a.splitlines()
                lb = src_b.splitlines()
                sm = difflib.SequenceMatcher(None, la, lb)
                line_seq_dissimilarity = 1.0 - sm.ratio()
                touched_lines = sum(
                    max(i2 - i1, j2 - j1)
                    for tag, i1, i2, j1, j2 in sm.get_opcodes()
                    if tag != "equal"
                )
                modified_line_fraction = touched_lines / max(len(la), len(lb), 1)
                ha = _block_hashes(src_a)
                hb = _block_hashes(src_b)
                if ha:
                    changed_blocks = sum(1 for qn, hval in ha.items() if hb.get(qn) != hval)
                    block_change_ratio = changed_blocks / len(ha)
                else:
                    changed_blocks = 0
                    block_change_ratio = 1.0 if src_a != src_b else 0.0
                metrics = {
                    "line_seq_dissimilarity": round(line_seq_dissimilarity, 4),
                    "modified_line_fraction": round(min(1.0, modified_line_fraction), 4),
                    "block_change_ratio": round(block_change_ratio, 4),
                    "blocks_before": float(len(ha)),
                }
                tk = (r["sample_id"], r["model"], int(r_prev["round"]), int(r_next["round"]))
                has_reg = tk in reg_trans_keys
                has_changed_reg = tk in reg_changed_trans_keys
                if has_reg:
                    scope_groups["with_rpa_reg_event"].append(metrics)
                if has_changed_reg:
                    scope_groups["with_rpa_reg_changed_block"].append(metrics)
                if is_del_traj:
                    scope_groups["in_rpa_del_trajectory"].append(metrics)
                if not has_reg and not is_del_traj:
                    scope_groups["clean_no_reg_no_del"].append(metrics)

    # Top 20 recurring patterns at Round t ranked by stickiness (persisted / present_at_t)
    top_pks = [pk for pk, _ in pattern_present_t.most_common(20)]
    stickiness_table: list[dict[str, Any]] = []
    for kind, msg in top_pks:
        pk = (kind, msg)
        pres = pattern_present_t[pk]
        pers = pattern_persisted[pk]
        resv = pattern_resolved[pk]
        intro = pattern_introduced[pk]
        stickiness_table.append(
            {
                "kind": kind,
                "normalized_message": msg,
                "present_at_t": pres,
                "resolved_at_t_plus_1": resv,
                "persisted_at_t_plus_1": pers,
                "resolved_rate": round(resv / pres, 4) if pres else 0.0,
                "persistence_rate": round(pers / pres, 4) if pres else 0.0,
                "newly_introduced_at_t_plus_1": intro,
            }
        )
    stickiness_table.sort(key=lambda x: (-x["persistence_rate"], -x["present_at_t"]))

    scope_summary = {}
    for gname, items in scope_groups.items():
        lratios = sorted(x["line_seq_dissimilarity"] for x in items)
        mratios = sorted(x["modified_line_fraction"] for x in items)
        bratios = sorted(x["block_change_ratio"] for x in items)
        scope_summary[gname] = {
            "transitions_n": len(items),
            "line_seq_dissimilarity_mean": _mean([x["line_seq_dissimilarity"] for x in items]),
            "line_seq_dissimilarity_median": _quantile(lratios, 0.5),
            "modified_line_fraction_mean": _mean([x["modified_line_fraction"] for x in items]),
            "modified_line_fraction_median": _quantile(mratios, 0.5),
            "block_change_ratio_mean": _mean([x["block_change_ratio"] for x in items]),
            "block_change_ratio_median": _quantile(bratios, 0.5),
        }

    return {
        "total_failed_round_transitions": total_transitions,
        "top20_pattern_stickiness": stickiness_table,
        "edit_aggressiveness_by_outcome": scope_summary,
        "metric_note": (
            "line_seq_dissimilarity = 1 - SequenceMatcher.ratio(); modified_line_fraction = lines in non-equal "
            "opcodes divided by max(len(before), len(after)). Observational co-occurrence only, not causal proof."
        ),
    }


# ---------------------------------------------------------------------------
# Angle D: Mechanistic Effect of Pool 0 Few-Shot Cards
# ---------------------------------------------------------------------------


def analyze_angle_d_pool0_mechanism(
    rows: list[dict[str, Any]],
    refs: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    pool0_cards = load_jsonl(POOL0_PATH)
    card_by_id = {c["card_id"]: c for c in pool0_cards}
    static_cards = [card_by_id[cid] for cid in FEW_SHOT_CARD_IDS]
    static_covered_tags = sorted(
        {t for c in static_cards for t in (c.get("grammar_tags") or [])}
    )
    all_eval_tags = sorted(
        {t for r in refs.values() for t in (r.get("metadata") or {}).get("grammar_tags") or []}
    )
    uncovered_tags = sorted(set(all_eval_tags) - set(static_covered_tags))

    ordered_sids = sorted(refs.keys())
    by_mb: dict[str, dict[str, dict[str, dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(dict)
    )
    for r in rows:
        by_mb[r["model"]][r["baseline"]][r["sample_id"]] = r
    disp_models = [DISPLAY_MODEL_MAP[m] for m in MODELS]

    # Split 75 requirements into fully_covered_by_3_cards vs has_uncovered_tag (e.g. action/flow)
    fully_cov_sids = [
        sid
        for sid in ordered_sids
        if set((refs[sid].get("metadata") or {}).get("grammar_tags") or []).issubset(
            set(static_covered_tags)
        )
    ]
    has_uncov_sids = [sid for sid in ordered_sids if sid not in set(fully_cov_sids)]

    def _subset_fs_vs_zs(sids: list[str]) -> dict[str, Any]:
        zs_vals = [1.0 if by_mb[m]["zero_shot"][sid]["valid"] else 0.0 for m in disp_models for sid in sids]
        fs_vals = [1.0 if by_mb[m]["few_shot"][sid]["valid"] else 0.0 for m in disp_models for sid in sids]
        per_model = {}
        for m in disp_models:
            mz = [1.0 if by_mb[m]["zero_shot"][sid]["valid"] else 0.0 for sid in sids]
            mf = [1.0 if by_mb[m]["few_shot"][sid]["valid"] else 0.0 for sid in sids]
            ci = cluster_paired_bootstrap_ci(mf, mz, n_boot=3000, seed=42)
            per_model[m] = {
                "zero_shot_csr": round(sum(mz) / len(mz), 4) if mz else 0.0,
                "few_shot_csr": round(sum(mf) / len(mf), 4) if mf else 0.0,
                "delta_csr": ci["diff_mean"],
                "ci95": [ci["ci95_low"], ci["ci95_high"]],
            }
        return {
            "n_requirements": len(sids),
            "pooled_zero_shot_csr": round(sum(zs_vals) / len(zs_vals), 4) if zs_vals else 0.0,
            "pooled_few_shot_csr": round(sum(fs_vals) / len(fs_vals), 4) if fs_vals else 0.0,
            "pooled_delta_csr": round((sum(fs_vals) - sum(zs_vals)) / len(zs_vals), 4) if zs_vals else 0.0,
            "per_model": per_model,
        }

    # Diagnostic pattern shift: how many failed trajectories contain each normalized pattern in zero_shot vs few_shot
    zs_pat_cases: Counter[tuple[str, str]] = Counter()
    fs_pat_cases: Counter[tuple[str, str]] = Counter()
    for m in disp_models:
        for sid in ordered_sids:
            rz = by_mb[m]["zero_shot"][sid]
            rf = by_mb[m]["few_shot"][sid]
            if not rz["valid"]:
                for pk in {
                    (str(d.get("kind") or "unknown"), normalize_diagnostic_message(str(d.get("message") or "")))
                    for d in errors(rz["rounds"][0].get("diagnostics") or [])
                }:
                    zs_pat_cases[pk] += 1
            if not rf["valid"]:
                for pk in {
                    (str(d.get("kind") or "unknown"), normalize_diagnostic_message(str(d.get("message") or "")))
                    for d in errors(rf["rounds"][0].get("diagnostics") or [])
                }:
                    fs_pat_cases[pk] += 1

    all_seen_pks = set(zs_pat_cases) | set(fs_pat_cases)
    shifts = []
    for pk in all_seen_pks:
        zc = zs_pat_cases[pk]
        fc = fs_pat_cases[pk]
        if max(zc, fc) >= 10:
            shifts.append(
                {
                    "kind": pk[0],
                    "normalized_message": pk[1],
                    "zero_shot_failed_cases": zc,
                    "few_shot_failed_cases": fc,
                    "delta_cases": fc - zc,
                }
            )
    shifts.sort(key=lambda x: (x["delta_cases"], -x["zero_shot_failed_cases"]))

    # Static vs dynamic Pool 0 coverage gap on failed few_shot cases
    failed_fs_total = sum(1 for m in disp_models for sid in ordered_sids if not by_mb[m]["few_shot"][sid]["valid"])
    failed_fs_with_uncovered_tag = sum(
        1
        for m in disp_models
        for sid in has_uncov_sids
        if not by_mb[m]["few_shot"][sid]["valid"]
    )

    return {
        "static_few_shot_card_ids": list(FEW_SHOT_CARD_IDS),
        "static_covered_tags": static_covered_tags,
        "uncovered_eval_tags": uncovered_tags,
        "unused_pool0_cards_count": len(pool0_cards) - len(static_cards),
        "csr_gain_by_static_card_coverage": {
            "tags_fully_covered_by_3_cards": _subset_fs_vs_zs(fully_cov_sids),
            "contains_uncovered_tag_action_flow_etc": _subset_fs_vs_zs(has_uncov_sids),
        },
        "failed_few_shot_trajectories_total": failed_fs_total,
        "failed_few_shot_with_uncovered_tags": failed_fs_with_uncovered_tag,
        "largest_diagnostic_pattern_shifts_few_vs_zero": shifts[:15],
    }


# ---------------------------------------------------------------------------
# Angle E: Cross-Model Complementarity & Heterogeneity
# ---------------------------------------------------------------------------


def analyze_angle_e_cross_model(
    rows: list[dict[str, Any]],
    refs: dict[str, dict[str, Any]],
    deep_data: dict[str, Any],
) -> dict[str, Any]:
    ordered_sids = sorted(refs.keys())
    by_mb: dict[str, dict[str, dict[str, dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(dict)
    )
    for r in rows:
        by_mb[r["model"]][r["baseline"]][r["sample_id"]] = r
    m_ds, m_qw, m_gl = (DISPLAY_MODEL_MAP[m] for m in MODELS)

    venn_by_baseline: dict[str, dict[str, Any]] = {}
    for b in ALL_BASELINES:
        counts: Counter[str] = Counter()
        for sid in ordered_sids:
            ds = bool(by_mb[m_ds][b][sid]["valid"])
            qw = bool(by_mb[m_qw][b][sid]["valid"])
            gl = bool(by_mb[m_gl][b][sid]["valid"])
            n_pass = int(ds) + int(qw) + int(gl)
            if n_pass == 3:
                counts["all_3_pass"] += 1
            elif n_pass == 0:
                counts["none_pass"] += 1
            elif n_pass == 2:
                if ds and qw:
                    counts["ds_and_qw_only"] += 1
                elif ds and gl:
                    counts["ds_and_gl_only"] += 1
                else:
                    counts["qw_and_gl_only"] += 1
            else:
                if ds:
                    counts["only_deepseek"] += 1
                elif qw:
                    counts["only_qwen"] += 1
                else:
                    counts["only_glm"] += 1
        union_pass = len(ordered_sids) - counts["none_pass"]
        venn_by_baseline[b] = {
            "counts": dict(counts),
            "oracle_3model_union_pass": union_pass,
            "oracle_3model_union_csr": round(union_pass / len(ordered_sids), 4),
        }

    # Cross-model heterogeneity matrix tying Stage 2C metrics together
    annotations = load_jsonl(OUT / "CODER1_ANNOTATIONS.jsonl")
    exp_anns = [a for a in annotations if a.get("pool") == "explicit_failure"]
    del_buckets = deep_data["section3_gcr_dynamics"]["rpa_del_extended_audit"]["observational_buckets_by_model"]
    reg_2x2 = deep_data["section3_gcr_dynamics"]["regression_observational_2x2"]["by_model"]

    signatures: dict[str, dict[str, Any]] = {}
    for m in (m_ds, m_qw, m_gl):
        m_exp = [a for a in exp_anns if a["model"] == m]
        gcr_recs = [by_mb[m]["vanilla_gcr"][sid] for sid in ordered_sids]
        signatures[m] = {
            "csr1_zero_shot": round(sum(1 for sid in ordered_sids if by_mb[m]["zero_shot"][sid]["valid"]) / 75, 4),
            "csr1_few_shot": round(sum(1 for sid in ordered_sids if by_mb[m]["few_shot"][sid]["valid"]) / 75, 4),
            "csr4_vanilla_gcr": round(sum(1 for sid in ordered_sids if by_mb[m]["vanilla_gcr"][sid]["valid"]) / 75, 4),
            "explicit_c11_share_in_sample": round(
                sum(1 for a in m_exp if a["primary_root_cause"] == "C1.1") / len(m_exp), 4
            )
            if m_exp
            else 0.0,
            "explicit_c12_share_in_sample": round(
                sum(1 for a in m_exp if a["primary_root_cause"] == "C1.2") / len(m_exp), 4
            )
            if m_exp
            else 0.0,
            "gcr_rpa_reg_rate": round(
                sum(1 for r in gcr_recs if (r.get("stability") or {}).get("cross_block_regression")) / 75, 4
            ),
            "gcr_rpa_del_rate": round(
                sum(1 for r in gcr_recs if (r.get("stability") or {}).get("delete_to_pass")) / 75, 4
            ),
            "rpa_del_clear_statement_drops": del_buckets.get(m, {}).get(
                "source_statements_decreased_clearly", 0
            ),
            "rpa_reg_block_events_summary": reg_2x2.get(m, {}),
        }

    return {
        "venn_overlap_by_baseline": venn_by_baseline,
        "three_model_failure_signature_matrix": signatures,
    }


# ---------------------------------------------------------------------------
# Angle F: Structural Integrity Rates & Fine-Grained RPA-Del / S1 Tables
# ---------------------------------------------------------------------------


def analyze_angle_f_quality_and_cases(
    rows: list[dict[str, Any]],
    deep_data: dict[str, Any],
) -> dict[str, Any]:
    disp_models = [DISPLAY_MODEL_MAP[m] for m in MODELS]
    by_mb_list: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_mb_list[(r["model"], r["baseline"])].append(r)

    row_by_k = {key(r): r for r in rows}

    # F1. Dangling & unconnected port rates across valid outputs
    structural_integrity: list[dict[str, Any]] = []
    for m in disp_models:
        for b in ALL_BASELINES:
            valid_recs = [r for r in by_mb_list[(m, b)] if r.get("valid")]
            d_vals = [
                float((r.get("topology") or {}).get("dangling_rate"))
                for r in valid_recs
                if (r.get("topology") or {}).get("dangling_rate") is not None
            ]
            u_vals = [
                float((r.get("topology") or {}).get("unconnected_port_rate"))
                for r in valid_recs
                if (r.get("topology") or {}).get("unconnected_port_rate") is not None
            ]
            structural_integrity.append(
                {
                    "model": m,
                    "baseline": b,
                    "valid_n": len(valid_recs),
                    "dangling_mean": _mean(d_vals),
                    "dangling_nonzero_frac": round(
                        sum(1 for v in d_vals if v > 0) / len(d_vals), 4
                    )
                    if d_vals
                    else None,
                    "unconnected_port_mean": _mean(u_vals),
                    "unconnected_port_nonzero_frac": round(
                        sum(1 for v in u_vals if v > 0) / len(u_vals), 4
                    )
                    if u_vals
                    else None,
                }
            )

    # F2. Per-case detail of all 9 clear source-statement-drop RPA-Del trajectories
    rpa_items = deep_data["section3_gcr_dynamics"]["rpa_del_extended_audit"]["trajectories"]
    clear_drops: list[dict[str, Any]] = []
    for item in rpa_items:
        if item["observational_bucket"] != "source_statements_decreased_clearly":
            continue
        r = row_by_k[(item["sample_id"], item["model"], "vanilla_gcr")]
        rounds = r.get("rounds") or []
        r1_msgs = Counter(
            normalize_diagnostic_message(str(d.get("message") or ""))
            for d in errors(rounds[0].get("diagnostics") or [])
        )
        clear_drops.append(
            {
                "sample_id": item["sample_id"],
                "model": item["model"],
                "ast_entity_delta": item["ast_entity_delta"],
                "r1_statements": item["r1_modeling_statements"],
                "final_statements": item["final_modeling_statements"],
                "modeling_statement_delta": item["modeling_statement_delta"],
                "dropped_families": item["family_deltas"],
                "silent_audit_status": item["silent_audit_status"],
                "r1_error_count": sum(r1_msgs.values()),
                "top_r1_error_patterns_removed": [k for k, _ in r1_msgs.most_common(3)],
            }
        )

    # F3. Per-case detail of all 10 confirmed S1 silent omission trajectories
    silent_adj = json.loads((OUT / "SILENT_SEMANTIC_ADJUDICATIONS.json").read_text(encoding="utf-8"))
    confirmed_s1_table: list[dict[str, Any]] = []
    for s in silent_adj:
        if s["status"] != "confirmed_requirement_gap":
            continue
        rec = row_by_k[(s["sample_id"], s["model"], s["baseline"])]
        topo = rec.get("topology") or {}
        gap_obs = [
            {"code": ob["code"], "written_obligation": ob["written_obligation"]}
            for ob in (s.get("obligations") or [])
            if ob.get("code")
        ]
        confirmed_s1_table.append(
            {
                "annotation_id": s["annotation_id"],
                "sample_id": s["sample_id"],
                "model": s["model"],
                "baseline": s["baseline"],
                "labels": s["labels"],
                "entity_recall": topo.get("entity_recall"),
                "relation_f1": topo.get("relation_f1"),
                "gap_obligations": gap_obs,
            }
        )

    return {
        "valid_model_structural_integrity": structural_integrity,
        "rpa_del_clear_statement_drops_table": clear_drops,
        "confirmed_s1_omissions_table": confirmed_s1_table,
    }


# ---------------------------------------------------------------------------
# Section 7: Data-Driven Next-Step Decision Implications
# ---------------------------------------------------------------------------


def build_decision_implications(
    ang_a: dict,
    ang_b: dict,
    ang_c: dict,
    ang_d: dict,
    ang_e: dict,
    ang_f: dict,
) -> list[dict[str, Any]]:
    _ = ang_a, ang_b, ang_c, ang_d, ang_e, ang_f
    top_sticky = ang_c["top20_pattern_stickiness"][0]
    pool0_cov = ang_d["csr_gain_by_static_card_coverage"]
    return [
        {
            "finding_id": "I1",
            "title": "静态 3 卡已覆盖 state_machine/constraint，仅标签级未覆盖 action/flow/general_structure；动态选卡作待验证假设",
            "evidence": (
                f"现有 3 张静态卡片（{ang_d['static_few_shot_card_ids']}）已覆盖 state_machine 与 constraint；"
                f"标签层面仅未覆盖 {ang_d['uncovered_eval_tags']}（虽有 {ang_d['unused_pool0_cards_count']} 张卡片未启用，"
                "但并不意味着有 15 类构造未覆盖）。未覆盖标签子集（N=32）下 few_shot 相对 zero_shot 增益为 "
                f"{pool0_cov['contains_uncovered_tag_action_flow_etc']['pooled_delta_csr']:+.1%}，且 "
                f"{ang_d['failed_few_shot_with_uncovered_tags']}/{ang_d['failed_few_shot_trajectories_total']} 条 failed few_shot 含此类标签。"
            ),
            "next_step_decision": "尚无消融证据证明补卡必定改善这些失败；Phase 3 将基于输入需求文本与诊断线索（严禁使用参考元数据）开展动态选卡对照验证。",
        },
        {
            "finding_id": "I2",
            "title": "截断时推理预算接近耗尽，且最终失败轨迹占 vanilla_gcr 高额计算成本",
            "evidence": (
                f"GLM 共有 {ang_b['truncation_anatomy']['unique_truncated_calls_by_model']['zhipu/glm-5.4']['count']} 次唯一截断调用，"
                f"Qwen {ang_b['truncation_anatomy']['unique_truncated_calls_by_model']['qwen4-max']['count']} 次，"
                f"DeepSeek {ang_b['truncation_anatomy']['unique_truncated_calls_by_model']['dashscope/deepseek-v4.1-flash']['count']} 次；"
                "截断调用中 reasoning_tokens 占据完成预算绝大部分。最终仍失败轨迹（final_fail）在 DeepSeek 与 GLM 的 "
                f"vanilla_gcr 总 Token 成本中分别占 {ang_b['vanilla_gcr_compute_allocation']['dashscope/deepseek-v4.1-flash']['final_fail']['token_share']:.1%} "
                f"和 {ang_b['vanilla_gcr_compute_allocation']['zhipu/glm-5.4']['final_fail']['token_share']:.1%}。"
            ),
            "next_step_decision": "保持所有模型默认开启思考模式，设置显式截断恢复路径作为待验证策略；尚不能先验确定压缩上下文必然能控制推理耗尽。",
        },
        {
            "finding_id": "I3",
            "title": "高黏滞报错与大幅重写伴随现象共同支撑范围约束与精确语法/库提示的研究动机",
            "evidence": (
                f"在 vanilla_gcr 相邻失败转移中，`{top_sticky['normalized_message']}` 持续率达 {top_sticky['persistence_rate']:.1%}；"
                f"同时伴有块改动回归的转移呈现更高的行序列差异度（均值 {ang_c['edit_aggressiveness_by_outcome']['with_rpa_reg_changed_block']['line_seq_dissimilarity_mean']} vs "
                f"clean {ang_c['edit_aggressiveness_by_outcome']['clean_no_reg_no_del']['line_seq_dissimilarity_mean']}）。"
            ),
            "next_step_decision": "上述仅反映共现关系而非因果证明（不能宣称重写幅度导致破坏）；足以支撑在 Phase 3 中研究范围约束与依赖扩展机制。",
        },
        {
            "finding_id": "I4",
            "title": "三模型存在输出互补性，且 9 例声明净减少支撑增加内容丢失筛查",
            "evidence": (
                f"vanilla_gcr 三模型联合并集达 {ang_e['venn_overlap_by_baseline']['vanilla_gcr']['oracle_3model_union_csr']:.1%}（说明存在跨模型输出互补）；"
                f"同时存在 {len(ang_f['rpa_del_clear_statement_drops_table'])} 条清晰源码建模声明净减少的 RPA-Del 轨迹（尚不能直接宣称这 9 条均删掉了书面需求）。"
            ),
            "next_step_decision": "联合并集不意味着单一公平预算 Agent 可达 89.3%；9 例净删减推动我们在 Phase 3 设计语句族+实体联合内容丢失筛查。",
        },
        {
            "finding_id": "I5",
            "title": "大规模参考模型通过率偏低（仅用于离线剖析，严禁作运行时路由输入）",
            "evidence": (
                f"离线按参考模型实体数/行数分层可见：large/xlarge 分桶通过率偏低且全配置 0/12 未解共 {len(ang_a['universally_unsolved_0_of_12'])} 条。"
                "尚不能确立存在通用的“100 实体临界点”。"
            ),
            "next_step_decision": "在后续验证中专项跟踪高复杂度任务的预算、截断与修复表现；运行时一切路由与选卡严格禁止依赖参考模型元数据。",
        },
    ]


# ---------------------------------------------------------------------------
# Markdown Rendering & Entrypoint
# ---------------------------------------------------------------------------


def render_markdown(report: dict[str, Any]) -> str:
    ang_a = report["angle_a_construct_and_scale"]
    ang_b = report["angle_b_reasoning_and_truncation"]
    ang_c = report["angle_c_repair_stickiness_and_edit_scope"]
    ang_d = report["angle_d_pool0_mechanism"]
    ang_e = report["angle_e_cross_model_profiles"]
    ang_f = report["angle_f_quality_and_deletions"]
    imp = report["decision_implications"]

    lines = [
        "# RQ1 阶段 2C-Ext：多维度深度实证分析报告（Angles A–F）",
        "",
        "- 数据范围：`split1_dev_diag`（$N=75$ 条不同需求 × 3 固定单快照模型 × 4 基线 = 900 条轨迹）；外部 LLM API 调用为 0，严格隔离盲测集与留出验证集。",
        "",
        "## Angle A：语法构造（`grammar_tags`）与模型规模悬崖画像",
        "",
        "### A1. 按 SysML v2 `grammar_tags` 汇总三模型通过率",
        "",
        "| 构造标签 | 需求数 | Pooled zero_shot | Pooled few_shot | Pooled cot | Pooled vanilla_gcr | Δ(few-zero) | Δ(gcr-zero) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for t in ang_a["by_grammar_tag"]:
        pc = t["pooled_csr"]
        lines.append(
            f"| `{t['tag']}` | {t['n_requirements']} | {pc['zero_shot']:.1%} | {pc['few_shot']:.1%} | "
            f"{pc['cot']:.1%} | {pc['vanilla_gcr']:.1%} | {t['delta_few_vs_zero_pooled']:+.1%} | {t['delta_gcr_vs_zero_pooled']:+.1%} |"
        )

    lines.extend(
        [
            "",
            "### A2. 按参考模型实体规模分桶（三模型汇总，仅用于离线分析，严禁作运行时路由输入）",
            "",
            "| 规模分桶 | 需求数 | `zero_shot` CSR (AnyTrunc%) | `few_shot` CSR (AnyTrunc%) | `vanilla_gcr` CSR@4 (AnyTrunc% / FinalTrunc%) |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ]
    )
    for b in ang_a["by_entity_count_bucket"]:
        bb = b["by_baseline"]
        lines.append(
            f"| {b['bucket']} | {b['n_requirements']} | "
            f"{bb['zero_shot']['csr']:.1%} ({bb['zero_shot']['any_trunc_rate']:.1%}) | "
            f"{bb['few_shot']['csr']:.1%} ({bb['few_shot']['any_trunc_rate']:.1%}) | "
            f"{bb['vanilla_gcr']['csr']:.1%} ({bb['vanilla_gcr']['any_trunc_rate']:.1%} / {bb['vanilla_gcr']['final_trunc_rate']:.1%}) |"
        )

    hard_sum = ang_a["hard_0_of_12_vs_easy_ge9_of_12"]
    lines.extend(
        [
            "",
            f"- **75 条需求通过次数分布（0–12 次配置）**：`{ang_a['solve_count_histogram_of_12']}`；`0/12` 全军覆没共 **{hard_sum['hard_0_of_12']['n']}** 条（中位行数 {hard_sum['hard_0_of_12']['median_loc']}、中位实体数 {hard_sum['hard_0_of_12']['median_entity_count']}）vs `>=9/12` 易解共 **{hard_sum['easy_ge9_of_12']['n']}** 条（中位行数 {hard_sum['easy_ge9_of_12']['median_loc']}、中位实体数 {hard_sum['easy_ge9_of_12']['median_entity_count']}）。",
            "",
            "## Angle B：推理 Token 经济学、截断解剖与 `vanilla_gcr` 成本占比",
            "",
            "### B1. 唯一截断 API 调用解剖（按模型去重 `vanilla_gcr` 首轮复用）",
            "",
            "| 模型 | 唯一截断调用数 | 提取失败数 | 输出<=50 Token 数 | 中位推理 Token | 中位输出 Token | 推理占总完成 Token 中位占比 |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for m, s in ang_b["truncation_anatomy"]["unique_truncated_calls_by_model"].items():
        if s["count"] == 0:
            lines.append(f"| `{m}` | 0 | 0 | 0 | - | - | - |")
        else:
            lines.append(
                f"| `{m}` | {s['count']} | {s['ext_fail_count']} | {s['near_zero_output_le50_count']} | "
                f"{s['median_reasoning_tokens']} | {s['median_output_tokens']} | {s['median_reasoning_share']:.1%} |"
            )

    lines.extend(
        [
            "",
            "### B2. `vanilla_gcr` 总计算成本归属分布（首轮即过 vs 修复通过 vs 最终仍失败轨迹成本占比）",
            "",
            "| 模型 | 结果归属 | 样本数 | LLM 调用占比 | 总 Token 占比 | 推理 Token 占比 | 总耗时占比 |",
            "| :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for m, sp in ang_b["vanilla_gcr_compute_allocation"].items():
        for bk in ("r1_pass", "repaired_to_pass", "final_fail"):
            v = sp[bk]
            lines.append(
                f"| `{m}` | `{bk}` | {v['n']} | {v['calls_share']:.1%} | {v['token_share']:.1%} | {v['reasoning_token_share']:.1%} | {v['latency_share']:.1%} |"
            )

    lines.extend(
        [
            "",
            "## Angle C：`vanilla_gcr` 错误黏滞度排行与局部改写差异度",
            "",
            f"- 全部相邻失败轮次转移数：**{ang_c['total_failed_round_transitions']}**",
            "",
            "### C1. 黏滞度最高的 Top 12 归一化诊断模板（按跨轮持续率排序）",
            "",
            "| 类型 | 归一化诊断 | $t$ 轮出现 | $t+1$ 消除(率) | $t+1$ 持续(黏滞率) | $t+1$ 跨轮新引入次数 |",
            "| :--- | :--- | :---: | :---: | :---: | :---: |",
        ]
    )
    for item in ang_c["top20_pattern_stickiness"][:12]:
        msg_esc = item["normalized_message"].replace("|", "\\|")
        lines.append(
            f"| `{item['kind']}` | `{msg_esc}` | {item['present_at_t']} | "
            f"{item['resolved_at_t_plus_1']} ({item['resolved_rate']:.1%}) | "
            f"{item['persisted_at_t_plus_1']} ({item['persistence_rate']:.1%}) | "
            f"{item['newly_introduced_at_t_plus_1']} |"
        )

    lines.extend(
        [
            "",
            "### C2. 不同轨迹结果的局部改写差异度对比（观测共现，非因果归因）",
            "",
            "| 转移类别 | 转移次数 | 行序列差异度 1-ratio (均值/中位) | 实改行占比(均值/中位) | 块变动率(均值/中位) |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ]
    )
    for gname, gs in ang_c["edit_aggressiveness_by_outcome"].items():
        lines.append(
            f"| `{gname}` | {gs['transitions_n']} | {gs['line_seq_dissimilarity_mean']} / {gs['line_seq_dissimilarity_median']} | "
            f"{gs['modified_line_fraction_mean']} / {gs['modified_line_fraction_median']} | "
            f"{gs['block_change_ratio_mean']} / {gs['block_change_ratio_median']} |"
        )

    cov = ang_d["csr_gain_by_static_card_coverage"]
    lines.extend(
        [
            "",
            "## Angle D：`Pool 0` 静态 3 卡覆盖范围与 `few_shot` 诊断消解机制",
            "",
            f"- 当前 `few_shot` 固定使用 `{ang_d['static_few_shot_card_ids']}`，已覆盖 `state_machine` 与 `constraint` 等标签（`{ang_d['static_covered_tags']}`）；标签层面未覆盖 `split1_dev_diag` 中的 **`{ang_d['uncovered_eval_tags']}`**（其余 {ang_d['unused_pool0_cards_count']} 张未用卡片不等于 15 类未覆盖构造）。",
            f"- **全覆盖标签子集** (N={cov['tags_fully_covered_by_3_cards']['n_requirements']}): Pooled `zero_shot`={cov['tags_fully_covered_by_3_cards']['pooled_zero_shot_csr']:.1%} $\\rightarrow$ `few_shot`={cov['tags_fully_covered_by_3_cards']['pooled_few_shot_csr']:.1%} ({cov['tags_fully_covered_by_3_cards']['pooled_delta_csr']:+.1%})",
            f"- **含未覆盖标签（`action`/`flow` 等）子集** (N={cov['contains_uncovered_tag_action_flow_etc']['n_requirements']}): Pooled `zero_shot`={cov['contains_uncovered_tag_action_flow_etc']['pooled_zero_shot_csr']:.1%} $\\rightarrow$ `few_shot`={cov['contains_uncovered_tag_action_flow_etc']['pooled_few_shot_csr']:.1%} ({cov['contains_uncovered_tag_action_flow_etc']['pooled_delta_csr']:+.1%})",
            f"- `few_shot` 总失败轨迹 **{ang_d['failed_few_shot_trajectories_total']}** 条中，有 **{ang_d['failed_few_shot_with_uncovered_tags']}** 条包含静态 3 卡未覆盖标签。",
            "",
            "### D1. `few_shot` 相比 `zero_shot` 报错案例数降幅最大的 Top 10 诊断模板",
            "",
            "| 类型 | 归一化诊断 | `zero_shot` 案例数 | `few_shot` 案例数 | 变化量 |",
            "| :--- | :--- | :---: | :---: | :---: |",
        ]
    )
    for sh in ang_d["largest_diagnostic_pattern_shifts_few_vs_zero"][:10]:
        msg_esc = sh["normalized_message"].replace("|", "\\|")
        lines.append(
            f"| `{sh['kind']}` | `{msg_esc}` | {sh['zero_shot_failed_cases']} | {sh['few_shot_failed_cases']} | **{sh['delta_cases']:+d}** |"
        )

    lines.extend(
        [
            "",
            "## Angle E：三模型互补性（Venn）与异质失败画像矩阵",
            "",
            "| 基线 | 全过 | 恰 2 过 | 独 DeepSeek | 独 Qwen | 独 GLM | 全败 | 3 模型联合并集 CSR |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for b in ALL_BASELINES:
        vb = ang_e["venn_overlap_by_baseline"][b]
        c = vb["counts"]
        two_n = c.get("ds_and_qw_only", 0) + c.get("ds_and_gl_only", 0) + c.get("qw_and_gl_only", 0)
        lines.append(
            f"| `{b}` | {c.get('all_3_pass', 0)} | {two_n} | {c.get('only_deepseek', 0)} | "
            f"{c.get('only_qwen', 0)} | {c.get('only_glm', 0)} | {c.get('none_pass', 0)} | "
            f"{vb['oracle_3model_union_pass']}/75 ({vb['oracle_3model_union_csr']:.1%}) |"
        )

    lines.extend(
        [
            "",
            "## Angle F：有效模型结构完整度与 9 例 `RPA-Del` 净删减 / 10 例 `S1` 遗漏明细",
            "",
            f"- 清晰源码建模声明净减少 `RPA-Del` 轨迹共 **{len(ang_f['rpa_del_clear_statement_drops_table'])}** 条（其中 Qwen 占多数，单次最高净删 {min((x['modeling_statement_delta'] for x in ang_f['rpa_del_clear_statement_drops_table']), default=0)} 条声明语句）；确认 `S1` 遗漏共 **{len(ang_f['confirmed_s1_omissions_table'])}** 条（详细逐条表见 `RQ1_MULTI_ANGLE_ANALYSIS.json`）。",
            "",
            "## 七、基于全部多维度数据的下一步行动研判",
            "",
        ]
    )
    for item in imp:
        lines.extend(
            [
                f"### {item['finding_id']}. {item['title']}",
                f"- **数据证据**：{item['evidence']}",
                f"- **后续决策建议**：{item['next_step_decision']}",
                "",
            ]
        )
    return "\n".join(lines) + "\n"


def run_multi_angle_analysis() -> dict[str, Any]:
    rows, refs, _ = load_inputs()
    deep_data = json.loads(ANALYSIS_JSON_OUT.read_text(encoding="utf-8"))
    gcr_audit = json.loads((OUT / "GCR_SOURCE_AUDIT.json").read_text(encoding="utf-8"))

    ang_a = analyze_angle_a_construct_and_scale(rows, refs)
    ang_b = analyze_angle_b_reasoning_and_truncation(rows, refs)
    ang_c = analyze_angle_c_stickiness_and_scope(rows, gcr_audit)
    ang_d = analyze_angle_d_pool0_mechanism(rows, refs)
    ang_e = analyze_angle_e_cross_model(rows, refs, deep_data)
    ang_f = analyze_angle_f_quality_and_cases(rows, deep_data)
    imp = build_decision_implications(ang_a, ang_b, ang_c, ang_d, ang_e, ang_f)

    report = {
        "meta": {
            "scope": "split1_dev_diag (N=75 distinct requirements, 3 pinned single-snapshot models x 4 baselines = 900 trajectory records)",
            "analysis_nature": "post_hoc_multi_angle_exploratory_empirical_analysis",
            "external_llm_api_calls": 0,
            "blind_split_accessed": False,
        },
        "angle_a_construct_and_scale": ang_a,
        "angle_b_reasoning_and_truncation": ang_b,
        "angle_c_repair_stickiness_and_edit_scope": ang_c,
        "angle_d_pool0_mechanism": ang_d,
        "angle_e_cross_model_profiles": ang_e,
        "angle_f_quality_and_deletions": ang_f,
        "decision_implications": imp,
    }
    dump_json(MULTI_JSON_OUT, report)
    MULTI_MD_OUT.write_text(render_markdown(report), encoding="utf-8")
    return report


def main() -> None:
    report = run_multi_angle_analysis()
    print(
        f"Generated {MULTI_JSON_OUT.name} & {MULTI_MD_OUT.name}: "
        f"hard_0_of_12={len(report['angle_a_construct_and_scale']['universally_unsolved_0_of_12'])}, "
        f"transitions={report['angle_c_repair_stickiness_and_edit_scope']['total_failed_round_transitions']}, "
        f"clear_rpa_del={len(report['angle_f_quality_and_deletions']['rpa_del_clear_statement_drops_table'])}, "
        f"confirmed_s1={len(report['angle_f_quality_and_deletions']['confirmed_s1_omissions_table'])}"
    )


if __name__ == "__main__":
    main()
