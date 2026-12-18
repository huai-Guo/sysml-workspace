"""Offline deterministic RQ1 checks. Synthetic ratings here are math fixtures only."""

import asyncio
import csv
import sys
from dataclasses import asdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/analysis"))

from causal_triage import (
    PilotSubprocessValidator,
    candidates,
    clusters,
    inject,
    probe,
    tier0,
)
from compute_kappa import agreement, cohen_kappa, paired_bootstrap, read_ratings
from export_rq1_reports_and_blind_packet import saturation
from rq1_common import key, load_inputs
from rq1_pytest_guard import audit
from sample_open_coding_pool import select_pools, stratified_sample


def diagnostic(message, kind="semantic", **kwargs):
    return dict(severity="error", kind=kind, message=message, **kwargs)


@pytest.mark.parametrize(
    "symbol,library",
    [
        ("Real", "ScalarValues"),
        ("Integer", "ScalarValues"),
        ("MassValue", "ISQ"),
        ("kg", "SI"),
        ("mm", "SI"),
        ("TimeInstantValue", "Time"),
        ("abs", "NumericalFunctions"),
        ("TradeStudy", "TradeStudies"),
    ],
)
def test_targeted_library_lookup(symbol, library):
    d = diagnostic(f"Couldn't resolve reference to Type '{symbol}'.")
    assert candidates("package T {}", [d])[0] == {library: [symbol]}


def test_import_detection_is_comment_safe_selective_and_ambiguous():
    d = diagnostic("Couldn't resolve reference to Type 'Real'.")
    assert candidates("// private import ScalarValues::*;\npackage T {}", [d])[0]
    assert not candidates("private import ScalarValues::*;", [d])[0]
    assert not candidates("private import ScalarValues::Real;", [d])[0]
    assert candidates("private import ScalarValues::String;", [d])[0]
    assert not candidates(
        "package T {}", [diagnostic("Couldn't resolve reference to Type 'SI::kg'.")]
    )[0]
    assert not candidates(
        "package T {}",
        [diagnostic("Couldn't resolve reference to Type 'ImaginaryType'.")],
    )[0]
    target, ambiguous = candidates(
        "package T {}", [diagnostic("Couldn't resolve reference to Element 'min'.")]
    )
    assert target == {} and ambiguous[0]["symbol"] == "min"
    for symbol in ("ms", "deg", "prod", "sqrt"):
        target, rejected = candidates(
            "package T {}",
            [diagnostic(f"Couldn't resolve reference to Element '{symbol}'.")],
        )
        assert target == {} and rejected[0]["reason"] == "unavailable_in_pinned_library"
    warning = dict(d, severity="warning")
    assert not candidates("package T {}", [warning])[0]


def test_single_library_counterfactual_and_no_irrelevant_injection():
    ds = [
        diagnostic("Couldn't resolve reference to Type 'Real'."),
        diagnostic("An attribute must be typed by attribute definitions."),
    ]
    calls = []

    async def validate(source):
        calls.append(source)
        return {
            "valid": source.startswith("private import ScalarValues::*;"),
            "diagnostics": []
            if source.startswith("private import ScalarValues::*;")
            else ds,
        }

    r = asyncio.run(probe("package T { attribute a : Real; }", ds, validate))
    assert r["delta_errors"] == 2 and r["instant_fix"] and not r["new_error_introduced"]
    assert (
        r["injected_imports"] == ["ScalarValues"]
        and len(r["single_library_probes"]) == 1
    )
    assert all("ISQ" not in s and "SI::*" not in s for s in calls)
    calls.clear()
    r = asyncio.run(probe("package T {}", [diagnostic("Other failure")], validate))
    assert not calls and not r["probe_executed"]


def test_actual_pinned_pilot_import_counterfactual():
    async def run():
        v = PilotSubprocessValidator(
            tooling_dir=ROOT / "backend/tooling/sysml-validator", use_daemon=True
        )
        try:
            source = "package RQ1Test { attribute value : Real; }"
            before = await v.validate(source)
            assert before.validator_version == "0.63.1" and not before.valid

            async def validate(text):
                r = await v.validate(text)
                return {
                    "valid": r.valid,
                    "diagnostics": [asdict(d) for d in r.diagnostics],
                }

            r = await probe(source, [asdict(d) for d in before.diagnostics], validate)
            assert r["instant_fix"] and r["delta_errors"] == 2
            assert r["injected_imports"] == ["ScalarValues"]
        finally:
            await v.aclose()

    asyncio.run(run())


