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
L002:     item def CriticalActivity;
L003:     item def MonitoringResult;
L004:     item def TimeoutSignal;
L005: 
L006:     attribute def TimeoutDuration {
L007:         attribute seconds : ScalarValues::Real;
L008:     }
L009: 
L010:     action def MonitorCriticalActivity {
L011:         in activity : CriticalActivity;
L012:         out result : MonitoringResult;
L013:     }
L014: 
L015:     action def ExecuteCriticalActivity {
L016:         in activity : CriticalActivity;
L017:         out result : MonitoringResult;
L018:     }
L019: 
L020:     action def WaitForTimeout {
L021:         in duration : TimeoutDuration;
L022:         out signal : TimeoutSignal;
L023:     }
L024: 
L025:     action def InternalTerminationStep {
L026:     }
L027: 
L028:     requirement def TerminationHaltsExecution {
L029:         doc /* Reaching the shared stop step shall terminate the enclosing MonitoredActivity and halt all remaining concurrent execution. */
L030:     }
L031: 
L032:     action def MonitoredActivity {
L033:         fork startFork;
L034:         action monitor : MonitorCriticalActivity;
L035:         action execute : ExecuteCriticalActivity;
L036:         action internalTermination : InternalTerminationStep;
L037:         action waitTimeout : WaitForTimeout;
L038:         action stopStep terminate;
L039: 
L040:         succession succStartToFork first start then startFork;
L041:         succession succForkToMonitor first startFork then monitor;
L042:         succession succForkToWait first startFork then waitTimeout;
L043:         succession succMonitorToExecute first monitor then execute;
L044:         succession succExecuteToInternalTerm first execute then internalTermination;
L045:         succession succInternalTermToStop first internalTermination then stopStep;
L046:         succession succWaitToStop first waitTimeout then stopStep;
L047: 
L048:         requirement terminationRequirement : TerminationHaltsExecution;
L049:         satisfy terminationRequirement by stopStep;
L050:     }
L051: }
```

## Model B

```sysml
L001: package MonitoredActivityWorkflow {
L002:     item def CriticalActivity;
L003:     item def MonitoringResult;
L004:     item def TimeoutSignal;
L005: 
L006:     attribute def TimeoutDuration {
L007:         attribute seconds : ScalarValues::Real;
L008:     }
L009: 
L010:     action def MonitorCriticalActivity {
L011:         in activity : CriticalActivity;
L012:         out result : MonitoringResult;
L013:     }
L014: 
L015:     action def ExecuteCriticalActivity {
L016:         in activity : CriticalActivity;
L017:         out result : MonitoringResult;
L018:     }
L019: 
L020:     action def WaitForTimeout {
L021:         in duration : TimeoutDuration;
L022:         out signal : TimeoutSignal;
L023:     }
L024: 
L025:     action def InternalTerminationStep {
L026:         terminate;
L027:     }
L028: 
L029:     requirement def TerminationHaltsExecution {
L030:         doc /* Reaching the shared stop step shall terminate the enclosing MonitoredActivity and halt all remaining concurrent execution. */
L031:     }
L032: 
L033:     action def MonitoredActivity {
L034:         fork startFork;
L035:         action monitor : MonitorCriticalActivity;
L036:         action execute : ExecuteCriticalActivity;
L037:         action internalTermination : InternalTerminationStep;
L038:         action waitTimeout : WaitForTimeout;
L039:         action stopStep : Actions::TerminateAction;
L040: 
L041:         succession succStartToFork first start then startFork;
L042:         succession succForkToMonitor first startFork then monitor;
L043:         succession succForkToWait first startFork then waitTimeout;
L044:         succession succMonitorToExecute first monitor then execute;
L045:         succession succExecuteToInternalTerm first execute then internalTermination;
L046:         succession succInternalTermToStop first internalTermination then stopStep;
L047:         succession succWaitToStop first waitTimeout then stopStep;
L048: 
L049:         requirement terminationRequirement : TerminationHaltsExecution;
L050:         satisfy terminationRequirement by stopStep;
L051:     }
L052: }
```

Compare Model A and Model B against the written specification and return ONLY the JSON report.
