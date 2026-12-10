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
L001: package CauseEffectExample {
L002:     metadata def CausationMetadata {
L003:         attribute necessity : ScalarValues::Boolean;
L004:         attribute probability : ScalarValues::Real;
L005:     }
L006: 
L007:     connection def Causation {
L008:         end cause : Occurrences::Occurrence [1];
L009:         end effect : Occurrences::Occurrence [1];
L010:     }
L011: 
L012:     connection def MultiCausation {
L013:         end cause1 : Occurrences::Occurrence [1];
L014:         end cause2 : Occurrences::Occurrence [1];
L015:         end effect1 : Occurrences::Occurrence [1];
L016:         end effect2 : Occurrences::Occurrence [1];
L017:     }
L018: 
L019:     part def CausalEntity1 {}
L020:     part def CausalEntity2 {}
L021:     part def AffectedEntity1 {}
L022:     part def AffectedEntity2 {}
L023: 
L024:     connection def FourWayMultiCausation {
L025:         end cause1 : CausalEntity1 [1];
L026:         end cause2 : CausalEntity2 [1];
L027:         end effect1 : AffectedEntity1 [1];
L028:         end effect2 : AffectedEntity2 [1];
L029:     }
L030: 
L031:     part causalEntity1Part : CausalEntity1;
L032:     part causalEntity2Part : CausalEntity2;
L033:     part affectedEntity1Part : AffectedEntity1;
L034:     part affectedEntity2Part : AffectedEntity2;
L035: 
L036:     connection typedFourWayMultiCausation : FourWayMultiCausation {
L037:         end cause1 : CausalEntity1 [1] references causalEntity1Part;
L038:         end cause2 : CausalEntity2 [1] references causalEntity2Part;
L039:         end effect1 : AffectedEntity1 [1] references affectedEntity1Part;
L040:         end effect2 : AffectedEntity2 [1] references affectedEntity2Part;
L041:     }
L042: 
L043:     connection untypedFourWayMultiCausation {
L044:         end cause1 : CausalEntity1 [1] references causalEntity1Part;
L045:         end cause2 : CausalEntity2 [1] references causalEntity2Part;
L046:         end effect1 : AffectedEntity1 [1] references affectedEntity1Part;
L047:         end effect2 : AffectedEntity2 [1] references affectedEntity2Part;
L048:     }
L049: 
L050:     occurrence sourceOccurrence;
L051:     item sourceItem;
L052:     part affectedPart;
L053: 
L054:     action def OperationalAction {}
L055:     action operationalAction : OperationalAction;
L056: 
L057:     connection inlineMultiCausation : MultiCausation {
L058:         end cause1 : Occurrences::Occurrence [1] references sourceOccurrence;
L059:         end cause2 : Occurrences::Occurrence [1] references sourceItem;
L060:         end effect1 : Occurrences::Occurrence [1] references affectedPart;
L061:         end effect2 : Occurrences::Occurrence [1] references operationalAction;
L062:     }
L063: 
L064:     connection namedRoleMultiCausation : MultiCausation {
L065:         end cause1 : Occurrences::Occurrence [1] references sourceOccurrence;
L066:         end cause2 : Occurrences::Occurrence [1] references sourceItem;
L067:         end effect1 : Occurrences::Occurrence [1] references affectedPart;
L068:         end effect2 : Occurrences::Occurrence [1] references operationalAction;
L069:     }
L070: 
L071:     connection occurrenceCausesPart : Causation {
L072:         end cause : Occurrences::Occurrence [1] references sourceOccurrence;
L073:         end effect : Occurrences::Occurrence [1] references affectedPart;
L074:     }
L075: 
L076:     @CausationMetadata {
L077:         necessity = true;
L078:         probability = 0.1;
L079:     }
L080:     connection itemCausesOperationalAction : Causation {
L081:         end cause : Occurrences::Occurrence [1] references sourceItem;
L082:         end effect : Occurrences::Occurrence [1] references operationalAction;
L083:     }
L084: }
```

## Model B

```sysml
L001: package CauseEffectExample {
L002:     metadata def CausationMetadata {
L003:         attribute necessity : ScalarValues::Boolean;
L004:         attribute probability : ScalarValues::Real;
L005:     }
L006: 
L007:     connection def Causation {
L008:         end cause : Occurrences::Occurrence [1];
L009:         end effect : Occurrences::Occurrence [1];
L010:     }
L011: 
L012:     connection def MultiCausation {
L013:         end cause1 : Occurrences::Occurrence [1];
L014:         end cause2 : Occurrences::Occurrence [1];
L015:         end effect1 : Occurrences::Occurrence [1];
L016:         end effect2 : Occurrences::Occurrence [1];
L017:     }
L018: 
L019:     part def CausalEntity1 {}
L020:     part def CausalEntity2 {}
L021:     part def AffectedEntity1 {}
L022:     part def AffectedEntity2 {}
L023: 
L024:     connection def FourWayMultiCausation {
L025:         end cause1 : CausalEntity1 [1];
L026:         end cause2 : CausalEntity2 [1];
L027:         end effect1 : AffectedEntity1 [1];
L028:         end effect2 : AffectedEntity2 [1];
L029:     }
L030: 
L031:     part causalEntity1Part : CausalEntity1;
L032:     part causalEntity2Part : CausalEntity2;
L033:     part affectedEntity1Part : AffectedEntity1;
L034:     part affectedEntity2Part : AffectedEntity2;
L035: 
L036:     connection typedFourWayMultiCausation : FourWayMultiCausation {
L037:         end cause1 : CausalEntity1 [1] references causalEntity1Part;
L038:         end cause2 : CausalEntity2 [1] references causalEntity2Part;
L039:         end effect1 : AffectedEntity1 [1] references affectedEntity1Part;
L040:         end effect2 : AffectedEntity2 [1] references affectedEntity2Part;
L041:     }
L042: 
L043:     connection untypedFourWayMultiCausation {
L044:         end cause1 : CausalEntity1 [1] references causalEntity1Part;
L045:         end cause2 : CausalEntity2 [1] references causalEntity2Part;
L046:         end effect1 : AffectedEntity1 [1] references affectedEntity1Part;
L047:         end effect2 : AffectedEntity2 [1] references affectedEntity2Part;
L048:     }
L049: 
L050:     occurrence sourceOccurrence;
L051:     item sourceItem;
L052:     part affectedPart;
L053: 
L054:     action def OperationalAction {}
L055:     action operationalAction : OperationalAction;
L056: 
L057:     connection inlineMultiCausation : MultiCausation {
L058:         end cause1 : Occurrences::Occurrence [1] references sourceOccurrence;
L059:         end cause2 : Occurrences::Occurrence [1] references sourceItem;
L060:         end effect1 : Occurrences::Occurrence [1] references affectedPart;
L061:         end effect2 : Occurrences::Occurrence [1] references operationalAction;
L062:     }
L063: 
L064:     connection namedRoleMultiCausation : MultiCausation {
L065:         end cause1 : Occurrences::Occurrence [1] references sourceOccurrence;
L066:         end cause2 : Occurrences::Occurrence [1] references sourceItem;
L067:         end effect1 : Occurrences::Occurrence [1] references affectedPart;
L068:         end effect2 : Occurrences::Occurrence [1] references operationalAction;
L069:     }
L070: 
L071:     connection occurrenceCausesPart : Causation {
L072:         end cause : Occurrences::Occurrence [1] references sourceOccurrence;
L073:         end effect : Occurrences::Occurrence [1] references affectedPart;
L074:     }
L075: 
L076:     connection itemCausesOperationalAction : Causation {
L077:         @CausationMetadata {
L078:             necessity = true;
L079:             probability = 0.1;
L080:         }
L081:         end cause : Occurrences::Occurrence [1] references sourceItem;
L082:         end effect : Occurrences::Occurrence [1] references operationalAction;
L083:     }
L084: }
```

Compare Model A and Model B against the written specification and return ONLY the JSON report.
