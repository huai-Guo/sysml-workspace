"""Regression checks for the offline Phase 3 evidence boundary."""

import asyncio

from sysml_workspace.parser import PilotSubprocessValidator
from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult

from research.thesis_agent.diagnostics import (
    compare_counts,
    import_probe,
    scoped_errors,
)
from research.thesis_agent.offline import TOOLING, inspect_model


def test_only_code_tokens_and_pilot_location_trigger_visibility_probe():
    source = (
        "package Lab { /* 😀 import */\r\n public /* note */\r\n import Public::*;\r\n"
        " private import Good::*;\r\n part def 'import'; // import Fake::*;\r\n"
        ' import One::*; "import"; import Two::*; }'
    )
    at = source.index("import One")
    offset = len(source[:at].encode("utf-16-le")) // 2
    diag = SysMLDiagnostic(
        "error", "syntax", "mismatched input 'import'", offset=offset
    )
    candidate, positions = import_probe(source, SysMLValidationResult(False, (diag,)))
    assert candidate == source.replace("import One", "private import One").replace(
        "import Two", "private import Two"
    )
    assert positions == [at, source.index("import Two")]
    other = SysMLDiagnostic("error", "syntax", "mismatched input 'import'", offset=0)
    assert import_probe(source, SysMLValidationResult(False, (other,))) == (source, [])


def test_global_drop_does_not_hide_newly_reporting_block_or_disappearing_scope():
    diff = compare_counts(9, 2, {"A": 9, "B": 0, "C": 0}, {"A": 0, "B": 2, "D": 0})
    assert diff["newly_reporting_blocks"] == ["B"]
    assert diff["cleared_blocks"] == ["A"]
    assert diff["no_longer_matched"] == ["C"]
    assert diff["newly_matched"] == ["D"]


def test_scopes_use_utf16_and_duplicate_names_abstain():
    source = "/*😀*/ package P { part def A { part b; } part def C {} }"
    offset = len(source[: source.index("b;")].encode("utf-16-le")) // 2
    problem = SysMLDiagnostic("error", "semantic", "failed", offset=offset)
    snap = scoped_errors(source, SysMLValidationResult(False, (problem,)))
    assert snap["block_errors"] == {"P::A": 1, "P::C": 0}
    duplicate = scoped_errors(
        source.replace("def C", "def A"), SysMLValidationResult(False, (problem,))
    )
    assert duplicate["unscoped_errors"] == 1


def test_empty_and_truncated_never_reach_pilot():
    for source, truncated in [(" ", False), ("package P {", True)]:
        r = asyncio.run(inspect_model(None, "", source, truncated))
        assert r["pilot_calls"] == 0 and "candidate_source" not in r


def test_pilot_control_models_distinguish_presence_ownership_and_enforcement():
    async def verify():
        pilot = PilotSubprocessValidator(TOOLING)
        try:
            base = (
                "package Example { private import ScalarValues::*; part def Tank { "
                "attribute ceiling : Integer; attribute floor : Integer; } }"
            )
            ask = "In Tank, ceiling must exceed floor."
            log = await inspect_model(pilot, ask, base)
            check = log["before"]["requirements"][0]["checks"][0]
            assert check["status"] == "missing" and check["counterexample"] == {
                "ceiling": 0,
                "floor": 0,
            }
            assert log["intervention"]["operation"] == "insert_order_assertion"
            assert log["before"]["compiler_valid"] and log["after"]["compiler_valid"]
            assert log["after"]["requirements"][0]["checks"][0]["status"] == "covered"
            assert (
                log["candidate_source"].replace(log["intervention"]["insert"], "", 1)
                == base
            )

            def constrain(expr):
                return base.replace(
                    "Integer; }", f"Integer; assert constraint {{ {expr} }} }}"
                )

            for expr, expected in [
                ("floor < ceiling", "covered"),
                ("ceiling < floor", "missing"),
            ]:
                found = await inspect_model(pilot, ask, constrain(expr))
                assert (
                    found["before"]["requirements"][0]["checks"][0]["status"]
                    == expected
                )
                assert found["pilot_calls"] == 1
            contradictory = constrain("ceiling < floor").replace(
                " } } }", " } assert constraint { floor < ceiling } } }"
            )
            assert (await inspect_model(pilot, ask, contradictory))["before"][
                "requirements"
            ][0]["checks"][0]["status"] == "unverifiable"

            # Valid comparator text in documentation carries no formal constraint evidence.
            documented = base.replace(
                "part def Tank {", "part def Tank { doc /* ceiling > floor */"
            )
            assert (await inspect_model(pilot, ask, documented))["before"][
                "requirements"
            ][0]["checks"][0]["status"] == "unverifiable"
            req = "A part Tank declares an integer attribute floor."
            moved = base.replace(
                "attribute floor", "} part def Other { attribute floor"
            )
            pair = await inspect_model(pilot, req, base, comparison_source=moved)
            for key, expected in [("before", "covered"), ("after", "missing")]:
                assert pair[key]["compiler_valid"]
                verdict = {
                    x["check"]: x["status"]
                    for x in pair[key]["requirements"][0]["checks"]
                }
                assert (
                    verdict["named_attribute"] == "covered"
                    and verdict["direct_attribute"] == expected
                )
            inherited = (
                "package Example { private import ScalarValues::*; "
                "part def Parent { attribute floor : Integer; } "
                "part def Tank :> Parent; }"
            )
            inherited_report = await inspect_model(
                pilot, req.replace("declares", "encapsulates"), inherited
            )
            assert inherited_report["before"]["compiler_valid"]
            assert (
                inherited_report["before"]["requirements"][0]["checks"][-1]["status"]
                == "unverifiable"
            )
        finally:
            await pilot.aclose()

    asyncio.run(verify())


def test_closed_workflow_rejects_fabricated_branch_but_abstains_on_unknown_syntax():
    async def verify():
        pilot = PilotSubprocessValidator(TOOLING)
        req = "States: idle, active, and done. From idle, the system can either move to active or go to done."
        binding = "action idle; action active; action done;"
        start = "package FlowTest { action def Cycle { " + binding
        sequence = " first idle; then active; then done;"
        try:
            result = await inspect_model(pilot, req, start + sequence + " } }")
            named, branch = result["before"]["requirements"]
            assert named["checks"][0]["status"] == "covered"
            assert branch["checks"][0]["missing"] == ["done"]
            assert branch["checks"][1]["status"] == "unverifiable"
            # Comments do not create an edge. A second edge on the same named node does.
            result = await inspect_model(
                pilot,
                req,
                start + " /* then done; */ " + sequence + " then idle; then done; } }",
            )
            assert (
                result["before"]["requirements"][1]["checks"][0]["status"] == "covered"
            )
            result = await inspect_model(
                pilot, req, start + " doc /* graph */ " + sequence + " } }"
            )
            assert (
                result["before"]["requirements"][1]["checks"][0]["status"]
                == "unverifiable"
            )
        finally:
            await pilot.aclose()

    asyncio.run(verify())