def test_new_errors_use_multiset_without_line_shift_noise():
    original = [diagnostic("Couldn't resolve reference to Type 'Real'.", line=2)]

    async def validate(source):
        if source.startswith("private import"):
            return {
                "valid": False,
                "diagnostics": [diagnostic("New ambiguity", line=3)],
            }
        return {"valid": False, "diagnostics": original}

    r = asyncio.run(probe("package T {}", original, validate))
    assert r["delta_errors"] == 0 and r["new_error_introduced"] and not r["instant_fix"]
    assert inject("package T {}", ["SI"]) == "private import SI::*;\npackage T {}"


def test_tier0_uses_round_truncation_and_lexical_braces():
    assert not tier0(
        'package T { /* {{{ */ attribute x = "}}}"; }',
        {"extraction_success": True, "llm": {"truncated": False}},
    )
    assert "token_budget_truncated" in tier0(
        "package T {}", {"llm": {"truncated": True}}
    )
    assert "empty_source" in tier0("", {})
    assert "severe_brace_imbalance" in tier0("package T { part a {", {})


def test_clusters_preserve_target_symbols_and_block_identity():
    source = "package T {\n part a {\n attribute x : Unknown;\n }\n part b {\n attribute y : Unknown;\n }\n}"
    d1 = diagnostic("Couldn't resolve reference to Type 'Unknown'.", line=3)
    d2 = diagnostic("Couldn't resolve reference to Type 'Unknown'.", line=6)
    cs = clusters(source, [d1, d1, d2])
    assert len(cs) == 2 and sorted(c["count"] for c in cs) == [1, 2]
    assert len({c["enclosing_block"] for c in cs}) == 2


def fixture_rows(n=120):
    return [
        {
            "sample_id": f"dev_test_{i:03d}",
            "model": f"m{i % 3}",
            "baseline": ("zero_shot", "few_shot", "cot")[i % 3],
            "relative_path": "Simple Tests/X" if i % 2 else "Engineering/X",
            "metadata": {"difficulty": ("simple", "complex")[i % 2]},
            "valid": False,
        }
        for i in range(n)
    ]


def test_seeded_stratification_unique_reproducible_and_capacity_bounded():
    rows = fixture_rows(170)
    a = stratified_sample(rows, 120)
    assert a == stratified_sample(list(reversed(rows)), 120)
    assert len(a) == len({key(r) for r in a}) == 120
    assert a != stratified_sample(rows, 120, seed=43)
    with pytest.raises(ValueError):
        stratified_sample(rows + rows[:1], 120)
    with pytest.raises(ValueError):
        stratified_sample(rows, 171)
    assert stratified_sample(rows, 0) == []


def test_load_inputs_uses_seven_pinned_pure_65k_single_snapshot_models():
    rows, refs, hashes = load_inputs()
    assert len(rows) == 2100
    assert len(refs) == 75
    assert len(hashes) == 29
    expected_snapshots = {
        "dashscope/deepseek-v4.1-flash": {"deepseek-v4.1-flash-1017"},
        "qwen4-max": {"qwen4-max"},
        "zhipu/glm-5.4": {"glm-5.4"},
        "moonshot/kimi-k3.1-pro": {"kimi-k3.1-pro"},
        "doubao-seed-2.1-pro": {"doubao-seed-2-1-pro-260915"},
        "MiniMax-M3.1-Flash": {"MiniMax-M3.1-Flash"},
        "hy4": {"hy4"},
    }
    assert {r["model"] for r in rows} == set(expected_snapshots)

    observed_by_model: dict[str, set[str]] = {m: set() for m in expected_snapshots}
    for row in rows:
        assert row.get("api_error") is None
        for rd in row.get("rounds") or []:
            llm = rd.get("llm") or {}
            rp = llm.get("request_params") or {}
            assert rp.get("max_tokens") == 65536
            assert rp.get("stream") is True
            rm = llm.get("response_model")
            if rm:
                observed_by_model[row["model"]].add(rm)
    assert observed_by_model == expected_snapshots

    explicit, silent, gcr, ep, _sp = select_pools(rows)
    assert len(explicit) == 120 and len({key(r) for r in explicit}) == 120
    assert len(silent) == 30 and len({key(r) for r in silent}) == 30
    assert all(r["sample_id"] in refs for r in explicit + silent + gcr)
    assert all(
        not str(r["sample_id"]).lower().startswith("split2")
        for r in explicit + silent + gcr
    )
    assert all(r["baseline"] != "vanilla_gcr" and not r["valid"] for r in explicit)
    assert len(ep) > 0


