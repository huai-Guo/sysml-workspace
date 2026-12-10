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

This temporal architecture defines occurrence and lifetime structures for tracking system entities across discrete snapshots and continuous timeslices. A general occurrence type Occ contains an attribute a, a referenced occurrence occ1 of type Occ, an owned occurrence occ2 of type Occ, an item x, a part y, an individual snapshot s of type Ind, and a timeslice t. An instance occ of Occ further includes an owned occurrence o1 and a referenced occurrence o2, both typed as Occ, alongside an item z.

To capture unique entity lifetimes, an individual occurrence type Ind encapsulates a snapshot s2 and a timeslice t2. An individual instance ind conforms to both Ind and Occ, incorporating a snapshot s3, an individual timeslice t3 derived from ind itself, and an individual snapshot s4 of type Ind. Finally, an untyped occurrence o1 nests a child occurrence o2.

## Candidate OMG SysML v2 Model

```sysml
L001: occurrence def Occ {
L002:     attribute a;
L003:     ref occurrence occ1 : Occ;
L004:     occurrence occ2 : Occ;
L005:     item x;
L006:     part y;
L007:     individual occurrence s : Ind;
L008:     occurrence t;
L009: }
L010: 
L011: individual occurrence def Ind {
L012:     occurrence s2;
L013:     occurrence t2;
L014: }
L015: 
L016: occurrence occ : Occ {
L017:     occurrence o1 : Occ;
L018:     ref occurrence o2 : Occ;
L019:     item z;
L020: }
L021: 
L022: individual occurrence ind : Ind, Occ {
L023:     occurrence s3;
L024:     individual occurrence t3 :> ind;
L025:     individual occurrence s4 : Ind;
L026: }
L027: 
L028: occurrence o1 {
L029:     occurrence o2;
L030: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
