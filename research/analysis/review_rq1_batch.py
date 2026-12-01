import argparse
import json

from code_rq1_batch import open_batch
from rq1_common import OUT

p = argparse.ArgumentParser()
p.add_argument("batch", type=int)
p.add_argument("start", type=int)
p.add_argument("end", type=int)
a = p.parse_args()
ep = OUT / f"BATCH_{a.batch}_EVIDENCE.json"
ev = json.loads(ep.read_text(encoding="utf-8")) if ep.exists() else {}
for row in open_batch(a.batch)[a.start : a.end]:
    r = row["rounds"][0]
    aid = row["annotation_id"]
    record = ev.get(aid)
    s = record["final_source"] if record else r.get("source") or ""
    lines = s.splitlines()
    print(
        "\n",
        aid,
        "lines",
        len(lines),
        "trunc",
        r["llm"]["truncated"],
        "codes",
        record.get("candidate_codes") if record else "",
        "valid",
        record["final"]["valid"] if record else False,
    )
    if r["llm"]["truncated"] or not s:
        continue
    ds = record["final"]["diagnostics"] if record else r["diagnostics"]
    seen = set()
    counts = {"syntax": 0, "semantic": 0}
    for d in ds:
        if d["severity"] != "error":
            continue
        k = (d["kind"], d["message"])
        if k in seen:
            continue
        seen.add(k)
        counts[d["kind"]] = counts.get(d["kind"], 0) + 1
        if counts[d["kind"]] > 6:
            continue
        n = d.get("line") or 1
        print(n, d["kind"], d["message"], "|", " / ".join(lines[max(0, n - 2) : n + 1]))
