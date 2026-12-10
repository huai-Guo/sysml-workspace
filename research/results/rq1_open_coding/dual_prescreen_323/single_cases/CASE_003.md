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

This behavioral specification models explicit lifecycle termination across a processing component and its associated workflow operations. The architecture defines a workflow process action type alongside a processor component that owns an internal process action and maintains a reference to an active workflow process.

To support external shutdown control, a dedicated termination operation named terminateProcessing accepts a target processor instance as an input parameter. When invoked, this action performs two sequential termination steps: first, it forcibly terminates the referenced workflow process executing on the processor, and second, it terminates the processor component itself, halting all internal processing activities. Together, these elements demonstrate how a control step can cleanly shut down both referenced behavioral processes and the structural components hosting them.

## Candidate OMG SysML v2 Model

```sysml
L001: package LifecycleTermination {
L002:     action def WorkflowProcess;
L003: 
L004:     part def Processor {
L005:         action internalProcess : WorkflowProcess;
L006:         ref action activeWorkflowProcess : WorkflowProcess;
L007:         // activeWorkflowProcess is the referenced active WorkflowProcess executing on this Processor.
L008:     }
L009: 
L010:     action def ForceTerminateWorkflowProcess {
L011:         in part targetProcessor : Processor;
L012:         // Forcibly terminates the referenced active workflow process executing on the target processor.
L013:         // terminate targetProcessor.activeWorkflowProcess;
L014:     }
L015: 
L016:     action def TerminateProcessorComponent {
L017:         in part targetProcessor : Processor;
L018:         // Terminates the target processor component itself, halting internalProcess and all other internal processing activities.
L019:         // terminate targetProcessor;
L020:     }
L021: 
L022:     action def terminateProcessing {
L023:         in part targetProcessor : Processor;
L024: 
L025:         // First termination step: forcibly shut down targetProcessor.activeWorkflowProcess.
L026:         action forceTerminateWorkflowProcess : ForceTerminateWorkflowProcess;
L027: 
L028:         // Second termination step: shut down the targetProcessor itself.
L029:         action terminateProcessorComponent : TerminateProcessorComponent;
L030: 
L031:         succession terminationSequence first forceTerminateWorkflowProcess then terminateProcessorComponent;
L032:     }
L033: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
