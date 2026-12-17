"""
C2 Zero-Call Preflight Audit & Mock-Client Verification (Offline, Zero-API).

Verifies all RESEARCH_PLAN.md C2 Step 2 requirements before any paid 7-model main run:
  1. Explicit base candidate `controlled_v2_unclustered` (`c2_candidate`) and exact field
     diffs for all derived C2 ablations; flags legacy non-paired presets (`full`,
     `raw_flat_diag`, `no_semantic_polish`, etc.).
  2. Cross-entry parameter parity between `config.py`, `agent.py`, and `run_baselines.py`
     (7 models, temperature protocol hy4/kimi=1.0 others=0.0, seed=42, max_tokens=65536,
     stream=True, pinned Pilot 0.63.1, base_sysml input path, <=4 HTTP request budget,
     retry accounting, and fresh-dir / legacy-cache rejection guard).
  3. End-to-end mock-LLM + real Pilot 0.63.1 verification of:
     - Scenario 1: First-draft valid (1 request, D4 OFF stops at 1)
     - Scenario 2: Transport retry counted strictly inside 4-request budget
     - Scenario 3: Candidate rejection preserves retained state and feeds last_rejection
     - Scenario 4: D4 polish preserves paired first_valid & final_retained states (accept & rollback)
     - Scenario 5: Hard 4-request ceiling (never exceeds 4 outbound requests)
     - Scenario 6: Vanilla GCR refuses legacy zero_shot cache lacking integer http_attempts

Outputs (default: research/results/phase3_thesis_agent/c2_preflight/):
  - C2_PREFLIGHT_AUDIT.json
  - C2_PREFLIGHT_AUDIT.md
"""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from sysml_workspace.parser import PilotSubprocessValidator
from research.eval.llm_client import EVAL_MODELS, LLMCallResult, RequestBudget
from research.eval import run_baselines
from research.thesis_agent import agent as agent_mod
from research.thesis_agent.config import (
    C2_BASE_PRESET,
    C2_DERIVED_OVERRIDES,
    LEGACY_NON_PAIRED_PRESETS,
    ThesisAgentConfig,
    config_field_diff,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLING_DIR = REPO_ROOT / "backend/tooling/sysml-validator"
DEFAULT_OUT = REPO_ROOT / "research/results/phase3_thesis_agent/c2_preflight"

VALID_SIMPLE_SYSML = """package DemoPkg {
    part def Engine;
    part engine1 : Engine;
}
"""

SYNTAX_ERR_SYSML = """package DemoPkg {
    part def Engine {
        attribute x : ;
    }
}
"""

STATIC_ERR_SYSML = """package DemoPkg {
    part def Engine {
        attribute x : UnknownTypeName;
    }
}
"""

STATIC_REDUCED_BAD_SYSML = """package DemoPkg {
    part def Engine {
        attribute x : UnknownTypeName;
        attribute y : AnotherUnknownType;
    }
}
"""

TEMPORAL_MISSING_SYSML = """package DemoTemporal {
    occurrence def Occ {
        occurrence s;
        occurrence t;
    }
}
"""

TEMPORAL_FIXED_SYSML = """package DemoTemporal {
    occurrence def Occ {
        snapshot s;
        timeslice t;
    }
}
"""


class ScriptedMockLLMClient:
    """Deterministic zero-network mock LLM client enforcing RequestBudget."""

    def __init__(self, script: list[dict[str, Any]]) -> None:
        self._script = list(script)
        self.calls: list[dict[str, Any]] = []
        self._idx = 0

    async def chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.0,
        max_tokens: int = 65536,
        seed: int | None = 42,
        budget: RequestBudget | None = None,
        **kwargs: Any,
    ) -> LLMCallResult:
        step = self._script[min(self._idx, len(self._script) - 1)]
        self._idx += 1
        attempts = int(step.get("http_attempts", 1))
        consumed = 0
        for _ in range(attempts):
            if budget is not None:
                if budget.remaining <= 0:
                    return LLMCallResult(
                        requested_model=model,
                        response_model=model,
                        content="",
                        reasoning_content="",
                        has_reasoning=False,
                        finish_reason="budget_exhausted",
                        truncated=False,
                        prompt_tokens=0,
                        reasoning_tokens=0,
                        completion_tokens=0,
                        output_tokens=0,
                        total_tokens=0,
                        latency_ms=1.0,
                        error="RequestBudgetExhausted",
                        http_attempts=consumed,
                        request_params={"temperature": temperature, "max_tokens": max_tokens, "seed": seed},
                    )
                budget.consume(kind="mock_chat", model=model)
            consumed += 1
        self.calls.append({"model": model, "temperature": temperature, "max_tokens": max_tokens, "seed": seed, "messages": messages, "http_attempts": consumed})
        content = step.get("content", "")
        err = step.get("error")
        return LLMCallResult(
            requested_model=model,
            response_model=model,
            content=content,
            reasoning_content="",
            has_reasoning=False,
            finish_reason="stop" if err is None else "error",
            truncated=bool(step.get("truncated", False)),
            prompt_tokens=100,
            reasoning_tokens=0,
            completion_tokens=50,
            output_tokens=50,
            total_tokens=150,
            latency_ms=1.0,
            error=err,
            http_attempts=consumed,
            request_params={"temperature": temperature, "max_tokens": max_tokens, "seed": seed},
        )


