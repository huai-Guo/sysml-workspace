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

This behavioral process defines a structured control-flow action operating on an integer attribute i initialized to 0 and a boolean attribute b. First, a multi-branch conditional step updates i: if i is less than 0 it is assigned 0, else if i equals 0 it is assigned 1, and otherwise i is incremented by 1. A second conditional operation then increments i by 1 whenever i exceeds 0.

Following these branches, the sequence proceeds into a named loop step aLoop that decrements i by 1 while i remains greater than 0 until boolean condition b becomes true. Next, a sequential while-loop repeatedly decrements i by 1 as long as i exceeds 0, followed by an unconditional loop that decrements i by 1 until b holds. Finally, a for-loop iterates integer n over the sequence 1, 2, and 3, multiplying i by n on each step.

## Candidate OMG SysML v2 Model

```sysml
L001: package StructuredControlFlow {
L002:     private import ScalarValues::*;
L003: 
L004:     action def StructuredControlFlowAction {
L005:         attribute i : Integer = 0;
L006:         attribute b : Boolean;
L007: 
L008:         // Control-flow succession:
L009:         // MultiBranchConditionalUpdate -> SecondConditionalIncrement -> aLoop
L010:         // -> SequentialWhileLoop -> UnconditionalLoopUntilB -> FinalForLoop.
L011: 
L012:         // if (i < 0) { i := 0; }
L013:         // else if (i == 0) { i := 1; }
L014:         // else { i := i + 1; }
L015:         action MultiBranchConditionalUpdate {
L016:             attribute condition_i_less_than_0 : Boolean = i < 0;
L017:             attribute condition_i_equals_0 : Boolean = i == 0;
L018:             attribute condition_otherwise_i_greater_than_0 : Boolean = i > 0;
L019: 
L020:             action if_i_less_than_0_assign_i_0 {
L021:                 attribute iAssigned0 : Integer = 0;
L022:             }
L023: 
L024:             action else_if_i_equals_0_assign_i_1 {
L025:                 attribute iAssigned1 : Integer = 1;
L026:             }
L027: 
L028:             action else_increment_i_by_1 {
L029:                 attribute iAfterIncrementBy1 : Integer = i + 1;
L030:             }
L031:         }
L032: 
L033:         // if (i > 0) { i := i + 1; }
L034:         action SecondConditionalIncrement {
L035:             attribute condition_i_exceeds_0 : Boolean = i > 0;
L036:             attribute iAfterConditionalIncrement : Integer = i + 1;
L037: 
L038:             action increment_i_by_1 {
L039:                 attribute iIncrementedBy1 : Integer = i + 1;
L040:             }
L041:         }
L042: 
L043:         // loop aLoop while (i > 0) until (b) { i := i - 1; }
L044:         action aLoop {
L045:             attribute loopWhileGuard_i_greater_than_0 : Boolean = i > 0;
L046:             attribute loopUntilGuard_b : Boolean = b;
L047:             attribute bBecomesTrue : Boolean = b;
L048: 
L049:             action decrement_i_by_1_while_i_gt_0_until_b {
L050:                 attribute iAfterDecrementBy1 : Integer = i - 1;
L051:             }
L052:         }
L053: 
L054:         // while (i > 0) { i := i - 1; }
L055:         action SequentialWhileLoop {
L056:             attribute whileGuard_i_greater_than_0 : Boolean = i > 0;
L057: 
L058:             action repeated_decrement_i_by_1 {
L059:                 attribute iAfterDecrementBy1 : Integer = i - 1;
L060:             }
L061:         }
L062: 
L063:         // loop { i := i - 1; } until (b);
L064:         action UnconditionalLoopUntilB {
L065:             attribute untilGuard_b_holds : Boolean = b;
L066: 
L067:             action decrement_i_by_1_until_b_holds {
L068:                 attribute iAfterDecrementBy1 : Integer = i - 1;
L069:             }
L070:         }
L071: 
L072:         // for n : Integer in (1, 2, 3) { i := i * n; }
L073:         action FinalForLoop {
L074:             attribute n : Integer;
L075:             attribute nValue1 : Integer = 1;
L076:             attribute nValue2 : Integer = 2;
L077:             attribute nValue3 : Integer = 3;
L078:             attribute iAfterMultiplicationByN : Integer = i * n;
L079: 
L080:             action iteration_n_1 {
L081:                 // n := 1; i := i * n;
L082:                 attribute nAtStep : Integer = 1;
L083:                 attribute iAfterMultiplicationByN1 : Integer = i * nAtStep;
L084:             }
L085: 
L086:             action iteration_n_2 {
L087:                 // n := 2; i := i * n;
L088:                 attribute nAtStep : Integer = 2;
L089:                 attribute iAfterMultiplicationByN2 : Integer = i * nAtStep;
L090:             }
L091: 
L092:             action iteration_n_3 {
L093:                 // n := 3; i := i * n;
L094:                 attribute nAtStep : Integer = 3;
L095:                 attribute iAfterMultiplicationByN3 : Integer = i * nAtStep;
L096:             }
L097:         }
L098:     }
L099: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
