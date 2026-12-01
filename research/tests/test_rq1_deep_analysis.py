"""Offline deterministic unit & consistency tests for Stage 2C deep RQ1 analysis."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/analysis"))

from deep_rq1_analysis import (
    ANALYSIS_JSON_OUT,
    ANALYSIS_MD_OUT,
    cluster_paired_bootstrap_ci,
    holm_bonferroni,
    mcnemar_exact_two_sided,
    scan_extended_statements,
    wilcoxon_signed_rank,
)


def test_mcnemar_exact_known_and_symmetric() -> None:
    assert mcnemar_exact_two_sided(0, 0) == 1.0
    assert abs(mcnemar_exact_two_sided(10, 0) - (2.0 / 1024.0)) < 1e-12
    assert mcnemar_exact_two_sided(12, 3) == mcnemar_exact_two_sided(3, 12)
    p38 = mcnemar_exact_two_sided(38, 0)
    assert p38 > 0.0
    assert abs(p38 - (2.0 / (2**38))) / (2.0 / (2**38)) < 1e-9


def test_holm_bonferroni_order_and_monotonicity() -> None:
    raw = [0.04, 0.001, 0.20, 0.015]
    adj = holm_bonferroni(raw)
    assert len(adj) == 4
    assert all(0.0 <= p <= 1.0 for p in adj)
    assert adj[1] <= adj[3] <= adj[0] <= adj[2]
    assert abs(adj[1] - 0.004) < 1e-8
    assert abs(adj[3] - 0.045) < 1e-8
    assert abs(adj[0] - 0.08) < 1e-8
    assert abs(adj[2] - 0.20) < 1e-8
    tiny_adj = holm_bonferroni([2.0 / (2**38), 0.01182])
    assert tiny_adj[0] > 0.0


def test_wilcoxon_signed_rank_exact_and_ties() -> None:
    res_zero = wilcoxon_signed_rank([0.0, 0.0, 0.0])
    assert res_zero["n_nonzero"] == 0 and res_zero["p_value"] == 1.0

    # 8 strictly positive differences -> W_min = 0 -> exact two-sided p = 2 / 2^8 = 1/128
    res_pos = wilcoxon_signed_rank([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8])
    assert res_pos["method"] == "exact_dp"
    assert res_pos["w_stat"] == 0.0
    assert abs(res_pos["p_value"] - (2.0 / 256.0)) < 1e-7

    # Tied values trigger normal approx cleanly
    res_tie = wilcoxon_signed_rank([0.1, 0.1, 0.2, 0.2, 0.3, 0.3, 0.4, 0.4, -0.05, 0.5, 0.6, 0.7])
    assert res_tie["method"] == "normal_approx_tie_corrected"
    assert 0.0 <= res_tie["p_value"] < 0.05


def test_cluster_bootstrap_ci_deterministic() -> None:
    a = [1.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0, 1.0]
    b = [0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0]
    c1 = cluster_paired_bootstrap_ci(a, b, n_boot=1000, seed=42)
    c2 = cluster_paired_bootstrap_ci(a, b, n_boot=1000, seed=42)
    assert c1 == c2
    assert c1["diff_mean"] == 0.5
    assert c1["ci95_low"] <= c1["diff_mean"] <= c1["ci95_high"]


def test_extended_statement_scanner_handles_flows_connections_constraints_and_ignores_comments() -> None:
    src = """
    // flow of Ignored from a.p to b.q;
    /*
       connect x to y;
       assert constraint ignoredRule { 1 == 2 }
       satisfy reqFake by partFake;
    */
    package DemoSys {
        private import ScalarValues::*;
        part def Wheel;
        part chassis {
            part frontWheel : Wheel[2];
            port powerIn : ~PowerPort;
        }
        connection c1 : Coupler connect chassis.a to chassis.b;
        bind x = y;
        flow of Torque from a.outP.t to b.inP.t;
        action def StepA;
        transition t1 first idle then active;
        assert constraint limitCheck { load <= 100.0 }
        satisfy req1 by chassis;
        attribute note : String = "first fake then fake; flow of Fake;";
    }
    """
    out = scan_extended_statements(src)
    counts = out["counts"]
    assert counts["package"] == 1
    assert counts["import_alias"] == 1
    assert counts["structure_def"] == 1
    assert counts["structure_usage"] == 3  # chassis, frontWheel, note
    assert counts["port"] == 1
    assert counts["connection_interface"] == 2  # connection c1, bind
    assert counts["flow"] == 1
    assert counts["behavior_def_usage"] == 1  # action def StepA
    assert counts["transition_succession"] == 1  # transition t1
    assert counts["constraint_requirement"] == 2  # assert constraint, satisfy


def test_generated_deep_analysis_consistency() -> None:
    data = json.loads(ANALYSIS_JSON_OUT.read_text(encoding="utf-8"))
    sec1 = data["section1_statistics"]
    sec2 = data["section2_explicit_failures"]
    sec3 = data["section3_gcr_dynamics"]
    sec4 = data["section4_semantic_calibration"]

    assert len(sec1["mcnemar_12test_family"]) == 12
    for t in sec1["mcnemar_12test_family"]:
        assert "p_holm_12" in t and "p_holm_per_model_4" in t
        assert t["p_raw"] > 0.0 and t["p_holm_12"] > 0.0
        assert t["p_holm_12"] >= t["p_raw"] - 1e-12
    md_text = ANALYSIS_MD_OUT.read_text(encoding="utf-8")
    assert "Holm-12 p=0.05859375) 呈显著提升" not in md_text
    assert "| `qwen4-max` | `vanilla_gcr vs zero_shot` |" in md_text
    assert "0 | 0 | 0 |" not in md_text

    assert all(
        c["pair"] != "vanilla_gcr vs zero_shot"
        for c in sec1["conditional_matched_valid_overlap"]
    )
    assert sec2["explicit_sample_size"] == 120
    assert sec2["distinct_requirements_covered"] == 64

    cells = sec3["regression_observational_2x2"]["cells"]
    assert (
        cells["block_changed__before_syntax_blocked"],
        cells["block_changed__before_no_syntax_block"],
        cells["block_unchanged__before_syntax_blocked"],
        cells["block_unchanged__before_no_syntax_block"],
    ) == (60, 5, 33, 1)

    del_audit = sec3["rpa_del_extended_audit"]
    assert del_audit["total_rpa_del_trajectories"] == 28
    assert sum(del_audit["observational_bucket_counts"].values()) == 28

    assert sec4["s01_vs_confirmed_gaps"]["S0.1_source_covered"]["n"] == 20
    assert sec4["s01_vs_confirmed_gaps"]["confirmed_gaps_S1"]["n"] == 10
