"""Measure eligibility on historical dev starts only. Never use generation outcomes to grant authority."""

from __future__ import annotations

import asyncio
import json
from collections import Counter

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.paired_proxy import ARCHIVE, cohort, digest, requirements
from research.analysis.scope_trial import (
    CFG,
    TOOLING,
    build_authorization_plan,
    compile_pinned,
)
from research.analysis.targeted_scope import alias_edit, alias_proof, flow_slot
from research.thesis_agent.patch_engine import verify_candidate_boundaries
from research.thesis_agent.semantic_checks import extract_semantic_specs


def errors(v):
    return {(d.line, d.message) for d in v.diagnostics if d.severity == "error"}


async def screen():
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    reqs = requirements()
    rows = []
    seen = set()
    try:
        for arm, record in cohort(ARCHIVE):
            if arm != "staged_unclustered":
                continue
            sid = record["sample_id"]
            r = record["rounds"][0]
            source = r["source"]
            model = record["model"]
            if (model, sid) in seen or r["valid"]:
                raise ValueError("unexpected dev start")
            seen.add((model, sid))
            req = reqs[sid]
            old = {
                (d.get("line"), d["message"])
                for d in r["diagnostics"]
                if d["severity"] == "error"
            }
            flow = any(
                spec.get("kind") == "FlowUsage"
                and "." in spec["endpoints"][1]
                and any(
                    msg
                    == f"Couldn't resolve reference to Feature '{spec['endpoints'][1].split('.')[-1]}'."
                    for _, msg in old
                )
                for spec in extract_semantic_specs(req)
            )
            possible_alias = alias_edit(source, old, {"scope_enforced": True})
            if not (flow or possible_alias):
                continue
            v = await compile_pinned(pilot, source)
            plan = build_authorization_plan(source=source, val_result=v, config=CFG)
            slot = flow_slot(source, req, errors(v), plan)
            alias = alias_edit(source, errors(v), plan)
            edit = slot.insert(source) if slot else alias
            row = {
                "sample": sid,
                "model": model,
                "start": digest(source),
                "flow_screen": flow,
                "alias_screen": bool(possible_alias),
                "scoped": bool(plan["scope_enforced"]),
                "proposal": ("flow" if slot else "alias" if alias else None),
            }
            if edit:
                revised = await compile_pinned(pilot, edit)
                before = Counter(
                    d.message for d in v.diagnostics if d.severity == "error"
                )
                after = Counter(
                    d.message for d in revised.diagnostics if d.severity == "error"
                )
                row.update(
                    original=sum(before.values()),
                    remaining=sum(after.values()),
                    added=sorted((after - before).elements()),
                    removed=sorted((before - after).elements()),
                    compiled=revised.valid,
                    old_permission=verify_candidate_boundaries(source, edit, plan)[0],
                    proof=slot.permits(source, edit, plan)
                    if slot
                    else alias_proof(source, edit),
                    candidate=digest(edit),
                )
            rows.append(row)
    finally:
        await pilot.aclose()
    if len(seen) != 183:
        raise ValueError("cohort drift")
    return {
        "starts": len(seen),
        "distinct_requirements": len({sid for _, sid in seen}),
        "screened": rows,
    }


if __name__ == "__main__":
    print(json.dumps(asyncio.run(screen()), indent=2, sort_keys=True))
