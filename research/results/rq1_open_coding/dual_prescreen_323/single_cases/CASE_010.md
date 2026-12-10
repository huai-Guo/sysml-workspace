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

This temporal behavior specification models time-varying attribute evolution for a transport component Transport2 using seconds as the unit of duration. An item type PwrCmd encapsulates an integer attribute pwrLevel. Component Transport2 tracks its startTime, a duration attribute elapseTime, and sets its local clock currentTime equal to startTime plus elapseTime, while producing an output item pwrCmd of type PwrCmd.

Across its overall portionOfLife timeslice, Transport2 initializes at the start snapshot with elapseTime equal to 0 s and pwrCmd.pwrLevel equal to 0, and concludes at the done snapshot with elapseTime equal to 2 s and pwrCmd.pwrLevel equal to 1. During an intermediate timeslice named transportPeriod spanning from a start snapshot at elapseTime 1 s to a done snapshot at elapseTime 1.5 s, pwrCmd.pwrLevel varies dynamically as twice the numeric value of elapseTime.

## Candidate OMG SysML v2 Model

```sysml
L001: package Transport2Temporal {
L002:     private import ScalarValues::*;
L003:     private import SI::*;
L004:     private import Occurrences::*;
L005: 
L006:     attribute def TimeInstant :> Real;
L007:     attribute def Duration :> Real;
L008: 
L009:     item def PwrCmd {
L010:         attribute pwrLevel : Integer;
L011:     }
L012: 
L013:     port def PwrCmdPort {
L014:         out item pwrCmd : PwrCmd;
L015:     }
L016: 
L017:     part def Transport2 {
L018:         attribute startTime : TimeInstant;
L019:         attribute elapseTime : Duration;
L020:         attribute currentTime : TimeInstant;
L021:         item pwrCmd : PwrCmd;
L022:         port pwrCmdOut : PwrCmdPort;
L023: 
L024:         constraint currentTimeEquation {
L025:             currentTime == startTime + elapseTime
L026:         }
L027: 
L028:         timeslice portionOfLife :>> Occurrence::portionOfLife {
L029:             snapshot start {
L030:                 assert constraint portionStartCondition {
L031:                     elapseTime == 0 [s] and pwrCmd.pwrLevel == 0
L032:                 }
L033:             }
L034: 
L035:             snapshot doneSnapshot {
L036:                 assert constraint portionDoneCondition {
L037:                     elapseTime == 2 [s] and pwrCmd.pwrLevel == 1
L038:                 }
L039:             }
L040: 
L041:             timeslice transportPeriod {
L042:                 snapshot start {
L043:                     assert constraint transportStartCondition {
L044:                         elapseTime == 1 [s]
L045:                     }
L046:                 }
L047: 
L048:                 snapshot doneSnapshot {
L049:                     assert constraint transportDoneCondition {
L050:                         elapseTime == 1.5 [s]
L051:                     }
L052:                 }
L053: 
L054:                 assert constraint transportPwrLevelCondition {
L055:                     pwrCmd.pwrLevel == 2 * (elapseTime / 1 [s])
L056:                 }
L057:             }
L058:         }
L059:     }
L060: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
