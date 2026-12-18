"""Pair the locked proxy trajectories and report historical starts separately."""

import json
import re
from collections import Counter

from research.analysis.definition_origin import alias_probe
from research.analysis.depth_proxy import LIMIT, PRESETS, READERS, study_schedule
from research.analysis.paired_proxy import ARCHIVE, P, cohort, digest

OUT = P / "proxy_depth10"


def paired(records):
    table = {(r["sample"], r["arm"]): r for r in records}
    if len(table) != len(records):
        raise ValueError("Duplicate trajectory")
    rows = []
    for ext in (False, True):
        for n, case, swap in study_schedule(ext):
            sid = case["sample"]
            row = {"item": n, "sample": sid, "source_model": case["model"], "batch": 1 + int(ext)}
            for arm_id, arm in enumerate(PRESETS):
                r = table.pop((sid, arm))
                if (
                    r["reader"] != READERS[arm_id ^ swap]
                    or not r["start"].startswith(case["start_sha256"])
                    or r["origin"] != case["model"]
                ):
                    raise ValueError("Changed assignment")
                ev = r["events"]
                if not 1 <= len(ev) <= LIMIT or [x["repair"] for x in ev] != list(
                    range(1, len(ev) + 1)
                ):
                    raise ValueError("Incomplete history")
                passes = [x["repair"] for x in ev if x["accepted"] and x["valid"]]
                if passes != ([r["first_pass"]] if r["first_pass"] else []) or (
                    passes and passes[0] != len(ev)
                ):
                    raise ValueError("Inconsistent stop")
                if arm_id and row["source_sha256"] != r["start"]:
                    raise ValueError("Different first draft")
                row["source_sha256"] = r["start"]
                row[arm] = r["first_pass"]
            rows.append(row)
    if table or len({r["sample"] for r in rows}) != len(rows):
        raise ValueError("Extra or repeated task")
    return rows


def summarize():
    records = []
    for batch in (1, 2):
        records.extend(json.loads((OUT / f"trace{batch}.json").read_text(encoding="utf-8")))
    rows = paired(records)
    by_key = {(r["source_model"], r["sample"]): r for r in rows}
    collisions = []
    seen = 0
    for arm, rec in cohort(ARCHIVE):
        if arm != "staged_unclustered":
            continue
        seen += 1
        first = rec["rounds"][0]
        src = first["source"]
        unresolved = {
            m[1]
            for d in first["diagnostics"]
            if (m := re.search(r"Couldn't resolve reference to Type '([^']+)'", d["message"]))
        }
        if unresolved and alias_probe(src, unresolved):
            collisions.append([rec["model"], rec["sample_id"]])
        row = by_key.pop((rec["model"], rec["sample_id"]), None)
        if row is None:
            continue
        if digest(src) != row["source_sha256"]:
            raise ValueError("Archive input drift")
        row["historical_repairs"] = sum(
            a.get("http_attempts", 0) for a in rec["agent_audit"]["round_audits"][1:]
        )
        row["historical_first_pass"] = next(
            (t["round"] - 1 for t in rec["rounds"] if t["valid"]), None
        )
    if by_key or seen != 183:
        raise ValueError("Archive cohort drift")
    curves = {
        k: [sum(r[k] is not None and r[k] <= i for r in rows) for i in range(1, LIMIT + 1)]
        for k in PRESETS
    }
    return {
        "rows": rows,
        "cumulative_pass": curves,
        "attempts": {k: sum(len(r["events"]) for r in records if r["arm"] == k) for k in PRESETS},
        "first_pass_pairs": dict(Counter(str((r[PRESETS[0]], r[PRESETS[1]])) for r in rows)),
        "historical_starts": seen,
        "alias_screen": collisions,
    }


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2, sort_keys=True))
