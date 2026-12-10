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
                config=ThesisAgentConfig(enable_semantic_polish=False, patch_protocol="whole_file"),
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


def test_v2_patch_engine_intervals_parent_child_crlf_non_bmp_and_fallbacks() -> None:
    from research.thesis_agent.patch_engine import (
        apply_block_patch_plan,
        build_authorization_plan,
        verify_protected_utf8_bytes,
    )

    async def _verify() -> None:
        pilot = PilotSubprocessValidator(TOOLING)
        cfg = ThesisAgentConfig()
        try:
            # 1. Child writable inside healthy parent + CRLF + non-BMP comment preserves parent shell & sibling bytes
            src_child = (
                "// Emoji header 🚀\r\n"
                "package Plant {\r\n"
                "    private import ScalarValues::*;\r\n"
                "    part def HealthySibling { attribute ok : Real = 1.0; }\r\n"
                "    part def OuterParent {\r\n"
                "        attribute keepShell : Real = 2.0;\r\n"
                "        part def InnerBroken { attribute bad : MissingType; }\r\n"
                "        part def InnerHealthy { attribute good : Real = 3.0; }\r\n"
                "    }\r\n"
                "}\r\n"
            )
            res_child = await pilot.validate(src_child)
            plan_child = build_authorization_plan(source=src_child, val_result=res_child, config=cfg)
            assert plan_child["plan_status"] == "scoped_patch_ready"
            assert plan_child["block_patch_compatible"] is True
            assert "Plant::OuterParent::InnerBroken" in plan_child["target_spans"]
            assert "Plant::OuterParent" not in plan_child["target_spans"]

            patch_ok = (
                "<<<BLOCK Plant::OuterParent::InnerBroken>>>\n"
                "part def InnerBroken { attribute bad : Real = 4.0; }\n"
                "<<<END>>>"
            )
            spliced, meta = apply_block_patch_plan(
                original_source=src_child,
                raw_content=patch_ok,
                plan=plan_child,
                truncated=False,
                patch_protocol="block_patch",
            )
            assert meta["ok"] is True
            assert meta["patch_mode"] == "explicit_block_patch"
            assert meta["protected_bytes_verified"] is True
            assert verify_protected_utf8_bytes(src_child, spliced, plan_child) is True
            assert "// Emoji header 🚀\r\n" in spliced
            assert "attribute keepShell : Real = 2.0;" in spliced
            assert "part def InnerHealthy { attribute good : Real = 3.0; }" in spliced
            assert (await pilot.validate(spliced)).valid is True

            # Malformed / truncated / out-of-scope / unauthorized sibling / unauthorized import patches -> rejected
            for bad_patch, truncated, expected_reason in (
                ("<<<BLOCK Plant::OuterParent::InnerBroken>>>\npart def InnerBroken { attribute bad : Real; }", False, "malformed_patch"),
                (patch_ok, True, "truncated_output"),
                ("<<<BLOCK Plant::HealthySibling>>>\npart def HealthySibling { attribute ok : Real = 9.0; }\n<<<END>>>", False, "patch_target_out_of_scope"),
                (
                    (
                        "<<<BLOCK Plant::OuterParent::InnerBroken>>>\n"
                        "part def InnerBroken { attribute bad : Real = 4.0; }\n"
                        "part def SneakyExtra { attribute x : Real; }\n"
                        "<<<END>>>"
                    ),
                    False,
                    "unauthorized_sibling_declaration",
                ),
                (
                    "<<<IMPORTS UnknownPkg>>>\nprivate import ISQ::*;\n<<<END>>>\n" + patch_ok,
                    False,
                    "unauthorized_import_patch",
                ),
            ):
                _, bad_meta = apply_block_patch_plan(
                    original_source=src_child,
                    raw_content=bad_patch,
                    plan=plan_child,
                    truncated=truncated,
                    patch_protocol="block_patch",
                )
                assert bad_meta["ok"] is False, f"Expected failure for {expected_reason}"
                assert bad_meta["reason"] == expected_reason

            # Unmarked full SysML fallback in block_patch mode -> restricted full_file_auto_spliced
            full_reply = (
                "```sysml\n"
                + src_child.replace("attribute bad : MissingType;", "attribute bad : Real = 5.0;").replace(
                    "attribute ok : Real = 1.0;", "attribute ok : Real = 999.0;"
                )
                + "\n```"
            )
            fb_src, fb_meta = apply_block_patch_plan(
                original_source=src_child,
                raw_content=full_reply,
                plan=plan_child,
                truncated=False,
                patch_protocol="block_patch",
            )
            assert fb_meta["ok"] is True
            assert fb_meta["patch_mode"] == "full_file_auto_spliced"
            assert "attribute bad : Real = 5.0;" in fb_src
            # Protected sibling must remain untouched even though full reply tried to change it!
            assert "attribute ok : Real = 1.0;" in fb_src
            assert "999.0" not in fb_src

            # 2. Parent writable WITH locked healthy descendant -> subtract locked descendant -> scoped_compatible_only
            src_parent = (
                "package Plant {\n"
                "    private import ScalarValues::*;\n"
                "    part def Sibling1 { attribute s1 : Real = 1.0; }\n"
                "    part def Sibling2 { attribute s2 : Real = 2.0; }\n"
                "    part def OuterBroken {\n"
                "        attribute brokenAttr : MissingType;\n"
                "        part def LockedChild { attribute c : Real = 3.0; }\n"
                "    }\n"
                "}\n"
            )
            res_parent = await pilot.validate(src_parent)
            plan_parent = build_authorization_plan(source=src_parent, val_result=res_parent, config=cfg)
            assert plan_parent["plan_status"] == "scoped_compatible_only"
            assert plan_parent["block_patch_compatible"] is False
            assert "Plant::OuterBroken::LockedChild" in plan_parent["locked_descendants"].get("Plant::OuterBroken", [])

            # Compatible whole-file edit preserving LockedChild + Sibling1/2 succeeds; mutating LockedChild fails!
            ok_parent_full = src_parent.replace("attribute brokenAttr : MissingType;", "attribute brokenAttr : Real = 1.0;")
            _, ok_p_meta = apply_block_patch_plan(
                original_source=src_parent,
                raw_content=f"```sysml\n{ok_parent_full}\n```",
                plan=plan_parent,
                truncated=False,
                patch_protocol="block_patch",
            )
            assert ok_p_meta["ok"] is True
            bad_parent_full = ok_parent_full.replace("attribute c : Real = 3.0;", "attribute c : Real = 9.0;")
            _, bad_p_meta = apply_block_patch_plan(
                original_source=src_parent,
                raw_content=f"```sysml\n{bad_parent_full}\n```",
                plan=plan_parent,
                truncated=False,
                patch_protocol="block_patch",
            )
            assert bad_p_meta["ok"] is False
            assert bad_p_meta["reason"] == "out_of_scope_modification"

            # 3. Duplicate block names -> conservative fallback_ambiguous_scope
            dup_src = (
                "package DupPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def Same { attribute a : MissingType; }\n"
                "    part def Same { attribute b : Real; }\n"
                "}\n"
            )
            res_dup = await pilot.validate(dup_src)
            plan_dup = build_authorization_plan(source=dup_src, val_result=res_dup, config=cfg)
            assert "DupPkg::Same" in plan_dup["duplicate_blocks"]
            assert plan_dup["scope_enforced"] is False
            assert plan_dup["plan_status"] == "fallback_ambiguous_scope"
        finally:
            await pilot.aclose()

    asyncio.run(_verify())


