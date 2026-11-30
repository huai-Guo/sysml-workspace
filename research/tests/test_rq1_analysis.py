"""Offline deterministic RQ1 checks. Synthetic ratings here are math fixtures only."""

import asyncio
import csv
import json
import sys
from collections import Counter
from dataclasses import asdict
from itertools import pairwise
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
    summarize,
    tier0,
)
from compute_kappa import agreement, cohen_kappa, paired_bootstrap, read_ratings
from export_rq1_reports_and_blind_packet import saturation
from rq1_common import INTERIM, OUT, key, load_inputs, load_jsonl, low_recall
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


def test_real_sampling_excludes_gcr_and_blind_inputs_and_preserves_overlap():
    rows, refs, _ = load_inputs()
    explicit, silent, gcr, ep, sp = select_pools(rows)
    assert len(rows) == 900 and len(ep) == 566 and len(sp) == 76
    assert len(explicit) == 120 and len(silent) == 30 and len(gcr) == 66
    assert all(r["baseline"] != "vanilla_gcr" and not r["valid"] for r in explicit)
    assert all(r["sample_id"] in refs for r in explicit + silent + gcr)
    assert all(low_recall(r) for r in silent)
    assert sum(r["stability"]["delete_to_pass"] for r in gcr) == 33
    assert sum(r["stability"]["cross_block_regression"] for r in gcr) == 38
    samples = load_jsonl(INTERIM / "all_samples.jsonl")
    assert len(samples) == len({key(r) for r in samples}) == 209
    assert all(r["split"] == "split1_dev_diag" for r in samples)
    assert Counter(r["batch"] for r in samples) == {
        "batch_1": 60,
        "batch_2": 30,
        "batch_3": 30,
        "silent_omission_batch": 30,
        "gcr_degradation_batch": 59,
    }


def test_codebook_and_annotations_are_complete_and_honest_about_unverified_roots():
    book = json.loads((OUT / "CODEBOOK_FINAL.json").read_text(encoding="utf-8"))
    codes = {c["code"] for c in book["codes"]}
    required = {
        "code",
        "axis",
        "parent_category",
        "name",
        "definition",
        "inclusion_criteria",
        "exclusion_criteria",
        "typical_pilot_signals",
        "positive_example",
        "phase3_target_mechanism",
    }
    for c in book["codes"]:
        assert required <= c.keys() and all(c[k] for k in required)
    annotations = load_jsonl(OUT / "CODER1_ANNOTATIONS.jsonl")
    assert (
        len(annotations) == 209
        and len({a["annotation_id"] for a in annotations}) == 209
    )
    order = {c: i for i, c in enumerate(book["primary_priority"])}
    for a in annotations:
        assert a["primary_root_cause"] == a["all_root_causes"][0]
        assert set(a["all_root_causes"]) <= codes
        assert a["all_root_causes"] == sorted(
            set(a["all_root_causes"]), key=lambda c: order[c]
        )
        assert not a["root_set_exhaustively_verified"]
        assert not a["repair_minimality_proven"]
        if a["minimal_fix_verified"]:
            assert a["compilation_counterfactual_verified"]
            assert not a["original_output_truncated"]
    assert sum(a["pool"] == "explicit_failure" for a in annotations) == 120
    assert sum(a["pool"] == "silent_omission" for a in annotations) == 30
    assert any(not a["minimal_fix_verified"] for a in annotations[:120])
    for version, end in (("v1", 60), ("v2", 90)):
        snapshot = json.loads(
            (OUT / f"CODEBOOK_{version}.json").read_text(encoding="utf-8")
        )
        observed = {c for a in annotations[:end] for c in a["all_root_causes"]}
        assert {c["code"] for c in snapshot["codes"]} == observed


