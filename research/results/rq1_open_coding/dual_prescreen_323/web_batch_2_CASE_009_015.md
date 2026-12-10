# Anonymized Blind Semantic Audit Packet (For External Web ChatGPT & Web Gemini Evaluation)

> **Instructions for External Reviewer (Web ChatGPT / Web Gemini)**:
> Each `CASE_XXX` below contains ONLY the written engineering specification and a compiled-valid OMG SysML v2 candidate model (generator identity and prior prescreen verdicts are completely hidden).
> Please evaluate each case across **Elements**, **Relations (endpoints/direction/payload/state transitions/performers/multiplicities)**, and **Constraints**, accepting legitimate equivalent SysML v2 encodings, and return for each `CASE_XXX`:
> `verdict` (`clean` | `confirmed_defect` | `needs_review`), `severity` (`high` | `medium` | `low`), `m6_automatable` (`yes`/`no`), `h3_fixable_1round` (`yes`/`no`), verbatim requirement quote, line-numbered source evidence, and concise judgment.

---
## CASE_009

### Written Specification
This trade study specification establishes an analytical decision framework for comparing and selecting candidate propulsion components against a maximization requirement. A component type Engine is instantiated into two alternative design candidates, engine1 and engine2. To determine the optimal configuration, an analysis named engineTradeStudy instantiates a TradeStudy over a subject collection containing one or more Engine alternatives, specifically bound to the candidate pair engine1 and engine2.

The trade study operates under a MaximizeObjective goal, which requires evaluating each candidate so the highest-scoring option is chosen. For this purpose, the analysis overrides the evaluationFunction calculation, taking an Engine candidate as input and returning a real-valued performance score. Upon evaluating all candidates against this scoring requirement, the trade study must return the selected Engine part as its final analysis output.

### Candidate OMG SysML v2 Model
```sysml
L001: package EngineTradeStudyModel {
L002:     private import ScalarValues::*;
L003: 
L004:     part def Engine {
L005:         attribute performanceScore : Real;
L006:     }
L007: 
L008:     part engine1 : Engine {
L009:         attribute :>> performanceScore = 0.82;
L010:     }
L011: 
L012:     part engine2 : Engine {
L013:         attribute :>> performanceScore = 0.91;
L014:     }
L015: 
L016:     part def MaximizeObjective {
L017:         attribute direction : String = "maximize";
L018:         attribute criterion : String = "performanceScore";
L019:     }
L020: 
L021:     calc def EvaluationFunction {
L022:         in candidate : Engine;
L023:         out score : Real;
L024:     }
L025: 
L026:     calc def EngineEvaluationFunction :> EvaluationFunction {
L027:         in :>> candidate : Engine;
L028:         out :>> score : Real = candidate.performanceScore;
L029:     }
L030: 
L031:     analysis def TradeStudy {
L032:         subject candidateAlternatives : Engine[1..*];
L033:         calc evaluationFunction : EvaluationFunction;
L034:         return selected : Engine;
L035:     }
L036: 
L037:     analysis def EngineTradeStudy :> TradeStudy {
L038:         subject :>> candidateAlternatives : Engine[1..*];
L039:         part maximizeObjective : MaximizeObjective;
L040:         calc :>> evaluationFunction : EngineEvaluationFunction;
L041:         return :>> selected : Engine;
L042:     }
L043: 
L044:     analysis engineTradeStudy : EngineTradeStudy {
L045:         subject :>> candidateAlternatives : Engine[1..*] = (engine1, engine2);
L046:         part :>> maximizeObjective : MaximizeObjective;
L047:         calc :>> evaluationFunction : EngineEvaluationFunction;
L048:         return :>> selected : Engine = engine2;
L049:     }
L050: }
```

---
## CASE_010

### Written Specification
This temporal behavior specification models time-varying attribute evolution for a transport component Transport2 using seconds as the unit of duration. An item type PwrCmd encapsulates an integer attribute pwrLevel. Component Transport2 tracks its startTime, a duration attribute elapseTime, and sets its local clock currentTime equal to startTime plus elapseTime, while producing an output item pwrCmd of type PwrCmd.

