"""Append-only post-seal symbol-membership quality audit; never rewrite sealed files."""

from __future__ import annotations

import asyncio
from dataclasses import asdict

from causal_triage import PilotSubprocessValidator
from code_rq1_batch import now
from rq1_common import INTERIM, OUT, ROOT, dump_json, file_sha, load_jsonl, sha

CORRECTIONS = {"ann_037": ["C2.1"], "ann_098": ["C2.1", "C3.1"], "ann_114": ["C2.1"]}


async def main():
    validator = PilotSubprocessValidator(
        tooling_dir=ROOT / "backend/tooling/sysml-validator", use_daemon=True
    )
    records = []
    try:
        for row in load_jsonl(INTERIM / "all_samples.jsonl"):
            aid = row["annotation_id"]
            if aid not in CORRECTIONS:
                continue
            source = row["rounds"][0]["source"]
            before = await validator.validate(source)
            operation = {
                "kind": "regex",
                "pattern": r"\A",
                "replacement": "private import SequenceFunctions::*;\nprivate import ControlFunctions::*;\n",
                "count": 1,
            }
            patched = operation["replacement"] + source
            after = await validator.validate(patched)
            assert before.validator_version == after.validator_version == "0.63.1"

            def payload(r):
                return {
                    "valid": r.valid,
                    "diagnostics": [asdict(d) for d in r.diagnostics],
                    "source_sha256": r.source_sha256,
                    "validator_revision": r.validator_revision,
                }

            records.append(
                {
                    "annotation_id": aid,
                    "corrected_codes": CORRECTIONS[aid],
                    "reviewed_utc": now(),
                    "reason": "Pinned library source and compilation prove size/forAll exist; missing imports are C2.1. Unresolved callback binders are disclosed without inventing extra root labels.",
                    "branch": {
                        "original_source_sha256": sha(source),
                        "before": payload(before),
                        "steps": [
                            {
                                "operation": operation,
                                "before_source_sha256": sha(source),
                                "after_source_sha256": sha(patched),
                                "before": payload(before),
                                "after": payload(after),
                            }
                        ],
                        "final_source": patched,
                        "final": payload(after),
                    },
                }
            )
    finally:
        await validator.aclose()
    checks = []
    for library, symbol in [
        ("SequenceFunctions", "size"),
        ("ControlFunctions", "forAll"),
    ]:
        path = (
            ROOT
            / "backend/.tools/sysml-pilot-0.63.1/sysml/sysml.library/Kernel Libraries/Kernel Function Library"
            / f"{library}.kerml"
        )
        checks.append(
            {
                "library": library,
                "symbol": symbol,
                "source_path": str(path.relative_to(ROOT)),
                "source_sha256": file_sha(path),
            }
        )
    dump_json(
        OUT / "POSTSEAL_SYMBOL_REVIEW.json",
        {
            "reviewed_utc": now(),
            "codebook_definition_changes": [],
            "preserves_all_sealed_files": True,
            "library_checks": checks,
            "case_corrections": records,
        },
    )


if __name__ == "__main__":
    asyncio.run(main())
