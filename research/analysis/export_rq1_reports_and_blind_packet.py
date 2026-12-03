"""Export denominator-explicit RQ1 tables and a genuinely label-blind rater packet."""

from __future__ import annotations

import csv
import json
import random
from collections import Counter
from itertools import combinations

from rq1_common import INTERIM, OUT, dump_json, file_sha, load_inputs, load_jsonl
from sample_open_coding_pool import stratified_sample


def frequency(annotations):
    primary = Counter(a["primary_root_cause"] for a in annotations)
    mentions = Counter(c for a in annotations for c in a["all_root_causes"])
    return {
        "n": len(annotations),
        "primary": dict(sorted(primary.items())),
        "all_label_mentions": dict(sorted(mentions.items())),
    }


def saturation(annotations):
    seen = set()
    table = [{"n": 0, "cumulative_codes": 0, "new_codes": [], "batch": "start"}]
    for n in range(10, 121, 10):
        current = {c for a in annotations[n - 10 : n] for c in a["all_root_causes"]}
        new = current - seen
        seen |= current
        table.append(
            {
                "n": n,
                "cumulative_codes": len(seen),
                "new_codes": sorted(new),
                "batch": annotations[n - 1]["batch"],
            }
        )
    return table


def public_probe(t):
    """Exclude coding judgments, remaining-cluster labels, identity and repair notes."""
    if not t:
        return {"probe_executed": False}
    p = t["tier2"]
    return {
        "error_count_original": t["raw_error_count"],
        "syntax_errors_present": t["tier1_syntax_blocked"],
        "probe_executed": p["probe_executed"],
        "targeted_imports": p["injected_imports"],
        "errors_before_same_runtime": p["before_error_count"],
        "errors_after_import": p["after_error_count"],
        "new_error_introduced": p["new_error_introduced"],
        "diagnostics_after_import": diagnostic_summary(p["after_diagnostics"]),
    }


def diagnostic_summary(diagnostics):
    grouped = {}
    for d in diagnostics:
        identity = (d.get("severity"), d.get("kind"), d.get("message"))
        if identity not in grouped:
            grouped[identity] = {
                "severity": identity[0],
                "kind": identity[1],
                "message": identity[2],
                "count": 0,
                "lines": [],
            }
        entry = grouped[identity]
        entry["count"] += 1
        if d.get("line") is not None and d["line"] not in entry["lines"]:
            entry["lines"].append(d["line"])
    return list(grouped.values())


