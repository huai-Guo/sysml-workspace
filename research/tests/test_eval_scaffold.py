"""
Offline unit tests for the Phase 2 evaluation scaffold (0 external API calls).
"""
from __future__ import annotations

import asyncio
import json
import sys
from dataclasses import asdict
from pathlib import Path

import httpx
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))
sys.path.insert(0, str(REPO_ROOT))

from sysml_workspace.parser import PilotSubprocessValidator

from research.eval.llm_client import AsyncEvalLLMClient, SlidingWindowTPMLimiter
from research.eval.prompts import (
    BASE_SYSTEM_PROMPT,
    REPAIR_SYSTEM_PROMPT,
    build_cot_messages,
    build_few_shot_messages,
    build_repair_messages,
    build_zero_shot_messages,
    extract_sysml_source,
)
from research.eval.run_baselines import guard_blind_split, summarize_records
from research.eval.topo_metrics import (
    compute_repair_stability_metrics,
    compute_topology_metrics,
)

TOOLING_DIR = REPO_ROOT / "backend" / "tooling" / "sysml-validator"


def test_prompts_are_unbiased_and_few_shot_uses_pool0() -> None:
    assert "smallest model" not in BASE_SYSTEM_PROMPT.lower()
    assert "smallest" not in REPAIR_SYSTEM_PROMPT.lower()

    zs = build_zero_shot_messages("Model a battery pack.")
    assert len(zs) == 2 and zs[0]["role"] == "system"

    fs = build_few_shot_messages("Model a battery pack.")
    assert "SystemA" in fs[1]["content"]
    assert "pool0_card" not in fs[1]["content"]

    cot = build_cot_messages("Model a battery pack.")
    assert "Structure & Quantities" in cot[1]["content"]

    rep = build_repair_messages(
        requirement_prompt="Model a battery pack.",
        current_source="package P { part x : Missing; }",
        diagnostics=[{"kind": "semantic", "severity": "error", "line": 1, "column": 22, "message": "Missing"}],
    )
    assert "do not delete" in rep[0]["content"].lower()
    assert "line=1 column=22" in rep[1]["content"]


def test_extract_sysml_source_strictly_content_only() -> None:
    assert extract_sysml_source(None) == ("", False)
    assert extract_sysml_source("   ") == ("", False)
    assert extract_sysml_source("Here is an explanation without code.") == ("", False)

    fenced = "Sure!\n```sysml\npackage Demo {\n  part def Wheel;\n}\n```\nHope this helps."
    code, ok = extract_sysml_source(fenced)
    assert ok is True
    assert code.startswith("package Demo {") and code.endswith("}")

    unfenced = "Below is the model:\npackage Demo {\n  part def Axle;\n}\nNote: done."
    code2, ok2 = extract_sysml_source(unfenced)
    assert ok2 is True
    assert code2 == "package Demo {\n  part def Axle;\n}"


def test_extract_sysml_source_handles_think_tags_and_inline_backticks() -> None:
    with_think = (
        "<think>\nLet's draft:\n```sysml\npackage WrongDraft { part def Bad; }\n```\n"
        "Wait, I should also check `part def` syntax.\n</think>\n"
        "Here is the final SysML model:\n"
        "```sysml\npackage RightModel {\n  part def Wheel;\n}\n```\n"
    )
    code, ok = extract_sysml_source(with_think)
    assert ok is True
    assert "package RightModel" in code
    assert "WrongDraft" not in code
    assert "`" not in code

    minimax_like = (
        "Reasoning inline with `attribute` and inline ```sysml``` reference in prose.\n"
        "First snippet:\n"
        "```sysml\npackage DraftOne {\n  part def OldPart;\n}\n```\n"
        "Prose mentioning `part def` and ```code``` inline should never be treated as a fence.\n"
        "Final model:\n"
        "```sysml\npackage FinalClean {\n  part def Sensor;\n}\n```\n"
        "Done."
    )
    code2, ok2 = extract_sysml_source(minimax_like)
    assert ok2 is True
    assert code2 == "package FinalClean {\n  part def Sensor;\n}"
    assert "`" not in code2


