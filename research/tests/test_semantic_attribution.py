"""Counterexamples to treating compiler recovery as proof of introduced damage."""

import json
from itertools import product

import pytest

from research.analysis.stage4_ablation import compare_run_directories
from research.thesis_agent.semantic_checks import compare_semantic_reports


def report(status):
    return {"results": [{"spec_id": "k", "status": status}]}


def test_only_satisfaction_to_conflict_counts_as_loss():
    for a, b in product(("satisfied", "conflict", "unknown"), repeat=2):
        diff = compare_semantic_reports(report(a), report(b))
        assert sum(map(len, diff.values())) == 1
        assert bool(diff["newly_conflicted"]) == ((a, b) == ("satisfied", "conflict"))
        assert bool(diff["first_observed_conflict"]) == ((a, b) == ("unknown", "conflict"))
    repeated = {"results": report("unknown")["results"] * 2}
    with pytest.raises(ValueError, match="Duplicate"):
        compare_semantic_reports(repeated, report("satisfied"))


def test_final_alert_distinct_from_retained_loss(tmp_path):
    base, new = tmp_path / "base", tmp_path / "new"
    base.mkdir()
    new.mkdir()

    def write(folder, observations):
        steps = [
            {"accepted": True, "cross_decl_decision": {"semantic_advisory": obs}}
            for obs in observations
        ]
        rec = {
            "model": "offline",
            "sample_id": "dev_src04_001",
            "valid": True,
            "rounds": [{"source": "package A;" if folder == base else "package B;"}],
            "agent_audit": {"initial_state_sha256": "start", "round_audits": steps},
        }
        (folder / "thesis_agent.jsonl").write_text(json.dumps(rec), encoding="utf-8")

    write(base, [{}])
    for i, (advs, alerts, losses) in enumerate(
        [
            ([{"candidate_conflict_specs": ["k"]}], 1, 0),
            ([{"first_observed_conflict_specs": ["k"]}], 1, 0),
            ([{"newly_conflicted_specs": ["k"]}], 1, 0),  # legacy, provenance unknown
            (
                [
                    {
                        "newly_conflicted_specs": ["k"],
                        "first_observed_conflict_specs": [],
                    }
                ],
                1,
                1,
            ),
            ([{"projection_loss": ["k"]}, {}], 0, 0),
        ]
    ):
        write(new, advs)
        packet, key = tmp_path / f"p{i}", tmp_path / f"k{i}"
        result = compare_run_directories(base, new, blind_out=packet, key_out=key)
        stats = result["paired_stats"]
        assert stats["retained_semantic_alerts"] == alerts
        assert stats["retained_semantic_losses"] == losses
        assert "stratum" not in json.loads(packet.read_text())[0]
        assert "stratum" in json.loads(key.read_text())[0]


def test_ambiguous_witnesses_abstain_with_pilot():
    from research.tests.test_fidelity import check_with_pilot
    from research.thesis_agent.semantic_checks import evaluate_semantic_specs

    async def verify(compile_source, pilot):
        source = """package Telemetry {
            private import ScalarValues::*;
            port def Terminal;
            interface def Link { end p : Terminal; end q : Terminal; }
            part def Meter {
                part left { port tx : Terminal; }
                part right { port rx : Terminal; }
                connection bridge : Link connect left.tx to right.rx;
                action convert { attribute v : Integer = 1 + 1; }
            }
        }"""
        specs = [
            {
                "id": "link",
                "family": "relation",
                "kind": "InterfaceUsage",
                "endpoints": ("left.tx", "right.rx"),
                "scope": "Meter",
            },
            {
                "id": "behavior",
                "family": "invocation",
                "scope": "Meter",
                "callee": "convert",
            },
        ]
        result = evaluate_semantic_specs(specs, await compile_source(source))
        assert [r["reason"] for r in result["results"]] == [
            "interface_typed_connection",
            "named_behavior_without_call_witness",
        ]
        assert result["counts"]["unknown"] == 2
        other = source.replace("bridge : Link", "bridge")
        mismatch = evaluate_semantic_specs(specs, await compile_source(other))
        assert mismatch["results"][0]["status"] == "conflict"

    check_with_pilot(verify)


def test_selection_ignores_final_outcomes_and_row_order():
    from research.analysis.paired_pilot_plan import PRESETS, STRATA, P, select

    data = json.loads((P / "next_stage_m2/stage4_prefix_audit_v2.json").read_text(encoding="utf-8"))
    rows = data["rows"][PRESETS[1]]
    expected = [r["sample"] for r in select(rows)]
    assert len(set(expected)) == 8
    assert len({(r["model"], r["cand_r2_route"]) for r in select(rows)}) == 8
    changed = [
        {k: v for k, v in r.items() if not k.startswith("historical_")} for r in reversed(rows)
    ]
    assert [r["sample"] for r in select(changed)] == expected
    with pytest.raises(ValueError, match="both routes"):
        select([r for r in rows if r["cand_r2_route"] == STRATA[0]])


def test_binding_alert_routes_either_arm_for_review_without_presuming_loss():
    from research.analysis.stage4_ablation import (
        _last_retained_signals,
        classify_blind_stratum,
    )

    for k in ("collapsed_binding_advisory", "bind_substitution_advisory"):
        change = {"accepted": True, "decision_details": {k: {"scope": "check"}}}
        assert _last_retained_signals([change]) == (True, False)
        assert _last_retained_signals([dict(change, accepted=False)]) == (False, False)
        for field in ("base_retained_semantic_alert", "retained_semantic_alert"):
            pair = {"base_valid": True, "new_valid": True, field: True}
            assert classify_blind_stratum(pair) == "semantic_alert"
