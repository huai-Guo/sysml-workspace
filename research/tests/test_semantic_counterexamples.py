"""Fixed Stage 3 semantic positive/negative counterexample suite (Pilot 0.63.1).

Covers:
1. Relation kind, participants, roles & direction (bind vs allocate, flow vs connect).
2. Constraint subject, operator, value, unit, multiplicity & legal relocation.
3. Action/calc invocation vs inline arithmetic, action ordering & state triggers.
4. Renaming, nesting, same-name shadowing, declaration order & pre-existing vs new conflicts.
"""

from __future__ import annotations

from research.tests.test_fidelity import check_with_pilot
from research.thesis_agent.semantic_checks import (
    compare_semantic_reports,
    evaluate_semantic_specs,
    extract_semantic_specs,
)


def test_binding_allocation_and_flow_connection_counterexamples():
    async def verify(compile_source, pilot):
        base = """package LinkLab {
          part def Logical { part comp; }
          part def Physical {
            part asm { part elem; }
          }
          part l : Logical;
          part p : Physical {
            bind l.comp = asm.elem;
          }
          allocate l to p;
          item def Signal;
          port def OutP { out item s : Signal; }
          port def InP { in item s : Signal; }
          part def Sensor { port outPort : OutP; }
          part def Controller { port inPort : InP; }
          part sensor : Sensor;
          part controller : Controller;
          flow from sensor.outPort.s to controller.inPort.s;
        }"""
        specs = [
            {
                "id": "internal_bind",
                "family": "relation",
                "scope": "p",
                "kind": "BindingConnectorAsUsage",
                "endpoints": ("l.comp", "asm.elem"),
            },
            {
                "id": "top_alloc",
                "family": "relation",
                "scope": "LinkLab",
                "kind": "AllocationUsage",
                "endpoints": ("l", "p"),
            },
            {
                "id": "signal_flow",
                "family": "relation",
                "scope": "LinkLab",
                "kind": "FlowUsage",
                "endpoints": ("sensor.outPort.s", "controller.inPort.s"),
            },
        ]

        good = evaluate_semantic_specs(specs, await compile_source(base))
        assert good["counts"] == {"satisfied": 3, "conflict": 0, "unknown": 0}

        # Symmetric bind operand reversal is equivalent -> still satisfied
        swapped_bind = base.replace(
            "bind l.comp = asm.elem;", "bind asm.elem = l.comp;"
        )
        assert (
            evaluate_semantic_specs(specs, await compile_source(swapped_bind))[
                "counts"
            ]["satisfied"]
            == 3
        )

        # Counterexample 1: allocation replaces binding on identical endpoints inside p
        alloc_instead = base.replace(
            "bind l.comp = asm.elem;", "allocate l.comp to asm.elem;"
        )
        rep_alloc = evaluate_semantic_specs(specs, await compile_source(alloc_instead))
        by_id = {r["spec_id"]: r for r in rep_alloc["results"]}
        assert by_id["internal_bind"]["status"] == "conflict"
        assert by_id["internal_bind"]["reason"] == "allocation_replaces_binding"

        # Counterexample 2: binding replaces allocation & reversed allocation direction
        bind_instead = base.replace("allocate l to p;", "bind l = p;")
        rep_bind = evaluate_semantic_specs(specs, await compile_source(bind_instead))
        by_id = {r["spec_id"]: r for r in rep_bind["results"]}
        assert by_id["top_alloc"]["status"] == "conflict"
        assert by_id["top_alloc"]["reason"] == "binding_replaces_allocation"

        rev_alloc = base.replace("allocate l to p;", "allocate p to l;")
        rep_rev_alloc = evaluate_semantic_specs(specs, await compile_source(rev_alloc))
        by_id = {r["spec_id"]: r for r in rep_rev_alloc["results"]}
        assert by_id["top_alloc"]["status"] == "conflict"
        assert by_id["top_alloc"]["reason"] == "reversed_direction"

        # Counterexample 3: plain connection replaces flow
        conn_instead = base.replace(
            "flow from sensor.outPort.s to controller.inPort.s;",
            "connect sensor.outPort.s to controller.inPort.s;",
        )
        rep_conn = evaluate_semantic_specs(specs, await compile_source(conn_instead))
        by_id = {r["spec_id"]: r for r in rep_conn["results"]}
        assert by_id["signal_flow"]["status"] == "conflict"
        assert by_id["signal_flow"]["reason"] == "connection_replaces_flow"

        # Counterexample 4: reversed flow direction
        rev_flow = base.replace(
            "flow from sensor.outPort.s to controller.inPort.s;",
            "flow from controller.inPort.s to sensor.outPort.s;",
        )
        rep_rev_flow = evaluate_semantic_specs(specs, await compile_source(rev_flow))
        by_id = {r["spec_id"]: r for r in rep_rev_flow["results"]}
        assert by_id["signal_flow"]["status"] == "conflict"
        assert by_id["signal_flow"]["reason"] == "reversed_direction"

    check_with_pilot(verify)


