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

This behavioral specification models explicit lifecycle termination across a processing component and its associated workflow operations. The architecture defines a workflow process action type alongside a processor component that owns an internal process action and maintains a reference to an active workflow process.

To support external shutdown control, a dedicated termination operation named terminateProcessing accepts a target processor instance as an input parameter. When invoked, this action performs two sequential termination steps: first, it forcibly terminates the referenced workflow process executing on the processor, and second, it terminates the processor component itself, halting all internal processing activities. Together, these elements demonstrate how a control step can cleanly shut down both referenced behavioral processes and the structural components hosting them.

## Model A

```sysml
L001: package LifecycleTermination {
L002:     action def WorkflowProcess;
L003: 
L004:     part def Processor {
L005:         action internalProcess;
L006:         ref action activeWorkflow : WorkflowProcess [0..1];
L007:     }
L008: 
L009:     action def TerminateWorkflowProcess {
L010:         in ref workflowProcess : WorkflowProcess;
L011:         terminate workflowProcess;
L012:     }
L013: 
L014:     action def TerminateProcessor {
L015:         in ref processor : Processor;
L016:         terminate processor;
L017:     }
L018: 
L019:     action def terminateProcessing {
L020:         in ref targetProcessor : Processor;
L021: 
L022:         action terminateWorkflow : TerminateWorkflowProcess {
L023:             in workflowProcess = targetProcessor.activeWorkflow;
L024:         }
L025: 
L026:         action terminateProcessor : TerminateProcessor {
L027:             in processor = targetProcessor;
L028:         }
L029: 
L030:         first terminateWorkflow then terminateProcessor;
L031:     }
L032: }
```

## Model B

```sysml
L001: package LifecycleTermination {
L002:     action def WorkflowProcess;
L003: 
L004:     part def Processor {
L005:         action internalProcess;
L006:         ref action activeWorkflow : WorkflowProcess [0..1];
L007:     }
L008: 
L009:     action def TerminateWorkflowProcess {
L010:         in workflowProcess : WorkflowProcess;
L011:     }
L012: 
L013:     action def TerminateProcessor {
L014:         in processor : Processor;
L015:     }
L016: 
L017:     action def terminateProcessing {
L018:         in targetProcessor : Processor;
L019: 
L020:         action terminateWorkflow : TerminateWorkflowProcess {
L021:             in workflowProcess = targetProcessor.activeWorkflow;
L022:         }
L023: 
L024:         action terminateProcessor : TerminateProcessor {
L025:             in processor = targetProcessor;
L026:         }
L027: 
L028:         first terminateWorkflow then terminateProcessor;
L029:     }
L030: }
```

Compare Model A and Model B against the written specification and return ONLY the JSON report.
