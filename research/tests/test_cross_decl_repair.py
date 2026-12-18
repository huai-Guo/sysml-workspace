"""End-to-end Pilot 0.63.1 tests for Stage 2 cross-declaration repair & rollback."""

from __future__ import annotations

import asyncio
from dataclasses import replace

from research.analysis.c2_preflight_audit import ScriptedMockLLMClient
from research.tests.test_fidelity import check_with_pilot
from research.thesis_agent.agent import run_thesis_agent_sample
from research.thesis_agent.config import ThesisAgentConfig


def test_c2_config_serialization_unchanged():
    c2 = ThesisAgentConfig.from_ablation("controlled_v2_unclustered")
    d = c2.to_dict()
    assert "enable_binding_repair" not in d
    assert "enable_cross_decl_repair" not in d
    assert "enable_semantic_conflict_rollback" not in d

    cd = ThesisAgentConfig.from_ablation("cross_decl_v1")
    assert cd.enable_binding_repair and cd.enable_cross_decl_repair
    assert not cd.enable_semantic_conflict_rollback

    cds = ThesisAgentConfig.from_ablation("cross_decl_v1_semantic")
    assert cds.enable_semantic_conflict_rollback


def test_cross_decl_deterministic_cascade_and_passing_noop():
    async def verify(compile_source, pilot):
        # 1. Batched sibling imports (2 symbols in same sibling pkg) solved in 1 probe
        batched_src = """package SharedTypes {
          part def Wheel;
          part def Axle;
        }
        package VehiclePkg {
          part def Chassis {
            part w : Wheel;
            part a : Axle;
          }
        }"""
        cfg = replace(
            ThesisAgentConfig.from_ablation("cross_decl_v1"),
            enable_semantic_polish=False,
        )
        rec = await run_thesis_agent_sample(
            sample={
                "sample_id": "mock_batch",
                "input": {"requirement_prompt": "Define VehiclePkg."},
            },
            ref_model=None,
            model="offline",
            client=None,
            validator=pilot,
            val_lock=asyncio.Lock(),
            initial_state={"source": batched_src, "requests_used": cfg.max_llm_calls},
            config=cfg,
        )
        assert rec["valid"]
        ops = rec["agent_audit"]["round_audits"][0]["pre_repair_ops"]
        assert any(
            o.get("operation") == "cross_decl_reference_unblock"
            and o.get("accepted")
            and o["detail"]["operation"] == "batched_package_imports"
            for o in ops
        )

        # 2. Already-valid draft is strictly untouched (0 extra probes)
        valid_src = rec["rounds"][-1]["source"]
        rec_valid = await run_thesis_agent_sample(
            sample={
                "sample_id": "mock_valid",
                "input": {"requirement_prompt": "Define VehiclePkg."},
            },
            ref_model=None,
            model="offline",
            client=None,
            validator=pilot,
            val_lock=asyncio.Lock(),
            initial_state={"source": valid_src, "requests_used": cfg.max_llm_calls},
            config=cfg,
        )
        assert rec_valid["valid"]
        assert rec_valid["rounds"][-1]["source"] == valid_src
        assert rec_valid["agent_audit"]["pilot_calls_used"] == 1

    check_with_pilot(verify)


def test_cross_decl_llm_guidance_and_decision_taxonomy():
    async def verify(compile_source, pilot):
        # Multi-solution reference error: perform ActionDefinition instead of ActionUsage
        start_src = """package PerfLab {
          action def DoWork;
          part def Unrelated {
            part pin;
          }
          part def Worker {
            perform DoWork;
          }
        }"""
        bad_protected_reply = start_src.replace(
            "part pin;", "part alteredPin;"
        ).replace("perform DoWork;", "action work : DoWork;\n            perform work;")
        good_reply = start_src.replace(
            "perform DoWork;", "action work : DoWork;\n            perform work;"
        )
        # Whole-file protocol so we test protected_block_violated rollback then acceptance
        cfg = replace(
            ThesisAgentConfig.from_ablation("cross_decl_v1"),
            patch_protocol="whole_file",
            enable_semantic_polish=False,
        )
        client = ScriptedMockLLMClient(
            [
                {"content": f"```sysml\n{bad_protected_reply}\n```"},
                {"content": f"```sysml\n{good_reply}\n```"},
            ]
        )
        rec = await run_thesis_agent_sample(
            sample={
                "sample_id": "mock_llm",
                "input": {"requirement_prompt": "Worker performs DoWork."},
            },
            ref_model=None,
            model="offline",
            client=client,
            validator=pilot,
            val_lock=asyncio.Lock(),
            initial_state={"source": start_src, "requests_used": 1},
            config=cfg,
        )
        assert rec["valid"]
        assert len(client.calls) == 2
        prompt_text = client.calls[0]["messages"][-1]["content"]
        assert "Cross-declaration diagnostic summary:" in prompt_text
        assert "definition_referenced_as_feature" in prompt_text
        assert "PerfLab::Unrelated" in prompt_text

        audits = rec["agent_audit"]["round_audits"]
        # Round 2 violated protected block -> rolled back with explicit category
        assert not audits[1]["accepted"]
        assert (
            audits[1]["cross_decl_decision"]["decision_category"]
            == "protected_block_violated"
        )
        # Round 3 respected protected block and fixed target -> accepted
        assert audits[2]["accepted"]
        assert audits[2]["cross_decl_decision"]["decision_category"] == "accepted"

    check_with_pilot(verify)