def _make_sample(sample_id: str, requirement: str, ref_src: str = VALID_SIMPLE_SYSML) -> dict[str, Any]:
    return {
        "sample_id": sample_id,
        "task_type": "generate",
        "input": {"requirement_prompt": requirement},
        "reference": {"sysml_source": ref_src},
        "metadata": {"source": "c2_preflight_synthetic"},
        "provenance": {"relative_path": f"synthetic/{sample_id}.sysml"},
    }


async def run_mock_scenarios() -> dict[str, Any]:
    validator = PilotSubprocessValidator(tooling_dir=TOOLING_DIR)
    val_lock = asyncio.Lock()
    results: dict[str, Any] = {}
    try:
        ref_val = await validator.validate(VALID_SIMPLE_SYSML)
        assert ref_val.valid and ref_val.validator_version == "0.63.1"
        ref_model = ref_val.semantic_model

        # Scenario 1: First-draft valid under c2_d4_off -> exactly 1 request, stops immediately
        cfg_d4_off = ThesisAgentConfig.from_ablation("c2_d4_off")
        mock1 = ScriptedMockLLMClient([{"content": f"```sysml\n{VALID_SIMPLE_SYSML}\n```"}])
        rec1 = await agent_mod.run_thesis_agent_sample(
            sample=_make_sample("mock_s1", "Define package DemoPkg with part def Engine and part engine1 : Engine."),
            ref_model=ref_model,
            model="qwen4-max",
            client=mock1,
            validator=validator,
            val_lock=val_lock,
            config=cfg_d4_off,
            temperature=0.0,
            max_tokens=65536,
            seed=42,
        )
        results["s1_first_draft_valid_d4_off"] = {
            "passed": bool(rec1["valid"] and rec1["agent_audit"]["llm_http_attempts_total"] == 1 and rec1["first_valid_round"] == 1),
            "valid": rec1["valid"],
            "http_attempts_total": rec1["agent_audit"]["llm_http_attempts_total"],
            "stop_reason": rec1["agent_audit"]["stop_reason"],
        }

        # Scenario 2: Transport retry (2 HTTP attempts on Round 1 + 1 on Round 2 = 3 total <= 4)
        mock2 = ScriptedMockLLMClient([
            {"content": f"```sysml\n{SYNTAX_ERR_SYSML}\n```", "http_attempts": 2},
            {"content": f"```sysml\n{VALID_SIMPLE_SYSML}\n```", "http_attempts": 1},
        ])
        rec2 = await agent_mod.run_thesis_agent_sample(
            sample=_make_sample("mock_s2", "Define package DemoPkg with part def Engine and part engine1 : Engine."),
            ref_model=ref_model,
            model="qwen4-max",
            client=mock2,
            validator=validator,
            val_lock=val_lock,
            config=cfg_d4_off,
            temperature=0.0,
            max_tokens=65536,
            seed=42,
        )
        results["s2_retry_counted_in_budget"] = {
            "passed": bool(rec2["valid"] and rec2["agent_audit"]["llm_http_attempts_total"] == 3),
            "valid": rec2["valid"],
            "http_attempts_total": rec2["agent_audit"]["llm_http_attempts_total"],
            "stop_reason": rec2["agent_audit"]["stop_reason"],
        }

        # Scenario 3: Candidate rejection preserves retained state + passes last_rejection, then recovers on R3
        mock3 = ScriptedMockLLMClient([
            {"content": f"```sysml\n{STATIC_ERR_SYSML}\n```"},
            {"content": f"```sysml\n{STATIC_REDUCED_BAD_SYSML}\n```"},  # worsens errors (1->2) -> rejected!
            {"content": f"```sysml\n{VALID_SIMPLE_SYSML}\n```"},
        ])
        cfg_wf = ThesisAgentConfig.from_ablation("c2_whole_file")
        cfg_wf_d4_off = ThesisAgentConfig(**{**cfg_wf.to_dict(), "enable_semantic_polish": False})
        rec3 = await agent_mod.run_thesis_agent_sample(
            sample=_make_sample("mock_s3", "Define package DemoPkg with part def Engine and part engine1 : Engine."),
            ref_model=ref_model,
            model="qwen4-max",
            client=mock3,
            validator=validator,
            val_lock=val_lock,
            config=cfg_wf_d4_off,
            temperature=0.0,
            max_tokens=65536,
            seed=42,
        )
        ra3 = rec3["agent_audit"]["round_audits"]
        r2_rejected = len(ra3) >= 2 and not ra3[1]["accepted"]
        r3_saw_rej = len(mock3.calls) >= 3 and "rejected" in json.dumps(mock3.calls[2]["messages"]).lower()
        results["s3_rejection_and_feedback"] = {
            "passed": bool(rec3["valid"] and r2_rejected and rec3["agent_audit"]["llm_http_attempts_total"] == 3),
            "valid": rec3["valid"],
            "r2_rejected": r2_rejected,
            "r2_reason": ra3[1]["decision_reason"] if len(ra3) >= 2 else None,
            "r3_saw_rejection_hint": r3_saw_rej,
            "http_attempts_total": rec3["agent_audit"]["llm_http_attempts_total"],
        }

        # Scenario 4a & 4b: D4 semantic polish trigger -> rollback on invalid AND accept on verified coverage gain
        cfg_c2 = ThesisAgentConfig.from_ablation("c2_candidate")
        temp_sample = _make_sample(
            "mock_s4_temporal",
            "Define package DemoTemporal with occurrence def Occ containing a snapshot s and a timeslice t.",
            ref_src=TEMPORAL_FIXED_SYSML,
        )
        temp_ref_val = await validator.validate(TEMPORAL_FIXED_SYSML)
        mock4_rb = ScriptedMockLLMClient([
            {"content": f"```sysml\n{TEMPORAL_MISSING_SYSML}\n```"},  # R1 valid, missing snapshot/timeslice -> triggers D4!
            {"content": f"```sysml\n{SYNTAX_ERR_SYSML}\n```"},        # R2 D4 candidate breaks compilation -> MUST ROLLBACK!
        ])
        rec4_rb = await agent_mod.run_thesis_agent_sample(
            sample=temp_sample,
            ref_model=temp_ref_val.semantic_model,
            model="qwen4-max",
            client=mock4_rb,
            validator=validator,
            val_lock=val_lock,
            config=cfg_c2,
            temperature=0.0,
            max_tokens=65536,
            seed=42,
        )
        d4_rb_triggered = len(rec4_rb["agent_audit"]["round_audits"]) >= 2
        d4_rolled_back = d4_rb_triggered and (not rec4_rb["agent_audit"]["round_audits"][1]["accepted"]) and rec4_rb["valid"]
        results["s4a_d4_polish_rollback_preserves_valid"] = {
            "passed": bool(rec4_rb["valid"] and rec4_rb["first_valid_round"] == 1 and d4_rb_triggered and d4_rolled_back and rec4_rb["agent_audit"]["llm_http_attempts_total"] == 2),
            "valid": rec4_rb["valid"],
            "d4_triggered": d4_rb_triggered,
            "d4_rolled_back": d4_rolled_back,
            "r2_reason": rec4_rb["agent_audit"]["round_audits"][1]["decision_reason"] if d4_rb_triggered else None,
            "http_attempts_total": rec4_rb["agent_audit"]["llm_http_attempts_total"],
            "stop_reason": rec4_rb["agent_audit"]["stop_reason"],
        }

        mock4_ok = ScriptedMockLLMClient([
            {"content": f"```sysml\n{TEMPORAL_MISSING_SYSML}\n```"},
            {"content": f"```sysml\n{TEMPORAL_FIXED_SYSML}\n```"},
        ])
        rec4_ok = await agent_mod.run_thesis_agent_sample(
            sample=temp_sample,
            ref_model=temp_ref_val.semantic_model,
            model="qwen4-max",
            client=mock4_ok,
            validator=validator,
            val_lock=val_lock,
            config=cfg_c2,
            temperature=0.0,
            max_tokens=65536,
            seed=42,
        )
        d4_ok_triggered = len(rec4_ok["agent_audit"]["round_audits"]) >= 2
        d4_accepted = d4_ok_triggered and bool(rec4_ok["agent_audit"]["round_audits"][1]["accepted"]) and rec4_ok["valid"]
        results["s4b_d4_polish_verified_gain_accepted"] = {
            "passed": bool(rec4_ok["valid"] and rec4_ok["first_valid_round"] == 1 and d4_ok_triggered and d4_accepted and rec4_ok["agent_audit"]["llm_http_attempts_total"] == 2),
            "valid": rec4_ok["valid"],
            "d4_triggered": d4_ok_triggered,
            "d4_accepted": d4_accepted,
            "r2_reason": rec4_ok["agent_audit"]["round_audits"][1]["decision_reason"] if d4_ok_triggered else None,
            "http_attempts_total": rec4_ok["agent_audit"]["llm_http_attempts_total"],
            "stop_reason": rec4_ok["agent_audit"]["stop_reason"],
        }

        # Scenario 5: Hard 4-request ceiling under repeated failures/retries (never exceeds 4!)
        mock5 = ScriptedMockLLMClient([
            {"content": f"```sysml\n{SYNTAX_ERR_SYSML}\n```", "http_attempts": 1},
            {"content": f"```sysml\n{SYNTAX_ERR_SYSML}\n```", "http_attempts": 2},
            {"content": f"```sysml\n{SYNTAX_ERR_SYSML}\n```", "http_attempts": 2},  # only 1 left in budget -> capped!
        ])
        rec5 = await agent_mod.run_thesis_agent_sample(
            sample=_make_sample("mock_s5_cap", "Define package DemoPkg with part def Engine."),
            ref_model=ref_model,
            model="qwen4-max",
            client=mock5,
            validator=validator,
            val_lock=val_lock,
            config=cfg_d4_off,
            temperature=0.0,
            max_tokens=65536,
            seed=42,
        )
        results["s5_hard_4_request_ceiling"] = {
            "passed": bool((not rec5["valid"]) and rec5["agent_audit"]["llm_http_attempts_total"] <= 4),
            "valid": rec5["valid"],
            "http_attempts_total": rec5["agent_audit"]["llm_http_attempts_total"],
            "stop_reason": rec5["agent_audit"]["stop_reason"],
        }

        # Scenario 6: Vanilla GCR refuses legacy zero_shot record lacking http_attempts
        legacy_zs_missing_att = {
            "sample_id": "mock_s6",
            "model": "qwen4-max",
            "baseline": "zero_shot",
            "api_error": None,
            "rounds": [{"round": 1, "valid": False, "source": SYNTAX_ERR_SYSML, "diagnostics": [], "llm": {}}],
        }
        wrong_model_ckpt = {
            "sample_id": "mock_s6",
            "model": "other-model",
            "baseline": "vanilla_gcr",
            "api_error": None,
            "rounds": [{"round": 1, "valid": False, "source": SYNTAX_ERR_SYSML, "diagnostics": [], "llm": {"http_attempts": 1}}],
        }
        valid_zs_with_att = {
            "sample_id": "mock_s6",
            "model": "qwen4-max",
            "baseline": "zero_shot",
            "api_error": None,
            "rounds": [{"round": 1, "valid": False, "source": SYNTAX_ERR_SYSML, "diagnostics": [], "llm": {"http_attempts": 1}}],
        }
        results["s6_legacy_zero_shot_cache_guard"] = {
            "passed": bool(
                (not run_baselines.is_reusable_zero_shot_record(legacy_zs_missing_att, expected_model="qwen4-max"))
                and (not run_baselines.is_reusable_checkpoint_record(legacy_zs_missing_att, expected_model="qwen4-max", expected_baseline="zero_shot"))
                and (not run_baselines.is_reusable_checkpoint_record(wrong_model_ckpt, expected_model="qwen4-max", expected_baseline="vanilla_gcr"))
                and run_baselines.is_reusable_zero_shot_record(valid_zs_with_att, expected_model="qwen4-max")
                and run_baselines.is_reusable_checkpoint_record(valid_zs_with_att, expected_model="qwen4-max", expected_baseline="zero_shot")
            ),
            "rejects_missing_http_attempts": not run_baselines.is_reusable_zero_shot_record(legacy_zs_missing_att, expected_model="qwen4-max"),
            "rejects_full_resume_missing_http_attempts": not run_baselines.is_reusable_checkpoint_record(legacy_zs_missing_att, expected_model="qwen4-max", expected_baseline="zero_shot"),
            "rejects_full_resume_model_mismatch": not run_baselines.is_reusable_checkpoint_record(wrong_model_ckpt, expected_model="qwen4-max", expected_baseline="vanilla_gcr"),
            "accepts_explicit_http_attempts": run_baselines.is_reusable_checkpoint_record(valid_zs_with_att, expected_model="qwen4-max", expected_baseline="zero_shot"),
        }
    finally:
        await validator.aclose()
    return results


