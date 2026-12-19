"""Conservative two-reviewer comparison against the retained historical model."""

from __future__ import annotations

import json
from collections import Counter

from research.analysis.recovery_panel import METHODS, ROOT

ARMS = (*METHODS, "intersection", "unanimous")


def read(name):
    return json.loads((ROOT / name).read_text())


def judged(prefix=""):
    pairs = {}
    for who in "UV":
        mapping = read(prefix + who + ".map")
        votes = read(prefix + who + ".json")
        assert len(votes) == len(mapping) and set(mapping) == {v["id"] for v in votes}
        for vote in votes:
            m = mapping[vote["id"]]
            verdict = vote["verdict"]
            assert (
                verdict in ("A", "B", "mixed", "unknown", "equal")
                and vote["reason"].strip()
            )
            v = (
                ("gain" if verdict == m["new"] else "loss")
                if verdict in ("A", "B")
                else verdict
            )
            cell = pairs.setdefault(m["ticket"], {})
            assert who not in cell
            cell[who] = v
    for cell in pairs.values():
        cell["decision"] = cell["U"] if cell["U"] == cell["V"] else "disagree"
    return pairs


def summary():
    rows = read("results.json")
    real = [r for r in rows if r["set"] == "H"]
    synthetic = [r for r in rows if r["set"] != "H"]
    assert (len(real), len(synthetic)) == (21, 24)
    pairs = judged()
    assert {
        o["ticket"] for r in real for o in r["outputs"].values() if "ticket" in o
    } == set(pairs)
    report = {
        "tickets": len(pairs),
        "agreement": sum(v["U"] == v["V"] for v in pairs.values()),
        "synthetic": {},
        "history": {},
        "alarm": {},
        "judged": pairs,
    }
    for name in synthetic[0]["outputs"]:
        report["synthetic"][name] = {
            label: sum(
                r["outputs"][name]["correct"] for r in synthetic if r["label"] == label
            )
            for label in ("repair", "control")
        }
    for name in METHODS:
        report["alarm"][name] = {
            label: sum(
                r["replies"][name]["loss"] is True for r in real if r["label"] == label
            )
            for label in ("loss", "gain", "other", "invalid")
        }
    for name in ARMS:
        arm = {}
        counts = Counter()
        for r in real:
            out = r["outputs"][name]
            if out["changed"]:
                vote = pairs[out["ticket"]]
                result = vote["decision"]
            else:
                vote = {}
                result = "fallback" if not out["valid"] else "unchanged"
            counts[result] += 1
            arm[r["n"]] = {"sample": r["sample"], "outcome": result, **vote}
        report["history"][name] = {
            "counts": counts,
            "distinct_gains": sorted(
                {v["sample"] for v in arm.values() if v["outcome"] == "gain"}
            ),
            "any_concern": sum(
                any(v.get(j) in {"mixed", "loss"} for j in "UV") for v in arm.values()
            ),
            "rows": arm,
        }
    return report


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2, sort_keys=True))


def replication_summary():
    import math

    rows = read("replication/results.json")
    pairs = judged("replication/")
    assert len(rows) == len({r["sample"] for r in rows}) == 24
    assert set(pairs) == {
        o["ticket"] for r in rows for o in r["outputs"].values() if "ticket" in o
    }
    stats = {
        "tickets": len(pairs),
        "agreement": sum(x["U"] == x["V"] for x in pairs.values()),
        "judged": pairs,
    }
    for method in ["single", "history"]:
        scores = {}
        for row in rows:
            out = row["outputs"][method]
            if out.get("format_error"):
                verdict = "format_error"
            elif not out["valid"]:
                verdict = "fallback"
            elif not out["changed"]:
                verdict = "unchanged"
            else:
                verdict = pairs[out["ticket"]]["decision"]
            scores[row["n"]] = verdict
        counts = Counter(scores.values())
        stats[method] = {
            "counts": counts,
            "results": scores,
            "flagged": sum(r["outputs"][method]["loss"] is True for r in rows)
            if method == "history"
            else None,
            "gains_without_alarm": sum(
                scores[r["n"]] == "gain" and r["outputs"][method]["loss"] is False
                for r in rows
            )
            if method == "history"
            else None,
            "any_concern": sum(
                any(
                    pairs.get(r["outputs"][method].get("ticket"), {}).get(j)
                    in ("mixed", "loss")
                    for j in "UV"
                )
                for r in rows
            ),
        }
    c = Counter()
    for row in rows:
        a, b = (stats[m]["results"][row["n"]] == "gain" for m in ["history", "single"])
        c[
            "both"
            if a and b
            else "history_only"
            if a
            else "single_only"
            if b
            else "neither"
        ] += 1
    x, y = c["history_only"], c["single_only"]
    stats.update(
        paired=c,
        exact_p=min(
            1, 2 * sum(math.comb(x + y, i) for i in range(min(x, y) + 1)) / 2 ** (x + y)
        ),
    )
    return stats
