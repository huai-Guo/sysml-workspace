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

This trade study specification establishes an analytical decision framework for comparing and selecting candidate propulsion components against a maximization requirement. A component type Engine is instantiated into two alternative design candidates, engine1 and engine2. To determine the optimal configuration, an analysis named engineTradeStudy instantiates a TradeStudy over a subject collection containing one or more Engine alternatives, specifically bound to the candidate pair engine1 and engine2.

The trade study operates under a MaximizeObjective goal, which requires evaluating each candidate so the highest-scoring option is chosen. For this purpose, the analysis overrides the evaluationFunction calculation, taking an Engine candidate as input and returning a real-valued performance score. Upon evaluating all candidates against this scoring requirement, the trade study must return the selected Engine part as its final analysis output.

## Candidate OMG SysML v2 Model

```sysml
L001: package EngineTradeStudyModel {
L002:     private import ScalarValues::*;
L003: 
L004:     part def Engine {
L005:         attribute performanceScore : Real;
L006:     }
L007: 
L008:     part engine1 : Engine {
L009:         attribute :>> performanceScore = 0.82;
L010:     }
L011: 
L012:     part engine2 : Engine {
L013:         attribute :>> performanceScore = 0.91;
L014:     }
L015: 
L016:     part def MaximizeObjective {
L017:         attribute direction : String = "maximize";
L018:         attribute criterion : String = "performanceScore";
L019:     }
L020: 
L021:     calc def EvaluationFunction {
L022:         in candidate : Engine;
L023:         out score : Real;
L024:     }
L025: 
L026:     calc def EngineEvaluationFunction :> EvaluationFunction {
L027:         in :>> candidate : Engine;
L028:         out :>> score : Real = candidate.performanceScore;
L029:     }
L030: 
L031:     analysis def TradeStudy {
L032:         subject candidateAlternatives : Engine[1..*];
L033:         calc evaluationFunction : EvaluationFunction;
L034:         return selected : Engine;
L035:     }
L036: 
L037:     analysis def EngineTradeStudy :> TradeStudy {
L038:         subject :>> candidateAlternatives : Engine[1..*];
L039:         part maximizeObjective : MaximizeObjective;
L040:         calc :>> evaluationFunction : EngineEvaluationFunction;
L041:         return :>> selected : Engine;
L042:     }
L043: 
L044:     analysis engineTradeStudy : EngineTradeStudy {
L045:         subject :>> candidateAlternatives : Engine[1..*] = (engine1, engine2);
L046:         part :>> maximizeObjective : MaximizeObjective;
L047:         calc :>> evaluationFunction : EngineEvaluationFunction;
L048:         return :>> selected : Engine = engine2;
L049:     }
L050: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
