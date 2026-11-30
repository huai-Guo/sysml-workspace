"""Audit saved GCR screens against exact adjacent source revisions.

Removed lexical declarations are disappearance candidates (renames are possible).
Entity counts in failed partial models are not directly comparable to valid ASTs.
"""

import asyncio
import json
import sys
from dataclasses import asdict
from itertools import pairwise

from rq1_common import INTERIM, OUT, ROOT, dump_json, load_jsonl, sha

sys.path.insert(0, str(ROOT / "backend/src"))
sys.path.insert(0, str(ROOT / "research/eval"))
from sysml_workspace.parser import PilotSubprocessValidator
from sysml_workspace.parser.ast_blocks import scan_sysml_blocks
from topo_metrics import _block_error_status


def audit(row):
    rounds = row["rounds"]
    transitions = []
    for before, after in pairwise(rounds):
        prev, nxt = _block_error_status(before), _block_error_status(after)
        regressions = [
            {"block": q, "before_errors": 0, "after_errors": nxt[q]}
            for q, n in sorted(prev.items())
            if n == 0 and nxt.get(q, 0) > 0
        ]
        before_blocks = {
            (b.kind, b.qualified_name)
            for b in scan_sysml_blocks(before["source"] or "")
        }
        after_blocks = {
            (b.kind, b.qualified_name) for b in scan_sysml_blocks(after["source"] or "")
        }
        transitions.append(
            {
                "from_round": before["round"],
                "to_round": after["round"],
                "regressions": regressions,
                "disappeared_declarations": [
                    list(x) for x in sorted(before_blocks - after_blocks)
                ],
                "appeared_declarations": [
                    list(x) for x in sorted(after_blocks - before_blocks)
                ],
            }
        )
    return {
        "annotation_id": row["annotation_id"],
        "screen": row["stability"],
        "transitions": transitions,
        "replayed_regression_events": sum(len(t["regressions"]) for t in transitions),
        "interpretation": "Screens and lexical changes require semantic/human adjudication; disappearance may be renaming.",
    }


async def main():
    rows = load_jsonl(INTERIM / "all_gcr_degradation.jsonl")
    cache_path = INTERIM / "pilot_cache.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8"))
    validator = PilotSubprocessValidator(
        tooling_dir=ROOT / "backend/tooling/sysml-validator", use_daemon=True
    )
    audits = []
    try:
        for number, row in enumerate(rows):
            for rd in row["rounds"]:
                source = rd["source"] or ""
                if not source.strip():
                    continue
                digest = sha(source)
                if digest not in cache:
                    r = await validator.validate(source)
                    assert r.validator_version == "0.63.1"
                    cache[digest] = {
                        "valid": r.valid,
                        "diagnostics": [asdict(d) for d in r.diagnostics],
                        "semantic_model": r.semantic_model,
                        "partial_model": r.partial_model,
                        "source_sha256": r.source_sha256,
                        "validator_revision": r.validator_revision,
                    }
                payload = cache[digest]
                rd.update(
                    partial_model=payload["partial_model"],
                    semantic_model=payload["semantic_model"],
                )
            audits.append(audit(row))
            if number % 10 == 0:
                print(f"GCR compiler replay {number + 1}/{len(rows)}", flush=True)
    finally:
        await validator.aclose()
        dump_json(cache_path, cache)
    dump_json(OUT / "GCR_SOURCE_AUDIT.json", audits)
    for row in audits:
        removed = [
            d[1] for t in row["transitions"] for d in t["disappeared_declarations"]
        ]
        regressed = [d["block"] for t in row["transitions"] for d in t["regressions"]]
        print(
            row["annotation_id"],
            "S2screen",
            row["screen"]["delete_to_pass"],
            "S3screen",
            row["screen"]["cross_block_regression"],
            "removed",
            removed[:5],
            "regressed",
            regressed[:4],
        )


if __name__ == "__main__":
    asyncio.run(main())
