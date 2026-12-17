"""Controlled synthetic perturbations, no reference corpus or model calls."""

import asyncio
import json
from dataclasses import replace
from types import SimpleNamespace

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.c2_preflight_audit import (
    STATIC_ERR_SYSML,
    STATIC_REDUCED_BAD_SYSML,
    VALID_SIMPLE_SYSML,
    ScriptedMockLLMClient,
)
from research.thesis_agent.agent import run_thesis_agent_sample
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.fidelity import FidelityLedger, diff, observe
from research.thesis_agent.fidelity_graph import markers
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned


def check_with_pilot(fn):
    async def run():
        pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=90)

        async def compile_source(src, valid=True):
            result = await compile_pinned(pilot, src)
            assert result.valid == valid, [d.message for d in result.diagnostics]
            return SimpleNamespace(
                source=src,
                valid=result.valid,
                semantic_model=result.semantic_model,
                partial_model=result.partial_model,
                extracted_ok=True,
                truncated=False,
            )

        try:
            await fn(compile_source, pilot)
        finally:
            await pilot.aclose()

    asyncio.run(run())


def test_graph_and_history():
    async def verify(compile_source, pilot):
        for package, owner, leaf in (
            ("Factory", "Press", "tool"),
            ("Orbit", "Probe", "sensor"),
        ):
            src = (
                """// non-BMP 🛰
package PKG {
 private import ScalarValues::*;
 part def Base { part LEAF[1..*]; }
 part def OWNER :> Base { part :>> LEAF[2]; }
 part spare[*]; part racks[2]; part bins[3];
 part def Crate { part pin; }
 part leftUnit : Crate; part rightUnit : Crate;
 connect (leftUnit, rightUnit, leftUnit.pin, rightUnit.pin);
 bind leftUnit.pin = rightUnit.pin;
 action def Plan { action prep; action ship; first prep then ship; }
 part def Limits { attribute lo : Integer; attribute hi : Integer; assert constraint { lo < hi } }
 requirement def Safety { attribute n: Integer; require constraint { n > 1 } }
}""".replace("PKG", package)
                .replace("OWNER", owner)
                .replace("LEAF", leaf)
                .replace("\n", "\r\n")
            )
            req = "Declare racks[2] and bins[2]. Another unspecified concern."
            initial = await compile_source(src)
            start = observe(req, initial)
            equivalent = src.replace("spare[*]", "spare[0..*]").replace(
                "lo < hi", "hi > lo"
            )
            equivalent = equivalent.replace(":>>", "redefines").replace(
                "leftUnit.pin = rightUnit.pin", "rightUnit.pin = leftUnit.pin"
            )
            equivalent = equivalent.replace(
                "action prep; action ship;", "action ship; action prep;"
            )
            same = observe(req, await compile_source(equivalent))
            assert not diff(start, same)["graph_changes"]
            assert diff(start, same)["projections"]["unknown_after"]
            mixed = src.replace("racks[2]", "racks[3]").replace("bins[3]", "bins[2]")
            mixed = mixed.replace("require constraint", "assume constraint")
            mixed = mixed.replace("assert constraint", "constraint")
            mixed = mixed.replace("first prep then ship;", "first ship then prep;")
            mixed = mixed.replace(
                "connect (leftUnit, rightUnit, leftUnit.pin, rightUnit.pin);",
                "connect leftUnit to rightUnit; connect leftUnit.pin to rightUnit.pin;",
            )
            changed = await compile_source(mixed)
            delta = diff(start, observe(req, changed))
            assert (
                len(delta["projections"]["gain"])
                == len(delta["projections"]["loss"])
                == 1
            )
            edits = delta["graph_changes"]
            assert {e["family"] for e in edits} == {
                "constraint",
                "multiplicity",
                "SuccessionAsUsage",
                "ConnectionUsage",
            }
            assert sum(e["family"] == "constraint" for e in edits) == 2
            link = next(e for e in edits if e["family"] == "ConnectionUsage")
            assert len(link["removed"][0]["value"]) == 4 and len(link["added"]) == 2
            assert link["removed"][0]["value"][2] != link["removed"][0]["value"][3]
            partial = await compile_source(
                src.replace("part :>> ", "part ").replace(
                    "part spare", "part bad : UndefinedType; part spare"
                ),
                valid=False,
            )
            broken = diff(start, observe(req, partial))
            assert any(
                x["family"] == "Redefinition" and x["anchored"]
                for x in broken["graph_changes"]
            )
            assert (
                broken["projections"]["at_risk"] and not broken["projections"]["loss"]
            )
            history = FidelityLedger(req, base_source=src)
            history.record(partial, retained=True)
            first = history.record(initial, retained=True)
            assert not first["comparisons"][first["anchors"]["latest"]]["projections"][
                "gain"
            ]
            refused = history.record(changed, retained=False)
            assert refused["retained_sha256"] == start.source_hash
            next_step = history.record(
                same_state := await compile_source(src.replace("racks[2]", "racks[3]")),
                retained=True,
            )
            assert next_step["anchors"]["latest"] == start.source_hash
            later = history.record(
                await compile_source(
                    same_state.source.replace("first prep then ship;", "")
                ),
                retained=True,
            )
            assert later["anchors"]["first_valid"] == start.source_hash
            assert later["base_review"]["intent"] == "unresolved"
            assert len(later["comparisons"]) == 3
            adj = later["comparisons"][later["anchors"]["latest"]]
            assert not adj["projections"]["loss"]
            assert later["comparisons"][start.source_hash]["projections"]["loss"]
            assert len(adj["graph_changes"]) == 1
            assert adj["graph_changes"][0]["family"] == "SuccessionAsUsage"
            json.dumps(later)

    check_with_pilot(verify)


