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

Audit the candidate model against the written specification and return ONLY the JSON report.