def test_scope_insufficient_and_semantic_conflict_rollback():
    async def verify(compile_source, pilot):
        # 1. Duplicate block error -> scope_insufficient without wasting LLM calls
        dup_src = """package DupLab {
          part def Box { part a : MissingType; }
          part def Box { part b; }
        }"""
        cfg_cd = replace(
            ThesisAgentConfig.from_ablation("cross_decl_v1"),
            enable_semantic_polish=False,
        )
        client_unused = ScriptedMockLLMClient([])
        rec_dup = await run_thesis_agent_sample(
            sample={
                "sample_id": "mock_dup",
                "input": {"requirement_prompt": "Define Box."},
            },
            ref_model=None,
            model="offline",
            client=client_unused,
            validator=pilot,
            val_lock=asyncio.Lock(),
            initial_state={"source": dup_src, "requests_used": 1},
            config=cfg_cd,
        )
        assert not rec_dup["valid"]
        assert len(client_unused.calls) == 0
        assert (
            rec_dup["agent_audit"]["round_audits"][-1]["cross_decl_decision"][
                "decision_category"
            ]
            == "scope_insufficient"
        )

        # 2. Semantic evidence loss rollback: cross_decl_v1 observes, cross_decl_v1_semantic rolls back
        specs = [
            {
                "id": "internal_bind",
                "family": "relation",
                "scope": "p",
                "kind": "BindingConnectorAsUsage",
                "endpoints": ("l.comp", "asm.elem"),
            }
        ]
        editable_before = """package LinkLab {
          part def Logical { part comp; }
          part def Physical { part asm { part elem; } }
          part l : Logical;
          part p : Physical {
            bind l.comp = asm.elem;
            part ok : Logical;
          }
        }"""
        editable_after = editable_before.replace(
            "bind l.comp = asm.elem;", "allocate l.comp to asm.elem;"
        )
        from research.thesis_agent.cross_decl_repair import (
            adjudicate_cross_decl_candidate,
        )
        from research.thesis_agent.pilot_runtime import compile_pinned
        from research.thesis_agent.scope_guard import build_candidate_snapshot

        v_before = await compile_pinned(pilot, editable_before)
        v_after = await compile_pinned(pilot, editable_after)
        assert v_before.valid and v_after.valid
        snap_before = build_candidate_snapshot(
            round_idx=1,
            source=editable_before,
            extracted_ok=True,
            truncated=False,
            val_result=v_before,
        )
        snap_after = build_candidate_snapshot(
            round_idx=2,
            source=editable_after,
            extracted_ok=True,
            truncated=False,
            val_result=v_after,
        )
        base_dec = {"accepted": True, "reason": "compiled_valid", "details": {}}

        dec_obs, rec_obs = adjudicate_cross_decl_candidate(
            requirement_prompt="Bind l.comp to asm.elem inside p.",
            best=snap_before,
            cand=snap_after,
            base_decision=base_dec,
            route_info={},
            config=ThesisAgentConfig.from_ablation("cross_decl_v1"),
            semantic_specs=specs,
        )
        assert dec_obs["accepted"]
        assert rec_obs["semantic_advisory"]["newly_conflicted_specs"] == [
            "internal_bind"
        ]
        assert not rec_obs["rolled_back_for_semantics"]

        dec_rb, rec_rb = adjudicate_cross_decl_candidate(
            requirement_prompt="Bind l.comp to asm.elem inside p.",
            best=snap_before,
            cand=snap_after,
            base_decision=base_dec,
            route_info={},
            config=ThesisAgentConfig.from_ablation("cross_decl_v1_semantic"),
            semantic_specs=specs,
        )
        assert not dec_rb["accepted"]
        assert dec_rb["reason"] == "semantic_evidence_loss"
        assert rec_rb["decision_category"] == "semantic_evidence_loss"
        assert rec_rb["rolled_back_for_semantics"]

    check_with_pilot(verify)


