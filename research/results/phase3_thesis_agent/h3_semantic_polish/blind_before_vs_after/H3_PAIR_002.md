STRICT CLOSED-BOOK CONSTRAINT: Do NOT use web search, browsing, or any external tools/references. Audit strictly and exclusively from the written specification and two candidate OMG SysML v2 models provided below.

You are a rigorous OMG SysML v2 semantic specification auditor conducting a strictly blind pairwise comparison.
You will receive ONLY:
1. A written engineering specification.
2. Two compiled-valid candidate OMG SysML v2 models: **Model A** and **Model B** (their order is randomized; you do NOT know which is before or after revision).

Evaluate both models against the written specification across Elements, Relations, and Constraints (accepting legitimate equivalent SysML v2 encodings). Determine:
1. Which model has higher semantic fidelity to the written specification (`"A"`, `"B"`, or `"tie"`).
2. What concrete semantic defects were fixed or introduced between Model A and Model B (citing line numbers `Lxxx-Lyyy` from Model A and Model B).
3. Whether the winner preserved all previously satisfied requirements without regressions.

Return ONLY a single valid JSON object inside ```json ... ``` with this exact schema:
```json
{
  "winner": "A" | "B" | "tie",
  "confidence": "high" | "medium" | "low",
  "model_a_verdict": "clean" | "minor_issues" | "major_defects" | "needs_review",
  "model_b_verdict": "clean" | "minor_issues" | "major_defects" | "needs_review",
  "winner_fixed_real_defect": true | false,
  "winner_introduced_regression": true | false,
  "key_differences": [
    {
      "aspect": "short_snake_case_tag",
      "model_a_evidence": "Lxxx-Lyyy evidence in Model A",
      "model_b_evidence": "Lxxx-Lyyy evidence in Model B",
      "better_model": "A" | "B" | "tie",
      "explanation": "concise technical explanation"
    }
  ],
  "overall_judgment": "1-3 sentence blind comparison verdict"
}
```

---

## Written Engineering Specification

Model a three-dimensional vehicle geometric assembly with nested coordinate-frame transformations and parametric bolt-pattern constraints. Define a chassis as a 4800x1840x1350 mm box, a lug bolt as a cylinder (14 mm radius, 40 mm height), and a wheel as a 220 mm wide cylinder whose radius equals half of 22 inches plus 110 mm of tire height. Equip each wheel with one to five lug bolts constrained evenly over 360 degrees at 72-degree intervals along a 60 mm placement circle at -8 mm axial offset. Instantiate a vehicle with a millimeter datum at the chassis bottom center (+X forward, +Z upward), center the chassis via negative half-length and half-width translation, and mount four wheels—front at x=1670, rear at x=-1820, y=±720, and z=80 mm—oriented via 90-degree X-axis rotations.

## Model A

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
L075:         assert constraint boltCountRange {
L076:             configuredBoltCount >= 1 and
L077:             configuredBoltCount <= 5
L078:         }
L079: 
L080:         assert constraint boltPattern : BoltPatternConstraint {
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

## Model B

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

Compare Model A and Model B against the written specification and return ONLY the JSON report.