def test_constraint_relocation_unit_shift_and_multiplicity():
    async def verify(compile_source, pilot):
        base = """package MassLab {
          private import ISQ::MassValue;
          private import SI::kg;
          private import SI::g;
          constraint def MassCap {
            in attribute total : MassValue;
            in attribute limit : MassValue;
            total <= limit
          }
          part def Carrier {
            attribute totalMass : MassValue;
            attribute maxAllowed : MassValue = 2500 [kg];
            part crates[*];
            assert constraint capCheck : MassCap {
              in attribute :>> total = totalMass;
              in attribute :>> limit = maxAllowed;
            }
          }
        }"""
        specs = [
            {
                "id": "mass_limit",
                "family": "constraint",
                "scope": "Carrier",
                "subject": "totalMass",
                "operator": "<=",
                "limit": "2500",
                "unit": "kg",
            },
            {
                "id": "crates_mult",
                "family": "multiplicity",
                "scope": "Carrier",
                "feature": "crates",
                "bounds": (0, None),
            },
        ]

        # Positive: threshold via explicit redefinition + [*] == [0..*]
        rep_base = evaluate_semantic_specs(specs, await compile_source(base))
        assert rep_base["counts"] == {"satisfied": 2, "conflict": 0, "unknown": 0}

        # Equivalent rewrite: direct flipped assertion + [0..*] spelling
        direct_flipped = """package MassLab {
          private import ISQ::MassValue;
          private import SI::kg;
          part def Carrier {
            part crates[0..*];
            attribute totalMass : MassValue;
            assert constraint { 2500 [kg] >= totalMass }
          }
        }"""
        rep_equiv = evaluate_semantic_specs(specs, await compile_source(direct_flipped))
        assert rep_equiv["counts"] == {"satisfied": 2, "conflict": 0, "unknown": 0}

        # Counterexample 1: unit changed kg -> g
        unit_changed = base.replace("2500 [kg]", "2500 [g]")
        rep_unit = evaluate_semantic_specs(specs, await compile_source(unit_changed))
        by_id = {r["spec_id"]: r for r in rep_unit["results"]}
        assert by_id["mass_limit"]["status"] == "conflict"
        assert by_id["mass_limit"]["reason"] == "threshold_unit_mismatch"

        # Counterexample 2: value shifted 2500 -> 3000
        val_shifted = base.replace("2500 [kg]", "3000 [kg]")
        rep_val = evaluate_semantic_specs(specs, await compile_source(val_shifted))
        by_id = {r["spec_id"]: r for r in rep_val["results"]}
        assert by_id["mass_limit"]["status"] == "conflict"
        assert by_id["mass_limit"]["reason"] == "threshold_value_mismatch"

        # Counterexample 3: negated assertion
        negated = direct_flipped.replace("assert constraint", "assert not constraint")
        rep_neg = evaluate_semantic_specs(specs, await compile_source(negated))
        by_id = {r["spec_id"]: r for r in rep_neg["results"]}
        assert by_id["mass_limit"]["status"] == "conflict"
        assert by_id["mass_limit"]["reason"] == "negated_constraint"

        # Counterexample 4: multiplicity changed to [1]
        mult_bad = base.replace("part crates[*];", "part crates[1];")
        rep_mult = evaluate_semantic_specs(specs, await compile_source(mult_bad))
        by_id = {r["spec_id"]: r for r in rep_mult["results"]}
        assert by_id["crates_mult"]["status"] == "conflict"
        assert by_id["crates_mult"]["reason"] == "multiplicity_mismatch"

    check_with_pilot(verify)


