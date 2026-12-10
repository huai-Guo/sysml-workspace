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

Specify an Arrowhead Framework profile library, semantic metadata definitions, and mandatory core cloud services. Organize the hierarchy into a system of systems comprising one or more local clouds, each containing one or more systems with system name, address, port number, and service ports holding service definition, URL, and protocol attributes. At the detailed design-description layer, extend service ports with nested protocol interface ports carrying encoding kind, and assign systems one or more service method actions. Provide semantic metadata definitions linking system-of-systems, cloud, system, service, and interface elements to their structural prototypes. Within the Arrowhead Core local cloud, model a service registry, an orchestration system, and an HTTP authorization system with a public key, together with detailed variants exposing nested HTTP and MQTT interface ports and performing an echo behavior action.

## Candidate OMG SysML v2 Model

```sysml
L001: package ArrowheadProfileLibrary {
L002: 
L003:     package Structure {
L004:         private import ScalarValues::*;
L005: 
L006:         port def ServicePort {
L007:             attribute serviceDefinition : String;
L008:             attribute URL : String;
L009:             attribute protocol : String;
L010:         }
L011: 
L012:         part def System {
L013:             attribute systemName : String;
L014:             attribute address : String;
L015:             attribute portNumber : Integer;
L016:             port service : ServicePort[0..*];
L017:         }
L018: 
L019:         part def LocalCloud {
L020:             part system : System[1..*];
L021:         }
L022: 
L023:         part def SystemOfSystems {
L024:             part localCloud : LocalCloud[1..*];
L025:         }
L026:     }
L027: 
L028:     package DesignDescription {
L029:         private import ScalarValues::*;
L030:         private import ArrowheadProfileLibrary::Structure::*;
L031: 
L032:         port def ProtocolInterfacePort {
L033:             attribute encodingKind : String;
L034:         }
L035: 
L036:         port def HTTPInterfacePort :> ProtocolInterfacePort {
L037:             attribute :>> encodingKind : String = "JSON";
L038:         }
L039: 
L040:         port def MQTTInterfacePort :> ProtocolInterfacePort {
L041:             attribute :>> encodingKind : String = "JSON";
L042:         }
L043: 
L044:         port def DetailedServicePort :> ServicePort {
L045:             port protocolInterface : ProtocolInterfacePort[1..*];
L046:         }
L047: 
L048:         action def ServiceMethod;
L049: 
L050:         action def EchoBehavior :> ServiceMethod;
L051: 
L052:         part def DesignDescriptionSystem :> System {
L053:             port detailedService : DetailedServicePort[0..*] :> service;
L054:             action serviceMethod : ServiceMethod[1..*];
L055:         }
L056:     }
L057: }
L058: 
L059: package ArrowheadSemanticMetadata {
L060:     private import ArrowheadProfileLibrary::Structure::*;
L061:     private import ArrowheadProfileLibrary::DesignDescription::*;
L062: 
L063:     metadata def SystemOfSystemsMetadata {
L064:         ref part structuralPrototype : SystemOfSystems;
L065:     }
L066: 
L067:     metadata def CloudMetadata {
L068:         ref part structuralPrototype : LocalCloud;
L069:     }
L070: 
L071:     metadata def SystemMetadata {
L072:         ref part structuralPrototype : System;
L073:     }
L074: 
L075:     metadata def ServiceMetadata {
L076:         ref port structuralPrototype : ServicePort;
L077:     }
L078: 
L079:     metadata def InterfaceMetadata {
L080:         ref port structuralPrototype : ProtocolInterfacePort;
L081:     }
L082: }
L083: 
L084: package ArrowheadCore {
L085:     private import ScalarValues::*;
L086:     private import ArrowheadProfileLibrary::Structure::*;
L087:     private import ArrowheadProfileLibrary::DesignDescription::*;
L088: 
L089:     part def ServiceRegistrySystem :> DesignDescriptionSystem {
L090:         attribute :>> systemName : String = "ServiceRegistry";
L091:     }
L092: 
L093:     part def OrchestrationSystem :> DesignDescriptionSystem {
L094:         attribute :>> systemName : String = "Orchestrator";
L095:     }
L096: 
L097:     part def HTTPAuthorizationSystem :> DesignDescriptionSystem {
L098:         attribute :>> systemName : String = "HTTPAuthorization";
L099:         attribute publicKey : String;
L100:     }
L101: 
L102:     part def DetailedServiceRegistrySystem :> ServiceRegistrySystem {
L103:         port serviceRegistryService : DetailedServicePort[1] :> detailedService {
L104:             attribute :>> serviceDefinition : String = "service-registry";
L105:             attribute :>> URL : String = "/serviceregistry";
L106:             attribute :>> protocol : String = "HTTP/MQTT";
L107: 
L108:             port httpInterface : HTTPInterfacePort[1] :> protocolInterface;
L109:             port mqttInterface : MQTTInterfacePort[1] :> protocolInterface;
L110:         }
L111: 
L112:         action echo : EchoBehavior[1] :> serviceMethod;
L113:     }
L114: 
L115:     part def DetailedOrchestrationSystem :> OrchestrationSystem {
L116:         port orchestrationService : DetailedServicePort[1] :> detailedService {
L117:             attribute :>> serviceDefinition : String = "orchestration";
L118:             attribute :>> URL : String = "/orchestrator";
L119:             attribute :>> protocol : String = "HTTP/MQTT";
L120: 
L121:             port httpInterface : HTTPInterfacePort[1] :> protocolInterface;
L122:             port mqttInterface : MQTTInterfacePort[1] :> protocolInterface;
L123:         }
L124: 
L125:         action echo : EchoBehavior[1] :> serviceMethod;
L126:     }
L127: 
L128:     part def DetailedHTTPAuthorizationSystem :> HTTPAuthorizationSystem {
L129:         port authorizationService : DetailedServicePort[1] :> detailedService {
L130:             attribute :>> serviceDefinition : String = "authorization";
L131:             attribute :>> URL : String = "/authorization";
L132:             attribute :>> protocol : String = "HTTP/MQTT";
L133: 
L134:             port httpInterface : HTTPInterfacePort[1] :> protocolInterface;
L135:             port mqttInterface : MQTTInterfacePort[1] :> protocolInterface;
L136:         }
L137: 
L138:         action echo : EchoBehavior[1] :> serviceMethod;
L139:     }
L140: 
L141:     part def ArrowheadCoreLocalCloud :> LocalCloud {
L142:         attribute cloudName : String = "Arrowhead Core";
L143: 
L144:         part serviceRegistry : DetailedServiceRegistrySystem[1] :> system;
L145:         part orchestration : DetailedOrchestrationSystem[1] :> system;
L146:         part httpAuthorization : DetailedHTTPAuthorizationSystem[1] :> system;
L147:     }
L148: 
L149:     part def ArrowheadCoreSystemOfSystems :> SystemOfSystems {
L150:         part arrowheadCore : ArrowheadCoreLocalCloud[1] :> localCloud;
L151:     }
L152: 
L153:     part arrowheadFramework : ArrowheadCoreSystemOfSystems;
L154: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