def test_v2_two_stage_per_library_pre_repair_exact_si_and_identity_diff() -> None:
    from research.thesis_agent.diagnostics import (
        cluster_diagnostics,
        new_errors_multiset_diff,
    )
    from research.thesis_agent.scope_guard import run_deterministic_pre_repair

    async def _verify() -> None:
        pilot = PilotSubprocessValidator(TOOLING)
        val_lock = asyncio.Lock()
        cfg = ThesisAgentConfig()
        try:
            # 1. Bare import + missing ISQ chains in one pass (bare import cleared -> downstream semantic revealed -> ISQ added)
            chained_src = (
                "package ChainPkg {\n"
                "    import ScalarValues::*;\n"
                "    part def Box { attribute m : MassValue; }\n"
                "}\n"
            )
            res0 = await pilot.validate(chained_src)
            snap0 = build_candidate_snapshot(round_idx=1, source=chained_src, extracted_ok=True, truncated=False, val_result=res0)
            snap_after, probes_used = await run_deterministic_pre_repair(
                snap=snap0,
                validator=pilot,
                val_lock=val_lock,
                config=cfg,
            )
            assert probes_used >= 2
            assert snap_after.valid is True
            op_names = [op["operation"] for op in snap_after.pre_repair_ops]
            assert "insert_private_visibility" in op_names
            assert any(op["operation"] in {"insert_exact_stdlib_import", "insert_pinned_stdlib_import"} for op in snap_after.pre_repair_ops)

            # 2. Multi-package exact SI::kg import MUST land in the owning package (PkgB), not PkgA!
            multi_pkg = (
                "package PkgA {\n"
                "    private import ScalarValues::*;\n"
                "    part def A { attribute x : Real = 1.0; }\n"
                "}\n"
                "package PkgB {\n"
                "    private import ScalarValues::*;\n"
                "    private import ISQ::*;\n"
                "    part def B { attribute m : MassValue = 5.0 [kg]; }\n"
                "}\n"
            )
            res_mp = await pilot.validate(multi_pkg)
            assert not res_mp.valid
            snap_mp = build_candidate_snapshot(round_idx=1, source=multi_pkg, extracted_ok=True, truncated=False, val_result=res_mp)
            snap_mp_fixed, _ = await run_deterministic_pre_repair(
                snap=snap_mp,
                validator=pilot,
                val_lock=val_lock,
                config=cfg,
            )
            assert snap_mp_fixed.valid is True
            assert "private import SI::kg;" in snap_mp_fixed.source
            assert snap_mp_fixed.source.index("private import SI::kg;") > snap_mp_fixed.source.index("package PkgB")

            # 3. Single-letter SI collision (feature named `s` or `A` alongside `kg`):
            #    Exact `private import SI::kg;` resolves `kg` cleanly WITHOUT colliding with user feature `A` / `s`!
            collision_src = (
                "package CollidePkg {\n"
                "    private import ScalarValues::*;\n"
                "    private import ISQ::*;\n"
                "    part def Motor {\n"
                "        attribute A : Real = 1.0;\n"
                "        attribute s : Real = 2.0;\n"
                "        attribute massVal : MassValue = 10.0 [kg];\n"
                "    }\n"
                "}\n"
            )
            res_col = await pilot.validate(collision_src)
            snap_col = build_candidate_snapshot(round_idx=1, source=collision_src, extracted_ok=True, truncated=False, val_result=res_col)
            snap_col_fixed, _ = await run_deterministic_pre_repair(
                snap=snap_col,
                validator=pilot,
                val_lock=val_lock,
                config=cfg,
            )
            assert snap_col_fixed.valid is True
            assert "private import SI::*;" not in snap_col_fixed.source
            assert "private import SI::kg;" in snap_col_fixed.source

            # 4. Line-shift tolerance & distinct-scope clustering
            two_scope = (
                "package ClusPkg {\n"
                "    part def One { attribute x : MissingT; }\n"
                "    part def Two { attribute y : MissingT; }\n"
                "}\n"
            )
            res_two = await pilot.validate(two_scope)
            shifted = "\n\n" + two_scope
            res_shifted = await pilot.validate(shifted)
            assert new_errors_multiset_diff(two_scope, res_two.diagnostics, shifted, res_shifted.diagnostics) == []
            clusters = cluster_diagnostics(two_scope, list(res_two.diagnostics), max_clusters=10)
            scopes = {c["scope"] for c in clusters}
            assert "ClusPkg::One" in scopes and "ClusPkg::Two" in scopes
        finally:
            await pilot.aclose()

    asyncio.run(_verify())


