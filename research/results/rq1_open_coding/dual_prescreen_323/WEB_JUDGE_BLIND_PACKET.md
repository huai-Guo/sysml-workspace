# Anonymized Blind Semantic Audit Packet (For External Web ChatGPT & Web Gemini Evaluation)

> **Instructions for External Reviewer (Web ChatGPT / Web Gemini)**:
> Each `CASE_XXX` below contains ONLY the written engineering specification and a compiled-valid OMG SysML v2 candidate model (generator identity and prior prescreen verdicts are completely hidden).
> Please evaluate each case across **Elements**, **Relations (endpoints/direction/payload/state transitions/performers/multiplicities)**, and **Constraints**, accepting legitimate equivalent SysML v2 encodings, and return for each `CASE_XXX`:
> `verdict` (`clean` | `confirmed_defect` | `needs_review`), `severity` (`high` | `medium` | `low`), `m6_automatable` (`yes`/`no`), `h3_fixable_1round` (`yes`/`no`), verbatim requirement quote, line-numbered source evidence, and concise judgment.

---
## CASE_001

### Written Specification
This behavioral process defines a structured control-flow action operating on an integer attribute i initialized to 0 and a boolean attribute b. First, a multi-branch conditional step updates i: if i is less than 0 it is assigned 0, else if i equals 0 it is assigned 1, and otherwise i is incremented by 1. A second conditional operation then increments i by 1 whenever i exceeds 0.

Following these branches, the sequence proceeds into a named loop step aLoop that decrements i by 1 while i remains greater than 0 until boolean condition b becomes true. Next, a sequential while-loop repeatedly decrements i by 1 as long as i exceeds 0, followed by an unconditional loop that decrements i by 1 until b holds. Finally, a for-loop iterates integer n over the sequence 1, 2, and 3, multiplying i by n on each step.

### Candidate OMG SysML v2 Model
```sysml
L001: package StructuredControlFlow {
L002:     private import ScalarValues::*;
L003: 
L004:     action def StructuredControlFlowAction {
L005:         attribute i : Integer = 0;
L006:         attribute b : Boolean;
L007: 
L008:         // Control-flow succession:
L009:         // MultiBranchConditionalUpdate -> SecondConditionalIncrement -> aLoop
L010:         // -> SequentialWhileLoop -> UnconditionalLoopUntilB -> FinalForLoop.
L011: 
L012:         // if (i < 0) { i := 0; }
L013:         // else if (i == 0) { i := 1; }
L014:         // else { i := i + 1; }
L015:         action MultiBranchConditionalUpdate {
L016:             attribute condition_i_less_than_0 : Boolean = i < 0;
L017:             attribute condition_i_equals_0 : Boolean = i == 0;
L018:             attribute condition_otherwise_i_greater_than_0 : Boolean = i > 0;
L019: 
L020:             action if_i_less_than_0_assign_i_0 {
L021:                 attribute iAssigned0 : Integer = 0;
L022:             }
L023: 
L024:             action else_if_i_equals_0_assign_i_1 {
L025:                 attribute iAssigned1 : Integer = 1;
L026:             }
L027: 
L028:             action else_increment_i_by_1 {
L029:                 attribute iAfterIncrementBy1 : Integer = i + 1;
L030:             }
L031:         }
L032: 
L033:         // if (i > 0) { i := i + 1; }
L034:         action SecondConditionalIncrement {
L035:             attribute condition_i_exceeds_0 : Boolean = i > 0;
L036:             attribute iAfterConditionalIncrement : Integer = i + 1;
L037: 
L038:             action increment_i_by_1 {
L039:                 attribute iIncrementedBy1 : Integer = i + 1;
L040:             }
L041:         }
L042: 
L043:         // loop aLoop while (i > 0) until (b) { i := i - 1; }
L044:         action aLoop {
L045:             attribute loopWhileGuard_i_greater_than_0 : Boolean = i > 0;
L046:             attribute loopUntilGuard_b : Boolean = b;
L047:             attribute bBecomesTrue : Boolean = b;
L048: 
L049:             action decrement_i_by_1_while_i_gt_0_until_b {
L050:                 attribute iAfterDecrementBy1 : Integer = i - 1;
L051:             }
L052:         }
L053: 
L054:         // while (i > 0) { i := i - 1; }
L055:         action SequentialWhileLoop {
L056:             attribute whileGuard_i_greater_than_0 : Boolean = i > 0;
L057: 
L058:             action repeated_decrement_i_by_1 {
L059:                 attribute iAfterDecrementBy1 : Integer = i - 1;
L060:             }
L061:         }
L062: 
L063:         // loop { i := i - 1; } until (b);
L064:         action UnconditionalLoopUntilB {
L065:             attribute untilGuard_b_holds : Boolean = b;
L066: 
L067:             action decrement_i_by_1_until_b_holds {
L068:                 attribute iAfterDecrementBy1 : Integer = i - 1;
L069:             }
L070:         }
L071: 
L072:         // for n : Integer in (1, 2, 3) { i := i * n; }
L073:         action FinalForLoop {
L074:             attribute n : Integer;
L075:             attribute nValue1 : Integer = 1;
L076:             attribute nValue2 : Integer = 2;
L077:             attribute nValue3 : Integer = 3;
L078:             attribute iAfterMultiplicationByN : Integer = i * n;
L079: 
L080:             action iteration_n_1 {
L081:                 // n := 1; i := i * n;
L082:                 attribute nAtStep : Integer = 1;
L083:                 attribute iAfterMultiplicationByN1 : Integer = i * nAtStep;
L084:             }
L085: 
L086:             action iteration_n_2 {
L087:                 // n := 2; i := i * n;
L088:                 attribute nAtStep : Integer = 2;
L089:                 attribute iAfterMultiplicationByN2 : Integer = i * nAtStep;
L090:             }
L091: 
L092:             action iteration_n_3 {
L093:                 // n := 3; i := i * n;
L094:                 attribute nAtStep : Integer = 3;
L095:                 attribute iAfterMultiplicationByN3 : Integer = i * nAtStep;
L096:             }
L097:         }
L098:     }
L099: }
```

---
## CASE_002

### Written Specification
Model an online product-selection association architecture featuring owned connection ends, specialized single-product variants, and customer usage bindings. Define three core domain items: selection information, a shopping cart, and a product. Specify a general product-selection connection carrying an owned selection-information attribute and linking zero or one shopping cart to zero or more nonunique selected products, alongside an equivalent named-end variant distinguishing cart and selected-product roles. Derive two specialized single-product selection relationships that restrict the selected-product end multiplicity to zero or one. Finally, define an online customer entity owning one selection-information record, one shopping cart, and zero or more products, and instantiate two product-selection connections linking the customer cart to the products—one uncounted and one specifying one-to-one end multiplicities—both bound to the customer selection information.

