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
L001: package EnterpriseArchitectureModel {
L002: 
L003:     enum def AggregationClassification {
L004:         non_system_of_systems;
L005:         system_of_systems;
L006:     }
L007: 
L008:     part def System;
L009: 
L010:     part def System_a :> System;
L011:     part def System_b :> System;
L012: 
L013:     part def System_c :> System {
L014:         ref part constituentSystems : System [2];
L015:         attribute requiredConstituentCount : ScalarValues::Integer = 2;
L016:     }
L017: 
L018:     part def Enterprise {
L019:         part hostedSystems : System [*];
L020:     }
L021: 
L022:     part def System_a1 :> System_a {
L023:         attribute systemName : ScalarValues::String = "system_a1";
L024:         attribute owningEnterpriseName : ScalarValues::String = "Enterprise alpha";
L025:     }
L026: 
L027:     part def System_a2 :> System_a {
L028:         attribute systemName : ScalarValues::String = "system_a2";
L029:         attribute owningEnterpriseName : ScalarValues::String = "Enterprise beta";
L030:     }
L031: 
L032:     part def System_b1 :> System_b {
L033:         attribute systemName : ScalarValues::String = "system_b1";
L034:         attribute owningEnterpriseName : ScalarValues::String = "Enterprise beta";
L035:     }
L036: 
L037:     part def Enterprise_alpha :> Enterprise {
L038:         attribute enterpriseName : ScalarValues::String = "Enterprise alpha";
L039:         attribute hostedSystemCount : ScalarValues::Integer = 1;
L040: 
L041:         part system_a1 : System_a1 [1];
L042:     }
L043: 
L044:     part def Enterprise_beta :> Enterprise {
L045:         attribute enterpriseName : ScalarValues::String = "Enterprise beta";
L046:         attribute hostedSystemCount : ScalarValues::Integer = 2;
L047: 
L048:         part system_a2 : System_a2 [1];
L049:         part system_b1 : System_b1 [1];
L050:     }
L051: 
L052:     part enterprise_alpha : Enterprise_alpha;
L053:     part enterprise_beta : Enterprise_beta;
L054: 
L055:     part def System_c1 :> System_c {
L056:         attribute system_c1ConfigurationName : ScalarValues::String = "System_c1";
L057:     }
L058: 
L059:     part def System_c1_NonSystemOfSystems :> System_c1 {
L060:         attribute configurationName : ScalarValues::String = "system_c1_non_system_of_systems";
L061:         attribute assemblyKind : ScalarValues::String = "single-enterprise system aggregation (non-system-of-systems)";
L062:         attribute aggregationClassification : AggregationClassification = AggregationClassification::non_system_of_systems;
L063:         attribute isSystemOfSystems : ScalarValues::Boolean = false;
L064:         attribute constituentCount : ScalarValues::Integer = 2;
L065:         attribute distinctOwningEnterpriseCount : ScalarValues::Integer = 1;
L066:         attribute crossesOrganizationalOwnershipBoundaries : ScalarValues::Boolean = false;
L067:         attribute constituent1OwningEnterpriseName : ScalarValues::String = "Enterprise beta";
L068:         attribute constituent2OwningEnterpriseName : ScalarValues::String = "Enterprise beta";
L069:         attribute classificationBasis : ScalarValues::String = "Both constituent systems operate within the same owning enterprise.";
L070: 
L071:         ref part system_a2 : System_a2 [1] = enterprise_beta.system_a2;
L072:         ref part system_b1 : System_b1 [1] = enterprise_beta.system_b1;
L073:     }
L074: 
L075:     part def System_c1_SystemOfSystems :> System_c1 {
L076:         attribute configurationName : ScalarValues::String = "system_c1_system_of_systems";
L077:         attribute assemblyKind : ScalarValues::String = "true system-of-systems";
L078:         attribute aggregationClassification : AggregationClassification = AggregationClassification::system_of_systems;
L079:         attribute isSystemOfSystems : ScalarValues::Boolean = true;
L080:         attribute constituentCount : ScalarValues::Integer = 2;
L081:         attribute distinctOwningEnterpriseCount : ScalarValues::Integer = 2;
L082:         attribute crossesOrganizationalOwnershipBoundaries : ScalarValues::Boolean = true;
L083:         attribute constituent1OwningEnterpriseName : ScalarValues::String = "Enterprise alpha";
L084:         attribute constituent2OwningEnterpriseName : ScalarValues::String = "Enterprise beta";
L085:         attribute classificationBasis : ScalarValues::String = "Constituent systems originate from and remain contextualized within distinct enterprises.";
L086: 
L087:         ref part system_a1 : System_a1 [1] = enterprise_alpha.system_a1;
L088:         ref part system_a2 : System_a2 [1] = enterprise_beta.system_a2;
L089:     }
L090: 
L091:     part system_c1_non_system_of_systems : System_c1_NonSystemOfSystems;
L092:     part system_c1_system_of_systems : System_c1_SystemOfSystems;
L093: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
