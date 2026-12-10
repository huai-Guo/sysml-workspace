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

Model a medical device failure causality chain linking subsystem battery faults to device malfunction and patient impact. Represent a medical device assembly containing an internal battery component and referencing an external patient entity. Within the battery component, define two failure event occurrences: battery depletion and inability to be charged. At the medical device level, define a device-failure event occurrence, and within the referenced patient entity, define a therapy-delayed event occurrence. Capture the fault propagation logic using two causal connections. First, establish a multi-causation relationship in which both the battery depletion event and the battery cannot-be-charged event jointly act as causes producing the device-failure effect. Second, define a direct causation link connecting the device-failure event to the patient therapy-delayed event.

## Candidate OMG SysML v2 Model

```sysml
L001: package MedicalDeviceFailureCausality {
L002: 
L003:     occurrence def BatteryDepletionEvent;
L004:     occurrence def BatteryCannotBeChargedEvent;
L005:     occurrence def DeviceFailureEvent;
L006:     occurrence def TherapyDelayedEvent;
L007: 
L008:     part def Battery {
L009:         occurrence batteryDepletion : BatteryDepletionEvent;
L010:         occurrence batteryCannotBeCharged : BatteryCannotBeChargedEvent;
L011:     }
L012: 
L013:     part def Patient {
L014:         occurrence therapyDelayed : TherapyDelayedEvent;
L015:     }
L016: 
L017:     part def MedicalDevice {
L018:         part battery : Battery;
L019:         ref patient : Patient;
L020: 
L021:         occurrence deviceFailure : DeviceFailureEvent;
L022: 
L023:         connect battery.batteryDepletion to deviceFailure;
L024:         connect battery.batteryCannotBeCharged to deviceFailure;
L025: 
L026:         connect deviceFailure to patient.therapyDelayed;
L027:     }
L028: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
