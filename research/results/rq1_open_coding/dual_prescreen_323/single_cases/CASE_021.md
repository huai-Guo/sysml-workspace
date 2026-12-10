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

Specify an Arrowhead Framework profile and semantic metadata library covering design and detailed description levels. At the design level, model a system of systems composed of one or more local clouds, where each cloud contains one or more systems. Equip every system with string attributes for system name and network address, an integer port number, and one or more service ports specifying service definition, service URL, and interface protocol. At the detailed level, refine clouds and systems to expose a detailed service port containing zero or more nested protocol interface description ports with an encoding kind attribute, and assign detailed systems one or more general service method actions. Complement the hierarchy with eight semantic metadata tags classifying system of systems, cloud, system, service, and interface elements against global prototypes.

## Candidate OMG SysML v2 Model

```sysml
L001: package ArrowheadFrameworkProfileAndSemanticMetadataLibrary {
L002: 
L003:     package GlobalPrototypes {
L004:         part def GlobalPrototype;
L005: 
L006:         part def GlobalSystemOfSystemsPrototype :> GlobalPrototype;
L007:         part def GlobalLocalCloudPrototype :> GlobalPrototype;
L008:         part def GlobalSystemPrototype :> GlobalPrototype;
L009:         part def GlobalServicePrototype :> GlobalPrototype;
L010:         part def GlobalInterfacePrototype :> GlobalPrototype;
L011: 
L012:         public part globalSystemOfSystemsPrototypeInstance :
L013:             GlobalSystemOfSystemsPrototype;
L014:         public part globalLocalCloudPrototypeInstance :
L015:             GlobalLocalCloudPrototype;
L016:         public part globalSystemPrototypeInstance :
L017:             GlobalSystemPrototype;
L018:         public part globalServicePrototypeInstance :
L019:             GlobalServicePrototype;
L020:         public part globalInterfacePrototypeInstance :
L021:             GlobalInterfacePrototype;
L022:     }
L023: 
L024:     package SemanticMetadata {
L025:         public import ScalarValues::*;
L026: 
L027:         metadata def SystemOfSystemsTag {
L028:             ref globalPrototype :
L029:                 GlobalPrototypes::GlobalSystemOfSystemsPrototype[1];
L030:             attribute classification : String;
L031:         }
L032: 
L033:         metadata def LocalCloudTag {
L034:             ref globalPrototype :
L035:                 GlobalPrototypes::GlobalLocalCloudPrototype[1];
L036:             attribute classification : String;
L037:         }
L038: 
L039:         metadata def SystemTag {
L040:             ref globalPrototype :
L041:                 GlobalPrototypes::GlobalSystemPrototype[1];
L042:             attribute classification : String;
L043:         }
L044: 
L045:         metadata def ServiceTag {
L046:             ref globalPrototype :
L047:                 GlobalPrototypes::GlobalServicePrototype[1];
L048:             attribute classification : String;
L049:         }
L050: 
L051:         metadata def InterfaceTag {
L052:             ref globalPrototype :
L053:                 GlobalPrototypes::GlobalInterfacePrototype[1];
L054:             attribute classification : String;
L055:         }
L056: 
L057:         metadata def DetailedSystemOfSystemsTag :> SystemOfSystemsTag;
L058:         metadata def DetailedLocalCloudTag :> LocalCloudTag;
L059:         metadata def DetailedSystemTag :> SystemTag;
L060:     }
L061: 
L062:     package DesignLevel {
L063:         public import ScalarValues::*;
L064:         public import SemanticMetadata::*;
L065: 
L066:         part def SystemOfSystems {
L067:             part localCloud : LocalCloud[1..*];
L068: 
L069:             metadata SystemOfSystemsTag {
L070:                 globalPrototype =
L071:                     GlobalPrototypes::globalSystemOfSystemsPrototypeInstance;
L072:                 classification = "system of systems";
L073:             }
L074:         }
L075: 
L076:         part def LocalCloud {
L077:             part system : System[1..*];
L078: 
L079:             metadata LocalCloudTag {
L080:                 globalPrototype =
L081:                     GlobalPrototypes::globalLocalCloudPrototypeInstance;
L082:                 classification = "local cloud";
L083:             }
L084:         }
L085: 
L086:         part def System {
L087:             attribute systemName : String;
L088:             attribute networkAddress : String;
L089:             attribute portNumber : Integer;
L090: 
L091:             port servicePort : ServicePort[1..*];
L092: 
L093:             metadata SystemTag {
L094:                 globalPrototype =
L095:                     GlobalPrototypes::globalSystemPrototypeInstance;
L096:                 classification = "system";
L097:             }
L098:         }
L099: 
L100:         port def ServicePort {
L101:             attribute serviceDefinition : String;
L102:             attribute serviceUrl : String;
L103:             attribute interfaceProtocol : String;
L104: 
L105:             metadata ServiceTag {
L106:                 globalPrototype =
L107:                     GlobalPrototypes::globalServicePrototypeInstance;
L108:                 classification = "service";
L109:             }
L110:         }
L111:     }
L112: 
L113:     package DetailedLevel {
L114:         public import ScalarValues::*;
L115:         public import SemanticMetadata::*;
L116: 
L117:         part def DetailedSystemOfSystems :> DesignLevel::SystemOfSystems {
L118:             part detailedLocalCloud : DetailedLocalCloud[1..*]
L119:                 subsets DesignLevel::SystemOfSystems::localCloud;
L120: 
L121:             metadata DetailedSystemOfSystemsTag {
L122:                 globalPrototype =
L123:                     GlobalPrototypes::globalSystemOfSystemsPrototypeInstance;
L124:                 classification = "detailed system of systems";
L125:             }
L126:         }
L127: 
L128:         part def DetailedLocalCloud :> DesignLevel::LocalCloud {
L129:             part detailedSystem : DetailedSystem[1..*]
L130:                 subsets DesignLevel::LocalCloud::system;
L131: 
L132:             metadata DetailedLocalCloudTag {
L133:                 globalPrototype =
L134:                     GlobalPrototypes::globalLocalCloudPrototypeInstance;
L135:                 classification = "detailed local cloud";
L136:             }
L137:         }
L138: 
L139:         part def DetailedSystem :> DesignLevel::System {
L140:             port detailedServicePort : DetailedServicePort[1..*]
L141:                 subsets DesignLevel::System::servicePort;
L142: 
L143:             action generalServiceMethod : GeneralServiceMethod[1..*];
L144: 
L145:             metadata DetailedSystemTag {
L146:                 globalPrototype =
L147:                     GlobalPrototypes::globalSystemPrototypeInstance;
L148:                 classification = "detailed system";
L149:             }
L150:         }
L151: 
L152:         port def DetailedServicePort :> DesignLevel::ServicePort {
L153:             port protocolInterfaceDescriptionPort :
L154:                 ProtocolInterfaceDescriptionPort[0..*];
L155:         }
L156: 
L157:         port def ProtocolInterfaceDescriptionPort {
L158:             attribute encodingKind : String;
L159: 
L160:             metadata InterfaceTag {
L161:                 globalPrototype =
L162:                     GlobalPrototypes::globalInterfacePrototypeInstance;
L163:                 classification = "protocol interface description";
L164:             }
L165:         }
L166: 
L167:         action def GeneralServiceMethod;
L168:     }
L169: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