def test_v2_content_guard_partial_ast_collapse_family_wipeout_and_valid_refactor() -> None:
    async def _verify() -> None:
        pilot = PilotSubprocessValidator(TOOLING)
        cfg = ThesisAgentConfig()
        try:
            # 1. Partial AST entity_count rises (syntax-broken source has tiny partial AST) while >40% modeling statements wiped out -> REJECTED!
            syntax_rich = (
                "package RichPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def A { attribute a1 : Real = 1.0; attribute a2 : Real = 2.0; }\n"
                "    part def B { attribute b1 : Real = 3.0; attribute b2 : Real = 4.0; }\n"
                "    part def C { attribute c1 : Real = 5.0; attribute c2 : Real = 6.0; }\n"
                "    part def Broken {{ attribute z : Real = 7.0; }\n"
            )
            res_rich = await pilot.validate(syntax_rich)
            stub_valid = (
                "package RichPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def A { attribute a1 : Real = 1.0; }\n"
                "    part def B;\n"
                "}\n"
            )
            res_stub = await pilot.validate(stub_valid)
            snap_stub = build_candidate_snapshot(round_idx=2, source=stub_valid, extracted_ok=True, truncated=False, val_result=res_stub)
            # Force scenario where partial AST had fewer entities than valid stub
            snap_rich_small_ast = build_candidate_snapshot(round_idx=1, source=syntax_rich, extracted_ok=True, truncated=False, val_result=res_rich)
            snap_rich_small_ast.entity_count = 2
            assert snap_stub.entity_count is not None and snap_stub.entity_count > snap_rich_small_ast.entity_count
            dec_collapse = evaluate_candidate_acceptance(
                best=snap_rich_small_ast,
                cand=snap_stub,
                route_info={"route": "path_b_syntax_unblock"},
                config=cfg,
            )
            assert dec_collapse["accepted"] is False
            assert dec_collapse["reason"] == "content_deletion_guard"
            assert dec_collapse["details"]["trigger"] == "extreme_statement_drop"

            # 2. Critical family wipeout: constraint_requirement drops >=2 -> 0 with ~25% drop (>15%, <40%) -> REJECTED!
            req_rich = (
                "package ReqPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def S { attribute v : MissingT; attribute w : Real = 1.0; attribute u : Real = 2.0; }\n"
                "    part def P1 { attribute a1 : Real = 1.0; attribute a2 : Real = 2.0; }\n"
                "    part def P2 { attribute b1 : Real = 3.0; attribute b2 : Real = 4.0; }\n"
                "    part def P3 { attribute c1 : Real = 5.0; attribute c2 : Real = 6.0; }\n"
                "    part def P4 { attribute d1 : Real = 7.0; attribute d2 : Real = 8.0; }\n"
                "    part def P5 { attribute e1 : Real = 9.0; attribute e2 : Real = 10.0; }\n"
                "    requirement def R1 { subject s : S; require constraint { s.w > 0.0 } }\n"
                "    requirement def R2 { subject s : S; require constraint { s.u > 0.0 } }\n"
                "}\n"
            )
            req_wiped = (
                "package ReqPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def S { attribute v : Real = 0.0; attribute w : Real = 1.0; attribute u : Real = 2.0; }\n"
                "    part def P1 { attribute a1 : Real = 1.0; attribute a2 : Real = 2.0; }\n"
                "    part def P2 { attribute b1 : Real = 3.0; attribute b2 : Real = 4.0; }\n"
                "    part def P3 { attribute c1 : Real = 5.0; attribute c2 : Real = 6.0; }\n"
                "    part def P4 { attribute d1 : Real = 7.0; attribute d2 : Real = 8.0; }\n"
                "    part def P5 { attribute e1 : Real = 9.0; attribute e2 : Real = 10.0; }\n"
                "}\n"
            )
            snap_req1 = build_candidate_snapshot(round_idx=1, source=req_rich, extracted_ok=True, truncated=False, val_result=await pilot.validate(req_rich))
            snap_req2 = build_candidate_snapshot(round_idx=2, source=req_wiped, extracted_ok=True, truncated=False, val_result=await pilot.validate(req_wiped))
            dec_wipe = evaluate_candidate_acceptance(
                best=snap_req1,
                cand=snap_req2,
                route_info={"route": "path_c_scoped_semantic", "scope_enforced": False},
                config=cfg,
            )
            assert dec_wipe["accepted"] is False
            assert dec_wipe["reason"] == "content_deletion_guard"
            assert dec_wipe["details"]["trigger"] == "critical_family_wipeout"

            # 3. Legitimate equivalent refactoring (multiplicity consolidation wheel1..4 -> wheels[4]) -> ACCEPTED!
            expanded_wheels = (
                "package CarPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def Wheel { attribute radius : MissingT; }\n"
                "    part def Car {\n"
                "        part wheel1 : Wheel;\n"
                "        part wheel2 : Wheel;\n"
                "        part wheel3 : Wheel;\n"
                "        part wheel4 : Wheel;\n"
                "        attribute mass : Real = 1200.0;\n"
                "        attribute length : Real = 4.2;\n"
                "        attribute width : Real = 1.8;\n"
                "        attribute height : Real = 1.5;\n"
                "        attribute speed : Real = 100.0;\n"
                "        attribute power : Real = 80.0;\n"
                "    }\n"
                "}\n"
            )
            compact_wheels = (
                "package CarPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def Wheel { attribute radius : Real = 0.3; }\n"
                "    part def Car {\n"
                "        part wheels : Wheel[4];\n"
                "        attribute mass : Real = 1200.0;\n"
                "        attribute length : Real = 4.2;\n"
                "        attribute width : Real = 1.8;\n"
                "        attribute height : Real = 1.5;\n"
                "        attribute speed : Real = 100.0;\n"
                "        attribute power : Real = 80.0;\n"
                "    }\n"
                "}\n"
            )
            snap_w1 = build_candidate_snapshot(round_idx=1, source=expanded_wheels, extracted_ok=True, truncated=False, val_result=await pilot.validate(expanded_wheels))
            snap_w2 = build_candidate_snapshot(round_idx=2, source=compact_wheels, extracted_ok=True, truncated=False, val_result=await pilot.validate(compact_wheels))
            dec_ref = evaluate_candidate_acceptance(
                best=snap_w1,
                cand=snap_w2,
                route_info={"route": "path_c_scoped_semantic", "scope_enforced": False},
                config=cfg,
            )
            assert dec_ref["accepted"] is True
            assert "block_audit" in dec_ref
        finally:
            await pilot.aclose()

    asyncio.run(_verify())


def test_v2_d4_transport_failure_preserves_valid_state_and_shared_4_request_budget() -> None:
    async def _verify() -> None:
        pilot = PilotSubprocessValidator(TOOLING)
        val_lock = asyncio.Lock()
        try:
            ref_src = "package Ref { private import ScalarValues::*; part def Tank { attribute val : Real = 10.0; } }"
            ref_model = (await pilot.validate(ref_src)).semantic_model
            sample = {
                "sample_id": "mock_d4_err_001",
                "input": {
                    "requirement_prompt": "Define part Tank with attribute val greater than 5.0 and formal requirement."
                },
                "metadata": {"difficulty": "easy"},
                "provenance": {"relative_path": "mock/tank.sysml"},
            }
            r1_doc_only = (
                "```sysml\npackage TankPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def Tank { attribute val : Real = 10.0; }\n"
                "    requirement def ReqT { doc /* val must exceed 5.0 */ subject t : Tank; }\n"
                "}\n```"
            )
            calls = {"n": 0}

            def d4_fail_handler(_request: httpx.Request) -> httpx.Response:
                calls["n"] += 1
                if calls["n"] == 1:
                    return httpx.Response(
                        200,
                        json={
                            "id": "resp-r1",
                            "model": "qwen4-max",
                            "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": r1_doc_only}}],
                            "usage": {"prompt_tokens": 50, "completion_tokens": 60, "total_tokens": 110},
                        },
                    )
                return httpx.Response(529, text="overloaded_error")

            client = AsyncEvalLLMClient(
                base_url="https://mock.local/v1",
                api_key="dummy-key",
                max_retries=5,
                retry_backoff_seconds=0.0,
                transport=httpx.MockTransport(d4_fail_handler),
            )
            try:
                rec = await run_thesis_agent_sample(
                    sample=sample,
                    ref_model=ref_model,
                    model="qwen4-max",
                    client=client,
                    validator=pilot,
                    val_lock=val_lock,
                    config=ThesisAgentConfig(enable_semantic_polish=True),
                )
            finally:
                await client.aclose()

            # Shared 4-request budget strictly enforced across initial call + 529 retries!
            assert calls["n"] == 4
            assert rec["agent_audit"]["llm_http_attempts_total"] == 4
            assert rec["agent_audit"]["llm_decision_rounds_used"] == 2
            # Retained valid R1 MUST be preserved even though D4 transport failed!
            assert rec["valid"] is True
            assert rec["first_valid_round"] == 1
            assert rec["transport_error"] is not None
            assert rec["transport_status"] == "transport_error_after_valid"
            summary = summarize_records([rec], max_repair_rounds=3)
            assert summary["csr_at_1"] == 1.0
            assert summary["csr_at_4"] == 1.0
            assert summary["transport_error_count"] == 1

            # Shared initial state credits consumed requests into the exact 4-request budget
            init_bad = "package P { private import ScalarValues::*; part def Tank { attribute val : MissingT; } }"
            calls_shared = {"n": 0}

            def always_fail(_request: httpx.Request) -> httpx.Response:
                calls_shared["n"] += 1
                return httpx.Response(
                    200,
                    json={
                        "id": f"resp-sh-{calls_shared['n']}",
                        "model": "qwen4-max",
                        "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": f"```sysml\n{init_bad}\n```"}}],
                        "usage": {"prompt_tokens": 20, "completion_tokens": 20, "total_tokens": 40},
                    },
                )

            c_shared = AsyncEvalLLMClient(
                base_url="https://mock.local/v1",
                api_key="dummy-key",
                retry_backoff_seconds=0.0,
                transport=httpx.MockTransport(always_fail),
            )
            try:
                rec_sh = await run_thesis_agent_sample(
                    sample=sample,
                    ref_model=ref_model,
                    model="qwen4-max",
                    client=c_shared,
                    validator=pilot,
                    val_lock=val_lock,
                    config=ThesisAgentConfig(enable_semantic_polish=False),
                    initial_state={"source": init_bad, "extracted_ok": True, "truncated": False, "requests_used": 2},
                )
            finally:
                await c_shared.aclose()

            # 2 pre-consumed + 2 remaining = exactly 4 total outbound requests!
            assert calls_shared["n"] == 2
            assert rec_sh["agent_audit"]["llm_http_attempts_total"] == 4
            assert rec_sh["agent_audit"]["initial_state_sha256"] is not None
        finally:
            await pilot.aclose()

    asyncio.run(_verify())


