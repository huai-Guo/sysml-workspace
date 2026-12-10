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
L002:     attribute oneDegree : ScalarValues::Real = 0.017453292519943295;
L003:     attribute angleUnit : ScalarValues::String = "rad";
L004:     attribute zeroLength : ISQ::LengthValue = 0.0 [SI::mm];
L005:     attribute zeroAngle : ScalarValues::Real = 0.0 * oneDegree;
L006:     attribute oneInchAsLength : ISQ::LengthValue = 25.4 [SI::mm];
L007: 
L008:     attribute frontAxleX : ISQ::LengthValue = 1670.0 [SI::mm];
L009:     attribute rearAxleX : ISQ::LengthValue = -1820.0 [SI::mm];
L010:     attribute leftWheelY : ISQ::LengthValue = 720.0 [SI::mm];
L011:     attribute rightWheelY : ISQ::LengthValue = -720.0 [SI::mm];
L012:     attribute wheelCenterZ : ISQ::LengthValue = 80.0 [SI::mm];
L013:     attribute wheelXAxisRotation : ScalarValues::Real = 90.0 * oneDegree;
L014: 
L015:     attribute cos72 : ScalarValues::Real = 0.30901699437494745;
L016:     attribute sin72 : ScalarValues::Real = 0.9510565162951535;
L017:     attribute unitCircleX0 : ScalarValues::Real = 1.0;
L018:     attribute unitCircleY0 : ScalarValues::Real = 0.0;
L019:     attribute unitCircleX72 : ScalarValues::Real = 0.30901699437494745;
L020:     attribute unitCircleY72 : ScalarValues::Real = 0.9510565162951535;
L021:     attribute unitCircleX144 : ScalarValues::Real = -0.8090169943749473;
L022:     attribute unitCircleY144 : ScalarValues::Real = 0.5877852522924732;
L023:     attribute unitCircleX216 : ScalarValues::Real = -0.8090169943749475;
L024:     attribute unitCircleY216 : ScalarValues::Real = -0.5877852522924730;
L025:     attribute unitCircleX288 : ScalarValues::Real = 0.3090169943749473;
L026:     attribute unitCircleY288 : ScalarValues::Real = -0.9510565162951536;
L027: 
L028:     part def CoordinateFrame {
L029:         attribute frameName : ScalarValues::String;
L030:         attribute originReference : ScalarValues::String;
L031:         attribute linearUnit : ScalarValues::String;
L032:         attribute originX : ISQ::LengthValue;
L033:         attribute originY : ISQ::LengthValue;
L034:         attribute originZ : ISQ::LengthValue;
L035: 
L036:         attribute xDirectionMeaning : ScalarValues::String;
L037:         attribute yDirectionMeaning : ScalarValues::String;
L038:         attribute zDirectionMeaning : ScalarValues::String;
L039: 
L040:         attribute xAxisX : ScalarValues::Real;
L041:         attribute xAxisY : ScalarValues::Real;
L042:         attribute xAxisZ : ScalarValues::Real;
L043:         attribute yAxisX : ScalarValues::Real;
L044:         attribute yAxisY : ScalarValues::Real;
L045:         attribute yAxisZ : ScalarValues::Real;
L046:         attribute zAxisX : ScalarValues::Real;
L047:         attribute zAxisY : ScalarValues::Real;
L048:         attribute zAxisZ : ScalarValues::Real;
L049: 
L050:         assert constraint xAxisUnit {
L051:             xAxisX * xAxisX + xAxisY * xAxisY + xAxisZ * xAxisZ == 1.0
L052:         }
L053:         assert constraint yAxisUnit {
L054:             yAxisX * yAxisX + yAxisY * yAxisY + yAxisZ * yAxisZ == 1.0
L055:         }
L056:         assert constraint zAxisUnit {
L057:             zAxisX * zAxisX + zAxisY * zAxisY + zAxisZ * zAxisZ == 1.0
L058:         }
L059:         assert constraint xYOrthogonal {
L060:             xAxisX * yAxisX + xAxisY * yAxisY + xAxisZ * yAxisZ == 0.0
L061:         }
L062:         assert constraint xZOrthogonal {
L063:             xAxisX * zAxisX + xAxisY * zAxisY + xAxisZ * zAxisZ == 0.0
L064:         }
L065:         assert constraint yZOrthogonal {
L066:             yAxisX * zAxisX + yAxisY * zAxisY + yAxisZ * zAxisZ == 0.0
L067:         }
L068:         assert constraint rightHandedCrossX {
L069:             xAxisY * yAxisZ - xAxisZ * yAxisY == zAxisX
L070:         }
L071:         assert constraint rightHandedCrossY {
L072:             xAxisZ * yAxisX - xAxisX * yAxisZ == zAxisY
L073:         }
L074:         assert constraint rightHandedCrossZ {
L075:             xAxisX * yAxisY - xAxisY * yAxisX == zAxisZ
L076:         }
L077:     }
L078: 
L079:     part def FrameTransform {
L080:         attribute parentFrameName : ScalarValues::String;
L081:         attribute childFrameName : ScalarValues::String;
L082:         attribute translationUnit : ScalarValues::String;
L083:         attribute rotationUnit : ScalarValues::String;
L084: 
L085:         attribute translationX : ISQ::LengthValue;
L086:         attribute translationY : ISQ::LengthValue;
L087:         attribute translationZ : ISQ::LengthValue;
L088: 
L089:         attribute rotationAxisX : ScalarValues::Real;
L090:         attribute rotationAxisY : ScalarValues::Real;
L091:         attribute rotationAxisZ : ScalarValues::Real;
L092:         attribute rotationAngle : ScalarValues::Real;
L093: 
L094:         assert constraint rotationAxisUnit {
L095:             rotationAxisX * rotationAxisX + rotationAxisY * rotationAxisY + rotationAxisZ * rotationAxisZ == 1.0
L096:         }
L097:     }
L098: 
L099:     part def BoxGeometry {
L100:         attribute localOriginConvention : ScalarValues::String = "minimum corner; extents along local +X, +Y, +Z";
L101:         attribute length : ISQ::LengthValue;
L102:         attribute width : ISQ::LengthValue;
L103:         attribute height : ISQ::LengthValue;
L104: 
L105:         attribute minX : ISQ::LengthValue = 0.0 [SI::mm];
L106:         attribute minY : ISQ::LengthValue = 0.0 [SI::mm];
L107:         attribute minZ : ISQ::LengthValue = 0.0 [SI::mm];
L108:         attribute maxX : ISQ::LengthValue = minX + length;
L109:         attribute maxY : ISQ::LengthValue = minY + width;
L110:         attribute maxZ : ISQ::LengthValue = minZ + height;
L111: 
L112:         assert constraint maxXFromLength {
L113:             maxX == minX + length
L114:         }
L115:         assert constraint maxYFromWidth {
L116:             maxY == minY + width
L117:         }
L118:         assert constraint maxZFromHeight {
L119:             maxZ == minZ + height
L120:         }
L121:     }
L122: 
L123:     part def CylinderGeometry {
L124:         attribute localAxisConvention : ScalarValues::String = "local +Z is the cylinder axial direction";
L125:         attribute radius : ISQ::LengthValue;
L126:         attribute height : ISQ::LengthValue;
L127:         attribute width : ISQ::LengthValue;
L128: 
L129:         attribute axisX : ScalarValues::Real;
L130:         attribute axisY : ScalarValues::Real;
L131:         attribute axisZ : ScalarValues::Real;
L132:         attribute minAxial : ISQ::LengthValue = -height / 2.0;
L133:         attribute maxAxial : ISQ::LengthValue = height / 2.0;
L134: 
L135:         assert constraint widthIsAxialHeight {
L136:             width == height
L137:         }
L138:         assert constraint minAxialFromHeight {
L139:             minAxial == -height / 2.0
L140:         }
L141:         assert constraint maxAxialFromHeight {
L142:             maxAxial == height / 2.0
L143:         }
L144:         assert constraint axisUnit {
L145:             axisX * axisX + axisY * axisY + axisZ * axisZ == 1.0
L146:         }
L147:     }
L148: 
L149:     part def Chassis {
L150:         attribute chassisLength : ISQ::LengthValue = 4800.0 [SI::mm];
L151:         attribute chassisWidth : ISQ::LengthValue = 1840.0 [SI::mm];
L152:         attribute chassisHeight : ISQ::LengthValue = 1350.0 [SI::mm];
L153:         attribute halfLength : ISQ::LengthValue = chassisLength / 2.0;
L154:         attribute halfWidth : ISQ::LengthValue = chassisWidth / 2.0;
L155: 
L156:         part geometry : BoxGeometry {
L157:             attribute :>> length = chassisLength;
L158:             attribute :>> width = chassisWidth;
L159:             attribute :>> height = chassisHeight;
L160:         }
L161: 
L162:         part chassisToVehicleDatum : FrameTransform {
L163:             attribute :>> parentFrameName = "vehicleMillimetreDatum";
L164:             attribute :>> childFrameName = "chassisFrame";
L165:             attribute :>> translationUnit = "mm";
L166:             attribute :>> rotationUnit = "rad";
L167:             attribute :>> translationX = -halfLength;
L168:             attribute :>> translationY = -halfWidth;
L169:             attribute :>> translationZ = zeroLength;
L170:             attribute :>> rotationAxisX = 1.0;
L171:             attribute :>> rotationAxisY = 0.0;
L172:             attribute :>> rotationAxisZ = 0.0;
L173:             attribute :>> rotationAngle = zeroAngle;
L174:         }
L175: 
L176:         part chassisFrame : CoordinateFrame {
L177:             attribute :>> frameName = "chassisFrame";
L178:             attribute :>> originReference = "minimum corner after centering translation";
L179:             attribute :>> linearUnit = "mm";
L180:             attribute :>> originX = chassisToVehicleDatum.translationX;
L181:             attribute :>> originY = chassisToVehicleDatum.translationY;
L182:             attribute :>> originZ = chassisToVehicleDatum.translationZ;
L183:             attribute :>> xDirectionMeaning = "+X forward";
L184:             attribute :>> yDirectionMeaning = "+Y lateral";
L185:             attribute :>> zDirectionMeaning = "+Z upward";
L186:             attribute :>> xAxisX = 1.0;
L187:             attribute :>> xAxisY = 0.0;
L188:             attribute :>> xAxisZ = 0.0;
L189:             attribute :>> yAxisX = 0.0;
L190:             attribute :>> yAxisY = 1.0;
L191:             attribute :>> yAxisZ = 0.0;
L192:             attribute :>> zAxisX = 0.0;
L193:             attribute :>> zAxisY = 0.0;
L194:             attribute :>> zAxisZ = 1.0;
L195:         }
L196: 
L197:         assert constraint chassisLengthIs4800mm {
L198:             chassisLength == 4800.0 [SI::mm]
L199:         }
L200:         assert constraint chassisWidthIs1840mm {
L201:             chassisWidth == 1840.0 [SI::mm]
L202:         }
L203:         assert constraint chassisHeightIs1350mm {
L204:             chassisHeight == 1350.0 [SI::mm]
L205:         }
L206:         assert constraint chassisBoxLength {
L207:             geometry.length == chassisLength
L208:         }
L209:         assert constraint chassisBoxWidth {
L210:             geometry.width == chassisWidth
L211:         }
L212:         assert constraint chassisBoxHeight {
L213:             geometry.height == chassisHeight
L214:         }
L215:         assert constraint chassisHalfLengthFromLength {
L216:             halfLength == chassisLength / 2.0
L217:         }
L218:         assert constraint chassisHalfWidthFromWidth {
L219:             halfWidth == chassisWidth / 2.0
L220:         }
L221:         assert constraint chassisHalfLengthIs2400mm {
L222:             halfLength == 2400.0 [SI::mm]
L223:         }
L224:         assert constraint chassisHalfWidthIs920mm {
L225:             halfWidth == 920.0 [SI::mm]
L226:         }
L227:         assert constraint chassisCenteringXTranslation {
L228:             chassisToVehicleDatum.translationX == -halfLength
L229:         }
L230:         assert constraint chassisCenteringYTranslation {
L231:             chassisToVehicleDatum.translationY == -halfWidth
L232:         }
L233:         assert constraint chassisBottomAtDatumPlane {
L234:             chassisToVehicleDatum.translationZ == zeroLength
L235:         }
L236:         assert constraint chassisBottomCenterXAtDatum {
L237:             chassisToVehicleDatum.translationX + halfLength == zeroLength
L238:         }
L239:         assert constraint chassisBottomCenterYAtDatum {
L240:             chassisToVehicleDatum.translationY + halfWidth == zeroLength
L241:         }
L242:         assert constraint chassisFrameOriginXFollowsTransform {
L243:             chassisFrame.originX == chassisToVehicleDatum.translationX
L244:         }
L245:         assert constraint chassisFrameOriginYFollowsTransform {
L246:             chassisFrame.originY == chassisToVehicleDatum.translationY
L247:         }
L248:         assert constraint chassisFrameOriginZFollowsTransform {
L249:             chassisFrame.originZ == chassisToVehicleDatum.translationZ
L250:         }
L251:         assert constraint chassisTransformParent {
L252:             chassisToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L253:         }
L254:         assert constraint chassisTransformChild {
L255:             chassisToVehicleDatum.childFrameName == "chassisFrame"
L256:         }
L257:         assert constraint chassisTransformRotationAxisX {
L258:             chassisToVehicleDatum.rotationAxisX == 1.0
L259:         }
L260:         assert constraint chassisTransformRotationAxisY {
L261:             chassisToVehicleDatum.rotationAxisY == 0.0
L262:         }
L263:         assert constraint chassisTransformRotationAxisZ {
L264:             chassisToVehicleDatum.rotationAxisZ == 0.0
L265:         }
L266:         assert constraint chassisTransformRotationAngle {
L267:             chassisToVehicleDatum.rotationAngle == zeroAngle
L268:         }
L269:         assert constraint chassisFrameName {
L270:             chassisFrame.frameName == "chassisFrame"
L271:         }
L272:         assert constraint chassisFrameOriginReference {
L273:             chassisFrame.originReference == "minimum corner after centering translation"
L274:         }
L275:         assert constraint chassisFrameLinearUnit {
L276:             chassisFrame.linearUnit == "mm"
L277:         }
L278:         assert constraint chassisFrameXDirection {
L279:             chassisFrame.xDirectionMeaning == "+X forward"
L280:         }
L281:         assert constraint chassisFrameZDirection {
L282:             chassisFrame.zDirectionMeaning == "+Z upward"
L283:         }
L284:     }
L285: 
L286:     part def LugBolt {
L287:         attribute lugRadius : ISQ::LengthValue = 14.0 [SI::mm];
L288:         attribute lugHeight : ISQ::LengthValue = 40.0 [SI::mm];
L289: 
L290:         attribute slotIndex : ScalarValues::Integer;
L291:         attribute angleStep : ScalarValues::Real;
L292:         attribute fullTurn : ScalarValues::Real;
L293:         attribute slotAngle : ScalarValues::Real;
L294:         attribute placementRadius : ISQ::LengthValue;
L295:         attribute axialOffset : ISQ::LengthValue;
L296:         attribute unitCircleX : ScalarValues::Real;
L297:         attribute unitCircleY : ScalarValues::Real;
L298:         attribute positionX : ISQ::LengthValue;
L299:         attribute positionY : ISQ::LengthValue;
L300: 
L301:         part geometry : CylinderGeometry {
L302:             attribute :>> radius = lugRadius;
L303:             attribute :>> height = lugHeight;
L304:             attribute :>> width = lugHeight;
L305:             attribute :>> axisX = 0.0;
L306:             attribute :>> axisY = 0.0;
L307:             attribute :>> axisZ = 1.0;
L308:         }
L309: 
L310:         part lugBoltFrame : CoordinateFrame {
L311:             attribute :>> frameName = "lugBoltFrame";
L312:             attribute :>> originReference = "bolt center at wheel local pattern site";
L313:             attribute :>> linearUnit = "mm";
L314:             attribute :>> originX = positionX;
L315:             attribute :>> originY = positionY;
L316:             attribute :>> originZ = axialOffset;
L317:             attribute :>> xDirectionMeaning = "+X";
L318:             attribute :>> yDirectionMeaning = "+Y";
L319:             attribute :>> zDirectionMeaning = "+Z";
L320:             attribute :>> xAxisX = 1.0;
L321:             attribute :>> xAxisY = 0.0;
L322:             attribute :>> xAxisZ = 0.0;
L323:             attribute :>> yAxisX = 0.0;
L324:             attribute :>> yAxisY = 1.0;
L325:             attribute :>> yAxisZ = 0.0;
L326:             attribute :>> zAxisX = 0.0;
L327:             attribute :>> zAxisY = 0.0;
L328:             attribute :>> zAxisZ = 1.0;
L329:         }
L330: 
L331:         part lugBoltToWheelFrame : FrameTransform {
L332:             attribute :>> parentFrameName = "wheelFrame";
L333:             attribute :>> childFrameName = "lugBoltFrame";
L334:             attribute :>> translationUnit = "mm";
L335:             attribute :>> rotationUnit = "rad";
L336:             attribute :>> translationX = positionX;
L337:             attribute :>> translationY = positionY;
L338:             attribute :>> translationZ = axialOffset;
L339:             attribute :>> rotationAxisX = 1.0;
L340:             attribute :>> rotationAxisY = 0.0;
L341:             attribute :>> rotationAxisZ = 0.0;
L342:             attribute :>> rotationAngle = zeroAngle;
L343:         }
L344: 
L345:         assert constraint lugBoltRadiusIs14mm {
L346:             geometry.radius == 14.0 [SI::mm]
L347:         }
L348:         assert constraint lugBoltHeightIs40mm {
L349:             geometry.height == 40.0 [SI::mm]
L350:         }
L351:         assert constraint lugBoltWidthIs40mm {
L352:             geometry.width == 40.0 [SI::mm]
L353:         }
L354:         assert constraint lugBoltSlotIndexMinimum {
L355:             slotIndex >= 1
L356:         }
L357:         assert constraint lugBoltSlotIndexMaximum {
L358:             slotIndex <= 5
L359:         }
L360:         assert constraint lugBoltAngleStepIs72degrees {
L361:             angleStep == 72.0 * oneDegree
L362:         }
L363:         assert constraint lugBoltFullTurnIs360degrees {
L364:             fullTurn == 360.0 * oneDegree
L365:         }
L366:         assert constraint lugBoltFullTurnIsFiveSteps {
L367:             fullTurn == 5.0 * angleStep
L368:         }
L369:         assert constraint lugBoltSlotAngleFromIndex {
L370:             slotAngle == (slotIndex - 1) * angleStep
L371:         }
L372:         assert constraint lugBoltSlotAngleMinimum {
L373:             slotAngle >= zeroAngle
L374:         }
L375:         assert constraint lugBoltSlotAngleMaximum {
L376:             slotAngle < fullTurn
L377:         }
L378:         assert constraint lugBoltPlacementRadiusIs60mm {
L379:             placementRadius == 60.0 [SI::mm]
L380:         }
L381:         assert constraint lugBoltAxialOffsetIsMinus8mm {
L382:             axialOffset == -8.0 [SI::mm]
L383:         }
L384:         assert constraint lugBoltUnitCircleNorm {
L385:             unitCircleX * unitCircleX + unitCircleY * unitCircleY == 1.0
L386:         }
L387:         assert constraint lugBoltPositionXFromRadius {
L388:             positionX == placementRadius * unitCircleX
L389:         }
L390:         assert constraint lugBoltPositionYFromRadius {
L391:             positionY == placementRadius * unitCircleY
L392:         }
L393:         assert constraint lugBoltPlacementCircle {
L394:             positionX * positionX + positionY * positionY == placementRadius * placementRadius
L395:         }
L396:         assert constraint lugBoltFrameOriginX {
L397:             lugBoltFrame.originX == positionX
L398:         }
L399:         assert constraint lugBoltFrameOriginY {
L400:             lugBoltFrame.originY == positionY
L401:         }
L402:         assert constraint lugBoltFrameOriginZ {
L403:             lugBoltFrame.originZ == axialOffset
L404:         }
L405:         assert constraint lugBoltTransformX {
L406:             lugBoltToWheelFrame.translationX == positionX
L407:         }
L408:         assert constraint lugBoltTransformY {
L409:             lugBoltToWheelFrame.translationY == positionY
L410:         }
L411:         assert constraint lugBoltTransformZ {
L412:             lugBoltToWheelFrame.translationZ == axialOffset
L413:         }
L414:         assert constraint lugBoltTransformParent {
L415:             lugBoltToWheelFrame.parentFrameName == "wheelFrame"
L416:         }
L417:         assert constraint lugBoltTransformChild {
L418:             lugBoltToWheelFrame.childFrameName == "lugBoltFrame"
L419:         }
L420:         assert constraint lugBoltTransformRotationAxisX {
L421:             lugBoltToWheelFrame.rotationAxisX == 1.0
L422:         }
L423:         assert constraint lugBoltTransformRotationAxisY {
L424:             lugBoltToWheelFrame.rotationAxisY == 0.0
L425:         }
L426:         assert constraint lugBoltTransformRotationAxisZ {
L427:             lugBoltToWheelFrame.rotationAxisZ == 0.0
L428:         }
L429:         assert constraint lugBoltTransformRotationAngle {
L430:             lugBoltToWheelFrame.rotationAngle == zeroAngle
L431:         }
L432:     }
L433: 
L434:     part def Wheel {
L435:         attribute rimDiameterInches : ScalarValues::Real = 22.0;
L436:         attribute rimDiameter : ISQ::LengthValue = rimDiameterInches * oneInchAsLength;
L437:         attribute rimRadius : ISQ::LengthValue = rimDiameter / 2.0;
L438:         attribute tireHeight : ISQ::LengthValue = 110.0 [SI::mm];
L439:         attribute wheelRadius : ISQ::LengthValue = rimRadius + tireHeight;
L440:         attribute wheelRadiusComputed : ISQ::LengthValue = 389.4 [SI::mm];
L441:         attribute wheelWidth : ISQ::LengthValue = 220.0 [SI::mm];
L442: 
L443:         attribute boltSlotCount : ScalarValues::Integer = 5;
L444:         attribute minimumLugBolts : ScalarValues::Integer = 1;
L445:         attribute maximumLugBolts : ScalarValues::Integer = 5;
L446:         attribute lugBoltMultiplicity : ScalarValues::String = "1..5";
L447:         attribute boltPatternAngleStep : ScalarValues::Real = 72.0 * oneDegree;
L448:         attribute boltPatternFullTurn : ScalarValues::Real = 360.0 * oneDegree;
L449:         attribute boltPatternRadius : ISQ::LengthValue = 60.0 [SI::mm];
L450:         attribute boltPatternAxialOffset : ISQ::LengthValue = -8.0 [SI::mm];
L451: 
L452:         part wheelGeometry : CylinderGeometry {
L453:             attribute :>> radius = wheelRadius;
L454:             attribute :>> height = wheelWidth;
L455:             attribute :>> width = wheelWidth;
L456:             attribute :>> axisX = 0.0;
L457:             attribute :>> axisY = 0.0;
L458:             attribute :>> axisZ = 1.0;
L459:         }
L460: 
L461:         part wheelToVehicleDatum : FrameTransform;
L462: 
L463:         part wheelFrame : CoordinateFrame {
L464:             attribute :>> frameName = "wheelFrame";
L465:             attribute :>> originReference = "wheel center";
L466:             attribute :>> linearUnit = "mm";
L467:             attribute :>> originX = wheelToVehicleDatum.translationX;
L468:             attribute :>> originY = wheelToVehicleDatum.translationY;
L469:             attribute :>> originZ = wheelToVehicleDatum.translationZ;
L470:             attribute :>> xDirectionMeaning = "wheel local +X";
L471:             attribute :>> yDirectionMeaning = "wheel local +Y after 90-degree +X rotation";
L472:             attribute :>> zDirectionMeaning = "wheel local cylinder axial direction rotated by 90 degrees about +X";
L473:             attribute :>> xAxisX = 1.0;
L474:             attribute :>> xAxisY = 0.0;
L475:             attribute :>> xAxisZ = 0.0;
L476:             attribute :>> yAxisX = 0.0;
L477:             attribute :>> yAxisY = 0.0;
L478:             attribute :>> yAxisZ = 1.0;
L479:             attribute :>> zAxisX = 0.0;
L480:             attribute :>> zAxisY = -1.0;
L481:             attribute :>> zAxisZ = 0.0;
L482:         }
L483: 
L484:         part lugBoltAt0deg[1] : LugBolt {
L485:             attribute :>> slotIndex = 1;
L486:             attribute :>> angleStep = boltPatternAngleStep;
L487:             attribute :>> fullTurn = boltPatternFullTurn;
L488:             attribute :>> slotAngle = 0.0 * oneDegree;
L489:             attribute :>> placementRadius = boltPatternRadius;
L490:             attribute :>> axialOffset = boltPatternAxialOffset;
L491:             attribute :>> unitCircleX = unitCircleX0;
L492:             attribute :>> unitCircleY = unitCircleY0;
L493:             attribute :>> positionX = boltPatternRadius * unitCircleX0;
L494:             attribute :>> positionY = boltPatternRadius * unitCircleY0;
L495:         }
L496: 
L497:         part lugBoltAt72deg[0..1] : LugBolt {
L498:             attribute :>> slotIndex = 2;
L499:             attribute :>> angleStep = boltPatternAngleStep;
L500:             attribute :>> fullTurn = boltPatternFullTurn;
L501:             attribute :>> slotAngle = boltPatternAngleStep;
L502:             attribute :>> placementRadius = boltPatternRadius;
L503:             attribute :>> axialOffset = boltPatternAxialOffset;
L504:             attribute :>> unitCircleX = unitCircleX72;
L505:             attribute :>> unitCircleY = unitCircleY72;
L506:             attribute :>> positionX = boltPatternRadius * unitCircleX72;
L507:             attribute :>> positionY = boltPatternRadius * unitCircleY72;
L508:         }
L509: 
L510:         part lugBoltAt144deg[0..1] : LugBolt {
L511:             attribute :>> slotIndex = 3;
L512:             attribute :>> angleStep = boltPatternAngleStep;
L513:             attribute :>> fullTurn = boltPatternFullTurn;
L514:             attribute :>> slotAngle = 2.0 * boltPatternAngleStep;
L515:             attribute :>> placementRadius = boltPatternRadius;
L516:             attribute :>> axialOffset = boltPatternAxialOffset;
L517:             attribute :>> unitCircleX = unitCircleX144;
L518:             attribute :>> unitCircleY = unitCircleY144;
L519:             attribute :>> positionX = boltPatternRadius * unitCircleX144;
L520:             attribute :>> positionY = boltPatternRadius * unitCircleY144;
L521:         }
L522: 
L523:         part lugBoltAt216deg[0..1] : LugBolt {
L524:             attribute :>> slotIndex = 4;
L525:             attribute :>> angleStep = boltPatternAngleStep;
L526:             attribute :>> fullTurn = boltPatternFullTurn;
L527:             attribute :>> slotAngle = 3.0 * boltPatternAngleStep;
L528:             attribute :>> placementRadius = boltPatternRadius;
L529:             attribute :>> axialOffset = boltPatternAxialOffset;
L530:             attribute :>> unitCircleX = unitCircleX216;
L531:             attribute :>> unitCircleY = unitCircleY216;
L532:             attribute :>> positionX = boltPatternRadius * unitCircleX216;
L533:             attribute :>> positionY = boltPatternRadius * unitCircleY216;
L534:         }
L535: 
L536:         part lugBoltAt288deg[0..1] : LugBolt {
L537:             attribute :>> slotIndex = 5;
L538:             attribute :>> angleStep = boltPatternAngleStep;
L539:             attribute :>> fullTurn = boltPatternFullTurn;
L540:             attribute :>> slotAngle = 4.0 * boltPatternAngleStep;
L541:             attribute :>> placementRadius = boltPatternRadius;
L542:             attribute :>> axialOffset = boltPatternAxialOffset;
L543:             attribute :>> unitCircleX = unitCircleX288;
L544:             attribute :>> unitCircleY = unitCircleY288;
L545:             attribute :>> positionX = boltPatternRadius * unitCircleX288;
L546:             attribute :>> positionY = boltPatternRadius * unitCircleY288;
L547:         }
L548: 
L549:         assert constraint wheelRimDiameterIs22Inches {
L550:             rimDiameter == 22.0 * oneInchAsLength
L551:         }
L552:         assert constraint wheelRimRadiusFromDiameter {
L553:             rimRadius == rimDiameter / 2.0
L554:         }
L555:         assert constraint wheelTireHeightIs110mm {
L556:             tireHeight == 110.0 [SI::mm]
L557:         }
L558:         assert constraint wheelRadiusFromRimAndTire {
L559:             wheelRadius == rimDiameter / 2.0 + tireHeight
L560:         }
L561:         assert constraint wheelRadiusComputedIs389Point4mm {
L562:             wheelRadius == 389.4 [SI::mm]
L563:         }
L564:         assert constraint wheelRadiusComputedAttributeIs389Point4mm {
L565:             wheelRadiusComputed == wheelRadius
L566:         }
L567:         assert constraint wheelWidthIs220mm {
L568:             wheelWidth == 220.0 [SI::mm]
L569:         }
L570:         assert constraint wheelGeometryRadius {
L571:             wheelGeometry.radius == wheelRadius
L572:         }
L573:         assert constraint wheelGeometryHeight {
L574:             wheelGeometry.height == wheelWidth
L575:         }
L576:         assert constraint wheelGeometryWidth {
L577:             wheelGeometry.width == wheelWidth
L578:         }
L579:         assert constraint wheelGeometryLocalAxialDirection {
L580:             wheelGeometry.axisZ == 1.0
L581:         }
L582:         assert constraint wheelFrameOriginXFromTransform {
L583:             wheelFrame.originX == wheelToVehicleDatum.translationX
L584:         }
L585:         assert constraint wheelFrameOriginYFromTransform {
L586:             wheelFrame.originY == wheelToVehicleDatum.translationY
L587:         }
L588:         assert constraint wheelFrameOriginZFromTransform {
L589:             wheelFrame.originZ == wheelToVehicleDatum.translationZ
L590:         }
L591:         assert constraint wheelRotationAngleIs90degrees {
L592:             wheelXAxisRotation == 90.0 * oneDegree
L593:         }
L594:         assert constraint wheelRotationAngleIsQuarterTurn {
L595:             wheelXAxisRotation == 1.5707963267948966
L596:         }
L597:         assert constraint wheelRotationTransformAngle {
L598:             wheelToVehicleDatum.rotationAngle == wheelXAxisRotation
L599:         }
L600:         assert constraint wheelRotationAxisX {
L601:             wheelToVehicleDatum.rotationAxisX == 1.0
L602:         }
L603:         assert constraint wheelRotationAxisY {
L604:             wheelToVehicleDatum.rotationAxisY == 0.0
L605:         }
L606:         assert constraint wheelRotationAxisZ {
L607:             wheelToVehicleDatum.rotationAxisZ == 0.0
L608:         }
L609:         assert constraint wheelTransformParentName {
L610:             wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L611:         }
L612:         assert constraint wheelTransformTranslationUnit {
L613:             wheelToVehicleDatum.translationUnit == "mm"
L614:         }
L615:         assert constraint wheelTransformRotationUnit {
L616:             wheelToVehicleDatum.rotationUnit == "rad"
L617:         }
L618:         assert constraint wheelFrameRotatedYAxis {
L619:             wheelFrame.yAxisZ == 1.0
L620:         }
L621:         assert constraint wheelFrameRotatedZAxis {
L622:             wheelFrame.zAxisY == -1.0
L623:         }
L624:         assert constraint boltSlotCountIsFive {
L625:             boltSlotCount == 5
L626:         }
L627:         assert constraint minimumLugBoltsIsOne {
L628:             minimumLugBolts == 1
L629:         }
L630:         assert constraint maximumLugBoltsIsFive {
L631:             maximumLugBolts == 5
L632:         }
L633:         assert constraint lugBoltMultiplicityIs1To5 {
L634:             lugBoltMultiplicity == "1..5"
L635:         }
L636:         assert constraint lugBoltMaximumMatchesSlotCount {
L637:             maximumLugBolts == boltSlotCount
L638:         }
L639:         assert constraint boltPatternAngleStepIs72degrees {
L640:             boltPatternAngleStep == 72.0 * oneDegree
L641:         }
L642:         assert constraint boltPatternFullTurnIs360degrees {
L643:             boltPatternFullTurn == 360.0 * oneDegree
L644:         }
L645:         assert constraint boltPatternFullTurnCovers360degrees {
L646:             boltPatternFullTurn == 5.0 * boltPatternAngleStep
L647:         }
L648:         assert constraint boltPlacementRadiusIs60mm {
L649:             boltPatternRadius == 60.0 [SI::mm]
L650:         }
L651:         assert constraint boltAxialOffsetIsMinus8mm {
L652:             boltPatternAxialOffset == -8.0 [SI::mm]
L653:         }
L654:         assert constraint unitCircle0Norm {
L655:             unitCircleX0 * unitCircleX0 + unitCircleY0 * unitCircleY0 == 1.0
L656:         }
L657:         assert constraint unitCircle72Norm {
L658:             unitCircleX72 * unitCircleX72 + unitCircleY72 * unitCircleY72 == 1.0
L659:         }
L660:         assert constraint unitCircle144Norm {
L661:             unitCircleX144 * unitCircleX144 + unitCircleY144 * unitCircleY144 == 1.0
L662:         }
L663:         assert constraint unitCircle216Norm {
L664:             unitCircleX216 * unitCircleX216 + unitCircleY216 * unitCircleY216 == 1.0
L665:         }
L666:         assert constraint unitCircle288Norm {
L667:             unitCircleX288 * unitCircleX288 + unitCircleY288 * unitCircleY288 == 1.0
L668:         }
L669:         assert constraint adjacentDot0To72 {
L670:             unitCircleX0 * unitCircleX72 + unitCircleY0 * unitCircleY72 == cos72
L671:         }
L672:         assert constraint adjacentDot72To144 {
L673:             unitCircleX72 * unitCircleX144 + unitCircleY72 * unitCircleY144 == cos72
L674:         }
L675:         assert constraint adjacentDot144To216 {
L676:             unitCircleX144 * unitCircleX216 + unitCircleY144 * unitCircleY216 == cos72
L677:         }
L678:         assert constraint adjacentDot216To288 {
L679:             unitCircleX216 * unitCircleX288 + unitCircleY216 * unitCircleY288 == cos72
L680:         }
L681:         assert constraint adjacentDot288To0 {
L682:             unitCircleX288 * unitCircleX0 + unitCircleY288 * unitCircleY0 == cos72
L683:         }
L684:         assert constraint adjacentSine0To72 {
L685:             unitCircleX0 * unitCircleY72 - unitCircleY0 * unitCircleX72 == sin72
L686:         }
L687:         assert constraint adjacentSine72To144 {
L688:             unitCircleX72 * unitCircleY144 - unitCircleY72 * unitCircleX144 == sin72
L689:         }
L690:         assert constraint adjacentSine144To216 {
L691:             unitCircleX144 * unitCircleY216 - unitCircleY144 * unitCircleX216 == sin72
L692:         }
L693:         assert constraint adjacentSine216To288 {
L694:             unitCircleX216 * unitCircleY288 - unitCircleY216 * unitCircleX288 == sin72
L695:         }
L696:         assert constraint adjacentSine288To0 {
L697:             unitCircleX288 * unitCircleY0 - unitCircleY288 * unitCircleX0 == sin72
L698:         }
L699:     }
L700: 
L701:     part def Vehicle {
L702:         attribute datumUnit : ScalarValues::String = "mm";
L703:         attribute datumOrigin : ScalarValues::String = "chassis bottom center";
L704: 
L705:         part vehicleMillimetreDatum : CoordinateFrame {
L706:             attribute :>> frameName = "vehicleMillimetreDatum";
L707:             attribute :>> originReference = "chassis bottom center";
L708:             attribute :>> linearUnit = "mm";
L709:             attribute :>> originX = zeroLength;
L710:             attribute :>> originY = zeroLength;
L711:             attribute :>> originZ = zeroLength;
L712:             attribute :>> xDirectionMeaning = "+X forward";
L713:             attribute :>> yDirectionMeaning = "+Y lateral";
L714:             attribute :>> zDirectionMeaning = "+Z upward";
L715:             attribute :>> xAxisX = 1.0;
L716:             attribute :>> xAxisY = 0.0;
L717:             attribute :>> xAxisZ = 0.0;
L718:             attribute :>> yAxisX = 0.0;
L719:             attribute :>> yAxisY = 1.0;
L720:             attribute :>> yAxisZ = 0.0;
L721:             attribute :>> zAxisX = 0.0;
L722:             attribute :>> zAxisY = 0.0;
L723:             attribute :>> zAxisZ = 1.0;
L724:         }
L725: 
L726:         part chassis : Chassis;
L727: 
L728:         part frontLeftWheel : Wheel {
L729:             part :>> wheelToVehicleDatum {
L730:                 attribute :>> parentFrameName = "vehicleMillimetreDatum";
L731:                 attribute :>> childFrameName = "frontLeftWheelFrame";
L732:                 attribute :>> translationUnit = "mm";
L733:                 attribute :>> rotationUnit = "rad";
L734:                 attribute :>> translationX = frontAxleX;
L735:                 attribute :>> translationY = leftWheelY;
L736:                 attribute :>> translationZ = wheelCenterZ;
L737:                 attribute :>> rotationAxisX = 1.0;
L738:                 attribute :>> rotationAxisY = 0.0;
L739:                 attribute :>> rotationAxisZ = 0.0;
L740:                 attribute :>> rotationAngle = wheelXAxisRotation;
L741:             }
L742:         }
L743: 
L744:         part frontRightWheel : Wheel {
L745:             part :>> wheelToVehicleDatum {
L746:                 attribute :>> parentFrameName = "vehicleMillimetreDatum";
L747:                 attribute :>> childFrameName = "frontRightWheelFrame";
L748:                 attribute :>> translationUnit = "mm";
L749:                 attribute :>> rotationUnit = "rad";
L750:                 attribute :>> translationX = frontAxleX;
L751:                 attribute :>> translationY = rightWheelY;
L752:                 attribute :>> translationZ = wheelCenterZ;
L753:                 attribute :>> rotationAxisX = 1.0;
L754:                 attribute :>> rotationAxisY = 0.0;
L755:                 attribute :>> rotationAxisZ = 0.0;
L756:                 attribute :>> rotationAngle = wheelXAxisRotation;
L757:             }
L758:         }
L759: 
L760:         part rearLeftWheel : Wheel {
L761:             part :>> wheelToVehicleDatum {
L762:                 attribute :>> parentFrameName = "vehicleMillimetreDatum";
L763:                 attribute :>> childFrameName = "rearLeftWheelFrame";
L764:                 attribute :>> translationUnit = "mm";
L765:                 attribute :>> rotationUnit = "rad";
L766:                 attribute :>> translationX = rearAxleX;
L767:                 attribute :>> translationY = leftWheelY;
L768:                 attribute :>> translationZ = wheelCenterZ;
L769:                 attribute :>> rotationAxisX = 1.0;
L770:                 attribute :>> rotationAxisY = 0.0;
L771:                 attribute :>> rotationAxisZ = 0.0;
L772:                 attribute :>> rotationAngle = wheelXAxisRotation;
L773:             }
L774:         }
L775: 
L776:         part rearRightWheel : Wheel {
L777:             part :>> wheelToVehicleDatum {
L778:                 attribute :>> parentFrameName = "vehicleMillimetreDatum";
L779:                 attribute :>> childFrameName = "rearRightWheelFrame";
L780:                 attribute :>> translationUnit = "mm";
L781:                 attribute :>> rotationUnit = "rad";
L782:                 attribute :>> translationX = rearAxleX;
L783:                 attribute :>> translationY = rightWheelY;
L784:                 attribute :>> translationZ = wheelCenterZ;
L785:                 attribute :>> rotationAxisX = 1.0;
L786:                 attribute :>> rotationAxisY = 0.0;
L787:                 attribute :>> rotationAxisZ = 0.0;
L788:                 attribute :>> rotationAngle = wheelXAxisRotation;
L789:             }
L790:         }
L791: 
L792:         assert constraint datumUnitIsMillimetre {
L793:             vehicleMillimetreDatum.linearUnit == "mm"
L794:         }
L795:         assert constraint datumOriginIsChassisBottomCenter {
L796:             vehicleMillimetreDatum.originReference == "chassis bottom center"
L797:         }
L798:         assert constraint datumOriginXIsZero {
L799:             vehicleMillimetreDatum.originX == zeroLength
L800:         }
L801:         assert constraint datumOriginYIsZero {
L802:             vehicleMillimetreDatum.originY == zeroLength
L803:         }
L804:         assert constraint datumOriginZIsZero {
L805:             vehicleMillimetreDatum.originZ == zeroLength
L806:         }
L807:         assert constraint datumXIsForward {
L808:             vehicleMillimetreDatum.xDirectionMeaning == "+X forward"
L809:         }
L810:         assert constraint datumYIsLateral {
L811:             vehicleMillimetreDatum.yDirectionMeaning == "+Y lateral"
L812:         }
L813:         assert constraint datumZIsUpward {
L814:             vehicleMillimetreDatum.zDirectionMeaning == "+Z upward"
L815:         }
L816:         assert constraint frontAxleXIs1670mm {
L817:             frontAxleX == 1670.0 [SI::mm]
L818:         }
L819:         assert constraint rearAxleXIsMinus1820mm {
L820:             rearAxleX == -1820.0 [SI::mm]
L821:         }
L822:         assert constraint leftWheelYIs720mm {
L823:             leftWheelY == 720.0 [SI::mm]
L824:         }
L825:         assert constraint rightWheelYIsMinus720mm {
L826:             rightWheelY == -720.0 [SI::mm]
L827:         }
L828:         assert constraint wheelTrackIsSymmetric {
L829:             leftWheelY + rightWheelY == zeroLength
L830:         }
L831:         assert constraint wheelCenterZIs80mm {
L832:             wheelCenterZ == 80.0 [SI::mm]
L833:         }
L834:         assert constraint frontLeftWheelX {
L835:             frontLeftWheel.wheelToVehicleDatum.translationX == frontAxleX
L836:         }
L837:         assert constraint frontLeftWheelY {
L838:             frontLeftWheel.wheelToVehicleDatum.translationY == leftWheelY
L839:         }
L840:         assert constraint frontLeftWheelZ {
L841:             frontLeftWheel.wheelToVehicleDatum.translationZ == wheelCenterZ
L842:         }
L843:         assert constraint frontLeftWheelRotationAngle {
L844:             frontLeftWheel.wheelToVehicleDatum.rotationAngle == wheelXAxisRotation
L845:         }
L846:         assert constraint frontLeftWheelRotationAxisX {
L847:             frontLeftWheel.wheelToVehicleDatum.rotationAxisX == 1.0
L848:         }
L849:         assert constraint frontLeftWheelRotationAxisY {
L850:             frontLeftWheel.wheelToVehicleDatum.rotationAxisY == 0.0
L851:         }
L852:         assert constraint frontLeftWheelRotationAxisZ {
L853:             frontLeftWheel.wheelToVehicleDatum.rotationAxisZ == 0.0
L854:         }
L855:         assert constraint frontRightWheelX {
L856:             frontRightWheel.wheelToVehicleDatum.translationX == frontAxleX
L857:         }
L858:         assert constraint frontRightWheelY {
L859:             frontRightWheel.wheelToVehicleDatum.translationY == rightWheelY
L860:         }
L861:         assert constraint frontRightWheelZ {
L862:             frontRightWheel.wheelToVehicleDatum.translationZ == wheelCenterZ
L863:         }
L864:         assert constraint frontRightWheelRotationAngle {
L865:             frontRightWheel.wheelToVehicleDatum.rotationAngle == wheelXAxisRotation
L866:         }
L867:         assert constraint frontRightWheelRotationAxisX {
L868:             frontRightWheel.wheelToVehicleDatum.rotationAxisX == 1.0
L869:         }
L870:         assert constraint frontRightWheelRotationAxisY {
L871:             frontRightWheel.wheelToVehicleDatum.rotationAxisY == 0.0
L872:         }
L873:         assert constraint frontRightWheelRotationAxisZ {
L874:             frontRightWheel.wheelToVehicleDatum.rotationAxisZ == 0.0
L875:         }
L876:         assert constraint rearLeftWheelX {
L877:             rearLeftWheel.wheelToVehicleDatum.translationX == rearAxleX
L878:         }
L879:         assert constraint rearLeftWheelY {
L880:             rearLeftWheel.wheelToVehicleDatum.translationY == leftWheelY
L881:         }
L882:         assert constraint rearLeftWheelZ {
L883:             rearLeftWheel.wheelToVehicleDatum.translationZ == wheelCenterZ
L884:         }
L885:         assert constraint rearLeftWheelRotationAngle {
L886:             rearLeftWheel.wheelToVehicleDatum.rotationAngle == wheelXAxisRotation
L887:         }
L888:         assert constraint rearLeftWheelRotationAxisX {
L889:             rearLeftWheel.wheelToVehicleDatum.rotationAxisX == 1.0
L890:         }
L891:         assert constraint rearLeftWheelRotationAxisY {
L892:             rearLeftWheel.wheelToVehicleDatum.rotationAxisY == 0.0
L893:         }
L894:         assert constraint rearLeftWheelRotationAxisZ {
L895:             rearLeftWheel.wheelToVehicleDatum.rotationAxisZ == 0.0
L896:         }
L897:         assert constraint rearRightWheelX {
L898:             rearRightWheel.wheelToVehicleDatum.translationX == rearAxleX
L899:         }
L900:         assert constraint rearRightWheelY {
L901:             rearRightWheel.wheelToVehicleDatum.translationY == rightWheelY
L902:         }
L903:         assert constraint rearRightWheelZ {
L904:             rearRightWheel.wheelToVehicleDatum.translationZ == wheelCenterZ
L905:         }
L906:         assert constraint rearRightWheelRotationAngle {
L907:             rearRightWheel.wheelToVehicleDatum.rotationAngle == wheelXAxisRotation
L908:         }
L909:         assert constraint rearRightWheelRotationAxisX {
L910:             rearRightWheel.wheelToVehicleDatum.rotationAxisX == 1.0
L911:         }
L912:         assert constraint rearRightWheelRotationAxisY {
L913:             rearRightWheel.wheelToVehicleDatum.rotationAxisY == 0.0
L914:         }
L915:         assert constraint rearRightWheelRotationAxisZ {
L916:             rearRightWheel.wheelToVehicleDatum.rotationAxisZ == 0.0
L917:         }
L918:         assert constraint frontLeftWheelUsesMillimetreDatum {
L919:             frontLeftWheel.wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L920:         }
L921:         assert constraint frontRightWheelUsesMillimetreDatum {
L922:             frontRightWheel.wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L923:         }
L924:         assert constraint rearLeftWheelUsesMillimetreDatum {
L925:             rearLeftWheel.wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L926:         }
L927:         assert constraint rearRightWheelUsesMillimetreDatum {
L928:             rearRightWheel.wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L929:         }
L930:         assert constraint fourWheelsAreMounted {
L931:             frontLeftWheel.wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L932:         }
L933:         assert constraint fourWheelsUseMillimetreDatum {
L934:             rearRightWheel.wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L935:         }
L936:     }
L937: 
L938:     part vehicle : Vehicle;
L939: }
```

## Model B

```sysml
L001: package VehicleGeometricAssembly {
L002:     attribute oneDegree : ScalarValues::Real = 0.017453292519943295;
L003:     attribute angleUnit : ScalarValues::String = "rad";
L004:     attribute zeroLength : ISQ::LengthValue = 0.0 [SI::mm];
L005:     attribute zeroAngle : ScalarValues::Real = 0.0 * oneDegree;
L006:     attribute oneInchAsLength : ISQ::LengthValue = 25.4 [SI::mm];
L007: 
L008:     attribute frontAxleX : ISQ::LengthValue = 1670.0 [SI::mm];
L009:     attribute rearAxleX : ISQ::LengthValue = -1820.0 [SI::mm];
L010:     attribute leftWheelY : ISQ::LengthValue = 720.0 [SI::mm];
L011:     attribute rightWheelY : ISQ::LengthValue = -720.0 [SI::mm];
L012:     attribute wheelCenterZ : ISQ::LengthValue = 80.0 [SI::mm];
L013:     attribute wheelXAxisRotation : ScalarValues::Real = 90.0 * oneDegree;
L014: 
L015:     attribute cos72 : ScalarValues::Real = 0.30901699437494745;
L016:     attribute sin72 : ScalarValues::Real = 0.9510565162951535;
L017:     attribute unitCircleX0 : ScalarValues::Real = 1.0;
L018:     attribute unitCircleY0 : ScalarValues::Real = 0.0;
L019:     attribute unitCircleX72 : ScalarValues::Real = 0.30901699437494745;
L020:     attribute unitCircleY72 : ScalarValues::Real = 0.9510565162951535;
L021:     attribute unitCircleX144 : ScalarValues::Real = -0.8090169943749473;
L022:     attribute unitCircleY144 : ScalarValues::Real = 0.5877852522924732;
L023:     attribute unitCircleX216 : ScalarValues::Real = -0.8090169943749475;
L024:     attribute unitCircleY216 : ScalarValues::Real = -0.5877852522924730;
L025:     attribute unitCircleX288 : ScalarValues::Real = 0.3090169943749473;
L026:     attribute unitCircleY288 : ScalarValues::Real = -0.9510565162951536;
L027: 
L028:     part def CoordinateFrame {
L029:         attribute frameName : ScalarValues::String;
L030:         attribute originReference : ScalarValues::String;
L031:         attribute linearUnit : ScalarValues::String;
L032:         attribute originX : ISQ::LengthValue;
L033:         attribute originY : ISQ::LengthValue;
L034:         attribute originZ : ISQ::LengthValue;
L035: 
L036:         attribute xDirectionMeaning : ScalarValues::String;
L037:         attribute yDirectionMeaning : ScalarValues::String;
L038:         attribute zDirectionMeaning : ScalarValues::String;
L039: 
L040:         attribute xAxisX : ScalarValues::Real;
L041:         attribute xAxisY : ScalarValues::Real;
L042:         attribute xAxisZ : ScalarValues::Real;
L043:         attribute yAxisX : ScalarValues::Real;
L044:         attribute yAxisY : ScalarValues::Real;
L045:         attribute yAxisZ : ScalarValues::Real;
L046:         attribute zAxisX : ScalarValues::Real;
L047:         attribute zAxisY : ScalarValues::Real;
L048:         attribute zAxisZ : ScalarValues::Real;
L049: 
L050:         constraint xAxisUnit {
L051:             xAxisX * xAxisX + xAxisY * xAxisY + xAxisZ * xAxisZ == 1.0
L052:         }
L053:         constraint yAxisUnit {
L054:             yAxisX * yAxisX + yAxisY * yAxisY + yAxisZ * yAxisZ == 1.0
L055:         }
L056:         constraint zAxisUnit {
L057:             zAxisX * zAxisX + zAxisY * zAxisY + zAxisZ * zAxisZ == 1.0
L058:         }
L059:         constraint xYOrthogonal {
L060:             xAxisX * yAxisX + xAxisY * yAxisY + xAxisZ * yAxisZ == 0.0
L061:         }
L062:         constraint xZOrthogonal {
L063:             xAxisX * zAxisX + xAxisY * zAxisY + xAxisZ * zAxisZ == 0.0
L064:         }
L065:         constraint yZOrthogonal {
L066:             yAxisX * zAxisX + yAxisY * zAxisY + yAxisZ * zAxisZ == 0.0
L067:         }
L068:         constraint rightHandedCrossX {
L069:             xAxisY * yAxisZ - xAxisZ * yAxisY == zAxisX
L070:         }
L071:         constraint rightHandedCrossY {
L072:             xAxisZ * yAxisX - xAxisX * yAxisZ == zAxisY
L073:         }
L074:         constraint rightHandedCrossZ {
L075:             xAxisX * yAxisY - xAxisY * yAxisX == zAxisZ
L076:         }
L077:     }
L078: 
L079:     part def FrameTransform {
L080:         attribute parentFrameName : ScalarValues::String;
L081:         attribute childFrameName : ScalarValues::String;
L082:         attribute translationUnit : ScalarValues::String;
L083:         attribute rotationUnit : ScalarValues::String;
L084: 
L085:         attribute translationX : ISQ::LengthValue;
L086:         attribute translationY : ISQ::LengthValue;
L087:         attribute translationZ : ISQ::LengthValue;
L088: 
L089:         attribute rotationAxisX : ScalarValues::Real;
L090:         attribute rotationAxisY : ScalarValues::Real;
L091:         attribute rotationAxisZ : ScalarValues::Real;
L092:         attribute rotationAngle : ScalarValues::Real;
L093: 
L094:         constraint rotationAxisUnit {
L095:             rotationAxisX * rotationAxisX + rotationAxisY * rotationAxisY + rotationAxisZ * rotationAxisZ == 1.0
L096:         }
L097:     }
L098: 
L099:     part def BoxGeometry {
L100:         attribute localOriginConvention : ScalarValues::String = "minimum corner; extents along local +X, +Y, +Z";
L101:         attribute length : ISQ::LengthValue;
L102:         attribute width : ISQ::LengthValue;
L103:         attribute height : ISQ::LengthValue;
L104: 
L105:         attribute minX : ISQ::LengthValue = 0.0 [SI::mm];
L106:         attribute minY : ISQ::LengthValue = 0.0 [SI::mm];
L107:         attribute minZ : ISQ::LengthValue = 0.0 [SI::mm];
L108:         attribute maxX : ISQ::LengthValue = minX + length;
L109:         attribute maxY : ISQ::LengthValue = minY + width;
L110:         attribute maxZ : ISQ::LengthValue = minZ + height;
L111: 
L112:         constraint maxXFromLength {
L113:             maxX == minX + length
L114:         }
L115:         constraint maxYFromWidth {
L116:             maxY == minY + width
L117:         }
L118:         constraint maxZFromHeight {
L119:             maxZ == minZ + height
L120:         }
L121:     }
L122: 
L123:     part def CylinderGeometry {
L124:         attribute localAxisConvention : ScalarValues::String = "local +Z is the cylinder axial direction";
L125:         attribute radius : ISQ::LengthValue;
L126:         attribute height : ISQ::LengthValue;
L127:         attribute width : ISQ::LengthValue;
L128: 
L129:         attribute axisX : ScalarValues::Real;
L130:         attribute axisY : ScalarValues::Real;
L131:         attribute axisZ : ScalarValues::Real;
L132:         attribute minAxial : ISQ::LengthValue = -height / 2.0;
L133:         attribute maxAxial : ISQ::LengthValue = height / 2.0;
L134: 
L135:         constraint widthIsAxialHeight {
L136:             width == height
L137:         }
L138:         constraint minAxialFromHeight {
L139:             minAxial == -height / 2.0
L140:         }
L141:         constraint maxAxialFromHeight {
L142:             maxAxial == height / 2.0
L143:         }
L144:         constraint axisUnit {
L145:             axisX * axisX + axisY * axisY + axisZ * axisZ == 1.0
L146:         }
L147:     }
L148: 
L149:     part def Chassis {
L150:         attribute chassisLength : ISQ::LengthValue = 4800.0 [SI::mm];
L151:         attribute chassisWidth : ISQ::LengthValue = 1840.0 [SI::mm];
L152:         attribute chassisHeight : ISQ::LengthValue = 1350.0 [SI::mm];
L153:         attribute halfLength : ISQ::LengthValue = chassisLength / 2.0;
L154:         attribute halfWidth : ISQ::LengthValue = chassisWidth / 2.0;
L155: 
L156:         part geometry : BoxGeometry {
L157:             attribute :>> length = chassisLength;
L158:             attribute :>> width = chassisWidth;
L159:             attribute :>> height = chassisHeight;
L160:         }
L161: 
L162:         part chassisToVehicleDatum : FrameTransform {
L163:             attribute :>> parentFrameName = "vehicleMillimetreDatum";
L164:             attribute :>> childFrameName = "chassisFrame";
L165:             attribute :>> translationUnit = "mm";
L166:             attribute :>> rotationUnit = "rad";
L167:             attribute :>> translationX = -halfLength;
L168:             attribute :>> translationY = -halfWidth;
L169:             attribute :>> translationZ = zeroLength;
L170:             attribute :>> rotationAxisX = 1.0;
L171:             attribute :>> rotationAxisY = 0.0;
L172:             attribute :>> rotationAxisZ = 0.0;
L173:             attribute :>> rotationAngle = zeroAngle;
L174:         }
L175: 
L176:         part chassisFrame : CoordinateFrame {
L177:             attribute :>> frameName = "chassisFrame";
L178:             attribute :>> originReference = "minimum corner after centering translation";
L179:             attribute :>> linearUnit = "mm";
L180:             attribute :>> originX = chassisToVehicleDatum.translationX;
L181:             attribute :>> originY = chassisToVehicleDatum.translationY;
L182:             attribute :>> originZ = chassisToVehicleDatum.translationZ;
L183:             attribute :>> xDirectionMeaning = "+X forward";
L184:             attribute :>> yDirectionMeaning = "+Y lateral";
L185:             attribute :>> zDirectionMeaning = "+Z upward";
L186:             attribute :>> xAxisX = 1.0;
L187:             attribute :>> xAxisY = 0.0;
L188:             attribute :>> xAxisZ = 0.0;
L189:             attribute :>> yAxisX = 0.0;
L190:             attribute :>> yAxisY = 1.0;
L191:             attribute :>> yAxisZ = 0.0;
L192:             attribute :>> zAxisX = 0.0;
L193:             attribute :>> zAxisY = 0.0;
L194:             attribute :>> zAxisZ = 1.0;
L195:         }
L196: 
L197:         constraint chassisLengthIs4800mm {
L198:             chassisLength == 4800.0 [SI::mm]
L199:         }
L200:         constraint chassisWidthIs1840mm {
L201:             chassisWidth == 1840.0 [SI::mm]
L202:         }
L203:         constraint chassisHeightIs1350mm {
L204:             chassisHeight == 1350.0 [SI::mm]
L205:         }
L206:         constraint chassisBoxLength {
L207:             geometry.length == chassisLength
L208:         }
L209:         constraint chassisBoxWidth {
L210:             geometry.width == chassisWidth
L211:         }
L212:         constraint chassisBoxHeight {
L213:             geometry.height == chassisHeight
L214:         }
L215:         constraint chassisHalfLengthFromLength {
L216:             halfLength == chassisLength / 2.0
L217:         }
L218:         constraint chassisHalfWidthFromWidth {
L219:             halfWidth == chassisWidth / 2.0
L220:         }
L221:         constraint chassisHalfLengthIs2400mm {
L222:             halfLength == 2400.0 [SI::mm]
L223:         }
L224:         constraint chassisHalfWidthIs920mm {
L225:             halfWidth == 920.0 [SI::mm]
L226:         }
L227:         constraint chassisCenteringXTranslation {
L228:             chassisToVehicleDatum.translationX == -halfLength
L229:         }
L230:         constraint chassisCenteringYTranslation {
L231:             chassisToVehicleDatum.translationY == -halfWidth
L232:         }
L233:         constraint chassisBottomAtDatumPlane {
L234:             chassisToVehicleDatum.translationZ == zeroLength
L235:         }
L236:         constraint chassisBottomCenterXAtDatum {
L237:             chassisToVehicleDatum.translationX + halfLength == zeroLength
L238:         }
L239:         constraint chassisBottomCenterYAtDatum {
L240:             chassisToVehicleDatum.translationY + halfWidth == zeroLength
L241:         }
L242:         constraint chassisFrameOriginXFollowsTransform {
L243:             chassisFrame.originX == chassisToVehicleDatum.translationX
L244:         }
L245:         constraint chassisFrameOriginYFollowsTransform {
L246:             chassisFrame.originY == chassisToVehicleDatum.translationY
L247:         }
L248:         constraint chassisFrameOriginZFollowsTransform {
L249:             chassisFrame.originZ == chassisToVehicleDatum.translationZ
L250:         }
L251:         constraint chassisTransformParent {
L252:             chassisToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L253:         }
L254:         constraint chassisTransformChild {
L255:             chassisToVehicleDatum.childFrameName == "chassisFrame"
L256:         }
L257:         constraint chassisTransformRotationAxisX {
L258:             chassisToVehicleDatum.rotationAxisX == 1.0
L259:         }
L260:         constraint chassisTransformRotationAxisY {
L261:             chassisToVehicleDatum.rotationAxisY == 0.0
L262:         }
L263:         constraint chassisTransformRotationAxisZ {
L264:             chassisToVehicleDatum.rotationAxisZ == 0.0
L265:         }
L266:         constraint chassisTransformRotationAngle {
L267:             chassisToVehicleDatum.rotationAngle == zeroAngle
L268:         }
L269:         constraint chassisFrameName {
L270:             chassisFrame.frameName == "chassisFrame"
L271:         }
L272:         constraint chassisFrameOriginReference {
L273:             chassisFrame.originReference == "minimum corner after centering translation"
L274:         }
L275:         constraint chassisFrameLinearUnit {
L276:             chassisFrame.linearUnit == "mm"
L277:         }
L278:         constraint chassisFrameXDirection {
L279:             chassisFrame.xDirectionMeaning == "+X forward"
L280:         }
L281:         constraint chassisFrameZDirection {
L282:             chassisFrame.zDirectionMeaning == "+Z upward"
L283:         }
L284:     }
L285: 
L286:     part def LugBolt {
L287:         attribute lugRadius : ISQ::LengthValue = 14.0 [SI::mm];
L288:         attribute lugHeight : ISQ::LengthValue = 40.0 [SI::mm];
L289: 
L290:         attribute slotIndex : ScalarValues::Integer;
L291:         attribute angleStep : ScalarValues::Real;
L292:         attribute fullTurn : ScalarValues::Real;
L293:         attribute slotAngle : ScalarValues::Real;
L294:         attribute placementRadius : ISQ::LengthValue;
L295:         attribute axialOffset : ISQ::LengthValue;
L296:         attribute unitCircleX : ScalarValues::Real;
L297:         attribute unitCircleY : ScalarValues::Real;
L298:         attribute positionX : ISQ::LengthValue;
L299:         attribute positionY : ISQ::LengthValue;
L300: 
L301:         part geometry : CylinderGeometry {
L302:             attribute :>> radius = lugRadius;
L303:             attribute :>> height = lugHeight;
L304:             attribute :>> width = lugHeight;
L305:             attribute :>> axisX = 0.0;
L306:             attribute :>> axisY = 0.0;
L307:             attribute :>> axisZ = 1.0;
L308:         }
L309: 
L310:         part lugBoltFrame : CoordinateFrame {
L311:             attribute :>> frameName = "lugBoltFrame";
L312:             attribute :>> originReference = "bolt center at wheel local pattern site";
L313:             attribute :>> linearUnit = "mm";
L314:             attribute :>> originX = positionX;
L315:             attribute :>> originY = positionY;
L316:             attribute :>> originZ = axialOffset;
L317:             attribute :>> xDirectionMeaning = "+X";
L318:             attribute :>> yDirectionMeaning = "+Y";
L319:             attribute :>> zDirectionMeaning = "+Z";
L320:             attribute :>> xAxisX = 1.0;
L321:             attribute :>> xAxisY = 0.0;
L322:             attribute :>> xAxisZ = 0.0;
L323:             attribute :>> yAxisX = 0.0;
L324:             attribute :>> yAxisY = 1.0;
L325:             attribute :>> yAxisZ = 0.0;
L326:             attribute :>> zAxisX = 0.0;
L327:             attribute :>> zAxisY = 0.0;
L328:             attribute :>> zAxisZ = 1.0;
L329:         }
L330: 
L331:         part lugBoltToWheelFrame : FrameTransform {
L332:             attribute :>> parentFrameName = "wheelFrame";
L333:             attribute :>> childFrameName = "lugBoltFrame";
L334:             attribute :>> translationUnit = "mm";
L335:             attribute :>> rotationUnit = "rad";
L336:             attribute :>> translationX = positionX;
L337:             attribute :>> translationY = positionY;
L338:             attribute :>> translationZ = axialOffset;
L339:             attribute :>> rotationAxisX = 1.0;
L340:             attribute :>> rotationAxisY = 0.0;
L341:             attribute :>> rotationAxisZ = 0.0;
L342:             attribute :>> rotationAngle = zeroAngle;
L343:         }
L344: 
L345:         constraint lugBoltRadiusIs14mm {
L346:             geometry.radius == 14.0 [SI::mm]
L347:         }
L348:         constraint lugBoltHeightIs40mm {
L349:             geometry.height == 40.0 [SI::mm]
L350:         }
L351:         constraint lugBoltWidthIs40mm {
L352:             geometry.width == 40.0 [SI::mm]
L353:         }
L354:         constraint lugBoltSlotIndexMinimum {
L355:             slotIndex >= 1
L356:         }
L357:         constraint lugBoltSlotIndexMaximum {
L358:             slotIndex <= 5
L359:         }
L360:         constraint lugBoltAngleStepIs72degrees {
L361:             angleStep == 72.0 * oneDegree
L362:         }
L363:         constraint lugBoltFullTurnIs360degrees {
L364:             fullTurn == 360.0 * oneDegree
L365:         }
L366:         constraint lugBoltFullTurnIsFiveSteps {
L367:             fullTurn == 5.0 * angleStep
L368:         }
L369:         constraint lugBoltSlotAngleFromIndex {
L370:             slotAngle == (slotIndex - 1) * angleStep
L371:         }
L372:         constraint lugBoltSlotAngleMinimum {
L373:             slotAngle >= zeroAngle
L374:         }
L375:         constraint lugBoltSlotAngleMaximum {
L376:             slotAngle < fullTurn
L377:         }
L378:         constraint lugBoltPlacementRadiusIs60mm {
L379:             placementRadius == 60.0 [SI::mm]
L380:         }
L381:         constraint lugBoltAxialOffsetIsMinus8mm {
L382:             axialOffset == -8.0 [SI::mm]
L383:         }
L384:         constraint lugBoltUnitCircleNorm {
L385:             unitCircleX * unitCircleX + unitCircleY * unitCircleY == 1.0
L386:         }
L387:         constraint lugBoltPositionXFromRadius {
L388:             positionX == placementRadius * unitCircleX
L389:         }
L390:         constraint lugBoltPositionYFromRadius {
L391:             positionY == placementRadius * unitCircleY
L392:         }
L393:         constraint lugBoltPlacementCircle {
L394:             positionX * positionX + positionY * positionY == placementRadius * placementRadius
L395:         }
L396:         constraint lugBoltFrameOriginX {
L397:             lugBoltFrame.originX == positionX
L398:         }
L399:         constraint lugBoltFrameOriginY {
L400:             lugBoltFrame.originY == positionY
L401:         }
L402:         constraint lugBoltFrameOriginZ {
L403:             lugBoltFrame.originZ == axialOffset
L404:         }
L405:         constraint lugBoltTransformX {
L406:             lugBoltToWheelFrame.translationX == positionX
L407:         }
L408:         constraint lugBoltTransformY {
L409:             lugBoltToWheelFrame.translationY == positionY
L410:         }
L411:         constraint lugBoltTransformZ {
L412:             lugBoltToWheelFrame.translationZ == axialOffset
L413:         }
L414:         constraint lugBoltTransformParent {
L415:             lugBoltToWheelFrame.parentFrameName == "wheelFrame"
L416:         }
L417:         constraint lugBoltTransformChild {
L418:             lugBoltToWheelFrame.childFrameName == "lugBoltFrame"
L419:         }
L420:         constraint lugBoltTransformRotationAxisX {
L421:             lugBoltToWheelFrame.rotationAxisX == 1.0
L422:         }
L423:         constraint lugBoltTransformRotationAxisY {
L424:             lugBoltToWheelFrame.rotationAxisY == 0.0
L425:         }
L426:         constraint lugBoltTransformRotationAxisZ {
L427:             lugBoltToWheelFrame.rotationAxisZ == 0.0
L428:         }
L429:         constraint lugBoltTransformRotationAngle {
L430:             lugBoltToWheelFrame.rotationAngle == zeroAngle
L431:         }
L432:     }
L433: 
L434:     part def Wheel {
L435:         attribute rimDiameterInches : ScalarValues::Real = 22.0;
L436:         attribute rimDiameter : ISQ::LengthValue = rimDiameterInches * oneInchAsLength;
L437:         attribute rimRadius : ISQ::LengthValue = rimDiameter / 2.0;
L438:         attribute tireHeight : ISQ::LengthValue = 110.0 [SI::mm];
L439:         attribute wheelRadius : ISQ::LengthValue = rimRadius + tireHeight;
L440:         attribute wheelRadiusComputed : ISQ::LengthValue = 389.4 [SI::mm];
L441:         attribute wheelWidth : ISQ::LengthValue = 220.0 [SI::mm];
L442: 
L443:         attribute boltSlotCount : ScalarValues::Integer = 5;
L444:         attribute minimumLugBolts : ScalarValues::Integer = 1;
L445:         attribute maximumLugBolts : ScalarValues::Integer = 5;
L446:         attribute lugBoltMultiplicity : ScalarValues::String = "1..5";
L447:         attribute boltPatternAngleStep : ScalarValues::Real = 72.0 * oneDegree;
L448:         attribute boltPatternFullTurn : ScalarValues::Real = 360.0 * oneDegree;
L449:         attribute boltPatternRadius : ISQ::LengthValue = 60.0 [SI::mm];
L450:         attribute boltPatternAxialOffset : ISQ::LengthValue = -8.0 [SI::mm];
L451: 
L452:         part wheelGeometry : CylinderGeometry {
L453:             attribute :>> radius = wheelRadius;
L454:             attribute :>> height = wheelWidth;
L455:             attribute :>> width = wheelWidth;
L456:             attribute :>> axisX = 0.0;
L457:             attribute :>> axisY = 0.0;
L458:             attribute :>> axisZ = 1.0;
L459:         }
L460: 
L461:         part wheelToVehicleDatum : FrameTransform;
L462: 
L463:         part wheelFrame : CoordinateFrame {
L464:             attribute :>> frameName = "wheelFrame";
L465:             attribute :>> originReference = "wheel center";
L466:             attribute :>> linearUnit = "mm";
L467:             attribute :>> originX = wheelToVehicleDatum.translationX;
L468:             attribute :>> originY = wheelToVehicleDatum.translationY;
L469:             attribute :>> originZ = wheelToVehicleDatum.translationZ;
L470:             attribute :>> xDirectionMeaning = "wheel local +X";
L471:             attribute :>> yDirectionMeaning = "wheel local +Y after 90-degree +X rotation";
L472:             attribute :>> zDirectionMeaning = "wheel local cylinder axial direction rotated by 90 degrees about +X";
L473:             attribute :>> xAxisX = 1.0;
L474:             attribute :>> xAxisY = 0.0;
L475:             attribute :>> xAxisZ = 0.0;
L476:             attribute :>> yAxisX = 0.0;
L477:             attribute :>> yAxisY = 0.0;
L478:             attribute :>> yAxisZ = 1.0;
L479:             attribute :>> zAxisX = 0.0;
L480:             attribute :>> zAxisY = -1.0;
L481:             attribute :>> zAxisZ = 0.0;
L482:         }
L483: 
L484:         part lugBoltAt0deg[1] : LugBolt {
L485:             attribute :>> slotIndex = 1;
L486:             attribute :>> angleStep = boltPatternAngleStep;
L487:             attribute :>> fullTurn = boltPatternFullTurn;
L488:             attribute :>> slotAngle = 0.0 * oneDegree;
L489:             attribute :>> placementRadius = boltPatternRadius;
L490:             attribute :>> axialOffset = boltPatternAxialOffset;
L491:             attribute :>> unitCircleX = unitCircleX0;
L492:             attribute :>> unitCircleY = unitCircleY0;
L493:             attribute :>> positionX = boltPatternRadius * unitCircleX0;
L494:             attribute :>> positionY = boltPatternRadius * unitCircleY0;
L495:         }
L496: 
L497:         part lugBoltAt72deg[0..1] : LugBolt {
L498:             attribute :>> slotIndex = 2;
L499:             attribute :>> angleStep = boltPatternAngleStep;
L500:             attribute :>> fullTurn = boltPatternFullTurn;
L501:             attribute :>> slotAngle = boltPatternAngleStep;
L502:             attribute :>> placementRadius = boltPatternRadius;
L503:             attribute :>> axialOffset = boltPatternAxialOffset;
L504:             attribute :>> unitCircleX = unitCircleX72;
L505:             attribute :>> unitCircleY = unitCircleY72;
L506:             attribute :>> positionX = boltPatternRadius * unitCircleX72;
L507:             attribute :>> positionY = boltPatternRadius * unitCircleY72;
L508:         }
L509: 
L510:         part lugBoltAt144deg[0..1] : LugBolt {
L511:             attribute :>> slotIndex = 3;
L512:             attribute :>> angleStep = boltPatternAngleStep;
L513:             attribute :>> fullTurn = boltPatternFullTurn;
L514:             attribute :>> slotAngle = 2.0 * boltPatternAngleStep;
L515:             attribute :>> placementRadius = boltPatternRadius;
L516:             attribute :>> axialOffset = boltPatternAxialOffset;
L517:             attribute :>> unitCircleX = unitCircleX144;
L518:             attribute :>> unitCircleY = unitCircleY144;
L519:             attribute :>> positionX = boltPatternRadius * unitCircleX144;
L520:             attribute :>> positionY = boltPatternRadius * unitCircleY144;
L521:         }
L522: 
L523:         part lugBoltAt216deg[0..1] : LugBolt {
L524:             attribute :>> slotIndex = 4;
L525:             attribute :>> angleStep = boltPatternAngleStep;
L526:             attribute :>> fullTurn = boltPatternFullTurn;
L527:             attribute :>> slotAngle = 3.0 * boltPatternAngleStep;
L528:             attribute :>> placementRadius = boltPatternRadius;
L529:             attribute :>> axialOffset = boltPatternAxialOffset;
L530:             attribute :>> unitCircleX = unitCircleX216;
L531:             attribute :>> unitCircleY = unitCircleY216;
L532:             attribute :>> positionX = boltPatternRadius * unitCircleX216;
L533:             attribute :>> positionY = boltPatternRadius * unitCircleY216;
L534:         }
L535: 
L536:         part lugBoltAt288deg[0..1] : LugBolt {
L537:             attribute :>> slotIndex = 5;
L538:             attribute :>> angleStep = boltPatternAngleStep;
L539:             attribute :>> fullTurn = boltPatternFullTurn;
L540:             attribute :>> slotAngle = 4.0 * boltPatternAngleStep;
L541:             attribute :>> placementRadius = boltPatternRadius;
L542:             attribute :>> axialOffset = boltPatternAxialOffset;
L543:             attribute :>> unitCircleX = unitCircleX288;
L544:             attribute :>> unitCircleY = unitCircleY288;
L545:             attribute :>> positionX = boltPatternRadius * unitCircleX288;
L546:             attribute :>> positionY = boltPatternRadius * unitCircleY288;
L547:         }
L548: 
L549:         constraint wheelRimDiameterIs22Inches {
L550:             rimDiameter == 22.0 * oneInchAsLength
L551:         }
L552:         constraint wheelRimRadiusFromDiameter {
L553:             rimRadius == rimDiameter / 2.0
L554:         }
L555:         constraint wheelTireHeightIs110mm {
L556:             tireHeight == 110.0 [SI::mm]
L557:         }
L558:         constraint wheelRadiusFromRimAndTire {
L559:             wheelRadius == rimDiameter / 2.0 + tireHeight
L560:         }
L561:         constraint wheelRadiusComputedIs389Point4mm {
L562:             wheelRadius == 389.4 [SI::mm]
L563:         }
L564:         constraint wheelRadiusComputedAttributeIs389Point4mm {
L565:             wheelRadiusComputed == wheelRadius
L566:         }
L567:         constraint wheelWidthIs220mm {
L568:             wheelWidth == 220.0 [SI::mm]
L569:         }
L570:         constraint wheelGeometryRadius {
L571:             wheelGeometry.radius == wheelRadius
L572:         }
L573:         constraint wheelGeometryHeight {
L574:             wheelGeometry.height == wheelWidth
L575:         }
L576:         constraint wheelGeometryWidth {
L577:             wheelGeometry.width == wheelWidth
L578:         }
L579:         constraint wheelGeometryLocalAxialDirection {
L580:             wheelGeometry.axisZ == 1.0
L581:         }
L582:         constraint wheelFrameOriginXFromTransform {
L583:             wheelFrame.originX == wheelToVehicleDatum.translationX
L584:         }
L585:         constraint wheelFrameOriginYFromTransform {
L586:             wheelFrame.originY == wheelToVehicleDatum.translationY
L587:         }
L588:         constraint wheelFrameOriginZFromTransform {
L589:             wheelFrame.originZ == wheelToVehicleDatum.translationZ
L590:         }
L591:         constraint wheelRotationAngleIs90degrees {
L592:             wheelXAxisRotation == 90.0 * oneDegree
L593:         }
L594:         constraint wheelRotationAngleIsQuarterTurn {
L595:             wheelXAxisRotation == 1.5707963267948966
L596:         }
L597:         constraint wheelRotationTransformAngle {
L598:             wheelToVehicleDatum.rotationAngle == wheelXAxisRotation
L599:         }
L600:         constraint wheelRotationAxisX {
L601:             wheelToVehicleDatum.rotationAxisX == 1.0
L602:         }
L603:         constraint wheelRotationAxisY {
L604:             wheelToVehicleDatum.rotationAxisY == 0.0
L605:         }
L606:         constraint wheelRotationAxisZ {
L607:             wheelToVehicleDatum.rotationAxisZ == 0.0
L608:         }
L609:         constraint wheelTransformParentName {
L610:             wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L611:         }
L612:         constraint wheelTransformTranslationUnit {
L613:             wheelToVehicleDatum.translationUnit == "mm"
L614:         }
L615:         constraint wheelTransformRotationUnit {
L616:             wheelToVehicleDatum.rotationUnit == "rad"
L617:         }
L618:         constraint wheelFrameRotatedYAxis {
L619:             wheelFrame.yAxisZ == 1.0
L620:         }
L621:         constraint wheelFrameRotatedZAxis {
L622:             wheelFrame.zAxisY == -1.0
L623:         }
L624:         constraint boltSlotCountIsFive {
L625:             boltSlotCount == 5
L626:         }
L627:         constraint minimumLugBoltsIsOne {
L628:             minimumLugBolts == 1
L629:         }
L630:         constraint maximumLugBoltsIsFive {
L631:             maximumLugBolts == 5
L632:         }
L633:         constraint lugBoltMultiplicityIs1To5 {
L634:             lugBoltMultiplicity == "1..5"
L635:         }
L636:         constraint lugBoltMaximumMatchesSlotCount {
L637:             maximumLugBolts == boltSlotCount
L638:         }
L639:         constraint boltPatternAngleStepIs72degrees {
L640:             boltPatternAngleStep == 72.0 * oneDegree
L641:         }
L642:         constraint boltPatternFullTurnIs360degrees {
L643:             boltPatternFullTurn == 360.0 * oneDegree
L644:         }
L645:         constraint boltPatternFullTurnCovers360degrees {
L646:             boltPatternFullTurn == 5.0 * boltPatternAngleStep
L647:         }
L648:         constraint boltPlacementRadiusIs60mm {
L649:             boltPatternRadius == 60.0 [SI::mm]
L650:         }
L651:         constraint boltAxialOffsetIsMinus8mm {
L652:             boltPatternAxialOffset == -8.0 [SI::mm]
L653:         }
L654:         constraint unitCircle0Norm {
L655:             unitCircleX0 * unitCircleX0 + unitCircleY0 * unitCircleY0 == 1.0
L656:         }
L657:         constraint unitCircle72Norm {
L658:             unitCircleX72 * unitCircleX72 + unitCircleY72 * unitCircleY72 == 1.0
L659:         }
L660:         constraint unitCircle144Norm {
L661:             unitCircleX144 * unitCircleX144 + unitCircleY144 * unitCircleY144 == 1.0
L662:         }
L663:         constraint unitCircle216Norm {
L664:             unitCircleX216 * unitCircleX216 + unitCircleY216 * unitCircleY216 == 1.0
L665:         }
L666:         constraint unitCircle288Norm {
L667:             unitCircleX288 * unitCircleX288 + unitCircleY288 * unitCircleY288 == 1.0
L668:         }
L669:         constraint adjacentDot0To72 {
L670:             unitCircleX0 * unitCircleX72 + unitCircleY0 * unitCircleY72 == cos72
L671:         }
L672:         constraint adjacentDot72To144 {
L673:             unitCircleX72 * unitCircleX144 + unitCircleY72 * unitCircleY144 == cos72
L674:         }
L675:         constraint adjacentDot144To216 {
L676:             unitCircleX144 * unitCircleX216 + unitCircleY144 * unitCircleY216 == cos72
L677:         }
L678:         constraint adjacentDot216To288 {
L679:             unitCircleX216 * unitCircleX288 + unitCircleY216 * unitCircleY288 == cos72
L680:         }
L681:         constraint adjacentDot288To0 {
L682:             unitCircleX288 * unitCircleX0 + unitCircleY288 * unitCircleY0 == cos72
L683:         }
L684:         constraint adjacentSine0To72 {
L685:             unitCircleX0 * unitCircleY72 - unitCircleY0 * unitCircleX72 == sin72
L686:         }
L687:         constraint adjacentSine72To144 {
L688:             unitCircleX72 * unitCircleY144 - unitCircleY72 * unitCircleX144 == sin72
L689:         }
L690:         constraint adjacentSine144To216 {
L691:             unitCircleX144 * unitCircleY216 - unitCircleY144 * unitCircleX216 == sin72
L692:         }
L693:         constraint adjacentSine216To288 {
L694:             unitCircleX216 * unitCircleY288 - unitCircleY216 * unitCircleX288 == sin72
L695:         }
L696:         constraint adjacentSine288To0 {
L697:             unitCircleX288 * unitCircleY0 - unitCircleY288 * unitCircleX0 == sin72
L698:         }
L699:     }
L700: 
L701:     part def Vehicle {
L702:         attribute datumUnit : ScalarValues::String = "mm";
L703:         attribute datumOrigin : ScalarValues::String = "chassis bottom center";
L704: 
L705:         part vehicleMillimetreDatum : CoordinateFrame {
L706:             attribute :>> frameName = "vehicleMillimetreDatum";
L707:             attribute :>> originReference = "chassis bottom center";
L708:             attribute :>> linearUnit = "mm";
L709:             attribute :>> originX = zeroLength;
L710:             attribute :>> originY = zeroLength;
L711:             attribute :>> originZ = zeroLength;
L712:             attribute :>> xDirectionMeaning = "+X forward";
L713:             attribute :>> yDirectionMeaning = "+Y lateral";
L714:             attribute :>> zDirectionMeaning = "+Z upward";
L715:             attribute :>> xAxisX = 1.0;
L716:             attribute :>> xAxisY = 0.0;
L717:             attribute :>> xAxisZ = 0.0;
L718:             attribute :>> yAxisX = 0.0;
L719:             attribute :>> yAxisY = 1.0;
L720:             attribute :>> yAxisZ = 0.0;
L721:             attribute :>> zAxisX = 0.0;
L722:             attribute :>> zAxisY = 0.0;
L723:             attribute :>> zAxisZ = 1.0;
L724:         }
L725: 
L726:         part chassis : Chassis;
L727: 
L728:         part frontLeftWheel : Wheel {
L729:             part :>> wheelToVehicleDatum {
L730:                 attribute :>> parentFrameName = "vehicleMillimetreDatum";
L731:                 attribute :>> childFrameName = "frontLeftWheelFrame";
L732:                 attribute :>> translationUnit = "mm";
L733:                 attribute :>> rotationUnit = "rad";
L734:                 attribute :>> translationX = frontAxleX;
L735:                 attribute :>> translationY = leftWheelY;
L736:                 attribute :>> translationZ = wheelCenterZ;
L737:                 attribute :>> rotationAxisX = 1.0;
L738:                 attribute :>> rotationAxisY = 0.0;
L739:                 attribute :>> rotationAxisZ = 0.0;
L740:                 attribute :>> rotationAngle = wheelXAxisRotation;
L741:             }
L742:         }
L743: 
L744:         part frontRightWheel : Wheel {
L745:             part :>> wheelToVehicleDatum {
L746:                 attribute :>> parentFrameName = "vehicleMillimetreDatum";
L747:                 attribute :>> childFrameName = "frontRightWheelFrame";
L748:                 attribute :>> translationUnit = "mm";
L749:                 attribute :>> rotationUnit = "rad";
L750:                 attribute :>> translationX = frontAxleX;
L751:                 attribute :>> translationY = rightWheelY;
L752:                 attribute :>> translationZ = wheelCenterZ;
L753:                 attribute :>> rotationAxisX = 1.0;
L754:                 attribute :>> rotationAxisY = 0.0;
L755:                 attribute :>> rotationAxisZ = 0.0;
L756:                 attribute :>> rotationAngle = wheelXAxisRotation;
L757:             }
L758:         }
L759: 
L760:         part rearLeftWheel : Wheel {
L761:             part :>> wheelToVehicleDatum {
L762:                 attribute :>> parentFrameName = "vehicleMillimetreDatum";
L763:                 attribute :>> childFrameName = "rearLeftWheelFrame";
L764:                 attribute :>> translationUnit = "mm";
L765:                 attribute :>> rotationUnit = "rad";
L766:                 attribute :>> translationX = rearAxleX;
L767:                 attribute :>> translationY = leftWheelY;
L768:                 attribute :>> translationZ = wheelCenterZ;
L769:                 attribute :>> rotationAxisX = 1.0;
L770:                 attribute :>> rotationAxisY = 0.0;
L771:                 attribute :>> rotationAxisZ = 0.0;
L772:                 attribute :>> rotationAngle = wheelXAxisRotation;
L773:             }
L774:         }
L775: 
L776:         part rearRightWheel : Wheel {
L777:             part :>> wheelToVehicleDatum {
L778:                 attribute :>> parentFrameName = "vehicleMillimetreDatum";
L779:                 attribute :>> childFrameName = "rearRightWheelFrame";
L780:                 attribute :>> translationUnit = "mm";
L781:                 attribute :>> rotationUnit = "rad";
L782:                 attribute :>> translationX = rearAxleX;
L783:                 attribute :>> translationY = rightWheelY;
L784:                 attribute :>> translationZ = wheelCenterZ;
L785:                 attribute :>> rotationAxisX = 1.0;
L786:                 attribute :>> rotationAxisY = 0.0;
L787:                 attribute :>> rotationAxisZ = 0.0;
L788:                 attribute :>> rotationAngle = wheelXAxisRotation;
L789:             }
L790:         }
L791: 
L792:         constraint datumUnitIsMillimetre {
L793:             vehicleMillimetreDatum.linearUnit == "mm"
L794:         }
L795:         constraint datumOriginIsChassisBottomCenter {
L796:             vehicleMillimetreDatum.originReference == "chassis bottom center"
L797:         }
L798:         constraint datumOriginXIsZero {
L799:             vehicleMillimetreDatum.originX == zeroLength
L800:         }
L801:         constraint datumOriginYIsZero {
L802:             vehicleMillimetreDatum.originY == zeroLength
L803:         }
L804:         constraint datumOriginZIsZero {
L805:             vehicleMillimetreDatum.originZ == zeroLength
L806:         }
L807:         constraint datumXIsForward {
L808:             vehicleMillimetreDatum.xDirectionMeaning == "+X forward"
L809:         }
L810:         constraint datumYIsLateral {
L811:             vehicleMillimetreDatum.yDirectionMeaning == "+Y lateral"
L812:         }
L813:         constraint datumZIsUpward {
L814:             vehicleMillimetreDatum.zDirectionMeaning == "+Z upward"
L815:         }
L816:         constraint frontAxleXIs1670mm {
L817:             frontAxleX == 1670.0 [SI::mm]
L818:         }
L819:         constraint rearAxleXIsMinus1820mm {
L820:             rearAxleX == -1820.0 [SI::mm]
L821:         }
L822:         constraint leftWheelYIs720mm {
L823:             leftWheelY == 720.0 [SI::mm]
L824:         }
L825:         constraint rightWheelYIsMinus720mm {
L826:             rightWheelY == -720.0 [SI::mm]
L827:         }
L828:         constraint wheelTrackIsSymmetric {
L829:             leftWheelY + rightWheelY == zeroLength
L830:         }
L831:         constraint wheelCenterZIs80mm {
L832:             wheelCenterZ == 80.0 [SI::mm]
L833:         }
L834:         constraint frontLeftWheelX {
L835:             frontLeftWheel.wheelToVehicleDatum.translationX == frontAxleX
L836:         }
L837:         constraint frontLeftWheelY {
L838:             frontLeftWheel.wheelToVehicleDatum.translationY == leftWheelY
L839:         }
L840:         constraint frontLeftWheelZ {
L841:             frontLeftWheel.wheelToVehicleDatum.translationZ == wheelCenterZ
L842:         }
L843:         constraint frontLeftWheelRotationAngle {
L844:             frontLeftWheel.wheelToVehicleDatum.rotationAngle == wheelXAxisRotation
L845:         }
L846:         constraint frontLeftWheelRotationAxisX {
L847:             frontLeftWheel.wheelToVehicleDatum.rotationAxisX == 1.0
L848:         }
L849:         constraint frontLeftWheelRotationAxisY {
L850:             frontLeftWheel.wheelToVehicleDatum.rotationAxisY == 0.0
L851:         }
L852:         constraint frontLeftWheelRotationAxisZ {
L853:             frontLeftWheel.wheelToVehicleDatum.rotationAxisZ == 0.0
L854:         }
L855:         constraint frontRightWheelX {
L856:             frontRightWheel.wheelToVehicleDatum.translationX == frontAxleX
L857:         }
L858:         constraint frontRightWheelY {
L859:             frontRightWheel.wheelToVehicleDatum.translationY == rightWheelY
L860:         }
L861:         constraint frontRightWheelZ {
L862:             frontRightWheel.wheelToVehicleDatum.translationZ == wheelCenterZ
L863:         }
L864:         constraint frontRightWheelRotationAngle {
L865:             frontRightWheel.wheelToVehicleDatum.rotationAngle == wheelXAxisRotation
L866:         }
L867:         constraint frontRightWheelRotationAxisX {
L868:             frontRightWheel.wheelToVehicleDatum.rotationAxisX == 1.0
L869:         }
L870:         constraint frontRightWheelRotationAxisY {
L871:             frontRightWheel.wheelToVehicleDatum.rotationAxisY == 0.0
L872:         }
L873:         constraint frontRightWheelRotationAxisZ {
L874:             frontRightWheel.wheelToVehicleDatum.rotationAxisZ == 0.0
L875:         }
L876:         constraint rearLeftWheelX {
L877:             rearLeftWheel.wheelToVehicleDatum.translationX == rearAxleX
L878:         }
L879:         constraint rearLeftWheelY {
L880:             rearLeftWheel.wheelToVehicleDatum.translationY == leftWheelY
L881:         }
L882:         constraint rearLeftWheelZ {
L883:             rearLeftWheel.wheelToVehicleDatum.translationZ == wheelCenterZ
L884:         }
L885:         constraint rearLeftWheelRotationAngle {
L886:             rearLeftWheel.wheelToVehicleDatum.rotationAngle == wheelXAxisRotation
L887:         }
L888:         constraint rearLeftWheelRotationAxisX {
L889:             rearLeftWheel.wheelToVehicleDatum.rotationAxisX == 1.0
L890:         }
L891:         constraint rearLeftWheelRotationAxisY {
L892:             rearLeftWheel.wheelToVehicleDatum.rotationAxisY == 0.0
L893:         }
L894:         constraint rearLeftWheelRotationAxisZ {
L895:             rearLeftWheel.wheelToVehicleDatum.rotationAxisZ == 0.0
L896:         }
L897:         constraint rearRightWheelX {
L898:             rearRightWheel.wheelToVehicleDatum.translationX == rearAxleX
L899:         }
L900:         constraint rearRightWheelY {
L901:             rearRightWheel.wheelToVehicleDatum.translationY == rightWheelY
L902:         }
L903:         constraint rearRightWheelZ {
L904:             rearRightWheel.wheelToVehicleDatum.translationZ == wheelCenterZ
L905:         }
L906:         constraint rearRightWheelRotationAngle {
L907:             rearRightWheel.wheelToVehicleDatum.rotationAngle == wheelXAxisRotation
L908:         }
L909:         constraint rearRightWheelRotationAxisX {
L910:             rearRightWheel.wheelToVehicleDatum.rotationAxisX == 1.0
L911:         }
L912:         constraint rearRightWheelRotationAxisY {
L913:             rearRightWheel.wheelToVehicleDatum.rotationAxisY == 0.0
L914:         }
L915:         constraint rearRightWheelRotationAxisZ {
L916:             rearRightWheel.wheelToVehicleDatum.rotationAxisZ == 0.0
L917:         }
L918:         constraint frontLeftWheelUsesMillimetreDatum {
L919:             frontLeftWheel.wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L920:         }
L921:         constraint frontRightWheelUsesMillimetreDatum {
L922:             frontRightWheel.wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L923:         }
L924:         constraint rearLeftWheelUsesMillimetreDatum {
L925:             rearLeftWheel.wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L926:         }
L927:         constraint rearRightWheelUsesMillimetreDatum {
L928:             rearRightWheel.wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L929:         }
L930:         constraint fourWheelsAreMounted {
L931:             frontLeftWheel.wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L932:         }
L933:         constraint fourWheelsUseMillimetreDatum {
L934:             rearRightWheel.wheelToVehicleDatum.parentFrameName == "vehicleMillimetreDatum"
L935:         }
L936:     }
L937: 
L938:     part vehicle : Vehicle;
L939: }
```

Compare Model A and Model B against the written specification and return ONLY the JSON report.