### Candidate OMG SysML v2 Model
```sysml
L001: package OnlineProductSelection {
L002:     attribute def SelectionInformation;
L003:     item def ShoppingCart;
L004:     item def Product;
L005: 
L006:     connection def ProductSelection {
L007:         end shoppingCart : ShoppingCart [1];
L008:         end product : Product [1] nonunique;
L009:         attribute selectionInfo : SelectionInformation [1];
L010:         item shoppingCartEndMultiplicity : ShoppingCart [0..1];
L011:         item selectedProductsEndMultiplicity : Product [0..*] nonunique;
L012:     }
L013: 
L014:     connection def ProductSelectionWithNamedEnds {
L015:         end cart : ShoppingCart [1];
L016:         end selectedProduct : Product [1] nonunique;
L017:         attribute selectionInfo : SelectionInformation [1];
L018:         item cartEndMultiplicity : ShoppingCart [0..1];
L019:         item selectedProductsEndMultiplicity : Product [0..*] nonunique;
L020:     }
L021: 
L022:     connection def SingleProductSelection :> ProductSelection {
L023:         end :>> shoppingCart : ShoppingCart [1];
L024:         end :>> product : Product [1] nonunique;
L025:         item :>> selectedProductsEndMultiplicity : Product [0..1] nonunique;
L026:     }
L027: 
L028:     connection def SingleProductSelectionWithNamedEnds :> ProductSelectionWithNamedEnds {
L029:         end :>> cart : ShoppingCart [1];
L030:         end :>> selectedProduct : Product [1] nonunique;
L031:         item :>> selectedProductsEndMultiplicity : Product [0..1] nonunique;
L032:     }
L033: 
L034:     part def OnlineCustomer {
L035:         attribute customerSelectionInfo : SelectionInformation [1];
L036:         item customerCart : ShoppingCart [1];
L037:         item customerProducts : Product [0..*] nonunique;
L038: 
L039:         connection uncountedProductSelection : ProductSelection {
L040:             end :>> shoppingCart : ShoppingCart references customerCart;
L041:             end :>> product : Product references customerProducts;
L042:             attribute :>> selectionInfo = customerSelectionInfo;
L043:         }
L044: 
L045:         connection oneToOneProductSelection : SingleProductSelectionWithNamedEnds {
L046:             end :>> cart : ShoppingCart [1] references customerCart;
L047:             end :>> selectedProduct : Product [1] references customerProducts;
L048:             attribute :>> selectionInfo = customerSelectionInfo;
L049:         }
L050:     }
L051: }
```

---
## CASE_003

### Written Specification
This behavioral specification models explicit lifecycle termination across a processing component and its associated workflow operations. The architecture defines a workflow process action type alongside a processor component that owns an internal process action and maintains a reference to an active workflow process.

To support external shutdown control, a dedicated termination operation named terminateProcessing accepts a target processor instance as an input parameter. When invoked, this action performs two sequential termination steps: first, it forcibly terminates the referenced workflow process executing on the processor, and second, it terminates the processor component itself, halting all internal processing activities. Together, these elements demonstrate how a control step can cleanly shut down both referenced behavioral processes and the structural components hosting them.

### Candidate OMG SysML v2 Model
```sysml
L001: package LifecycleTermination {
L002:     action def WorkflowProcess;
L003: 
L004:     part def Processor {
L005:         action internalProcess : WorkflowProcess;
L006:         ref action activeWorkflowProcess : WorkflowProcess;
L007:         // activeWorkflowProcess is the referenced active WorkflowProcess executing on this Processor.
L008:     }
L009: 
L010:     action def ForceTerminateWorkflowProcess {
L011:         in part targetProcessor : Processor;
L012:         // Forcibly terminates the referenced active workflow process executing on the target processor.
L013:         // terminate targetProcessor.activeWorkflowProcess;
L014:     }
L015: 
L016:     action def TerminateProcessorComponent {
L017:         in part targetProcessor : Processor;
L018:         // Terminates the target processor component itself, halting internalProcess and all other internal processing activities.
L019:         // terminate targetProcessor;
L020:     }
L021: 
L022:     action def terminateProcessing {
L023:         in part targetProcessor : Processor;
L024: 
L025:         // First termination step: forcibly shut down targetProcessor.activeWorkflowProcess.
L026:         action forceTerminateWorkflowProcess : ForceTerminateWorkflowProcess;
L027: 
L028:         // Second termination step: shut down the targetProcessor itself.
L029:         action terminateProcessorComponent : TerminateProcessorComponent;
L030: 
L031:         succession terminationSequence first forceTerminateWorkflowProcess then terminateProcessorComponent;
L032:     }
L033: }
```

---
## CASE_004

### Written Specification
Model a three-dimensional vehicle geometric assembly with nested coordinate-frame transformations and parametric bolt-pattern constraints. Define a chassis as a 4800x1840x1350 mm box, a lug bolt as a cylinder (14 mm radius, 40 mm height), and a wheel as a 220 mm wide cylinder whose radius equals half of 22 inches plus 110 mm of tire height. Equip each wheel with one to five lug bolts constrained evenly over 360 degrees at 72-degree intervals along a 60 mm placement circle at -8 mm axial offset. Instantiate a vehicle with a millimeter datum at the chassis bottom center (+X forward, +Z upward), center the chassis via negative half-length and half-width translation, and mount four wheels—front at x=1670, rear at x=-1820, y=±720, and z=80 mm—oriented via 90-degree X-axis rotations.

