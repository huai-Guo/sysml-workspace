"""Audit matching scopes, not just sample IDs, on all A1 unmatched-to-valid pairs."""

import argparse
import json
import secrets
import sys
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from pathlib import Path

from research.analysis import rq1_isolation  # noqa: F401
from research.analysis.prepare_joint_review import make_packet
from research.analysis.review_joint_bank import P, read, requirements
from research.analysis.review_joint_candidates import load
from research.thesis_agent.scope_guard import _detect_collapsed_block_bindings
from research.thesis_agent.semantic_checks import extract_semantic_specs


def audit(destination=None):
    bank = read(P / "a1_defect_evolution/defect_transitions_dedup_183.csv")
    focus = {r["group"]: r for r in read(P / "joint_review_v1/a1_binding_review.csv")}
    prompts = requirements()
    docs, _ = load()
    pairs = defaultdict(list)
    counts = defaultdict(Counter)
    items = []
    for r in bank:
        if r["signal"] != "unmatched_blocks" or r["decision"] != "compiled_valid":
            continue
        sid, left, right = r["requirement"], r["before_sha256"], r["after_sha256"]
        group, scope = r["group_id"], r["scope"]
        if group in focus:
            target = focus[group]
            if (sid, left, right) != (target["requirement"], target["before"], target["after"]):
                raise ValueError("A1 source mismatch")
        pairs[sid, left, right].append(group)
        hit = _detect_collapsed_block_bindings(docs[left], docs[right]).get(scope)
        category = "binding_review" if group in focus else "other_unmatched"
        counts[category]["groups"] += 1
        counts[category]["scope_hits"] += int(bool(hit))
        items.append(
            {
                "group": group,
                "sample": sid,
                "scope": scope,
                "category": category,
                "advisory": bool(hit),
                "witness": hit.get("witness_status") if hit else None,
                "auto_spec_ids": [s["id"] for s in extract_semantic_specs(prompts[sid])],
            }
        )
    if (len(items), len(pairs), len(focus)) != (26, 20, 11) or not focus.keys() <= {
        i["group"] for i in items
    }:
        raise ValueError("Unexpected A1 review cohort")
    if destination is not None:
        with redirect_stdout(sys.stderr):
            make_packet(destination, docs, prompts, pairs, seed=secrets.randbits(256))
    return {"counts": counts, "unique_source_pairs": len(pairs), "items": items}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--packet", type=Path, help="New private directory for two reviewers and a separate key"
    )
    args = parser.parse_args()
    print(json.dumps(audit(args.packet), sort_keys=True, indent=2))
