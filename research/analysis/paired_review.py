"""Paired binary endpoints and independent A/B review. No external dependencies."""
from collections import Counter, defaultdict
import csv
import math
import random


def paired(rows, draws=5000, seed=42):
    """Rows are (requirement, model, control, treatment). Uniform weight per requirement."""
    groups, cells, seen = defaultdict(list), Counter(), set()
    for sid, model, a, b in rows:
        if (sid, model) in seen or type(a) is not bool or type(b) is not bool:
            raise ValueError("Duplicate pair or missing/non-binary outcome")
        seen.add((sid, model))
        cells[f"{int(a)}{int(b)}"] += 1
        groups[sid].append(int(b) - int(a))
    if not seen:
        raise ValueError("Empty cohort")
    values = [sum(groups[k]) / len(groups[k]) for k in sorted(groups)]
    n = len(values)
    rng = random.Random(seed)
    boot = sorted(sum(rng.choices(values, k=n)) / n for _ in range(draws))
    result = dict(pairs=len(seen), requirements=n, cells=dict(cells), delta=sum(values)/n,
                  interval=[boot[int(draws*p)] for p in (.025, .975)] if n > 1 else None)
    if len({m for _, m in seen}) == 1:
        w, l = cells["01"], cells["10"]
        result["p_exact"] = min(1.0, 2*sum(math.comb(w+l, i) for i in range(min(w,l)+1))/2**(w+l))
    if n > 1:
        loo = [(sum(values)-x)/(n-1) for x in values]
        result["leave_one_requirement_out"] = [min(loo), max(loo)]
    return result


def holm(pvalues):
    order = sorted(pvalues, key=pvalues.get)
    out, prev = {}, 0.0
    for i, key in enumerate(order):
        if not 0 <= pvalues[key] <= 1:
            raise ValueError("Bad probability")
        prev = max(prev, min(1., (len(order)-i)*pvalues[key]))
        out[key] = prev
    return out


DIMS = ("elements", "relations", "constraints", "behavior")


def read_ratings(path):
    records = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            key = row["id"]
            if not key or key in records or not (row["evidence"] or "").strip():
                raise ValueError(f"Missing ID, duplicate or missing evidence: {key}")
            for d in DIMS:
                if row[d] not in {"A", "B", "mixed", "equal", "unknown", "NA"}:
                    raise ValueError(f"Invalid rating: {key} {d}")
                if row[d] == "unknown" and not (row["uncertainty"] or "").strip():
                    raise ValueError(f"Missing explanation: {key}")
            records[key] = row
    return records


def agreement(left, right, expected):
    ids = set(expected)
    if not ids or ids != left.keys() or ids != right.keys():
        raise ValueError("Incomplete or different review cohorts")
    report = {}
    for dim in DIMS:
        pairs = [(left[k][dim], right[k][dim]) for k in sorted(ids)]
        a, b = (Counter(p[i] for p in pairs) for i in (0, 1))
        po = sum(x == y for x, y in pairs)/len(ids)
        pe = sum(a[k]*b[k] for k in a)/len(ids)**2
        report[dim] = dict(n=len(ids), agreement=po, kappa=(po-pe)/(1-pe) if pe < 1 else None,
                           left=a, right=b, disagreements=sorted(
                               k for k in ids if left[k][dim] != right[k][dim]))
    return report


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path
    parser = argparse.ArgumentParser()
    for arg in ("template", "first", "second"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    if args.first.samefile(args.second):
        parser.error("Require two independent reviews")
    with args.template.open(encoding="utf-8-sig", newline="") as f:
        keys = [r["id"] for r in csv.DictReader(f)]
    if len(set(keys)) != len(keys):
        parser.error("Duplicate review ID")
    print(json.dumps(agreement(read_ratings(args.first), read_ratings(args.second), keys), indent=2))
