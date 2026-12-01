"""Offline deterministic consistency tests for Stage 2C-Ext multi-angle RQ1 analysis."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/analysis"))
sys.path.insert(0, str(ROOT))

from multi_angle_rq1_analysis import ALL_BASELINES, MULTI_JSON_OUT

from research.eval.prompts import FEW_SHOT_CARD_IDS


def test_multi_angle_venn_and_histograms_sum_to_75() -> None:
    data = json.loads(MULTI_JSON_OUT.read_text(encoding="utf-8"))
    ang_a = data["angle_a_construct_and_scale"]
    ang_e = data["angle_e_cross_model_profiles"]

    assert sum(ang_a["solve_count_histogram_of_12"].values()) == 75
    assert sum(ang_a["gcr_solve_count_histogram_of_3"].values()) == 75
    for b in ALL_BASELINES:
        v = ang_e["venn_overlap_by_baseline"][b]
        assert sum(v["counts"].values()) == 75
        assert v["oracle_3model_union_pass"] == 75 - v["counts"].get("none_pass", 0)


def test_multi_angle_compute_allocation_and_stickiness_bounds() -> None:
    data = json.loads(MULTI_JSON_OUT.read_text(encoding="utf-8"))
    ang_b = data["angle_b_reasoning_and_truncation"]
    ang_c = data["angle_c_repair_stickiness_and_edit_scope"]

    for sp in ang_b["vanilla_gcr_compute_allocation"].values():
        assert sum(sp[k]["n"] for k in ("r1_pass", "repaired_to_pass", "final_fail")) == 75
        assert abs(sum(sp[k]["token_share"] for k in ("r1_pass", "repaired_to_pass", "final_fail")) - 1.0) <= 0.005

    for item in ang_c["top20_pattern_stickiness"]:
        assert item["resolved_at_t_plus_1"] + item["persisted_at_t_plus_1"] == item["present_at_t"]
        assert 0.0 <= item["resolved_rate"] <= 1.0
        assert 0.0 <= item["persistence_rate"] <= 1.0

    for stats in ang_c["edit_aggressiveness_by_outcome"].values():
        assert 0.0 <= stats["line_seq_dissimilarity_mean"] <= 1.0
        assert 0.0 <= stats["modified_line_fraction_mean"] <= 1.0


def test_multi_angle_pool0_and_angle_f_alignment() -> None:
    data = json.loads(MULTI_JSON_OUT.read_text(encoding="utf-8"))
    ang_d = data["angle_d_pool0_mechanism"]
    ang_f = data["angle_f_quality_and_deletions"]

    assert tuple(ang_d["static_few_shot_card_ids"]) == FEW_SHOT_CARD_IDS
    assert "state_machine" in ang_d["static_covered_tags"]
    assert "constraint" in ang_d["static_covered_tags"]
    assert ang_d["uncovered_eval_tags"] == ["action", "flow", "general_structure"]
    cov = ang_d["csr_gain_by_static_card_coverage"]
    assert (
        cov["tags_fully_covered_by_3_cards"]["n_requirements"]
        + cov["contains_uncovered_tag_action_flow_etc"]["n_requirements"]
        == 75
    )
    assert len(ang_f["rpa_del_clear_statement_drops_table"]) == 9
    assert len(ang_f["confirmed_s1_omissions_table"]) == 10