def test_v2_gate_counterexamples_ambiguous_scope_and_injected_unrequested_sibling() -> None:
    from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult

    from research.thesis_agent.patch_engine import (
        apply_block_patch_plan,
        build_authorization_plan,
        verify_protected_utf8_bytes,
    )

    async def _verify() -> None:
        pilot = PilotSubprocessValidator(TOOLING)
        val_lock = asyncio.Lock()
        cfg = ThesisAgentConfig(enable_semantic_polish=False)
        try:
            # Counterexample 1: Unreliable/unscoped diagnostic -> fallback_ambiguous_scope MUST retain previous state
            base_src = (
                "package AmbPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def Healthy { attribute ok : Real = 1.0; }\n"
                "    part def Broken { attribute bad : MissingType; }\n"
                "}\n"
            )
            real_res = await pilot.validate(base_src)
            # Inject an unscoped diagnostic (offset=None) alongside real diagnostic to trigger fallback_ambiguous_scope
            amb_res = SysMLValidationResult(
                valid=False,
                diagnostics=(
                    *real_res.diagnostics,
                    SysMLDiagnostic(
                        severity="error",
                        kind="semantic",
                        message="Unscoped package-level error without reliable offset.",
                        line=1,
                        column=1,
                        offset=None,
                        length=None,
                    ),
                ),
                semantic_model=real_res.semantic_model,
                partial_model=real_res.partial_model,
                source_sha256=real_res.source_sha256,
            )
            route_amb = compute_repair_route_and_scope(
                source=base_src,
                extracted_ok=True,
                truncated=False,
                val_result=amb_res,
                config=cfg,
            )
            assert route_amb["plan_status"] == "fallback_ambiguous_scope"
            assert route_amb["scope_enforced"] is False

            # Candidate fixes Broken AND mutates Healthy -> Pilot compiles valid, yet MUST be rejected!
            mutated_valid = base_src.replace("ok : Real = 1.0;", "ok : Real = 777.0;").replace(
                "attribute bad : MissingType;", "attribute bad : Real = 2.0;"
            )
            assert (await pilot.validate(mutated_valid)).valid is True
            _, amb_patch_meta = apply_block_patch_plan(
                original_source=base_src,
                raw_content=f"```sysml\n{mutated_valid}\n```",
                plan=route_amb["authorization_plan"],
                truncated=False,
                patch_protocol="whole_file",
            )
            assert amb_patch_meta["ok"] is False
            assert amb_patch_meta["reason"] == "ambiguous_authorization_scope"

            snap_base = build_candidate_snapshot(round_idx=1, source=base_src, extracted_ok=True, truncated=False, val_result=amb_res)
            snap_mut = build_candidate_snapshot(
                round_idx=2, source=mutated_valid, extracted_ok=True, truncated=False, val_result=await pilot.validate(mutated_valid)
            )
            dec_amb = evaluate_candidate_acceptance(best=snap_base, cand=snap_mut, route_info=route_amb, config=cfg)
            assert dec_amb["accepted"] is False
            assert dec_amb["reason"] == "ambiguous_authorization_scope"

            # Also verify runtime retains previous state on duplicate-block ambiguous scope without burning LLM calls
            dup_src = (
                "package DupPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def Healthy { attribute ok : Real = 1.0; }\n"
                "    part def Dup { attribute bad : MissingType; }\n"
                "    part def Dup { attribute other : Real = 2.0; }\n"
                "}\n"
            )
            calls = {"n": 0}

            def _should_not_be_called(_request: httpx.Request) -> httpx.Response:
                calls["n"] += 1
                return httpx.Response(
                    200,
                    json={
                        "id": "r-dup",
                        "model": "qwen4-max",
                        "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": f"```sysml\n{mutated_valid}\n```"}}],
                        "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
                    },
                )

            c_dup = AsyncEvalLLMClient(
                base_url="https://mock.local/v1",
                api_key="dummy-key",
                retry_backoff_seconds=0.0,
                transport=httpx.MockTransport(_should_not_be_called),
            )
            try:
                rec_dup = await run_thesis_agent_sample(
                    sample={
                        "sample_id": "mock_amb_001",
                        "input": {"requirement_prompt": "Define Healthy and Dup."},
                        "metadata": {"difficulty": "easy"},
                        "provenance": {"relative_path": "mock/dup.sysml"},
                    },
                    ref_model=(await pilot.validate(mutated_valid)).semantic_model,
                    model="qwen4-max",
                    client=c_dup,
                    validator=pilot,
                    val_lock=val_lock,
                    config=cfg,
                    initial_state={"source": dup_src, "extracted_ok": True, "truncated": False, "requests_used": 1},
                )
            finally:
                await c_dup.aclose()
            assert calls["n"] == 0
            assert rec_dup["valid"] is False
            assert rec_dup["agent_audit"]["stop_reason"] == "ambiguous_authorization_scope_retained"
            assert rec_dup["rounds"][-1]["source"] == dup_src

            # Counterexample 2: Authorized Path C whole-file candidate fixes Broken AND injects `part def Unrequested`!
            plan_explicit = build_authorization_plan(source=base_src, val_result=real_res, config=cfg)
            assert plan_explicit["plan_status"] == "scoped_patch_ready"
            injected_sibling = base_src.replace(
                "part def Broken { attribute bad : MissingType; }",
                "part def Broken { attribute bad : Real = 2.0; }\n    part def Unrequested { attribute sneak : Real = 9.0; }",
            )
            assert (await pilot.validate(injected_sibling)).valid is True

            # Strict UTF-8 check also rejects missing EOF newline with zero silent relaxation
            assert verify_protected_utf8_bytes(base_src, injected_sibling.rstrip("\n"), plan_explicit) is False

            _, inj_meta = apply_block_patch_plan(
                original_source=base_src,
                raw_content=f"```sysml\n{injected_sibling}\n```",
                plan=plan_explicit,
                truncated=False,
                patch_protocol="whole_file",
            )
            assert inj_meta["ok"] is False
            assert inj_meta["protected_bytes_verified"] is False
            assert inj_meta["reason"] == "unauthorized_sibling_declaration"

            # Direct evaluate_candidate_acceptance also rejects the injected sibling!
            route_exp = compute_repair_route_and_scope(
                source=base_src, extracted_ok=True, truncated=False, val_result=real_res, config=cfg
            )
            snap_exp = build_candidate_snapshot(round_idx=1, source=base_src, extracted_ok=True, truncated=False, val_result=real_res)
            snap_inj = build_candidate_snapshot(
                round_idx=2, source=injected_sibling, extracted_ok=True, truncated=False, val_result=await pilot.validate(injected_sibling)
            )
            dec_inj = evaluate_candidate_acceptance(best=snap_exp, cand=snap_inj, route_info=route_exp, config=cfg)
            assert dec_inj["accepted"] is False
            assert dec_inj["reason"] == "unauthorized_sibling_declaration"

            # Also test Counterexample 2 under `scoped_compatible_only` (parent writable with locked child + injected sibling)
            src_parent = (
                "package Plant {\n"
                "    private import ScalarValues::*;\n"
                "    part def Sibling1 { attribute s1 : Real = 1.0; }\n"
                "    part def Sibling2 { attribute s2 : Real = 2.0; }\n"
                "    part def OuterBroken {\n"
                "        attribute brokenAttr : MissingType;\n"
                "        part def LockedChild { attribute c : Real = 3.0; }\n"
                "    }\n"
                "}\n"
            )
            res_p = await pilot.validate(src_parent)
            plan_p = build_authorization_plan(source=src_parent, val_result=res_p, config=cfg)
            assert plan_p["plan_status"] == "scoped_compatible_only"
            inj_parent = src_parent.replace(
                "attribute brokenAttr : MissingType;", "attribute brokenAttr : Real = 1.0;"
            ).replace(
                "    part def OuterBroken {",
                "    part def Unrequested { attribute sneak : Real = 9.0; }\n    part def OuterBroken {",
            )
            assert (await pilot.validate(inj_parent)).valid is True
            _, inj_p_meta = apply_block_patch_plan(
                original_source=src_parent,
                raw_content=f"```sysml\n{inj_parent}\n```",
                plan=plan_p,
                truncated=False,
                patch_protocol="whole_file",
            )
            assert inj_p_meta["ok"] is False
            assert inj_p_meta["reason"] == "unauthorized_sibling_declaration"

            # Verify extended OMG SysML v2 block kinds (connection def, metadata def, enum def, calc def) are scoped cleanly
            ext_blocks_src = (
                "package ExtPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def Healthy { attribute ok : Real = 1.0; }\n"
                "    enum def Priority { enum low; enum high; }\n"
                "    metadata def TagMeta { attribute label : MissingMetaType; }\n"
                "    connection def LinkDef { end a : Healthy; end b : Healthy; }\n"
                "    calc def AddOne { in x : Real; return y : Real = x + 1.0; }\n"
                "}\n"
            )
            res_ext = await pilot.validate(ext_blocks_src)
            plan_ext = build_authorization_plan(source=ext_blocks_src, val_result=res_ext, config=cfg)
            assert plan_ext["plan_status"] == "scoped_patch_ready"
            assert "ExtPkg::TagMeta" in plan_ext["target_spans"]
            assert "ExtPkg::LinkDef" in plan_ext["locked_blocks"]
            assert "ExtPkg::Priority" in plan_ext["locked_blocks"]
            assert "ExtPkg::AddOne" in plan_ext["locked_blocks"]
        finally:
            await pilot.aclose()

    asyncio.run(_verify())