### Candidate OMG SysML v2 Model
```sysml
L001: package VehicleGeometricAssembly {
L002:     doc /* Three-dimensional vehicle geometric assembly with nested coordinate frames,
L003:            millimeter datum at chassis bottom center, and parametric lug-bolt patterns. */
L004: 
L005:     attribute inch = 25.4;
L006: 
L007:     part def CoordinateFrame {
L008:         doc /* Local frame: +X forward, +Y left, +Z upward. Translations in mm; rotations in deg. */
L009:         attribute x;
L010:         attribute y;
L011:         attribute z;
L012:         attribute rx;
L013:         attribute ry;
L014:         attribute rz;
L015:         ref parent : CoordinateFrame[0..1];
L016:     }
L017: 
L018:     part def Box {
L019:         attribute length;
L020:         attribute width;
L021:         attribute height;
L022:     }
L023: 
L024:     part def Cylinder {
L025:         attribute radius;
L026:         attribute height;
L027:     }
L028: 
L029:     part def Chassis {
L030:         part geometry : Box {
L031:             :>> length = 4800;
L032:             :>> width = 1840;
L033:             :>> height = 1350;
L034:         }
L035:     }
L036: 
L037:     part def LugBolt {
L038:         doc /* Lug bolt modeled as a cylinder. */
L039:         part body : Cylinder {
L040:             :>> radius = 14;
L041:             :>> height = 40;
L042:         }
L043:     }
L044: 
L045:     constraint def BoltPatternConstraint {
L046:         attribute boltCount;
L047:         attribute angularSpacing;
L048:         attribute placementCircleDiameter;
L049:         attribute placementCircleRadius;
L050:         attribute axialOffset;
L051:         attribute maxBoltCount;
L052:         boltCount >= 1 and
L053:         boltCount <= maxBoltCount and
L054:         maxBoltCount == 5 and
L055:         placementCircleRadius == placementCircleDiameter / 2 and
L056:         angularSpacing == 360 / boltCount and
L057:         axialOffset == -8
L058:     }
L059: 
L060:     part def Wheel {
L061:         doc /* Wheel modeled as a cylinder with a parametric lug-bolt pattern. */
L062:         part body : Cylinder {
L063:             :>> height = 220;
L064:             :>> radius = (22 / 2) * inch + 110;
L065:         }
L066: 
L067:         attribute configuredBoltCount = 5;
L068:         attribute configuredAngularSpacing = 72;
L069:         attribute configuredPlacementCircleDiameter = 60;
L070:         attribute configuredPlacementCircleRadius = 30;
L071:         attribute configuredAxialOffset = -8;
L072: 
L073:         part lugBolts : LugBolt[1..5];
L074: 
L075:         constraint boltCountRange {
L076:             configuredBoltCount >= 1 and
L077:             configuredBoltCount <= 5
L078:         }
L079: 
L080:         constraint boltPattern : BoltPatternConstraint {
L081:             :>> boltCount = configuredBoltCount;
L082:             :>> angularSpacing = configuredAngularSpacing;
L083:             :>> placementCircleDiameter = configuredPlacementCircleDiameter;
L084:             :>> placementCircleRadius = configuredPlacementCircleRadius;
L085:             :>> axialOffset = configuredAxialOffset;
L086:             :>> maxBoltCount = 5;
L087:         }
L088:     }
L089: 
L090:     part def Vehicle {
L091:         doc /* Vehicle datum is at chassis bottom center, in millimeters. +X forward, +Z upward. */
L092: 
L093:         part datum : CoordinateFrame {
L094:             :>> x = 0;
L095:             :>> y = 0;
L096:             :>> z = 0;
L097:             :>> rx = 0;
L098:             :>> ry = 0;
L099:             :>> rz = 0;
L100:         }
L101: 
L102:         part chassis : Chassis {
L103:             part chassisFrame : CoordinateFrame {
L104:                 :>> parent = datum;
L105:                 :>> x = 0;
L106:                 :>> y = 0;
L107:                 :>> z = 0;
L108:                 :>> rx = 0;
L109:                 :>> ry = 0;
L110:                 :>> rz = 0;
L111:             }
L112: 
L113:             part boxFrame : CoordinateFrame {
L114:                 :>> parent = chassisFrame;
L115:                 :>> x = -2400;
L116:                 :>> y = -920;
L117:                 :>> z = 0;
L118:                 :>> rx = 0;
L119:                 :>> ry = 0;
L120:                 :>> rz = 0;
L121:             }
L122:         }
L123: 
L124:         part wheelFL : Wheel {
L125:             part localFrame : CoordinateFrame {
L126:                 :>> parent = datum;
L127:                 :>> x = 1670;
L128:                 :>> y = 720;
L129:                 :>> z = 80;
L130:                 :>> rx = 90;
L131:                 :>> ry = 0;
L132:                 :>> rz = 0;
L133:             }
L134:             part boltFrames : CoordinateFrame[1..5] {
L135:                 :>> parent = localFrame;
L136:             }
L137:         }
L138: 
L139:         part wheelFR : Wheel {
L140:             part localFrame : CoordinateFrame {
L141:                 :>> parent = datum;
L142:                 :>> x = 1670;
L143:                 :>> y = -720;
L144:                 :>> z = 80;
L145:                 :>> rx = 90;
L146:                 :>> ry = 0;
L147:                 :>> rz = 0;
L148:             }
L149:             part boltFrames : CoordinateFrame[1..5] {
L150:                 :>> parent = localFrame;
L151:             }
L152:         }
L153: 
L154:         part wheelRL : Wheel {
L155:             part localFrame : CoordinateFrame {
L156:                 :>> parent = datum;
L157:                 :>> x = -1820;
L158:                 :>> y = 720;
L159:                 :>> z = 80;
L160:                 :>> rx = 90;
L161:                 :>> ry = 0;
L162:                 :>> rz = 0;
L163:             }
L164:             part boltFrames : CoordinateFrame[1..5] {
L165:                 :>> parent = localFrame;
L166:             }
L167:         }
L168: 
L169:         part wheelRR : Wheel {
L170:             part localFrame : CoordinateFrame {
L171:                 :>> parent = datum;
L172:                 :>> x = -1820;
L173:                 :>> y = -720;
L174:                 :>> z = 80;
L175:                 :>> rx = 90;
L176:                 :>> ry = 0;
L177:                 :>> rz = 0;
L178:             }
L179:             part boltFrames : CoordinateFrame[1..5] {
L180:                 :>> parent = localFrame;
L181:             }
L182:         }
L183:     }
L184: 
L185:     requirement def VehicleDatumRequirement {
L186:         subject vehicle : VehicleGeometricAssembly::Vehicle;
L187:         require constraint datumX {
L188:             vehicle.datum.x == 0
L189:         }
L190:         require constraint datumY {
L191:             vehicle.datum.y == 0
L192:         }
L193:         require constraint datumZ {
L194:             vehicle.datum.z == 0
L195:         }
L196:         require constraint datumRx {
L197:             vehicle.datum.rx == 0
L198:         }
L199:         require constraint datumRy {
L200:             vehicle.datum.ry == 0
L201:         }
L202:         require constraint datumRz {
L203:             vehicle.datum.rz == 0
L204:         }
L205:     }
L206: 
L207:     requirement def ChassisDimensionsRequirement {
L208:         subject chassis : VehicleGeometricAssembly::Chassis;
L209:         require constraint chassisLength {
L210:             chassis.geometry.length == 4800
L211:         }
L212:         require constraint chassisWidth {
L213:             chassis.geometry.width == 1840
L214:         }
L215:         require constraint chassisHeight {
L216:             chassis.geometry.height == 1350
L217:         }
L218:     }
L219: 
L220:     requirement def ChassisCenteringRequirement {
L221:         subject vehicle : VehicleGeometricAssembly::Vehicle;
L222:         require constraint boxFrameX {
L223:             vehicle.chassis.boxFrame.x == -2400
L224:         }
L225:         require constraint boxFrameY {
L226:             vehicle.chassis.boxFrame.y == -920
L227:         }
L228:         require constraint boxFrameZ {
L229:             vehicle.chassis.boxFrame.z == 0
L230:         }
L231:     }
L232: 
L233:     requirement def WheelDimensionsRequirement {
L234:         subject wheel : VehicleGeometricAssembly::Wheel;
L235:         require constraint wheelWidth {
L236:             wheel.body.height == 220
L237:         }
L238:         require constraint wheelRadius {
L239:             wheel.body.radius == (22 / 2) * inch + 110
L240:         }
L241:     }
L242: 
L243:     requirement def LugBoltDimensionsRequirement {
L244:         subject bolt : VehicleGeometricAssembly::LugBolt;
L245:         require constraint boltRadius {
L246:             bolt.body.radius == 14
L247:         }
L248:         require constraint boltHeight {
L249:             bolt.body.height == 40
L250:         }
L251:     }
L252: 
L253:     requirement def BoltPatternRequirement {
L254:         subject wheel : VehicleGeometricAssembly::Wheel;
L255:         require constraint boltCountMin {
L256:             wheel.configuredBoltCount >= 1
L257:         }
L258:         require constraint boltCountMax {
L259:             wheel.configuredBoltCount <= 5
L260:         }
L261:         require constraint angularSpacing {
L262:             wheel.configuredAngularSpacing == 72
L263:         }
L264:         require constraint placementDiameter {
L265:             wheel.configuredPlacementCircleDiameter == 60
L266:         }
L267:         require constraint placementRadius {
L268:             wheel.configuredPlacementCircleRadius == 30
L269:         }
L270:         require constraint axialOffset {
L271:             wheel.configuredAxialOffset == -8
L272:         }
L273:     }
L274: 
L275:     requirement def WheelMountingRequirement {
L276:         subject vehicle : VehicleGeometricAssembly::Vehicle;
L277:         require constraint wheelFLX {
L278:             vehicle.wheelFL.localFrame.x == 1670
L279:         }
L280:         require constraint wheelFLY {
L281:             vehicle.wheelFL.localFrame.y == 720
L282:         }
L283:         require constraint wheelFLZ {
L284:             vehicle.wheelFL.localFrame.z == 80
L285:         }
L286:         require constraint wheelFRX {
L287:             vehicle.wheelFR.localFrame.x == 1670
L288:         }
L289:         require constraint wheelFRY {
L290:             vehicle.wheelFR.localFrame.y == -720
L291:         }
L292:         require constraint wheelFRZ {
L293:             vehicle.wheelFR.localFrame.z == 80
L294:         }
L295:         require constraint wheelRLX {
L296:             vehicle.wheelRL.localFrame.x == -1820
L297:         }
L298:         require constraint wheelRLY {
L299:             vehicle.wheelRL.localFrame.y == 720
L300:         }
L301:         require constraint wheelRLZ {
L302:             vehicle.wheelRL.localFrame.z == 80
L303:         }
L304:         require constraint wheelRRX {
L305:             vehicle.wheelRR.localFrame.x == -1820
L306:         }
L307:         require constraint wheelRRY {
L308:             vehicle.wheelRR.localFrame.y == -720
L309:         }
L310:         require constraint wheelRRZ {
L311:             vehicle.wheelRR.localFrame.z == 80
L312:         }
L313:         require constraint wheelFLRx {
L314:             vehicle.wheelFL.localFrame.rx == 90
L315:         }
L316:         require constraint wheelFRRx {
L317:             vehicle.wheelFR.localFrame.rx == 90
L318:         }
L319:         require constraint wheelRLRx {
L320:             vehicle.wheelRL.localFrame.rx == 90
L321:         }
L322:         require constraint wheelRRRx {
L323:             vehicle.wheelRR.localFrame.rx == 90
L324:         }
L325:     }
L326: }
```

