"""Offline deterministic unit & consistency tests for Stage 2C deep RQ1 analysis."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/analysis"))

from deep_rq1_analysis import (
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
