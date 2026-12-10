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

This enterprise architecture model distinguishes a true system-of-systems from a single-enterprise system aggregation based on organizational ownership boundaries. The foundational structure defines an enterprise concept alongside three generic system types: System_a, System_b, and System_c.

Two specific individual enterprises establish the ownership context. Enterprise alpha hosts one constituent system, system_a1, whereas enterprise beta hosts two constituent systems, system_a2 and system_b1. Using specialized configurations of System_c1, the model contrasts two composite assemblies. The first configuration combines system_a2 and system_b1 and explicitly represents a non-system-of-systems because both constituent systems operate within the same owning enterprise. Conversely, the second configuration combines system_a1 and system_a2 and constitutes a true system-of-systems because its constituent systems originate from and remain contextualized within distinct enterprises.

## Candidate OMG SysML v2 Model

```sysml
L001: package EnterpriseArchitecture {
L002: 
L003:     part def Enterprise {
L004:         part hostedSystem : System [1..*];
L005:     }
L006: 
L007:     abstract part def System {
L008:         ref part owner : Enterprise [0..1];
L009:     }
L010: 
L011:     part def System_a :> System;
L012:     part def System_b :> System;
L013: 
L014:     part def System_c :> System {
L015:         ref part constituentSystem : System [2..*];
L016:         attribute isSystemOfSystems : ScalarValues::Boolean;
L017:     }
L018: 
L019:     part def System_c1 :> System_c {
L020:         ref part constituentSystem :>> constituentSystem : System [2];
L021:     }
L022: 
L023:     part def System_c1_NonSystemOfSystems :> System_c1 {
L024:         attribute isSystemOfSystems :>> isSystemOfSystems : ScalarValues::Boolean = false;
L025: 
L026:         ref part system_a2 :> constituentSystem : System_a [1];
L027:         ref part system_b1 :> constituentSystem : System_b [1];
L028: 
L029:         assert constraint nonSystemOfSystemsClassification {
L030:             isSystemOfSystems == false and
L031:             system_a2.owner == system_b1.owner
L032:         }
L033:     }
L034: 
L035:     part def System_c1_SystemOfSystems :> System_c1 {
L036:         attribute isSystemOfSystems :>> isSystemOfSystems : ScalarValues::Boolean = true;
L037: 
L038:         ref part system_a1 :> constituentSystem : System_a [1];
L039:         ref part system_a2 :> constituentSystem : System_a [1];
L040: 
L041:         assert constraint systemOfSystemsClassification {
L042:             isSystemOfSystems == true and
L043:             system_a1.owner != system_a2.owner
L044:         }
L045:     }
L046: 
L047:     part def EnterpriseArchitectureContext {
L048:         part alpha : Enterprise {
L049:             part hostedSystem :>> hostedSystem : System [1];
L050:             part system_a1 :> hostedSystem : System_a [1];
L051:         }
L052: 
L053:         part beta : Enterprise {
L054:             part hostedSystem :>> hostedSystem : System [2];
L055:             part system_a2 :> hostedSystem : System_a [1];
L056:             part system_b1 :> hostedSystem : System_b [1];
L057:         }
L058: 
L059:         part nonSystemOfSystemsAssembly : System_c1_NonSystemOfSystems;
L060:         part systemOfSystemsAssembly : System_c1_SystemOfSystems;
L061: 
L062:         bind alpha.system_a1.owner = alpha;
L063: 
L064:         bind beta.system_a2.owner = beta;
L065:         bind beta.system_b1.owner = beta;
L066: 
L067:         bind nonSystemOfSystemsAssembly.system_a2 = beta.system_a2;
L068:         bind nonSystemOfSystemsAssembly.system_b1 = beta.system_b1;
L069: 
L070:         bind systemOfSystemsAssembly.system_a1 = alpha.system_a1;
L071:         bind systemOfSystemsAssembly.system_a2 = beta.system_a2;
L072:     }
L073: 
L074:     part enterpriseArchitecture : EnterpriseArchitectureContext;
L075: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
