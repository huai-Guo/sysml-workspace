"""
Stage 2C: Offline Statistical, Mechanistic, and Design-Audit Analysis for RQ1.

Reads ONLY the frozen pinned-snapshot Split 1 Dev Diag evidence and Phase 2B RQ1
artifacts (0 external LLM API calls, 0 Split 2 / split1_dev_val access).
Outputs:
  - research/results/rq1_open_coding/RQ1_DEEP_ANALYSIS.json
  - research/results/rq1_open_coding/RQ1_DEEP_ANALYSIS.md
"""
from __future__ import annotations

import json
import math
import random
import re
from collections import Counter, defaultdict
from typing import Any

from causal_triage import masked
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

ANALYSIS_JSON_OUT = OUT / "RQ1_DEEP_ANALYSIS.json"
ANALYSIS_MD_OUT = OUT / "RQ1_DEEP_ANALYSIS.md"

DISPLAY_MODEL_MAP = {
    "dashscope__deepseek-v4.1-flash": "dashscope/deepseek-v4.1-flash",
    "qwen4-max": "qwen4-max",
    "zhipu__glm-5.4": "zhipu/glm-5.4",
}

MCNEMAR_PAIRS: tuple[tuple[str, str], ...] = (
    ("few_shot", "zero_shot"),
    ("cot", "zero_shot"),
    ("vanilla_gcr", "zero_shot"),
    ("vanilla_gcr", "few_shot"),
)

# ---------------------------------------------------------------------------
# 1. Pure-Python Statistical Primitives
# ---------------------------------------------------------------------------


def mcnemar_exact_two_sided(b: int, c: int) -> float:
    """Exact two-sided binomial McNemar p-value from discordant counts (b, c), unrounded."""
    if b < 0 or c < 0:
        raise ValueError("Discordant counts must be non-negative.")
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return min(1.0, 2.0 * tail)


