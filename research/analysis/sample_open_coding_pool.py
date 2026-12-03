"""Seeded proportional stratification, with one record per independent trajectory."""

from __future__ import annotations

import json
import random
from collections import Counter, defaultdict

from rq1_common import (
    INTERIM,
    OUT,
    SINGLE,
    dump_json,
    dump_jsonl,
    key,
    load_inputs,
    low_recall,
    round_key,
    stratum,
    subset,
)


def stratified_sample(rows, n, seed=42):
    """Largest-remainder allocation; cover all nonempty strata when n permits.

    Lexicographic tie breaking and within-stratum seeded shuffling are explicit.
    Returns an interleaved order, not a grouped-by-stratum coding order.
    """
    rows = sorted(rows, key=key)
    if len({key(r) for r in rows}) != len(rows):
        raise ValueError("Duplicate sampling unit")
    if n > len(rows) or n < 0:
        raise ValueError("Invalid sample size")
    groups = defaultdict(list)
    for row in rows:
        groups[stratum(row)].append(row)
    sizes = {k: len(v) for k, v in groups.items()}
    quotas = {k: 0 for k in groups}
    if n >= len(groups):
        quotas = {k: 1 for k in groups}
    # Sequential proportional deficit; bounded by stratum capacity.
    while sum(quotas.values()) < n:
        options = [k for k in groups if quotas[k] < sizes[k]]
        winner = min(
            options, key=lambda k: (-(n * sizes[k] / len(rows) - quotas[k]), k)
        )
        quotas[winner] += 1
    rng = random.Random(seed)
    selected = {}
    for k in sorted(groups):
        group = list(groups[k])
        rng.shuffle(group)
        selected[k] = group[: quotas[k]]
    # Weighted interleaving spreads each stratum throughout the three batches.
    order = []
    taken = Counter()
    while len(order) < n:
        k = min(
            (k for k in selected if selected[k]),
            key=lambda k: ((taken[k] + 0.5) / quotas[k], rng.random(), k),
        )
        order.append(selected[k].pop())
        taken[k] += 1
    return order


def select_pools(rows):
    explicit_pool = [r for r in rows if r["baseline"] in SINGLE and r["valid"] is False]
    explicit = stratified_sample(explicit_pool, 120)
    silent_pool = [r for r in rows if low_recall(r)]
    silent = stratified_sample(silent_pool, 30)
    degradation = [
        r
        for r in rows
        if r["baseline"] == "vanilla_gcr"
        and (
            r["stability"]["cross_block_regression"] or r["stability"]["delete_to_pass"]
        )
    ]
    return explicit, silent, sorted(degradation, key=key), explicit_pool, silent_pool


def main():
    if (OUT / "BATCH_1_OPEN.json").exists():
        raise RuntimeError("Prospective session already opened; sampled inputs must not be overwritten")
    rows, refs, _ = load_inputs()
    details = json.loads((INTERIM / "triage_details.json").read_text(encoding="utf-8"))
    triage = {d["round_key"]: d for d in details}
    explicit, silent, degradation, explicit_pool, silent_pool = select_pools(rows)
    silent_keys = {key(r) for r in silent}
    degradation_keys = {key(r) for r in degradation}
    records = []

    def enrich(row, pool, batch, memberships):
        ref = refs[row["sample_id"]]
        return {
            "sample_id": row["sample_id"],
            "model": row["model"],
            "baseline": row["baseline"],
            "pool": pool,
            "pool_memberships": memberships,
            "batch": batch,
            "subset": subset(row),
            "difficulty": row["metadata"]["difficulty"],
            "split": "split1_dev_diag",
            "requirement": ref["input"]["requirement_prompt"],
            "reference_source": ref["reference"]["sysml_source"],
            "reference_ast_summary": ref["reference"]["ast_summary"],
            "topology": row["topology"],
            "stability": row["stability"],
            "rounds": row["rounds"],
            "triage": [
                triage[round_key(row, rd)]
                for rd in row["rounds"]
                if round_key(row, rd) in triage
            ],
        }

    for idx, row in enumerate(explicit):
        batch = "batch_1" if idx < 60 else "batch_2" if idx < 90 else "batch_3"
        records.append(enrich(row, "explicit_failure", batch, ["explicit_failure"]))
    for row in silent:
        members = ["silent_omission"] + (
            ["gcr_degradation"] if key(row) in degradation_keys else []
        )
        records.append(enrich(row, "silent_omission", "silent_omission_batch", members))
    for row in degradation:
        if key(row) not in silent_keys:
            records.append(
                enrich(
                    row, "gcr_degradation", "gcr_degradation_batch", ["gcr_degradation"]
                )
            )
    assert len({key(r) for r in records}) == len(records)
    for idx, r in enumerate(records, 1):
        r["annotation_id"] = f"ann_{idx:03d}"
    for batch in (
        "batch_1",
        "batch_2",
        "batch_3",
        "silent_omission_batch",
        "gcr_degradation_batch",
    ):
        dump_jsonl(
            INTERIM / f"{batch}.jsonl", [r for r in records if r["batch"] == batch]
        )
    # The GCR export includes all cases, even if their canonical annotation is in S1.
    dump_jsonl(
        INTERIM / "all_gcr_degradation.jsonl",
        [r for r in records if "gcr_degradation" in r["pool_memberships"]],
    )
    dump_jsonl(INTERIM / "all_samples.jsonl", records)
    manifest = {
        "seed": 42,
        "allocation": "capacity-bounded proportional deficit with stratum coverage and interleaving",
        "explicit_pool_size": len(explicit_pool),
        "silent_pool_size": len(silent_pool),
        "sampled_explicit": len(explicit),
        "sampled_silent": len(silent),
        "gcr_unique_cases": len(degradation),
        "silent_gcr_overlap": len(silent_keys & degradation_keys),
        "cross_block_regression": sum(
            r["stability"]["cross_block_regression"] for r in degradation
        ),
        "delete_to_pass": sum(r["stability"]["delete_to_pass"] for r in degradation),
        "unique_annotations": len(records),
        "selected": [
            {
                k: r[k]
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
            for r in records
        ],
    }
    dump_json(OUT / "SAMPLING_MANIFEST.json", manifest)
    print(json.dumps({k: v for k, v in manifest.items() if k != "selected"}, indent=2))


if __name__ == "__main__":
    main()
