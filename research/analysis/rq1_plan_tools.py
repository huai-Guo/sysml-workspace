"""Materialize explicitly selected local substitutions; does not infer root labels."""

import json
import re

from code_rq1_batch import open_batch, transform
from rq1_common import OUT, dump_json


def edit(batch, cases):
    assert not (OUT / f"BATCH_{batch}_SEAL.json").exists(), (
        "Sealed review plans are immutable"
    )
    path = OUT / f"BATCH_{batch}_PLANS.json"
    plans = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for row in open_batch(batch):
        aid = row["annotation_id"]
        rd = row["rounds"][0]
        source = rd.get("source") or ""
        if aid not in plans:
            truncated = bool(rd["llm"]["truncated"])
            codes = (
                ["C1.1"]
                if truncated or not source
                else ["C1.2"]
                if any(d["kind"] == "syntax" for d in rd["diagnostics"])
                else []
            )
            plans[aid] = {
                "codes": codes,
                "note": "Explicit output-budget/empty-extraction evidence; no continuation or repair invented."
                if codes == ["C1.1"]
                else "Source and diagnostic window reviewed. Local probe addresses the recorded blocking construct; residual errors and unsuccessful attempts retained. Downstream errors under syntax blockage are not additional original roots.",
                "operations": [],
            }
        plan = plans[aid]
        current = source
        for op in plan["operations"]:
            current = transform(current, op)
        for old, new in cases.get(aid, []):
            count = current.count(old)
            assert count > 0, (aid, old)
            op = {"kind": "literal", "old": old, "new": new, "count": count}
            plan["operations"].append(op)
            current = transform(current, op)
    dump_json(path, plans)


def syntax_probes(batch):
    assert not (OUT / f"BATCH_{batch}_SEAL.json").exists(), (
        "Sealed review plans are immutable"
    )
    path = OUT / f"BATCH_{batch}_PLANS.json"
    plans = json.loads(path.read_text(encoding="utf-8"))
    for row in open_batch(batch):
        aid = row["annotation_id"]
        rd = row["rounds"][0]
        s = rd.get("source") or ""
        plan = plans[aid]
        if not s or rd["llm"]["truncated"]:
            continue
        for op in plan["operations"]:
            s = transform(s, op)
        # These are exact, source-dependent lexical repairs, never model regeneration.
        for pattern, replacement in [
            (r"^(\s*)import\s+", r"\1private import "),
            (r"\balias (\w+) = ", r"alias \1 for "),
            (r"\bverification case\b", "verification"),
            (r"\bassociation def\b", "connection def"),
            (r"\bcomposite part\b", "part"),
            (r"\bsuccession (?!first\b)([\w.]+) then ", r"first \1 then "),
        ]:
            after, count = re.subn(pattern, replacement, s, flags=re.MULTILINE)
            if count:
                plan["operations"].append(
                    {
                        "kind": "regex",
                        "pattern": pattern,
                        "replacement": replacement,
                        "count": count,
                    }
                )
                s = after
    dump_json(path, plans)