---
## CASE_005

### Written Specification
Model a medical device failure causality chain linking subsystem battery faults to device malfunction and patient impact. Represent a medical device assembly containing an internal battery component and referencing an external patient entity. Within the battery component, define two failure event occurrences: battery depletion and inability to be charged. At the medical device level, define a device-failure event occurrence, and within the referenced patient entity, define a therapy-delayed event occurrence. Capture the fault propagation logic using two causal connections. First, establish a multi-causation relationship in which both the battery depletion event and the battery cannot-be-charged event jointly act as causes producing the device-failure effect. Second, define a direct causation link connecting the device-failure event to the patient therapy-delayed event.

### Candidate OMG SysML v2 Model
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

---
## CASE_006

### Written Specification
This structural decomposition model (subclause 8.4.5 Constraining Decomposition) defines a Vehicle product architecture and two constrained configuration variants. Core component types include Vehicle, Chassis Assembly, Wheel, LugBolt, RollBar (extended by HeavyRollBar and LightRollBar), Engine, and Cylinder. The baseline vehicle comprises 1 Chassis Assembly chs (housing 0 to 1 RollBar rb and 4 Wheels w each with 6 to 10 LugBolts lb) and 1 Engine eng containing 4 to 8 Cylinders cyl.

Two refined configurations extend this baseline by tightening multiplicities. Variant vehicle model 1 narrows chs to use 0 to 1 LightRollBar for rb, fixes eng to exactly 4 cylinders, and constrains the total count of lugBolts across all four wheels to 24. Variant vehicle model 2 omits the roll bar (multiplicity 0 for rb), restricts each wheel to 6 to 7 lug bolts lb, and configures eng with 6 to 8 cylinders.

### Candidate OMG SysML v2 Model
```sysml
L001: package VehicleArchitecture {
L002: 
L003:     doc /*
L004:         Structural decomposition model (Constraining Decomposition):
L005:         a baseline Vehicle product architecture and two constrained
L006:         configuration variants.
L007:     */
L008: 
L009:     // ---------- Core component types ----------
L010:     part def Vehicle;
L011:     part def ChassisAssembly;
L012:     part def Wheel;
L013:     part def LugBolt;
L014:     part def RollBar;
L015:     part def HeavyRollBar :> RollBar;
L016:     part def LightRollBar :> RollBar;
L017:     part def Engine;
L018:     part def Cylinder;
L019: 
L020:     // ---------- Baseline vehicle decomposition ----------
L021:     part vehicle : Vehicle {
L022:         part chs : ChassisAssembly [1] {
L023:             part rb : RollBar [0..1];
L024:             part w : Wheel [4] {
L025:                 part lb : LugBolt [6..10];
L026:             }
L027:         }
L028:         part eng : Engine [1] {
L029:             part cyl : Cylinder [4..8];
L030:         }
L031:     }
L032: 
L033:     // ---------- Constrained configuration variant 1 ----------
L034:     // rb refined to LightRollBar [0..1]; eng fixed to 4 cylinders;
L035:     // total count of lug bolts across the 4 wheels constrained to 24.
L036:     part vehicleModel1 :> vehicle {
L037:         part chs : ChassisAssembly :> vehicle::chs {
L038:             part rb : LightRollBar [0..1] :> vehicle::chs::rb;
L039:             part w : Wheel [4] :> vehicle::chs::w {
L040:                 part lb : LugBolt [24] :> vehicle::chs::w::lb;
L041:             }
L042:         }
L043:         part eng : Engine :> vehicle::eng {
L044:             part cyl : Cylinder [4] :> vehicle::eng::cyl;
L045:         }
L046:     }
L047: 
L048:     // ---------- Constrained configuration variant 2 ----------
L049:     // Roll bar omitted (rb multiplicity 0); lb restricted to 6..7 per wheel;
L050:     // eng configured with 6..8 cylinders.
L051:     part vehicleModel2 :> vehicle {
L052:         part chs : ChassisAssembly :> vehicle::chs {
L053:             part rb : RollBar [0] :> vehicle::chs::rb;
L054:             part w : Wheel [4] :> vehicle::chs::w {
L055:                 part lb : LugBolt [6..7] :> vehicle::chs::w::lb;
L056:             }
L057:         }
L058:         part eng : Engine :> vehicle::eng {
L059:             part cyl : Cylinder [6..8] :> vehicle::eng::cyl;
L060:         }
L061:     }
L062: }
```

---
## CASE_007

### Written Specification
This behavioral workflow specification models a monitored activity with concurrent execution and forced termination control. The process relies on three reusable operations: monitoring a critical activity, executing the critical activity itself, and waiting for a timeout condition.

Upon starting, the monitored activity immediately forks into two parallel branches that execute concurrently. The first branch performs the monitoring action and the critical activity operation, followed by an internal termination step. The second branch performs the timeout wait action. Both parallel paths transition directly to a shared stop step configured to terminate the enclosing monitored activity. Consequently, whether the critical task sequence finishes normally or the timeout branch elapses first, reaching the termination action halts all remaining concurrent execution within the overall workflow.