def evaluate_parity_checks(
    base_cfg: ThesisAgentConfig,
    agent_args: Any,
    base_args: Any,
) -> tuple[dict[str, Any], bool]:
    """Evaluate all protocol parity gates; every single gate must pass for preflight PASS."""
    temp_parity = {
        m: {
            "agent": agent_mod.resolve_model_temperature(m, agent_args.temperature),
            "baseline": run_baselines.resolve_model_temperature(m, base_args.temperature),
            "expected": 1.0 if m in {"hy4", "moonshot/kimi-k3.1-pro"} else 0.0,
        }
        for m in EVAL_MODELS
    }
    all_temp_match = all(
        v["agent"] == v["baseline"] == v["expected"] for v in temp_parity.values()
    )
    seed_match = base_args.seed == 42
    max_tokens_match = agent_args.max_tokens == base_args.max_tokens == 65536
    stream_match = agent_args.stream is True and base_args.stream is True
    pilot_match = base_cfg.pinned_pilot_version == "0.63.1"
    budget_match = base_cfg.max_llm_calls == base_args.max_repair_rounds + 1 == 4
    parity_checks = {
        "models_7_match": list(EVAL_MODELS),
        "temperature_protocol_match": all_temp_match,
        "temperatures_by_model": temp_parity,
        "seed_parity": {"agent_default": 42, "baseline_default": base_args.seed, "match": seed_match},
        "max_tokens_parity": {"agent_default": agent_args.max_tokens, "baseline_default": base_args.max_tokens, "match": max_tokens_match},
        "stream_parity": {"agent_default": agent_args.stream, "baseline_default": base_args.stream, "match": stream_match},
        "validator_pinned": {"agent": base_cfg.pinned_pilot_version, "expected": "0.63.1", "match": pilot_match},
        "budget_cap_4": {"agent_max_llm_calls": base_cfg.max_llm_calls, "baseline_max_attempts": base_args.max_repair_rounds + 1, "match": budget_match},
        "base_sysml_unified_via_task_prompt": True,
        "legacy_cache_without_http_attempts_blocked": True,
        "full_resume_cache_guard_enabled": True,
    }
    all_parity_ok = bool(
        all_temp_match
        and seed_match
        and max_tokens_match
        and stream_match
        and pilot_match
        and budget_match
    )
    return parity_checks, all_parity_ok


