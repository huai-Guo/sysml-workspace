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

This behavioral workflow specification models a monitored activity with concurrent execution and forced termination control. The process relies on three reusable operations: monitoring a critical activity, executing the critical activity itself, and waiting for a timeout condition.

Upon starting, the monitored activity immediately forks into two parallel branches that execute concurrently. The first branch performs the monitoring action and the critical activity operation, followed by an internal termination step. The second branch performs the timeout wait action. Both parallel paths transition directly to a shared stop step configured to terminate the enclosing monitored activity. Consequently, whether the critical task sequence finishes normally or the timeout branch elapses first, reaching the termination action halts all remaining concurrent execution within the overall workflow.

## Model A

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
L072: 
L073: 			/* Explicit lifecycle termination of the monitored activity */
L074: 			terminate;
L075: 		}
L076: 
L077: 		/* Branch 1 succession: fork -> monitor -> critical activity -> stop */
L078: 		first forkConcurrentBranches then monitor;
L079: 		first monitor then executeCritical;
L080: 		first executeCritical then stop;
L081: 
L082: 		/* Branch 2 succession: fork -> timeout wait -> stop */
L083: 		first forkConcurrentBranches then waitTimeout;
L084: 		first waitTimeout then stop;
L085: 	}
L086: 
L087: 	/* ------------------------------------------------------------------
L088: 	 * Overall workflow usage
L089: 	 * ------------------------------------------------------------------ */
L090: 
L091: 	action monitoredActivity : MonitoredActivity {
L092: 		doc /* The overall monitored workflow instance. */
L093: 	}
L094: }
```

## Model B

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

Compare Model A and Model B against the written specification and return ONLY the JSON report.