def test_llm_client_mock_transport_preserves_thinking_and_parses_reasoning() -> None:
    captured_payloads: list[dict] = []
    captured_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_urls.append(str(request.url))
        body = json.loads(request.content.decode("utf-8"))
        captured_payloads.append(body)
        return httpx.Response(
            200,
            json={
                "id": "resp-1",
                "model": "zhipu/glm-5.4-2026",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "length",
                        "message": {
                            "role": "assistant",
                            "reasoning_content": "part def DraftOnlyDoNotExtract;",
                            "content": "```sysml\npackage FinalPkg {\n  part def RealPart;\n}\n```",
                        },
                    }
                ],
                "usage": {
                    "prompt_tokens": 100,
                    "completion_tokens": 250,
                    "total_tokens": 350,
                    "completion_tokens_details": {"reasoning_tokens": 200},
                },
            },
        )

    async def _run() -> None:
        client = AsyncEvalLLMClient(
            base_url="https://mock.local/v1",
            api_key="dummy-test-key",
            transport=httpx.MockTransport(handler),
        )
        try:
            res = await client.chat(
                model="zhipu/glm-5.4",
                messages=build_zero_shot_messages("Test"),
                temperature=0.0,
                max_tokens=16384,
                seed=42,
            )
            assert captured_urls[0] == "https://mock.local/v1/chat/completions"
            assert "thinking" not in captured_payloads[0]
            assert captured_payloads[0]["max_tokens"] == 16384
            assert captured_payloads[0]["temperature"] == 0.0
            assert captured_payloads[0]["seed"] == 42

            assert res.error is None
            assert res.http_attempts == 1
            assert res.has_reasoning is True
            assert res.reasoning_tokens == 200
            assert res.output_tokens == 50
            assert res.truncated is True
            assert res.response_model == "zhipu/glm-5.4-2026"

            code, ok = extract_sysml_source(res.content)
            assert ok is True
            assert "RealPart" in code
            assert "DraftOnlyDoNotExtract" not in code
        finally:
            await client.aclose()

    asyncio.run(_run())


def test_topology_metrics_and_cross_block_regression_with_pilot() -> None:
    ref_src = """package PowerSys {
    item def Energy;
    port def PowerPort { out item e : Energy; }
    part def Source { port outP : PowerPort; }
    part def Sink { port inP : ~PowerPort; }
    part system {
        part src : Source;
        part snk : Sink;
        flow of Energy from src.outP.e to snk.inP.e;
    }
}
"""
    shrunk_src = """package PowerSys {
    part def Source;
    part system {
        part src : Source;
    }
}
"""
    r1_src = """package Demo {
    part def GoodBlock {
        part sub;
    }
    part def BrokenBlock {
        part x : MissingType;
    }
}
"""
    r2_src = """package Demo {
    part def GoodBlock {
        part sub : NewMissingType;
    }
    part def BrokenBlock {
        part x;
    }
}
"""

    async def _run() -> None:
        v = PilotSubprocessValidator(tooling_dir=TOOLING_DIR, use_daemon=True, timeout_seconds=30)
        await v.warmup()
        try:
            ref_res = await v.validate(ref_src)
            shrunk_res = await v.validate(shrunk_src)
            assert ref_res.valid and ref_res.semantic_model is not None
            assert shrunk_res.valid and shrunk_res.semantic_model is not None

            perfect = compute_topology_metrics(ref_res.semantic_model, ref_res.semantic_model)
            assert perfect["kind_f1"] == 1.0
            assert perfect["entity_f1"] == 1.0
            assert perfect["relation_f1"] == 1.0

            degraded = compute_topology_metrics(shrunk_res.semantic_model, ref_res.semantic_model)
            assert degraded["entity_recall"] < 0.6
            assert degraded["kind_f1"] < 0.7

            invalid_m = compute_topology_metrics(None, ref_res.semantic_model)
            assert invalid_m["kind_f1"] == 0.0 and invalid_m["dangling_rate"] is None

            res1 = await v.validate(r1_src)
            res2 = await v.validate(r2_src)
            stab = compute_repair_stability_metrics(
                [
                    {
                        "round": 1,
                        "source": r1_src,
                        "valid": res1.valid,
                        "diagnostics": [asdict(d) for d in res1.diagnostics],
                        "semantic_model": res1.semantic_model,
                        "partial_model": res1.partial_model,
                    },
                    {
                        "round": 2,
                        "source": r2_src,
                        "valid": res2.valid,
                        "diagnostics": [asdict(d) for d in res2.diagnostics],
                        "semantic_model": res2.semantic_model,
                        "partial_model": res2.partial_model,
                    },
                ]
            )
            assert stab["cross_block_regression"] is True
            assert stab["regressed_block_events"] >= 1
        finally:
            await v.aclose()

    asyncio.run(_run())


