"""
Offline unit & end-to-end tests for the refactored <=4-call ThesisAgent (0 external API calls).
Uses real local OMG SysML v2 Pilot 0.63.1 + `httpx.MockTransport`.
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))
sys.path.insert(0, str(REPO_ROOT))

from sysml_workspace.parser import PilotSubprocessValidator

from research.eval.llm_client import AsyncEvalLLMClient
from research.eval.run_baselines import summarize_records
from research.thesis_agent.agent import main as agent_main
from research.thesis_agent.agent import run_live_evaluation, run_thesis_agent_sample
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.offline import TOOLING
from research.thesis_agent.pool0_retriever import select_pool0_cards
from research.thesis_agent.scope_guard import (
    build_candidate_snapshot,
    compute_repair_route_and_scope,
    evaluate_candidate_acceptance,
    try_deterministic_pre_repair,
)
from research.thesis_agent.static_auditor import audit_valid_model


def test_dynamic_pool0_retrieval_vs_static_baseline() -> None:
    action_prompt = "Define an action workflow transferring item flows through sequential steps and fork/decide control nodes."
    dyn_cards = [c["card_id"] for c in select_pool0_cards(requirement_prompt=action_prompt, dynamic=True)]
    assert len(dyn_cards) == 3
    assert any(cid in {"pool0_card_08", "pool0_card_09", "pool0_card_10"} for cid in dyn_cards)

    static_cards = [c["card_id"] for c in select_pool0_cards(requirement_prompt=action_prompt, dynamic=False)]
    assert static_cards == ["pool0_card_06", "pool0_card_13", "pool0_card_16"]

    ver_prompt = "Model a requirement with formal objective verification case and analysis case evaluation."
    ver_cards = [c["card_id"] for c in select_pool0_cards(requirement_prompt=ver_prompt, dynamic=True)]
    assert "pool0_card_18" in ver_cards


def test_deterministic_pre_repair_bare_import_and_stdlib() -> None:
    async def _verify() -> None:
        pilot = PilotSubprocessValidator(TOOLING)
        try:
            bare_src = "package P {\n    import ScalarValues::*;\n    part def A { attribute x : Real; }\n}\n"
            res1 = await pilot.validate(bare_src)
            assert not res1.valid
            fixed1, ops1 = try_deterministic_pre_repair(bare_src, res1)
            assert ops1 and ops1[0]["operation"] == "insert_private_visibility"
            assert "private import ScalarValues::*;" in fixed1
            assert (await pilot.validate(fixed1)).valid

            missing_isq = "package P {\n    part def A { attribute m : MassValue; }\n}\n"
            res2 = await pilot.validate(missing_isq)
            assert not res2.valid
            fixed2, ops2 = try_deterministic_pre_repair(missing_isq, res2)
            assert ops2 and ops2[0]["operation"] == "insert_pinned_stdlib_imports"
            assert "ISQ" in ops2[0]["libraries"]
            assert (await pilot.validate(fixed2)).valid

            # Unavailable pinned symbol SI::ms must NOT trigger bogus import injection
            unavail = "package P {\n    private import ScalarValues::*;\n    attribute x : SI::ms;\n}\n"
            res3 = await pilot.validate(unavail)
            assert not res3.valid
            fixed3, ops3 = try_deterministic_pre_repair(unavail, res3)
            assert fixed3 == unavail and ops3 == []
        finally:
            await pilot.aclose()

    asyncio.run(_verify())


def test_static_auditor_catches_three_real_defect_classes_without_comment_bias() -> None:
    # 1. Comment-misled linearized action chain (S1.2 class)
    linear_src = """
    // Transitions: paused -> running or paused -> stopped
    package P {
        item def Sig;
        action def Ctrl {
            action ready;
            action running;
            action paused;
            action stopped;
            action step1 { accept s : Sig; }
            action step2 { accept s : Sig; }
            first ready;
            then running;
            then paused;
            then step1;
            then running;
            then step2;
            then stopped;
        }
    }
    """
    f1 = audit_valid_model(
        requirement_prompt="From paused mode, either transition to running or advance to stopped.",
        source=linear_src,
    )
    assert any(x["code"] == "behavior_linearized_branch" and x["confidence"] == "high" for x in f1)

    # 2. Directional transfer port missing in/out (S1.1 class)
    port_src = """
    package P {
        item def Force;
        port def ForcePort {
            attribute mag : Real;
        }
        part def A {
            port p : ForcePort;
        }
    }
    """
    f2 = audit_valid_model(
        requirement_prompt="Components expose directional input and output force ports to transfer loads.",
        source=port_src,
    )
    assert any(x["code"] == "port_missing_direction" and x["confidence"] == "high" for x in f2)

    # 3. Doc-only requirement + uncoupled optional action & boolean flag (S1.3 class)
    uncoupled_src = """
    package P {
        private import ScalarValues::*;
        action def ModeA;
        action def ModeB;
        part def SystemX {
            attribute count : Integer;
            attribute useA : Boolean;
            action optA : ModeA[0..1];
            assert constraint c1 { count == 4 implies useA }
        }
        requirement def R1 {
            doc /* count 4 must select optA exclusively. */
            subject x : SystemX;
        }
    }
    """
    f3 = audit_valid_model(
        requirement_prompt="Constraint: a four-cylinder engine must pair exclusively with corresponding torque actions.",
        source=uncoupled_src,
    )
    codes3 = {x["code"] for x in f3}
    assert "requirement_unformalized" in codes3
    assert "variation_uncoupled_in_constraints" in codes3

    # 4. Clean compliant model triggers 0 high-confidence findings
    clean_src = """
    package CleanPkg {
        private import ScalarValues::*;
        item def Force;
        port def OutPort { out item f : Force; }
        part def A {
            attribute val : Real = 10.0;
        }
        requirement def ReqA {
            doc /* val must exceed 5.0. */
            subject a : A;
            require constraint { a.val > 5.0 }
        }
    }
    """
    f4 = audit_valid_model(
        requirement_prompt="Component A has directional output port and constraint val must exceed 5.0.",
        source=clean_src,
    )
    assert [x for x in f4 if x["confidence"] == "high"] == []


def test_four_layer_acceptance_scope_lock_syntax_unblock_and_deletion_guard() -> None:
    async def _verify() -> None:
        pilot = PilotSubprocessValidator(TOOLING)
        cfg = ThesisAgentConfig()
        try:
            # Multi-block model where block B has semantic error and A, C, D are healthy -> locked
            base_sem_err = (
                "package P {\n"
                "    private import ScalarValues::*;\n"
                "    part def A { attribute ok1 : Real = 1.0; }\n"
                "    part def B { attribute bad : MissingType; }\n"
                "    part def C { attribute ok2 : Real = 2.0; }\n"
                "    part def D { attribute ok3 : Real = 3.0; }\n"
                "}\n"
            )
            res_base = await pilot.validate(base_sem_err)
            snap_base = build_candidate_snapshot(
                round_idx=1,
                source=base_sem_err,
                extracted_ok=True,
                truncated=False,
                val_result=res_base,
            )
            route = compute_repair_route_and_scope(
                source=base_sem_err,
                extracted_ok=True,
                truncated=False,
                val_result=res_base,
                config=cfg,
            )
            assert route["route"] == "path_c_scoped_semantic"
            assert route["scope_enforced"] is True
            assert "P::B" in route["allowed_blocks"]
            assert "P::D" in route["locked_blocks"]

            # Out-of-scope edit touches locked block D -> rejected!
            oos_src = base_sem_err.replace("ok3 : Real = 3.0;", "ok3 : Real = 999.0;")
            res_oos = await pilot.validate(oos_src)
            snap_oos = build_candidate_snapshot(
                round_idx=2,
                source=oos_src,
                extracted_ok=True,
                truncated=False,
                val_result=res_oos,
            )
            d_oos = evaluate_candidate_acceptance(best=snap_base, cand=snap_oos, route_info=route, config=cfg)
            assert d_oos["accepted"] is False
            assert d_oos["reason"] == "out_of_scope_modification"

            # Syntax unblock even when semantic errors rise -> accepted!
            syn_src = "package P { private import ScalarValues::*; part def Bad {{ attribute x : Missing; }"
            res_syn = await pilot.validate(syn_src)
            snap_syn = build_candidate_snapshot(
                round_idx=1, source=syn_src, extracted_ok=True, truncated=False, val_result=res_syn
            )
            unblocked_src = (
                "package P {\n"
                "    private import ScalarValues::*;\n"
                "    part def Bad { attribute x : Missing1; attribute y : Missing2; attribute z : Missing3; }\n"
                "}\n"
            )
            res_unb = await pilot.validate(unblocked_src)
            snap_unb = build_candidate_snapshot(
                round_idx=2, source=unblocked_src, extracted_ok=True, truncated=False, val_result=res_unb
            )
            d_unb = evaluate_candidate_acceptance(
                best=snap_syn,
                cand=snap_unb,
                route_info={"route": "path_b_syntax_unblock"},
                config=cfg,
            )
            assert d_unb["accepted"] is True
            assert d_unb["reason"] == "syntax_unblocked_progress"

            # Delete-to-pass guard: stripping 7/8 modeling statements to pass -> rejected!
            rich_bad = (
                "package P {\n"
                "    private import ScalarValues::*;\n"
                "    part def A { attribute x : Real = 1.0; }\n"
                "    part def B { attribute y : Real = 2.0; }\n"
                "    part def C { attribute z : Real = 3.0; }\n"
                "    part def D { attribute w : MissingT; }\n"
                "}\n"
            )
            res_rich = await pilot.validate(rich_bad)
            snap_rich = build_candidate_snapshot(
                round_idx=1, source=rich_bad, extracted_ok=True, truncated=False, val_result=res_rich
            )
            gutted_valid = "package P { part def Minimal; }"
            res_gut = await pilot.validate(gutted_valid)
            snap_gut = build_candidate_snapshot(
                round_idx=2, source=gutted_valid, extracted_ok=True, truncated=False, val_result=res_gut
            )
            d_del = evaluate_candidate_acceptance(
                best=snap_rich,
                cand=snap_gut,
                route_info={"route": "path_b_syntax_unblock"},
                config=cfg,
            )
            assert d_del["accepted"] is False
            assert d_del["reason"] == "content_deletion_guard"
        finally:
            await pilot.aclose()

    asyncio.run(_verify())


def _make_mock_client(replies: list[tuple[str, str]]) -> AsyncEvalLLMClient:
    idx = {"i": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        i = min(idx["i"], len(replies) - 1)
        idx["i"] += 1
        finish_reason, content = replies[i]
        return httpx.Response(
            200,
            json={
                "id": f"resp-{i}",
                "model": "qwen4-max",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": finish_reason,
                        "message": {"role": "assistant", "reasoning_content": "step-by-step", "content": content},
                    }
                ],
                "usage": {
                    "prompt_tokens": 100,
                    "completion_tokens": 120,
                    "total_tokens": 220,
                    "completion_tokens_details": {"reasoning_tokens": 80},
                },
            },
        )

    return AsyncEvalLLMClient(
        base_url="https://mock.local/v1",
        api_key="dummy-key",
        transport=httpx.MockTransport(handler),
    )


def test_end_to_end_truncation_recovery_polish_and_budget_cap() -> None:
    async def _verify() -> None:
        pilot = PilotSubprocessValidator(TOOLING)
        val_lock = asyncio.Lock()
        try:
            ref_src = "package Ref { private import ScalarValues::*; part def Tank { attribute val : Real = 10.0; } }"
            ref_model = (await pilot.validate(ref_src)).semantic_model
            sample = {
                "sample_id": "mock_dev_001",
                "input": {
                    "requirement_prompt": "Define part Tank with attribute val greater than 5.0 and formal requirement."
                },
                "metadata": {"difficulty": "easy"},
                "provenance": {"relative_path": "mock/tank.sysml"},
            }

            # Scenario 1: R1 truncated -> R2 Path A syntax error -> R3 Path B valid & clean
            r1_trunc = ("length", "")
            r2_syntax = (
                "stop",
                "```sysml\npackage TankPkg { private import ScalarValues::*; part def Tank { attribute val : Real = 10.0; }\n```",
            )
            r3_valid = (
                "stop",
                "```sysml\npackage TankPkg {\n    private import ScalarValues::*;\n    part def Tank { attribute val : Real = 10.0; }\n    requirement def ReqT { subject t : Tank; require constraint { t.val > 5.0 } }\n}\n```",
            )
            c1 = _make_mock_client([r1_trunc, r2_syntax, r3_valid])
            try:
                rec1 = await run_thesis_agent_sample(
                    sample=sample,
                    ref_model=ref_model,
                    model="qwen4-max",
                    client=c1,
                    validator=pilot,
                    val_lock=val_lock,
                    config=ThesisAgentConfig(),
                )
            finally:
                await c1.aclose()

            assert rec1["valid"] is True
            assert rec1["agent_audit"]["llm_calls_used"] == 3
            assert rec1["agent_audit"]["llm_calls_used"] <= 4
            assert rec1["agent_audit"]["round_audits"][1]["route"]["route"] == "path_a_truncation_recovery"
            assert rec1["agent_audit"]["round_audits"][2]["route"]["route"] == "path_b_syntax_unblock"
            assert rec1["first_valid_round"] == 3
            summary = summarize_records([rec1], max_repair_rounds=3)
            assert summary["csr_at_4"] == 1.0
            assert summary["csr_at_1"] == 0.0

            # Scenario 2: R1 compiles with doc-only requirement -> Path D polish breaks compile -> rolled back to R1!
            r1_doc_only = (
                "stop",
                "```sysml\npackage TankPkg {\n    private import ScalarValues::*;\n    part def Tank { attribute val : Real = 10.0; }\n    requirement def ReqT { doc /* val must exceed 5.0 */ subject t : Tank; }\n}\n```",
            )
            r2_broken = ("stop", "```sysml\npackage TankPkg { broken syntax {{\n```")
            c2 = _make_mock_client([r1_doc_only, r2_broken])
            try:
                rec2 = await run_thesis_agent_sample(
                    sample=sample,
                    ref_model=ref_model,
                    model="qwen4-max",
                    client=c2,
                    validator=pilot,
                    val_lock=val_lock,
                    config=ThesisAgentConfig(),
                )
            finally:
                await c2.aclose()

            assert rec2["valid"] is True
            assert rec2["first_valid_round"] == 1
            assert rec2["agent_audit"]["llm_calls_used"] == 2
            assert rec2["agent_audit"]["round_audits"][1]["accepted"] is False
            assert rec2["agent_audit"]["round_audits"][1]["decision_reason"] == "broke_valid_compilation"
            assert rec2["rounds"][-1]["valid"] is True
            assert rec2["rounds"][-1]["diagnostics"] == []
        finally:
            await pilot.aclose()

    asyncio.run(_verify())


def test_agent_cli_dry_run_and_blind_split_guards() -> None:
    rc = agent_main(["--split", "split1_dev_diag", "--limit", "3", "--dry-run"])
    assert rc == 0

    with pytest.raises(RuntimeError):
        agent_main(["--split", "split2a_blind_sysmbench", "--dry-run"])

    with pytest.raises(RuntimeError):
        agent_main(["--split", "split1_dev_val", "--dry-run"])

    assert ThesisAgentConfig.from_ablation("no_semantic_polish").enable_semantic_polish is False
    assert ThesisAgentConfig.from_ablation("full").max_llm_calls == 4
    json.dumps(ThesisAgentConfig().to_dict())


def test_agent_module_does_not_install_offline_socket_guard() -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join([str(REPO_ROOT / "backend" / "src"), str(REPO_ROOT)])
    code = (
        "import sys; "
        "import research.thesis_agent.agent as mod; "
        "assert 'rq1_isolation' not in sys.modules; "
        "sys.audit('socket.connect', (None, ('api.example.invalid', 443))); "
        "print('OK')"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"stderr={proc.stderr}\nstdout={proc.stdout}"
    assert "OK" in proc.stdout


def test_rejection_feedback_changes_next_round_prompt() -> None:
    captured_prompts: list[str] = []
    base_err = (
        "package ScopeDemo {\n"
        "    private import ScalarValues::*;\n"
        "    part def A { attribute ok1 : Real = 1.0; }\n"
        "    part def B { attribute bad : MissingT; }\n"
        "    part def C { attribute ok2 : Real = 2.0; }\n"
        "    part def D { attribute ok3 : Real = 3.0; }\n"
        "}"
    )
    oos_edit = base_err.replace("ok3 : Real = 3.0;", "ok3 : Real = 999.0;")
    clean_fix = base_err.replace("attribute bad : MissingT;", "attribute bad : Real = 4.0;")
    replies = [
        ("stop", f"```sysml\n{base_err}\n```"),
        # R2 edits locked out-of-scope block D -> rejected with out_of_scope_modification
        ("stop", f"```sysml\n{oos_edit}\n```"),
        # R3 keeps A, C, D byte-identical and fixes B cleanly
        ("stop", f"```sysml\n{clean_fix}\n```"),
    ]
    idx = {"i": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        captured_prompts.append(json.dumps(body["messages"], ensure_ascii=False))
        i = min(idx["i"], len(replies) - 1)
        idx["i"] += 1
        finish_reason, content = replies[i]
        return httpx.Response(
            200,
            json={
                "id": f"resp-rej-{i}",
                "model": "qwen4-max",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": finish_reason,
                        "message": {"role": "assistant", "content": content},
                    }
                ],
                "usage": {"prompt_tokens": 50, "completion_tokens": 50, "total_tokens": 100},
            },
        )

    async def _verify() -> None:
        pilot = PilotSubprocessValidator(TOOLING)
        val_lock = asyncio.Lock()
        client = AsyncEvalLLMClient(
            base_url="https://mock.local/v1",
            api_key="dummy-key",
            transport=httpx.MockTransport(handler),
        )
        try:
            ref_model = (await pilot.validate(clean_fix)).semantic_model
            sample = {
                "sample_id": "mock_rej_001",
                "input": {"requirement_prompt": "Define A, B, C, D with Real attributes."},
                "metadata": {"difficulty": "easy"},
                "provenance": {"relative_path": "mock/scope.sysml"},
            }
            rec = await run_thesis_agent_sample(
                sample=sample,
                ref_model=ref_model,
                model="qwen4-max",
                client=client,
                validator=pilot,
                val_lock=val_lock,
                config=ThesisAgentConfig(enable_semantic_polish=False),
            )
            assert rec["valid"] is True
            assert rec["agent_audit"]["llm_calls_used"] == 3
            assert rec["agent_audit"]["round_audits"][1]["accepted"] is False
            assert rec["agent_audit"]["round_audits"][1]["decision_reason"] == "out_of_scope_modification"
            # Rejected candidate source & diagnostics must be preserved for block-level replay
            assert "999.0" in rec["agent_audit"]["round_audits"][1]["candidate_source"]
            assert "999.0" not in rec["rounds"][1]["source"]
            assert isinstance(rec["agent_audit"]["round_audits"][1]["candidate_diagnostics"], list)
            assert len(captured_prompts) == 3
            assert captured_prompts[2] != captured_prompts[1]
            assert "out_of_scope_modification" in captured_prompts[2]
            assert "ScopeDemo::D" in captured_prompts[2]
        finally:
            await client.aclose()
            await pilot.aclose()

    asyncio.run(_verify())


def test_formal_live_evaluation_on_real_dev_diag_sample(tmp_path: Path) -> None:
    dev_path = REPO_ROOT / "research" / "data" / "processed" / "split1_dev_diag.jsonl"
    first_line = next(line for line in dev_path.read_text(encoding="utf-8").splitlines() if line.strip())
    sample = json.loads(first_line)
    # Confirm real dataset rows do not ship prebuilt reference.semantic_model
    assert "semantic_model" not in (sample.get("reference") or {})
    ref_source = str(sample["reference"]["sysml_source"])

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "id": "resp-real-0",
                "model": "qwen4-max",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": f"```sysml\n{ref_source}\n```"},
                    }
                ],
                "usage": {"prompt_tokens": 120, "completion_tokens": 180, "total_tokens": 300},
            },
        )

    async def _verify() -> None:
        client = AsyncEvalLLMClient(
            base_url="https://mock.local/v1",
            api_key="dummy-key",
            transport=httpx.MockTransport(handler),
        )
        try:
            summaries = await run_live_evaluation(
                samples=[sample],
                models=["qwen4-max"],
                split_name="split1_dev_diag",
                ablation="full",
                cfg=ThesisAgentConfig(enable_semantic_polish=False),
                output_dir=tmp_path,
                concurrency=1,
                client=client,
            )
        finally:
            await client.aclose()

        assert summaries["qwen4-max"]["csr_at_1"] == 1.0
        out_jsonl = tmp_path / "split1_dev_diag" / "full" / "qwen4-max" / "thesis_agent.jsonl"
        summary_json = tmp_path / "split1_dev_diag" / "full" / "SUMMARY.json"
        assert out_jsonl.is_file()
        assert summary_json.is_file()
        manifest_json = tmp_path / "split1_dev_diag" / "full" / "RUN_MANIFEST.json"
        assert manifest_json.is_file()
        manifest = json.loads(manifest_json.read_text(encoding="utf-8"))
        assert manifest["split"] == "split1_dev_diag"
        assert manifest["extractor_sha256"] and len(manifest["extractor_sha256"]) == 64
        assert manifest["temperatures_by_model"]["qwen4-max"] == 0.0
        rows = [json.loads(line) for line in out_jsonl.read_text(encoding="utf-8").splitlines() if line.strip()]
        assert len(rows) == 1
        assert rows[0]["api_error"] is None
        assert rows[0]["valid"] is True
        assert rows[0]["topology"]["entity_f1"] == 1.0

    asyncio.run(_verify())
