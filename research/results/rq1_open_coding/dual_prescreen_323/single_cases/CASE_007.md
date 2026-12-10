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
L002: 	doc
L003: 	/*
L004: 	 * Behavioral workflow specification of a monitored activity with concurrent
L005: 	 * (forked) execution and forced termination control. The monitored activity
L006: 	 * forks immediately on start into two parallel branches:
L007: 	 *   Branch 1: monitor the critical activity, execute the critical activity,
L008: 	 *             then reach the internal termination (stop) step.
L009: 	 *   Branch 2: wait for the timeout condition, then reach the same stop step.
L010: 	 * The shared stop step is the termination step: reaching it halts all remaining
L011: 	 * concurrent execution inside the enclosing monitored activity, whether the
L012: 	 * critical task sequence completes normally or the timeout elapses first.
L013: 	 */
L014: 
L015: 	private import Actions::*;
L016: 
L017: 	/* ------------------------------------------------------------------
L018: 	 * Reusable operations (action definitions)
L019: 	 * ------------------------------------------------------------------ */
L020: 
L021: 	action def MonitorCriticalActivity {
L022: 		doc /* Reusable operation: monitoring of the critical activity. */
L023: 	}
L024: 
L025: 	action def ExecuteCriticalActivity {
L026: 		doc /* Reusable operation: execution of the critical activity itself. */
L027: 	}
L028: 
L029: 	action def WaitForTimeout {
L030: 		doc /* Reusable operation: waiting for the timeout condition. */
L031: 	}
L032: 
L033: 	/* ------------------------------------------------------------------
L034: 	 * Monitored activity: forked branches with shared terminate (stop) step
L035: 	 * ------------------------------------------------------------------ */
L036: 
L037: 	action def MonitoredActivity {
L038: 		doc
L039: 		/*
L040: 		 * Enclosing monitored activity. Immediately after start, execution is
L041: 		 * forked into two concurrent branches. Both branches flow directly to
L042: 		 * the shared termination action 'stop', which terminates the performance
L043: 		 * of this enclosing MonitoredActivity and thereby all remaining
L044: 		 * concurrent execution of the workflow.
L045: 		 */
L046: 
L047: 		/* Immediate fork into two parallel branches upon starting */
L048: 		first start then forkConcurrentBranches;
L049: 
L050: 		fork forkConcurrentBranches;
L051: 
L052: 		/* Branch 1: monitoring action, then critical activity operation */
L053: 		action monitor : MonitorCriticalActivity;
L054: 		action executeCritical : ExecuteCriticalActivity;
L055: 
L056: 		/* Branch 2: timeout wait action */
L057: 		action waitTimeout : WaitForTimeout;
L058: 
L059: 		/*
L060: 		 * Shared internal termination step. This is the terminate step of the
L061: 		 * enclosing MonitoredActivity: with no referent argument it terminates
L062: 		 * its containing action, i.e. the enclosing MonitoredActivity, stopping
L063: 		 * every still-executing parallel branch of the workflow.
L064: 		 */
L065: 		action stop {
L066: 			doc
L067: 			/*
L068: 			 * Termination (terminate) step of the enclosing MonitoredActivity.
L069: 			 * Reaching this step ends the performance of the containing
L070: 			 * monitored activity and halts all remaining concurrent execution.
L071: 			 */
L072: 		}
L073: 
L074: 		/* Branch 1 succession: fork -> monitor -> critical activity -> stop */
L075: 		first forkConcurrentBranches then monitor;
L076: 		first monitor then executeCritical;
L077: 		first executeCritical then stop;
L078: 
L079: 		/* Branch 2 succession: fork -> timeout wait -> stop */
L080: 		first forkConcurrentBranches then waitTimeout;
L081: 		first waitTimeout then stop;
L082: 	}
L083: 
L084: 	/* ------------------------------------------------------------------
L085: 	 * Overall workflow usage
L086: 	 * ------------------------------------------------------------------ */
L087: 
L088: 	action monitoredActivity : MonitoredActivity {
L089: 		doc /* The overall monitored workflow instance. */
L090: 	}
L091: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
