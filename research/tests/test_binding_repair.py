"""Real Pilot controls for the active, opt-in M2 binding repair."""

import asyncio
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256

from research.analysis.validate_binding_routes import retained_input
from research.tests.test_fidelity import check_with_pilot
from research.thesis_agent.agent import run_thesis_agent_sample
from research.thesis_agent.binding_repair import propose
from research.thesis_agent.binding_repair import verify as check_changes
from research.thesis_agent.config import ThesisAgentConfig, config_field_diff
from research.thesis_agent.dependencies import trace_limits
from research.thesis_agent.fidelity_graph import project
from research.thesis_agent.pilot_runtime import compile_pinned
from research.thesis_agent.scope_guard import (
    build_candidate_snapshot,
    run_deterministic_pre_repair,
)

CFG = ThesisAgentConfig.from_ablation("binding_repair_v1")


def test_terminal_metadata_follows_accepted_source():
    digest = sha256(b"kept").hexdigest()
    for truncated in (True, False):
        kept = {"round": 1, "source": "kept", "llm": {"truncated": truncated}}
        rejected = {"round": 2, "source": "kept", "llm": {"truncated": not truncated}}
        audit = {
            "round": 1,
            "accepted": True,
            "candidate_extracted_ok": True,
            "candidate_sha256": digest,
        }
        record = {
            "rounds": [kept, rejected],
            "agent_audit": {
                "final_source_sha256": digest,
                "round_audits": [audit, {"round": 2, "accepted": False}],
            },
        }
        assert retained_input(record) == (kept, not truncated)


def test_roles_and_end_paths_are_preserved_together():
    async def verify(compile_source, pilot):
        async def attempt(src):
            result = await compile_pinned(pilot, src)
            assert not result.valid
            snap = build_candidate_snapshot(
                round_idx=1,
                source=src,
                extracted_ok=True,
                truncated=False,
                val_result=result,
            )
            return await run_deterministic_pre_repair(
                snap=snap, validator=pilot, val_lock=asyncio.Lock(), config=CFG
            )

        for arity in (2, 3, 4):
            roles = [f"pin{i}" for i in range(arity)]
            ends = " ".join(f"end {role}:Unit;" for role in roles)
            parts = " ".join(f"part member{i}:Box;" for i in range(arity))
            bindings = " ".join(
                f"end :>> {role} = member{i}.node;" for i, role in enumerate(roles)
            )
            src = f"""// 🛰
            package Demo {{
              part def Unit; part def Box {{ part node:Unit; }}
              connection def Harness {{ {ends} }}
              part def Plant {{ {parts} connection bus:Harness {{ {bindings} }} }}
            }}"""
            result, n = await attempt(src)
            assert n == 1 and result.valid, (result.diagnostics, result.pre_repair_ops)
            facts = project(result.semantic_model, result.source)
            (row,) = facts.rows["ConnectionUsage", "Demo::Plant", "Demo::Plant::bus"]
            assert row[0] == tuple(
                (f"Demo::Plant::member{i}", "Demo::Box::node") for i in range(arity)
            )
            for i in range(arity):
                assert f"::> member{i}.node = member{i}.node;" in result.source
            # A correct aggregate connector must not mask swapped end references.
            initial = build_candidate_snapshot(
                round_idx=1,
                source=src,
                extracted_ok=True,
                truncated=False,
                val_result=await compile_pinned(pilot, src),
            )
            _, plans = propose(initial)
            corrupted = deepcopy(result)
            refs = [
                r
                for r in corrupted.semantic_model["relations"]
                if r["kind"] == "ReferenceSubsetting"
            ]
            refs[0]["target"], refs[1]["target"] = refs[1]["target"], refs[0]["target"]
            assert check_changes(initial, corrupted, plans) == "role_target_mismatch"
            assert propose(replace(initial, truncated=True)) is None
            assert propose(replace(initial, source_sha256="stale")) is None
            assert propose(replace(initial, extracted_ok=False)) is None
            assert propose(result) is None
            for invalid in (
                src.replace("member1.node", "member0.node"),
                src.replace("member1.node", "missing.node"),
                src.replace(" = member1.node;", ";"),
                src.replace("pin0 =", "tmp =")
                .replace("pin1 =", "pin0 =")
                .replace("tmp =", "pin1 ="),
            ):
                result, n = await attempt(invalid)
                assert n == 0 and result.source == invalid

    check_with_pilot(verify)