def test_v2_package_import_scoping_and_additions() -> None:
    from research.thesis_agent.patch_engine import (
        apply_block_patch_plan,
        build_authorization_plan,
    )
    from research.thesis_agent.prompts import build_path_c_scoped_messages

    async def _verify() -> None:
        pilot = PilotSubprocessValidator(TOOLING)
        cfg = ThesisAgentConfig(enable_semantic_polish=False)
        try:
            # 1. GLM/030 pattern: broken package-level import statement is scoped as Pkg::__import_L<line>
            bad_import_src = (
                "package ImportFixPkg {\n"
                "    private import ScalarValues::*;\n"
                "    private import NonExistentMetadataLib::*;\n"
                "    part def HealthyA { attribute x : Real = 1.0; }\n"
                "    part def HealthyB { attribute y : Real = 2.0; }\n"
                "}\n"
            )
            res_bad = await pilot.validate(bad_import_src)
            assert not res_bad.valid
            plan_bad = build_authorization_plan(source=bad_import_src, val_result=res_bad, config=cfg)
            assert plan_bad["plan_status"] == "scoped_patch_ready"
            assert "ImportFixPkg::__import_L3" in plan_bad["target_spans"]
            assert "ImportFixPkg::HealthyA" in plan_bad["locked_blocks"]
            assert "ImportFixPkg::HealthyB" in plan_bad["locked_blocks"]

            # Removing the broken import via explicit block patch compiles valid & verifies protected bytes
            patch_del = "<<<BLOCK ImportFixPkg::__import_L3>>>\n\n<<<END>>>"
            patched_src, meta_del = apply_block_patch_plan(
                original_source=bad_import_src,
                raw_content=patch_del,
                plan=plan_bad,
                truncated=False,
                patch_protocol="block_patch",
            )
            assert meta_del["ok"] is True
            assert meta_del["protected_bytes_verified"] is True
            assert (await pilot.validate(patched_src)).valid is True

            # Smuggling a non-import declaration into the import slot MUST be rejected!
            smuggle_patch = (
                "<<<BLOCK ImportFixPkg::__import_L3>>>\n"
                "part def Sneaky { attribute z : Real = 9.0; }\n"
                "<<<END>>>"
            )
            _, meta_smug = apply_block_patch_plan(
                original_source=bad_import_src,
                raw_content=smuggle_patch,
                plan=plan_bad,
                truncated=False,
                patch_protocol="block_patch",
            )
            assert meta_smug["ok"] is False
            assert meta_smug["reason"] == "unauthorized_import_patch"

            # Whole-file smuggling into import gap MUST also be rejected!
            smuggle_full = bad_import_src.replace(
                "private import NonExistentMetadataLib::*;",
                "part def Sneaky { attribute z : Real = 9.0; }",
            )
            _, meta_smug_full = apply_block_patch_plan(
                original_source=bad_import_src,
                raw_content=f"```sysml\n{smuggle_full}\n```",
                plan=plan_bad,
                truncated=False,
                patch_protocol="whole_file",
            )
            assert meta_smug_full["ok"] is False
            assert meta_smug_full["reason"] == "unauthorized_import_patch"

            # 2. DeepSeek/030 pattern: <<<IMPORTS PkgName>>> advertised in prompt & repairs cross-package import
            cross_pkg_src = (
                "package LibPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def SharedUnit { attribute v : Real = 1.0; }\n"
                "}\n"
                "package UserPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def Healthy { attribute ok : Real = 2.0; }\n"
                "    part def Consumer { part u : SharedUnit; }\n"
                "}\n"
            )
            res_cp = await pilot.validate(cross_pkg_src)
            assert not res_cp.valid
            route_cp = compute_repair_route_and_scope(
                source=cross_pkg_src, extracted_ok=True, truncated=False, val_result=res_cp, config=cfg
            )
            msgs = build_path_c_scoped_messages(
                requirement_prompt="Model LibPkg and UserPkg.",
                current_source=cross_pkg_src,
                route_info=route_cp,
                patch_protocol="block_patch",
            )
            assert "<<<IMPORTS PackageName>>>" in msgs[0]["content"]
            assert "UserPkg" in msgs[1]["content"]

            import_add_patch = "<<<IMPORTS UserPkg>>>\nprivate import LibPkg::*;\n<<<END>>>"
            fixed_cp, meta_cp = apply_block_patch_plan(
                original_source=cross_pkg_src,
                raw_content=import_add_patch,
                plan=route_cp["authorization_plan"],
                truncated=False,
                patch_protocol="block_patch",
            )
            assert meta_cp["ok"] is True
            assert meta_cp["protected_bytes_verified"] is True
            assert (await pilot.validate(fixed_cp)).valid is True
        finally:
            await pilot.aclose()

    asyncio.run(_verify())


