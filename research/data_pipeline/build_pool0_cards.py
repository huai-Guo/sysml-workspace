"""
Phase 1 (D5): Build & Validate Pool 0 (18 Pure-Abstract Syntax Reference Cards).

Uses strictly abstract placeholders (SystemA, SubsystemB, UnitC, PortP, ItemX, ...)
so Pool 0 has 0% domain overlap and low lexical Jaccard (< 0.45) with Split 1 & Split 2.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))
sys.path.insert(0, str(REPO_ROOT / "research" / "data_pipeline"))

from build_corpus_d1_d3 import code_tokens, jaccard, norm_sha256, raw_sha256
from sysml_workspace.parser import PilotSubprocessValidator

TOOLING_DIR = REPO_ROOT / "backend" / "tooling" / "sysml-validator"
INTERIM_DIR = REPO_ROOT / "research" / "data" / "interim"
PROCESSED_DIR = REPO_ROOT / "research" / "data" / "processed"

POOL0_CARD_SPECS: list[dict[str, Any]] = [
    {
        "card_id": "pool0_card_01",
        "topic": "package_and_part_definitions",
        "grammar_tags": ["part_def"],
        "summary": "Top-level package, standard scalar import, and minimal part definition declarations.",
        "sysml_source": """package CardPkg01 {
    private import ScalarValues::*;
    part def SystemA {
        doc /* Abstract system definition. */
    }
    part def SubsystemB;
}
""",
    },
    {
        "card_id": "pool0_card_02",
        "topic": "nested_part_usages_and_multiplicities",
        "grammar_tags": ["part_def", "part_usage"],
        "summary": "Composite part definition containing nested part usages with exact and bounded multiplicities.",
        "sysml_source": """package CardPkg02 {
    part def UnitC;
    part def SubsystemB {
        part unitPrimary : UnitC[1];
        part unitAux : UnitC[0..2];
    }
    part def SystemA {
        part subB : SubsystemB[2..4];
    }
}
""",
    },
    {
        "card_id": "pool0_card_03",
        "topic": "specialization_and_redefinition",
        "grammar_tags": ["part_def", "part_usage", "attribute"],
        "summary": "Specialization (:>) and feature redefinition (:>>) across abstract definitions and usages.",
        "sysml_source": """package CardPkg03 {
    private import ScalarValues::*;
    part def UnitC {
        attribute capacity : Integer default = 10;
    }
    part def UnitCPrime :> UnitC {
        attribute :>> capacity = 20;
    }
    part def SystemA {
        part unit : UnitC;
    }
    part systemA1 : SystemA {
        part :>> unit : UnitCPrime;
    }
}
""",
    },
    {
        "card_id": "pool0_card_04",
        "topic": "attributes_enumerations_and_isq_quantities",
        "grammar_tags": ["part_def", "attribute"],
        "summary": "Enumeration definitions, typed attributes, and ISQ/SI physical quantity units.",
        "sysml_source": """package CardPkg04 {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    enum def ModeKindM {
        enum standby;
        enum active;
    }
    part def SystemA {
        attribute labelText : String = "alpha";
        attribute modeM : ModeKindM = ModeKindM::active;
        attribute metricMass : MassValue = 12.5 [kg];
    }
}
""",
    },
    {
        "card_id": "pool0_card_05",
        "topic": "items_and_directional_ports",
        "grammar_tags": ["part_def", "port", "attribute"],
        "summary": "Item definition and directional port definition with in/out features.",
        "sysml_source": """package CardPkg05 {
    private import ScalarValues::*;
    item def ItemX {
        attribute magnitude : Real;
    }
    port def PortP {
        out item outgoingX : ItemX;
        in incomingAck : Boolean;
    }
    part def SystemA {
        port pOut : PortP;
    }
}
""",
    },
    {
        "card_id": "pool0_card_06",
        "topic": "conjugated_ports_and_interface_connection",
        "grammar_tags": ["part_def", "part_usage", "port", "conjugated_port", "connection"],
        "summary": "Conjugated port (~) and binary interface definition connecting mating directional ports.",
        "sysml_source": """package CardPkg06 {
    item def ItemX;
    port def PortP {
        out item payload : ItemX;
    }
    interface def LinkI {
        end src : PortP;
        end dst : ~PortP;
    }
    part def SubsystemB {
        port pSend : PortP;
    }
    part def UnitC {
        port pRecv : ~PortP;
    }
    part def SystemA {
        part b : SubsystemB;
        part c : UnitC;
        interface link1 : LinkI connect b.pSend to c.pRecv;
    }
}
""",
    },
    {
        "card_id": "pool0_card_07",
        "topic": "structural_connections_and_binding",
        "grammar_tags": ["part_def", "part_usage", "connection", "attribute"],
        "summary": "Connection definition, part-to-part connection usage, and binding connector.",
        "sysml_source": """package CardPkg07 {
    private import ScalarValues::*;
    part def UnitC {
        attribute metricK : Real;
    }
    connection def CouplerK {
        end leftEnd : UnitC;
        end rightEnd : UnitC;
    }
    part def SystemA {
        part c1 : UnitC;
        part c2 : UnitC;
        connection coupler1 : CouplerK connect c1 to c2;
        bind c1.metricK = c2.metricK;
    }
}
""",
    },
    {
        "card_id": "pool0_card_08",
        "topic": "item_flows_between_ports",
        "grammar_tags": ["part_def", "part_usage", "port", "conjugated_port", "flow"],
        "summary": "Item flow transferring typed items between directional source and conjugated target ports.",
        "sysml_source": """package CardPkg08 {
    item def ItemX;
    port def PortP {
        out item datum : ItemX;
    }
    part def SubsystemB {
        port outP : PortP;
    }
    part def UnitC {
        port inP : ~PortP;
    }
    part def SystemA {
        part b : SubsystemB;
        part c : UnitC;
        flow of ItemX from b.outP.datum to c.inP.datum;
    }
}
""",
    },
    {
        "card_id": "pool0_card_09",
        "topic": "action_definitions_and_succession_flow",
        "grammar_tags": ["action", "flow"],
        "summary": "Action decomposition with sequential control (first ... then ...) and parameter item flow.",
        "sysml_source": """package CardPkg09 {
    item def ItemX;
    action def StepS1 {
        out item produced : ItemX;
    }
    action def StepS2 {
        in item consumed : ItemX;
    }
    action def ProcessP {
        action s1 : StepS1;
        action s2 : StepS2;
        first s1 then s2;
        flow from s1.produced to s2.consumed;
    }
}
""",
    },
    {
        "card_id": "pool0_card_10",
        "topic": "action_control_nodes_and_branching",
        "grammar_tags": ["action", "attribute"],
        "summary": "Control structures using fork, join, decide, merge, and guarded succession branches.",
        "sysml_source": """package CardPkg10 {
    private import ScalarValues::*;
    action def StepA;
    action def StepB;
    action def StepC;
    action def ControlFlowK {
        in flag : Boolean;
        first start then forkNode;
        fork forkNode;
            then a1;
            then a2;
        action a1 : StepA;
        action a2 : StepB;
        first a1 then joinNode;
        first a2 then joinNode;
        join joinNode;
        then decideNode;
        decide decideNode;
            if flag then c1;
            else c2;
        action c1 : StepC;
        action c2 : StepC;
        first c1 then mergeNode;
        first c2 then mergeNode;
        merge mergeNode;
        then done;
    }
}
""",
    },
    {
        "card_id": "pool0_card_11",
        "topic": "perform_action_and_parameter_binding",
        "grammar_tags": ["part_def", "action", "attribute"],
        "summary": "Part definition performing an action and binding internal attributes to action parameters.",
        "sysml_source": """package CardPkg11 {
    private import ScalarValues::*;
    action def EvalStepS {
        in rawVal : Real;
        out scaledVal : Real = rawVal * 2.0;
    }
    part def SystemA {
        attribute inputMetric : Real = 3.5;
        attribute outputMetric : Real = evalStep.scaledVal;
        perform action evalStep : EvalStepS {
            in rawVal = inputMetric;
        }
    }
}
""",
    },
    {
        "card_id": "pool0_card_12",
        "topic": "state_definitions_entry_do_exit",
        "grammar_tags": ["state_machine", "action"],
        "summary": "State definition with entry/do/exit behaviors and signal-triggered transitions.",
        "sysml_source": """package CardPkg12 {
    attribute def SignalS;
    action def InitOp;
    action def WorkOp;
    action def HaltOp;
    state def ModeMachineM {
        entry; then modeIdle;
        state modeIdle {
            entry action init : InitOp;
        }
        transition tActivate
            first modeIdle
            accept sig : SignalS
            then modeActive;
        state modeActive {
            do action work : WorkOp;
            exit action halt : HaltOp;
        }
        transition tDone
            first modeActive
            then done;
    }
}
""",
    },
    {
        "card_id": "pool0_card_13",
        "topic": "exhibit_state_and_guarded_transitions",
        "grammar_tags": ["part_def", "state_machine", "attribute"],
        "summary": "Part exhibiting a state machine with guarded and timed transition triggers.",
        "sysml_source": """package CardPkg13 {
    private import ScalarValues::*;
    private import Time::*;
    attribute def SignalS;
    part def SystemA {
        attribute threshold : Integer = 5;
        exhibit state lifecycleM {
            entry; then stateOff;
            state stateOff;
            transition tStart
                first stateOff
                accept sig : SignalS
                if threshold > 0
                then stateOn;
            state stateOn;
            transition tTimeout
                first stateOn
                accept after 10 [SI::s]
                then stateOff;
        }
    }
}
""",
    },
    {
        "card_id": "pool0_card_14",
        "topic": "constraint_definitions_and_assertions",
        "grammar_tags": ["part_def", "constraint", "attribute"],
        "summary": "Constraint definition with parametric inequality and assert constraint inside a part.",
        "sysml_source": """package CardPkg14 {
    private import ScalarValues::*;
    constraint def RuleBoundC {
        in observed : Real;
        in upperLimit : Real;
        observed <= upperLimit
    }
    part def SystemA {
        attribute loadVal : Real = 42.0;
        attribute maxLoad : Real = 50.0;
        assert constraint boundCheck : RuleBoundC {
            in observed = loadVal;
            in upperLimit = maxLoad;
        }
    }
}
""",
    },
    {
        "card_id": "pool0_card_15",
        "topic": "calculation_definitions_and_invocation",
        "grammar_tags": ["part_def", "attribute", "action"],
        "summary": "Calculation definition computing a return value and invocation from a part attribute.",
        "sysml_source": """package CardPkg15 {
    private import ScalarValues::*;
    calc def SumMetricK {
        in firstVal : Real;
        in secondVal : Real;
        return totalVal : Real = firstVal + secondVal;
    }
    part def SystemA {
        attribute partOne : Real = 4.0;
        attribute partTwo : Real = 6.0;
        attribute combinedVal : Real = SumMetricK(partOne, partTwo);
    }
}
""",
    },
    {
        "card_id": "pool0_card_16",
        "topic": "requirements_and_satisfy_traceability",
        "grammar_tags": ["part_def", "requirement", "constraint", "attribute"],
        "summary": "Requirement definition with subject and require constraint, satisfied by a part.",
        "sysml_source": """package CardPkg16 {
    private import ScalarValues::*;
    part def SystemA {
        attribute actualMass : Real = 18.0;
    }
    requirement def ReqMassR {
        doc /* Mass shall not exceed target ceiling. */
        subject target : SystemA;
        attribute ceiling : Real = 25.0;
        require constraint { target.actualMass <= ceiling }
    }
    part contextNode {
        part sysA : SystemA;
        requirement reqR1 : ReqMassR;
        satisfy reqR1 by sysA;
    }
}
""",
    },
    {
        "card_id": "pool0_card_17",
        "topic": "allocations_logical_to_physical",
        "grammar_tags": ["part_def", "part_usage", "connection"],
        "summary": "Allocation definition and allocate statement mapping logical components to physical nodes.",
        "sysml_source": """package CardPkg17 {
    part def LogicalNodeL;
    part def PhysicalNodeN;
    allocation def MapL2N {
        end logicalEnd : LogicalNodeL;
        end physicalEnd : PhysicalNodeN;
    }
    part integrationContext {
        part logA : LogicalNodeL;
        part physB : PhysicalNodeN;
        allocation map1 : MapL2N allocate logA to physB;
    }
}
""",
    },
    {
        "card_id": "pool0_card_18",
        "topic": "verification_and_analysis_cases",
        "grammar_tags": ["part_def", "requirement", "constraint", "action", "attribute"],
        "summary": "Verification case with objective verify requirement and analysis case returning evaluated metric.",
        "sysml_source": """package CardPkg18 {
    private import ScalarValues::*;
    part def SystemA {
        attribute score : Real = 95.0;
    }
    requirement def ReqTargetR {
        subject target : SystemA;
        require constraint { target.score >= 80.0 }
    }
    requirement reqTarget : ReqTargetR;
    analysis def EvalCaseE {
        subject target : SystemA;
        return resultScore : Real = target.score;
    }
    verification def VerifyCaseV {
        subject target : SystemA;
        objective {
            verify reqTarget;
        }
        action checkStep {
            out passed : Boolean = target.score >= 80.0;
        }
        return verdict : Boolean = checkStep.passed;
    }
}
""",
    },
]


async def build_and_validate_pool0(
    validator: PilotSubprocessValidator | None = None,
) -> list[dict[str, Any]]:
    own_validator = validator is None
    if validator is None:
        validator = PilotSubprocessValidator(tooling_dir=TOOLING_DIR, use_daemon=True, timeout_seconds=30)
        await validator.warmup()

    # Load comparison token banks if interim files exist
    compare_banks: dict[str, list[set[str]]] = {}
    s1_path = INTERIM_DIR / "split1_candidates_admitted.jsonl"
    if s1_path.is_file():
        compare_banks["split1"] = [
            code_tokens(json.loads(l)["reference"]["sysml_source"])
            for l in s1_path.read_text(encoding="utf-8").splitlines()
            if l.strip()
        ]
    smb_path = INTERIM_DIR / "sysmbench_audit.jsonl"
    if smb_path.is_file():
        compare_banks["sysmbench_all"] = [
            code_tokens(json.loads(l)["reference"]["sysml_source"])
            for l in smb_path.read_text(encoding="utf-8").splitlines()
            if l.strip()
        ]

    cards: list[dict[str, Any]] = []
    try:
        for spec in POOL0_CARD_SPECS:
            src = spec["sysml_source"]
            res = await validator.validate(src)
            if not res.valid or res.semantic_model is None:
                diags = [d.message for d in res.diagnostics]
                raise RuntimeError(f"Pool 0 card {spec['card_id']} failed Pilot validation: {diags}")

            toks = code_tokens(src)
            max_j_by_bank = {
                name: round(max((jaccard(toks, b) for b in bank), default=0.0), 4)
                for name, bank in compare_banks.items()
            }
            cards.append(
                {
                    "card_id": spec["card_id"],
                    "split": "pool0_syntax_cards",
                    "topic": spec["topic"],
                    "grammar_tags": spec["grammar_tags"],
                    "summary": spec["summary"],
                    "sysml_source": src,
                    "source_sha256": raw_sha256(src),
                    "norm_sha256": norm_sha256(src),
                    "pilot_valid": True,
                    "entity_count": len(res.semantic_model.get("entities") or []),
                    "max_jaccard_vs_eval_sets": max_j_by_bank,
                }
            )
    finally:
        if own_validator:
            await validator.aclose()
    return cards


async def main() -> None:
    cards = await build_and_validate_pool0()
    print(json.dumps(
        {
            "pool0_count": len(cards),
            "all_pilot_valid": all(c["pilot_valid"] for c in cards),
            "max_jaccard_split1": max((c["max_jaccard_vs_eval_sets"].get("split1", 0.0) for c in cards), default=0.0),
            "max_jaccard_sysmbench": max((c["max_jaccard_vs_eval_sets"].get("sysmbench_all", 0.0) for c in cards), default=0.0),
        },
        indent=2,
    ))


if __name__ == "__main__":
    asyncio.run(main())