def test_blind_packet_contains_no_coder1_labels_or_identifying_metadata():
    folder = OUT / "blind_annotation_packet"
    text = (folder / "BLIND_SAMPLES.md").read_text(encoding="utf-8")
    assert (
        "primary_root_cause" not in text
        and "evidence_note" not in text
        and "ann_" not in text
    )
    assert "dev_src" not in text
    for model in ("qwen4-max", "deepseek-v4-flash", "zhipu/glm-5.4"):
        assert model not in text
    with (folder / "CODER2_TEMPLATE.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len({r["annotation_id"] for r in rows}) == 30
    assert Counter(r["pool"] for r in rows) == {
        "compilation": 24,
        "semantic_or_repair": 6,
    }
    assert all(
        not r["coder2_primary_code"]
        and not r["coder2_all_codes"]
        and not r["coder2_notes"]
        for r in rows
    )
    mapping = json.loads((OUT / "BLIND_KEY_PRIVATE.json").read_text(encoding="utf-8"))
    assert set(mapping) == {r["annotation_id"] for r in rows}
    assert not (folder / "BLIND_KEY_PRIVATE.json").exists()
    assert not (folder / "CODER2_FILLED.csv").exists()
    annotations = load_jsonl(OUT / "CODER1_ANNOTATIONS.jsonl")
    for a in annotations:
        assert a["evidence_note"] not in text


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


def test_actual_unfilled_template_is_rejected_without_imputing_coder2():
    first = load_jsonl(OUT / "CODER1_ANNOTATIONS.jsonl")
    mapping = json.loads((OUT / "BLIND_KEY_PRIVATE.json").read_text(encoding="utf-8"))
    with pytest.raises(ValueError, match="Unfilled"):
        read_ratings(
            first,
            OUT / "blind_annotation_packet/CODER2_TEMPLATE.csv",
            {"C1.2"},
            mapping,
        )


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


def test_triage_reproduces_frozen_counts_without_reading_blind_data():
    report = json.loads((OUT / "CAUSAL_TRIAGE_REPORT.json").read_text(encoding="utf-8"))
    assert report["independent_single_round"]["units"] == 675
    assert report["independent_single_round"]["failed_units"] == 566
    assert report["all_failed_rounds"]["units"] == 1126
    assert report["all_failed_rounds"]["raw_errors"] == 23498
    details = json.loads((INTERIM / "triage_details.json").read_text(encoding="utf-8"))
    assert (
        summarize([i for i in details if i["baseline"] != "vanilla_gcr"])
        == report["independent_single_round"]
    )


def test_gcr_replay_and_pinned_map_audit_are_consistent():
    rows = json.loads((OUT / "GCR_SOURCE_AUDIT.json").read_text(encoding="utf-8"))
    assert len(rows) == 66
    assert (
        sum(
            bool(r["replayed_regression_events"])
            for r in rows
            if r["screen"]["cross_block_regression"]
        )
        == 38
    )
    audit_report = json.loads(
        (OUT / "LIBRARY_SYMBOL_MAP_AUDIT.json").read_text(encoding="utf-8")
    )
    assert set(audit_report["unresolved_handoff_entries"]) == {
        "SI::ms",
        "SI::deg",
        "NumericalFunctions::prod",
        "NumericalFunctions::sqrt",
    }


def test_repair_claims_match_actual_compiler_evidence():
    evidence = json.loads(
        (OUT / "CODER1_REPAIR_EVIDENCE.json").read_text(encoding="utf-8")
    )
    annotations = {
        r["annotation_id"]: r for r in load_jsonl(OUT / "CODER1_ANNOTATIONS.jsonl")
    }
    assert len(evidence) == 120
    for row in evidence:
        assert (
            row["final_valid"]
            == annotations[row["annotation_id"]]["compilation_counterfactual_verified"]
        )
        if row["final_valid"]:
            assert not any(d["severity"] == "error" for d in row["final_diagnostics"])
        for before, after in pairwise(row["steps"]):
            assert before["after_sha256"] == after["before_sha256"]


def test_all_case_interventions_replay_exact_source_hashes():
    import re

    import rq1_followup_edits
    from rq1_common import sha

    samples = {r["annotation_id"]: r for r in load_jsonl(INTERIM / "all_samples.jsonl")}
    evidence = json.loads(
        (OUT / "CODER1_REPAIR_EVIDENCE.json").read_text(encoding="utf-8")
    )
    for row in evidence:
        original = samples[row["annotation_id"]]["rounds"][0]
        source = original["source"] or ""
        assert sha(source) == row["initial_source_sha256"]
        assert not row["source_continuation_generated"]
        assert row["original_output_truncated"] == bool(
            original.get("llm", {}).get("truncated")
        )
        for step in row["steps"]:
            assert sha(source) == step["before_sha256"]
            pattern, replacement = step["pattern"], step["replacement"]
            if pattern == "$transform":
                source, changes = getattr(rq1_followup_edits, replacement)(source)
            elif pattern is None:
                source, changes = inject(source, replacement), len(replacement)
            else:
                source, changes = re.subn(pattern, replacement, source)
            assert changes == step["substitutions"]
            assert sha(source) == step["after_sha256"]
        if source:
            assert sha(source) == row["final_source_sha256"]


def test_silent_adjudications_retain_source_obligations_and_screen_negatives():
    from causal_triage import masked
    from rq1_common import sha

    reviews = json.loads(
        (OUT / "SILENT_SEMANTIC_ADJUDICATIONS.json").read_text(encoding="utf-8")
    )
    samples = {r["annotation_id"]: r for r in load_jsonl(INTERIM / "all_samples.jsonl")}
    annotations = {
        r["annotation_id"]: r for r in load_jsonl(OUT / "CODER1_ANNOTATIONS.jsonl")
    }
    assert len(reviews) == len({r["annotation_id"] for r in reviews}) == 30
    assert Counter(r["status"] for r in reviews) == {
        "confirmed_requirement_gap": 9,
        "source_requirement_coverage_confirmed": 21,
    }
    for review in reviews:
        source = samples[review["annotation_id"]]["rounds"][-1]["source"]
        annotation = annotations[review["annotation_id"]]
        assert sha(source) == review["source_sha256"]
        assert (
            review["final_valid_replayed"] and review["validator_version"] == "0.63.1"
        )
        assert set(review["codes"]) <= set(annotation["all_root_causes"])
        assert annotation["semantic_adjudication_status"] == review["status"]
        if review["codes"] == ["S0.1"]:
            assert not any(c.startswith("S1.") for c in annotation["all_root_causes"])
        for clause in review["clauses"]:
            for hit in clause["source_evidence"]:
                assert hit["lines"] == [
                    i + 1
                    for i, line in enumerate(source.splitlines())
                    if hit["anchor"] in line
                ]
        for pattern in review["absent_code_patterns"]:
            assert pattern not in masked(source)


def test_constraint_normalization_preserves_parameters_and_comparisons():
    from rq1_followup_edits import normalize_boolean_bodies

    source = "constraint def C { in x : ScalarValues::Real; x == 1; x >= 0; }"
    patched, count = normalize_boolean_bodies(source)
    assert count == 1 and "in x : ScalarValues::Real;" in patched
    assert "x == 1" in patched and "x >= 0" in patched and " and " in patched
    assert "in x ==" not in patched
    assert normalize_boolean_bodies("constraint C { unknownCall(); }")[1] == 0