def test_real_agent_shared_start_no_generation():
    async def verify(compile_source, pilot):
        for owner, feature, n in [("Shelf", "height", 7), ("Motor", "speed", 1800)]:
            source = f"""// 🛰
package P {{
 private import ScalarValues::*;
 constraint def Upper {{ in attribute val : Integer; in attribute cap : Integer = {n}; val <= cap }}
 part def {owner} {{
    attribute {feature} : Integer;
    attribute cap : Integer = {n};
    assert constraint testLimit : Upper {{
        in attribute :>> val = {feature};
        in attribute :>> cap = {owner}::cap;
    }}
 }}
}}""".replace("\n", "\r\n")
            before = await compile_source(source, valid=False)
            req = f"In {owner}, {feature} must not exceed {n}."
            rec = await run_thesis_agent_sample(
                sample={"sample_id": "offline", "input": {"requirement_prompt": req}},
                ref_model=None,
                model="offline",
                client=None,
                validator=pilot,
                val_lock=asyncio.Lock(),
                config=replace(CFG, enable_semantic_polish=False),
                initial_state={"source": source, "requests_used": 1},
            )
            audit = rec["agent_audit"]
            assert rec["valid"] and audit["pilot_calls_used"] == 2
            assert audit["initial_state_sha256"] == sha256(source.encode()).hexdigest()
            assert audit["llm_http_attempts_total"] == 1
            out = rec["rounds"][0]
            assert "bind testLimit.cap = cap;" in out["source"]
            assert "in attribute :>> cap;" in out["source"]
            assert f"cap : Integer = {n};" in out["source"]
            assert audit["round_audits"][0]["pre_repair_ops"][-1]["accepted"]
            old = trace_limits(before.partial_model, source)[0]
            new = trace_limits(out["semantic_model"], out["source"])[0]
            assert old["subject"] == new["subject"] and old["limit"] == new[
                "limit"
            ] == str(n)
            assert any(item[0] == "bind" for item in new["support"])

    check_with_pilot(verify)


def test_repair_protections_and_validation_rollback():
    legacy = ThesisAgentConfig.from_ablation("c2_candidate")
    assert "enable_binding_repair" not in legacy.to_dict()
    assert ThesisAgentConfig(**legacy.to_dict()) == legacy
    assert ThesisAgentConfig(**CFG.to_dict()) == CFG
    assert config_field_diff(
        ThesisAgentConfig.from_ablation("controlled_v2_unclustered"), CFG
    ) == {"enable_binding_repair": (False, True)}

    async def verify(compile_source, pilot):
        source = """package Factory { private import ScalarValues::*;
            part def Tool { attribute size : Integer = 5; }
            part drill : Tool { attribute :>> size = 5; }
        }"""

        async def attempt(src, config=CFG, validator=pilot, **kwargs):
            result = await compile_pinned(pilot, src)
            assert not result.valid
            snap = build_candidate_snapshot(
                round_idx=1,
                source=src,
                extracted_ok=True,
                truncated=False,
                val_result=result,
            )
            return await run_deterministic_pre_repair(
                snap=snap,
                validator=validator,
                val_lock=asyncio.Lock(),
                config=config,
                **kwargs,
            )

        fixed, used = await attempt(source)
        assert used == 1 and fixed.valid
        assert fixed.source == source.replace(":>> size = 5;", ":>> size;")
        for cfg in [
            replace(CFG, max_pre_repair_pilot_probes=0),
            replace(CFG, enable_binding_repair=False),
        ]:
            result, n = await attempt(source, cfg)
            assert n == 0 and result.source == source
        locked, n = await attempt(
            source,
            authorization_plan={"scope_enforced": True},
            original_protected_source=source,
        )
        assert n == 0 and locked.source == source
        different = source.replace(":>> size = 5;", ":>> size = 6;")
        result, n = await attempt(different)
        assert n == 0 and result.source == different
        commented = source.replace(":>> size = 5;", ":>> size = /* keep this */ 5;")
        result, n = await attempt(commented)
        assert n == 0 and result.source == commented

        class FailingProbe:
            async def validate(self, src):
                return await compile_pinned(
                    pilot, src.replace("Integer", "UnknownType")
                )

        retained, n = await attempt(source, validator=FailingProbe())
        assert n == 1 and not retained.valid and retained.source == source
        assert retained.pre_repair_ops[-1]["accepted"] is False

    check_with_pilot(verify)
