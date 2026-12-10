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
L001: package EnterpriseSystemOfSystemsModel {
L002: 
L003:     part def Enterprise {
L004:         attribute name : ScalarValues::String;
L005:         attribute organizationalOwnershipBoundary : ScalarValues::String;
L006:     }
L007: 
L008:     part def System;
L009: 
L010:     part def System_a :> System;
L011:     part def System_b :> System;
L012:     part def System_c :> System;
L013: 
L014:     part def EnterpriseAlpha :> Enterprise {
L015:         attribute :>> name : ScalarValues::String = "alpha";
L016:         attribute :>> organizationalOwnershipBoundary : ScalarValues::String = "alpha";
L017:         part system_a1 : System_a;
L018:     }
L019: 
L020:     part def EnterpriseBeta :> Enterprise {
L021:         attribute :>> name : ScalarValues::String = "beta";
L022:         attribute :>> organizationalOwnershipBoundary : ScalarValues::String = "beta";
L023:         part system_a2 : System_a;
L024:         part system_b1 : System_b;
L025:     }
L026: 
L027:     part alpha : EnterpriseAlpha;
L028:     part beta : EnterpriseBeta;
L029: 
L030:     part def System_c1 :> System_c {
L031:         attribute configurationName : ScalarValues::String;
L032:         attribute organizationalOwnershipContext : ScalarValues::String;
L033:     }
L034: 
L035:     requirement def SystemOfSystemsRequirement {
L036:         doc /* A composite assembly is a true system-of-systems when its constituent systems originate from and remain contextualized within distinct owning enterprises. */
L037:     }
L038: 
L039:     requirement def NonSystemOfSystemsRequirement {
L040:         doc /* A composite assembly is not a system-of-systems when all constituent systems operate within the same owning enterprise. */
L041:     }
L042: 
L043:     requirement systemOfSystemsRequirement : SystemOfSystemsRequirement;
L044:     requirement nonSystemOfSystemsRequirement : NonSystemOfSystemsRequirement;
L045: 
L046:     part def NonSystemOfSystemsConfiguration :> System_c1 {
L047:         doc /* Combines beta.system_a2 and beta.system_b1; both constituent systems are owned by enterprise beta. */
L048:         attribute :>> configurationName : ScalarValues::String = "nonSystemOfSystemsConfiguration";
L049:         attribute :>> organizationalOwnershipContext : ScalarValues::String = "beta";
L050:         part system_a2 : System_a;
L051:         part system_b1 : System_b;
L052:         attribute owningEnterpriseOfSystemA2 : ScalarValues::String = "beta";
L053:         attribute owningEnterpriseOfSystemB1 : ScalarValues::String = "beta";
L054:         attribute isSystemOfSystems : ScalarValues::Boolean = false;
L055:         satisfy nonSystemOfSystemsRequirement;
L056:     }
L057: 
L058:     part def SystemOfSystemsConfiguration :> System_c1 {
L059:         doc /* Combines alpha.system_a1 and beta.system_a2; the constituent systems are owned by distinct enterprises alpha and beta. */
L060:         attribute :>> configurationName : ScalarValues::String = "systemOfSystemsConfiguration";
L061:         attribute :>> organizationalOwnershipContext : ScalarValues::String = "alpha and beta";
L062:         part system_a1 : System_a;
L063:         part system_a2 : System_a;
L064:         attribute owningEnterpriseOfSystemA1 : ScalarValues::String = "alpha";
L065:         attribute owningEnterpriseOfSystemA2 : ScalarValues::String = "beta";
L066:         attribute isSystemOfSystems : ScalarValues::Boolean = true;
L067:         satisfy systemOfSystemsRequirement;
L068:     }
L069: 
L070:     part nonSystemOfSystemsConfiguration : NonSystemOfSystemsConfiguration;
L071:     part systemOfSystemsConfiguration : SystemOfSystemsConfiguration;
L072: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
