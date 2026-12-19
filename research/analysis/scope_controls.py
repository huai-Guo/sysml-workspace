"""Deterministic counterfactuals on already submitted answers, without new model calls."""

import asyncio
import json
import re

from research.analysis.paired_proxy import (
    TOOLING,
    PilotSubprocessValidator,
    compile_pinned,
    digest,
    extract_sysml_source,
)
from research.analysis.scope_trial import CFG, HOME, TASKS, apply, inputs
from research.analysis.targeted_scope import flow_slot
from research.thesis_agent.patch_engine import (
    _strip_comments_and_strings,
    build_authorization_plan,
    verify_candidate_boundaries,
)


def raw(reader, num):
    source, ok = extract_sysml_source(
        (TASKS.parent / reader / f"{reader}-{num}.reply").read_text()
    )
    if not ok:
        raise ValueError("Not a full-file submission")
    return source


async def audit():
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    root = HOME / "research/results/phase3_thesis_agent"
    rows = []
    try:
        req, src, _ = inputs("12")
        first = await compile_pinned(pilot, src)
        plan = build_authorization_plan(source=src, val_result=first, config=CFG)
        slot = flow_slot(
            src,
            req,
            {(d.line, d.message) for d in first.diagnostics if d.severity == "error"},
            plan,
        )
        candidates = {}
        for reader in "XY":
            orig = raw(reader, "12")
            direct = slot.restore(orig)
            candidates.update(
                {
                    reader + "_returned": orig,
                    reader + "_restored": direct,
                    reader + "_declared": slot.insert(direct),
                }
            )
        good = apply(src, json.loads((root / "scope_trial/L/12-01.json").read_text()))
        candidates.update(
            {
                "new_full": good,
                "new_without_slot": good.replace(slot.insertion, ""),
                "new_short_with_slot": good.replace("to a1.aa.receiver;", "to a1.aa;"),
                "new_wrong_relation": good.replace("succession flow", "flow"),
                "new_changed_locked": good.replace(
                    "accept S;", "accept S; /* altered */"
                ),
                "new_unrelated_edit": good.replace(
                    "attribute z : Integer;", "attribute z : Real;"
                ),
            }
        )
        for name, source in candidates.items():
            v = await compile_pinned(pilot, source)
            allowed = verify_candidate_boundaries(src, source, plan)[0]
            extended = allowed or slot.permits(src, source, plan)
            target = slot.verify(source, v)
            rows.append(
                {
                    "variant": name,
                    "sha256": digest(source),
                    "strict": allowed,
                    "extended": extended,
                    "compiled": v.valid,
                    "target": target,
                    "accepted": bool(v.valid and extended and target == "match"),
                    "errors": [
                        d.message for d in v.diagnostics if d.severity == "error"
                    ],
                }
            )
        original = (
            (TASKS / "X-03.txt")
            .read_text()
            .split("Current SysML v2 source:\n```sysml\n")[1]
            .split("\n```")[0]
        )
        old = [
            t
            for t in json.loads((root / "proxy_depth10/trace1.json").read_text())
            if t["sample"].endswith("_079")
        ]
        constraints = {
            "start": digest(original),
            "lexical_assertions_start": len(
                re.findall(
                    r"\bassert\s+constraint\b", _strip_comments_and_strings(original)
                )
            ),
            "returned": [],
        }
        if len(old) != 2 or any(t["start"] != digest(original) for t in old):
            raise ValueError("wrong starting source")
        for reader in "XY":
            src79 = raw(reader, "03")
            v = await compile_pinned(pilot, src79)
            if not v.valid:
                raise ValueError("invalid constraint comparison")
            named = {
                e["qualified_name"]: e["kind"]
                for e in v.semantic_model["entities"]
                if e.get("qualified_name")
                and e["kind"] in ("ConstraintUsage", "AssertConstraintUsage")
            }
            constraints["returned"].append(
                {
                    "reader": reader,
                    "sha256": digest(src79),
                    "named": named,
                    "same_previous_first": [
                        t["arm"] for t in old if t["events"][0]["kept"] == digest(src79)
                    ],
                }
            )
        return {"controls": rows, "constraints": constraints}
    finally:
        await pilot.aclose()


if __name__ == "__main__":
    print(json.dumps(asyncio.run(audit()), indent=2, sort_keys=True))
