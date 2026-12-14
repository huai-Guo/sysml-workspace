"""Fixed synthetic contrasts with Pilot, not estimates of natural error prevalence."""
import asyncio
from collections import Counter
import json

from research.analysis import rq1_isolation  # noqa: F401
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned
from research.thesis_agent.retention import compare_evidence
from research.thesis_agent.scope_guard import build_candidate_snapshot, evaluate_candidate_acceptance
from sysml_workspace.parser import PilotSubprocessValidator


def contrasts():
    for owner, high, low in (("Tank", "ceiling", "floor"), ("Battery", "maximum", "minimum"),
                             ("Queue", "capacity", "reserve")):
        base = ("package Example { private import ScalarValues::*; part def " + owner +
                " { attribute " + high + " : Integer; attribute " + low + " : Integer; ")
        end = "} }"
        def constraint(op):
            return base + "assert constraint { " + op + " } " + end
        req = f"In {owner}, {high} must exceed {low}."
        direct = constraint(f"{high} > {low}")
        reverse = constraint(f"{high} < {low}")
        yield owner, "equivalent", req, direct, constraint(f"{low} < {high}"), "preserved"
        yield owner, "reverse", req, direct, reverse, "loss"
        yield owner, "weaken", req, direct, constraint(f"{high} >= {low}"), "loss"
        yield owner, "remove", req, direct, base + end, "loss"
        yield owner, "restore", req, base + end, direct, "gain"
        yield owner, "comment", req, direct, base + f"doc /* {high} > {low} */ " + end, "at_risk"
        attr = f"A part {owner} declares an integer attribute {low}."
        moved = base.replace("attribute " + low, "} part def Other { attribute " + low) + end
        yield owner, "move_owner", attr, base + end, moved, "loss"
        yield owner, "noop", attr, base + end, base + end, "preserved"
        yield owner, "unsupported", "Provide adequate headroom.", direct, reverse, "unknown_after"
    req = "States: idle, active, and done. From idle, the system can either move to active or go to done."
    flow = ("package Activity { action def Cycle { action idle; action active; action done;"
            " first idle; then active; then done; ")
    both, one = flow + "then idle; then done; } }", flow + "} }"
    yield "Cycle", "remove_option", req, both, one, "loss"
    yield "Cycle", "restore_option", req, one, both, "gain"


async def run():
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=90)
    cache, rows = {}, []
    try:
        await pilot.warmup()
        for domain, edit, req, before, after, expected in contrasts():
            for src in (before, after):
                if src not in cache:
                    val = await compile_pinned(pilot, src)
                    if not val.valid:
                        raise ValueError((domain, edit, val.diagnostics))
                    cache[src] = build_candidate_snapshot(round_idx=1, source=src, extracted_ok=True,
                                                           truncated=False, val_result=val)
            a, b = cache[before], cache[after]
            evidence = compare_evidence(req, a, b)
            events = [k for k in ("loss", "gain", "preserved", "at_risk") if evidence[k]]
            found = next((k for k in ("loss", "gain", "at_risk", "preserved") if evidence[k]), "unknown_after")
            if expected != found or (not events and not evidence["unknown_after"]):
                raise ValueError((domain, edit, expected, evidence))
            result = evaluate_candidate_acceptance(best=a, cand=b, route_info={},
                                                    config=ThesisAgentConfig(controlled_v2=True))
            rows.append(dict(domain=domain, edit=edit, expected=expected, observed=found,
                             projections=events, count_guard_fired=result["reason"] == "content_deletion_guard",
                             before=a.source_sha256, after=b.source_sha256))
    finally:
        await pilot.aclose()
    return dict(pilot="0.63.1", unique_sources=len(cache), contrasts=len(rows),
                expected_events=Counter(r["expected"] for r in rows),
                count_flags_on_loss=sum(r["count_guard_fired"] for r in rows if r["expected"] == "loss"),
                rows=rows)


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run()), indent=2))
