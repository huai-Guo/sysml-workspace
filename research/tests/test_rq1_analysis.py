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


def test_load_inputs_uses_three_pinned_single_snapshot_models():
    rows, refs, hashes = load_inputs()
    assert len(rows) == 900
    assert len(refs) == 75
    assert len(hashes) == 13
    assert {r["model"] for r in rows} == {
        "dashscope/deepseek-v4.1-flash",
        "qwen4-max",
        "zhipu/glm-5.4",
    }

    expected_snapshots = {
        "dashscope/deepseek-v4.1-flash": {"deepseek-v4.1-flash-1017"},
        "qwen4-max": {"qwen4-max"},
        "zhipu/glm-5.4": {"glm-5.4"},
    }
    observed_by_model: dict[str, set[str]] = {m: set() for m in expected_snapshots}
    for row in rows:
        for rd in row.get("rounds") or []:
            rm = (rd.get("llm") or {}).get("response_model")
            if rm:
                observed_by_model[row["model"]].add(rm)
    assert observed_by_model == expected_snapshots

    explicit, silent, gcr, ep, _sp = select_pools(rows)
    assert len(explicit) == 120 and len(key_set := {key(r) for r in explicit}) == 120
    assert len(silent) == 30 and len({key(r) for r in silent}) == 30
    assert len(key_set) == 120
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


# Artifact checks use the exact fixed inputs and inspect every emitted intervention.
import json
import re
from collections import Counter
from datetime import datetime

from causal_triage import masked
from code_rq1_batch import PRIORITY, transform, verify_seal
from rq1_common import INTERIM, OUT, errors, file_sha, load_jsonl, sha


