"""Replay the first Phase 3 checks on frozen development evidence only."""

from __future__ import annotations

import asyncio
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile

from sysml_workspace.parser import PilotSubprocessValidator
from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult
from sysml_workspace.parser.validator import SysMLValidatorError

from research.thesis_agent.diagnostics import compare_counts, import_probe
from research.thesis_agent.offline import TOOLING, inspect_model

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "research/results/rq1_open_coding"
TRACE = ROOT / "research/data/interim/phase3_evidence"
OUTPUT = ROOT / "research/results/phase3_dev_diag/OFFLINE_EVIDENCE.json"


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        f.write(data)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def round_findings(audits):
    findings = []
    for row in audits:
        for step in row["transitions"]:
            counts = [
                sum(d["severity"] == "error" for d in step[key])
                for key in ("before_diagnostics", "after_diagnostics")
            ]
            diff = compare_counts(
                *counts, step["before_block_errors"], step["after_block_errors"]
            )
            if diff["newly_reporting_blocks"]:
                changed = {
                    e["block"]: e["block_source_changed"] for e in step["regressions"]
                }
                findings.append(
                    {
                        "sample_id": row["sample_id"],
                        "model": row["model"],
                        "from_round": step["from_round"],
                        "to_round": step["to_round"],
                        "newly_reporting_block_text_changed": changed,
                        **diff,
                    }
                )
    return findings


async def run():
    hashes = {}

    def load(filename):
        data = (EVIDENCE / filename).read_bytes()
        hashes[filename] = hashlib.sha256(data).hexdigest()
        return json.loads(data)

    repair = load("CODER1_REPAIR_EVIDENCE.json")
    semantic = load("SILENT_SEMANTIC_ADJUDICATIONS.json")
    changes = round_findings(load("GCR_SOURCE_AUDIT.json"))
    pilot = PilotSubprocessValidator(TOOLING)
    probes, coverage = [], []
    screened = Counter()
    try:
        for row in repair:
            source = row["original_source"] or ""
            if row["empty_output"] or row["original_output_truncated"]:
                screened["empty_or_truncated"] += 1
                continue
            # The runtime receives only source and fresh compiler results. Saved original
            # diagnostics avoid JVM calls on cases outside this probe's applicability.
            original = SysMLValidationResult(
                False, tuple(SysMLDiagnostic(**d) for d in row["original_diagnostics"])
            )
            if not import_probe(source, original)[1]:
                screened["no_import_trigger"] += 1
                continue
            record = {
                "annotation_id": row["annotation_id"],
                "sample_id": row["sample_id"],
                "source_sha256": row["source_sha256"],
            }
            if hashlib.sha256(source.encode()).hexdigest() != row["source_sha256"]:
                raise ValueError(
                    f"Original source hash mismatch for {row['annotation_id']}"
                )
            try:
                trial = await inspect_model(pilot, "", source)
            except SysMLValidatorError as exc:
                probes.append(
                    {**record, "outcome": "pilot_failure", "detail": str(exc)}
                )
                continue
            trace = json.dumps(trial, ensure_ascii=False).encode("utf-8")
            save(
                TRACE / (row["annotation_id"] + ".json.gz"),
                gzip.compress(trace, mtime=0),
            )
            if "after" not in trial:
                probes.append({**record, "outcome": trial["stop_reason"]})
                continue
            a, b = trial["before"], trial["after"]
            outcome = (
                "compiled"
                if b["compiler_valid"]
                else "syntax_cleared"
                if a["syntax_errors"] and not b["syntax_errors"]
                else "still_invalid"
            )
            probes.append(
                {
                    **record,
                    "outcome": outcome,
                    "candidate_sha256": b["source_sha256"],
                    "insertions": len(
                        trial["intervention"]["insert_at_python_offsets"]
                    ),
                    "errors": [a["error_count"], b["error_count"]],
                    "syntax_errors": [a["syntax_errors"], b["syntax_errors"]],
                    "newly_reporting_blocks": trial["comparison"][
                        "newly_reporting_blocks"
                    ],
                }
            )
        for row in semantic:
            # Coder 1 judgments, anchors and reference-model metadata are never runtime inputs.
            source = row["source"]
            if hashlib.sha256(source.encode()).hexdigest() != row["source_sha256"]:
                raise ValueError(
                    f"Semantic source hash mismatch for {row['annotation_id']}"
                )
            trial = await inspect_model(pilot, row["requirement"], source)
            before = trial["before"]
            if not before["compiler_valid"]:
                raise ValueError(f"Expected a valid source for {row['annotation_id']}")
            checks = before["requirements"]
            covered = [
                c for c in checks if any(x["check"] != "clause" for x in c["checks"])
            ]
            coverage.append(
                {
                    "annotation_id": row["annotation_id"],
                    "sample_id": row["sample_id"],
                    "source_sha256": before["source_sha256"],
                    "clauses": len(checks),
                    "unsupported_clauses": len(checks) - len(covered),
                    "recognized": covered,
                }
            )
    finally:
        await pilot.aclose()
    return {
        "pilot": "0.63.1",
        "split": "split1_dev_diag",
        "llm_calls": 0,
        "input_sha256": hashes,
        "explicit_cases": len(repair),
        "screened_out": dict(screened),
        "import_trials": probes,
        "screen_positive_transitions": len(changes),
        "global_error_drop_with_new_block": sum(
            c["errors_after"] < c["errors_before"] for c in changes
        ),
        "round_comparisons": changes,
        "semantic_cases": coverage,
    }


if __name__ == "__main__":
    report = asyncio.run(run())
    save(
        OUTPUT,
        (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
    )
    print(OUTPUT)
