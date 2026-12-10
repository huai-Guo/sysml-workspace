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
L002:     private import CausationConnections::*;
L003:     private import Base::*;
L004:     private import ScalarValues::*;
L005: 
L006:     metadata def CausationMetadata {
L007:         attribute necessity : Boolean[1];
L008:         attribute probability : Real[1];
L009:     }
L010: 
L011:     part def Cause1;
L012:     part def Cause2;
L013:     part def Effect1;
L014:     part def Effect2;
L015: 
L016:     connection def FourWayMulticausation :> Multicausation {
L017:         end cause1 : Cause1[1] redefines Multicausation::causes;
L018:         end cause2 : Cause2[1] redefines Multicausation::causes;
L019:         end effect1 : Effect1[1] redefines Multicausation::effects;
L020:         end effect2 : Effect2[1] redefines Multicausation::effects;
L021:     }
L022: 
L023:     part cause1 : Cause1[1];
L024:     part cause2 : Cause2[1];
L025:     part effect1 : Effect1[1];
L026:     part effect2 : Effect2[1];
L027: 
L028:     connection typedMulticausation : FourWayMulticausation {
L029:         end typedCause1End : Cause1[1]
L030:             redefines FourWayMulticausation::cause1
L031:             references CauseAndEffectExample::cause1;
L032:         end typedCause2End : Cause2[1]
L033:             redefines FourWayMulticausation::cause2
L034:             references CauseAndEffectExample::cause2;
L035:         end typedEffect1End : Effect1[1]
L036:             redefines FourWayMulticausation::effect1
L037:             references CauseAndEffectExample::effect1;
L038:         end typedEffect2End : Effect2[1]
L039:             redefines FourWayMulticausation::effect2
L040:             references CauseAndEffectExample::effect2;
L041:     }
L042: 
L043:     connection untypedMulticausation : Multicausation {
L044:         end untypedCause1End : Cause1[1]
L045:             redefines Multicausation::causes
L046:             references CauseAndEffectExample::cause1;
L047:         end untypedCause2End : Cause2[1]
L048:             redefines Multicausation::causes
L049:             references CauseAndEffectExample::cause2;
L050:         end untypedEffect1End : Effect1[1]
L051:             redefines Multicausation::effects
L052:             references CauseAndEffectExample::effect1;
L053:         end untypedEffect2End : Effect2[1]
L054:             redefines Multicausation::effects
L055:             references CauseAndEffectExample::effect2;
L056:     }
L057: 
L058:     occurrence occurrence1;
L059:     item item1;
L060:     part part1;
L061:     action action1;
L062: 
L063:     connection inlineMulticausation : Multicausation {
L064:         end inlineOccurrenceCause : Anything[1]
L065:             redefines Multicausation::causes
L066:             references CauseAndEffectExample::occurrence1;
L067:         end inlineItemCause : Anything[1]
L068:             redefines Multicausation::causes
L069:             references CauseAndEffectExample::item1;
L070:         end inlinePartEffect : Anything[1]
L071:             redefines Multicausation::effects
L072:             references CauseAndEffectExample::part1;
L073:         end inlineActionEffect : Anything[1]
L074:             redefines Multicausation::effects
L075:             references CauseAndEffectExample::action1;
L076:     }
L077: 
L078:     connection namedRoleMulticausation : Multicausation {
L079:         end occurrenceCause : Anything[1]
L080:             redefines Multicausation::causes
L081:             references CauseAndEffectExample::occurrence1;
L082:         end itemCause : Anything[1]
L083:             redefines Multicausation::causes
L084:             references CauseAndEffectExample::item1;
L085:         end partEffect : Anything[1]
L086:             redefines Multicausation::effects
L087:             references CauseAndEffectExample::part1;
L088:         end actionEffect : Anything[1]
L089:             redefines Multicausation::effects
L090:             references CauseAndEffectExample::action1;
L091:     }
L092: 
L093:     connection occurrenceToPartCausation : Causation {
L094:         end directOccurrenceCause : Anything[1]
L095:             redefines Causation::causes
L096:             references CauseAndEffectExample::occurrence1;
L097:         end directPartEffect : Anything[1]
L098:             redefines Causation::effects
L099:             references CauseAndEffectExample::part1;
L100:     }
L101: 
L102:     connection itemToActionCausation : Causation {
L103:         end directItemCause : Anything[1]
L104:             redefines Causation::causes
L105:             references CauseAndEffectExample::item1;
L106:         end directActionEffect : Anything[1]
L107:             redefines Causation::effects
L108:             references CauseAndEffectExample::action1;
L109: 
L110:         @CausationMetadata {
L111:             necessity = true;
L112:             probability = 0.1;
L113:         }
L114:     }
L115: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