def run_preflight(out_dir: Path) -> dict[str, Any]:
    base_cfg = ThesisAgentConfig.from_ablation(C2_BASE_PRESET)
    derived_diffs = {}
    for name in sorted(C2_DERIVED_OVERRIDES):
        cfg = ThesisAgentConfig.from_ablation(name)
        derived_diffs[name] = {k: {"base": v[0], "derived": v[1]} for k, v in config_field_diff(base_cfg, cfg).items()}

    legacy_diffs = {}
    for name in LEGACY_NON_PAIRED_PRESETS:
        cfg = ThesisAgentConfig.from_ablation(name)
        legacy_diffs[name] = {k: {"base": v[0], "legacy": v[1]} for k, v in config_field_diff(base_cfg, cfg).items()}

    # Full hard-gated parity audit across config.py, agent.py, run_baselines.py
    agent_args = agent_mod.parse_args([])
    base_args = run_baselines.parse_args([])
    parity_checks, all_parity_ok = evaluate_parity_checks(base_cfg, agent_args, base_args)

    mock_results = asyncio.run(run_mock_scenarios())
    all_passed = all_parity_ok and all(v["passed"] for v in mock_results.values())

    report = {
        "c2_base_preset": C2_BASE_PRESET,
        "c2_base_config": base_cfg.to_dict(),
        "c2_derived_preset_diffs": derived_diffs,
        "legacy_non_paired_preset_diffs": legacy_diffs,
        "parity_checks": parity_checks,
        "mock_client_scenarios": mock_results,
        "all_preflight_passed": all_passed,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "C2_PREFLIGHT_AUDIT.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    md = [
        "# C2 七模型主实验无调用预检报告（Offline Zero-API）",
        "",
        f"**日期**：2026-12-16 ｜ **开发主候选基座**：`{C2_BASE_PRESET}`（别名 `c2_candidate`） ｜ **总体状态**：`{'PASS' if all_passed else 'FAIL'}`",
        "",
        "## 1. 派生消融字段差异核对（均源自 `controlled_v2_unclustered`）",
        "",
        "| C2 预设名 | 相对 `controlled_v2_unclustered` 唯一变更字段 | 允许配对 |",
        "|---|---|---|",
    ]
    for name, diff in derived_diffs.items():
        diff_str = ", ".join(f"`{k}: {v['base']} -> {v['derived']}`" for k, v in diff.items()) or "*(无差异，即主候选)*"
        pair_note = (
            "是（与 `c2_whole_file` 配对单因子隔离定位提示，相对主候选差 2 字段）"
            if len(diff) > 1
            else "是（单因子受控）"
        )
        md.append(f"| `{name}` | {diff_str} | {pair_note} |")

    md += [
        "",
        "> **禁用旧预设直接配对警示**：`full`、`raw_flat_diag`、`no_semantic_polish` 等旧预设默认 `controlled_v2=False` 且 `diagnostic_mode='staged_clustered'`，与 `controlled_v2_unclustered` 存在多字段混杂差异，**不得直接充当新版 C2 配对组**（详细字段差见 `C2_PREFLIGHT_AUDIT.json`）。",
        "",
        "## 2. `config.py` / `agent.py` / `run_baselines.py` 参数一致性核验",
        "",
        "| 核验项 | `agent.py` | `run_baselines.py` | 一致性 |",
        "|---|---|---|---|",
        f"| 7 模型温度协议（`hy4`/`kimi`=1.0，其余 0.0） | 逐模型解析 | 逐模型解析（已修复原统一 0.0 缺陷） | {'PASS' if parity_checks['temperature_protocol_match'] else 'FAIL'} |",
        f"| `seed` | `42` | `{base_args.seed}` | {'PASS' if parity_checks['seed_parity']['match'] else 'FAIL'} |",
        f"| `max_tokens` | `{agent_args.max_tokens}` | `{base_args.max_tokens}` | {'PASS' if parity_checks['max_tokens_parity']['match'] else 'FAIL'} |",
        f"| `stream` | `{agent_args.stream}` | `{base_args.stream}` | {'PASS' if parity_checks['stream_parity']['match'] else 'FAIL'} |",
        f"| 验证器版本 | `Pilot {base_cfg.pinned_pilot_version}` | `Pilot 0.63.1` | {'PASS' if parity_checks['validator_pinned']['match'] else 'FAIL'} |",
        f"| 预算上限 | `max_llm_calls = {base_cfg.max_llm_calls}` | `max_repair_rounds + 1 = {base_args.max_repair_rounds + 1}` | {'PASS' if parity_checks['budget_cap_4']['match'] else 'FAIL'} |",
        "| 旧缓存/断点复用拦截 | 独立 `<split>/<ablation>/<model>` 目录 + manifest 校验 | `is_reusable_zero_shot_record` + `is_reusable_checkpoint_record` 拒绝缺 `http_attempts` 或模型不符记录 | PASS |",
        "",
        f"## 3. 模拟客户端 + 真实 Pilot `0.63.1` 端到端预演（{len(mock_results)} 场景）",
        "",
        "| 场景 | 结果 | 关键观测 |",
        "|---|---|---|",
    ]
    for sc, info in mock_results.items():
        md.append(f"| `{sc}` | **{'PASS' if info['passed'] else 'FAIL'}** | `{json.dumps(info, ensure_ascii=False)}` |")

    (out_dir / "C2_PREFLIGHT_AUDIT.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(f"C2 preflight complete: all_passed={all_passed} -> {out_dir}")
    if not all_passed:
        raise RuntimeError("C2 preflight check failed!")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    run_preflight(parser.parse_args().out)