def test_blind_split_guard() -> None:
    with pytest.raises(RuntimeError, match="blind Split 2"):
        guard_blind_split(Path("research/data/processed/split2a_blind_sysmbench.jsonl"), allow_blind=False)
    guard_blind_split(Path("research/data/processed/split1_dev_diag.jsonl"), allow_blind=False)


def test_sliding_window_tpm_limiter() -> None:
    async def _run() -> None:
        limiter = SlidingWindowTPMLimiter(max_tokens_per_min=1000)
        e1 = await limiter.acquire(600)
        await limiter.settle(e1, 400)
        e2 = await limiter.acquire(500)
        await limiter.settle(e2, 500)
        assert sum(e[1] for e in limiter._events) == 900

    asyncio.run(_run())


def test_summarize_records_truncation_and_all_round_models() -> None:
    recs = [
        {
            "sample_id": "s1",
            "valid": True,
            "extraction_success": True,
            "truncated": True,
            "final_round": 2,
            "response_model": "snap-b",
            "topology": {"kind_f1": 0.8, "entity_precision": 0.8, "entity_recall": 0.8, "entity_f1": 0.8, "relation_kind_f1": 0.7, "relation_f1": 0.7},
            "stability": {"cross_block_regression": False, "element_loss": False, "delete_to_pass": False},
            "rounds": [
                {"round": 1, "valid": False, "diagnostics": [{"severity": "error"}], "llm": {"truncated": True, "response_model": "snap-a"}},
                {"round": 2, "valid": True, "diagnostics": [], "llm": {"truncated": False, "response_model": "snap-b"}},
            ],
        },
        {
            "sample_id": "s2",
            "valid": False,
            "extraction_success": True,
            "truncated": True,
            "final_round": 2,
            "response_model": "snap-a",
            "topology": {"kind_f1": 0.0, "entity_precision": 0.0, "entity_recall": 0.0, "entity_f1": 0.0, "relation_kind_f1": 0.0, "relation_f1": 0.0},
            "stability": {"cross_block_regression": False, "element_loss": False, "delete_to_pass": False},
            "rounds": [
                {"round": 1, "valid": False, "diagnostics": [{"severity": "error"}], "llm": {"truncated": False, "response_model": "snap-a"}},
                {"round": 2, "valid": False, "diagnostics": [{"severity": "error"}], "llm": {"truncated": True, "response_model": "snap-a"}},
            ],
        },
    ]
    s = summarize_records(recs, max_repair_rounds=3)
    assert s["first_round_truncated_rate"] == 0.5
    assert s["any_round_truncated_rate"] == 1.0
    assert s["final_round_truncated_rate"] == 0.5
    assert s["response_model_counts"] == {"snap-a": 3, "snap-b": 1}
    assert s["observed_response_models"] == ["snap-a", "snap-b"]