def blind_packet(annotations, samples, book):
    lookup = {r["annotation_id"]: r for r in samples}
    explicit = [
        lookup[a["annotation_id"]]
        for a in annotations
        if a["pool"] == "explicit_failure"
    ]
    silent = [
        lookup[a["annotation_id"]]
        for a in annotations
        if a["pool"] == "silent_omission"
    ]
    # 20% of the 150 sampled trajectories; the GCR census is reported separately.
    chosen = stratified_sample(explicit, 24) + stratified_sample(silent, 6)
    random.Random(42).shuffle(chosen)
    packet = OUT / "blind_annotation_packet"
    packet.mkdir(parents=True, exist_ok=True)
    mapping = {}
    template = []
    md = [
        "# Anonymous independent annotation cases",
        "",
        "Do not inspect any Coder 1 files, source-audit labels, private key or taxonomy summary.",
        "Requirement text, generated code and neutral compiler evidence follow. No reference label is supplied.",
        "",
    ]
    for idx, row in enumerate(chosen, 1):
        blind_id = f"blind_{idx:03d}"
        mapping[blind_id] = row["annotation_id"]
        template.append(
            {
                "annotation_id": blind_id,
                "pool": "compilation"
                if row["pool"] == "explicit_failure"
                else "semantic_or_repair",
                "sample_id": f"case_{idx:03d}",
                "model": "masked",
                "baseline": "masked",
                "coder2_primary_code": "",
                "coder2_all_codes": "",
                "coder2_notes": "",
            }
        )
        md += [
            f"## {blind_id}",
            "",
            "### Requirement",
            "",
            row["requirement"],
            "",
            "### Reference structure summary (no coding labels)",
            "",
            "```json",
            json.dumps(row["reference_ast_summary"], ensure_ascii=False, indent=2),
            "```",
            "",
        ]
        # Include exact reference source for semantics; semantic equivalence cannot be judged from F1 alone.
        md += [
            "### Reference model",
            "",
            "```sysml",
            row["reference_source"],
            "```",
            "",
        ]
        for rd in row["rounds"]:
            md += [
                f"### Generated round {rd['round']} (valid={rd['valid']})",
                "",
                "```sysml",
                rd["source"] or "// No extracted source",
                "```",
                "",
                "Compiler errors:",
                "",
                "```json",
                json.dumps(
                    diagnostic_summary(rd.get("diagnostics", [])),
                    ensure_ascii=False,
                    indent=2,
                ),
                "```",
                "",
            ]
        md += [
            "### Neutral import counterfactuals",
            "",
            "```json",
            json.dumps(
                [public_probe(t) for t in row["triage"]], ensure_ascii=False, indent=2
            ),
            "```",
            "",
        ]
    (packet / "BLIND_SAMPLES.md").write_text(
        "\n".join(md).rstrip() + "\n", encoding="utf-8"
    )
    with (packet / "CODER2_TEMPLATE.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(template[0]))
        writer.writeheader()
        writer.writerows(template)
    # Private identity map is deliberately outside the directory handed to Coder 2.
    dump_json(OUT / "BLIND_KEY_PRIVATE.json", mapping)
    guide = [
        "# Coder 2 independent annotation instructions",
        "",
        "Use only the three files in this packet. Do not view the parent directory or Coder 1 outputs.",
        "This is an independent human rating; no second LLM should fill it. Preserve all 30 IDs.",
        "Read the requirement, exact reference, all generated rounds and neutral compiler probes.",
        "Write one primary code and a semicolon-separated all-code set with primary first.",
        "Order competing roots by C1.1 > C1.2 > C2.1 > C2.2 > C2.3 > C3.1 > C3.2 > C3.3 > C3.4 > C4.1 > C4.2 > C4.3.",
        "Use three observation groups: C1-C4 compilation, S1.1-S1.4 requirement omissions, and separate RPA-Del/RPA-Reg process screens (internal S2/S3).",
        "S0.1 (source-covered) and S1.5 (pending) are independent audit statuses, not defect categories. S1.3 includes missing constraints, objectives, temporal coupling and traceability.",
        "Do not label unresolved downstream errors as independent roots without source/counterfactual evidence.",
        "Low topology F1 alone does not prove omission: use S1.5 when a concrete missing requirement is unconfirmed.",
        "S2/S3 are metric/source-screen labels. Explain whether genuine semantic degradation is established.",
        "Use notes for uncertainty. Local Pilot 0.63.1 may be used for minimal counterfactuals; do not call external LLM APIs.",
        "Save a completed copy as CODER2_FILLED.csv. Never overwrite IDs or de-anonymize model/baseline.",
        "The coordinator joins ratings with a private key outside this packet and computes agreement; no answers are imputed.",
        "This packet is 24 compilation cases plus 6 semantic/repair cases: 20% of the 150 sampled cases, excluding the extra GCR census.",
        "",
        "## Frozen codebook (no Coder 1 case assignments)",
        "",
    ]
    for c in book["codes"]:
        guide += [
            f"### {c['code']} — {c['name']}",
            "",
            f"Definition: {c['definition']}",
            f"Include: {c['inclusion_criteria']}",
            f"Exclude: {c['exclusion_criteria']}",
            f"Signals: {c['typical_pilot_signals']}",
            f"Generic example: {c['positive_example']}",
            "",
        ]
    (packet / "CODER2_INSTRUCTIONS.md").write_text(
        "\n".join(guide).rstrip() + "\n", encoding="utf-8"
    )
    return {
        "n": 30,
        "explicit": 24,
        "semantic_or_repair": 6,
        "denominator": 150,
        "identity_map": "BLIND_KEY_PRIVATE.json (do not provide to Coder 2)",
        "packet_sha256": {
            p.name: file_sha(p)
            for p in sorted(packet.iterdir())
            if p.is_file()
        },
    }


def main():
    annotations = load_jsonl(OUT / "CODER1_ANNOTATIONS.jsonl")
    samples = load_jsonl(INTERIM / "all_samples.jsonl")
    book = json.loads((OUT / "CODEBOOK_FINAL.json").read_text(encoding="utf-8"))
    all_rows, _, _ = load_inputs()
    explicit = [a for a in annotations if a["pool"] == "explicit_failure"]
    silent = [a for a in annotations if a["pool"] == "silent_omission"]
    degradation = [a for a in annotations if "gcr_degradation" in a["pool_memberships"]]
    raw_load = Counter()
    for a in explicit:
        raw_load[a["primary_root_cause"]] += a["raw_error_count"]
    total_errors = sum(raw_load.values())
    primary = Counter(a["primary_root_cause"] for a in explicit)
    mentions = Counter(c for a in explicit for c in a["all_root_causes"])
    total_mentions = sum(mentions.values())
    comparison = [
        {
            "code": c,
            "raw_error_load_in_primary_coded_cases": raw_load[c],
            "raw_error_load_share": raw_load[c] / total_errors if total_errors else 0,
            "primary_case_count": primary[c],
            "primary_case_share": primary[c] / 120,
            "all_root_label_mentions": mentions[c],
            "all_root_case_prevalence": mentions[c] / 120,
            "all_root_assignment_share": mentions[c] / total_mentions,
        }
        for c in book["primary_priority"]
        if c in primary or c in mentions
    ]
    matrices = {
        field: {
            v: frequency([a for a in explicit if a[field] == v])
            for v in sorted({a[field] for a in explicit})
        }
        for field in ("model", "baseline", "subset", "difficulty")
    }
    saturation_table = saturation(explicit)
    batch_checkpoints = [{"n": 0, "cumulative_codes": 0, "new_code_count_in_batch": 0}]
    seen = set()
    for start, end in ((0, 60), (60, 90), (90, 120)):
        current = {c for a in explicit[start:end] for c in a["all_root_causes"]}
        new = current - seen
        seen |= current
        batch_checkpoints.append(
            {
                "n": end,
                "cumulative_codes": len(seen),
                "new_code_count_in_batch": len(new),
                "new_codes_in_batch": sorted(new),
            }
        )
    gcr = [r for r in all_rows if r["baseline"] == "vanilla_gcr"]
    audits = json.loads((OUT / "GCR_SOURCE_AUDIT.json").read_text(encoding="utf-8"))
    s3_reproduced = sum(
        a["replayed_regression_events"] > 0
        for a in audits
        if a["screen"]["cross_block_regression"]
    )
    s3_unmatched = [
        a["annotation_id"]
        for a in audits
        if a["screen"]["cross_block_regression"] and not a["replayed_regression_events"]
    ]
    semantic_reviews = json.loads(
        (OUT / "SILENT_SEMANTIC_ADJUDICATIONS.json").read_text(encoding="utf-8")
    )
    semantic_counts = Counter(r["status"] for r in semantic_reviews)
    summary = {
        "status": "coder1_source_review_complete_exhaustive_causal_claim_withheld",
        "annotation_units": {
            "explicit": 120,
            "silent": 30,
            "gcr_unique": len(degradation),
            "silent_gcr_overlap": sum(
                "gcr_degradation" in a["pool_memberships"] for a in silent
            ),
            "all_unique": len(annotations),
        },
        "axis1": frequency(explicit),
        "raw_vs_label_comparison": comparison,
        "raw_comparison_caution": "Raw errors are CASE LOADS grouped by primary label, not diagnostic-level causal attributions; labels are first-rater candidate sets, not proven exhaustive roots.",
        "matrices": matrices,
        "axis2_silent": {
            "n": len(silent),
            "primary": dict(sorted(Counter(a["requirement_codes"][0] for a in silent if a.get("requirement_codes")).items())),
            "all_label_mentions": dict(sorted(Counter(c for a in silent for c in a.get("requirement_codes", [])).items())),
        },
        "requirement_omission_counts": dict(sorted(Counter(c for a in silent for c in a.get("requirement_codes", [])).items())),
        "independent_audit_status_counts": {"S0.1": sum(a.get("audit_status") == "S0.1" for a in silent), "S1.5": 0},
        "postseal_symbol_review": {"artifact": "POSTSEAL_SYMBOL_REVIEW.json", "corrected_cases": 3, "sealed_files_rewritten": False, "codebook_definition_changes": []},
        "explicit_code_cooccurrence": {"|".join(pair): count for pair, count in sorted(Counter(pair for a in explicit for pair in combinations(sorted(a["all_root_causes"]), 2)).items())},
        "prospective_seals": [json.loads((OUT / f"BATCH_{n}_SEAL.json").read_text(encoding="utf-8")) for n in (1, 2, 3)],
        "silent_semantic_adjudication": {
            "reviewed": len(semantic_reviews),
            "confirmed_requirement_gaps": semantic_counts["confirmed_requirement_gap"],
            "source_covered_screen_negatives": semantic_counts[
                "source_requirement_coverage_confirmed"
            ],
            "scope": "Coder 1 clause-level written-obligation review with local compilation; not formal equivalence or an independent second rating.",
        },
        "axis2_gcr": {
            "denominator": len(gcr),
            "saved_cross_block_regression": sum(
                r["stability"]["cross_block_regression"] for r in gcr
            ),
            "saved_delete_to_pass": sum(r["stability"]["delete_to_pass"] for r in gcr),
            "overlap": sum(
                r["stability"]["delete_to_pass"]
                and r["stability"]["cross_block_regression"]
                for r in gcr
            ),
            "cross_block_rate": sum(
                r["stability"]["cross_block_regression"] for r in gcr
            )
            / len(gcr),
            "delete_to_pass_rate": sum(r["stability"]["delete_to_pass"] for r in gcr)
            / len(gcr),
            "regression_screens_reproduced_by_local_scope_replay": s3_reproduced,
            "unmatched_saved_regression_ids": s3_unmatched,
            "regression_block_events": sum(len(t["regressions"]) for a in audits for t in a["transitions"]),
            "regression_events_with_changed_block_source": sum(e["block_source_changed"] for a in audits for t in a["transitions"] for e in t["regressions"]),
            "regression_events_with_prior_syntax_blockage": sum(e["parser_recovery_may_expose_errors"] for a in audits for t in a["transitions"] for e in t["regressions"]),
            "caution": "GCR screens are not adjudicated semantic-harm prevalence; partial-model counts and parser recovery may confound them.",
        },
        "verification": {
            "full_local_repair_passes": sum(
                a["full_local_repair_verified"] for a in explicit
            ),
            "all_compiler_counterfactual_passes": sum(
                a["compilation_counterfactual_verified"] for a in explicit
            ),
            "truncated_prefix_compiler_passes": sum(
                a["compilation_counterfactual_verified"]
                and a["original_output_truncated"]
                for a in explicit
            ),
            "truncated_nonempty_outputs": sum(
                a["evidence_status"] == "observed_truncated_output_prefix_only"
                for a in explicit
            ),
            "counterfactual_replayed_cases": sum(
                a["counterfactual_replayed"] for a in explicit
            ),
            "empty_output_cases": sum(
                a["evidence_status"] == "observed_empty_output" for a in explicit
            ),
            "unverified_exhaustive_root_sets": sum(
                not a["root_set_exhaustively_verified"] for a in explicit
            ),
            "unresolved_complete_source_interventions": sum(a["evidence_status"] == "local_interventions_unresolved" for a in explicit),
        },
        "saturation_every_10": saturation_table,
        "batch_checkpoints": batch_checkpoints,
        "saturation_conclusion": "Descriptive label-coverage curve only; no theoretical saturation claimed while candidate roots and semantic equivalence remain unadjudicated.",
        "blind_packet": blind_packet(annotations, samples, book),
        "agreement_status": "Not computed: awaiting a real independent human Coder 2; no filled ratings generated.",
    }
    dump_json(OUT / "RQ1_TAXONOMY_SUMMARY.json", summary)
    md = [
        "# RQ1 first-rater empirical summary",
        "",
        "**Status: Coder 1 source review exported; compiler counterfactuals and semantic screen adjudication are recorded separately. Exhaustive causal claims are withheld.**",
        "",
        f"120 explicit + 30 low-topology cases + {len(degradation)} GCR-screen trajectories; {summary['annotation_units']['all_unique']} unique annotations after overlap removal.",
        "",
        "## Explicit failure categories",
        "",
        "Raw columns are error load in primary-coded cases. They are not per-diagnostic cause assignments.",
        "All-root labels are first-rater candidate sets; do not present them as fully verified independent causal prevalence.",
        "",
        "| Code | Primary cases | All-label cases | Case prevalence | Raw error load | Raw load share |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for c in comparison:
        md.append(
            f"| {c['code']} | {c['primary_case_count']} | {c['all_root_label_mentions']} | {c['all_root_case_prevalence']:.1%} | {c['raw_error_load_in_primary_coded_cases']} | {c['raw_error_load_share']:.1%} |"
        )
    for field, matrix in matrices.items():
        md += [
            "",
            f"## By {field}",
            "",
            "| Group | N | Primary counts | All-label counts |",
            "| --- | ---: | --- | --- |",
        ]
        for group, data in matrix.items():
            md += [
                f"| {group} | {data['n']} | {json.dumps(data['primary'])} | {json.dumps(data['all_label_mentions'])} |"
            ]
    md += [
        "",
        "## Semantic/repair screens",
        "",
        f"Silent-case labels: {json.dumps(summary['axis2_silent']['all_label_mentions'])}.",
        f"All {len(semantic_reviews)} low-topology cases received clause-level Coder 1 review: {semantic_counts['confirmed_requirement_gap']} confirmed requirement gaps; {semantic_counts['source_requirement_coverage_confirmed']} source-covered screen negatives (S0.1).",
        "S1.5 cases have no established omission; low F1 alone is not semantic failure evidence.",
        f"GCR: {summary['axis2_gcr']['saved_cross_block_regression']}/{len(gcr)} regression screens; {summary['axis2_gcr']['saved_delete_to_pass']}/{len(gcr)} deletion screens; {summary['axis2_gcr']['overlap']} overlap; {s3_reproduced}/{summary['axis2_gcr']['saved_cross_block_regression']} regression screens reproduced in the current scope replay.",
        "Saved flags and replay discrepancies remain visible in GCR_SOURCE_AUDIT.json.",
        "",
        "## Label coverage (not a theoretical saturation claim)",
        "",
        "| Coded cases | Cumulative observed codes | New codes in last 10 |",
        "| ---: | ---: | --- |",
    ]
    md += [
        f"| {r['n']} | {r['cumulative_codes']} | {', '.join(r['new_codes'])} |"
        for r in saturation_table
    ]
    md += [
        "",
        summary["saturation_conclusion"],
        "",
        "## Validation and pending work",
        "",
        f"{summary['verification']['full_local_repair_passes']}/120 scoped counterfactuals compile; {summary['verification']['counterfactual_replayed_cases']} cases have replayed interventions.",
        f"The {summary['verification']['all_compiler_counterfactual_passes']} compiler passes include {summary['verification']['truncated_prefix_compiler_passes']} truncated-prefix pass, which is excluded from full local repairs. There are {summary['verification']['empty_output_cases']} empty and {summary['verification']['truncated_nonempty_outputs']} nonempty truncated outputs; no missing continuation was generated.",
        "The codebooks were prospectively sealed after 60 and 90 coded cases before opening the next batch; the final snapshot follows case 120. See BATCH_n_OPEN/SEAL.json for timestamps and byte hashes.",
        "A separate post-seal library-membership audit corrects three candidate assignments from C2.3 to C2.1 (size/forAll). Original sealed reviews remain intact; final tables use the corrected labels. No codebook definitions or observed category-coverage sets changed.",
        f"{summary['verification']['unresolved_complete_source_interventions']} nontruncated source interventions remain unresolved; these are not counted as complete repairs. Every failed intermediate attempt is retained.",
        "Source coverage is not formal behavioral equivalence. Compiler success alone does not prove a unique minimal causal set. Have an independent human annotate the blind packet before claiming inter-rater agreement.",
        "Give Coder 2 only blind_annotation_packet/. Keep BLIND_KEY_PRIVATE.json and all Coder 1 outputs private.",
        "No kappa is reported until real independent annotations are returned.",
    ]
    (OUT / "RQ1_TAXONOMY_SUMMARY.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                k: summary[k]
                for k in (
                    "status",
                    "annotation_units",
                    "verification",
                    "batch_checkpoints",
                )
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
