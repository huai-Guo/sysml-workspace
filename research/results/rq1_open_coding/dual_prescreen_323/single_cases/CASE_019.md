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
L003:     occurrence def CausalNode;
L004: 
L005:     part def CausalEntityA :> CausalNode;
L006:     part def CausalEntityB :> CausalNode;
L007:     part def AffectedEntityA :> CausalNode;
L008:     part def AffectedEntityB :> CausalNode;
L009: 
L010:     connection def Causation {
L011:         end cause : CausalNode;
L012:         end effect : CausalNode;
L013:     }
L014: 
L015:     connection def MultiCausation {
L016:         end cause1 : CausalNode;
L017:         end cause2 : CausalNode;
L018:         end effect1 : CausalNode;
L019:         end effect2 : CausalNode;
L020:     }
L021: 
L022:     metadata def CausationMetadata {
L023:         attribute necessity : ScalarValues::Boolean;
L024:         attribute probability : ScalarValues::Real;
L025:     }
L026: 
L027:     part causalA : CausalEntityA;
L028:     part causalB : CausalEntityB;
L029:     part affectedA : AffectedEntityA;
L030:     part affectedB : AffectedEntityB;
L031: 
L032:     connection typedMultiCausation : MultiCausation {
L033:         end cause1 ::> causalA;
L034:         end cause2 ::> causalB;
L035:         end effect1 ::> affectedA;
L036:         end effect2 ::> affectedB;
L037:     }
L038: 
L039:     connection untypedMultiCausation {
L040:         end cause1 ::> causalA;
L041:         end cause2 ::> causalB;
L042:         end effect1 ::> affectedA;
L043:         end effect2 ::> affectedB;
L044:     }
L045: 
L046:     occurrence def OperationalOccurrence :> CausalNode;
L047:     item def OperationalItem :> CausalNode;
L048:     part def OperationalPart :> CausalNode;
L049:     action def OperationalAction :> CausalNode;
L050: 
L051:     occurrence operationalOccurrence : OperationalOccurrence;
L052:     item operationalItem : OperationalItem;
L053:     part operationalPart : OperationalPart;
L054:     action operationalAction : OperationalAction;
L055: 
L056:     connection inlineMultiCausation : MultiCausation {
L057:         end cause1 ::> operationalOccurrence;
L058:         end cause2 ::> operationalItem;
L059:         end effect1 ::> operationalPart;
L060:         end effect2 ::> operationalAction;
L061:     }
L062: 
L063:     connection namedRoleMultiCausation : MultiCausation {
L064:         end cause1 ::> operationalOccurrence;
L065:         end cause2 ::> operationalItem;
L066:         end effect1 ::> operationalPart;
L067:         end effect2 ::> operationalAction;
L068:     }
L069: 
L070:     connection occurrenceToPart : Causation {
L071:         end cause ::> operationalOccurrence;
L072:         end effect ::> operationalPart;
L073:     }
L074: 
L075:     @CausationMetadata { necessity = true; probability = 0.1; }
L076:     connection itemToAction : Causation {
L077:         end cause ::> operationalItem;
L078:         end effect ::> operationalAction;
L079:     }
L080: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