def holm_bonferroni(p_values: list[float]) -> list[float]:
    """Step-down Holm-Bonferroni adjusted p-values (unrounded) preserving original index order."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p_val) in enumerate(indexed):
        factor = m - rank
        cand = min(1.0, max(0.0, float(p_val) * factor))
        running_max = max(running_max, cand)
        adjusted[orig_idx] = min(1.0, running_max)
    return adjusted


def _assign_midranks(abs_vals: list[float]) -> tuple[list[float], float]:
    """Compute average ranks (1-based) and tie correction sum(t^3 - t)."""
    n = len(abs_vals)
    order = sorted(range(n), key=lambda i: abs_vals[i])
    ranks = [0.0] * n
    tie_sum = 0.0
    i = 0
    while i < n:
        j = i + 1
        while j < n and abs_vals[order[j]] == abs_vals[order[i]]:
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        t = j - i
        if t > 1:
            tie_sum += float(t**3 - t)
        for k in range(i, j):
            ranks[order[k]] = avg_rank
        i = j
    return ranks, tie_sum


def _wilcoxon_exact_dp_p(n: int, w_stat: int) -> float:
    """Exact two-sided Wilcoxon signed-rank p-value when n <= 20 and no ties."""
    total_w = n * (n + 1) // 2
    dp = [0] * (total_w + 1)
    dp[0] = 1
    for rank in range(1, n + 1):
        for s in range(total_w, rank - 1, -1):
            dp[s] += dp[s - rank]
    lower_tail = sum(dp[0 : w_stat + 1]) / (2**n)
    return min(1.0, 2.0 * lower_tail)


def wilcoxon_signed_rank(diffs: list[float]) -> dict[str, Any]:
    """Two-sided Wilcoxon signed-rank test (exact DP for n<=20 without ties, else normal approx)."""
    n_total = len(diffs)
    nz = [d for d in diffs if abs(d) > 1e-12]
    n_nz = len(nz)
    sorted_all = sorted(diffs)
    median_diff = (
        0.5 * (sorted_all[n_total // 2 - 1] + sorted_all[n_total // 2])
        if n_total and n_total % 2 == 0
        else (sorted_all[n_total // 2] if n_total else 0.0)
    )
    mean_diff = sum(diffs) / n_total if n_total else 0.0

    if n_nz == 0:
        return {
            "n_total": n_total,
            "n_nonzero": 0,
            "mean_diff": round(mean_diff, 4),
            "median_diff": round(median_diff, 4),
            "w_stat": 0.0,
            "p_value": 1.0,
            "method": "degenerate_all_zero",
        }

    abs_vals = [abs(d) for d in nz]
    ranks, tie_sum = _assign_midranks(abs_vals)
    w_plus = sum(r for d, r in zip(nz, ranks) if d > 0)
    w_minus = sum(r for d, r in zip(nz, ranks) if d < 0)
    w_min = min(w_plus, w_minus)

    if n_nz <= 20 and tie_sum == 0.0:
        p_val = _wilcoxon_exact_dp_p(n_nz, round(w_min))
        method = "exact_dp"
    else:
        mu = n_nz * (n_nz + 1) / 4.0
        var = (n_nz * (n_nz + 1) * (2 * n_nz + 1) - 0.5 * tie_sum) / 24.0
        if var <= 0:
            p_val = 1.0
        else:
            diff_abs = abs(w_min - mu)
            z = max(0.0, diff_abs - 0.5) / math.sqrt(var)
            p_val = min(1.0, math.erfc(z / math.sqrt(2.0)))
        method = "normal_approx_tie_corrected"

    return {
        "n_total": n_total,
        "n_nonzero": n_nz,
        "mean_diff": round(mean_diff, 4),
        "median_diff": round(median_diff, 4),
        "w_stat": round(w_min, 2),
        "p_value": p_val,
        "method": method,
    }


def cluster_paired_bootstrap_ci(
    vals_a: list[float],
    vals_b: list[float],
    n_boot: int = 5000,
    seed: int = 42,
) -> dict[str, float]:
    """Paired bootstrap CI resampling requirement clusters (each index = 1 distinct requirement)."""
    if len(vals_a) != len(vals_b) or not vals_a:
        raise ValueError("Aligned non-empty paired vectors required.")
    diffs = [float(a) - float(b) for a, b in zip(vals_a, vals_b)]
    n = len(diffs)
    observed = sum(diffs) / n
    rng = random.Random(seed)
    boot_means: list[float] = []
    for _ in range(n_boot):
        s = 0.0
        for _ in range(n):
            s += diffs[rng.randrange(n)]
        boot_means.append(s / n)
    boot_means.sort()
    lo_idx = int(0.025 * n_boot)
    hi_idx = min(n_boot - 1, int(0.975 * n_boot))
    return {
        "diff_mean": round(observed, 4),
        "ci95_low": round(boot_means[lo_idx], 4),
        "ci95_high": round(boot_means[hi_idx], 4),
    }


# ---------------------------------------------------------------------------
# 2. Extended Comment/String-Safe Statement & Declaration Scanner
# ---------------------------------------------------------------------------

_LEAD_MOD_RE = re.compile(
    r"^(?:(?:public|private|protected|abstract|variation|individual|ref|readonly|derived|in|out|inout|return)\s+)+"
)

_FAMILY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("import_alias", re.compile(r"^(?:import|alias)\b")),
    ("package", re.compile(r"^package\b")),
    ("flow", re.compile(r"^flow\b")),
    (
        "connection_interface",
        re.compile(
            r"^(?:connection|interface|allocation)\s+def\b"
            r"|^(?:connection|interface|allocation|connect|bind|allocate)\b"
        ),
    ),
    (
        "transition_succession",
        re.compile(r"^(?:transition|succession)\b|^first\b.*\bthen\b|^then\b"),
    ),
    (
        "constraint_requirement",
        re.compile(
            r"^(?:constraint|requirement|verification|analysis|use\s+case|case)\s+def\b"
            r"|^(?:assert\s+constraint|require\s+constraint|assume\s+constraint|"
            r"constraint|requirement|verification|analysis|satisfy|verify|objective|use\s+case|case|subject)\b"
        ),
    ),
    ("port", re.compile(r"^port(?:\s+def)?\b")),
    (
        "behavior_def_usage",
        re.compile(
            r"^(?:action|state|calc|calculation)\s+def\b"
            r"|^(?:perform\s+action|perform|exhibit\s+state|exhibit|action|state|calc|calculation|entry\s+action|do\s+action|exit\s+action)\b"
        ),
    ),
    (
        "structure_def",
        re.compile(
            r"^(?:part|item|attribute|enum|enumeration|occurrence|metadata|datatype|struct|assoc)\s+def\b"
        ),
    ),
    (
        "structure_usage",
        re.compile(r"^(?:part|item|attribute|enum|occurrence|metadata|end)\b"),
    ),
)


def _split_top_statements(clean_src: str) -> list[str]:
    """Split comment/string-masked source on ; { } while preserving structural headers."""
    stmts: list[str] = []
    buf: list[str] = []
    for ch in clean_src:
        if ch in {";", "{", "}"}:
            seg = re.sub(r"\s+", " ", "".join(buf)).strip()
            if seg:
                stmts.append(seg)
            buf.clear()
        else:
            buf.append(ch)
    tail = re.sub(r"\s+", " ", "".join(buf)).strip()
    if tail:
        stmts.append(tail)
    return stmts


def scan_extended_statements(source: str) -> dict[str, Any]:
    """
    Comment/string-safe statement-family counter covering flows, connections,
    transitions, constraints, requirements, behaviors, ports, and structures.
    """
    clean = masked(source or "")
    counts: dict[str, int] = {fam: 0 for fam, _ in _FAMILY_PATTERNS}
    counts["other_stmt"] = 0
    matched_examples: dict[str, list[str]] = defaultdict(list)

    for raw_stmt in _split_top_statements(clean):
        norm = _LEAD_MOD_RE.sub("", raw_stmt).strip()
        if not norm:
            continue
        assigned = False
        for fam, pat in _FAMILY_PATTERNS:
            if pat.match(norm):
                counts[fam] += 1
                if len(matched_examples[fam]) < 5:
                    matched_examples[fam].append(norm[:100])
                assigned = True
                break
        if not assigned:
            counts["other_stmt"] += 1

    modeling_families = (
        "structure_def",
        "structure_usage",
        "port",
        "connection_interface",
        "flow",
        "behavior_def_usage",
        "transition_succession",
        "constraint_requirement",
    )
    modeling_total = sum(counts[f] for f in modeling_families)
    return {
        "counts": counts,
        "modeling_total": modeling_total,
        "package_count": counts["package"],
        "import_alias_count": counts["import_alias"],
        "examples": dict(matched_examples),
    }


# ---------------------------------------------------------------------------
# 3. Section 1: Exploratory Paired Statistical Analysis & Baseline Decomposition
# ---------------------------------------------------------------------------


def _ordered_records_by_model_baseline(
    rows: list[dict[str, Any]],
    ordered_sids: list[str],
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    by_mb: dict[str, dict[str, dict[str, dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(dict)
    )
    for r in rows:
        by_mb[r["model"]][r["baseline"]][r["sample_id"]] = r
    out: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for model_dir in MODELS:
        disp = DISPLAY_MODEL_MAP[model_dir]
        out[disp] = {}
        for baseline in (*SINGLE, "vanilla_gcr"):
            out[disp][baseline] = [by_mb[disp][baseline][sid] for sid in ordered_sids]
    return out


def analyze_section1_statistics(
    rows: list[dict[str, Any]],
    refs: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    ordered_sids = sorted(refs.keys())
    mb = _ordered_records_by_model_baseline(rows, ordered_sids)
    n_req = len(ordered_sids)

    # 1.1 Declared 12-test McNemar family (3 models x 4 baseline pairs)
    mcnemar_tests: list[dict[str, Any]] = []
    for disp_model, baselines in mb.items():
        for b_new, b_old in MCNEMAR_PAIRS:
            recs_a = baselines[b_new]
            recs_b = baselines[b_old]
            va = [1.0 if r["valid"] else 0.0 for r in recs_a]
            vb = [1.0 if r["valid"] else 0.0 for r in recs_b]
            both_pass = sum(1 for a, b in zip(va, vb) if a == 1.0 and b == 1.0)
            b_only_new = sum(1 for a, b in zip(va, vb) if a == 1.0 and b == 0.0)
            c_only_old = sum(1 for a, b in zip(va, vb) if a == 0.0 and b == 1.0)
            both_fail = n_req - both_pass - b_only_new - c_only_old
            p_raw = mcnemar_exact_two_sided(b_only_new, c_only_old)
            ci = cluster_paired_bootstrap_ci(va, vb, n_boot=5000, seed=42)
            mcnemar_tests.append(
                {
                    "model": disp_model,
                    "pair": f"{b_new} vs {b_old}",
                    "n_requirements": n_req,
                    "pass_new": int(sum(va)),
                    "pass_old": int(sum(vb)),
                    "both_pass": both_pass,
                    "new_only_pass": b_only_new,
                    "old_only_pass": c_only_old,
                    "both_fail": both_fail,
                    "delta_csr": ci["diff_mean"],
                    "ci95_low": ci["ci95_low"],
                    "ci95_high": ci["ci95_high"],
                    "p_raw": p_raw,
                }
            )

    full_holm = holm_bonferroni([t["p_raw"] for t in mcnemar_tests])
    for t, padj in zip(mcnemar_tests, full_holm):
        t["p_holm_12"] = padj

    # Also compute per-model 4-test Holm for full reporting transparency
    for idx in range(0, len(mcnemar_tests), 4):
        sub_holm = holm_bonferroni([t["p_raw"] for t in mcnemar_tests[idx : idx + 4]])
        for j, padj in enumerate(sub_holm):
            mcnemar_tests[idx + j]["p_holm_per_model_4"] = padj

    # 1.2 Vanilla GCR disjoint decomposition: r1_pass vs repaired_to_pass
    gcr_decomp: dict[str, dict[str, Any]] = {}
    for disp_model, baselines in mb.items():
        r1_pass = []
        repaired_pass = []
        still_fail = []
        for r in baselines["vanilla_gcr"]:
            rounds = r.get("rounds") or []
            if rounds and rounds[0].get("valid"):
                r1_pass.append(r)
            elif r.get("valid"):
                repaired_pass.append(r)
            else:
                still_fail.append(r)

        def _grp_stats(grp: list[dict[str, Any]]) -> dict[str, Any]:
            if not grp:
                return {"n": 0, "ent_f1_mean": None, "rel_f1_mean": None}
            return {
                "n": len(grp),
                "ent_f1_mean": round(
                    sum((x.get("topology") or {}).get("entity_f1", 0.0) for x in grp) / len(grp), 4
                ),
                "rel_f1_mean": round(
                    sum((x.get("topology") or {}).get("relation_f1", 0.0) for x in grp) / len(grp), 4
                ),
                "avg_final_round": round(sum(float(x.get("final_round") or 0) for x in grp) / len(grp), 2),
            }

        gcr_decomp[disp_model] = {
            "r1_pass_equals_zero_shot": _grp_stats(r1_pass),
            "repaired_to_pass": _grp_stats(repaired_pass),
            "still_fail_count": len(still_fail),
        }

    # 1.3 Exploratory conditional matched-subset structural-match comparison
    # Never run on zero_shot vs vanilla_gcr (identical R1 pass items).
    # Apply conservative N < 10 display threshold: descriptive diffs only when N < 10.
    cond_pairs = (
        ("vanilla_gcr", "few_shot"),
        ("few_shot", "zero_shot"),
        ("cot", "zero_shot"),
    )
    conditional_overlap: list[dict[str, Any]] = []
    for disp_model, baselines in mb.items():
        for b_a, b_b in cond_pairs:
            recs_a = baselines[b_a]
            recs_b = baselines[b_b]
            shared = [
                (ra, rb)
                for ra, rb in zip(recs_a, recs_b)
                if ra.get("valid") and rb.get("valid")
            ]
            n_shared = len(shared)
            ent_diffs = [
                (ra.get("topology") or {}).get("entity_f1", 0.0)
                - (rb.get("topology") or {}).get("entity_f1", 0.0)
                for ra, rb in shared
            ]
            rel_diffs = [
                (ra.get("topology") or {}).get("relation_f1", 0.0)
                - (rb.get("topology") or {}).get("relation_f1", 0.0)
                for ra, rb in shared
            ]
            entry: dict[str, Any] = {
                "model": disp_model,
                "pair": f"{b_a} vs {b_b}",
                "n_shared_valid": n_shared,
                "mean_ent_f1_a": round(
                    sum((ra.get("topology") or {}).get("entity_f1", 0.0) for ra, _ in shared) / n_shared,
                    4,
                )
                if n_shared
                else None,
                "mean_ent_f1_b": round(
                    sum((rb.get("topology") or {}).get("entity_f1", 0.0) for _, rb in shared) / n_shared,
                    4,
                )
                if n_shared
                else None,
                "mean_rel_f1_a": round(
                    sum((ra.get("topology") or {}).get("relation_f1", 0.0) for ra, _ in shared) / n_shared,
                    4,
                )
                if n_shared
                else None,
                "mean_rel_f1_b": round(
                    sum((rb.get("topology") or {}).get("relation_f1", 0.0) for _, rb in shared) / n_shared,
                    4,
                )
                if n_shared
                else None,
            }
            if n_shared >= 10:
                entry["wilcoxon_ent_f1"] = wilcoxon_signed_rank(ent_diffs)
                entry["wilcoxon_rel_f1"] = wilcoxon_signed_rank(rel_diffs)
                entry["analysis_mode"] = "exploratory_wilcoxon_n_ge_10"
            else:
                entry["descriptive_ent_diff_mean"] = (
                    round(sum(ent_diffs) / n_shared, 4) if n_shared else None
                )
                entry["descriptive_rel_diff_mean"] = (
                    round(sum(rel_diffs) / n_shared, 4) if n_shared else None
                )
                entry["analysis_mode"] = "descriptive_only_n_lt_10"
            conditional_overlap.append(entry)

    # 1.4 Exploratory stratification by subset and difficulty (descriptive only, no p-values)
    stratified: dict[str, Any] = {}
    for disp_model, baselines in mb.items():
        stratified[disp_model] = {}
        for baseline, recs in baselines.items():
            by_sub: dict[str, dict[str, Any]] = {}
            for sub_name, pred in (
                ("engineering_system", lambda r: not str(r.get("relative_path", "")).startswith("Simple Tests/")),
                ("grammar_stress_test", lambda r: str(r.get("relative_path", "")).startswith("Simple Tests/")),
            ):
                grp = [r for r in recs if pred(r)]
                by_sub[sub_name] = {
                    "n": len(grp),
                    "csr": round(sum(1 for r in grp if r["valid"]) / len(grp), 4) if grp else 0.0,
                    "any_trunc": round(sum(1 for r in grp if r["truncated"]) / len(grp), 4) if grp else 0.0,
                    "mean_reason_tok": round(
                        sum(float(r.get("total_reasoning_tokens") or 0) for r in grp) / len(grp), 1
                    )
                    if grp
                    else 0.0,
                }
            by_diff: dict[str, dict[str, Any]] = {}
            for diff in ("simple", "medium", "complex"):
                grp = [r for r in recs if (r.get("metadata") or {}).get("difficulty") == diff]
                by_diff[diff] = {
                    "n": len(grp),
                    "csr": round(sum(1 for r in grp if r["valid"]) / len(grp), 4) if grp else 0.0,
                    "any_trunc": round(sum(1 for r in grp if r["truncated"]) / len(grp), 4) if grp else 0.0,
                    "mean_reason_tok": round(
                        sum(float(r.get("total_reasoning_tokens") or 0) for r in grp) / len(grp), 1
                    )
                    if grp
                    else 0.0,
                }
            stratified[disp_model][baseline] = {"by_subset": by_sub, "by_difficulty": by_diff}

    return {
        "note": "Post-hoc exploratory paired analysis on 75 requirements (Split 1 Dev Diag); distinct requirements do not guarantee statistical independence across source variants.",
        "mcnemar_12test_family": mcnemar_tests,
        "vanilla_gcr_disjoint_decomposition": gcr_decomp,
        "conditional_matched_valid_overlap": conditional_overlap,
        "exploratory_stratification_descriptive": stratified,
    }


# ---------------------------------------------------------------------------
# 4. Section 2: Explicit Failure Sub-patterns, Breadth, and Co-occurrence
# ---------------------------------------------------------------------------

_C12_SUBPATTERNS: tuple[tuple[str, str, Any], ...] = (
    (
        "unqualified_or_bare_import",
        "Bare/malformed import or missing visibility modifier",
        lambda clean, dmsgs: bool(re.search(r"(?m)^\s*import\s+[A-Za-z_]", clean))
        or any("'import'" in m and "mismatched" in m or "no viable alternative at input 'import'" in m for m in dmsgs),
    ),
    (
        "legacy_v1_or_unsupported_keyword",
        "Legacy v1 / unsupported keywords (signal/profile/stereotype/association/block/connects/stakeholder)",
        lambda clean, dmsgs: bool(
            re.search(
                r"\b(?:profile\s+def|stereotype\s+def|signal\s+def|association\s+def|flow\s+property|"
                r"block\b|stakeholder\s+def|connects\b|usecase\b|requirement\s+def\s+FunctionalRequirement)\b",
                clean,
            )
        )
        or any("'stakeholder'" in m or "'signal'" in m or "'stereotype'" in m or "'profile'" in m for m in dmsgs),
    ),
    (
        "alias_equals_drift",
        "Alias written with '=' instead of 'for'",
        lambda clean, _d: bool(re.search(r"\balias\s+[^\n;=]+\s*=", clean)),
    ),
    (
        "flow_or_succession_syntax_order",
        "Malformed flow/succession/transition ordering or syntax",
        lambda clean, dmsgs: bool(
            re.search(
                r"\bflow\s+from\s+[^;{}]+\s+to\s+[^;{}]+\s+of\b"
                r"|\bsuccession\s+[A-Za-z_]\w*\s*\{"
                r"|\btransition\s+[^;{}]*\bif\b[^;{}]*\baccept\b",
                clean,
            )
        )
        or any(
            any(tok in m for tok in ("'then'", "'first'", "'succession'", "'from'", "'to'", "'transition'"))
            for m in dmsgs
        ),
    ),
    (
        "expression_or_constraint_body_syntax",
        "Malformed constraint/expression/equality/invocation body",
        lambda clean, dmsgs: bool(
            re.search(r"\b(?:constraint|require\s+constraint|assert\s+constraint)[^{]*\{[^}]*;[^}]*;[^}]*\}", clean)
            or re.search(r":\s*[A-Za-z_]\w*\s*==", clean)
        )
        or any(tok in m for m in dmsgs for tok in ("'=='", "'='", "'>'", "'<'", "'require'")),
    ),
    (
        "comment_or_lexical_syntax",
        "Lexical / regular comment / identifier quoting error",
        lambda _c, dmsgs: any("RULE_REGULAR_COMMENT" in m or "RULE_STRING_VALUE" in m or "mismatched character" in m for m in dmsgs),
    ),
    (
        "structural_delimiter_or_eof",
        "Delimiter / brace / EOF recovery syntax error",
        lambda _c, dmsgs: any(
            "'}'" in m or "'{'" in m or "';'" in m or "missing EOF" in m or "expecting EOF" in m
            for m in dmsgs
        ),
    ),
)


def _classify_c12_subpatterns(source: str, diagnostics: list[dict[str, Any]]) -> list[str]:
    clean = masked(source or "")
    syn_msgs = [
        str(d.get("message") or "")
        for d in diagnostics
        if d.get("severity") == "error" and d.get("kind") == "syntax"
    ]
    hits = []
    for key_id, _desc, fn in _C12_SUBPATTERNS:
        if fn(clean, syn_msgs):
            hits.append(key_id)
    if not hits and syn_msgs:
        hits.append("other_unclassified_syntax")
    return hits


def analyze_section2_explicit(
    rows: list[dict[str, Any]],
    refs: dict[str, dict[str, Any]],
    annotations: list[dict[str, Any]],
    evidence: list[dict[str, Any]],
) -> dict[str, Any]:
    exp_anns = [a for a in annotations if a.get("pool") == "explicit_failure"]
    ev_by_id = {r["annotation_id"]: r for r in evidence}

    distinct_reqs = {a["sample_id"] for a in exp_anns}
    source_families = {
        str((refs[a["sample_id"]].get("provenance") or {}).get("relative_path", "")).split("/")[0]
        for a in exp_anns
    }

    # Per-category summary including distinct requirement breadth and raw error quantiles
    by_code: dict[str, dict[str, Any]] = {}
    all_codes = sorted(
        {c for a in exp_anns for c in a.get("all_root_causes", [])}
        | {a["primary_root_cause"] for a in exp_anns}
    )
    for code in all_codes:
        prim = [a for a in exp_anns if a["primary_root_cause"] == code]
        all_hits = [a for a in exp_anns if code in (a.get("all_root_causes") or [])]
        raw_loads = sorted(int(a.get("raw_error_count") or 0) for a in prim)
        by_code[code] = {
            "primary_cases": len(prim),
            "all_label_cases": len(all_hits),
            "distinct_requirements_primary": len({a["sample_id"] for a in prim}),
            "distinct_requirements_all_label": len({a["sample_id"] for a in all_hits}),
            "distinct_source_families_all_label": len(
                {
                    str((refs[a["sample_id"]].get("provenance") or {}).get("relative_path", "")).split("/")[0]
                    for a in all_hits
                }
            ),
            "primary_raw_error_sum": sum(raw_loads),
            "primary_raw_error_median": raw_loads[len(raw_loads) // 2] if raw_loads else None,
            "primary_raw_error_p90": raw_loads[min(len(raw_loads) - 1, int(len(raw_loads) * 0.9))]
            if raw_loads
            else None,
            "primary_raw_error_max": max(raw_loads) if raw_loads else None,
        }

    # Co-occurrence matrix across all 120 explicit failures
    cooccur: dict[str, dict[str, int]] = {c: Counter() for c in all_codes}
    for a in exp_anns:
        cs = sorted(set(a.get("all_root_causes") or []))
        for c1 in cs:
            for c2 in cs:
                cooccur[c1][c2] += 1

    # C1.2 sub-pattern mining on both 84 C1.2 coded cases AND all 534 failed single-round trajectories
    c12_recs = [ev_by_id[a["annotation_id"]] for a in exp_anns if "C1.2" in (a.get("all_root_causes") or [])]
    c12_sub_counts: dict[str, dict[str, Any]] = {}
    c12_hits_per_case = []
    for sub_id, desc, _ in (*_C12_SUBPATTERNS, ("other_unclassified_syntax", "Other syntax failure", None)):
        matched_rows = [
            r
            for r in c12_recs
            if sub_id in _classify_c12_subpatterns(r.get("original_source") or "", r.get("original_diagnostics") or [])
        ]
        c12_sub_counts[sub_id] = {
            "description": desc,
            "coded_c12_cases": len(matched_rows),
            "coded_c12_share": round(len(matched_rows) / len(c12_recs), 4) if c12_recs else 0.0,
            "distinct_requirements": len({r["sample_id"] for r in matched_rows}),
            "by_model": dict(Counter(r["model"] for r in matched_rows)),
        }
    for r in c12_recs:
        c12_hits_per_case.append(
            len(_classify_c12_subpatterns(r.get("original_source") or "", r.get("original_diagnostics") or []))
        )

    # Cross-check on all 534 failed single-round trajectories (syntax-blocked subset)
    single_failed = [r for r in rows if r["baseline"] in SINGLE and not r["valid"]]
    syntax_blocked_all = [
        r
        for r in single_failed
        if any(d.get("severity") == "error" and d.get("kind") == "syntax" for d in (r["rounds"][0].get("diagnostics") or []))
    ]
    full_pool_c12: dict[str, Any] = {}
    for sub_id, _desc, _ in (*_C12_SUBPATTERNS, ("other_unclassified_syntax", "Other syntax failure", None)):
        hits = [
            r
            for r in syntax_blocked_all
            if sub_id in _classify_c12_subpatterns(r["rounds"][0].get("source") or "", r["rounds"][0].get("diagnostics") or [])
        ]
        full_pool_c12[sub_id] = {
            "single_round_syntax_blocked_cases": len(hits),
            "share_among_424": round(len(hits) / len(syntax_blocked_all), 4) if syntax_blocked_all else 0.0,
            "distinct_requirements": len({r["sample_id"] for r in hits}),
        }

    # Descriptive comparison of the 53 locally compiled vs 49 unresolved non-empty non-truncated cases
    # Strictly framed as non-uniform-budget local intervention boundary.
    compiled_53 = [r for r in evidence if (r.get("final") or {}).get("valid")]
    unfixed_49 = [
        r
        for r in evidence
        if not (r.get("final") or {}).get("valid")
        and not r.get("empty_output")
        and not r.get("original_output_truncated")
    ]

    def _ev_group_summary(grp: list[dict[str, Any]]) -> dict[str, Any]:
        errs = sorted(len(errors(r.get("original_diagnostics") or [])) for r in grp)
        lines = sorted(len((r.get("original_source") or "").splitlines()) for r in grp)
        steps = sorted(len(r.get("steps") or []) for r in grp)
        return {
            "n": len(grp),
            "by_model": dict(Counter(r["model"] for r in grp)),
            "orig_error_median": errs[len(errs) // 2] if errs else 0,
            "orig_error_p90": errs[min(len(errs) - 1, int(len(errs) * 0.9))] if errs else 0,
            "orig_lines_median": lines[len(lines) // 2] if lines else 0,
            "steps_median": steps[len(steps) // 2] if steps else 0,
            "steps_max": max(steps) if steps else 0,
        }

    return {
        "explicit_sample_size": len(exp_anns),
        "distinct_requirements_covered": len(distinct_reqs),
        "distinct_source_families_covered": len(source_families),
        "by_code": by_code,
        "cooccurrence_matrix": {k: dict(v) for k, v in cooccur.items()},
        "c12_subpatterns_among_84_coded": c12_sub_counts,
        "c12_subpatterns_among_424_single_round_syntax_blocked": full_pool_c12,
        "non_uniform_budget_local_intervention_boundary": {
            "note": "Reflects non-uniform-budget manual Coder 1 intervention stopping depth, NOT automatic-repair algorithm upper bound or intrinsic solvability proof.",
            "compiled_53": _ev_group_summary(compiled_53),
            "unresolved_49": _ev_group_summary(unfixed_49),
        },
        "caveat": (
            "27 of the 49 unresolved cases remain syntax-blocked and candidate assignments may include misclassifications; "
            "therefore downstream C2-C4 categories carry risk of under-detection (observed co-occurrence may be underestimated)."
        ),
    }


# ---------------------------------------------------------------------------
# 5. Section 3: GCR Dynamics, Observational 2x2 Regression, and RPA-Del Audit
# ---------------------------------------------------------------------------


def analyze_section3_gcr(
    rows: list[dict[str, Any]],
    gcr_audit: list[dict[str, Any]],
    silent_adj: list[dict[str, Any]],
) -> dict[str, Any]:
    gcr_rows = [r for r in rows if r["baseline"] == "vanilla_gcr"]

    # 3.1 Round-by-round funnel (Rounds 1..4)
    funnel: dict[str, dict[int, dict[str, int]]] = defaultdict(lambda: defaultdict(Counter))
    for r in gcr_rows:
        rounds = r.get("rounds") or []
        prev_valid = False
        prev_err_n: int | None = None
        for idx, rd in enumerate(rounds, start=1):
            is_valid = bool(rd.get("valid"))
            diags = errors(rd.get("diagnostics") or [])
            err_n = len(diags)
            has_syn = any(d.get("kind") == "syntax" for d in diags)
            is_trunc = bool((rd.get("llm") or {}).get("truncated"))

            for bucket in (r["model"], "ALL"):
                c = funnel[bucket][idx]
                c["active_entered"] += 1
                if is_valid:
                    c["passed"] += 1
                    if idx == 1 or not prev_valid:
                        c["new_passed"] += 1
                else:
                    c["still_failed"] += 1
                if has_syn:
                    c["syntax_blocked"] += 1
                if is_trunc:
                    c["truncated"] += 1
                if prev_err_n is not None:
                    if err_n < prev_err_n:
                        c["errors_decreased"] += 1
                    elif err_n > prev_err_n:
                        c["errors_increased"] += 1
                    else:
                        c["errors_unchanged"] += 1
            prev_valid = is_valid
            prev_err_n = err_n

    funnel_clean = {
        m: {f"round_{k}": dict(sorted(cnt.items())) for k, cnt in sorted(rmap.items())}
        for m, rmap in funnel.items()
    }

    # 3.2 Observational 2x2 table of all 99 block-level regression events
    obs_2x2: Counter[tuple[bool, bool]] = Counter()
    obs_by_model: dict[str, Counter[tuple[bool, bool]]] = defaultdict(Counter)
    obs_by_round: dict[str, Counter[tuple[bool, bool]]] = defaultdict(Counter)
    total_events = 0
    for item in gcr_audit:
        for tr in item.get("transitions") or []:
            b_syn = bool(tr.get("before_syntax_blocked"))
            trans_lbl = f"r{tr['from_round']}->r{tr['to_round']}"
            for reg in tr.get("regressions") or []:
                changed = bool(reg.get("block_source_changed"))
                pair_k = (changed, b_syn)
                obs_2x2[pair_k] += 1
                obs_by_model[item["model"]][pair_k] += 1
                obs_by_round[trans_lbl][pair_k] += 1
                total_events += 1

    # 3.3 Extended statement-scanner audit of all 28 RPA-Del trajectories
    silent_by_key = {(s["sample_id"], s["model"], s["baseline"]): s for s in silent_adj}
    gcr_del_rows = [r for r in gcr_rows if (r.get("stability") or {}).get("delete_to_pass")]
    del_audit_items: list[dict[str, Any]] = []
    del_buckets: Counter[str] = Counter()
    del_buckets_by_model: dict[str, Counter[str]] = defaultdict(Counter)
    del_vs_silent: Counter[str] = Counter()

    focus_families = (
        "structure_def",
        "structure_usage",
        "port",
        "connection_interface",
        "flow",
        "behavior_def_usage",
        "transition_succession",
        "constraint_requirement",
    )
    family_net_deltas: Counter[str] = Counter()
    family_drop_cases: Counter[str] = Counter()

    for r in gcr_del_rows:
        rounds = r.get("rounds") or []
        r1_src = rounds[0].get("source") or ""
        fin_src = rounds[-1].get("source") or ""
        s1 = scan_extended_statements(r1_src)
        sf = scan_extended_statements(fin_src)
        stab = r.get("stability") or {}
        ast_delta = int(stab.get("entity_delta") or 0)
        stmt_delta = sf["modeling_total"] - s1["modeling_total"]
        fam_deltas = {f: sf["counts"][f] - s1["counts"][f] for f in focus_families}
        dropped_fams = [f for f, d in fam_deltas.items() if d < 0]
        added_fams = [f for f, d in fam_deltas.items() if d > 0]
        for f, d in fam_deltas.items():
            family_net_deltas[f] += d
            if d < 0:
                family_drop_cases[f] += 1

        # Conservative observational classification (explicitly keeping mixed_or_undetermined)
        key_drop = any(
            fam_deltas[kf] < 0
            for kf in (
                "connection_interface",
                "flow",
                "behavior_def_usage",
                "transition_succession",
                "constraint_requirement",
                "structure_usage",
                "port",
            )
        )
        if stmt_delta < 0 and key_drop and not added_fams:
            obs_bucket = "source_statements_decreased_clearly"
        elif stmt_delta >= 0 and not dropped_fams:
            obs_bucket = "ast_count_drop_without_source_statement_drop"
        else:
            obs_bucket = "mixed_or_undetermined"

        del_buckets[obs_bucket] += 1
        del_buckets_by_model[r["model"]][obs_bucket] += 1

        sil = silent_by_key.get(key(r))
        if sil is not None:
            del_vs_silent[sil["status"]] += 1
        else:
            del_vs_silent["not_in_30_silent_screen"] += 1

        del_audit_items.append(
            {
                "sample_id": r["sample_id"],
                "model": r["model"],
                "round1_entity_count": stab.get("round1_entity_count"),
                "final_entity_count": stab.get("final_entity_count"),
                "ast_entity_delta": ast_delta,
                "r1_modeling_statements": s1["modeling_total"],
                "final_modeling_statements": sf["modeling_total"],
                "modeling_statement_delta": stmt_delta,
                "family_deltas": {k: v for k, v in fam_deltas.items() if v != 0},
                "observational_bucket": obs_bucket,
                "silent_audit_status": sil["status"] if sil else None,
                "silent_audit_labels": sil["labels"] if sil else None,
                "final_entity_recall": (r.get("topology") or {}).get("entity_recall"),
                "final_relation_f1": (r.get("topology") or {}).get("relation_f1"),
            }
        )

    return {
        "round_by_round_funnel": funnel_clean,
        "regression_observational_2x2": {
            "total_events": total_events,
            "cells": {
                "block_changed__before_syntax_blocked": obs_2x2[(True, True)],
                "block_changed__before_no_syntax_block": obs_2x2[(True, False)],
                "block_unchanged__before_syntax_blocked": obs_2x2[(False, True)],
                "block_unchanged__before_no_syntax_block": obs_2x2[(False, False)],
            },
            "by_model": {
                m: {
                    "changed_with_syntax": c[(True, True)],
                    "changed_no_syntax": c[(True, False)],
                    "unchanged_with_syntax": c[(False, True)],
                    "unchanged_no_syntax": c[(False, False)],
                }
                for m, c in obs_by_model.items()
            },
            "by_transition": {
                tr: {
                    "changed_with_syntax": c[(True, True)],
                    "changed_no_syntax": c[(True, False)],
                    "unchanged_with_syntax": c[(False, True)],
                    "unchanged_no_syntax": c[(False, False)],
                }
                for tr, c in sorted(obs_by_round.items())
            },
            "interpretation_boundary": (
                "Observational table only: unchanged-block new diagnostics may stem from upstream dependency changes "
                "or parser recovery; changed-block new diagnostics do not automatically prove semantic damage."
            ),
        },
        "rpa_del_extended_audit": {
            "total_rpa_del_trajectories": len(gcr_del_rows),
            "observational_bucket_counts": dict(del_buckets),
            "observational_buckets_by_model": {m: dict(c) for m, c in del_buckets_by_model.items()},
            "family_net_statement_deltas": dict(family_net_deltas),
            "family_drop_trajectory_counts": dict(family_drop_cases),
            "overlap_with_30_silent_adjudications": dict(del_vs_silent),
            "trajectories": del_audit_items,
            "interpretation_boundary": (
                "Extended comment/string-safe statement counts cannot cleanly separate true semantic deletion from "
                "renaming, relocation, refactoring, and partial-vs-full AST granularity differences in 'mixed_or_undetermined' cases."
            ),
        },
    }


# ---------------------------------------------------------------------------
# 6. Section 4: Semantic Calibration on 30 Low-Topology Valid Samples
# ---------------------------------------------------------------------------


def analyze_section4_silent(
    rows: list[dict[str, Any]],
    silent_adj: list[dict[str, Any]],
) -> dict[str, Any]:
    row_by_k = {key(r): r for r in rows}
    s01 = [s for s in silent_adj if s["status"] == "source_requirement_coverage_confirmed"]
    gaps = [s for s in silent_adj if s["status"] == "confirmed_requirement_gap"]

    def _topo_summary(grp: list[dict[str, Any]]) -> dict[str, Any]:
        metrics = ("entity_precision", "entity_recall", "entity_f1", "relation_f1")
        out: dict[str, Any] = {"n": len(grp), "distinct_requirements": len({s["sample_id"] for s in grp})}
        for m in metrics:
            vals = sorted(float((row_by_k[(s["sample_id"], s["model"], s["baseline"])]["topology"] or {}).get(m, 0.0)) for s in grp)
            out[f"{m}_mean"] = round(sum(vals) / len(vals), 4) if vals else None
            out[f"{m}_median"] = round(vals[len(vals) // 2], 4) if vals else None
        ratios = sorted(
            float((row_by_k[(s["sample_id"], s["model"], s["baseline"])]["topology"] or {}).get("pred_entity_count", 0))
            / max(1, int((row_by_k[(s["sample_id"], s["model"], s["baseline"])]["topology"] or {}).get("ref_entity_count", 1)))
            for s in grp
        )
        out["pred_to_ref_entity_ratio_mean"] = round(sum(ratios) / len(ratios), 4) if ratios else None
        return out

    obligation_outcomes: Counter[str] = Counter()
    gap_obligation_codes: Counter[str] = Counter()
    for s in silent_adj:
        for ob in s.get("obligations") or []:
            obligation_outcomes[str(ob.get("judgment"))] += 1
            if ob.get("code"):
                gap_obligation_codes[str(ob["code"])] += 1

    checkability_matrix = [
        {
            "code": "S1.3",
            "case_count": 7,
            "obligation_count": gap_obligation_codes.get("S1.3", 0),
            "observed_manifestations": "Constraint/objective downgraded to doc comment or omitted; missing satisfy/verify trace",
            "requirement_only_checkability": "partially_checkable_to_unverifiable",
            "check_rule_for_phase3": (
                "When prompt explicitly requires formal rule/objective/verification trace, check presence of formal "
                "ConstraintUsage/Objective/Satisfy/Verify constructs vs doc-only prose; mark indirect intent as 'unverifiable'."
            ),
        },
        {
            "code": "S1.2",
            "case_count": 3,
            "obligation_count": gap_obligation_codes.get("S1.2", 0),
            "observed_manifestations": "Omitted explicit termination steps or collapsed conditional branch into linear sequence",
            "requirement_only_checkability": "partially_checkable_to_unverifiable",
            "check_rule_for_phase3": (
                "When prompt specifies branching/guard/termination states or steps, check existence of decide/transition/done "
                "constructs; mark subtle step semantics as 'unverifiable'."
            ),
        },
        {
            "code": "S1.1",
            "case_count": 1,
            "obligation_count": gap_obligation_codes.get("S1.1", 0),
            "observed_manifestations": "Missing required directional flow/conveyed interface payload",
            "requirement_only_checkability": "partially_checkable",
            "check_rule_for_phase3": (
                "When prompt specifies transfer/flow between subsystems, check non-zero FlowUsage/InterfaceUsage endpoints "
                "without enforcing identical reference identifiers."
            ),
        },
        {
            "code": "S1.4",
            "case_count": 1,
            "obligation_count": gap_obligation_codes.get("S1.4", 0),
            "observed_manifestations": "Fresh duplicated part instead of shared instance identity",
            "requirement_only_checkability": "mostly_unverifiable_statically",
            "check_rule_for_phase3": (
                "Shared object identity equivalence is hard to verify deterministically from prompt text alone; treat ambiguous "
                "cases honestly as 'unverifiable' unless explicit binding/reference drop is detectable."
            ),
        },
    ]

    return {
        "conditional_denominator_note": (
            "Conditioned on final valid==True AND (Entity-R < 0.60 or Rel-F1 < 0.40): 30 trajectories spanning 20 distinct "
            "requirements. Cannot be extrapolated as overall semantic omission prevalence across all valid models."
        ),
        "total_obligations_audited": sum(obligation_outcomes.values()),
        "obligation_judgment_counts": dict(obligation_outcomes),
        "gap_obligation_code_counts": dict(gap_obligation_codes),
        "s01_vs_confirmed_gaps": {
            "S0.1_source_covered": _topo_summary(s01),
            "confirmed_gaps_S1": _topo_summary(gaps),
        },
        "checkability_matrix": checkability_matrix,
    }


# ---------------------------------------------------------------------------
# 7. Section 5: Curated Case Studies (Deterministic Selection)
# ---------------------------------------------------------------------------


def _excerpt(source: str, max_lines: int = 12) -> str:
    lines = (source or "").splitlines()
    if len(lines) <= max_lines:
        return "\n".join(lines)
    return "\n".join(lines[:max_lines] + [f"... ({len(lines) - max_lines} more lines)"])


def select_curated_case_studies(
    rows: list[dict[str, Any]],
    annotations: list[dict[str, Any]],
    evidence: list[dict[str, Any]],
    gcr_audit: list[dict[str, Any]],
    silent_adj: list[dict[str, Any]],
    rpa_del_items: list[dict[str, Any]],
) -> dict[str, Any]:
    row_by_k = {key(r): r for r in rows}

    # Case 1: High-cascade C1.2 case where compilation succeeds cleanly with few interventions
    c12_candidates = sorted(
        (
            r
            for r in evidence
            if (r.get("final") or {}).get("valid")
            and "C1.2" in (r.get("final_candidate_codes") or [])
            and len(errors(r.get("original_diagnostics") or [])) >= 10
        ),
        key=lambda r: (-len(errors(r.get("original_diagnostics") or [])), len(r.get("original_source") or "")),
    )
    c1 = c12_candidates[0]

    # Case 2: Cross-block / multi-root semantic case (C2 + C3/C4 compiled)
    multi_candidates = sorted(
        (
            r
            for r in evidence
            if (r.get("final") or {}).get("valid")
            and any(c.startswith("C2.") for c in r.get("final_candidate_codes") or [])
            and any(c.startswith(("C3.", "C4.")) for c in r.get("final_candidate_codes") or [])
        ),
        key=lambda r: (len(r.get("original_source") or ""), r["annotation_id"]),
    )
    c2 = multi_candidates[0]

    # Case 3: Observational GCR regression pair (1 block_source_changed=True, 1 block_source_changed=False)
    reg_changed = None
    reg_unchanged = None
    for item in gcr_audit:
        for tr in item.get("transitions") or []:
            for reg in tr.get("regressions") or []:
                if reg["block_source_changed"] and reg_changed is None and reg["after_errors"] >= 2:
                    reg_changed = {
                        "annotation_id": item["annotation_id"],
                        "sample_id": item["sample_id"],
                        "model": item["model"],
                        "transition": f"R{tr['from_round']}->R{tr['to_round']}",
                        "before_syntax_blocked": tr["before_syntax_blocked"],
                        **reg,
                    }
                if not reg["block_source_changed"] and reg_unchanged is None and reg["after_errors"] >= 2:
                    reg_unchanged = {
                        "annotation_id": item["annotation_id"],
                        "sample_id": item["sample_id"],
                        "model": item["model"],
                        "transition": f"R{tr['from_round']}->R{tr['to_round']}",
                        "before_syntax_blocked": tr["before_syntax_blocked"],
                        **reg,
                    }

    # Case 4: Observational RPA-Del pair (1 clear statement drop vs 1 ast-drop-without-stmt-drop or mixed)
    clear_drops = sorted(
        [x for x in rpa_del_items if x["observational_bucket"] == "source_statements_decreased_clearly"],
        key=lambda x: x["modeling_statement_delta"],
    )
    non_clear = sorted(
        [x for x in rpa_del_items if x["observational_bucket"] == "ast_count_drop_without_source_statement_drop"],
        key=lambda x: x["ast_entity_delta"],
    )
    if not non_clear:
        non_clear = [x for x in rpa_del_items if x["observational_bucket"] == "mixed_or_undetermined"]

    # Case 5: S0.1 vs S1.3/S1.2 semantic calibration pair
    s01_short = min(
        [s for s in silent_adj if s["status"] == "source_requirement_coverage_confirmed"],
        key=lambda s: len(s.get("source") or ""),
    )
    s1_short = min(
        [s for s in silent_adj if s["status"] == "confirmed_requirement_gap"],
        key=lambda s: len(s.get("source") or ""),
    )

    def _pack_ev(r: dict[str, Any]) -> dict[str, Any]:
        return {
            "annotation_id": r["annotation_id"],
            "sample_id": r["sample_id"],
            "model": r["model"],
            "baseline": r["baseline"],
            "codes": r["final_candidate_codes"],
            "original_error_count": len(errors(r.get("original_diagnostics") or [])),
            "steps_count": len(r.get("steps") or []),
            "sample_diag_messages": [d["message"] for d in errors(r.get("original_diagnostics") or [])[:4]],
            "original_excerpt": _excerpt(r.get("original_source") or "", 14),
        }

    return {
        "case1_syntax_cascade": _pack_ev(c1),
        "case2_cross_block_semantic": _pack_ev(c2),
        "case3_gcr_regression_pair": {"changed_block": reg_changed, "unchanged_block": reg_unchanged},
        "case4_rpa_del_pair": {
            "clear_statement_drop": clear_drops[0] if clear_drops else None,
            "ast_granularity_or_mixed": non_clear[0] if non_clear else None,
        },
        "case5_semantic_calibration_pair": {
            "s01_covered": {
                "annotation_id": s01_short["annotation_id"],
                "sample_id": s01_short["sample_id"],
                "model": s01_short["model"],
                "baseline": s01_short["baseline"],
                "topology": row_by_k[(s01_short["sample_id"], s01_short["model"], s01_short["baseline"])]["topology"],
                "obligations_count": len(s01_short["obligations"]),
                "excerpt": _excerpt(s01_short["source"], 14),
            },
            "s1_gap": {
                "annotation_id": s1_short["annotation_id"],
                "sample_id": s1_short["sample_id"],
                "model": s1_short["model"],
                "baseline": s1_short["baseline"],
                "labels": s1_short["labels"],
                "topology": row_by_k[(s1_short["sample_id"], s1_short["model"], s1_short["baseline"])]["topology"],
                "gap_obligations": [o["written_obligation"] for o in s1_short["obligations"] if o.get("code")],
                "excerpt": _excerpt(s1_short["source"], 14),
            },
        },
    }


# ---------------------------------------------------------------------------
# 8. Section 6: Falsifiable Evidence-to-Design Audit Matrix
# ---------------------------------------------------------------------------


def build_design_audit_matrix(sec1: dict, sec2: dict, sec3: dict, sec4: dict) -> list[dict[str, Any]]:
    del_buckets = sec3["rpa_del_extended_audit"]["observational_bucket_counts"]
    cells = sec3["regression_observational_2x2"]["cells"]
    return [
        {
            "spec_clause": "Part 2.2/2.4: 首次生成注入 Pool 0 卡片（不增设独立规划调用）",
            "empirical_basis": (
                f"采用全族 Holm-12（α=0.05）为主校正准则（组内 Holm-4 作参考）：few_shot 相比 zero_shot 仅在 DeepSeek "
                f"通过全族 Holm-12 显著提升（+25.3%, exact p={sec1['mcnemar_12test_family'][0]['p_raw']:.2e}, "
                f"Holm-12 p={sec1['mcnemar_12test_family'][0]['p_holm_12']:.2e}）；Qwen（+16.0%, exact p="
                f"{sec1['mcnemar_12test_family'][4]['p_raw']:.4f}, 组内 Holm-4 p={sec1['mcnemar_12test_family'][4]['p_holm_per_model_4']:.4f}, "
                f"全族 Holm-12 p={sec1['mcnemar_12test_family'][4]['p_holm_12']:.4f}）与 GLM（+12.0%, exact p="
                f"{sec1['mcnemar_12test_family'][8]['p_raw']:.4f}, 组内 Holm-4 p={sec1['mcnemar_12test_family'][8]['p_holm_per_model_4']:.4f}, "
                f"全族 Holm-12 p={sec1['mcnemar_12test_family'][8]['p_holm_12']:.4f}）均未通过 α=0.05 全族 Holm-12 校正；"
                "CoT 相比 zero_shot 在三模型均未观察到统计显著的正向编译收益（点估计分别为 -1.3%、+1.3%、+2.7%）。"
            ),
            "audit_status": "有实证动机支撑（严格以全族 Holm-12 为准，不将 Qwen/GLM 写为全族显著）",
            "proposed_revision": "保持无独立规划调用的 <=4 次预算架构；默认优先采用题目实例无关的 Pool 0 条件化检索替代通用 CoT 模板。",
        },
        {
            "spec_clause": "Part 2.4 路径 B: C1.2 解析阻塞先于下游语义修复",
            "empirical_basis": (
                f"C1.2 主因 84/120 (70.0%，覆盖 {sec2['by_code']['C1.2']['distinct_requirements_all_label']}/64 不同需求) 并占 "
                "61.0% 原始诊断负载；单轮失败 424/534 存在语法诊断，定向补库仅直通 2/39。"
            ),
            "audit_status": "有实证动机支撑（注意补库直通与语法阻塞仅作并列动机）",
            "proposed_revision": "规范明确禁止将任何题目名称或案例补丁写入 Agent，所有修复原则与语法卡片均须保持题目实例无关。",
        },
        {
            "spec_clause": "Part 2.4 路径 C: 允许声明式依赖扩展的局部块修改范围",
            "empirical_basis": (
                "显性样本下游共现达 C3.1=11, C2.1=9, C2.3=8, C3.3=8, C4.1=8（且存在 27 条语法阻塞造成的漏检风险）；"
                "GCR 99 个块回归中 33 个属于块文本未变但前轮有语法阻塞的级联/依赖反应。"
            ),
            "audit_status": "有实证动机支撑 + 待验证假设",
            "proposed_revision": "在正式设计中补充明确依赖扩展预算阈值（如最多扩展一跳声明/端口/导入区，防止退化成全文件静默改写）。",
        },
        {
            "spec_clause": "Part 3.2 第二层: 允许修通语法后总诊断数上升的阶段进展裁决",
            "empirical_basis": (
                f"GCR 2x2 观测显示：33/99 ({cells['block_unchanged__before_syntax_blocked']}/99) 新增块级诊断发生在"
                "块文本未改变且前轮存在语法阻塞的转移中，单纯按总错误数单调下降会误杀有效语法解阻塞。"
            ),
            "audit_status": "建议保留并细化判据（核心效果待 Phase 3/4 验证）",
            "proposed_revision": "明确区分“语法阻塞消除 + 文本改动块无新破坏”与“未改块新增报错”，对前者按阶段进展接受，对文本改坏块零容忍。",
        },
        {
            "spec_clause": "Part 3.1/3.2 第三层: 删减通过（RPA-Del）与内容保留守卫",
            "empirical_basis": (
                f"扩展声明扫描拆解 28 条 RPA-Del 显示：{del_buckets.get('source_statements_decreased_clearly', 0)} 条为"
                f"纯源码建模声明净减少，{del_buckets.get('ast_count_drop_without_source_statement_drop', 0)} 条属 AST 计数口径下降但建模声明未减，"
                f"{del_buckets.get('mixed_or_undetermined', 0)} 条属混合/待定因子。"
            ),
            "audit_status": "建议立即修订！单靠 Pilot 实体总数会误判口径波动",
            "proposed_revision": "将第三层保留守卫从‘仅看 Pilot entity_count 下降’升级为‘Extended 声明族计数（flow/connection/transition/constraint/usage）+ Pilot 实体联合校验’。",
        },
        {
            "spec_clause": "Part 3.1 需求覆盖三态检查（covered / missing / unverifiable）",
            "empirical_basis": (
                "30 条低拓扑有效样本（20 条不同需求）核对中，20 条实已覆盖书面义务（S0.1）；10 条明确缺口高度集中于 "
                "S1.3 (7/10 约束/目标/追溯) 与 S1.2 (3/10 行为顺序/分支)，S1.1=1, S1.4=1。"
            ),
            "audit_status": "建议重点聚焦 S1.3 与 S1.2，并严守 unverifiable 不自动放行",
            "proposed_revision": "在覆盖检查协议中显式优先针对 S1.3（形式化 constraint/satisfy/verify vs doc 注释降级）与 S1.2（分支/终止），S1.4 共享实例难静态判定的默认归为 unverifiable。",
        },
        {
            "spec_clause": "Part 3.2 第四层: 编译通过后若发现明确缺失 S1 则继续补全 1 轮",
            "empirical_basis": "RQ1 数据说明有效模型中存在可识别缺口（10/30 低分有效样本），但并未检验额外一轮补全能否在不破坏编译的前提下稳定提升语义质量。",
            "audit_status": "纯待验证假设（RQ1 数据无法证明收益大于风险）",
            "proposed_revision": "在最终规范与未来 Phase 4 评测中明确单列消融开关与停止点双口径对比（首次编译通过 vs 需求补全后）。",
        },
    ]


# ---------------------------------------------------------------------------
# 9. Markdown Rendering & Entrypoint
# ---------------------------------------------------------------------------


def _fmt_p(p: float) -> str:
    return f"{p:.2e}" if p < 1e-4 else f"{p:.4f}"


def render_markdown(report: dict[str, Any]) -> str:
    sec1 = report["section1_statistics"]
    sec2 = report["section2_explicit_failures"]
    sec3 = report["section3_gcr_dynamics"]
    sec4 = report["section4_semantic_calibration"]
    sec5 = report["section5_case_studies"]
    sec6 = report["section6_design_audit_matrix"]

    lines = [
        "# RQ1 阶段 2C 深度实证统计、机理拆解与设计启示审计报告",
        "",
        "- 数据边界：`split1_dev_diag`（$N=75$ 条不同需求，3 个固定单快照模型：`dashscope/deepseek-v4.1-flash`、`qwen4-max`、`zhipu/glm-5.4`）",
        "- 性质声明：全部统计检验均属**事后探索性配对分析（post-hoc exploratory paired analysis）**，以**全族 Holm-12（$\\alpha=0.05$）**为主校正准则（组内 Holm-4 仅作并列参考）；外部 LLM API 调用为 0，严格隔离 `Split 2A/2B` 与 `split1_dev_val`。",
        "",
        "## 一、配对统计检验与基线行为拆解（Section 1）",
        "",
        "### 1.1 声明的 12 组配对 McNemar 精确检验族（3 模型 × 4 对比，CSR@final）",
        "",
        "| 模型 | 对比基线 | 均过 | 仅新过 | 仅旧过 | 均败 | ΔCSR | 需求聚类 Bootstrap 95% CI | Exact p | 组内 Holm(4) | 全族 Holm(12) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for t in sec1["mcnemar_12test_family"]:
        lines.append(
            f"| `{t['model']}` | `{t['pair']}` | {t['both_pass']} | {t['new_only_pass']} | {t['old_only_pass']} | {t['both_fail']} | "
            f"{t['delta_csr']:+.1%} | [{t['ci95_low']:+.1%}, {t['ci95_high']:+.1%}] | {_fmt_p(t['p_raw'])} | "
            f"{_fmt_p(t['p_holm_per_model_4'])} | {_fmt_p(t['p_holm_12'])} |"
        )

    lines.extend(
        [
            "",
            "### 1.2 `vanilla_gcr` 互斥拆解（首轮即通过 vs 经修复通过）",
            "",
            "| 模型 | 首轮即通过 (=zero_shot) N / Ent-F1 / Rel-F1 | 经修复新通过 N / Ent-F1 / Rel-F1 / 平均轮次 | 仍失败 N |",
            "| :--- | :---: | :---: | :---: |",
        ]
    )
    for m, d in sec1["vanilla_gcr_disjoint_decomposition"].items():
        r1 = d["r1_pass_equals_zero_shot"]
        rep = d["repaired_to_pass"]
        lines.append(
            f"| `{m}` | {r1['n']} / {r1['ent_f1_mean']} / {r1['rel_f1_mean']} | "
            f"{rep['n']} / {rep['ent_f1_mean']} / {rep['rel_f1_mean']} / {rep.get('avg_final_round')} | {d['still_fail_count']} |"
        )

    lines.extend(
        [
            "",
            "### 1.3 探索性条件交集配对对比（以 $N \\ge 10$ 为保守检验阈值；已排除同义交集 `zero_shot∩vanilla_gcr`）",
            "",
            "> 口径提醒：下表仅反映“双方均通过编译”这一条件子集上的结构匹配度差异，**不能外推为两种方法的总体语义质量优劣**。",
            "",
            "| 模型 | 有效交集配对 | 交集 N | Ent-F1 (A vs B) | Rel-F1 (A vs B) | Wilcoxon p (Ent / Rel) 或描述性差值 |",
            "| :--- | :--- | :---: | :---: | :---: | :--- |",
        ]
    )
    for c in sec1["conditional_matched_valid_overlap"]:
        if c["analysis_mode"] == "exploratory_wilcoxon_n_ge_10":
            stat_txt = f"Wilcoxon p={_fmt_p(c['wilcoxon_ent_f1']['p_value'])} / {_fmt_p(c['wilcoxon_rel_f1']['p_value'])}"
        else:
            stat_txt = f"N<10 描述差: ΔEnt={c['descriptive_ent_diff_mean']}, ΔRel={c['descriptive_rel_diff_mean']}"
        lines.append(
            f"| `{c['model']}` | `{c['pair']}` | {c['n_shared_valid']} | "
            f"{c['mean_ent_f1_a']} vs {c['mean_ent_f1_b']} | {c['mean_rel_f1_a']} vs {c['mean_rel_f1_b']} | {stat_txt} |"
        )

    lines.extend(
        [
            "",
            "## 二、显性失效（`C1`–`C4`）跨需求广度、具体语法子模式与干预边界（Section 2）",
            "",
            f"- 120 条抽样显性失败共覆盖 **{sec2['distinct_requirements_covered']}** 条不同需求（分属 **{sec2['distinct_source_families_covered']}** 个来源主题目录）。",
            f"- 谨慎声明：{sec2['caveat']}",
            "",
            "| 类别 | 主根因 | 候选共现 | 不同需求数(全标签) | 来源目录数 | 主因原始报错(中位/P90/最大) |",
            "| :--- | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for code, info in sorted(sec2["by_code"].items()):
        q_txt = (
            f"{info['primary_raw_error_median']} / {info['primary_raw_error_p90']} / {info['primary_raw_error_max']}"
            if info["primary_cases"]
            else "-"
        )
        lines.append(
            f"| `{code}` | {info['primary_cases']} | {info['all_label_cases']} | "
            f"{info['distinct_requirements_all_label']} | {info['distinct_source_families_all_label']} | {q_txt} |"
        )

    lines.extend(
        [
            "",
            "### 2.1 `C1.2` 高频具体语法子模式（同时对照 84 条编码案例与全池 424 条单轮语法阻塞失败）",
            "",
            "| 语法子模式 | 84 条 `C1.2` 命中(占比) | 84 中不同需求数 | 全池 424 条语法阻塞命中(占比) |",
            "| :--- | :---: | :---: | :---: |",
        ]
    )
    for sub_id, info in sec2["c12_subpatterns_among_84_coded"].items():
        fp = sec2["c12_subpatterns_among_424_single_round_syntax_blocked"][sub_id]
        lines.append(
            f"| `{sub_id}` ({info['description']}) | {info['coded_c12_cases']} ({info['coded_c12_share']:.1%}) | "
            f"{info['distinct_requirements']} | {fp['single_round_syntax_blocked_cases']} ({fp['share_among_424']:.1%}) |"
        )

    b53 = sec2["non_uniform_budget_local_intervention_boundary"]["compiled_53"]
    b49 = sec2["non_uniform_budget_local_intervention_boundary"]["unresolved_49"]
    lines.extend(
        [
            "",
            (
                f"- **非统一预算局部干预边界对比**：编译通过 53 条（原始报错中位数={b53['orig_error_median']}，源码中位行数={b53['orig_lines_median']}，干预中位步数={b53['steps_median']}） vs "
                f"仍未修复 49 条（原始报错中位数={b49['orig_error_median']}，源码中位行数={b49['orig_lines_median']}，干预中位步数={b49['steps_median']}，最大步数={b49['steps_max']}）。不将此对比解释为自动修复上限。"
            ),
            "",
            "## 三、`vanilla_gcr` 逐轮动力学、回归 $2 \\times 2$ 拆解与 `RPA-Del` 声明审计（Section 3）",
            "",
            "### 3.1 总体逐轮转化漏斗（Round 1 $\\rightarrow$ Round 4，225 条轨迹）",
            "",
            "| 轮次 | 进入修复/评估数 | 通过(含新增) | 新增通过 | 仍失败 | 存在语法阻塞 | 报错数下降 / 上升 / 不变 | 本轮截断 |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for rname, cnt in sec3["round_by_round_funnel"]["ALL"].items():
        lines.append(
            f"| `{rname}` | {cnt.get('active_entered', 0)} | {cnt.get('passed', 0)} | {cnt.get('new_passed', 0)} | "
            f"{cnt.get('still_failed', 0)} | {cnt.get('syntax_blocked', 0)} | "
            f"{cnt.get('errors_decreased', 0)} / {cnt.get('errors_increased', 0)} / {cnt.get('errors_unchanged', 0)} | "
            f"{cnt.get('truncated', 0)} |"
        )

    cells = sec3["regression_observational_2x2"]["cells"]
    del_audit = sec3["rpa_del_extended_audit"]
    lines.extend(
        [
            "",
            "### 3.2 99 个块级诊断回归事件的观测性 $2 \\times 2$ 交叉表",
            "",
            "| 块文本状态 | 前轮存在语法阻塞 | 前轮无语法阻塞 |",
            "| :--- | :---: | :---: |",
            f"| 块文本改变 | **{cells['block_changed__before_syntax_blocked']}** | **{cells['block_changed__before_no_syntax_block']}** |",
            f"| 块文本未改变 | **{cells['block_unchanged__before_syntax_blocked']}** | **{cells['block_unchanged__before_no_syntax_block']}** |",
            "",
            "### 3.3 28 条 `RPA-Del` 轨迹的扩展 SysML v2 语句扫描拆解",
            "",
            f"- 观测分类分布：`{del_audit['observational_bucket_counts']}`",
            f"- 各模型观测分类：`{del_audit['observational_buckets_by_model']}`",
            f"- 与 30 条静默裁定交集情况：`{del_audit['overlap_with_30_silent_adjudications']}`",
            f"- 声明族减少出现轨迹数：`{del_audit['family_drop_trajectory_counts']}`；净增减合计：`{del_audit['family_net_statement_deltas']}`",
            "",
            "## 四、30 条低拓扑有效样本语义校准（Section 4）",
            "",
            f"- {sec4['conditional_denominator_note']}",
            f"- 共核对 **{sec4['total_obligations_audited']}** 项书面义务：`{sec4['obligation_judgment_counts']}`；确认缺口赋码分布：`{sec4['gap_obligation_code_counts']}`",
            f"- `S0.1` (N={sec4['s01_vs_confirmed_gaps']['S0.1_source_covered']['n']}): Ent-F1 mean={sec4['s01_vs_confirmed_gaps']['S0.1_source_covered']['entity_f1_mean']}, Rel-F1 mean={sec4['s01_vs_confirmed_gaps']['S0.1_source_covered']['relation_f1_mean']}",
            f"- 确认缺口 `S1` (N={sec4['s01_vs_confirmed_gaps']['confirmed_gaps_S1']['n']}): Ent-F1 mean={sec4['s01_vs_confirmed_gaps']['confirmed_gaps_S1']['entity_f1_mean']}, Rel-F1 mean={sec4['s01_vs_confirmed_gaps']['confirmed_gaps_S1']['relation_f1_mean']}",
            "",
            "## 五、五组典型端到端案例索引（Section 5）",
            "",
            f"1. **高倍级联 `C1.2` 语法阻塞**：`{sec5['case1_syntax_cascade']['annotation_id']}` (`{sec5['case1_syntax_cascade']['sample_id']}`, `{sec5['case1_syntax_cascade']['model']}`, 原始报错 {sec5['case1_syntax_cascade']['original_error_count']} 条 $\\rightarrow$ {sec5['case1_syntax_cascade']['steps_count']} 步局部干预后通过)",
            f"2. **跨块/多类型并发 (`C2+C3/C4`)**：`{sec5['case2_cross_block_semantic']['annotation_id']}` (`{sec5['case2_cross_block_semantic']['sample_id']}`, 赋码 `{sec5['case2_cross_block_semantic']['codes']}`)",
            f"3. **GCR 块回归 $2 \\times 2$ 对照**：改变块 `{sec5['case3_gcr_regression_pair']['changed_block']['sample_id']}` (`{sec5['case3_gcr_regression_pair']['changed_block']['block']}`) vs 未改块 `{sec5['case3_gcr_regression_pair']['unchanged_block']['sample_id']}` (`{sec5['case3_gcr_regression_pair']['unchanged_block']['block']}`)",
            f"4. **`RPA-Del` 语句拆解对照**：清晰源码声明净减 `{sec5['case4_rpa_del_pair']['clear_statement_drop']['sample_id'] if sec5['case4_rpa_del_pair']['clear_statement_drop'] else 'N/A'}` vs AST 计数差/混合 `{sec5['case4_rpa_del_pair']['ast_granularity_or_mixed']['sample_id'] if sec5['case4_rpa_del_pair']['ast_granularity_or_mixed'] else 'N/A'}`",
            f"5. **低分有效语义对照**：源码覆盖 `S0.1` `{sec5['case5_semantic_calibration_pair']['s01_covered']['sample_id']}` vs 确认缺口 `{sec5['case5_semantic_calibration_pair']['s1_gap']['sample_id']}` (`{sec5['case5_semantic_calibration_pair']['s1_gap']['labels']}`)",
            "",
            "## 六、实证证据 $\\rightarrow$ `PHASE3_DESIGN_SPEC.md` 逐条审计与修订建议（Section 6）",
            "",
            "| 设计草案条款 | 对应 2C 实证证据 | 审计结论 | 建议修订要点 |",
            "| :--- | :--- | :--- | :--- |",
        ]
    )
    for row in sec6:
        lines.append(
            f"| {row['spec_clause']} | {row['empirical_basis']} | **{row['audit_status']}** | {row['proposed_revision']} |"
        )
    return "\n".join(lines) + "\n"


def run_deep_analysis() -> dict[str, Any]:
    rows, refs, _ = load_inputs()
    annotations = load_jsonl(OUT / "CODER1_ANNOTATIONS.jsonl")
    evidence = json.loads((OUT / "CODER1_REPAIR_EVIDENCE.json").read_text(encoding="utf-8"))
    gcr_audit = json.loads((OUT / "GCR_SOURCE_AUDIT.json").read_text(encoding="utf-8"))
    silent_adj = json.loads((OUT / "SILENT_SEMANTIC_ADJUDICATIONS.json").read_text(encoding="utf-8"))

    sec1 = analyze_section1_statistics(rows, refs)
    sec2 = analyze_section2_explicit(rows, refs, annotations, evidence)
    sec3 = analyze_section3_gcr(rows, gcr_audit, silent_adj)
    sec4 = analyze_section4_silent(rows, silent_adj)
    sec5 = select_curated_case_studies(
        rows,
        annotations,
        evidence,
        gcr_audit,
        silent_adj,
        sec3["rpa_del_extended_audit"]["trajectories"],
    )
    sec6 = build_design_audit_matrix(sec1, sec2, sec3, sec4)

    report = {
        "meta": {
            "scope": "split1_dev_diag (N=75 requirements, 3 pinned single-snapshot models x 4 baselines = 900 trajectory records)",
            "root": str(ROOT),
            "analysis_nature": "post_hoc_exploratory_paired_analysis",
            "external_llm_api_calls": 0,
            "blind_split_accessed": False,
        },
        "section1_statistics": sec1,
        "section2_explicit_failures": sec2,
        "section3_gcr_dynamics": sec3,
        "section4_semantic_calibration": sec4,
        "section5_case_studies": sec5,
        "section6_design_audit_matrix": sec6,
    }
    dump_json(ANALYSIS_JSON_OUT, report)
    ANALYSIS_MD_OUT.write_text(render_markdown(report), encoding="utf-8")
    return report


def main() -> None:
    report = run_deep_analysis()
    print(
        f"Generated {ANALYSIS_JSON_OUT.name} & {ANALYSIS_MD_OUT.name}: "
        f"mcnemar={len(report['section1_statistics']['mcnemar_12test_family'])}, "
        f"explicit_distinct_reqs={report['section2_explicit_failures']['distinct_requirements_covered']}, "
        f"gcr_reg_events={report['section3_gcr_dynamics']['regression_observational_2x2']['total_events']}, "
        f"rpa_del={report['section3_gcr_dynamics']['rpa_del_extended_audit']['total_rpa_del_trajectories']}"
    )


if __name__ == "__main__":
    main()