### Candidate OMG SysML v2 Model
```sysml
L001: package MonitoredActivityWorkflow {
L002: 	doc
L003: 	/*
L004: 	 * Behavioral workflow specification of a monitored activity with concurrent
L005: 	 * (forked) execution and forced termination control. The monitored activity
L006: 	 * forks immediately on start into two parallel branches:
L007: 	 *   Branch 1: monitor the critical activity, execute the critical activity,
L008: 	 *             then reach the internal termination (stop) step.
L009: 	 *   Branch 2: wait for the timeout condition, then reach the same stop step.
L010: 	 * The shared stop step is the termination step: reaching it halts all remaining
L011: 	 * concurrent execution inside the enclosing monitored activity, whether the
L012: 	 * critical task sequence completes normally or the timeout elapses first.
L013: 	 */
L014: 
L015: 	private import Actions::*;
L016: 
L017: 	/* ------------------------------------------------------------------
L018: 	 * Reusable operations (action definitions)
L019: 	 * ------------------------------------------------------------------ */
L020: 
L021: 	action def MonitorCriticalActivity {
L022: 		doc /* Reusable operation: monitoring of the critical activity. */
L023: 	}
L024: 
L025: 	action def ExecuteCriticalActivity {
L026: 		doc /* Reusable operation: execution of the critical activity itself. */
L027: 	}
L028: 
L029: 	action def WaitForTimeout {
L030: 		doc /* Reusable operation: waiting for the timeout condition. */
L031: 	}
L032: 
L033: 	/* ------------------------------------------------------------------
L034: 	 * Monitored activity: forked branches with shared terminate (stop) step
L035: 	 * ------------------------------------------------------------------ */
L036: 
L037: 	action def MonitoredActivity {
L038: 		doc
L039: 		/*
L040: 		 * Enclosing monitored activity. Immediately after start, execution is
L041: 		 * forked into two concurrent branches. Both branches flow directly to
L042: 		 * the shared termination action 'stop', which terminates the performance
L043: 		 * of this enclosing MonitoredActivity and thereby all remaining
L044: 		 * concurrent execution of the workflow.
L045: 		 */
L046: 
L047: 		/* Immediate fork into two parallel branches upon starting */
L048: 		first start then forkConcurrentBranches;
L049: 
L050: 		fork forkConcurrentBranches;
L051: 
L052: 		/* Branch 1: monitoring action, then critical activity operation */
L053: 		action monitor : MonitorCriticalActivity;
L054: 		action executeCritical : ExecuteCriticalActivity;
L055: 
L056: 		/* Branch 2: timeout wait action */
L057: 		action waitTimeout : WaitForTimeout;
L058: 
L059: 		/*
L060: 		 * Shared internal termination step. This is the terminate step of the
L061: 		 * enclosing MonitoredActivity: with no referent argument it terminates
L062: 		 * its containing action, i.e. the enclosing MonitoredActivity, stopping
L063: 		 * every still-executing parallel branch of the workflow.
L064: 		 */
L065: 		action stop {
L066: 			doc
L067: 			/*
L068: 			 * Termination (terminate) step of the enclosing MonitoredActivity.
L069: 			 * Reaching this step ends the performance of the containing
L070: 			 * monitored activity and halts all remaining concurrent execution.
L071: 			 */
L072: 		}
L073: 
L074: 		/* Branch 1 succession: fork -> monitor -> critical activity -> stop */
L075: 		first forkConcurrentBranches then monitor;
L076: 		first monitor then executeCritical;
L077: 		first executeCritical then stop;
L078: 
L079: 		/* Branch 2 succession: fork -> timeout wait -> stop */
L080: 		first forkConcurrentBranches then waitTimeout;
L081: 		first waitTimeout then stop;
L082: 	}
L083: 
L084: 	/* ------------------------------------------------------------------
L085: 	 * Overall workflow usage
L086: 	 * ------------------------------------------------------------------ */
L087: 
L088: 	action monitoredActivity : MonitoredActivity {
L089: 		doc /* The overall monitored workflow instance. */
L090: 	}
L091: }
```

---
## CASE_008

### Written Specification
This temporal architecture defines occurrence and lifetime structures for tracking system entities across discrete snapshots and continuous timeslices. A general occurrence type Occ contains an attribute a, a referenced occurrence occ1 of type Occ, an owned occurrence occ2 of type Occ, an item x, a part y, an individual snapshot s of type Ind, and a timeslice t. An instance occ of Occ further includes an owned occurrence o1 and a referenced occurrence o2, both typed as Occ, alongside an item z.

To capture unique entity lifetimes, an individual occurrence type Ind encapsulates a snapshot s2 and a timeslice t2. An individual instance ind conforms to both Ind and Occ, incorporating a snapshot s3, an individual timeslice t3 derived from ind itself, and an individual snapshot s4 of type Ind. Finally, an untyped occurrence o1 nests a child occurrence o2.

### Candidate OMG SysML v2 Model
```sysml
L001: occurrence def Occ {
L002:     attribute a;
L003:     ref occurrence occ1 : Occ;
L004:     occurrence occ2 : Occ;
L005:     item x;
L006:     part y;
L007:     individual occurrence s : Ind;
L008:     occurrence t;
L009: }
L010: 
L011: individual occurrence def Ind {
L012:     occurrence s2;
L013:     occurrence t2;
L014: }
L015: 
L016: occurrence occ : Occ {
L017:     occurrence o1 : Occ;
L018:     ref occurrence o2 : Occ;
L019:     item z;
L020: }
L021: 
L022: individual occurrence ind : Ind, Occ {
L023:     occurrence s3;
L024:     individual occurrence t3 :> ind;
L025:     individual occurrence s4 : Ind;
L026: }
L027: 
L028: occurrence o1 {
L029:     occurrence o2;
L030: }
```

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

---
## CASE_016

### Written Specification
Specify a Hybrid SUV requirements hierarchy named HSUVRequirements grounded in standard requirement check types. Define functional requirement UR1.1 Load containing three composite sub-requirements: Passengers, FuelCapacity, and Cargo. Define performance requirement UR1.2 EcoFriendliness containing sub-requirement URI1.2.1 Emissions, specifying that the car shall meet 2010 Kyoto Accord emissions standards as a regulatory limit. Define performance requirement UR1.3 Performance decomposing into Acceleration, Braking, Range, Power, and sub-requirement UR1.3.1 FuelEconomy, which stipulates that the user shall obtain fuel economy exceeding the threshold provided by 95% of cars built in 2004. Also define requirement UR1.4 Ergonomics. Finally, establish a top-level requirement group named HybridSUVSpec that mandates Load, EcoFriendliness, Performance, and Ergonomics by reference so all four top-level stakeholder requirements must be satisfied.

