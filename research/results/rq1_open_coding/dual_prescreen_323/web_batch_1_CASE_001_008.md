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
