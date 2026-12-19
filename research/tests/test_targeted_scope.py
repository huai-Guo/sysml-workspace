"""Regression tests for the development-only permission experiment."""

import asyncio
import json
import re

import pytest

from research.analysis.scope_controls import audit
from research.analysis.scope_screen import screen
from research.analysis.scope_trial import CFG, HOME, LIMIT, apply, inputs, score
from research.analysis.targeted_scope import flow_slot
from research.tests.test_fidelity import check_with_pilot
from research.thesis_agent.patch_engine import build_authorization_plan
from research.thesis_agent.pilot_runtime import compile_pinned

OUT = HOME / "research/results/phase3_thesis_agent/scope_trial"


def load(name):
    return json.loads((OUT / name).read_text())


def test_literal_edits_fail_closed():
    assert apply("ab", [["a", "xy"]]) == "xyb"
    for raw in ([["x", "y"]], [["a", "z"]], [["", "q"]], [["b", 1]], {"foo": 1}):
        with pytest.raises((ValueError, TypeError)):
            apply("aab", raw)


def test_no_grant_without_independent_evidence():
    req, src, _ = inputs("12")
    plan = {
        "scope_enforced": True,
        "locked_blocks": ["Architecture::B::a1::aa"],
        "allowed_blocks": ["Architecture::B"],
    }
    errors = {(36, "Couldn't resolve reference to Feature 'receiver'.")}
    slot = flow_slot(src, req, errors, plan)
    assert slot and slot.leaf == "receiver"
    assert not flow_slot(src, req, set(), plan)
    assert not flow_slot(src, req.replace(".receiver", ""), errors, plan)
    assert not flow_slot(src, req, errors, dict(plan, scope_enforced=False))
    assert not flow_slot(src, req, errors, dict(plan, locked_blocks=[]))
    assert not flow_slot(src, req, errors, dict(plan, duplicate_blocks=["duplicate"]))
    for altered in (
        src.replace("flow from", "// flow from"),
        src.replace("accept S;", "accept S; accept S;"),
        src.replace("item def S;", "item def S; item def S;"),
        src.replace("accept S;", "in item receiver : S; accept S;"),
    ):
        assert not flow_slot(altered, req, errors, plan)
    assert slot.insert(slot.insert(src)) is None
    assert slot.restore(src) is None


def test_renamed_identifiers_and_shadowing_with_pilot():
    async def verify(compile_source, pilot):
        req, source, _ = inputs("12")
        candidate = apply(source, load("L/12-01.json"))

        def rename(s):
            for old, new in [
                ("a1", "prepare"),
                ("aa", "transfer"),
                ("S", "Parcel"),
                ("receiver", "arrival"),
                ("Architecture", "OtherSystem"),
            ]:
                s = re.sub(r"\b" + old + r"\b", new, s)
            return s

        source, req, candidate = map(rename, (source, req, candidate))
        v = await compile_pinned(pilot, source)
        plan = build_authorization_plan(source=source, val_result=v, config=CFG)
        slot = flow_slot(
            source,
            req,
            {(d.line, d.message) for d in v.diagnostics if d.severity == "error"},
            plan,
        )
        assert slot and slot.permits(source, candidate, plan)
        assert slot.verify(candidate, await compile_source(candidate)) == "match"
        shadow = candidate.replace(
            "attribute B1 : DurationValue;",
            "item def Parcel;\n        attribute B1 : DurationValue;",
        )
        assert slot.verify(shadow, await compile_source(shadow)) == "different"

    check_with_pilot(verify)


def test_archive_coverage():
    results = asyncio.run(screen())
    assert results == load("screen.json")
    assert results["starts"] == 183 and results["distinct_requirements"] == 66
    assert sorted(r["proposal"] for r in results["screened"] if r["proposal"]) == [
        "alias",
        "flow",
        "flow",
    ]


def test_frozen_submissions_and_stops():
    events = asyncio.run(score(OUT))
    assert events == load("trace.json")
    assert all(e["attempt"] <= LIMIT for e in events)
    assert sum(e.get("stop") == "blocked" for e in events) == 2
    assert sum(e.get("stop") == "verified" for e in events) == 2
    assert not any(e.get("strict_success") for e in events)
    assert sum(bool(e.get("extended_success")) for e in events) == 2


def test_counterfactuals():
    report = asyncio.run(audit())
    assert report == load("controls.json")
    cases = {c["variant"]: c for c in report["controls"]}
    assert {n for n, c in cases.items() if c["accepted"]} == {"new_full", "X_declared"}
    for name in (
        "new_wrong_relation",
        "new_short_with_slot",
        "new_changed_locked",
        "new_unrelated_edit",
    ):
        assert cases[name]["compiled"]
    for name in ("new_changed_locked", "new_unrelated_edit"):
        assert not cases[name]["extended"]
    assert report["constraints"]["lexical_assertions_start"] == 0
    assert report["constraints"]["returned"][1]["same_previous_first"] == [
        "cross_decl_v1"
    ]


def test_alias_must_reconstruct_all_original_bytes():
    from research.analysis.targeted_scope import alias_proof

    _, src, _ = inputs("06")
    edited = apply(src, load("R/06-01.json"))
    assert alias_proof(src, edited)
    assert not alias_proof(src, edited.replace("part p;", "part p; part z;"))
    assert not alias_proof(
        src, edited.replace("alias qNamespace", "// alias qNamespace")
    )
    assert not alias_proof(src, edited.replace("for q;", "for p;"))