def test_invocation_ordering_and_state_trigger_counterexamples():
    async def verify(compile_source, pilot):
        base = """package BehaviorLab {
          private import ScalarValues::*;
          attribute def GoSig;
          attribute def StopSig;
          part def Counter {
            attribute count : Integer;
            action incr {
              assign count := count + 1;
            }
          }
          calc def StepUp {
            in c : Counter;
            perform c.incr;
            return : Integer = c.count;
          }
          action def Pipeline {
            action prep;
            action run;
            first prep then run;
          }
          state def Controller {
            state idle;
            state active;
            state fault;
            transition first idle accept g : GoSig then active;
          }
        }"""
        specs = [
            {
                "id": "call_incr",
                "family": "invocation",
                "scope": "StepUp",
                "callee": "incr",
            },
            {
                "id": "pipe_order",
                "family": "ordering",
                "scope": "Pipeline",
                "before": "prep",
                "after": "run",
            },
            {
                "id": "go_transition",
                "family": "transition",
                "scope": "Controller",
                "source_state": "idle",
                "target_state": "active",
                "trigger": "GoSig",
            },
        ]

        rep_good = evaluate_semantic_specs(specs, await compile_source(base))
        assert rep_good["counts"] == {"satisfied": 3, "conflict": 0, "unknown": 0}

        # Counterexample 1: inline arithmetic replaces perform c.incr
        inline_calc = base.replace(
            "perform c.incr;\n            return : Integer = c.count;",
            "return : Integer = c.count + 1;",
        )
        rep_inline = evaluate_semantic_specs(specs, await compile_source(inline_calc))
        by_id = {r["spec_id"]: r for r in rep_inline["results"]}
        assert by_id["call_incr"]["status"] == "conflict"
        assert by_id["call_incr"]["reason"] == "inline_replaces_invocation"

        # Counterexample 2: reversed action ordering
        rev_order = base.replace("first prep then run;", "first run then prep;")
        rep_ord = evaluate_semantic_specs(specs, await compile_source(rev_order))
        by_id = {r["spec_id"]: r for r in rep_ord["results"]}
        assert by_id["pipe_order"]["status"] == "conflict"
        assert by_id["pipe_order"]["reason"] == "reversed_order"

        # Counterexample 3: wrong transition target for GoSig
        bad_target = base.replace("then active;", "then fault;")
        rep_tgt = evaluate_semantic_specs(specs, await compile_source(bad_target))
        by_id = {r["spec_id"]: r for r in rep_tgt["results"]}
        assert by_id["go_transition"]["status"] == "conflict"
        assert by_id["go_transition"]["reason"] == "wrong_transition_target"

        # Counterexample 4: wrong trigger signal on idle -> active
        bad_trig = base.replace("accept g : GoSig", "accept s : StopSig")
        rep_trig = evaluate_semantic_specs(specs, await compile_source(bad_trig))
        by_id = {r["spec_id"]: r for r in rep_trig["results"]}
        assert by_id["go_transition"]["status"] == "conflict"
        assert by_id["go_transition"]["reason"] == "wrong_transition_trigger"

    check_with_pilot(verify)


def test_renaming_nesting_shadowing_order_and_preexisting_diff():
    async def verify(compile_source, pilot):
        nested = """package Main {
          private import ScalarValues::*;
          part def Outer {
            part def Inner {
              attribute payload : Integer;
              attribute cap : Integer = 50;
              assert constraint { payload <= cap }
            }
          }
          part def Sibling {
            part def Inner {
              attribute payload : Integer;
              attribute cap : Integer = 999;
              assert constraint { payload <= cap }
            }
          }
        }"""
        short_spec = [
            {
                "id": "short_scope",
                "family": "constraint",
                "scope": "Inner",
                "subject": "payload",
                "operator": "<=",
                "limit": "50",
            }
        ]
        qualified_spec = [
            {
                "id": "nested_scope",
                "family": "constraint",
                "scope": "Main::Outer::Inner",
                "subject": "payload",
                "operator": "<=",
                "limit": "50",
            }
        ]
        state = await compile_source(nested)
        # Same-name shadowing across sibling scopes -> short name must abstain (unknown)
        rep_short = evaluate_semantic_specs(short_spec, state)
        assert rep_short["results"][0]["status"] == "unknown"
        assert rep_short["results"][0]["reason"] == "ambiguous_or_missing_scope"

        # Qualified nested scope resolves uniquely -> satisfied
        rep_qual = evaluate_semantic_specs(qualified_spec, state)
        assert rep_qual["results"][0]["status"] == "satisfied"

        # Renaming payload -> loadMass yields unknown (not a false conflict)
        renamed = nested.replace("payload", "loadMass", 2)
        rep_ren = evaluate_semantic_specs(qualified_spec, await compile_source(renamed))
        assert rep_ren["results"][0]["status"] == "unknown"

        # Invalid/partial graph always yields unknown
        broken = nested + "\npackage Broken { part bad : NoSuchType; }"
        rep_broken = evaluate_semantic_specs(
            qualified_spec, await compile_source(broken, valid=False)
        )
        assert not rep_broken["complete"]
        assert rep_broken["results"][0]["status"] == "unknown"

        # Pre-existing conflict vs newly introduced conflict separation
        shifted_before = nested.replace("cap : Integer = 50;", "cap : Integer = 80;")
        rep_shift = evaluate_semantic_specs(
            qualified_spec, await compile_source(shifted_before)
        )
        assert rep_shift["results"][0]["status"] == "conflict"
        diff_preexisting = compare_semantic_reports(rep_shift, rep_shift)
        assert diff_preexisting["preexisting_conflict"] == ["nested_scope"]
        assert not diff_preexisting["newly_conflicted"]

        diff_new_conflict = compare_semantic_reports(rep_qual, rep_shift)
        assert diff_new_conflict["newly_conflicted"] == ["nested_scope"]
        assert not diff_new_conflict["preexisting_conflict"]

        diff_fixed = compare_semantic_reports(rep_shift, rep_qual)
        assert diff_fixed["newly_satisfied"] == ["nested_scope"]

    check_with_pilot(verify)