def test_kappa_exact_known_confusion_and_degenerate_cases():
    assert cohen_kappa(["A", "B"], ["A", "B"]) == 1.0
    a = ["A"] * 20 + ["A"] * 10 + ["B"] * 5 + ["B"] * 15
    b = ["A"] * 20 + ["B"] * 10 + ["A"] * 5 + ["B"] * 15
    assert abs(cohen_kappa(a, b) - 0.4) < 1e-6
    assert cohen_kappa(["A"] * 3, ["A"] * 3) is None
    assert cohen_kappa(["A", "B"], ["B", "A"]) == -1.0
    with pytest.raises(ValueError):
        cohen_kappa([], [])
    with pytest.raises(ValueError):
        cohen_kappa([1], [1, 2])


def test_bootstrap_reproducible_and_multilabel_agreement():
    a = ["A", "B", "A", "B"]
    assert paired_bootstrap(a, a, 100) == paired_bootstrap(a, a, 100)
    assert paired_bootstrap(a, a, 100)["ci95"] == [1.0, 1.0]
    assert paired_bootstrap(["A"], ["A"], 20)["undefined_resamples"] == 20
    fixture = [
        {
            "annotation_id": "fixture_1",
            "coder1_primary": "A",
            "coder2_primary": "A",
            "coder1_all": ["A", "B"],
            "coder2_all": ["A"],
        },
        {
            "annotation_id": "fixture_2",
            "coder1_primary": "B",
            "coder2_primary": "B",
            "coder1_all": ["B"],
            "coder2_all": ["B"],
        },
    ]
    result = agreement(fixture, ["A", "B", "C"], 100)
    assert result["primary_kappa"] == 1.0 and result["mean_multilabel_jaccard"] == 0.75
    assert len(result["disagreements"]) == 1
    assert result["per_class_binary"]["C"]["kappa"] is None


def test_rating_input_rejects_duplicates_unknown_labels_and_metadata_mismatch(tmp_path):
    first = [
        {
            "annotation_id": "fixture_1",
            "sample_id": "fake_1",
            "model": "fake_model",
            "baseline": "fake_base",
            "primary_root_cause": "A",
            "all_root_causes": ["A"],
        }
    ]
    path = tmp_path / "synthetic_math_fixture.csv"

    def write(rows):
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(
                f,
                fieldnames=[
                    "annotation_id",
                    "sample_id",
                    "coder2_primary_code",
                    "coder2_all_codes",
                ],
            )
            w.writeheader()
            w.writerows(rows)

    row = {
        "annotation_id": "fixture_1",
        "sample_id": "fake_1",
        "coder2_primary_code": "A",
        "coder2_all_codes": "A",
    }
    write([row])
    assert len(read_ratings(first, path, ["A"])) == 1
    write([row, row])
    with pytest.raises(ValueError, match="duplicate"):
        read_ratings(first, path, ["A"])
    write([dict(row, coder2_all_codes="Z")])
    with pytest.raises(ValueError, match="Unknown"):
        read_ratings(first, path, ["A"])
    write([dict(row, sample_id="wrong")])
    with pytest.raises(ValueError, match="Metadata"):
        read_ratings(first, path, ["A"])


def test_saturation_records_observed_categories_only():
    rows = [
        {
            "all_root_causes": ["A"] if n < 60 else ["A", "B"],
            "batch": "one" if n < 60 else "two",
        }
        for n in range(120)
    ]
    curve = saturation(rows)
    assert len(curve) == 13 and curve[6]["cumulative_codes"] == 1
    assert curve[7]["new_codes"] == ["B"] and curve[-1]["cumulative_codes"] == 2


def test_isolation_guard_denies_blind_paths_and_external_sockets():
    with pytest.raises(PermissionError):
        audit("open", ("forbidden/split2a_blind_sysmbench.jsonl", "r", 0))
    with pytest.raises(PermissionError):
        audit("socket.connect", (None, ("api.invalid", 443)))
    audit("socket.connect", (None, ("127.0.0.1", 8000)))


# Canonical 6-model 65k RQ1 artifact checks.
import json

from rq1_common import OUT