def test_v2_m6_evidence_grounded_obligations_connection_flow_and_state_transition() -> None:
    from research.thesis_agent.static_auditor import audit_model_obligations

    async def _verify() -> None:
        pilot = PilotSubprocessValidator(TOOLING)
        try:
            # 1. Explicit connection/flow: endpoints located, edge absent -> missing;
            #    bare unconnected port MUST stay in inspection_notes (NEVER missing!)
            flow_prompt = (
                "Define a torque transfer architecture where an explicit torque flow transfers rotational torque "
                "from axle to wheelHub. Also expose an external telemetry port on axle."
            )
            missing_flow_src = (
                "package AxlePkg {\n"
                "    item def Torque;\n"
                "    port def TorqueOutPort { out item t : Torque; }\n"
                "    port def TorqueInPort { in item t : Torque; }\n"
                "    port def TelemetryPort { out item t : Torque; }\n"
                "    part def Axle {\n"
                "        port mountPort : TorqueOutPort;\n"
                "        port telemetryPort : TelemetryPort;\n"
                "    }\n"
                "    part def WheelHub { port hubPort : TorqueInPort; }\n"
                "    part def Assembly {\n"
                "        part axle : Axle;\n"
                "        part wheelHub : WheelHub;\n"
                "    }\n"
                "}\n"
            )
            res_mf = await pilot.validate(missing_flow_src)
            assert res_mf.valid and res_mf.semantic_model is not None
            rep_mf = audit_model_obligations(
                requirement_prompt=flow_prompt,
                source=missing_flow_src,
                semantic_model=res_mf.semantic_model,
            )
            flow_obs = [ob for ob in rep_mf["obligations"] if ob["code"] == "explicit_connection_or_flow"]
            assert len(flow_obs) == 1
            assert flow_obs[0]["status"] == "missing"
            assert flow_obs[0]["confidence"] == "high"
            # Unconnected ports MUST NOT appear as missing findings!
            assert all(f["code"] != "unconnected_port_inspection_note" for f in rep_mf["findings"])
            assert any(n["code"] == "unconnected_port_inspection_note" and n["status"] == "unverifiable" for n in rep_mf["inspection_notes"])

            # Bare structural `connect` WITHOUT a flow MUST NOT satisfy an explicit torque transfer/flow obligation!
            bare_connect_src = missing_flow_src.replace(
                "        part wheelHub : WheelHub;\n    }",
                "        part wheelHub : WheelHub;\n        connection axleToHub connect axle.mountPort to wheelHub.hubPort;\n    }",
            )
            res_bc = await pilot.validate(bare_connect_src)
            assert res_bc.valid and res_bc.semantic_model is not None
            rep_bc = audit_model_obligations(
                requirement_prompt=flow_prompt,
                source=bare_connect_src,
                semantic_model=res_bc.semantic_model,
            )
            bc_obs = [ob for ob in rep_bc["obligations"] if ob["code"] == "explicit_connection_or_flow"]
            assert len(bc_obs) == 1
            assert bc_obs[0]["status"] == "missing"

            # Legitimate equivalent encoding: InterfaceDefinition owning an internal FlowUsage + InterfaceUsage -> covered!
            equiv_iface_src = missing_flow_src.replace(
                "    part def Assembly {",
                "    interface def MountingInterface {\n"
                "        end axlePort : TorqueOutPort;\n"
                "        end hubPort : TorqueInPort;\n"
                "        flow of Torque from axlePort.t to hubPort.t;\n"
                "    }\n"
                "    part def Assembly {",
            ).replace(
                "        part wheelHub : WheelHub;\n    }",
                "        part wheelHub : WheelHub;\n"
                "        interface mount : MountingInterface connect axle.mountPort to wheelHub.hubPort;\n    }",
            )
            res_eq = await pilot.validate(equiv_iface_src)
            assert res_eq.valid and res_eq.semantic_model is not None
            rep_eq = audit_model_obligations(
                requirement_prompt=flow_prompt,
                source=equiv_iface_src,
                semantic_model=res_eq.semantic_model,
            )
            eq_obs = [ob for ob in rep_eq["obligations"] if ob["code"] == "explicit_connection_or_flow"]
            assert len(eq_obs) == 1
            assert eq_obs[0]["status"] == "covered"
            assert eq_obs[0]["witness"] is not None

            # Adding the Pilot FlowUsage turns the exact same obligation_id from missing -> covered!
            covered_flow_src = missing_flow_src.replace(
                "        part wheelHub : WheelHub;\n    }",
                "        part wheelHub : WheelHub;\n        flow of Torque from axle.mountPort.t to wheelHub.hubPort.t;\n    }",
            )
            res_cf = await pilot.validate(covered_flow_src)
            assert res_cf.valid and res_cf.semantic_model is not None
            rep_cf = audit_model_obligations(
                requirement_prompt=flow_prompt,
                source=covered_flow_src,
                semantic_model=res_cf.semantic_model,
            )
            flow_obs_after = [ob for ob in rep_cf["obligations"] if ob["code"] == "explicit_connection_or_flow"]
            assert len(flow_obs_after) == 1
            assert flow_obs_after[0]["obligation_id"] == flow_obs[0]["obligation_id"]
            assert flow_obs_after[0]["status"] == "covered"
            assert flow_obs_after[0]["witness"] is not None
            assert flow_obs_after[0]["witness"]["relation_kind"] == "FlowUsage"

            # Unlocated endpoint -> unverifiable (NEVER missing!)
            unloc_prompt = "An explicit flow transfers cooling fluid from pump to nonexistentRadiator."
            rep_unloc = audit_model_obligations(
                requirement_prompt=unloc_prompt,
                source=missing_flow_src,
                semantic_model=res_mf.semantic_model,
            )
            unloc_obs = [ob for ob in rep_unloc["obligations"] if ob["code"] == "explicit_connection_or_flow"]
            assert len(unloc_obs) == 1
            assert unloc_obs[0]["status"] == "unverifiable"
            assert rep_unloc["findings"] == []

            # 2. Explicit state transition: having OTHER transitions does NOT satisfy missing `paused -> stopped`!
            state_prompt = (
                "The controller transitions from ready to running on startSig. "
                "It transitions from running to paused on pauseSig. "
                "It transitions from paused to stopped on stopSig."
            )
            missing_trans_src = (
                "package CtrlPkg {\n"
                "    attribute def StartSig;\n"
                "    attribute def PauseSig;\n"
                "    attribute def StopSig;\n"
                "    state def ControllerSM {\n"
                "        entry; then ready;\n"
                "        state ready;\n"
                "        state running;\n"
                "        state paused;\n"
                "        state stopped;\n"
                "        transition t1 first ready accept startSig : StartSig then running;\n"
                "        transition t2 first running accept pauseSig : PauseSig then paused;\n"
                "    }\n"
                "}\n"
            )
            res_mt = await pilot.validate(missing_trans_src)
            assert res_mt.valid and res_mt.semantic_model is not None
            rep_mt = audit_model_obligations(
                requirement_prompt=state_prompt,
                source=missing_trans_src,
                semantic_model=res_mt.semantic_model,
            )
            trans_obs = [ob for ob in rep_mt["obligations"] if ob["code"] == "explicit_state_transition"]
            by_target = {ob["obligation_id"]: ob for ob in trans_obs}
            assert len(trans_obs) == 3
            covered_ids = [oid for oid, ob in by_target.items() if ob["status"] == "covered"]
            missing_ids = [oid for oid, ob in by_target.items() if ob["status"] == "missing"]
            assert len(covered_ids) == 2
            assert len(missing_ids) == 1
            assert "paused::stopped" in missing_ids[0]
        finally:
            await pilot.aclose()

    asyncio.run(_verify())


