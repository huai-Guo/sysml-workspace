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

    # Family 1: Ownership & direct containment (equivalent/renamed, true loss, unlocatable)
    own_req = "Component Hub exposes port linkPort of type LinkPort."
    own_base = "package Own { port def LinkPort; part def Hub { port linkPort : LinkPort; } }"
    own_renamed = "package Own { port def LinkPort; part def Hub { port altPort : LinkPort; } }"
    own_deleted = "package Own { port def LinkPort; part def Hub { } }"
    own_ambig = (
        "package Own { port def LinkPort; "
        "package A { part def Hub { port linkPort : LinkPort; } } "
        "package B { part def Hub { port linkPort : LinkPort; } } }"
    )
    yield "Ownership", "noop", own_req, own_base, own_base, "preserved"
    yield "Ownership", "renamed_same_type", own_req, own_base, own_renamed, "at_risk"
    yield "Ownership", "delete_member", own_req, own_base, own_deleted, "loss"
    yield "Ownership", "ambiguous_owner", own_req, own_ambig, own_ambig, "unknown_after"

    # Family 2: Endpoints & multiplicities (equivalent [*], wrong bound, reversed flow, ambiguous)
    mult_req = "Assembly contains zero or more slots."
    mult_0star = "package Mult { part def Slot; part def Assembly { part slots : Slot [0..*]; } }"
    mult_star = "package Mult { part def Slot; part def Assembly { part slots : Slot [*]; } }"
    mult_one = "package Mult { part def Slot; part def Assembly { part slots : Slot [1]; } }"
    mult_ambig = (
        "package Mult { part def Slot; "
        "part def A { part slots : Slot [0..*]; } "
        "part def B { part slots : Slot [0..*]; } }"
    )
    yield "Multiplicity", "equivalent_star", mult_req, mult_0star, mult_star, "preserved"
    yield "Multiplicity", "wrong_bound", mult_req, mult_0star, mult_one, "loss"
    yield "Multiplicity", "ambiguous_feature", mult_req, mult_ambig, mult_ambig, "unknown_after"

    flow_req = "Signal flows from srcPort to dstPort."
    flow_hdr = (
        "package FlowEx { item def Sig; port def P { out item s : Sig; } "
        "part def Net { part a { port srcPort : P; } part b { port dstPort : ~P; } "
    )
    flow_ok = flow_hdr + "flow from a.srcPort.s to b.dstPort.s; } }"
    flow_rev = flow_hdr + "flow from b.dstPort.s to a.srcPort.s; } }"
    yield "Endpoints", "reversed_flow", flow_req, flow_ok, flow_rev, "loss"

    # Family 3: Direction & port conjugation (preserved, drop ~, manual custom port, flip in/out)
    conj_req = "Component Sink exposes port rx typed as a mating reversed LinkPort."
    conj_ok = "package Conj { port def LinkPort; part def Sink { port rx : ~LinkPort; } }"
    conj_drop = "package Conj { port def LinkPort; part def Sink { port rx : LinkPort; } }"
    conj_custom = "package Conj { port def LinkPort; port def RevPort; part def Sink { port rx : RevPort; } }"
    yield "Direction", "conjugation_noop", conj_req, conj_ok, conj_ok, "preserved"
    yield "Direction", "conjugation_drop_tilde", conj_req, conj_ok, conj_drop, "loss"
    yield "Direction", "conjugation_custom_port", conj_req, conj_ok, conj_custom, "at_risk"

    dir_req = "Port def OutP declares an output item sig."
    dir_ok = "package DirEx { item def Sig; port def OutP { out item sig : Sig; } }"
    dir_flip = "package DirEx { item def Sig; port def OutP { in item sig : Sig; } }"
    yield "Direction", "flip_out_to_in", dir_req, dir_ok, dir_flip, "loss"

    # Family 4: Constraint enforcement (flipped equivalent, unasserted, contradictory, named assert)
    c_req = "In Car, mass must be less than or equal to massLimit."
    c_hdr = (
        "package Cons { private import ScalarValues::*; "
        "part def Car { attribute mass : Real; attribute massLimit : Real; "
    )
    c_ok = c_hdr + "assert constraint { mass <= massLimit } } }"
    c_flip = c_hdr + "assert constraint { massLimit >= mass } } }"
    c_unassert = c_hdr + "constraint { mass <= massLimit } } }"
    c_contra = c_hdr + "assert constraint { mass > massLimit } } }"
    yield "Constraint", "equivalent_flip", c_req, c_ok, c_flip, "preserved"
    yield "Constraint", "downgrade_unasserted", c_req, c_ok, c_unassert, "loss"
    yield "Constraint", "contradictory_op", c_req, c_ok, c_contra, "loss"

    named_c_req = "In Car, assert MassRule."
    nc_ok = c_hdr + "assert constraint MassRule { mass <= massLimit } } }"
    nc_unassert = c_hdr + "constraint MassRule { mass <= massLimit } } }"
    yield "Constraint", "named_assert_downgrade", named_c_req, nc_ok, nc_unassert, "loss"

    # Family 5: StateDefinition next-state transitions (renamed trans, remove, restore, inherited open)
    sm_hdr = "package SM { state def Machine { state idle; state active; state done; "
    sm_both = sm_hdr + "transition t1 first idle then active; transition t2 first idle then done; } }"
    sm_renamed = sm_hdr + "transition trA first idle then active; transition trB first idle then done; } }"
    sm_one = sm_hdr + "transition t1 first idle then active; } }"
    sm_inherited = (
        "package SM { state def Base { state idle; state done; transition tb first idle then done; } "
        "state def Machine :> Base { state idle; state active; state done; "
        "transition t1 first idle then active; } }"
    )
    yield "StateMachine", "rename_transitions", req, sm_both, sm_renamed, "preserved"
    yield "StateMachine", "remove_transition", req, sm_both, sm_one, "loss"
    yield "StateMachine", "restore_transition", req, sm_one, sm_both, "gain"
    yield "StateMachine", "inherited_open_machine", req, sm_both, sm_inherited, "at_risk"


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
