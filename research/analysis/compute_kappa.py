"""Agreement on actual independent ratings; no rating generation or imputation.

Example: python research/analysis/compute_kappa.py --coder1 ...jsonl --coder2 ...csv
Undefined kappa (chance agreement=1) is null, including in bootstrap resamples.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
from collections import Counter
from pathlib import Path

from rq1_common import OUT, dump_json, load_jsonl


def cohen_kappa(a, b):
    if len(a) != len(b) or not a:
        raise ValueError("Nonempty equally-sized ratings required")
    n = len(a)
    ca, cb = Counter(a), Counter(b)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum(ca[k] * cb[k] for k in ca.keys() | cb.keys()) / (n * n)
    return (
        None
        if math.isclose(pe, 1.0, rel_tol=0.0, abs_tol=1e-15)
        else (po - pe) / (1 - pe)
    )


def percentile(values, p):
    vals = sorted(values)
    pos = (len(vals) - 1) * p
    lo = int(pos)
    hi = min(lo + 1, len(vals) - 1)
    return vals[lo] + (vals[hi] - vals[lo]) * (pos - lo)


def paired_bootstrap(a, b, repetitions=2000, seed=42):
    if repetitions < 2:
        raise ValueError("At least two bootstrap repetitions required")
    rng = random.Random(seed)
    values = []
    for _ in range(repetitions):
        idx = [rng.randrange(len(a)) for _ in a]
        k = cohen_kappa([a[i] for i in idx], [b[i] for i in idx])
        if k is not None:
            values.append(k)
    return {
        "method": "paired nonparametric percentile bootstrap",
        "seed": seed,
        "repetitions": repetitions,
        "defined_resamples": len(values),
        "undefined_resamples": repetitions - len(values),
        "ci95": [percentile(values, 0.025), percentile(values, 0.975)]
        if values
        else None,
        "standard_error": statistics.stdev(values) if len(values) > 1 else None,
        "caution": "Conditional on this stratified convenience sample; not population-level causal uncertainty.",
    }


def agreement(rows, codes, repetitions=2000):
    if not rows:
        raise ValueError("No matched independent annotations")
    a = [r["coder1_primary"] for r in rows]
    b = [r["coder2_primary"] for r in rows]
    per_class = {}
    for code in codes:
        aa = [code in r["coder1_all"] for r in rows]
        bb = [code in r["coder2_all"] for r in rows]
        per_class[code] = {
            "kappa": cohen_kappa(aa, bb),
            "coder1_positive": sum(aa),
            "coder2_positive": sum(bb),
            "observed_agreement": sum(x == y for x, y in zip(aa, bb)) / len(rows),
        }
    disagreements = [
        r
        for r in rows
        if r["coder1_primary"] != r["coder2_primary"]
        or set(r["coder1_all"]) != set(r["coder2_all"])
    ]
    return {
        "n": len(rows),
        "primary_kappa": cohen_kappa(a, b),
        "primary_observed_agreement": sum(x == y for x, y in zip(a, b)) / len(a),
        "primary_uncertainty": paired_bootstrap(a, b, repetitions),
        "per_class_binary": per_class,
        "mean_multilabel_jaccard": sum(
            len(set(r["coder1_all"]) & set(r["coder2_all"]))
            / len(set(r["coder1_all"]) | set(r["coder2_all"]))
            for r in rows
        )
        / len(rows),
        "disagreements": disagreements,
    }


def read_ratings(coder1, coder2, codes, blind_key=None):
    first = {r["annotation_id"]: r for r in coder1}
    if len(first) != len(coder1):
        raise ValueError("Duplicate Coder 1 IDs")
    mapping = blind_key or {}
    matched, seen = [], set()
    with Path(coder2).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"annotation_id", "coder2_primary_code", "coder2_all_codes"}
        if not required <= set(reader.fieldnames or []):
            raise ValueError("Missing Coder 2 CSV columns")
        for row in reader:
            public_id = row["annotation_id"].strip()
            rid = mapping.get(public_id, public_id)
            if rid not in first or rid in seen:
                raise ValueError(f"Unknown or duplicate annotation: {public_id}")
            if public_id.startswith("blind_") and public_id not in mapping:
                raise ValueError("Blind ID requires the private join key")
            seen.add(rid)
            primary = row["coder2_primary_code"].strip()
            raw = row["coder2_all_codes"].strip()
            if not primary or not raw:
                raise ValueError(
                    f"Unfilled independent annotation: {public_id}; no imputation permitted"
                )
            all_codes = (
                json.loads(raw)
                if raw.startswith("[")
                else [x.strip() for x in raw.split(";") if x.strip()]
            )
            if (
                not isinstance(all_codes, list)
                or not all_codes
                or any(not isinstance(x, str) for x in all_codes)
            ):
                raise ValueError(f"Invalid multi-label value: {public_id}")
            if len(all_codes) != len(set(all_codes)) or not set(all_codes) <= set(
                codes
            ):
                raise ValueError(f"Unknown or duplicate codes: {public_id}")
            if primary != all_codes[0]:
                raise ValueError(f"Primary must be first multi-label code: {public_id}")
            r = first[rid]
            # Direct-ID files may include metadata; reject mismatches if supplied.
            if public_id == rid:
                for col in ("sample_id", "model", "baseline"):
                    if row.get(col) and row[col] != r[col]:
                        raise ValueError(f"Metadata mismatch: {public_id}/{col}")
            matched.append(
                {
                    "annotation_id": rid,
                    "blind_id": public_id,
                    "coder1_primary": r["primary_root_cause"],
                    "coder2_primary": primary,
                    "coder1_all": r["all_root_causes"],
                    "coder2_all": all_codes,
                    "coder2_notes": row.get("coder2_notes", ""),
                }
            )
    if mapping and set(mapping) != {r["blind_id"] for r in matched}:
        raise ValueError("All 30 expected blind cases must be filled exactly once")
    return matched


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--coder1", required=True, type=Path)
    ap.add_argument("--coder2", required=True, type=Path)
    ap.add_argument("--codebook", type=Path, default=OUT / "CODEBOOK_FINAL.json")
    ap.add_argument("--blind-key", type=Path)
    ap.add_argument("--output", type=Path)
    ap.add_argument("--bootstrap", type=int, default=2000)
    args = ap.parse_args()
    codebook = json.loads(args.codebook.read_text(encoding="utf-8"))
    codes = [c["code"] for c in codebook["codes"]]
    mapping = (
        json.loads(args.blind_key.read_text(encoding="utf-8"))
        if args.blind_key
        else None
    )
    try:
        pairs = read_ratings(load_jsonl(args.coder1), args.coder2, codes, mapping)
        result = agreement(pairs, codes, args.bootstrap)
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        ap.error(str(exc))
    if args.output:
        dump_json(args.output, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
