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

This behavioral workflow specification models a monitored activity with concurrent execution and forced termination control. The process relies on three reusable operations: monitoring a critical activity, executing the critical activity itself, and waiting for a timeout condition.

Upon starting, the monitored activity immediately forks into two parallel branches that execute concurrently. The first branch performs the monitoring action and the critical activity operation, followed by an internal termination step. The second branch performs the timeout wait action. Both parallel paths transition directly to a shared stop step configured to terminate the enclosing monitored activity. Consequently, whether the critical task sequence finishes normally or the timeout branch elapses first, reaching the termination action halts all remaining concurrent execution within the overall workflow.

## Candidate OMG SysML v2 Model

```sysml
L001: package MonitoredActivityWorkflow {
L002: 
L003:     action def MonitorCriticalActivity {}
L004:     action def ExecuteCriticalActivity {}
L005:     action def WaitForTimeoutCondition {}
L006: 
L007:     action def InternalTerminationStep {
L008:         terminate;
L009:     }
L010: 
L011:     action def TerminateEnclosingMonitoredActivity {
L012:         terminate;
L013:     }
L014: 
L015:     action def MonitoredActivity {
L016: 
L017:         action initialStart;
L018:         fork initialFork;
L019: 
L020:         action monitorCriticalActivity : MonitorCriticalActivity;
L021:         action executeCriticalActivity : ExecuteCriticalActivity;
L022:         action internalTermination : InternalTerminationStep;
L023: 
L024:         action waitForTimeout : WaitForTimeoutCondition;
L025: 
L026:         action stop : TerminateEnclosingMonitoredActivity;
L027: 
L028:         succession startToInitialStart first start then initialStart;
L029:         succession initialStartToFork first initialStart then initialFork;
L030: 
L031:         succession forkToMonitor first initialFork then monitorCriticalActivity;
L032:         succession monitorToExecute first monitorCriticalActivity then executeCriticalActivity;
L033:         succession executeToInternalTermination first executeCriticalActivity then internalTermination;
L034:         succession internalTerminationToStop first internalTermination then stop;
L035: 
L036:         succession forkToWait first initialFork then waitForTimeout;
L037:         succession waitToStop first waitForTimeout then stop;
L038:     }
L039: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
