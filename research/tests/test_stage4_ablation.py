"""Unit tests for Stage 4 requirement-clustered 95% CI and blind-review packet export."""

from __future__ import annotations

from research.analysis.stage4_ablation import (
    STAGE4_ARMS,
    build_stratified_blind_packet,
    classify_blind_stratum,
    cluster_paired_pass_rate_ci,
)
from research.thesis_agent.config import ThesisAgentConfig


def test_stage4_arms_all_valid_presets():
    for arm in STAGE4_ARMS:
        cfg = ThesisAgentConfig.from_ablation(arm)
        assert cfg.controlled_v2


def test_cluster_paired_pass_rate_ci_and_per_model():
    pairs = [
        {
            "sample": "req_1",
            "model": "m1",
            "base_valid": False,
            "new_valid": True,
            "base_http": 4,
            "new_http": 2,
            "base_pilot": 4,
            "new_pilot": 3,
        },
        {
            "sample": "req_1",
            "model": "m2",
            "base_valid": False,
            "new_valid": True,
            "base_http": 4,
            "new_http": 3,
            "base_pilot": 4,
            "new_pilot": 4,
        },
        {
            "sample": "req_2",
            "model": "m1",
            "base_valid": True,
            "new_valid": True,
            "base_http": 2,
            "new_http": 2,
            "base_pilot": 2,
            "new_pilot": 2,
        },
        {
            "sample": "req_2",
            "model": "m2",
            "base_valid": True,
            "new_valid": False,
            "base_http": 2,
            "new_http": 4,
            "base_pilot": 2,
            "new_pilot": 5,
            "semantic_loss": True,
        },
        {
            "sample": "req_3",
            "model": "m1",
            "base_valid": False,
            "new_valid": False,
            "base_http": 4,
            "new_http": 4,
            "base_pilot": 4,
            "new_pilot": 4,
            "semantic_alert": True,
        },
        {
            "sample": "req_3",
            "model": "m2",
            "base_valid": False,
            "new_valid": True,
            "base_http": 4,
            "new_http": 2,
            "base_pilot": 4,
            "new_pilot": 3,
        },
    ]
    res = cluster_paired_pass_rate_ci(pairs, n_boot=500, seed=42)
    assert res["n_trajectories"] == 6
    assert res["n_requirements"] == 3
    assert res["newly_passed"] == 3
    assert res["passed_to_failed"] == 1
    assert res["both_passed"] == 1
    assert res["both_failed"] == 1
    assert res["ci95_low_pp"] <= res["delta_pp"] <= res["ci95_high_pp"]
    assert res["retained_semantic_alerts"] == 1
    assert res["retained_semantic_losses"] == 1
    assert res["semantic_rollbacks_intercepted"] == 0
    assert set(res["by_model"]) == {"m1", "m2"}
    assert res["by_model"]["m1"]["newly_passed"] == 1
    assert res["by_model"]["m2"]["passed_to_failed"] == 1


def test_intercepted_semantic_rollback_not_counted_as_retained_loss(tmp_path):
    """A rolled-back candidate (`accepted=False`) is an interception, not a final-draft loss."""
    import json

    from research.analysis.stage4_ablation import compare_run_directories

    base_dir = tmp_path / "base"
    new_dir = tmp_path / "new"
    base_dir.mkdir()
    new_dir.mkdir()
    base_rec = {
        "sample_id": "dev_src04_001",
        "model": "m1",
        "valid": True,
        "rounds": [{"round": 1, "source": "package P { part a; }"}],
        "agent_audit": {
            "initial_state_sha256": "abc",
            "llm_http_attempts_total": 1,
            "pilot_calls_used": 1,
            "round_audits": [{"round": 1, "accepted": True}],
        },
    }
    new_rec = {
        "sample_id": "dev_src04_001",
        "model": "m1",
        "valid": True,
        "rounds": [{"round": 1, "source": "package P { part a; }"}],
        "agent_audit": {
            "initial_state_sha256": "abc",
            "llm_http_attempts_total": 2,
            "pilot_calls_used": 2,
            "round_audits": [
                {"round": 1, "accepted": True},
                {
                    "round": 2,
                    "accepted": False,
                    "cross_decl_decision": {
                        "decision_category": "semantic_evidence_loss",
                        "rolled_back_for_semantics": True,
                        "semantic_advisory": {
                            "newly_conflicted_specs": ["internal_bind"]
                        },
                    },
                    "fidelity": {
                        "anchors": {"latest": "k1"},
                        "comparisons": {"k1": {"projections": {"loss": ["c1"]}}},
                    },
                },
            ],
        },
    }
    (base_dir / "thesis_agent.jsonl").write_text(
        json.dumps(base_rec) + "\n", encoding="utf-8"
    )
    (new_dir / "thesis_agent.jsonl").write_text(
        json.dumps(new_rec) + "\n", encoding="utf-8"
    )
    cmp = compare_run_directories(base_dir, new_dir)
    stats = cmp["paired_stats"]
    assert stats["semantic_rollbacks_intercepted"] == 1
    assert stats["retained_semantic_losses"] == 0
    assert stats["retained_semantic_alerts"] == 0


def test_stratified_blind_packet_hides_metadata_and_preserves_key():
    pairs = [
        {
            "sample": "req_1",
            "model": "m1",
            "requirement_prompt": "Spec 1",
            "base_valid": False,
            "new_valid": True,
            "base_source": "package A { part x; }",
            "new_source": "package A { part x : Integer; }",
        },
        {
            "sample": "req_2",
            "model": "m1",
            "requirement_prompt": "Spec 2",
            "base_valid": True,
            "new_valid": False,
            "base_source": "package B { part y; }",
            "new_source": "package B { part z; }",
        },
        {
            "sample": "req_3",
            "model": "m2",
            "requirement_prompt": "Spec 3",
            "base_valid": False,
            "new_valid": False,
            "semantic_alert": True,
            "base_source": "package C { bind a = b; }",
            "new_source": "package C { allocate a to b; }",
        },
        {
            "sample": "req_4",
            "model": "m2",
            "requirement_prompt": "Spec 4",
            "base_valid": True,
            "new_valid": True,
            "base_source": "package D { part p; }",
            "new_source": "package D { part p; part q; }",
        },
        # Identical source is excluded from blind A/B packet
        {
            "sample": "req_5",
            "model": "m2",
            "requirement_prompt": "Spec 5",
            "base_valid": True,
            "new_valid": True,
            "base_source": "package E {}",
            "new_source": "package E {}",
        },
    ]
    assert classify_blind_stratum(pairs[0]) == "newly_passed"
    assert classify_blind_stratum(pairs[1]) == "passed_to_failed"
    assert classify_blind_stratum(pairs[2]) == "semantic_alert"
    assert classify_blind_stratum(pairs[3]) == "no_alert"

    packet, key = build_stratified_blind_packet(pairs, seed=7)
    assert len(packet) == len(key) == 4
    for row, meta in zip(packet, key, strict=True):
        assert set(row) == {
            "pair_id",
            "requirement_prompt",
            "candidate_A",
            "candidate_B",
        }
        assert meta["stratum"] in {"newly_passed", "passed_to_failed", "semantic_alert", "no_alert"}
        assert row["pair_id"] == meta["pair_id"]
        assert "m1" not in str(row) and "m2" not in str(row) and "req_" not in str(row)
        assert meta["A_is"] in {"base", "new"} and meta["A_is"] != meta["B_is"]