def test_nl_extract_semantic_specs_and_succession_flow_compatibility():
    async def verify(compile_source, pilot):
        # 1. Pure-NL extraction across all 6 families without manual semantic_specs
        prompt = (
            "Concrete instances l and p instantiate Logical and Physical, with physical "
            "instance p internally binding the logical component of l to its local assembly element, "
            "supplemented by a direct allocation from l.component to p.assembly.element. "
            "B routes a sequential flow from x.p to a1.aa.receiver, performs actions a1 and a2. "
            "Define a reusable requirement type named MassReq with a required constraint stating "
            "that mass must be less than or equal to massLimit. "
            "Instance a has an exact multiplicity of 1, instance b ranges from 0 to 2. "
            "Calculation Increment invokes operation incr. "
            "Model consumerBehavior performing subscribe then delivery. "
            "S1 transitions to S2 when triggered by signal s of Sig."
        )
        specs = extract_semantic_specs(prompt)
        fams = {s["family"] for s in specs}
        assert fams == {
            "relation",
            "constraint",
            "multiplicity",
            "invocation",
            "ordering",
            "transition",
        }
        ids = {s["id"] for s in specs}
        assert "rel:bind:p:l.component=assembly.element" in ids
        assert "rel:alloc:*:l.component->p.assembly.element" in ids
        assert "rel:flow:B:x.p->a1.aa.receiver" in ids
        assert "cst:require:MassReq:mass<=massLimit" in ids
        assert "mult:a:1..1" in ids
        assert "mult:b:0..2" in ids
        assert "inv:Increment:incr" in ids
        assert "inv:B:a1" in ids and "inv:B:a2" in ids
        assert "ord:consumerBehavior:subscribe->delivery" in ids
        assert "tr:S1->S2:Sig" in ids

        # Prose-only sentence must NOT produce spurious specs
        prose_only = (
            "The user performs sending the command while the vehicle performs power provision "
            "and the first branch performs the monitoring action followed by a publishing loop."
        )
        assert extract_semantic_specs(prose_only) == []

        # 2. SuccessionFlowUsage is a valid refinement of FlowUsage (zero false positive!)
        flow_prompt = "B routes a sequential flow from x.p to a1.aa.receiver."
        flow_specs = extract_semantic_specs(flow_prompt)
        assert len(flow_specs) == 1
        succ_flow_model = """package SeqFlowLab {
          item def S;
          port def P { out item s : S; }
          port def C { port p : P; }
          part def B {
            port x : C;
            action a1 {
              action aa { in item receiver : S; }
            }
            succession flow from x.p.s to a1.aa.receiver;
          }
        }"""
        rep_succ = evaluate_semantic_specs(
            flow_specs, await compile_source(succ_flow_model)
        )
        assert rep_succ["counts"] == {"satisfied": 1, "conflict": 0, "unknown": 0}

        # Plain connection replacing sequential flow STILL conflicts
        port_flow_prompt = "B routes a sequential flow from x.p to y.q."
        port_flow_specs = extract_semantic_specs(port_flow_prompt)
        assert len(port_flow_specs) == 1
        conn_model = """package ConnFlowLab {
          item def S;
          port def OutP { out item s : S; }
          port def InP { in item s : S; }
          part def Src { port p : OutP; }
          part def Dst { port q : InP; }
          part def B {
            part x : Src;
            part y : Dst;
            connect x.p to y.q;
          }
        }"""
        rep_conn = evaluate_semantic_specs(
            port_flow_specs, await compile_source(conn_model)
        )
        assert rep_conn["results"][0]["status"] == "conflict"
        assert rep_conn["results"][0]["reason"] == "connection_replaces_flow"

    check_with_pilot(verify)
