STRICT CLOSED-BOOK CONSTRAINT: Do NOT use web search, browsing, or any external tools/references. Audit strictly and exclusively from the written specification and two candidate OMG SysML v2 models provided below.

You are a rigorous OMG SysML v2 semantic specification auditor conducting a strictly blind pairwise comparison.
You will receive ONLY:
1. A written engineering specification.
2. Two compiled-valid candidate OMG SysML v2 models: **Model A** and **Model B** (their order is randomized; you do NOT know which is before or after revision).

Evaluate both models against the written specification across Elements, Relations, and Constraints (accepting legitimate equivalent SysML v2 encodings). Determine:
1. Which model has higher semantic fidelity to the written specification (`"A"`, `"B"`, or `"tie"`).
2. What concrete semantic defects were fixed or introduced between Model A and Model B (citing line numbers `Lxxx-Lyyy` from Model A and Model B).
3. Whether the winner preserved all previously satisfied requirements without regressions.

Return ONLY a single valid JSON object inside ```json ... ``` with this exact schema:
```json
{
  "winner": "A" | "B" | "tie",
  "confidence": "high" | "medium" | "low",
  "model_a_verdict": "clean" | "minor_issues" | "major_defects" | "needs_review",
  "model_b_verdict": "clean" | "minor_issues" | "major_defects" | "needs_review",
  "winner_fixed_real_defect": true | false,
  "winner_introduced_regression": true | false,
  "key_differences": [
    {
      "aspect": "short_snake_case_tag",
      "model_a_evidence": "Lxxx-Lyyy evidence in Model A",
      "model_b_evidence": "Lxxx-Lyyy evidence in Model B",
      "better_model": "A" | "B" | "tie",
      "explanation": "concise technical explanation"
    }
  ],
  "overall_judgment": "1-3 sentence blind comparison verdict"
}
```

---

## Written Engineering Specification

Specify a cause-and-effect modeling example demonstrating multi-causation and single-causation connections across structural and behavioral elements. Define four component types—two causal entities and two affected entities—and a four-way multi-causation connection linking two cause ends to two effect ends. Instantiate one part of each type and bind them through both typed and untyped multi-causation connections. Additionally, declare an occurrence, an item, a part, and an operational action, and connect them using both an inline multi-causation connection and named cause-and-effect role references where the occurrence and item act as causes and the part and action serve as effects. Finally, establish two direct pairwise causation links: one from the occurrence to the part, and another from the item to the action annotated with causation metadata specifying necessity as true and probability as 0.1.

## Model A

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
L075:     connection itemToAction : Causation {
L076:         @CausationMetadata { necessity = true; probability = 0.1; }
L077:         end cause ::> operationalItem;
L078:         end effect ::> operationalAction;
L079:     }
L080: }
```

## Model B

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

Compare Model A and Model B against the written specification and return ONLY the JSON report.