### Candidate OMG SysML v2 Model
```sysml
L001: package HSUVRequirements {
L002: 	doc
L003: 	/*
L004: 	 * Stakeholder requirement hierarchy for the Hybrid SUV (HSUV).
L005: 	 * Every requirement check is grounded in the standard requirement check
L006: 	 * kinds (RequirementCheck, FunctionalRequirementCheck,
L007: 	 * PerformanceRequirementCheck), which are declared here as requirement
L008: 	 * definitions so that every HSUV requirement check is typed by them.
L009: 	 *
L010: 	 * UR1.1  Load            (functional)  -> Passengers, FuelCapacity, Cargo
L011: 	 * UR1.2  EcoFriendliness (performance) -> URI1.2.1 Emissions
L012: 	 * UR1.3  Performance     (performance) -> Acceleration, Braking, Range,
L013: 	 *                                         Power, UR1.3.1 FuelEconomy
L014: 	 * UR1.4  Ergonomics
L015: 	 * HybridSUVSpec : top-level requirement group requiring all four
L016: 	 *                 top-level stakeholder requirements by reference.
L017: 	 */
L018: 
L019: 	private import ScalarValues::*;
L020: 	private import ISQ::*;
L021: 
L022: 	/* ------------------------------------------------------------------ *
L023: 	 * Standard requirement check types used to ground every HSUV check
L024: 	 * ------------------------------------------------------------------ */
L025: 
L026: 	requirement def RequirementCheck {
L027: 		doc /* Base check type for all HSUV requirement checks. */
L028: 	}
L029: 
L030: 	requirement def FunctionalRequirementCheck :> RequirementCheck {
L031: 		doc /* Check type for requirements on required vehicle functionality. */
L032: 	}
L033: 
L034: 	requirement def PerformanceRequirementCheck :> RequirementCheck {
L035: 		doc /* Check type for requirements on required vehicle performance. */
L036: 	}
L037: 
L038: 	/* ------------------------------------------------------------------ *
L039: 	 * Value types used by the requirement checks
L040: 	 * ------------------------------------------------------------------ */
L041: 
L042: 	attribute def EmissionsRateValue :> Real {
L043: 		doc /* Regulated tailpipe emission rate of the vehicle, expressed in grams per kilometre [g/km]. */
L044: 	}
L045: 
L046: 	attribute def FuelEconomyValue :> Real {
L047: 		doc /* Fuel economy obtained by the user, expressed in miles per US gallon [mpg]. */
L048: 	}
L049: 
L050: 	/* ------------------------------------------------------------------ *
L051: 	 * Subject of all HSUV requirements
L052: 	 * ------------------------------------------------------------------ */
L053: 
L054: 	part def HybridSUV {
L055: 		doc /* The hybrid sport utility vehicle that is the subject of every HSUV requirement check. */
L056: 
L057: 		attribute passengerCapacity : Integer;
L058: 		attribute fuelCapacity : ISQ::VolumeValue;
L059: 		attribute cargoVolume : ISQ::VolumeValue;
L060: 		attribute emissions : EmissionsRateValue;
L061: 		attribute accelerationTime : ISQ::TimeValue;
L062: 		attribute brakingDistance : ISQ::LengthValue;
L063: 		attribute range : ISQ::LengthValue;
L064: 		attribute power : ISQ::PowerValue;
L065: 		attribute fuelEconomy : FuelEconomyValue;
L066: 	}
L067: 
L068: 	/* ------------------------------------------------------------------ *
L069: 	 * UR1.1 Load - functional requirement with three composite children
L070: 	 * ------------------------------------------------------------------ */
L071: 
L072: 	requirement <'UR1.1'> Load : FunctionalRequirementCheck {
L073: 		doc /* The Hybrid SUV shall carry the required load of passengers, fuel and cargo. */
L074: 
L075: 		subject vehicle : HybridSUV;
L076: 
L077: 		requirement Passengers : FunctionalRequirementCheck {
L078: 			doc /* The Hybrid SUV shall carry the required number of passengers. */
L079: 
L080: 			subject vehicle : HybridSUV;
L081: 			attribute requiredPassengerCount : Integer;
L082: 
L083: 			require constraint passengersCarried {
L084: 				vehicle.passengerCapacity >= requiredPassengerCount
L085: 			}
L086: 		}
L087: 
L088: 		requirement FuelCapacity : FunctionalRequirementCheck {
L089: 			doc /* The Hybrid SUV shall carry the required volume of fuel. */
L090: 
L091: 			subject vehicle : HybridSUV;
L092: 			attribute requiredFuelCapacity : ISQ::VolumeValue;
L093: 
L094: 			require constraint fuelCarried {
L095: 				vehicle.fuelCapacity >= requiredFuelCapacity
L096: 			}
L097: 		}
L098: 
L099: 		requirement Cargo : FunctionalRequirementCheck {
L100: 			doc /* The Hybrid SUV shall carry the required volume of cargo. */
L101: 
L102: 			subject vehicle : HybridSUV;
L103: 			attribute requiredCargoVolume : ISQ::VolumeValue;
L104: 
L105: 			require constraint cargoCarried {
L106: 				vehicle.cargoVolume >= requiredCargoVolume
L107: 			}
L108: 		}
L109: 	}
L110: 
L111: 	/* ------------------------------------------------------------------ *
L112: 	 * UR1.2 EcoFriendliness - performance requirement
L113: 	 * ------------------------------------------------------------------ */
L114: 
L115: 	requirement <'UR1.2'> EcoFriendliness : PerformanceRequirementCheck {
L116: 		doc /* The Hybrid SUV shall be environmentally friendly. */
L117: 
L118: 		subject vehicle : HybridSUV;
L119: 
L120: 		requirement <'URI1.2.1'> Emissions : PerformanceRequirementCheck {
L121: 			doc /* The car shall meet the 2010 Kyoto Accord emissions standards, imposed as a regulatory limit. */
L122: 
L123: 			subject vehicle : HybridSUV;
L124: 
L125: 			attribute regulation : String = "2010 Kyoto Accord emissions standards";
L126: 			attribute regulationYear : Integer = 2010;
L127: 			attribute regulatoryLimit : EmissionsRateValue;
L128: 
L129: 			require constraint emissionsWithinRegulatoryLimit {
L130: 				vehicle.emissions <= regulatoryLimit
L131: 			}
L132: 		}
L133: 	}
L134: 
L135: 	/* ------------------------------------------------------------------ *
L136: 	 * UR1.3 Performance - performance requirement
L137: 	 * ------------------------------------------------------------------ */
L138: 
L139: 	requirement <'UR1.3'> Performance : PerformanceRequirementCheck {
L140: 		doc /* The Hybrid SUV shall provide the required acceleration, braking, range, power and fuel economy. */
L141: 
L142: 		subject vehicle : HybridSUV;
L143: 
L144: 		requirement Acceleration : PerformanceRequirementCheck {
L145: 			doc /* The Hybrid SUV shall accelerate within the maximum allowed acceleration time. */
L146: 
L147: 			subject vehicle : HybridSUV;
L148: 			attribute maxAccelerationTime : ISQ::TimeValue;
L149: 
L150: 			require constraint accelerationMet {
L151: 				vehicle.accelerationTime <= maxAccelerationTime
L152: 			}
L153: 		}
L154: 
L155: 		requirement Braking : PerformanceRequirementCheck {
L156: 			doc /* The Hybrid SUV shall stop within the maximum allowed braking distance. */
L157: 
L158: 			subject vehicle : HybridSUV;
L159: 			attribute maxBrakingDistance : ISQ::LengthValue;
L160: 
L161: 			require constraint brakingMet {
L162: 				vehicle.brakingDistance <= maxBrakingDistance
L163: 			}
L164: 		}
L165: 
L166: 		requirement Range : PerformanceRequirementCheck {
L167: 			doc /* The Hybrid SUV shall provide at least the required driving range. */
L168: 
L169: 			subject vehicle : HybridSUV;
L170: 			attribute requiredRange : ISQ::LengthValue;
L171: 
L172: 			require constraint rangeMet {
L173: 				vehicle.range >= requiredRange
L174: 			}
L175: 		}
L176: 
L177: 		requirement Power : PerformanceRequirementCheck {
L178: 			doc /* The Hybrid SUV shall deliver at least the required power. */
L179: 
L180: 			subject vehicle : HybridSUV;
L181: 			attribute requiredPower : ISQ::PowerValue;
L182: 
L183: 			require constraint powerMet {
L184: 				vehicle.power >= requiredPower
L185: 			}
L186: 		}
L187: 
L188: 		requirement <'UR1.3.1'> FuelEconomy : PerformanceRequirementCheck {
L189: 			doc
L190: 			/*
L191: 			 * The user shall obtain fuel economy exceeding the threshold provided
L192: 			 * by 95% of cars built in 2004.
L193: 			 */
L194: 
L195: 			subject vehicle : HybridSUV;
L196: 
L197: 			attribute benchmarkModelYear : Integer = 2004;
L198: 			attribute benchmarkPercentile : Real = 95.0;
L199: 			attribute fuelEconomyThreshold : FuelEconomyValue;
L200: 
L201: 			require constraint fuelEconomyExceedsBenchmark {
L202: 				vehicle.fuelEconomy > fuelEconomyThreshold
L203: 			}
L204: 		}
L205: 	}
L206: 
L207: 	/* ------------------------------------------------------------------ *
L208: 	 * UR1.4 Ergonomics
L209: 	 * ------------------------------------------------------------------ */
L210: 
L211: 	requirement <'UR1.4'> Ergonomics : RequirementCheck {
L212: 		doc /* The Hybrid SUV shall provide ergonomically acceptable driver and passenger accommodations. */
L213: 
L214: 		subject vehicle : HybridSUV;
L215: 	}
L216: 
L217: 	/* ------------------------------------------------------------------ *
L218: 	 * Top-level requirement group: all four stakeholder requirements are
L219: 	 * mandated by reference (referential required requirement usages).
L220: 	 * ------------------------------------------------------------------ */
L221: 
L222: 	requirement HybridSUVSpec : RequirementCheck {
L223: 		doc
L224: 		/*
L225: 		 * Top-level Hybrid SUV specification requirement group. Load,
L226: 		 * EcoFriendliness, Performance and Ergonomics are each required,
L227: 		 * by reference, so all four top-level stakeholder requirements
L228: 		 * must be satisfied.
L229: 		 */
L230: 
L231: 		subject vehicle : HybridSUV;
L232: 
L233: 		ref requirement load :> Load;
L234: 		ref requirement ecoFriendliness :> EcoFriendliness;
L235: 		ref requirement performance :> Performance;
L236: 		ref requirement ergonomics :> Ergonomics;
L237: 	}
L238: }
```

---
## CASE_017

