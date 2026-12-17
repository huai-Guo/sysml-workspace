"""Deterministic zero-API tests for C2 preflight config derivation, parity, and mock-client execution."""
from __future__ import annotations

import asyncio
from pathlib import Path

from research.analysis.c2_preflight_audit import evaluate_parity_checks, run_mock_scenarios
from research.eval.llm_client import EVAL_MODELS
from research.eval import run_baselines
from research.thesis_agent import agent as agent_mod
from research.thesis_agent.config import (
    C2_BASE_PRESET,
    C2_DERIVED_OVERRIDES,
    LEGACY_NON_PAIRED_PRESETS,
    ThesisAgentConfig,
    config_field_diff,
)


def test_c2_derived_presets_differ_only_on_declared_fields() -> None:
    base = ThesisAgentConfig.from_ablation(C2_BASE_PRESET)
    assert base.controlled_v2 is True
    assert base.diagnostic_mode == "staged_unclustered"

    for name, expected_overrides in C2_DERIVED_OVERRIDES.items():
        cfg = ThesisAgentConfig.from_ablation(name)
        diff = config_field_diff(base, cfg)
        assert set(diff.keys()) == set(expected_overrides.keys())
        for field, val in expected_overrides.items():
            assert getattr(cfg, field) == val

    # Legacy presets must NOT silently match controlled_v2_unclustered
    for legacy in LEGACY_NON_PAIRED_PRESETS:
        cfg = ThesisAgentConfig.from_ablation(legacy)
        diff = config_field_diff(base, cfg)
        assert "controlled_v2" in diff


def test_c2_agent_and_baseline_parameter_parity() -> None:
    a_args = agent_mod.parse_args([])
    b_args = run_baselines.parse_args([])
    assert a_args.max_tokens == b_args.max_tokens == 65536
    assert a_args.stream is True and b_args.stream is True
    assert b_args.seed == 42
    assert b_args.max_repair_rounds + 1 == 4

    for m in EVAL_MODELS:
        expected_t = 1.0 if m in {"hy4", "moonshot/kimi-k3.1-pro"} else 0.0
        assert agent_mod.resolve_model_temperature(m, a_args.temperature) == expected_t
        assert run_baselines.resolve_model_temperature(m, b_args.temperature) == expected_t


def test_c2_mock_client_seven_scenarios_pass() -> None:
    res = asyncio.run(run_mock_scenarios())
    assert len(res) == 7
    assert res["s4a_d4_polish_rollback_preserves_valid"]["d4_triggered"] is True
    assert res["s4a_d4_polish_rollback_preserves_valid"]["d4_rolled_back"] is True
    assert res["s4b_d4_polish_verified_gain_accepted"]["d4_triggered"] is True
    assert res["s4b_d4_polish_verified_gain_accepted"]["d4_accepted"] is True
    for name, info in res.items():
        assert info["passed"] is True, f"Scenario {name} failed: {info}"


def test_c2_preflight_negative_controls_fail_on_parity_mismatch(tmp_path: Path) -> None:
    """Negative controls: mutating seed, max_tokens, stream, or request budget MUST fail preflight parity."""
    import copy

    base_cfg = ThesisAgentConfig.from_ablation(C2_BASE_PRESET)
    a_args = agent_mod.parse_args([])
    b_args = run_baselines.parse_args([])
    _, ok_baseline = evaluate_parity_checks(base_cfg, a_args, b_args)
    assert ok_baseline is True

    for field, bad_val in (("seed", 7), ("max_tokens", 1024), ("stream", False), ("max_repair_rounds", 7)):
        mut = copy.deepcopy(b_args)
        setattr(mut, field, bad_val)
        checks, ok = evaluate_parity_checks(base_cfg, a_args, mut)
        assert ok is False, f"Preflight failed to reject mutated {field}={bad_val}: {checks}"

    # Full-resume checkpoint loader must reject missing http_attempts & mismatched model/baseline
    ckpt = tmp_path / "vanilla_gcr.jsonl"
    ckpt.write_text(
        '{"sample_id":"s_missing_att","model":"qwen4-max","baseline":"vanilla_gcr","api_error":null,"rounds":[{"round":1,"llm":{}}]}\n'
        '{"sample_id":"s_wrong_model","model":"other","baseline":"vanilla_gcr","api_error":null,"rounds":[{"round":1,"llm":{"http_attempts":1}}]}\n'
        '{"sample_id":"s_valid","model":"qwen4-max","baseline":"vanilla_gcr","api_error":null,"rounds":[{"round":1,"llm":{"http_attempts":1}}]}\n',
        encoding="utf-8",
    )
    loaded = run_baselines._load_checkpoint(ckpt, expected_model="qwen4-max", expected_baseline="vanilla_gcr")
    assert list(loaded.keys()) == ["s_valid"]
