"""Join sealed review artifacts without rewriting any sealed batch evidence."""

from __future__ import annotations

import json

from code_rq1_batch import PRIORITY, verify_seal
from rq1_common import INTERIM, OUT, dump_json, dump_jsonl, errors, load_jsonl


def main():
    for n in (1, 2, 3):
        verify_seal(n)
    samples = load_jsonl(INTERIM / "all_samples.jsonl")
    reviews = {
        r["annotation_id"]: r
        for r in json.loads(
            (OUT / "SILENT_SEMANTIC_ADJUDICATIONS.json").read_text(encoding="utf-8")
        )
    }
    evidence = {}
    corrections = {
        r["annotation_id"]: r
        for r in json.loads(
            (OUT / "POSTSEAL_SYMBOL_REVIEW.json").read_text(encoding="utf-8")
        )["case_corrections"]
    }
    for n in (1, 2, 3):
        evidence.update(
            json.loads((OUT / f"BATCH_{n}_EVIDENCE.json").read_text(encoding="utf-8"))
        )
    annotations = []
    standalone = []
    for row in samples:
        aid = row["annotation_id"]
        annotation = {
            k: row[k]
            for k in (
                "annotation_id",
                "sample_id",
                "model",
                "baseline",
                "pool",
                "pool_memberships",
                "batch",
                "subset",
                "difficulty",
            )
        }
        annotation["process_signals"] = (
            ["RPA-Del"] if row["stability"]["delete_to_pass"] else []
        ) + (["RPA-Reg"] if row["stability"]["cross_block_regression"] else [])
        annotation.update(
            root_set_exhaustively_verified=False,
            repair_minimality_proven=False,
            raw_error_count=len(errors(row["rounds"][0]["diagnostics"])),
        )
        if aid in evidence:
            record = evidence[aid]
            correction = corrections.get(aid)
            labels = sorted(
                correction["corrected_codes"]
                if correction
                else record["candidate_codes"],
                key=PRIORITY.index,
            )
            any_valid = bool(record["final"]["valid"]) or bool(
                correction and correction["branch"]["final"]["valid"]
            )
            complete = (
                any_valid
                and not record["empty_output"]
                and not record["original_output_truncated"]
            )
            annotation.update(
                primary_root_cause=labels[0],
                all_root_causes=labels,
                full_local_repair_verified=complete,
                compilation_counterfactual_verified=any_valid,
                counterfactual_replayed=bool(record["steps"]),
                original_output_truncated=record["original_output_truncated"],
                evidence_status="observed_empty_output"
                if record["empty_output"]
                else "observed_truncated_output_prefix_only"
                if record["original_output_truncated"]
                else "local_repair_compiles"
                if complete
                else "local_interventions_unresolved",
                evidence_note=record["review_note"],
            )
            standalone.append(
                dict(
                    record,
                    **{k: row[k] for k in ("sample_id", "model", "baseline", "batch")},
                    original_source=row["rounds"][0].get("source") or "",
                    supplementary_branches=[correction["branch"]] if correction else [],
                    final_candidate_codes=labels,
                )
            )
        elif aid in reviews:
            review = reviews[aid]
            labels = review["labels"] or ["S0.1"]
            annotation.update(
                primary_root_cause=labels[0],
                all_root_causes=labels,
                audit_status=review["audit_status"],
                requirement_codes=review["labels"],
                evidence_note="See clause-level anchors in SILENT_SEMANTIC_ADJUDICATIONS.json",
            )
        else:
            labels = (["S2"] if row["stability"]["delete_to_pass"] else []) + (
                ["S3"] if row["stability"]["cross_block_regression"] else []
            )
            assert labels
            annotation.update(
                primary_root_cause=labels[0],
                all_root_causes=labels,
                evidence_note="Process screening only; see adjacent-source compiler replay; semantic harm not adjudicated.",
            )
        annotations.append(annotation)
    assert len(standalone) == 120 and len(reviews) == 30
    dump_json(OUT / "CODER1_REPAIR_EVIDENCE.json", standalone)
    dump_jsonl(OUT / "CODER1_ANNOTATIONS.jsonl", annotations)
    book = json.loads((OUT / "CODEBOOK_FINAL.json").read_text(encoding="utf-8"))
    lines = [
        "# RQ1 frozen codebook",
        "",
        "Three prospective batch seals; definitions are prespecified; observed coverage is reported separately.",
        "",
        "Coder 1 is an agent source reviewer, not an independent human panel. C1 > C2 > C3 > C4 is a study priority convention, not a compiler-stage theorem.",
        "",
    ]
    for c in book["codes"]:
        lines.extend([f"## {c['code']} {c['name']}", "", c["definition"], ""])
    (OUT / "CODEBOOK_FINAL.md").write_text("\n".join(lines), encoding="utf-8")
    print(
        "Joined",
        len(annotations),
        "trajectories; complete repairs:",
        sum(a.get("full_local_repair_verified", False) for a in annotations),
    )


if __name__ == "__main__":
    main()