### Written Specification
Specify a cause-and-effect modeling example demonstrating multi-causation and single-causation connections across structural and behavioral elements. Define four component types—two causal entities and two affected entities—and a four-way multi-causation connection linking two cause ends to two effect ends. Instantiate one part of each type and bind them through both typed and untyped multi-causation connections. Additionally, declare an occurrence, an item, a part, and an operational action, and connect them using both an inline multi-causation connection and named cause-and-effect role references where the occurrence and item act as causes and the part and action serve as effects. Finally, establish two direct pairwise causation links: one from the occurrence to the part, and another from the item to the action annotated with causation metadata specifying necessity as true and probability as 0.1.

### Candidate OMG SysML v2 Model
```sysml
L001: package CauseAndEffectExample {
L002:     private import CausationConnections::*;
L003:     private import Base::*;
L004:     private import ScalarValues::*;
L005: 
L006:     metadata def CausationMetadata {
L007:         attribute necessity : Boolean[1];
L008:         attribute probability : Real[1];
L009:     }
L010: 
L011:     part def Cause1;
L012:     part def Cause2;
L013:     part def Effect1;
L014:     part def Effect2;
L015: 
L016:     connection def FourWayMulticausation :> Multicausation {
L017:         end cause1 : Cause1[1] redefines Multicausation::causes;
L018:         end cause2 : Cause2[1] redefines Multicausation::causes;
L019:         end effect1 : Effect1[1] redefines Multicausation::effects;
L020:         end effect2 : Effect2[1] redefines Multicausation::effects;
L021:     }
L022: 
L023:     part cause1 : Cause1[1];
L024:     part cause2 : Cause2[1];
L025:     part effect1 : Effect1[1];
L026:     part effect2 : Effect2[1];
L027: 
L028:     connection typedMulticausation : FourWayMulticausation {
L029:         end typedCause1End : Cause1[1]
L030:             redefines FourWayMulticausation::cause1
L031:             references CauseAndEffectExample::cause1;
L032:         end typedCause2End : Cause2[1]
L033:             redefines FourWayMulticausation::cause2
L034:             references CauseAndEffectExample::cause2;
L035:         end typedEffect1End : Effect1[1]
L036:             redefines FourWayMulticausation::effect1
L037:             references CauseAndEffectExample::effect1;
L038:         end typedEffect2End : Effect2[1]
L039:             redefines FourWayMulticausation::effect2
L040:             references CauseAndEffectExample::effect2;
L041:     }
L042: 
L043:     connection untypedMulticausation : Multicausation {
L044:         end untypedCause1End : Cause1[1]
L045:             redefines Multicausation::causes
L046:             references CauseAndEffectExample::cause1;
L047:         end untypedCause2End : Cause2[1]
L048:             redefines Multicausation::causes
L049:             references CauseAndEffectExample::cause2;
L050:         end untypedEffect1End : Effect1[1]
L051:             redefines Multicausation::effects
L052:             references CauseAndEffectExample::effect1;
L053:         end untypedEffect2End : Effect2[1]
L054:             redefines Multicausation::effects
L055:             references CauseAndEffectExample::effect2;
L056:     }
L057: 
L058:     occurrence occurrence1;
L059:     item item1;
L060:     part part1;
L061:     action action1;
L062: 
L063:     connection inlineMulticausation : Multicausation {
L064:         end inlineOccurrenceCause : Anything[1]
L065:             redefines Multicausation::causes
L066:             references CauseAndEffectExample::occurrence1;
L067:         end inlineItemCause : Anything[1]
L068:             redefines Multicausation::causes
L069:             references CauseAndEffectExample::item1;
L070:         end inlinePartEffect : Anything[1]
L071:             redefines Multicausation::effects
L072:             references CauseAndEffectExample::part1;
L073:         end inlineActionEffect : Anything[1]
L074:             redefines Multicausation::effects
L075:             references CauseAndEffectExample::action1;
L076:     }
L077: 
L078:     connection namedRoleMulticausation : Multicausation {
L079:         end occurrenceCause : Anything[1]
L080:             redefines Multicausation::causes
L081:             references CauseAndEffectExample::occurrence1;
L082:         end itemCause : Anything[1]
L083:             redefines Multicausation::causes
L084:             references CauseAndEffectExample::item1;
L085:         end partEffect : Anything[1]
L086:             redefines Multicausation::effects
L087:             references CauseAndEffectExample::part1;
L088:         end actionEffect : Anything[1]
L089:             redefines Multicausation::effects
L090:             references CauseAndEffectExample::action1;
L091:     }
L092: 
L093:     connection occurrenceToPartCausation : Causation {
L094:         end directOccurrenceCause : Anything[1]
L095:             redefines Causation::causes
L096:             references CauseAndEffectExample::occurrence1;
L097:         end directPartEffect : Anything[1]
L098:             redefines Causation::effects
L099:             references CauseAndEffectExample::part1;
L100:     }
L101: 
L102:     connection itemToActionCausation : Causation {
L103:         end directItemCause : Anything[1]
L104:             redefines Causation::causes
L105:             references CauseAndEffectExample::item1;
L106:         end directActionEffect : Anything[1]
L107:             redefines Causation::effects
L108:             references CauseAndEffectExample::action1;
L109: 
L110:         @CausationMetadata {
L111:             necessity = true;
L112:             probability = 0.1;
L113:         }
L114:     }
L115: }
```

---
## CASE_018

### Written Specification
Specify a cause-and-effect modeling example demonstrating multi-causation and single-causation connections across structural and behavioral elements. Define four component types—two causal entities and two affected entities—and a four-way multi-causation connection linking two cause ends to two effect ends. Instantiate one part of each type and bind them through both typed and untyped multi-causation connections. Additionally, declare an occurrence, an item, a part, and an operational action, and connect them using both an inline multi-causation connection and named cause-and-effect role references where the occurrence and item act as causes and the part and action serve as effects. Finally, establish two direct pairwise causation links: one from the occurrence to the part, and another from the item to the action annotated with causation metadata specifying necessity as true and probability as 0.1.

