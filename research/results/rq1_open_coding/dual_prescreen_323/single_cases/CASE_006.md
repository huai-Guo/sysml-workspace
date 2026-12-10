STRICT CLOSED-BOOK CONSTRAINT: Do NOT use web search, browsing, or any external tools/references. Audit strictly and exclusively from the written specification and candidate SysML v2 model provided below.

You are a rigorous OMG SysML v2 semantic specification auditor.
You will receive ONLY:
1. A written engineering specification.
2. A compiled-valid candidate OMG SysML v2 model (with line numbers).

Your task is to audit whether the candidate SysML v2 model faithfully covers the written specification across three dimensions:
1. `element`: Are explicitly specified structural/behavioral/requirement/port/state/item/attribute elements omitted, stubbed out, or modeled with the wrong kind?
2. `relation`: Do connections, interfaces, flows, bindings, allocations, derivations, satisfaction/verification links, and state transitions match the specified endpoints, directionality, payloads, and trigger/guard conditions? (Recognize legitimate equivalent SysML v2 encodings — e.g., an `interface def` with internal `flow` + `interface ... connect`, conjugated `~` ports, `dependency` vs `#derivation`, or `then done;` for completion — do NOT flag valid equivalent encodings as defects!)
3. `constraint`: Are explicitly specified quantitative/logical rules, bounds, or variation compatibility constraints actually formalized and bound to the intended objects/actions/states (rather than left only in comments or uncoupled boolean flags)? Note: pure stakeholder/traceability/descriptive requirements that do not specify a formal mathematical/logical rule do NOT require a `require constraint` block.

Strict evidence rules:
- Every finding MUST cite a verbatim `requirement_quote` from the specification, concrete `source_evidence` (citing line numbers like `L12-L18` or explicitly stating what was checked and absent), and a concise `judgment`.
- If the specification is ambiguous, evidence is insufficient, or the candidate uses an alternative SysML v2 idiom that might be semantically equivalent, you MUST set `"verdict": "needs_review"` (NEVER `"defect"`).
- Do NOT fabricate issues or nitpick naming/style differences when semantics match. If the model faithfully satisfies the specification, return `"overall_verdict": "clean"` and `"findings": []`.

Return ONLY a single valid JSON object inside ```json ... ``` with this exact schema:
```json
{
  "overall_verdict": "clean" | "minor_issues" | "major_defects" | "needs_review",
  "summary": "1-2 sentence overall semantic assessment",
  "findings": [
    {
      "category": "element" | "relation" | "constraint",
      "verdict": "defect" | "needs_review",
      "severity": "high" | "medium" | "low",
      "issue_type": "short_snake_case_tag",
      "requirement_quote": "verbatim sentence or clause from the specification",
      "source_evidence": "exact line citation(s) / snippet or explicit absence proof in the candidate SysML",
      "judgment": "concise technical explanation of the semantic gap or uncertainty"
    }
  ]
}
```

---

## Written Engineering Specification

This structural decomposition model (subclause 8.4.5 Constraining Decomposition) defines a Vehicle product architecture and two constrained configuration variants. Core component types include Vehicle, Chassis Assembly, Wheel, LugBolt, RollBar (extended by HeavyRollBar and LightRollBar), Engine, and Cylinder. The baseline vehicle comprises 1 Chassis Assembly chs (housing 0 to 1 RollBar rb and 4 Wheels w each with 6 to 10 LugBolts lb) and 1 Engine eng containing 4 to 8 Cylinders cyl.

Two refined configurations extend this baseline by tightening multiplicities. Variant vehicle model 1 narrows chs to use 0 to 1 LightRollBar for rb, fixes eng to exactly 4 cylinders, and constrains the total count of lugBolts across all four wheels to 24. Variant vehicle model 2 omits the roll bar (multiplicity 0 for rb), restricts each wheel to 6 to 7 lug bolts lb, and configures eng with 6 to 8 cylinders.

## Candidate OMG SysML v2 Model

```sysml
L001: package VehicleArchitecture {
L002: 
L003:     doc /*
L004:         Structural decomposition model (Constraining Decomposition):
L005:         a baseline Vehicle product architecture and two constrained
L006:         configuration variants.
L007:     */
L008: 
L009:     // ---------- Core component types ----------
L010:     part def Vehicle;
L011:     part def ChassisAssembly;
L012:     part def Wheel;
L013:     part def LugBolt;
L014:     part def RollBar;
L015:     part def HeavyRollBar :> RollBar;
L016:     part def LightRollBar :> RollBar;
L017:     part def Engine;
L018:     part def Cylinder;
L019: 
L020:     // ---------- Baseline vehicle decomposition ----------
L021:     part vehicle : Vehicle {
L022:         part chs : ChassisAssembly [1] {
L023:             part rb : RollBar [0..1];
L024:             part w : Wheel [4] {
L025:                 part lb : LugBolt [6..10];
L026:             }
L027:         }
L028:         part eng : Engine [1] {
L029:             part cyl : Cylinder [4..8];
L030:         }
L031:     }
L032: 
L033:     // ---------- Constrained configuration variant 1 ----------
L034:     // rb refined to LightRollBar [0..1]; eng fixed to 4 cylinders;
L035:     // total count of lug bolts across the 4 wheels constrained to 24.
L036:     part vehicleModel1 :> vehicle {
L037:         part chs : ChassisAssembly :> vehicle::chs {
L038:             part rb : LightRollBar [0..1] :> vehicle::chs::rb;
L039:             part w : Wheel [4] :> vehicle::chs::w {
L040:                 part lb : LugBolt [24] :> vehicle::chs::w::lb;
L041:             }
L042:         }
L043:         part eng : Engine :> vehicle::eng {
L044:             part cyl : Cylinder [4] :> vehicle::eng::cyl;
L045:         }
L046:     }
L047: 
L048:     // ---------- Constrained configuration variant 2 ----------
L049:     // Roll bar omitted (rb multiplicity 0); lb restricted to 6..7 per wheel;
L050:     // eng configured with 6..8 cylinders.
L051:     part vehicleModel2 :> vehicle {
L052:         part chs : ChassisAssembly :> vehicle::chs {
L053:             part rb : RollBar [0] :> vehicle::chs::rb;
L054:             part w : Wheel [4] :> vehicle::chs::w {
L055:                 part lb : LugBolt [6..7] :> vehicle::chs::w::lb;
L056:             }
L057:         }
L058:         part eng : Engine :> vehicle::eng {
L059:             part cyl : Cylinder [6..8] :> vehicle::eng::cyl;
L060:         }
L061:     }
L062: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