def test_shared_start_and_normal_generation_parity():
    """Shared-start (`initial_state`) and normal round-1 generation must match identically."""

    async def verify(compile_source, pilot):
        cases = [
            (
                "assoc_syntax",
                """package SynP {
                  part def A;
                  assoc def Link { end x : A; end y : A; }
                }""",
            ),
            (
                "datatype_syntax",
                """package DtP {
                  datatype def Label;
                }""",
            ),
            (
                "parallel_syntax",
                """package StateP {
                  parallel state s {
                    state a;
                    state b;
                  }
                }""",
            ),
            (
                "sibling_import",
                """package Lib { part def Gear; }
                package App { part def Drive { part g : Gear; } }""",
            ),
        ]
        cfg = replace(
            ThesisAgentConfig.from_ablation("cross_decl_v1"),
            max_llm_calls=1,
            enable_semantic_polish=False,
        )
        for name, src in cases:
            sample = {
                "sample_id": f"parity_{name}",
                "input": {"requirement_prompt": f"Define {name}."},
            }
            shared = await run_thesis_agent_sample(
                sample=sample,
                ref_model=None,
                model="offline",
                client=None,
                validator=pilot,
                val_lock=asyncio.Lock(),
                initial_state={"source": src, "requests_used": 1},
                config=cfg,
            )
            normal = await run_thesis_agent_sample(
                sample=sample,
                ref_model=None,
                model="offline",
                client=ScriptedMockLLMClient([{"content": f"```sysml\n{src}\n```"}]),
                validator=pilot,
                val_lock=asyncio.Lock(),
                config=cfg,
            )
            assert shared["valid"] is True and normal["valid"] is True
            assert (
                shared["agent_audit"]["final_source_sha256"]
                == normal["agent_audit"]["final_source_sha256"]
            )
            assert (
                shared["agent_audit"]["pilot_calls_used"]
                == normal["agent_audit"]["pilot_calls_used"]
            )
            assert (
                shared["agent_audit"]["round_audits"][0]["pre_repair_ops"]
                == normal["agent_audit"]["round_audits"][0]["pre_repair_ops"]
            )

    check_with_pilot(verify)