### Candidate OMG SysML v2 Model
```sysml
L001: package CauseAndEffectExample {
L002: 
L003:     private import ScalarValues::Boolean;
L004:     private import ScalarValues::Real;
L005: 
L006:     metadata def CausationMetadata {
L007:         attribute necessity : Boolean;
L008:         attribute probability : Real;
L009:     }
L010: 
L011:     part def CausalEntity1;
L012:     part def CausalEntity2;
L013:     part def AffectedEntity1;
L014:     part def AffectedEntity2;
L015: 
L016:     connection def ComponentMultiCausationConnection {
L017:         end cause1 : CausalEntity1;
L018:         end cause2 : CausalEntity2;
L019:         end effect1 : AffectedEntity1;
L020:         end effect2 : AffectedEntity2;
L021:     }
L022: 
L023:     part causalEntity1 : CausalEntity1;
L024:     part causalEntity2 : CausalEntity2;
L025:     part affectedEntity1 : AffectedEntity1;
L026:     part affectedEntity2 : AffectedEntity2;
L027: 
L028:     connection typedComponentMultiCausation
L029:         : ComponentMultiCausationConnection {
L030:         end cause1 references causalEntity1;
L031:         end cause2 references causalEntity2;
L032:         end effect1 references affectedEntity1;
L033:         end effect2 references affectedEntity2;
L034:     }
L035: 
L036:     connection untypedComponentMultiCausation {
L037:         end cause1 references causalEntity1;
L038:         end cause2 references causalEntity2;
L039:         end effect1 references affectedEntity1;
L040:         end effect2 references affectedEntity2;
L041:     }
L042: 
L043:     occurrence def CausalOccurrence;
L044:     item def CausalItem;
L045:     part def AffectedStructuralPart;
L046:     action def OperationalAction;
L047: 
L048:     occurrence causalOccurrence : CausalOccurrence;
L049:     item causalItem : CausalItem;
L050:     part affectedStructuralPart : AffectedStructuralPart;
L051:     action operationalAction : OperationalAction;
L052: 
L053:     connection def BehavioralMultiCausationConnection {
L054:         end cause1 : CausalOccurrence;
L055:         end cause2 : CausalItem;
L056:         end effect1 : AffectedStructuralPart;
L057:         end effect2 : OperationalAction;
L058:     }
L059: 
L060:     connection inlineBehavioralMultiCausation {
L061:         end cause1 references causalOccurrence;
L062:         end cause2 references causalItem;
L063:         end effect1 references affectedStructuralPart;
L064:         end effect2 references operationalAction;
L065:     }
L066: 
L067:     connection namedBehavioralMultiCausation
L068:         : BehavioralMultiCausationConnection {
L069:         end cause1 references causalOccurrence;
L070:         end cause2 references causalItem;
L071:         end effect1 references affectedStructuralPart;
L072:         end effect2 references operationalAction;
L073:     }
L074: 
L075:     connection def PairwiseCausationConnection {
L076:         end cause;
L077:         end effect;
L078:     }
L079: 
L080:     connection occurrenceToPart : PairwiseCausationConnection {
L081:         end cause references causalOccurrence;
L082:         end effect references affectedStructuralPart;
L083:     }
L084: 
L085:     connection itemToAction : PairwiseCausationConnection {
L086:         end cause references causalItem;
L087:         end effect references operationalAction;
L088: 
L089:         metadata CausationMetadata {
L090:             necessity = true;
L091:             probability = 0.1;
L092:         }
L093:     }
L094: }
```

---
## CASE_019

### Written Specification
Specify a cause-and-effect modeling example demonstrating multi-causation and single-causation connections across structural and behavioral elements. Define four component types—two causal entities and two affected entities—and a four-way multi-causation connection linking two cause ends to two effect ends. Instantiate one part of each type and bind them through both typed and untyped multi-causation connections. Additionally, declare an occurrence, an item, a part, and an operational action, and connect them using both an inline multi-causation connection and named cause-and-effect role references where the occurrence and item act as causes and the part and action serve as effects. Finally, establish two direct pairwise causation links: one from the occurrence to the part, and another from the item to the action annotated with causation metadata specifying necessity as true and probability as 0.1.

### Candidate OMG SysML v2 Model
```sysml
L001: package CauseAndEffectExample {
L002: 
L003:     occurrence def CausalNode;
L004: 
L005:     part def CausalEntityA :> CausalNode;
L006:     part def CausalEntityB :> CausalNode;
L007:     part def AffectedEntityA :> CausalNode;
L008:     part def AffectedEntityB :> CausalNode;
L009: 
L010:     connection def Causation {
L011:         end cause : CausalNode;
L012:         end effect : CausalNode;
L013:     }
L014: 
L015:     connection def MultiCausation {
L016:         end cause1 : CausalNode;
L017:         end cause2 : CausalNode;
L018:         end effect1 : CausalNode;
L019:         end effect2 : CausalNode;
L020:     }
L021: 
L022:     metadata def CausationMetadata {
L023:         attribute necessity : ScalarValues::Boolean;
L024:         attribute probability : ScalarValues::Real;
L025:     }
L026: 
L027:     part causalA : CausalEntityA;
L028:     part causalB : CausalEntityB;
L029:     part affectedA : AffectedEntityA;
L030:     part affectedB : AffectedEntityB;
L031: 
L032:     connection typedMultiCausation : MultiCausation {
L033:         end cause1 ::> causalA;
L034:         end cause2 ::> causalB;
L035:         end effect1 ::> affectedA;
L036:         end effect2 ::> affectedB;
L037:     }
L038: 
L039:     connection untypedMultiCausation {
L040:         end cause1 ::> causalA;
L041:         end cause2 ::> causalB;
L042:         end effect1 ::> affectedA;
L043:         end effect2 ::> affectedB;
L044:     }
L045: 
L046:     occurrence def OperationalOccurrence :> CausalNode;
L047:     item def OperationalItem :> CausalNode;
L048:     part def OperationalPart :> CausalNode;
L049:     action def OperationalAction :> CausalNode;
L050: 
L051:     occurrence operationalOccurrence : OperationalOccurrence;
L052:     item operationalItem : OperationalItem;
L053:     part operationalPart : OperationalPart;
L054:     action operationalAction : OperationalAction;
L055: 
L056:     connection inlineMultiCausation : MultiCausation {
L057:         end cause1 ::> operationalOccurrence;
L058:         end cause2 ::> operationalItem;
L059:         end effect1 ::> operationalPart;
L060:         end effect2 ::> operationalAction;
L061:     }
L062: 
L063:     connection namedRoleMultiCausation : MultiCausation {
L064:         end cause1 ::> operationalOccurrence;
L065:         end cause2 ::> operationalItem;
L066:         end effect1 ::> operationalPart;
L067:         end effect2 ::> operationalAction;
L068:     }
L069: 
L070:     connection occurrenceToPart : Causation {
L071:         end cause ::> operationalOccurrence;
L072:         end effect ::> operationalPart;
L073:     }
L074: 
L075:     @CausationMetadata { necessity = true; probability = 0.1; }
L076:     connection itemToAction : Causation {
L077:         end cause ::> operationalItem;
L078:         end effect ::> operationalAction;
L079:     }
L080: }
```

---
## CASE_020

### Written Specification
This enterprise architecture model distinguishes a true system-of-systems from a single-enterprise system aggregation based on organizational ownership boundaries. The foundational structure defines an enterprise concept alongside three generic system types: System_a, System_b, and System_c.

Two specific individual enterprises establish the ownership context. Enterprise alpha hosts one constituent system, system_a1, whereas enterprise beta hosts two constituent systems, system_a2 and system_b1. Using specialized configurations of System_c1, the model contrasts two composite assemblies. The first configuration combines system_a2 and system_b1 and explicitly represents a non-system-of-systems because both constituent systems operate within the same owning enterprise. Conversely, the second configuration combines system_a1 and system_a2 and constitutes a true system-of-systems because its constituent systems originate from and remain contextualized within distinct enterprises.

### Candidate OMG SysML v2 Model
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

---
## CASE_021

### Written Specification
Specify an Arrowhead Framework profile and semantic metadata library covering design and detailed description levels. At the design level, model a system of systems composed of one or more local clouds, where each cloud contains one or more systems. Equip every system with string attributes for system name and network address, an integer port number, and one or more service ports specifying service definition, service URL, and interface protocol. At the detailed level, refine clouds and systems to expose a detailed service port containing zero or more nested protocol interface description ports with an encoding kind attribute, and assign detailed systems one or more general service method actions. Complement the hierarchy with eight semantic metadata tags classifying system of systems, cloud, system, service, and interface elements against global prototypes.

### Candidate OMG SysML v2 Model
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

---
## CASE_022

### Written Specification
Specify an Arrowhead Framework profile library, semantic metadata definitions, and mandatory core cloud services. Organize the hierarchy into a system of systems comprising one or more local clouds, each containing one or more systems with system name, address, port number, and service ports holding service definition, URL, and protocol attributes. At the detailed design-description layer, extend service ports with nested protocol interface ports carrying encoding kind, and assign systems one or more service method actions. Provide semantic metadata definitions linking system-of-systems, cloud, system, service, and interface elements to their structural prototypes. Within the Arrowhead Core local cloud, model a service registry, an orchestration system, and an HTTP authorization system with a public key, together with detailed variants exposing nested HTTP and MQTT interface ports and performing an echo behavior action.

### Candidate OMG SysML v2 Model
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
