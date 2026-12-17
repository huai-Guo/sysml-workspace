"""Deterministic integrity tests for A1 defect evolution and B1 obligations_v2 deliverables."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
A1_DIR = REPO_ROOT / "research/results/phase3_thesis_agent/a1_defect_evolution"
B1_DIR = REPO_ROOT / "research/results/phase3_thesis_agent/b1_obligations_v2"
TWO_TRACK_EVIDENCE = REPO_ROOT / "research/results/phase3_thesis_agent/two_track_review/evidence"


def _sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def test_a1_defect_evolution_artifacts_consistent() -> None:
    with (TWO_TRACK_EVIDENCE / "block_signals.csv").open(encoding="utf-8") as f:
        src_signals = list(csv.DictReader(f))
    with (A1_DIR / "defect_transitions.csv").open(encoding="utf-8") as f:
        a1_rows = list(csv.DictReader(f))
    with (A1_DIR / "defect_transitions_dedup_183.csv").open(encoding="utf-8") as f:
        dedup_rows = list(csv.DictReader(f))
    with (A1_DIR / "a1_suspected_losses_for_b2.csv").open(encoding="utf-8") as f:
        b2_rows = list(csv.DictReader(f))
    summary = json.loads((A1_DIR / "a1_full_denominator_summary.json").read_text(encoding="utf-8"))

    assert len(src_signals) == 201
    assert len(a1_rows) == 201
    assert len(dedup_rows) == 183
    assert summary["n_signal_rows"] == 201
    assert summary["n_unique_groups"] == 183
    assert summary["n_signaled_requirements"] == 24
    assert len(b2_rows) == summary["n_b2_handoff_groups"] == 15

    # Exact row alignment with block_signals.csv
    for s, r in zip(src_signals, a1_rows):
        assert (s["model"], s["requirement"], s["arm"], s["round"], s["scope"], s["signal"], s["before"], s["after"]) == (
            r["model"],
            r["requirement"],
            r["arm"],
            r["round"],
            r["scope"],
            r["signal"],
            r["before_sha256"],
            r["after_sha256"],
        )

    # Regression for audit-54f8f57: before-state error counts must bind to retained best_sha256 (not prior rejected round)
    by_row = {r["row_id"]: r for r in a1_rows}
    assert int(by_row["A1R_071"]["before_total_errors"]) == 27
    assert int(by_row["A1R_071"]["after_total_errors"]) == 23
    assert int(by_row["A1R_071"]["before_syntax_errors"]) == 8
    assert int(by_row["A1R_071"]["after_syntax_errors"]) == 0
    assert int(by_row["A1R_067"]["before_total_errors"]) == 9
    assert int(by_row["A1R_067"]["after_total_errors"]) == 0
    assert all(r["related_requirement_excerpt"].strip() for r in a1_rows)

    # Full denominator check: 117 R1 valid + 183 failed starts = 300 per arm
    for arm in ("raw_flat", "staged_clustered", "staged_unclustered"):
        info = summary["arms_full_denominator"][arm]
        assert info["total_starts_4models_x_75reqs"] == 300
        assert info["r1_direct_valid"] == 117
        assert info["r1_failed_starts"] == 183
        assert info["accepted_turns_with_signal"] + info["accepted_turns_without_signal_control"] == info["accepted_turns"]
        assert info["accepted_turns"] + info["rejected_turns"] == info["post_r1_candidate_turns"]
        assert info["trajs_with_accepted_signal"] + info["trajs_without_accepted_signal_control"] == 183

    # Key empirical checks: 0 whole-block deletions among unmatched_blocks & compiled_valid; 1 in non-valid
    unm_cv = [r for r in dedup_rows if r["signal"] == "unmatched_blocks" and r["decision"] == "compiled_valid"]
    assert len(unm_cv) == 26
    assert sum(1 for r in unm_cv if r["declaration_fate"] == "deleted") == 0
    assert sum(1 for r in dedup_rows if r["declaration_fate"] == "deleted") == 1
    assert sum(1 for r in dedup_rows if r["adjudication_status"] == "unknown") == 0


def test_b1_obligations_v2_artifacts_and_dag_valid() -> None:
    with (TWO_TRACK_EVIDENCE / "requirement_items.csv").open(encoding="utf-8") as f:
        orig_rows = list(csv.DictReader(f))
    with (B1_DIR / "obligations_v2.csv").open(encoding="utf-8") as f:
        ob_rows = list(csv.DictReader(f))
    with (B1_DIR / "obligations_v2_id_mapping.csv").open(encoding="utf-8") as f:
        map_rows = list(csv.DictReader(f))
    manifest = json.loads((B1_DIR / "OBLIGATIONS_V2_MANIFEST.json").read_text(encoding="utf-8"))

    assert len(orig_rows) == 69
    assert len(map_rows) == 69
    assert len(ob_rows) == manifest["n_atomic_obligations_v2"] == 152
    assert manifest["historical_score_backfill"] is False

    # Verify LF SHA-256 fingerprints match disk
    assert manifest["source_input_sha256_lf"] == _sha256_lf(TWO_TRACK_EVIDENCE / "requirement_items.csv")
    assert manifest["obligations_v2_sha256_lf"] == _sha256_lf(B1_DIR / "obligations_v2.csv")
    assert manifest["id_mapping_sha256_lf"] == _sha256_lf(B1_DIR / "obligations_v2_id_mapping.csv")

    # Verify verbatim sentences, unique IDs, and acyclic depends_on DAG
    orig_map = {(r["requirement"], r["original_id"]): r["sentence"] for r in orig_rows}
    all_ids = [r["new_id"] for r in ob_rows]
    assert len(all_ids) == len(set(all_ids))
    id_set = set(all_ids)
    for r in ob_rows:
        assert r["source_sentence"] == orig_map[(r["requirement"], r["original_id"])]
        for dep in [d.strip() for d in r["depends_on"].split("|") if d.strip()]:
            assert dep in id_set
            assert dep != r["new_id"]

    # Verify dev_src04_007 / OB_05 decomposed into 05a..05k (11 atomic items)
    ob05_ids = [r["new_id"] for r in ob_rows if r["requirement"] == "dev_src04_007" and r["original_id"] == "OB_05"]
    assert len(ob05_ids) == 11


def test_ast_blocks_doc_comment_rep_statement_boundaries() -> None:
    """Regression for A1 discovery: semicolon-less doc/comment/rep must not swallow next declaration."""
    from sysml_workspace.parser.ast_blocks import scan_sysml_blocks

    src = """package MinimalAnnotationDocModel {
    doc /* Top-level documentation without semicolon. */
    comment standaloneNote /* Standalone comment without braces or semicolon. */
    comment secondaryNote about standaloneNote locale "en_US" /* Cross-referenced comment. */

    part def C {
        doc /* Internal doc for C. */
        comment /* Unnamed local comment inside C. */
    }

    part def /* inline note */ D {
        rep inOCL language "OCL" /* self.x > 0 */
        attribute x : Real;
    }
}
"""
    blocks = {b.qualified_name: b for b in scan_sysml_blocks(src)}
    assert "MinimalAnnotationDocModel" in blocks
    assert "MinimalAnnotationDocModel::C" in blocks
    assert blocks["MinimalAnnotationDocModel::C"].kind == "PartDefinition"
    assert "MinimalAnnotationDocModel::D" in blocks
    assert "MinimalAnnotationDocModel::D::x" in blocks


def test_a2_c1_b2_deliverables_consistent() -> None:
    a2_dir = REPO_ROOT / "research/results/phase3_thesis_agent/a2_mechanism_audit"
    c1_dir = REPO_ROOT / "research/results/phase3_thesis_agent/c1_joint_outcomes"
    b2_dir = REPO_ROOT / "research/results/phase3_thesis_agent/b2_h3_deep_trace"

    a2_sum = json.loads((a2_dir / "a2_summary.json").read_text(encoding="utf-8"))
    with (a2_dir / "feedback_transitions.csv").open(encoding="utf-8") as f:
        fb_rows = list(csv.DictReader(f))
    with (a2_dir / "acceptance_disagreements.csv").open(encoding="utf-8") as f:
        dis_rows = list(csv.DictReader(f))
    assert len(fb_rows) == 123
    assert a2_sum["h1_123_pairs"]["changed_flat_only_r2_pass"] == 18
    assert a2_sum["h1_123_pairs"]["changed_staged_only_r2_pass"] == 2
    assert len(dis_rows) == 50
    assert a2_sum["m5_static_progress_counterfactual"]["two_by_two_dedup_unique_pairs"] == {
        "S0=0_S1=0": 154,
        "S0=1_S1=0": 50,
        "S0=1_S1=1": 18,
    }

    c1_sum = json.loads((c1_dir / "c1_summary.json").read_text(encoding="utf-8"))
    with (c1_dir / "joint_outcomes_trajectory_138.csv").open(encoding="utf-8") as f:
        c1_trajs = list(csv.DictReader(f))
    assert len(c1_trajs) == 138
    assert c1_sum["arms"]["whole_file_basic"]["final_valid"] == 32
    assert c1_sum["arms"]["whole_file"]["final_valid"] == 28
    assert c1_sum["arms"]["block_patch"]["final_valid"] == 31
    for arm in ("whole_file_basic", "whole_file", "block_patch"):
        a = c1_sum["arms"][arm]
        assert a["joint_valid_and_retained_human_verified"] == 0
        assert (
            a["joint_valid_with_suspected_structural_loss"]
            + a["joint_valid_unverified_needs_human_review"]
            + a["joint_invalid_failed"]
            == 46
        )

    b2_trace = json.loads((b2_dir / "h3_six_pair_trace.json").read_text(encoding="utf-8"))
    assert [t["pair_id"] for t in b2_trace] == ["H3V2_004", "H3V2_008", "H3V2_009", "H3V2_019", "H3V2_021", "H3V2_002"]