def artifact(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def test_every_intervention_is_byte_reproducible_and_root_flags_honest():
    rows, _, _ = load_inputs()
    originals = {key(r): r["rounds"][0].get("source") or "" for r in rows}
    evidence = artifact("CODER1_REPAIR_EVIDENCE.json")
    annotations = {
        a["annotation_id"]: a for a in load_jsonl(OUT / "CODER1_ANNOTATIONS.jsonl")
    }
    assert len(evidence) == 120
    complete = prefixes = empty = truncated = unresolved = 0
    for record in evidence:
        source = originals[key(record)]
        assert source == record["original_source"]
        assert sha(source) == record["source_sha256"]
        assert record["root_set_exhaustively_verified"] is False
        assert record["repair_minimality_proven"] is False
        branches = [record] + record["supplementary_branches"]
        for branch in branches:
            current = source
            previous = branch["before"]
            for step in branch["steps"]:
                assert sha(current) == step["before_source_sha256"]
                assert step["before"] == previous
                current = transform(current, step["operation"])
                assert sha(current) == step["after_source_sha256"]
                assert step["after"]["source_sha256"] == sha(current)
                previous = step["after"]
            assert current == branch["final_source"]
            assert previous == branch["final"]
        a = annotations[record["annotation_id"]]
        assert a["all_root_causes"] == sorted(
            record["final_candidate_codes"], key=PRIORITY.index
        )
        assert a["primary_root_cause"] == a["all_root_causes"][0]
        any_valid = any(b["final"]["valid"] for b in branches)
        if record["empty_output"]:
            empty += 1
            assert not record["steps"] and not any_valid
            assert a["all_root_causes"] == ["C1.1"]
        elif record["original_output_truncated"]:
            truncated += 1
            assert not record["steps"] and not record["supplementary_branches"]
            prefixes += any_valid
            assert a["all_root_causes"] == ["C1.1"]
        else:
            assert record["steps"]
            complete += any_valid
            unresolved += not any_valid
        assert a["full_local_repair_verified"] == (
            any_valid
            and not record["empty_output"]
            and not record["original_output_truncated"]
        )
        if "C1.2" in a["all_root_causes"] and len(a["all_root_causes"]) > 1:
            snapshots = [b["before"] for b in branches] + [
                step["after"] for b in branches for step in b["steps"]
            ]
            assert any(
                not any(d["kind"] == "syntax" for d in errors(p["diagnostics"]))
                for p in snapshots
            )
    v = artifact("RQ1_TAXONOMY_SUMMARY.json")["verification"]
    assert (complete, prefixes, empty, truncated, unresolved) == (
        v["full_local_repair_passes"],
        v["truncated_prefix_compiler_passes"],
        v["empty_output_cases"],
        v["truncated_nonempty_outputs"],
        v["unresolved_complete_source_interventions"],
    )
    assert complete + empty + truncated + unresolved == 120


def test_prospective_seals_and_first_60_90_observed_coverage():
    annotations = [
        a
        for a in load_jsonl(OUT / "CODER1_ANNOTATIONS.jsonl")
        if a["pool"] == "explicit_failure"
    ]
    previous_sealed = None
    for n, end in ((1, 60), (2, 90), (3, 120)):
        receipt = verify_seal(n)
        opened = artifact(f"BATCH_{n}_OPEN.json")
        assert datetime.fromisoformat(opened["opened_utc"]) < datetime.fromisoformat(
            receipt["sealed_utc"]
        )
        if opened["input_sha256"] != file_sha(INTERIM / f"batch_{n}.jsonl"):
            assert n == 1
            clarification = artifact("BATCH_1_INPUT_HASH_CLARIFICATION.json")
            assert (
                opened["input_sha256"]
                == clarification["original_normalized_text_sha256"]
                == sha((INTERIM / "batch_1.jsonl").read_text(encoding="utf-8"))
            )
            assert clarification["current_file_bytes_sha256"] == file_sha(
                INTERIM / "batch_1.jsonl"
            )
        else:
            assert opened["input_sha256"] == file_sha(INTERIM / f"batch_{n}.jsonl")
        if previous_sealed:
            assert previous_sealed < datetime.fromisoformat(opened["opened_utc"])
            assert opened["previous_seal_sha256"] == file_sha(
                OUT / f"BATCH_{n - 1}_SEAL.json"
            )
        book = artifact(f"CODEBOOK_v{n}.json" if n < 3 else "CODEBOOK_FINAL.json")
        observed = sorted({c for a in annotations[:end] for c in a["all_root_causes"]})
        assert book["prospective"] is True and book["coded_cases"] == end
        assert book["observed_codes"] == observed
        assert book["primary_priority"] == PRIORITY and "C3.4" in PRIORITY
        assert book["framework"]["audit_status"] == ["S0.1", "S1.5"]
        previous_sealed = datetime.fromisoformat(receipt["sealed_utc"])
    corrections = artifact("POSTSEAL_SYMBOL_REVIEW.json")
    assert corrections["preserves_all_sealed_files"]
    assert corrections["codebook_definition_changes"] == []
    assert len(corrections["case_corrections"]) == 3
    assert all(
        datetime.fromisoformat(c["reviewed_utc"]) > previous_sealed
        for c in corrections["case_corrections"]
    )


def test_semantic_obligation_anchors_and_absence_patterns_match_exact_source():
    rows, refs, _ = load_inputs()
    lookup = {key(r): r for r in rows}
    reviews = artifact("SILENT_SEMANTIC_ADJUDICATIONS.json")
    assert len(reviews) == 30 and len({r["annotation_id"] for r in reviews}) == 30
    labels = Counter()
    for review in reviews:
        original = lookup[key(review)]["rounds"][-1]["source"]
        assert review["source"] == original and review["source_sha256"] == sha(original)
        assert (
            review["requirement"]
            == refs[review["sample_id"]]["input"]["requirement_prompt"]
        )
        assert review["compiler_valid"] and review["pilot_version"] == "0.63.1"
        assert not errors(review["diagnostics"])
        assert len(review["obligations"]) >= 2
        for obligation in review["obligations"]:
            expected = [
                {"line": n, "text": line}
                for n, line in enumerate(original.splitlines(), 1)
                if re.search(obligation["source_pattern"], line)
            ]
            assert obligation["source_anchors"] == expected and expected
            for pattern in obligation["absent_code_patterns"]:
                assert re.search(pattern, masked(original)) is None
            if obligation["code"]:
                assert (
                    obligation["judgment"] == "missing_or_weakened"
                    and obligation["absent_code_patterns"]
                )
        codes = sorted({o["code"] for o in review["obligations"] if o["code"]})
        assert review["labels"] == codes
        assert review["audit_status"] == (None if codes else "S0.1")
        labels.update(codes)
    s = artifact("RQ1_TAXONOMY_SUMMARY.json")
    assert dict(labels) == s["requirement_omission_counts"]
    assert s["independent_audit_status_counts"] == {"S0.1": 20, "S1.5": 0}
    assert labels["S1.2"] > 0


def test_blind_packet_has_no_identity_or_coder1_assignments_and_template_is_blank():
    samples = load_jsonl(INTERIM / "all_samples.jsonl")
    packet = OUT / "blind_annotation_packet"
    names = {p.name for p in packet.iterdir()}
    assert names == {
        "BLIND_SAMPLES.md",
        "CODER2_INSTRUCTIONS.md",
        "CODER2_TEMPLATE.csv",
    }
    contents = "\n".join(
        (packet / name).read_text(encoding="utf-8") for name in sorted(names)
    )
    assert not re.search(
        r"\bann_\d+\b|coder1_primary|primary_root_cause|evidence_note", contents
    )
    for value in {
        r[field] for r in samples for field in ("sample_id", "model", "baseline")
    }:
        assert value not in contents, value
    assert not (packet / "CODER2_FILLED.csv").exists()
    with (packet / "CODER2_TEMPLATE.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(artifact("BLIND_KEY_PRIVATE.json")) == 30
    assert Counter(r["pool"] for r in rows) == {
        "compilation": 24,
        "semantic_or_repair": 6,
    }
    for row in rows:
        assert all(
            not row[name]
            for name in ("coder2_primary_code", "coder2_all_codes", "coder2_notes")
        )
        assert row["model"] == row["baseline"] == "masked"
    for name, digest in artifact("RQ1_TAXONOMY_SUMMARY.json")["blind_packet"][
        "packet_sha256"
    ].items():
        assert file_sha(packet / name) == digest


def test_gcr_census_screen_union_and_diagnostic_replay_denominators():
    rows, _, _ = load_inputs()
    gcr = [r for r in rows if r["baseline"] == "vanilla_gcr"]
    assert len(gcr) == len(artifact("GCR_CENSUS.json")) == 225
    screens = {
        key(r)
        for r in gcr
        if r["stability"]["delete_to_pass"] or r["stability"]["cross_block_regression"]
    }
    audits = artifact("GCR_SOURCE_AUDIT.json")
    assert len(audits) == len(screens) == 54
    assert {key(a) for a in audits} == screens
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
    actual = artifact("RQ1_TAXONOMY_SUMMARY.json")["axis2_gcr"]
    assert actual["saved_cross_block_regression"] == sum(
        r["stability"]["cross_block_regression"] for r in gcr
    )
    assert actual["saved_delete_to_pass"] == sum(
        r["stability"]["delete_to_pass"] for r in gcr
    )
    assert actual["overlap"] == 4
    assert actual["regression_screens_reproduced_by_local_scope_replay"] == sum(
        bool(a["replayed_regression_events"])
        for a in audits
        if a["screen"]["cross_block_regression"]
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
        isolation_audit("socket.getaddrinfo", ("external.invalid", 443, 0, 0, 0))
    with pytest.raises(PermissionError):
        isolation_audit("open", ("CODER2_FILLED.csv", "w", 0))


def test_report_and_design_numbers_are_consistent_with_current_pool():
    from itertools import combinations

    annotations = load_jsonl(OUT / "CODER1_ANNOTATIONS.jsonl")
    assert len(annotations) == 196
    explicit = [a for a in annotations if a["pool"] == "explicit_failure"]
    s = artifact("RQ1_TAXONOMY_SUMMARY.json")
    assert s["axis1"]["primary"] == dict(
        Counter(a["primary_root_cause"] for a in explicit)
    )
    assert s["axis1"]["all_label_mentions"] == dict(
        Counter(c for a in explicit for c in a["all_root_causes"])
    )
    cooccurrence = Counter(
        pair for a in explicit for pair in combinations(sorted(a["all_root_causes"]), 2)
    )
    assert s["explicit_code_cooccurrence"] == {
        "|".join(pair): count for pair, count in cooccurrence.items()
    }
    design = (
        (ROOT / "research/docs/PHASE3_DESIGN_SPEC.md")
        .read_text(encoding="utf-8")
        .split("## 第二部分：")[0]
    )
    assert "待新池重算" not in design and "待新三固定快照池重算" not in design
    assert "2/39" in design and "424/534" in design
    for code in PRIORITY:
        assert re.search(
            r"\*\*"
            + re.escape(code)
            + r"\*\*[^\n]*\| "
            + str(s["axis1"]["primary"].get(code, 0))
            + r" \| "
            + str(s["axis1"]["all_label_mentions"][code])
            + r" \|",
            design,
        )