def test_v2_s2_strict_obligation_acceptance_rejects_unverifiable_and_regression() -> None:
    from research.thesis_agent.static_auditor import audit_model_obligations

    async def _verify() -> None:
        pilot = PilotSubprocessValidator(TOOLING)
        cfg = ThesisAgentConfig(enable_semantic_polish=True)
        try:
            state_prompt = (
                "The controller transitions from ready to running on startSig. "
                "It transitions from running to paused on pauseSig. "
                "It transitions from paused to stopped on stopSig."
            )
            base_src = (
                "package CtrlPkg {\n"
                "    attribute def StartSig;\n"
                "    attribute def PauseSig;\n"
                "    attribute def StopSig;\n"
                "    state def ControllerSM {\n"
                "        entry; then ready;\n"
                "        state ready;\n"
                "        state running;\n"
                "        state paused;\n"
                "        state stopped;\n"
                "        transition t1 first ready accept startSig : StartSig then running;\n"
                "        transition t2 first running accept pauseSig : PauseSig then paused;\n"
                "    }\n"
                "}\n"
            )

            async def _snap(round_idx: int, src: str) -> object:
                vr = await pilot.validate(src)
                assert vr.valid
                rep = audit_model_obligations(
                    requirement_prompt=state_prompt, source=src, semantic_model=vr.semantic_model
                )
                return build_candidate_snapshot(
                    round_idx=round_idx,
                    source=src,
                    extracted_ok=True,
                    truncated=False,
                    val_result=vr,
                    audit_findings=rep["findings"],
                    obligations=rep["obligations"],
                    inspection_notes=rep["inspection_notes"],
                )

            snap_best = await _snap(1, base_src)
            targeted = snap_best.missing_obligation_ids
            assert len(targeted) == 1
            route_d = {"route": "path_d_semantic_polish", "targeted_obligation_ids": targeted}

            # Case A: Cheat by renaming `stopped` -> `halted` so `paused -> stopped` turns `missing -> unverifiable`!
            # MUST be REJECTED (`missing -> unverifiable` is NOT improvement!)
            cheat_src = base_src.replace("state stopped;", "state halted;")
            snap_cheat = await _snap(2, cheat_src)
            dec_cheat = evaluate_candidate_acceptance(best=snap_best, cand=snap_cheat, route_info=route_d, config=cfg)
            assert dec_cheat["accepted"] is False
            assert dec_cheat["reason"] == "semantic_polish_no_verified_coverage_gain"
            assert dec_cheat["details"]["turned_unverifiable_obligations"] == targeted

            # Case B: Add `paused -> stopped` BUT drop previously covered `ready -> running`!
            # MUST be REJECTED (zero regression on covered obligations!)
            reg_src = base_src.replace(
                "        transition t1 first ready accept startSig : StartSig then running;\n",
                "",
            ).replace(
                "        transition t2 first running accept pauseSig : PauseSig then paused;\n",
                "        transition t2 first running accept pauseSig : PauseSig then paused;\n"
                "        transition t3 first paused accept stopSig : StopSig then stopped;\n",
            )
            snap_reg = await _snap(2, reg_src)
            dec_reg = evaluate_candidate_acceptance(best=snap_best, cand=snap_reg, route_info=route_d, config=cfg)
            assert dec_reg["accepted"] is False
            assert dec_reg["reason"] == "semantic_polish_regressed_covered_obligation"
            assert any("ready::running" in oid for oid in dec_reg["details"]["regressed_covered_obligations"])

            # Case C: Genuine completion adds `paused -> stopped` while preserving all previously covered obligations!
            good_src = base_src.replace(
                "        transition t2 first running accept pauseSig : PauseSig then paused;\n",
                "        transition t2 first running accept pauseSig : PauseSig then paused;\n"
                "        transition t3 first paused accept stopSig : StopSig then stopped;\n",
            )
            snap_good = await _snap(2, good_src)
            dec_good = evaluate_candidate_acceptance(best=snap_best, cand=snap_good, route_info=route_d, config=cfg)
            assert dec_good["accepted"] is True
            assert dec_good["reason"] == "semantic_polish_verified_coverage_gain"
            assert dec_good["details"]["newly_covered_obligations"] == targeted
        finally:
            await pilot.aclose()

    asyncio.run(_verify())


