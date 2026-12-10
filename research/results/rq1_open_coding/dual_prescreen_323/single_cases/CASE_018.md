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

Specify a cause-and-effect modeling example demonstrating multi-causation and single-causation connections across structural and behavioral elements. Define four component types—two causal entities and two affected entities—and a four-way multi-causation connection linking two cause ends to two effect ends. Instantiate one part of each type and bind them through both typed and untyped multi-causation connections. Additionally, declare an occurrence, an item, a part, and an operational action, and connect them using both an inline multi-causation connection and named cause-and-effect role references where the occurrence and item act as causes and the part and action serve as effects. Finally, establish two direct pairwise causation links: one from the occurrence to the part, and another from the item to the action annotated with causation metadata specifying necessity as true and probability as 0.1.

## Candidate OMG SysML v2 Model

```sysml
L001: package CauseAndEffectExample {
L002: 
L003:     private import ScalarValues::Boolean;
L004:     private import ScalarValues::Real;
L005: 
L006:     metadata def CausationMetadata {
L007:         attribute necessity : Boolean;
L008:         attribute probability : Real;
L009:     }
L010: 
L011:     part def CausalEntity1;
L012:     part def CausalEntity2;
L013:     part def AffectedEntity1;
L014:     part def AffectedEntity2;
L015: 
L016:     connection def ComponentMultiCausationConnection {
L017:         end cause1 : CausalEntity1;
L018:         end cause2 : CausalEntity2;
L019:         end effect1 : AffectedEntity1;
L020:         end effect2 : AffectedEntity2;
L021:     }
L022: 
L023:     part causalEntity1 : CausalEntity1;
L024:     part causalEntity2 : CausalEntity2;
L025:     part affectedEntity1 : AffectedEntity1;
L026:     part affectedEntity2 : AffectedEntity2;
L027: 
L028:     connection typedComponentMultiCausation
L029:         : ComponentMultiCausationConnection {
L030:         end cause1 references causalEntity1;
L031:         end cause2 references causalEntity2;
L032:         end effect1 references affectedEntity1;
L033:         end effect2 references affectedEntity2;
L034:     }
L035: 
L036:     connection untypedComponentMultiCausation {
L037:         end cause1 references causalEntity1;
L038:         end cause2 references causalEntity2;
L039:         end effect1 references affectedEntity1;
L040:         end effect2 references affectedEntity2;
L041:     }
L042: 
L043:     occurrence def CausalOccurrence;
L044:     item def CausalItem;
L045:     part def AffectedStructuralPart;
L046:     action def OperationalAction;
L047: 
L048:     occurrence causalOccurrence : CausalOccurrence;
L049:     item causalItem : CausalItem;
L050:     part affectedStructuralPart : AffectedStructuralPart;
L051:     action operationalAction : OperationalAction;
L052: 
L053:     connection def BehavioralMultiCausationConnection {
L054:         end cause1 : CausalOccurrence;
L055:         end cause2 : CausalItem;
L056:         end effect1 : AffectedStructuralPart;
L057:         end effect2 : OperationalAction;
L058:     }
L059: 
L060:     connection inlineBehavioralMultiCausation {
L061:         end cause1 references causalOccurrence;
L062:         end cause2 references causalItem;
L063:         end effect1 references affectedStructuralPart;
L064:         end effect2 references operationalAction;
L065:     }
L066: 
L067:     connection namedBehavioralMultiCausation
L068:         : BehavioralMultiCausationConnection {
L069:         end cause1 references causalOccurrence;
L070:         end cause2 references causalItem;
L071:         end effect1 references affectedStructuralPart;
L072:         end effect2 references operationalAction;
L073:     }
L074: 
L075:     connection def PairwiseCausationConnection {
L076:         end cause;
L077:         end effect;
L078:     }
L079: 
L080:     connection occurrenceToPart : PairwiseCausationConnection {
L081:         end cause references causalOccurrence;
L082:         end effect references affectedStructuralPart;
L083:     }
L084: 
L085:     connection itemToAction : PairwiseCausationConnection {
L086:         end cause references causalItem;
L087:         end effect references operationalAction;
L088: 
L089:         metadata CausationMetadata {
L090:             necessity = true;
L091:             probability = 0.1;
L092:         }
L093:     }
L094: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