Across its overall portionOfLife timeslice, Transport2 initializes at the start snapshot with elapseTime equal to 0 s and pwrCmd.pwrLevel equal to 0, and concludes at the done snapshot with elapseTime equal to 2 s and pwrCmd.pwrLevel equal to 1. During an intermediate timeslice named transportPeriod spanning from a start snapshot at elapseTime 1 s to a done snapshot at elapseTime 1.5 s, pwrCmd.pwrLevel varies dynamically as twice the numeric value of elapseTime.

### Candidate OMG SysML v2 Model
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

---
## CASE_011

### Written Specification
This enterprise architecture model distinguishes a true system-of-systems from a single-enterprise system aggregation based on organizational ownership boundaries. The foundational structure defines an enterprise concept alongside three generic system types: System_a, System_b, and System_c.

Two specific individual enterprises establish the ownership context. Enterprise alpha hosts one constituent system, system_a1, whereas enterprise beta hosts two constituent systems, system_a2 and system_b1. Using specialized configurations of System_c1, the model contrasts two composite assemblies. The first configuration combines system_a2 and system_b1 and explicitly represents a non-system-of-systems because both constituent systems operate within the same owning enterprise. Conversely, the second configuration combines system_a1 and system_a2 and constitutes a true system-of-systems because its constituent systems originate from and remain contextualized within distinct enterprises.

### Candidate OMG SysML v2 Model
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

---
## CASE_012

### Written Specification
This behavioral workflow specification models a monitored activity with concurrent execution and forced termination control. The process relies on three reusable operations: monitoring a critical activity, executing the critical activity itself, and waiting for a timeout condition.

Upon starting, the monitored activity immediately forks into two parallel branches that execute concurrently. The first branch performs the monitoring action and the critical activity operation, followed by an internal termination step. The second branch performs the timeout wait action. Both parallel paths transition directly to a shared stop step configured to terminate the enclosing monitored activity. Consequently, whether the critical task sequence finishes normally or the timeout branch elapses first, reaching the termination action halts all remaining concurrent execution within the overall workflow.

### Candidate OMG SysML v2 Model
```sysml
L001: package MonitoredActivityWorkflow {
L002:     item def CriticalActivity;
L003:     item def MonitoringResult;
L004:     item def TimeoutSignal;
L005: 
L006:     attribute def TimeoutDuration {
L007:         attribute seconds : ScalarValues::Real;
L008:     }
L009: 
L010:     action def MonitorCriticalActivity {
L011:         in activity : CriticalActivity;
L012:         out result : MonitoringResult;
L013:     }
L014: 
L015:     action def ExecuteCriticalActivity {
L016:         in activity : CriticalActivity;
L017:         out result : MonitoringResult;
L018:     }
L019: 
L020:     action def WaitForTimeout {
L021:         in duration : TimeoutDuration;
L022:         out signal : TimeoutSignal;
L023:     }
L024: 
L025:     action def InternalTerminationStep {
L026:         terminate;
L027:     }
L028: 
L029:     requirement def TerminationHaltsExecution {
L030:         doc /* Reaching the shared stop step shall terminate the enclosing MonitoredActivity and halt all remaining concurrent execution. */
L031:     }
L032: 
L033:     action def MonitoredActivity {
L034:         fork startFork;
L035:         action monitor : MonitorCriticalActivity;
L036:         action execute : ExecuteCriticalActivity;
L037:         action internalTermination : InternalTerminationStep;
L038:         action waitTimeout : WaitForTimeout;
L039:         action stopStep : Actions::TerminateAction;
L040: 
L041:         succession succStartToFork first start then startFork;
L042:         succession succForkToMonitor first startFork then monitor;
L043:         succession succForkToWait first startFork then waitTimeout;
L044:         succession succMonitorToExecute first monitor then execute;
L045:         succession succExecuteToInternalTerm first execute then internalTermination;
L046:         succession succInternalTermToStop first internalTermination then stopStep;
L047:         succession succWaitToStop first waitTimeout then stopStep;
L048: 
L049:         requirement terminationRequirement : TerminationHaltsExecution;
L050:         satisfy terminationRequirement by stopStep;
L051:     }
L052: }
```