def test_m6_v2_domain_agnostic_metamodel_rules_and_s2_transitions() -> None:
    from research.thesis_agent.static_auditor import audit_model_obligations

    async def _verify() -> None:
        pilot = PilotSubprocessValidator(TOOLING)
        cfg = ThesisAgentConfig(enable_semantic_polish=True)
        try:
            async def _check_pair(prompt: str, bad_src: str, good_src: str, expected_code: str) -> None:
                vr_bad = await pilot.validate(bad_src)
                assert vr_bad.valid, f"bad_src must compile valid: {vr_bad.diagnostics}"
                rep_bad = audit_model_obligations(
                    requirement_prompt=prompt, source=bad_src, semantic_model=vr_bad.semantic_model
                )
                bad_codes = [f["code"] for f in rep_bad["findings"]]
                assert expected_code in bad_codes, f"Expected {expected_code} in {bad_codes}"

                vr_good = await pilot.validate(good_src)
                assert vr_good.valid, f"good_src must compile valid: {vr_good.diagnostics}"
                rep_good = audit_model_obligations(
                    requirement_prompt=prompt, source=good_src, semantic_model=vr_good.semantic_model
                )
                good_codes = [f["code"] for f in rep_good["findings"]]
                assert expected_code not in good_codes, f"Expected {expected_code} cleared, got {good_codes}"

                snap_bad = build_candidate_snapshot(
                    round_idx=1,
                    source=bad_src,
                    extracted_ok=True,
                    truncated=False,
                    val_result=vr_bad,
                    audit_findings=rep_bad["findings"],
                    obligations=rep_bad["obligations"],
                    inspection_notes=rep_bad["inspection_notes"],
                )
                snap_good = build_candidate_snapshot(
                    round_idx=2,
                    source=good_src,
                    extracted_ok=True,
                    truncated=False,
                    val_result=vr_good,
                    audit_findings=rep_good["findings"],
                    obligations=rep_good["obligations"],
                    inspection_notes=rep_good["inspection_notes"],
                )
                dec = evaluate_candidate_acceptance(
                    best=snap_bad,
                    cand=snap_good,
                    route_info={
                        "route": "path_d_semantic_polish",
                        "targeted_obligation_ids": snap_bad.missing_obligation_ids,
                    },
                    config=cfg,
                )
                assert dec["accepted"] is True, f"S2 rejected genuine fix for {expected_code}: {dec}"
                assert dec["reason"] == "semantic_polish_verified_coverage_gain"

            # 1a. Missing TerminateActionUsage (commented-out stub -> real terminate)
            await _check_pair(
                prompt="A shutdown operation forcibly terminates the processor component.",
                bad_src=(
                    "package TermStubPkg {\n"
                    "    part def Node;\n"
                    "    action def Shutdown { in target : Node; /* terminate target; */ }\n"
                    "}\n"
                ),
                good_src=(
                    "package TermStubPkg {\n"
                    "    part def Node;\n"
                    "    action def Shutdown { in target : Node; terminate target; }\n"
                    "}\n"
                ),
                expected_code="missing_terminate_action",
            )

            # 1b. Bare terminate trapped in helper action def -> terminate directly in enclosing activity
            await _check_pair(
                prompt="Both branches transition to a stop step configured to terminate the enclosing activity.",
                bad_src=(
                    "package TermScopePkg {\n"
                    "    action def Work;\n"
                    "    action def Wait;\n"
                    "    action def HelperStop { terminate; }\n"
                    "    action def Enclosing {\n"
                    "        fork f;\n"
                    "        action w : Work;\n"
                    "        action t : Wait;\n"
                    "        action stop : HelperStop;\n"
                    "        first start then f;\n"
                    "        first f then w;\n"
                    "        first f then t;\n"
                    "        first w then stop;\n"
                    "        first t then stop;\n"
                    "    }\n"
                    "}\n"
                ),
                good_src=(
                    "package TermScopePkg {\n"
                    "    action def Work;\n"
                    "    action def Wait;\n"
                    "    action def Enclosing {\n"
                    "        fork f;\n"
                    "        action w : Work;\n"
                    "        action t : Wait;\n"
                    "        action stop terminate;\n"
                    "        first start then f;\n"
                    "        first f then w;\n"
                    "        first f then t;\n"
                    "        first w then stop;\n"
                    "        first t then stop;\n"
                    "    }\n"
                    "}\n"
                ),
                expected_code="terminate_wrong_enclosing_scope",
            )

            # 2a. Temporal snapshot/timeslice degraded to plain occurrence
            await _check_pair(
                prompt="Occurrence def Life includes snapshot s1 and timeslice t1.",
                bad_src=(
                    "package TempPkg {\n"
                    "    occurrence def Life {\n"
                    "        occurrence s1;\n"
                    "        occurrence t1;\n"
                    "    }\n"
                    "}\n"
                ),
                good_src=(
                    "package TempPkg {\n"
                    "    occurrence def Life {\n"
                    "        snapshot s1;\n"
                    "        timeslice t1;\n"
                    "    }\n"
                    "}\n"
                ),
                expected_code="temporal_portion_degraded_to_occurrence",
            )

            # 2b. Event occurrence degraded to plain occurrence
            await _check_pair(
                prompt="Define a failure event occurrence faultEv inside part Sensor.",
                bad_src=(
                    "package EvPkg {\n"
                    "    occurrence def Fault;\n"
                    "    part def Sensor { occurrence faultEv : Fault; }\n"
                    "}\n"
                ),
                good_src=(
                    "package EvPkg {\n"
                    "    occurrence def Fault;\n"
                    "    part def Sensor { event occurrence faultEv : Fault; }\n"
                    "}\n"
                ),
                expected_code="event_occurrence_degraded_to_occurrence",
            )

            # 3. Unasserted part constraint (mixed with assert constraint) + negative test for spec 'unasserted'
            await _check_pair(
                prompt="Component Clock sets its local clock currentTime equal to startTime plus dt.",
                bad_src=(
                    "package ClkPkg {\n"
                    "    private import ScalarValues::*;\n"
                    "    part def Clock {\n"
                    "        attribute startTime : Real;\n"
                    "        attribute dt : Real;\n"
                    "        attribute currentTime : Real;\n"
                    "        constraint clockEq { currentTime == startTime + dt }\n"
                    "        assert constraint dtNonNeg { dt >= 0.0 }\n"
                    "    }\n"
                    "}\n"
                ),
                good_src=(
                    "package ClkPkg {\n"
                    "    private import ScalarValues::*;\n"
                    "    part def Clock {\n"
                    "        attribute startTime : Real;\n"
                    "        attribute dt : Real;\n"
                    "        attribute currentTime : Real;\n"
                    "        assert constraint clockEq { currentTime == startTime + dt }\n"
                    "        assert constraint dtNonNeg { dt >= 0.0 }\n"
                    "    }\n"
                    "}\n"
                ),
                expected_code="unasserted_part_constraint",
            )
            # Negative control: spec explicitly asks for unasserted constraint -> 0 triggers!
            unasserted_spec_src = (
                "package UnassPkg {\n"
                "    private import ScalarValues::*;\n"
                "    part def Box { attribute x : Real; constraint c { x > 0.0 } assert constraint a { x < 10.0 } }\n"
                "}\n"
            )
            vr_un = await pilot.validate(unasserted_spec_src)
            assert vr_un.valid
            rep_un = audit_model_obligations(
                requirement_prompt="Model Box with an unasserted constraint c and asserted constraint a.",
                source=unasserted_spec_src,
                semantic_model=vr_un.semantic_model,
            )
            assert not rep_un["findings"]

            # 4. Requirement group `ref requirement` -> `require`
            await _check_pair(
                prompt="Define top-level requirement group TopSpec that mandates ReqA and ReqB by reference.",
                bad_src=(
                    "package ReqGrpPkg {\n"
                    "    requirement ReqA;\n"
                    "    requirement ReqB;\n"
                    "    requirement TopSpec {\n"
                    "        ref requirement a :> ReqA;\n"
                    "        ref requirement b :> ReqB;\n"
                    "    }\n"
                    "}\n"
                ),
                good_src=(
                    "package ReqGrpPkg {\n"
                    "    requirement ReqA;\n"
                    "    requirement ReqB;\n"
                    "    requirement TopSpec {\n"
                    "        require ReqA;\n"
                    "        require ReqB;\n"
                    "    }\n"
                    "}\n"
                ),
                expected_code="requirement_group_missing_require",
            )

            # 5. Unattached package-level @Metadata without `about` -> nested metadata
            await _check_pair(
                prompt="Establish a link annotated with tag metadata specifying flag as true.",
                bad_src=(
                    "package MetaPkg {\n"
                    "    private import ScalarValues::*;\n"
                    "    metadata def TagMeta { attribute flag : Boolean; }\n"
                    "    part a;\n"
                    "    part b;\n"
                    "    @TagMeta { flag = true; }\n"
                    "    connection ab connect a to b;\n"
                    "}\n"
                ),
                good_src=(
                    "package MetaPkg {\n"
                    "    private import ScalarValues::*;\n"
                    "    metadata def TagMeta { attribute flag : Boolean; }\n"
                    "    part a;\n"
                    "    part b;\n"
                    "    connection ab connect a to b {\n"
                    "        @TagMeta { flag = true; }\n"
                    "    }\n"
                    "}\n"
                ),
                expected_code="unattached_package_metadata",
            )
        finally:
            await pilot.aclose()

    asyncio.run(_verify())