def test_p1_cross_decl_closed_loop_patch_authorization():
    """Verify Dependency Graph -> M4 Authorization -> Block+Import Patch -> Pilot Acceptance."""

    async def verify(compile_source, pilot):
        # 1. Cross-declaration multi-block `block_patch` authorized by dependency graph
        src = """package AppPkg {
          action def DoWork {
            action step;
          }
          part def Worker {
            perform DoWork;
          }
          part def Unrelated1 { part p1; }
          part def Unrelated2 { part p2; }
          part def Unrelated3 { part p3; }
          part def Unrelated4 { part p4; }
        }"""
        out_of_scope_reply = (
            "<<<BLOCK AppPkg::Unrelated1>>>\n"
            "part def Unrelated1 { part hacked; }\n"
            "<<<END>>>"
        )
        cross_decl_reply = (
            "<<<BLOCK AppPkg::DoWork>>>\n"
            "action def DoWork {\n            action step;\n            action finish;\n          }\n"
            "<<<END>>>\n"
            "<<<BLOCK AppPkg::Worker>>>\n"
            "part def Worker {\n            action work : DoWork;\n            perform work;\n          }\n"
            "<<<END>>>"
        )
        cfg = replace(
            ThesisAgentConfig.from_ablation("cross_decl_v1"),
            patch_protocol="block_patch",
            enable_semantic_polish=False,
        )
        client = ScriptedMockLLMClient(
            [
                {"content": out_of_scope_reply},
                {"content": cross_decl_reply},
            ]
        )
        rec = await run_thesis_agent_sample(
            sample={
                "sample_id": "p1_multiblock",
                "input": {"requirement_prompt": "Worker performs DoWork."},
            },
            ref_model=None,
            model="offline",
            client=client,
            validator=pilot,
            val_lock=asyncio.Lock(),
            initial_state={"source": src, "requests_used": 1},
            config=cfg,
        )
        assert rec["valid"]
        audits = rec["agent_audit"]["round_audits"]
        plan = audits[1]["route"]["authorization_plan"]
        assert plan["authorization_mode"] == "graph_cross_decl"
        assert "AppPkg::Worker" in plan["target_spans"]
        assert "AppPkg::DoWork" in plan["target_spans"]
        assert "graph_dependency" in plan["expansion_reasons"]["AppPkg::DoWork"]
        assert "AppPkg::Unrelated1" in plan["locked_blocks"]
        # Round 2 touched locked Unrelated1 -> scope_insufficient
        assert not audits[1]["accepted"]
        assert (
            audits[1]["cross_decl_decision"]["decision_category"]
            == "scope_insufficient"
        )
        # Round 3 edited BOTH graph-authorized blocks -> patched & accepted!
        assert audits[2]["accepted"]
        assert audits[2]["patch_meta"]["patched_blocks"] == [
            "AppPkg::DoWork",
            "AppPkg::Worker",
        ]
        assert audits[2]["patch_meta"]["protected_bytes_verified"]

        # 2. Graph-authorized `<<<IMPORTS Pkg>>>` in strict controlled `block_patch` mode
        # Two sibling packages declare `Sensor` so deterministic probe abstains;
        # the LLM must resolve the ambiguity using authorized `<<<IMPORTS AppPkg>>>`.
        imp_src = """package LibPkgA {
          part def Sensor;
        }
        package LibPkgB {
          part def Sensor;
        }
        package OtherPkg {
          part def Guard { part g; }
        }
        package AppPkg {
          private import UnknownLib::*;
          part def Controller {
            part s : Sensor;
          }
          part def Keep1 { part a; }
          part def Keep2 { part b; }
          part def Keep3 { part c; }
        }"""
        bad_imp_pkg = (
            "<<<IMPORTS OtherPkg>>>\nprivate import LibPkgA::Sensor;\n<<<END>>>"
        )
        good_imp_patch = (
            "<<<BLOCK AppPkg::__import_L11>>>\n"
            "\n"
            "<<<END>>>\n"
            "<<<IMPORTS AppPkg>>>\n"
            "private import LibPkgA::Sensor;\n"
            "<<<END>>>"
        )
        client2 = ScriptedMockLLMClient(
            [
                {"content": bad_imp_pkg},
                {"content": good_imp_patch},
            ]
        )
        rec2 = await run_thesis_agent_sample(
            sample={
                "sample_id": "p1_imports",
                "input": {"requirement_prompt": "Controller has Sensor."},
            },
            ref_model=None,
            model="offline",
            client=client2,
            validator=pilot,
            val_lock=asyncio.Lock(),
            initial_state={"source": imp_src, "requests_used": 1},
            config=cfg,
        )
        assert rec2["valid"]
        a2 = rec2["agent_audit"]["round_audits"]
        assert a2[1]["route"]["llm_import_slots"] == ["AppPkg"]
        assert not a2[1]["accepted"]
        assert a2[1]["patch_meta"]["reason"] == "unauthorized_import_patch"
        assert a2[1]["cross_decl_decision"]["decision_category"] == "scope_insufficient"
        assert a2[2]["accepted"]
        assert a2[2]["patch_meta"]["patched_imports"] == ["AppPkg"]
        assert a2[2]["patch_meta"]["protected_bytes_verified"]

    check_with_pilot(verify)