def artifact(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def test_causal_triage_7model_pure65k_report_and_hashes():
    _, _, live_hashes = load_inputs()
    report = artifact("CAUSAL_TRIAGE_REPORT.json")
    assert report["pilot_version"] == "0.63.1"
    # The archived Windows report uses backslashes. Only the Git-tracked
    # requirement file can undergo checkout newline conversion. Keep all
    # 28 raw archive members pinned byte-for-byte.
    from check_baseline_inputs import DEV, match_bytes

    expected = {k.replace("\\", "/"): v for k, v in report["input_sha256"].items()}
    actual = {k.replace("\\", "/"): v for k, v in live_hashes.items()}
    assert len(expected) == len(report["input_sha256"]) == len(actual) == 29
    if actual[DEV] != expected[DEV]:
        assert match_bytes((ROOT / DEV).read_bytes(), expected[DEV]) == "newline_only"
    assert {k: v for k, v in actual.items() if k != DEV} == {
        k: v for k, v in expected.items() if k != DEV
    }

    sr = report["independent_single_round"]
    assert sr["units"] == 1575
    assert sr["failed_units"] == 1278
    assert sr["syntax_blocked"] == 1045
    assert sr["probed_units"] == 131
    assert sr["instant_fixes"] == 12
    assert sr["probes_introducing_new_errors"] == 3
    assert sr["historical_replay_mismatches"] == 0

    af = report["all_failed_rounds"]
    assert af["units"] == 2504
    assert af["probes_introducing_new_errors"] == 6
    assert af["historical_replay_mismatches"] == 0


def test_gcr_census_and_local_pilot_replay_7model_pure65k():
    rows, _, _ = load_inputs()
    gcr = [r for r in rows if r["baseline"] == "vanilla_gcr"]
    census = artifact("GCR_CENSUS.json")
    assert len(gcr) == len(census) == 525

    screens = {
        key(r)
        for r in gcr
        if r["stability"]["delete_to_pass"] or r["stability"]["cross_block_regression"]
    }
    audits = artifact("GCR_SOURCE_AUDIT.json")
    assert len(audits) == len(screens) == 167
    assert {key(a) for a in audits} == screens

    reg_audits = [a for a in audits if a["screen"]["cross_block_regression"]]
    del_audits = [a for a in audits if a["screen"]["delete_to_pass"]]
    assert len(reg_audits) == 123
    assert len(del_audits) == 51
    assert sum(bool(a["replayed_regression_events"]) for a in reg_audits) == 123
    assert sum(a["replayed_regression_events"] for a in audits) == 805

    for case in audits:
        assert case["replayed_regression_events"] == sum(
            len(t["regressions"]) for t in case["transitions"]
        )
        for t in case["transitions"]:
            for event in t["regressions"]:
                assert t["before_block_errors"][event["block"]] == 0
                assert (
                    t["after_block_errors"][event["block"]] == event["after_errors"] > 0
                )
            assert isinstance(t["before_diagnostics"], list) and isinstance(
                t["after_diagnostics"], list
            )


def test_all_three_held_out_paths_are_rejected_without_opening_files():
    from rq1_isolation import audit as isolation_audit

    for filename in (
        "split2a_blind_sysmbench.jsonl",
        "split2b_blind_revise.jsonl",
        "split1_dev_val.jsonl",
    ):
        with pytest.raises(PermissionError):
            isolation_audit("open", (filename, "r", 0))
        with pytest.raises(PermissionError):
            audit("open", (filename, "r", 0))
    with pytest.raises(PermissionError):
        isolation_audit("socket.getaddrinfo", ("external.invalid", 443, 0, 0))
    with pytest.raises(PermissionError):
        isolation_audit("open", ("CODER2_FILLED.csv", "w", 0))


def test_phase3_design_spec_matches_7model_pure65k_canonical_numbers():
    design = (ROOT / "research/docs/PHASE3_DESIGN_SPEC.md").read_text(encoding="utf-8")
    for token in (
        "max_tokens=65536",
        "2,100",
        "1,278 / 1,575",
        "1,045 / 1,278",
        "12 / 131",
        "123 / 525",
        "51 / 525",
        "167 / 525",
        "805",
        "moonshot/kimi-k3.1-pro",
        "doubao-seed-2.1-pro",
        "MiniMax-M3.1-Flash",
        "`hy4`",
    ):
        assert token in design, f"Missing canonical 7-model pure-65k token: {token}"
    for stale in ("max_tokens=32768", "dashscope/kimi-k3.1-pro", "424/534", "2/39", "28 / 225", "30 / 225"):
        assert stale not in design, f"Stale token remained in PHASE3_DESIGN_SPEC.md: {stale}"