---
## CASE_013

### Written Specification
This behavioral specification models explicit lifecycle termination across a processing component and its associated workflow operations. The architecture defines a workflow process action type alongside a processor component that owns an internal process action and maintains a reference to an active workflow process.

To support external shutdown control, a dedicated termination operation named terminateProcessing accepts a target processor instance as an input parameter. When invoked, this action performs two sequential termination steps: first, it forcibly terminates the referenced workflow process executing on the processor, and second, it terminates the processor component itself, halting all internal processing activities. Together, these elements demonstrate how a control step can cleanly shut down both referenced behavioral processes and the structural components hosting them.

### Candidate OMG SysML v2 Model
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

---
## CASE_014

### Written Specification
This behavioral workflow specification models a monitored activity with concurrent execution and forced termination control. The process relies on three reusable operations: monitoring a critical activity, executing the critical activity itself, and waiting for a timeout condition.

Upon starting, the monitored activity immediately forks into two parallel branches that execute concurrently. The first branch performs the monitoring action and the critical activity operation, followed by an internal termination step. The second branch performs the timeout wait action. Both parallel paths transition directly to a shared stop step configured to terminate the enclosing monitored activity. Consequently, whether the critical task sequence finishes normally or the timeout branch elapses first, reaching the termination action halts all remaining concurrent execution within the overall workflow.

### Candidate OMG SysML v2 Model
```sysml
L001: package MonitoredActivityWorkflow {
L002: 
L003:     action def MonitorCriticalActivity {}
L004:     action def ExecuteCriticalActivity {}
L005:     action def WaitForTimeoutCondition {}
L006: 
L007:     action def InternalTerminationStep {
L008:         terminate;
L009:     }
L010: 
L011:     action def TerminateEnclosingMonitoredActivity {
L012:         terminate;
L013:     }
L014: 
L015:     action def MonitoredActivity {
L016: 
L017:         action initialStart;
L018:         fork initialFork;
L019: 
L020:         action monitorCriticalActivity : MonitorCriticalActivity;
L021:         action executeCriticalActivity : ExecuteCriticalActivity;
L022:         action internalTermination : InternalTerminationStep;
L023: 
L024:         action waitForTimeout : WaitForTimeoutCondition;
L025: 
L026:         action stop : TerminateEnclosingMonitoredActivity;
L027: 
L028:         succession startToInitialStart first start then initialStart;
L029:         succession initialStartToFork first initialStart then initialFork;
L030: 
L031:         succession forkToMonitor first initialFork then monitorCriticalActivity;
L032:         succession monitorToExecute first monitorCriticalActivity then executeCriticalActivity;
L033:         succession executeToInternalTermination first executeCriticalActivity then internalTermination;
L034:         succession internalTerminationToStop first internalTermination then stop;
L035: 
L036:         succession forkToWait first initialFork then waitForTimeout;
L037:         succession waitToStop first waitForTimeout then stop;
L038:     }
L039: }
```

---
## CASE_015

### Written Specification
This enterprise architecture model distinguishes a true system-of-systems from a single-enterprise system aggregation based on organizational ownership boundaries. The foundational structure defines an enterprise concept alongside three generic system types: System_a, System_b, and System_c.

Two specific individual enterprises establish the ownership context. Enterprise alpha hosts one constituent system, system_a1, whereas enterprise beta hosts two constituent systems, system_a2 and system_b1. Using specialized configurations of System_c1, the model contrasts two composite assemblies. The first configuration combines system_a2 and system_b1 and explicitly represents a non-system-of-systems because both constituent systems operate within the same owning enterprise. Conversely, the second configuration combines system_a1 and system_a2 and constitutes a true system-of-systems because its constituent systems originate from and remain contextualized within distinct enterprises.

### Candidate OMG SysML v2 Model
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