def test_llm_client_streaming_sse_parses_reasoning_content_and_usage() -> None:
    captured_payloads: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        captured_payloads.append(body)
        sse_lines = [
            f'data: {json.dumps({"id": "c1", "model": "qwen4-max", "choices": [{"index": 0, "delta": {"reasoning_content": "step1 "}, "finish_reason": None}]})}',
            f'data: {json.dumps({"id": "c1", "model": "qwen4-max", "choices": [{"index": 0, "delta": {"reasoning_content": "step2"}, "finish_reason": None}]})}',
            f'data: {json.dumps({"id": "c1", "model": "qwen4-max", "choices": [{"index": 0, "delta": {"content": "```sysml\npackage P {}\n"}, "finish_reason": None}]})}',
            f'data: {json.dumps({"id": "c1", "model": "qwen4-max", "choices": [{"index": 0, "delta": {"content": "```"}, "finish_reason": "stop"}]})}',
            f'data: {json.dumps({"id": "c1", "model": "qwen4-max", "choices": [], "usage": {"prompt_tokens": 50, "completion_tokens": 120, "total_tokens": 170, "completion_tokens_details": {"reasoning_tokens": 80}}})}',
            "data: [DONE]",
        ]
        raw_sse = ("\n\n".join(sse_lines) + "\n\n").encode("utf-8")
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, content=raw_sse)

    async def _run() -> None:
        client = AsyncEvalLLMClient(
            base_url="https://mock.local/v1",
            api_key="dummy-test-key",
            stream=True,
            transport=httpx.MockTransport(handler),
        )
        try:
            res = await client.chat(
                model="qwen4-max",
                messages=build_zero_shot_messages("Test"),
                temperature=0.0,
                max_tokens=65536,
                seed=42,
            )
            assert captured_payloads[0]["stream"] is True
            assert captured_payloads[0]["stream_options"] == {"include_usage": True}
            assert res.error is None
            assert res.response_model == "qwen4-max"
            assert res.reasoning_content == "step1 step2"
            assert res.has_reasoning is True
            assert res.content == "```sysml\npackage P {}\n```"
            assert res.finish_reason == "stop"
            assert res.truncated is False
            assert res.prompt_tokens == 50
            assert res.reasoning_tokens == 80
            assert res.output_tokens == 40
            assert res.completion_tokens == 120
            assert res.request_params["stream"] is True
        finally:
            await client.aclose()

    asyncio.run(_run())


def test_llm_client_streaming_fallback_when_stream_options_rejected() -> None:
    captured_payloads: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        captured_payloads.append(body)
        if "stream_options" in body:
            return httpx.Response(
                400,
                json={"error": {"message": "Unknown parameter: stream_options"}},
            )
        sse_lines = [
            f'data: {json.dumps({"id": "c2", "model": "glm-5.4", "choices": [{"index": 0, "delta": {"content": "package Q {}"}, "finish_reason": "stop"}]})}',
            "data: [DONE]",
        ]
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            content=("\n\n".join(sse_lines) + "\n\n").encode("utf-8"),
        )

    async def _run() -> None:
        client = AsyncEvalLLMClient(
            base_url="https://mock.local/v1",
            api_key="dummy-test-key",
            stream=True,
            transport=httpx.MockTransport(handler),
        )
        try:
            res = await client.chat(
                model="zhipu/glm-5.4",
                messages=build_zero_shot_messages("Test"),
                temperature=0.0,
                max_tokens=65536,
            )
            assert len(captured_payloads) == 2
            assert "stream_options" in captured_payloads[0]
            assert "stream_options" not in captured_payloads[1]
            assert res.error is None
            assert res.content == "package Q {}"
            assert res.finish_reason == "stop"
            assert res.response_model == "glm-5.4"
            assert res.http_attempts == 2
        finally:
            await client.aclose()

    asyncio.run(_run())


