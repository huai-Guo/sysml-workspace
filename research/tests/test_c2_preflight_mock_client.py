"""Deterministic zero-API tests for C2 preflight config derivation, parity, and mock-client execution."""
from __future__ import annotations

import asyncio
from pathlib import Path

from research.analysis.c2_preflight_audit import run_mock_scenarios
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
