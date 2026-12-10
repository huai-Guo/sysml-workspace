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
L001: package ExplicitLifecycleTerminationSpecification {
L002:     doc
L003:     /*
L004:      * Behavioral specification of explicit lifecycle termination across a processing
L005:      * component and its associated workflow operations.
L006:      *
L007:      * The architecture defines a workflow process action type (WorkflowProcess) and a
L008:      * processor component (Processor) that owns an internal process action and maintains
L009:      * a reference to an active workflow process.
L010:      *
L011:      * A dedicated termination operation (terminateProcessing) accepts a target processor
L012:      * instance as an input parameter and performs two sequential termination steps:
L013:      *   1. forcibly terminate the referenced workflow process executing on the processor;
L014:      *   2. terminate the processor component itself, halting all internal processing.
L015:      */
L016: 
L017:     private import ScalarValues::*;
L018: 
L019:     // ------------------------------------------------------------------
L020:     // Behavioral type: workflow process
L021:     // ------------------------------------------------------------------
L022:     action def WorkflowProcess {
L023:         doc
L024:         /*
L025:          * Workflow process behavior. Instances of this action type represent the
L026:          * workflow operations executed on (and referenced by) a processor, and are
L027:          * the behavioral targets of explicit termination.
L028:          */
L029:     }
L030: 
L031:     // ------------------------------------------------------------------
L032:     // Structural component: processor
L033:     // ------------------------------------------------------------------
L034:     part def Processor {
L035:         doc
L036:         /*
L037:          * Processing component hosting workflow processing activities. It owns an
L038:          * internal process action and maintains a reference to the active workflow
L039:          * process executing on it. Both are subject to explicit lifecycle termination.
L040:          */
L041: 
L042:         perform action internalProcess : WorkflowProcess {
L043:             doc /* Internal process action owned and performed by the processor. */
L044:         }
L045: 
L046:         ref action activeWorkflowProcess : WorkflowProcess {
L047:             doc
L048:             /*
L049:              * Reference to the active workflow process executing on this processor.
L050:              * This is the process forcibly terminated by the first termination step.
L051:              */
L052:         }
L053:     }
L054: 
L055:     // ------------------------------------------------------------------
L056:     // Termination operations (primitive control steps)
L057:     // ------------------------------------------------------------------
L058:     action def TerminateWorkflowProcess {
L059:         doc /* Forcibly terminates a referenced workflow process instance. */
L060: 
L061:         in process : WorkflowProcess;
L062:         in force : Boolean;
L063: 
L064:         // Explicit lifecycle termination of the referenced workflow process.
L065:         terminate process;
L066:     }
L067: 
L068:     action def TerminateProcessor {
L069:         doc
L070:         /*
L071:          * Terminates the processor component itself, halting all internal
L072:          * processing activities (including its owned internal process action).
L073:          */
L074: 
L075:         in processor : Processor;
L076: 
L077:         // Explicit lifecycle termination of the hosting processor component.
L078:         terminate processor;
L079:     }
L080: 
L081:     // ------------------------------------------------------------------
L082:     // External shutdown control step
L083:     // ------------------------------------------------------------------
L084:     action def TerminateProcessing {
L085:         doc
L086:         /*
L087:          * Dedicated external shutdown control operation. Given a target processor,
L088:          * it first forcibly terminates the workflow process referenced by that
L089:          * processor, then terminates the processor component itself.
L090:          */
L091: 
L092:         in target : Processor;
L093: 
L094:         // Sequential ordering of the two termination steps
L095:         first start;
L096:         then terminateReferencedProcess;
L097:         then terminateProcessorComponent;
L098:         then done;
L099: 
L100:         action terminateReferencedProcess : TerminateWorkflowProcess {
L101:             doc /* Step 1: forcibly terminate the referenced active workflow process. */
L102:             in process = target.activeWorkflowProcess;
L103:             in force = true;
L104: 
L105:             // Forcible termination of the active workflow process occurrence.
L106:             terminate target.activeWorkflowProcess;
L107:         }
L108: 
L109:         action terminateProcessorComponent : TerminateProcessor {
L110:             doc /* Step 2: terminate the hosting processor component. */
L111:             in processor = target;
L112: 
L113:             // Termination of the processor component and its internal processing.
L114:             terminate target;
L115:         }
L116: 
L117:         // Explicit succession between the two termination steps
L118:         succession shutdownSequence
L119:             first terminateReferencedProcess
L120:             then terminateProcessorComponent;
L121:     }
L122: 
L123:     // ------------------------------------------------------------------
L124:     // Requirement captured by the shutdown control step
L125:     // ------------------------------------------------------------------
L126:     requirement def ExplicitTerminationRequirement {
L127:         doc
L128:         /*
L129:          * Invoking terminateProcessing on a target processor shall first forcibly
L130:          * terminate the workflow process referenced by that processor, and shall then
L131:          * terminate the processor component itself, halting all internal processing
L132:          * activities.
L133:          */
L134:         subject target : Processor;
L135:     }
L136: 
L137:     // ------------------------------------------------------------------
L138:     // Demonstration context: control step cleanly shutting down a processor
L139:     // ------------------------------------------------------------------
L140:     part terminationContext {
L141:         doc
L142:         /*
L143:          * Context demonstrating how a control step cleanly shuts down both the
L144:          * referenced behavioral process and the structural component hosting it.
L145:          */
L146: 
L147:         part processor : Processor {
L148:             doc /* The processor instance targeted by the shutdown control step. */
L149:         }
L150: 
L151:         action terminateProcessing : TerminateProcessing {
L152:             doc /* Invocation of the termination operation on the hosted processor. */
L153:             in target = processor;
L154:         }
L155:     }
L156: 
L157:     // ------------------------------------------------------------------
L158:     // Satisfaction of the explicit termination requirement by the demonstrated
L159:     // processor design, which hosts the terminateProcessing shutdown control step.
L160:     // ------------------------------------------------------------------
L161:     satisfy requirement explicitTermination : ExplicitTerminationRequirement
L162:         by terminationContext.processor {
L163:         doc
L164:         /*
L165:          * The target processor of the demonstration context satisfies the explicit
L166:          * termination requirement: its hosted terminateProcessing control step first
L167:          * forcibly terminates terminationContext.processor.activeWorkflowProcess and
L168:          * then terminates terminationContext.processor itself.
L169:          */
L170:     }
L171: }
```

## Model B

```sysml
L001: package ExplicitLifecycleTerminationSpecification {
L002:     doc
L003:     /*
L004:      * Behavioral specification of explicit lifecycle termination across a processing
L005:      * component and its associated workflow operations.
L006:      *
L007:      * The architecture defines a workflow process action type (WorkflowProcess) and a
L008:      * processor component (Processor) that owns an internal process action and maintains
L009:      * a reference to an active workflow process.
L010:      *
L011:      * A dedicated termination operation (terminateProcessing) accepts a target processor
L012:      * instance as an input parameter and performs two sequential termination steps:
L013:      *   1. forcibly terminate the referenced workflow process executing on the processor;
L014:      *   2. terminate the processor component itself, halting all internal processing.
L015:      */
L016: 
L017:     private import ScalarValues::*;
L018: 
L019:     // ------------------------------------------------------------------
L020:     // Behavioral type: workflow process
L021:     // ------------------------------------------------------------------
L022:     action def WorkflowProcess {
L023:         doc
L024:         /*
L025:          * Workflow process behavior. Instances of this action type represent the
L026:          * workflow operations executed on (and referenced by) a processor, and are
L027:          * the behavioral targets of explicit termination.
L028:          */
L029:     }
L030: 
L031:     // ------------------------------------------------------------------
L032:     // Structural component: processor
L033:     // ------------------------------------------------------------------
L034:     part def Processor {
L035:         doc
L036:         /*
L037:          * Processing component hosting workflow processing activities. It owns an
L038:          * internal process action and maintains a reference to the active workflow
L039:          * process executing on it. Both are subject to explicit lifecycle termination.
L040:          */
L041: 
L042:         perform action internalProcess : WorkflowProcess {
L043:             doc /* Internal process action owned and performed by the processor. */
L044:         }
L045: 
L046:         ref action activeWorkflowProcess : WorkflowProcess {
L047:             doc
L048:             /*
L049:              * Reference to the active workflow process executing on this processor.
L050:              * This is the process forcibly terminated by the first termination step.
L051:              */
L052:         }
L053:     }
L054: 
L055:     // ------------------------------------------------------------------
L056:     // Termination operations (primitive control steps)
L057:     // ------------------------------------------------------------------
L058:     action def TerminateWorkflowProcess {
L059:         doc /* Forcibly terminates a referenced workflow process instance. */
L060: 
L061:         in process : WorkflowProcess;
L062:         in force : Boolean;
L063:     }
L064: 
L065:     action def TerminateProcessor {
L066:         doc
L067:         /*
L068:          * Terminates the processor component itself, halting all internal
L069:          * processing activities (including its owned internal process action).
L070:          */
L071: 
L072:         in processor : Processor;
L073:     }
L074: 
L075:     // ------------------------------------------------------------------
L076:     // External shutdown control step
L077:     // ------------------------------------------------------------------
L078:     action def TerminateProcessing {
L079:         doc
L080:         /*
L081:          * Dedicated external shutdown control operation. Given a target processor,
L082:          * it first forcibly terminates the workflow process referenced by that
L083:          * processor, then terminates the processor component itself.
L084:          */
L085: 
L086:         in target : Processor;
L087: 
L088:         // Sequential ordering of the two termination steps
L089:         first start;
L090:         then terminateReferencedProcess;
L091:         then terminateProcessorComponent;
L092:         then done;
L093: 
L094:         action terminateReferencedProcess : TerminateWorkflowProcess {
L095:             doc /* Step 1: forcibly terminate the referenced active workflow process. */
L096:             in process = target.activeWorkflowProcess;
L097:             in force = true;
L098:         }
L099: 
L100:         action terminateProcessorComponent : TerminateProcessor {
L101:             doc /* Step 2: terminate the hosting processor component. */
L102:             in processor = target;
L103:         }
L104: 
L105:         // Explicit succession between the two termination steps
L106:         succession shutdownSequence
L107:             first terminateReferencedProcess
L108:             then terminateProcessorComponent;
L109:     }
L110: 
L111:     // ------------------------------------------------------------------
L112:     // Requirement captured by the shutdown control step
L113:     // ------------------------------------------------------------------
L114:     requirement def ExplicitTerminationRequirement {
L115:         doc
L116:         /*
L117:          * Invoking terminateProcessing on a target processor shall first forcibly
L118:          * terminate the workflow process referenced by that processor, and shall then
L119:          * terminate the processor component itself, halting all internal processing
L120:          * activities.
L121:          */
L122:         subject target : Processor;
L123:     }
L124: 
L125:     // ------------------------------------------------------------------
L126:     // Demonstration context: control step cleanly shutting down a processor
L127:     // ------------------------------------------------------------------
L128:     part terminationContext {
L129:         doc
L130:         /*
L131:          * Context demonstrating how a control step cleanly shuts down both the
L132:          * referenced behavioral process and the structural component hosting it.
L133:          */
L134: 
L135:         part processor : Processor {
L136:             doc /* The processor instance targeted by the shutdown control step. */
L137:         }
L138: 
L139:         action terminateProcessing : TerminateProcessing {
L140:             doc /* Invocation of the termination operation on the hosted processor. */
L141:             in target = processor;
L142:         }
L143:     }
L144: 
L145:     // ------------------------------------------------------------------
L146:     // Satisfaction of the explicit termination requirement by the demonstrated
L147:     // processor design, which hosts the terminateProcessing shutdown control step.
L148:     // ------------------------------------------------------------------
L149:     satisfy requirement explicitTermination : ExplicitTerminationRequirement
L150:         by terminationContext.processor {
L151:         doc
L152:         /*
L153:          * The target processor of the demonstration context satisfies the explicit
L154:          * termination requirement: its hosted terminateProcessing control step first
L155:          * forcibly terminates terminationContext.processor.activeWorkflowProcess and
L156:          * then terminates terminationContext.processor itself.
L157:          */
L158:     }
L159: }
```

Compare Model A and Model B against the written specification and return ONLY the JSON report.