def test_unknown_and_lexer():
    src = """// :>> first then
    /* require assert */ part 'first then'; attribute note = "assert :>>";"""
    assert not markers(src)
    assert markers("part :>> p; first a then b;") == markers(
        "part redefines p; first a then b;"
    )
    state = SimpleNamespace(
        source="first a then b;",
        valid=False,
        extracted_ok=True,
        partial_model=None,
        truncated=False,
    )
    ledger = FidelityLedger("Unknown requirement.")
    first = ledger.record(state, retained=True)
    state.truncated = True
    assert ledger.record(state, retained=False)["candidate"] is None
    state.truncated = False
    state.source = src
    delta = ledger.record(state, retained=True)["comparisons"][first["retained_sha256"]]
    assert delta["graph_changes"] is None
    assert set(delta["recovery_marker_drops"]) == {"first", "then"}
    assert not delta["projections"]["loss"]
    state.partial_model = {
        "coverage": "authored_elements_and_semantic_relationships",
        "entities": [{}],
    }
    assert ledger.record(state, retained=True)["audit_error"] == "KeyError"
    assert ledger.latest is None


def test_indirect_or_misleading_evidence():
    async def verify(compile_source, pilot):
        src = """package Foundry { private import ScalarValues::*;
        part def Unit {
            attribute mass : Integer;
            attribute ceiling : Integer;
            attribute activeFlag : Boolean = true;
            part bins[2];
            assert constraint { mass <= ceiling }
        } }"""
        req = "Mass control. mass must not exceed ceiling. Declare bins[2]."
        old = observe(req, await compile_source(src))
        assert sum(x["status"] == "covered" for x in old.clauses.values()) == 2
        for expr in (
            "true // mass <= ceiling\n",
            "not (mass <= ceiling)",
            "mass <= ceiling or true",
        ):
            other = src.replace("mass <= ceiling", expr).replace(
                "= true;", "default true;"
            )
            delta = diff(old, observe(req, await compile_source(other)))
            assert len(delta["projections"]["at_risk"]) == 1
            assert not delta["projections"]["loss"]
            assert any(
                e["family"] == "feature_value" and e["anchored"]
                for e in delta["graph_changes"]
            )
        moved = observe(req, await compile_source(src.replace("Foundry", "Other")))
        assert diff(old, moved)["projections"]["changed_witness"]
        ambiguous = src.replace(
            "part def Unit", "part def Peer { part bins[2]; } part def Unit"
        )
        assert diff(old, observe(req, await compile_source(ambiguous)))["projections"][
            "at_risk"
        ]

    check_with_pilot(verify)


def test_controlled_shared_start_and_rejection():
    async def verify(compile_source, pilot):
        client = ScriptedMockLLMClient(
            [
                {"content": f"```sysml\n{src}\n```"}
                for src in [STATIC_REDUCED_BAD_SYSML, VALID_SIMPLE_SYSML]
            ]
        )
        cfg = replace(
            ThesisAgentConfig.from_ablation("c2_whole_file"),
            enable_semantic_polish=False,
        )
        rec = await run_thesis_agent_sample(
            sample={
                "sample_id": "mock",
                "input": {"requirement_prompt": "Define a package."},
            },
            ref_model=None,
            model="offline",
            client=client,
            validator=pilot,
            val_lock=asyncio.Lock(),
            initial_state={"source": STATIC_ERR_SYSML, "requests_used": 1},
            config=cfg,
        )
        a, b, c = rec["agent_audit"]["round_audits"]
        assert not b["accepted"] and c["accepted"]
        assert (
            c["fidelity"]["anchors"]["latest"]
            == a["candidate_sha256"]
            == b["fidelity"]["retained_sha256"]
        )
        assert (
            c["fidelity"]["retained_sha256"]
            == rec["agent_audit"]["final_source_sha256"]
        )
        assert rec["agent_audit"]["llm_http_attempts_total"] == 3

    check_with_pilot(verify)