def test_p1_2_automatic_nl_semantic_rollback_without_manual_specs():
    """Verify `cross_decl_v1_semantic` auto-extracts NL specs and intercepts semantic cheats."""

    async def verify(compile_source, pilot):
        # Broken draft has an invalid binding syntax/endpoint; Round 2 "cheats" by
        # turning the required binding into an allocation (which compiles valid!),
        # and Round 3 fixes the genuine binding after receiving semantic feedback.
        start_src = """package AllocLab {
          part def Logical { part component; }
          part def Physical { part assembly { part element; } }
          part l : Logical;
          part p : Physical {
            bind l.component = missing_target;
          }
          part def Unrelated1 { part u1; }
          part def Unrelated2 { part u2; }
          part def Unrelated3 { part u3; }
          part def Unrelated4 { part u4; }
        }"""
        cheat_alloc_reply = (
            "```sysml\n"
            + start_src.replace(
                "bind l.component = missing_target;",
                "allocate l.component to assembly.element;",
            )
            + "\n```"
        )
        honest_bind_reply = (
            "```sysml\n"
            + start_src.replace(
                "bind l.component = missing_target;",
                "bind l.component = assembly.element;",
            )
            + "\n```"
        )
        prompt = (
            "Concrete instances l and p instantiate Logical and Physical, with "
            "physical instance p internally binding the logical component of l "
            "to its local assembly element."
        )
        cfg = replace(
            ThesisAgentConfig.from_ablation("cross_decl_v1_semantic"),
            enable_semantic_polish=False,
        )
        client = ScriptedMockLLMClient(
            [
                {"content": cheat_alloc_reply},
                {"content": honest_bind_reply},
            ]
        )
        # Note: NO manual `semantic_specs` passed in `sample["input"]`!
        rec = await run_thesis_agent_sample(
            sample={
                "sample_id": "p1_2_auto_nl_rollback",
                "input": {"requirement_prompt": prompt},
            },
            ref_model=None,
            model="offline",
            client=client,
            validator=pilot,
            val_lock=asyncio.Lock(),
            initial_state={"source": start_src, "requests_used": 1},
            config=cfg,
        )
        assert rec["valid"]
        assert len(client.calls) == 2
        audits = rec["agent_audit"]["round_audits"]
        # Round 2 compiled valid but violated auto-extracted binding spec -> rolled back!
        assert not audits[1]["accepted"]
        assert audits[1]["decision_reason"] == "semantic_relation_substitution"
        cd2 = audits[1]["cross_decl_decision"]
        assert cd2["rolled_back_for_semantics"] is True
        assert cd2["semantic_advisory"]["active_spec_count"] == 1
        assert cd2["semantic_advisory"]["newly_conflicted_specs"] == []
        assert cd2["semantic_advisory"]["relation_substitution_specs"] == [
            "rel:bind:p:l.component=assembly.element"
        ]
        # Round 3 prompt explicitly informed the LLM of the semantic conflict
        r3_prompt = client.calls[1]["messages"][-1]["content"]
        assert "semantic_relation_substitution" in r3_prompt
        assert "rel:bind:p:l.component=assembly.element" in r3_prompt
        # Round 3 restored genuine binding -> accepted!
        assert audits[2]["accepted"]
        assert audits[2]["cross_decl_decision"]["decision_category"] == "accepted"
        assert (
            audits[2]["cross_decl_decision"]["semantic_advisory"][
                "candidate_semantic_counts"
            ]["satisfied"]
            == 1
        )

    check_with_pilot(verify)


def test_unrelated_compile_recovery_preserves_warning_without_veto():
    """A pre-existing wrong relation is exposed when a different block is fixed."""
    async def verify(compile_source, pilot):
        prompt = ("Concrete instances l and p instantiate Logical and Physical, with "
                  "physical instance p internally binding the logical component of l "
                  "to its local assembly element.")
        program = """package SignalExample {
            part def Logical { part component; }
            part def Physical { part assembly { part element; } }
            part l : Logical;
            part p : Physical {
                allocate l.component to assembly.element;
            }
            part def Monitor { part channel : Missing; }
        }"""
        good = program.replace("channel : Missing", "channel : Logical")
        cfg = replace(ThesisAgentConfig.from_ablation("cross_decl_v1_semantic"),
                      enable_semantic_polish=False)
        for initial, expected_calls in ((program, 1), (good, 0)):
            reply = "<<<BLOCK SignalExample::Monitor>>>\npart def Monitor { part channel : Logical; }\n<<<END>>>"
            client = ScriptedMockLLMClient([{"content": reply}])
            result = await run_thesis_agent_sample(
                sample={"sample_id": "signal", "input": {"requirement_prompt": prompt}},
                ref_model=None, model="offline", client=client, validator=pilot,
                val_lock=asyncio.Lock(), initial_state={"source": initial, "requests_used": 3},
                config=cfg)
            assert result["valid"] and len(client.calls) == expected_calls, [(a.get("decision_reason"), a.get("candidate_diagnostics")) for a in result["agent_audit"]["round_audits"]]
            action = result["agent_audit"]["round_audits"][-1]["cross_decl_decision"]
            adv = action["semantic_advisory"]
            assert action["final_accepted"] and not action["rolled_back_for_semantics"]
            assert adv["candidate_conflict_specs"] and not adv["newly_conflicted_specs"]
            assert bool(adv["first_observed_conflict_specs"]) == bool(expected_calls)

    check_with_pilot(verify)