def test_request_budget_caps_429_529_timeout_and_stream_fallback() -> None:
    from research.eval.llm_client import RequestBudget

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        n = len(calls) + 1
        if n == 1:
            calls.append("stream_options_400")
            assert "stream_options" in body
            return httpx.Response(400, json={"error": {"message": "Unknown parameter: stream_options"}})
        if n == 2:
            calls.append("http_429")
            return httpx.Response(429, text="rate_limited")
        if n == 3:
            calls.append("timeout")
            raise httpx.ReadTimeout("simulated timeout")
        if n == 4:
            calls.append("http_529")
            return httpx.Response(529, text="overloaded_error")
        calls.append("unexpected_5th")
        return httpx.Response(200, json={"choices": [{"message": {"content": "should_not_run"}}]})

    async def _run() -> None:
        budget = RequestBudget(max_attempts=4)
        client = AsyncEvalLLMClient(
            base_url="https://mock.local/v1",
            api_key="dummy-test-key",
            stream=True,
            max_retries=6,
            retry_backoff_seconds=0.0,
            transport=httpx.MockTransport(handler),
        )
        try:
            res = await client.chat(
                model="MiniMax-M3.1-Flash",
                messages=build_zero_shot_messages("Test"),
                temperature=0.0,
                max_tokens=65536,
                budget=budget,
            )
            assert calls == ["stream_options_400", "http_429", "timeout", "http_529"]
            assert budget.used_attempts == 4
            assert budget.remaining == 0
            assert res.http_attempts == 4
            assert res.error is not None
        finally:
            await client.aclose()

    asyncio.run(_run())


def test_vanilla_gcr_shares_exact_4_request_budget_across_r1_and_repair_retries() -> None:
    from research.eval.run_baselines import _eval_vanilla_gcr

    bad_src = "package P { private import ScalarValues::*; part def A { attribute x : MissingT; } }"
    calls = {"n": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        # Attempt 1: 429 retry; Attempt 2: R1 invalid model; Attempt 3: 529 retry; Attempt 4: R2 invalid model -> stops at 4!
        if calls["n"] in {1, 3}:
            return httpx.Response(529 if calls["n"] == 3 else 429, text="transient_error")
        return httpx.Response(
            200,
            json={
                "id": f"gcr-{calls['n']}",
                "model": "qwen4-max",
                "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": f"```sysml\n{bad_src}\n```"}}],
                "usage": {"prompt_tokens": 20, "completion_tokens": 20, "total_tokens": 40},
            },
        )

    async def _run() -> None:
        pilot = PilotSubprocessValidator(tooling_dir=TOOLING_DIR, use_daemon=True, timeout_seconds=30)
        val_lock = asyncio.Lock()
        client = AsyncEvalLLMClient(
            base_url="https://mock.local/v1",
            api_key="dummy-test-key",
            max_retries=5,
            retry_backoff_seconds=0.0,
            transport=httpx.MockTransport(handler),
        )
        try:
            ref_model = (await pilot.validate("package P { part def A; }")).semantic_model
            sample = {
                "sample_id": "mock_gcr_budget",
                "input": {"requirement_prompt": "Define A."},
                "metadata": {"difficulty": "easy"},
                "provenance": {"relative_path": "mock/a.sysml"},
            }
            rec = await _eval_vanilla_gcr(
                sample=sample,
                ref_model=ref_model,
                model="qwen4-max",
                zero_shot_rec=None,
                client=client,
                validator=pilot,
                val_lock=val_lock,
                temperature=0.0,
                max_tokens=65536,
                seed=42,
                max_repair_rounds=3,
            )
            assert calls["n"] == 4
            assert rec["llm_budget_cap"] == 4
            assert rec["llm_http_attempts_total"] == 4
            assert rec["llm_decision_rounds_used"] == 2
        finally:
            await client.aclose()
            await pilot.aclose()

    asyncio.run(_run())
