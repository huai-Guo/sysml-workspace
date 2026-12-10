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

This specification defines a lawnmower assembly, its engine subcomponents, physical attributes, force ports, and grass-cutting operation. The lawnmower comprises a 190-mass engine, a 24-diameter 5-mass blade, a blue 50-mass deck, a handle, and four wheels with 5-diameter 2-width 4-mass rims and standard-tread 5-mass tires. Structural connections join engine to deck and blade, deck to handle, and four pins mounting each wheel to the deck. Behaviorally, the cutgrass action performs a three-step sequence: start engine, push mower, and shutoff mower.

The iron engine (minimum operating temperature 0) contains a 1-diameter 3-mass piston, connecting rod, 5-mass crankshaft, 2-mass crankshaft bearing, and 6-mass engine block. Five directional connectors link mating output and input force ports in a closed loop from piston through connecting rod, crankshaft, and bearing to the block and back. The connecting rod offers two length-2 bolt variants: 2.5-mass steel and 2.0-mass aluminum.

## Model A

```sysml
L001: package LawnMowerSpecification {
L002: 
L003:     private import ScalarValues::*;
L004:     private import ISQ::*;
L005:     private import SI::*;
L006: 
L007:     /* ============================================================
L008:      * 1. VALUE VOCABULARY
L009:      * ============================================================ */
L010: 
L011:     enum def Material {
L012:         iron;
L013:         steel;
L014:         aluminum;
L015:     }
L016: 
L017:     enum def Color {
L018:         blue;
L019:     }
L020: 
L021:     enum def TreadPattern {
L022:         standardTread;
L023:     }
L024: 
L025:     /* ============================================================
L026:      * 2. ITEMS (things that flow)
L027:      * ============================================================ */
L028: 
L029:     item def Force {
L030:         attribute magnitude : ISQ::ForceValue;
L031:     }
L032: 
L033:     item def Grass {
L034:         attribute height : ISQ::LengthValue;
L035:     }
L036: 
L037:     item def GrassClippings {
L038:         attribute mass : ISQ::MassValue;
L039:     }
L040: 
L041:     /* ============================================================
L042:      * 3. PORTS
L043:      * ============================================================ */
L044: 
L045:     port def ForceOutputPort {
L046:         out attribute force : ISQ::ForceValue;
L047:         out item transmittedForce : Force;
L048:     }
L049: 
L050:     port def ForceInputPort {
L051:         in attribute force : ISQ::ForceValue;
L052:         in item transmittedForce : Force;
L053:     }
L054: 
L055:     port def MountPort {
L056:         attribute transmittedLoad : ISQ::ForceValue;
L057:     }
L058: 
L059:     /* ============================================================
L060:      * 4. INTERFACES AND STRUCTURAL CONNECTION DEFINITIONS
L061:      * ============================================================ */
L062: 
L063:     interface def ForceTransferInterface {
L064:         doc /* Directional link from a mating output force port to an input force port. */
L065:         end source : ForceOutputPort;
L066:         end target : ForceInputPort;
L067:         flow from source.transmittedForce to target.transmittedForce;
L068:     }
L069: 
L070:     connection def EngineToDeckMount {
L071:         end engineSide : MountPort;
L072:         end deckSide : MountPort;
L073:     }
L074: 
L075:     connection def EngineToBladeMount {
L076:         end engineSide : MountPort;
L077:         end bladeSide : MountPort;
L078:     }
L079: 
L080:     connection def DeckToHandleMount {
L081:         end deckSide : MountPort;
L082:         end handleSide : MountPort;
L083:     }
L084: 
L085:     connection def WheelToPinMount {
L086:         end wheelSide : MountPort;
L087:         end pinSide : MountPort;
L088:     }
L089: 
L090:     connection def PinToDeckMount {
L091:         end pinSide : MountPort;
L092:         end deckSide : MountPort;
L093:     }
L094: 
L095:     /* ============================================================
L096:      * 5. CONSTRAINT DEFINITIONS
L097:      * ============================================================ */
L098: 
L099:     constraint def MassSum {
L100:         in attribute total : ISQ::MassValue;
L101:         in attribute contribution1 : ISQ::MassValue;
L102:         in attribute contribution2 : ISQ::MassValue;
L103:         total == contribution1 + contribution2
L104:     }
L105: 
L106:     constraint def ClosedForceLoop {
L107:         in attribute f1out : ISQ::ForceValue;
L108:         in attribute f2in : ISQ::ForceValue;
L109:         in attribute f2out : ISQ::ForceValue;
L110:         in attribute f3in : ISQ::ForceValue;
L111:         in attribute f3out : ISQ::ForceValue;
L112:         in attribute f4in : ISQ::ForceValue;
L113:         in attribute f4out : ISQ::ForceValue;
L114:         in attribute f5in : ISQ::ForceValue;
L115:         in attribute f5out : ISQ::ForceValue;
L116:         in attribute f1in : ISQ::ForceValue;
L117:         f1out == f2in and
L118:         f2out == f3in and
L119:         f3out == f4in and
L120:         f4out == f5in and
L121:         f5out == f1in
L122:     }
L123: 
L124:     /* ============================================================
L125:      * 6. WHEEL SUBCOMPONENTS
L126:      * ============================================================ */
L127: 
L128:     part def Rim {
L129:         attribute diameter : ISQ::LengthValue = 5 [SI::mm];
L130:         attribute width : ISQ::LengthValue = 2 [SI::mm];
L131:         attribute mass : ISQ::MassValue = 4 [SI::kg];
L132:     }
L133: 
L134:     part def Tire {
L135:         attribute tread : TreadPattern = TreadPattern::standardTread;
L136:         attribute mass : ISQ::MassValue = 5 [SI::kg];
L137:     }
L138: 
L139:     part def Wheel {
L140:         attribute mass : ISQ::MassValue;
L141:         part rim : Rim[1];
L142:         part tire : Tire[1];
L143:         port mountPort : MountPort;
L144: 
L145:         constraint wheelMassSum : MassSum {
L146:             in attribute :>> total = mass;
L147:             in attribute :>> contribution1 = rim.mass;
L148:             in attribute :>> contribution2 = tire.mass;
L149:         }
L150:     }
L151: 
L152:     part def Pin {
L153:         attribute mass : ISQ::MassValue;
L154:         port wheelSide : MountPort;
L155:         port deckSide : MountPort;
L156:     }
L157: 
L158:     /* ============================================================
L159:      * 7. ENGINE FORCE-TRANSMITTING SUBCOMPONENTS
L160:      * ============================================================ */
L161: 
L162:     part def Piston {
L163:         attribute diameter : ISQ::LengthValue = 1 [SI::mm];
L164:         attribute mass : ISQ::MassValue = 3 [SI::kg];
L165:         port forceIn : ForceInputPort;
L166:         port forceOut : ForceOutputPort;
L167:     }
L168: 
L169:     abstract part def Bolt {
L170:         doc /* Both bolt variants have length 2 mm; the value is bound by each variant. */
L171:         attribute length : ISQ::LengthValue;
L172:         attribute mass : ISQ::MassValue;
L173:         attribute material : Material;
L174: 
L175:         assert constraint boltLength { length == 2 [SI::mm] }
L176:     }
L177: 
L178:     part def SteelBolt :> Bolt {
L179:         attribute :>> length = 2 [SI::mm];
L180:         attribute :>> mass = 2.5 [SI::kg];
L181:         attribute :>> material = Material::steel;
L182:     }
L183: 
L184:     part def AluminumBolt :> Bolt {
L185:         attribute :>> length = 2 [SI::mm];
L186:         attribute :>> mass = 2.0 [SI::kg];
L187:         attribute :>> material = Material::aluminum;
L188:     }
L189: 
L190:     part def ConnectingRod {
L191:         attribute mass : ISQ::MassValue;
L192:         port forceIn : ForceInputPort;
L193:         port forceOut : ForceOutputPort;
L194: 
L195:         variation part bolt : Bolt[1] {
L196:             variant part steelBolt : SteelBolt;
L197:             variant part aluminumBolt : AluminumBolt;
L198:         }
L199:     }
L200: 
L201:     part def Crankshaft {
L202:         attribute mass : ISQ::MassValue = 5 [SI::kg];
L203:         port forceIn : ForceInputPort;
L204:         port forceOut : ForceOutputPort;
L205:     }
L206: 
L207:     part def CrankshaftBearing {
L208:         attribute mass : ISQ::MassValue = 2 [SI::kg];
L209:         port forceIn : ForceInputPort;
L210:         port forceOut : ForceOutputPort;
L211:     }
L212: 
L213:     part def EngineBlock {
L214:         attribute mass : ISQ::MassValue = 6 [SI::kg];
L215:         port forceIn : ForceInputPort;
L216:         port forceOut : ForceOutputPort;
L217:     }
L218: 
L219:     /* ============================================================
L220:      * 8. ENGINE
L221:      * ============================================================ */
L222: 
L223:     part def Engine {
L224:         attribute material : Material = Material::iron;
L225:         attribute mass : ISQ::MassValue = 190 [SI::kg];
L226: 
L227:         doc /* Minimum operating temperature is 0 degrees Celsius = 273.15 K. */
L228:         attribute minOperatingTemperature : ISQ::ThermodynamicTemperatureValue = 273.15 [SI::K];
L229:         attribute minOperatingTemperatureCelsius : ScalarValues::Real = 0;
L230: 
L231:         attribute forceLinkCount : ScalarValues::Integer = 5;
L232: 
L233:         part piston : Piston[1];
L234:         part connectingRod : ConnectingRod[1];
L235:         part crankshaft : Crankshaft[1];
L236:         part crankshaftBearing : CrankshaftBearing[1];
L237:         part engineBlock : EngineBlock[1];
L238: 
L239:         port deckMount : MountPort;
L240:         port bladeMount : MountPort;
L241: 
L242:         /* Five directional connectors: closed force loop
L243:          * piston -> connecting rod -> crankshaft -> bearing -> block -> piston */
L244: 
L245:         interface pistonToRod : ForceTransferInterface
L246:             connect piston.forceOut to connectingRod.forceIn;
L247: 
L248:         interface rodToCrankshaft : ForceTransferInterface
L249:             connect connectingRod.forceOut to crankshaft.forceIn;
L250: 
L251:         interface crankshaftToBearing : ForceTransferInterface
L252:             connect crankshaft.forceOut to crankshaftBearing.forceIn;
L253: 
L254:         interface bearingToBlock : ForceTransferInterface
L255:             connect crankshaftBearing.forceOut to engineBlock.forceIn;
L256: 
L257:         interface blockToPiston : ForceTransferInterface
L258:             connect engineBlock.forceOut to piston.forceIn;
L259: 
L260:         /* Explicit item flows along the loop */
L261:         flow from piston.forceOut.transmittedForce to connectingRod.forceIn.transmittedForce;
L262:         flow from connectingRod.forceOut.transmittedForce to crankshaft.forceIn.transmittedForce;
L263:         flow from crankshaft.forceOut.transmittedForce to crankshaftBearing.forceIn.transmittedForce;
L264:         flow from crankshaftBearing.forceOut.transmittedForce to engineBlock.forceIn.transmittedForce;
L265:         flow from engineBlock.forceOut.transmittedForce to piston.forceIn.transmittedForce;
L266: 
L267:         constraint forceLoopClosed : ClosedForceLoop {
L268:             in attribute :>> f1out = piston.forceOut.force;
L269:             in attribute :>> f2in = connectingRod.forceIn.force;
L270:             in attribute :>> f2out = connectingRod.forceOut.force;
L271:             in attribute :>> f3in = crankshaft.forceIn.force;
L272:             in attribute :>> f3out = crankshaft.forceOut.force;
L273:             in attribute :>> f4in = crankshaftBearing.forceIn.force;
L274:             in attribute :>> f4out = crankshaftBearing.forceOut.force;
L275:             in attribute :>> f5in = engineBlock.forceIn.force;
L276:             in attribute :>> f5out = engineBlock.forceOut.force;
L277:             in attribute :>> f1in = piston.forceIn.force;
L278:         }
L279: 
L280:         assert constraint fiveForceLinks { forceLinkCount == 5 }
L281:         assert constraint ironEngine { material == Material::iron }
L282:         assert constraint minTemperature { minOperatingTemperature == 273.15 [SI::K] }
L283:         assert constraint minTemperatureCelsius { minOperatingTemperatureCelsius == 0 }
L284:     }
L285: 
L286:     /* ============================================================
L287:      * 9. OTHER LAWNMOWER SUBCOMPONENTS
L288:      * ============================================================ */
L289: 
L290:     part def Blade {
L291:         attribute diameter : ISQ::LengthValue = 24 [SI::mm];
L292:         attribute mass : ISQ::MassValue = 5 [SI::kg];
L293:         port mountPort : MountPort;
L294:     }
L295: 
L296:     part def Deck {
L297:         attribute color : Color = Color::blue;
L298:         attribute mass : ISQ::MassValue = 50 [SI::kg];
L299: 
L300:         port engineMount : MountPort;
L301:         port handleMount : MountPort;
L302: 
L303:         port wheelMounts : MountPort[4];
L304:         port frontLeftWheelMount : MountPort subsets wheelMounts;
L305:         port frontRightWheelMount : MountPort subsets wheelMounts;
L306:         port rearLeftWheelMount : MountPort subsets wheelMounts;
L307:         port rearRightWheelMount : MountPort subsets wheelMounts;
L308:     }
L309: 
L310:     part def Handle {
L311:         attribute mass : ISQ::MassValue;
L312:         port deckMount : MountPort;
L313:         port pushForceIn : ForceInputPort;
L314:     }
L315: 
L316:     /* ============================================================
L317:      * 10. BEHAVIOR: GRASS-CUTTING OPERATION
L318:      * ============================================================ */
L319: 
L320:     action def StartEngine {
L321:         in attribute ignitionCommand : ScalarValues::Boolean;
L322:         out attribute engineRunning : ScalarValues::Boolean;
L323:     }
L324: 
L325:     action def PushMower {
L326:         in item pushForce : Force;
L327:         in item grass : Grass;
L328:         in attribute engineRunning : ScalarValues::Boolean;
L329:         out item clippings : GrassClippings;
L330:         out attribute distanceCut : ISQ::LengthValue;
L331:     }
L332: 
L333:     action def ShutoffMower {
L334:         in attribute stopCommand : ScalarValues::Boolean;
L335:         out attribute engineRunning : ScalarValues::Boolean;
L336:     }
L337: 
L338:     action def CutGrass {
L339:         doc /* Three-step sequence: start engine, push mower, shutoff mower. */
L340:         in item grass : Grass;
L341:         in item pushForce : Force;
L342:         out item clippings : GrassClippings;
L343:         attribute stepCount : ScalarValues::Integer = 3;
L344: 
L345:         action startEngine : StartEngine[1];
L346:         action pushMower : PushMower[1];
L347:         action shutoffMower : ShutoffMower[1];
L348: 
L349:         first start;
L350:         then startEngine;
L351:         then pushMower;
L352:         then shutoffMower;
L353:         then done;
L354: 
L355:         /* Input/output delegation to the sequenced steps */
L356:         bind pushMower.grass = grass;
L357:         bind pushMower.pushForce = pushForce;
L358:         flow from startEngine.engineRunning to pushMower.engineRunning;
L359:         bind clippings = pushMower.clippings;
L360: 
L361:         assert constraint threeSteps { stepCount == 3 }
L362:     }
L363: 
L364:     /* ============================================================
L365:      * 11. OPERATIONAL STATES
L366:      * ============================================================ */
L367: 
L368:     attribute def StartEngineSignal;
L369:     attribute def PushSignal;
L370:     attribute def ShutoffSignal;
L371: 
L372:     state def CutGrassStates {
L373:         entry; then mowerOff;
L374: 
L375:         state mowerOff;
L376: 
L377:         state engineStarted {
L378:             entry action startEngine : StartEngine;
L379:         }
L380: 
L381:         state mowerPushing {
L382:             do action pushMower : PushMower;
L383:         }
L384: 
L385:         state mowerShutOff {
L386:             entry action shutoffMower : ShutoffMower;
L387:         }
L388: 
L389:         transition startTransition
L390:             first mowerOff
L391:             accept StartEngineSignal
L392:             then engineStarted;
L393: 
L394:         transition pushTransition
L395:             first engineStarted
L396:             accept PushSignal
L397:             then mowerPushing;
L398: 
L399:         transition shutoffTransition
L400:             first mowerPushing
L401:             accept ShutoffSignal
L402:             then mowerShutOff;
L403: 
L404:         transition resetTransition
L405:             first mowerShutOff
L406:             then mowerOff;
L407:     }
L408: 
L409:     /* ============================================================
L410:      * 12. LAWNMOWER ASSEMBLY
L411:      * ============================================================ */
L412: 
L413:     part def LawnMower {
L414:         attribute totalMass : ISQ::MassValue;
L415:         attribute wheelCount : ScalarValues::Integer = 4;
L416:         attribute pinCount : ScalarValues::Integer = 4;
L417: 
L418:         part engine : Engine[1];
L419:         part blade : Blade[1];
L420:         part deck : Deck[1];
L421:         part handle : Handle[1];
L422: 
L423:         part wheel : Wheel[4];
L424:         part frontLeftWheel : Wheel subsets wheel;
L425:         part frontRightWheel : Wheel subsets wheel;
L426:         part rearLeftWheel : Wheel subsets wheel;
L427:         part rearRightWheel : Wheel subsets wheel;
L428: 
L429:         part pin : Pin[4];
L430:         part frontLeftPin : Pin subsets pin;
L431:         part frontRightPin : Pin subsets pin;
L432:         part rearLeftPin : Pin subsets pin;
L433:         part rearRightPin : Pin subsets pin;
L434: 
L435:         port operatorPush : ForceInputPort;
L436: 
L437:         /* Structural connections */
L438:         connection engineToDeck : EngineToDeckMount
L439:             connect engine.deckMount to deck.engineMount;
L440: 
L441:         connection engineToBlade : EngineToBladeMount
L442:             connect engine.bladeMount to blade.mountPort;
L443: 
L444:         connection deckToHandle : DeckToHandleMount
L445:             connect deck.handleMount to handle.deckMount;
L446: 
L447:         /* Four pins mounting each wheel to the deck */
L448:         connection frontLeftWheelToPin : WheelToPinMount
L449:             connect frontLeftWheel.mountPort to frontLeftPin.wheelSide;
L450:         connection frontLeftPinToDeck : PinToDeckMount
L451:             connect frontLeftPin.deckSide to deck.frontLeftWheelMount;
L452: 
L453:         connection frontRightWheelToPin : WheelToPinMount
L454:             connect frontRightWheel.mountPort to frontRightPin.wheelSide;
L455:         connection frontRightPinToDeck : PinToDeckMount
L456:             connect frontRightPin.deckSide to deck.frontRightWheelMount;
L457: 
L458:         connection rearLeftWheelToPin : WheelToPinMount
L459:             connect rearLeftWheel.mountPort to rearLeftPin.wheelSide;
L460:         connection rearLeftPinToDeck : PinToDeckMount
L461:             connect rearLeftPin.deckSide to deck.rearLeftWheelMount;
L462: 
L463:         connection rearRightWheelToPin : WheelToPinMount
L464:             connect rearRightWheel.mountPort to rearRightPin.wheelSide;
L465:         connection rearRightPinToDeck : PinToDeckMount
L466:             connect rearRightPin.deckSide to deck.rearRightWheelMount;
L467: 
L468:         /* Operator push force delegation */
L469:         connect operatorPush to handle.pushForceIn;
L470:         flow from operatorPush.transmittedForce to handle.pushForceIn.transmittedForce;
L471: 
L472:         constraint assemblyMass {
L473:             totalMass == engine.mass + blade.mass + deck.mass + handle.mass
L474:                 + frontLeftWheel.mass + frontRightWheel.mass
L475:                 + rearLeftWheel.mass + rearRightWheel.mass
L476:                 + frontLeftPin.mass + frontRightPin.mass
L477:                 + rearLeftPin.mass + rearRightPin.mass
L478:         }
L479: 
L480:         assert constraint fourWheels { wheelCount == 4 }
L481:         assert constraint fourPins { pinCount == 4 }
L482: 
L483:         perform action cutGrass : CutGrass;
L484:         exhibit state mowerStates : CutGrassStates;
L485:     }
L486: 
L487:     /* ============================================================
L488:      * 13. REQUIREMENTS
L489:      * ============================================================ */
L490: 
L491:     requirement def EngineMassRequirement {
L492:         subject mower : LawnMower;
L493:         attribute requiredEngineMass : ISQ::MassValue = 190 [SI::kg];
L494:         require constraint { mower.engine.mass == requiredEngineMass }
L495:     }
L496: 
L497:     requirement def BladeRequirement {
L498:         subject mower : LawnMower;
L499:         attribute requiredDiameter : ISQ::LengthValue = 24 [SI::mm];
L500:         attribute requiredMass : ISQ::MassValue = 5 [SI::kg];
L501:         require constraint { mower.blade.diameter == requiredDiameter }
L502:         require constraint { mower.blade.mass == requiredMass }
L503:     }
L504: 
L505:     requirement def DeckRequirement {
L506:         subject mower : LawnMower;
L507:         attribute requiredColor : Color = Color::blue;
L508:         attribute requiredMass : ISQ::MassValue = 50 [SI::kg];
L509:         require constraint { mower.deck.color == requiredColor }
L510:         require constraint { mower.deck.mass == requiredMass }
L511:     }
L512: 
L513:     requirement def WheelRequirement {
L514:         subject mower : LawnMower;
L515:         attribute requiredWheelCount : ScalarValues::Integer = 4;
L516:         attribute requiredPinCount : ScalarValues::Integer = 4;
L517:         attribute requiredRimDiameter : ISQ::LengthValue = 5 [SI::mm];
L518:         attribute requiredRimWidth : ISQ::LengthValue = 2 [SI::mm];
L519:         attribute requiredRimMass : ISQ::MassValue = 4 [SI::kg];
L520:         attribute requiredTireMass : ISQ::MassValue = 5 [SI::kg];
L521:         attribute requiredTread : TreadPattern = TreadPattern::standardTread;
L522: 
L523:         require constraint { mower.wheelCount == requiredWheelCount }
L524:         require constraint { mower.pinCount == requiredPinCount }
L525:         require constraint {
L526:             mower.frontLeftWheel.rim.diameter == requiredRimDiameter and
L527:             mower.frontLeftWheel.rim.width == requiredRimWidth and
L528:             mower.frontLeftWheel.rim.mass == requiredRimMass and
L529:             mower.frontLeftWheel.tire.mass == requiredTireMass and
L530:             mower.frontLeftWheel.tire.tread == requiredTread
L531:         }
L532:         require constraint {
L533:             mower.frontRightWheel.rim.diameter == requiredRimDiameter and
L534:             mower.frontRightWheel.rim.width == requiredRimWidth and
L535:             mower.frontRightWheel.rim.mass == requiredRimMass and
L536:             mower.frontRightWheel.tire.mass == requiredTireMass and
L537:             mower.frontRightWheel.tire.tread == requiredTread
L538:         }
L539:         require constraint {
L540:             mower.rearLeftWheel.rim.diameter == requiredRimDiameter and
L541:             mower.rearLeftWheel.rim.width == requiredRimWidth and
L542:             mower.rearLeftWheel.rim.mass == requiredRimMass and
L543:             mower.rearLeftWheel.tire.mass == requiredTireMass and
L544:             mower.rearLeftWheel.tire.tread == requiredTread
L545:         }
L546:         require constraint {
L547:             mower.rearRightWheel.rim.diameter == requiredRimDiameter and
L548:             mower.rearRightWheel.rim.width == requiredRimWidth and
L549:             mower.rearRightWheel.rim.mass == requiredRimMass and
L550:             mower.rearRightWheel.tire.mass == requiredTireMass and
L551:             mower.rearRightWheel.tire.tread == requiredTread
L552:         }
L553:     }
L554: 
L555:     requirement def EngineConstructionRequirement {
L556:         subject mower : LawnMower;
L557:         attribute requiredMaterial : Material = Material::iron;
L558:         attribute requiredMinTemperature : ISQ::ThermodynamicTemperatureValue = 273.15 [SI::K];
L559:         attribute requiredMinTemperatureCelsius : ScalarValues::Real = 0;
L560:         attribute requiredPistonDiameter : ISQ::LengthValue = 1 [SI::mm];
L561:         attribute requiredPistonMass : ISQ::MassValue = 3 [SI::kg];
L562:         attribute requiredCrankshaftMass : ISQ::MassValue = 5 [SI::kg];
L563:         attribute requiredBearingMass : ISQ::MassValue = 2 [SI::kg];
L564:         attribute requiredBlockMass : ISQ::MassValue = 6 [SI::kg];
L565: 
L566:         require constraint { mower.engine.material == requiredMaterial }
L567:         require constraint { mower.engine.minOperatingTemperature == requiredMinTemperature }
L568:         require constraint { mower.engine.minOperatingTemperatureCelsius == requiredMinTemperatureCelsius }
L569:         require constraint {
L570:             mower.engine.piston.diameter == requiredPistonDiameter and
L571:             mower.engine.piston.mass == requiredPistonMass
L572:         }
L573:         require constraint { mower.engine.crankshaft.mass == requiredCrankshaftMass }
L574:         require constraint { mower.engine.crankshaftBearing.mass == requiredBearingMass }
L575:         require constraint { mower.engine.engineBlock.mass == requiredBlockMass }
L576:     }
L577: 
L578:     requirement def BoltVariantRequirement {
L579:         subject mower : LawnMower;
L580:         attribute requiredLength : ISQ::LengthValue = 2 [SI::mm];
L581:         attribute requiredSteelMass : ISQ::MassValue = 2.5 [SI::kg];
L582:         attribute requiredAluminumMass : ISQ::MassValue = 2.0 [SI::kg];
L583: 
L584:         doc /* The connecting rod bolt variation point offers the steel and aluminum
L585:              * bolt variants; each variant is checked against its required properties. */
L586: 
L587:         part steelBoltVariant : SteelBolt;
L588:         part aluminumBoltVariant : AluminumBolt;
L589: 
L590:         require constraint steelVariant {
L591:             steelBoltVariant.length == requiredLength and
L592:             steelBoltVariant.mass == requiredSteelMass and
L593:             steelBoltVariant.material == Material::steel
L594:         }
L595:         require constraint aluminumVariant {
L596:             aluminumBoltVariant.length == requiredLength and
L597:             aluminumBoltVariant.mass == requiredAluminumMass and
L598:             aluminumBoltVariant.material == Material::aluminum
L599:         }
L600:         require constraint boltVariantPoint {
L601:             mower.engine.connectingRod.bolt.length == requiredLength and
L602:             (
L603:                 (mower.engine.connectingRod.bolt.material == Material::steel and
L604:                  mower.engine.connectingRod.bolt.mass == requiredSteelMass) or
L605:                 (mower.engine.connectingRod.bolt.material == Material::aluminum and
L606:                  mower.engine.connectingRod.bolt.mass == requiredAluminumMass)
L607:             )
L608:         }
L609:     }
L610: 
L611:     requirement def ForceLoopRequirement {
L612:         subject mower : LawnMower;
L613:         attribute requiredLinkCount : ScalarValues::Integer = 5;
L614:         require constraint { mower.engine.forceLinkCount == requiredLinkCount }
L615:         require constraint loopClosure {
L616:             mower.engine.piston.forceOut.force == mower.engine.connectingRod.forceIn.force and
L617:             mower.engine.connectingRod.forceOut.force == mower.engine.crankshaft.forceIn.force and
L618:             mower.engine.crankshaft.forceOut.force == mower.engine.crankshaftBearing.forceIn.force and
L619:             mower.engine.crankshaftBearing.forceOut.force == mower.engine.engineBlock.forceIn.force and
L620:             mower.engine.engineBlock.forceOut.force == mower.engine.piston.forceIn.force
L621:         }
L622:     }
L623: 
L624:     requirement def CutGrassSequenceRequirement {
L625:         subject mower : LawnMower;
L626:         attribute requiredStepCount : ScalarValues::Integer = 3;
L627:         require constraint { mower.cutGrass.stepCount == requiredStepCount }
L628:         require constraint { mower.cutGrass.startEngine.ignitionCommand == true }
L629:         require constraint { mower.cutGrass.shutoffMower.stopCommand == true }
L630:     }
L631: 
L632:     requirement def StructuralConnectionRequirement {
L633:         subject mower : LawnMower;
L634:         require constraint engineMounted {
L635:             mower.engine.deckMount.transmittedLoad == mower.deck.engineMount.transmittedLoad
L636:         }
L637:         require constraint bladeMounted {
L638:             mower.engine.bladeMount.transmittedLoad == mower.blade.mountPort.transmittedLoad
L639:         }
L640:         require constraint handleMounted {
L641:             mower.deck.handleMount.transmittedLoad == mower.handle.deckMount.transmittedLoad
L642:         }
L643:         require constraint wheelsPinned {
L644:             mower.frontLeftPin.wheelSide.transmittedLoad == mower.frontLeftWheel.mountPort.transmittedLoad and
L645:             mower.frontRightPin.wheelSide.transmittedLoad == mower.frontRightWheel.mountPort.transmittedLoad and
L646:             mower.rearLeftPin.wheelSide.transmittedLoad == mower.rearLeftWheel.mountPort.transmittedLoad and
L647:             mower.rearRightPin.wheelSide.transmittedLoad == mower.rearRightWheel.mountPort.transmittedLoad
L648:         }
L649:     }
L650: 
L651:     /* ============================================================
L652:      * 14. SYSTEM INSTANCE, SATISFACTION AND ALLOCATION
L653:      * ============================================================ */
L654: 
L655:     part lawnmower : LawnMower;
L656: 
L657:     requirement engineMassReq : EngineMassRequirement;
L658:     requirement bladeReq : BladeRequirement;
L659:     requirement deckReq : DeckRequirement;
L660:     requirement wheelReq : WheelRequirement;
L661:     requirement engineConstructionReq : EngineConstructionRequirement;
L662:     requirement boltVariantReq : BoltVariantRequirement;
L663:     requirement forceLoopReq : ForceLoopRequirement;
L664:     requirement cutGrassSequenceReq : CutGrassSequenceRequirement;
L665:     requirement structuralConnectionReq : StructuralConnectionRequirement;
L666: 
L667:     satisfy engineMassReq by lawnmower;
L668:     satisfy bladeReq by lawnmower;
L669:     satisfy deckReq by lawnmower;
L670:     satisfy wheelReq by lawnmower;
L671:     satisfy engineConstructionReq by lawnmower;
L672:     satisfy boltVariantReq by lawnmower;
L673:     satisfy forceLoopReq by lawnmower;
L674:     satisfy cutGrassSequenceReq by lawnmower;
L675:     satisfy structuralConnectionReq by lawnmower;
L676: 
L677:     allocate lawnmower.cutGrass.startEngine to lawnmower.engine;
L678:     allocate lawnmower.cutGrass.pushMower to lawnmower.handle;
L679:     allocate lawnmower.cutGrass.pushMower to lawnmower.blade;
L680:     allocate lawnmower.cutGrass.shutoffMower to lawnmower.engine;
L681:     allocate lawnmower.mowerStates to lawnmower;
L682: }
```

## Model B

```sysml
L001: package LawnMowerSpecification {
L002: 
L003:     private import ScalarValues::*;
L004:     private import ISQ::*;
L005:     private import SI::*;
L006: 
L007:     /* ============================================================
L008:      * 1. VALUE VOCABULARY
L009:      * ============================================================ */
L010: 
L011:     enum def Material {
L012:         iron;
L013:         steel;
L014:         aluminum;
L015:     }
L016: 
L017:     enum def Color {
L018:         blue;
L019:     }
L020: 
L021:     enum def TreadPattern {
L022:         standardTread;
L023:     }
L024: 
L025:     /* ============================================================
L026:      * 2. ITEMS (things that flow)
L027:      * ============================================================ */
L028: 
L029:     item def Force {
L030:         attribute magnitude : ISQ::ForceValue;
L031:     }
L032: 
L033:     item def Grass {
L034:         attribute height : ISQ::LengthValue;
L035:     }
L036: 
L037:     item def GrassClippings {
L038:         attribute mass : ISQ::MassValue;
L039:     }
L040: 
L041:     /* ============================================================
L042:      * 3. PORTS
L043:      * ============================================================ */
L044: 
L045:     port def ForceOutputPort {
L046:         out attribute force : ISQ::ForceValue;
L047:         out item transmittedForce : Force;
L048:     }
L049: 
L050:     port def ForceInputPort {
L051:         in attribute force : ISQ::ForceValue;
L052:         in item transmittedForce : Force;
L053:     }
L054: 
L055:     port def MountPort {
L056:         attribute transmittedLoad : ISQ::ForceValue;
L057:     }
L058: 
L059:     /* ============================================================
L060:      * 4. INTERFACES AND STRUCTURAL CONNECTION DEFINITIONS
L061:      * ============================================================ */
L062: 
L063:     interface def ForceTransferInterface {
L064:         doc /* Directional link from a mating output force port to an input force port. */
L065:         end source : ForceOutputPort;
L066:         end target : ForceInputPort;
L067:         flow from source.transmittedForce to target.transmittedForce;
L068:     }
L069: 
L070:     connection def EngineToDeckMount {
L071:         end engineSide : MountPort;
L072:         end deckSide : MountPort;
L073:     }
L074: 
L075:     connection def EngineToBladeMount {
L076:         end engineSide : MountPort;
L077:         end bladeSide : MountPort;
L078:     }
L079: 
L080:     connection def DeckToHandleMount {
L081:         end deckSide : MountPort;
L082:         end handleSide : MountPort;
L083:     }
L084: 
L085:     connection def WheelToPinMount {
L086:         end wheelSide : MountPort;
L087:         end pinSide : MountPort;
L088:     }
L089: 
L090:     connection def PinToDeckMount {
L091:         end pinSide : MountPort;
L092:         end deckSide : MountPort;
L093:     }
L094: 
L095:     /* ============================================================
L096:      * 5. CONSTRAINT DEFINITIONS
L097:      * ============================================================ */
L098: 
L099:     constraint def MassSum {
L100:         in attribute total : ISQ::MassValue;
L101:         in attribute contribution1 : ISQ::MassValue;
L102:         in attribute contribution2 : ISQ::MassValue;
L103:         total == contribution1 + contribution2
L104:     }
L105: 
L106:     constraint def ClosedForceLoop {
L107:         in attribute f1out : ISQ::ForceValue;
L108:         in attribute f2in : ISQ::ForceValue;
L109:         in attribute f2out : ISQ::ForceValue;
L110:         in attribute f3in : ISQ::ForceValue;
L111:         in attribute f3out : ISQ::ForceValue;
L112:         in attribute f4in : ISQ::ForceValue;
L113:         in attribute f4out : ISQ::ForceValue;
L114:         in attribute f5in : ISQ::ForceValue;
L115:         in attribute f5out : ISQ::ForceValue;
L116:         in attribute f1in : ISQ::ForceValue;
L117:         f1out == f2in and
L118:         f2out == f3in and
L119:         f3out == f4in and
L120:         f4out == f5in and
L121:         f5out == f1in
L122:     }
L123: 
L124:     /* ============================================================
L125:      * 6. WHEEL SUBCOMPONENTS
L126:      * ============================================================ */
L127: 
L128:     part def Rim {
L129:         attribute diameter : ISQ::LengthValue = 5 [SI::mm];
L130:         attribute width : ISQ::LengthValue = 2 [SI::mm];
L131:         attribute mass : ISQ::MassValue = 4 [SI::kg];
L132:     }
L133: 
L134:     part def Tire {
L135:         attribute tread : TreadPattern = TreadPattern::standardTread;
L136:         attribute mass : ISQ::MassValue = 5 [SI::kg];
L137:     }
L138: 
L139:     part def Wheel {
L140:         attribute mass : ISQ::MassValue;
L141:         part rim : Rim[1];
L142:         part tire : Tire[1];
L143:         port mountPort : MountPort;
L144: 
L145:         constraint wheelMassSum : MassSum {
L146:             in attribute :>> total = mass;
L147:             in attribute :>> contribution1 = rim.mass;
L148:             in attribute :>> contribution2 = tire.mass;
L149:         }
L150:     }
L151: 
L152:     part def Pin {
L153:         attribute mass : ISQ::MassValue;
L154:         port wheelSide : MountPort;
L155:         port deckSide : MountPort;
L156:     }
L157: 
L158:     /* ============================================================
L159:      * 7. ENGINE FORCE-TRANSMITTING SUBCOMPONENTS
L160:      * ============================================================ */
L161: 
L162:     part def Piston {
L163:         attribute diameter : ISQ::LengthValue = 1 [SI::mm];
L164:         attribute mass : ISQ::MassValue = 3 [SI::kg];
L165:         port forceIn : ForceInputPort;
L166:         port forceOut : ForceOutputPort;
L167:     }
L168: 
L169:     abstract part def Bolt {
L170:         doc /* Both bolt variants have length 2 mm; the value is bound by each variant. */
L171:         attribute length : ISQ::LengthValue;
L172:         attribute mass : ISQ::MassValue;
L173:         attribute material : Material;
L174: 
L175:         assert constraint boltLength { length == 2 [SI::mm] }
L176:     }
L177: 
L178:     part def SteelBolt :> Bolt {
L179:         attribute :>> length = 2 [SI::mm];
L180:         attribute :>> mass = 2.5 [SI::kg];
L181:         attribute :>> material = Material::steel;
L182:     }
L183: 
L184:     part def AluminumBolt :> Bolt {
L185:         attribute :>> length = 2 [SI::mm];
L186:         attribute :>> mass = 2.0 [SI::kg];
L187:         attribute :>> material = Material::aluminum;
L188:     }
L189: 
L190:     part def ConnectingRod {
L191:         attribute mass : ISQ::MassValue;
L192:         port forceIn : ForceInputPort;
L193:         port forceOut : ForceOutputPort;
L194: 
L195:         variation part bolt : Bolt[1] {
L196:             variant part steelBolt : SteelBolt;
L197:             variant part aluminumBolt : AluminumBolt;
L198:         }
L199:     }
L200: 
L201:     part def Crankshaft {
L202:         attribute mass : ISQ::MassValue = 5 [SI::kg];
L203:         port forceIn : ForceInputPort;
L204:         port forceOut : ForceOutputPort;
L205:     }
L206: 
L207:     part def CrankshaftBearing {
L208:         attribute mass : ISQ::MassValue = 2 [SI::kg];
L209:         port forceIn : ForceInputPort;
L210:         port forceOut : ForceOutputPort;
L211:     }
L212: 
L213:     part def EngineBlock {
L214:         attribute mass : ISQ::MassValue = 6 [SI::kg];
L215:         port forceIn : ForceInputPort;
L216:         port forceOut : ForceOutputPort;
L217:     }
L218: 
L219:     /* ============================================================
L220:      * 8. ENGINE
L221:      * ============================================================ */
L222: 
L223:     part def Engine {
L224:         attribute material : Material = Material::iron;
L225:         attribute mass : ISQ::MassValue = 190 [SI::kg];
L226: 
L227:         doc /* Minimum operating temperature is 0 degrees Celsius = 273.15 K. */
L228:         attribute minOperatingTemperature : ISQ::ThermodynamicTemperatureValue = 273.15 [SI::K];
L229:         attribute minOperatingTemperatureCelsius : ScalarValues::Real = 0;
L230: 
L231:         attribute forceLinkCount : ScalarValues::Integer = 5;
L232: 
L233:         part piston : Piston[1];
L234:         part connectingRod : ConnectingRod[1];
L235:         part crankshaft : Crankshaft[1];
L236:         part crankshaftBearing : CrankshaftBearing[1];
L237:         part engineBlock : EngineBlock[1];
L238: 
L239:         port deckMount : MountPort;
L240:         port bladeMount : MountPort;
L241: 
L242:         /* Five directional connectors: closed force loop
L243:          * piston -> connecting rod -> crankshaft -> bearing -> block -> piston */
L244: 
L245:         interface pistonToRod : ForceTransferInterface
L246:             connect piston.forceOut to connectingRod.forceIn;
L247: 
L248:         interface rodToCrankshaft : ForceTransferInterface
L249:             connect connectingRod.forceOut to crankshaft.forceIn;
L250: 
L251:         interface crankshaftToBearing : ForceTransferInterface
L252:             connect crankshaft.forceOut to crankshaftBearing.forceIn;
L253: 
L254:         interface bearingToBlock : ForceTransferInterface
L255:             connect crankshaftBearing.forceOut to engineBlock.forceIn;
L256: 
L257:         interface blockToPiston : ForceTransferInterface
L258:             connect engineBlock.forceOut to piston.forceIn;
L259: 
L260:         /* Explicit item flows along the loop */
L261:         flow from piston.forceOut.transmittedForce to connectingRod.forceIn.transmittedForce;
L262:         flow from connectingRod.forceOut.transmittedForce to crankshaft.forceIn.transmittedForce;
L263:         flow from crankshaft.forceOut.transmittedForce to crankshaftBearing.forceIn.transmittedForce;
L264:         flow from crankshaftBearing.forceOut.transmittedForce to engineBlock.forceIn.transmittedForce;
L265:         flow from engineBlock.forceOut.transmittedForce to piston.forceIn.transmittedForce;
L266: 
L267:         assert constraint forceLoopClosed : ClosedForceLoop {
L268:             in attribute :>> f1out = piston.forceOut.force;
L269:             in attribute :>> f2in = connectingRod.forceIn.force;
L270:             in attribute :>> f2out = connectingRod.forceOut.force;
L271:             in attribute :>> f3in = crankshaft.forceIn.force;
L272:             in attribute :>> f3out = crankshaft.forceOut.force;
L273:             in attribute :>> f4in = crankshaftBearing.forceIn.force;
L274:             in attribute :>> f4out = crankshaftBearing.forceOut.force;
L275:             in attribute :>> f5in = engineBlock.forceIn.force;
L276:             in attribute :>> f5out = engineBlock.forceOut.force;
L277:             in attribute :>> f1in = piston.forceIn.force;
L278:         }
L279: 
L280:         assert constraint fiveForceLinks { forceLinkCount == 5 }
L281:         assert constraint ironEngine { material == Material::iron }
L282:         assert constraint minTemperature { minOperatingTemperature == 273.15 [SI::K] }
L283:         assert constraint minTemperatureCelsius { minOperatingTemperatureCelsius == 0 }
L284:     }
L285: 
L286:     /* ============================================================
L287:      * 9. OTHER LAWNMOWER SUBCOMPONENTS
L288:      * ============================================================ */
L289: 
L290:     part def Blade {
L291:         attribute diameter : ISQ::LengthValue = 24 [SI::mm];
L292:         attribute mass : ISQ::MassValue = 5 [SI::kg];
L293:         port mountPort : MountPort;
L294:     }
L295: 
L296:     part def Deck {
L297:         attribute color : Color = Color::blue;
L298:         attribute mass : ISQ::MassValue = 50 [SI::kg];
L299: 
L300:         port engineMount : MountPort;
L301:         port handleMount : MountPort;
L302: 
L303:         port wheelMounts : MountPort[4];
L304:         port frontLeftWheelMount : MountPort subsets wheelMounts;
L305:         port frontRightWheelMount : MountPort subsets wheelMounts;
L306:         port rearLeftWheelMount : MountPort subsets wheelMounts;
L307:         port rearRightWheelMount : MountPort subsets wheelMounts;
L308:     }
L309: 
L310:     part def Handle {
L311:         attribute mass : ISQ::MassValue;
L312:         port deckMount : MountPort;
L313:         port pushForceIn : ForceInputPort;
L314:     }
L315: 
L316:     /* ============================================================
L317:      * 10. BEHAVIOR: GRASS-CUTTING OPERATION
L318:      * ============================================================ */
L319: 
L320:     action def StartEngine {
L321:         in attribute ignitionCommand : ScalarValues::Boolean;
L322:         out attribute engineRunning : ScalarValues::Boolean;
L323:     }
L324: 
L325:     action def PushMower {
L326:         in item pushForce : Force;
L327:         in item grass : Grass;
L328:         in attribute engineRunning : ScalarValues::Boolean;
L329:         out item clippings : GrassClippings;
L330:         out attribute distanceCut : ISQ::LengthValue;
L331:     }
L332: 
L333:     action def ShutoffMower {
L334:         in attribute stopCommand : ScalarValues::Boolean;
L335:         out attribute engineRunning : ScalarValues::Boolean;
L336:     }
L337: 
L338:     action def CutGrass {
L339:         doc /* Three-step sequence: start engine, push mower, shutoff mower. */
L340:         in item grass : Grass;
L341:         in item pushForce : Force;
L342:         out item clippings : GrassClippings;
L343:         attribute stepCount : ScalarValues::Integer = 3;
L344: 
L345:         action startEngine : StartEngine[1];
L346:         action pushMower : PushMower[1];
L347:         action shutoffMower : ShutoffMower[1];
L348: 
L349:         first start;
L350:         then startEngine;
L351:         then pushMower;
L352:         then shutoffMower;
L353:         then done;
L354: 
L355:         /* Input/output delegation to the sequenced steps */
L356:         bind pushMower.grass = grass;
L357:         bind pushMower.pushForce = pushForce;
L358:         flow from startEngine.engineRunning to pushMower.engineRunning;
L359:         bind clippings = pushMower.clippings;
L360: 
L361:         assert constraint threeSteps { stepCount == 3 }
L362:     }
L363: 
L364:     /* ============================================================
L365:      * 11. OPERATIONAL STATES
L366:      * ============================================================ */
L367: 
L368:     attribute def StartEngineSignal;
L369:     attribute def PushSignal;
L370:     attribute def ShutoffSignal;
L371: 
L372:     state def CutGrassStates {
L373:         entry; then mowerOff;
L374: 
L375:         state mowerOff;
L376: 
L377:         state engineStarted {
L378:             entry action startEngine : StartEngine;
L379:         }
L380: 
L381:         state mowerPushing {
L382:             do action pushMower : PushMower;
L383:         }
L384: 
L385:         state mowerShutOff {
L386:             entry action shutoffMower : ShutoffMower;
L387:         }
L388: 
L389:         transition startTransition
L390:             first mowerOff
L391:             accept StartEngineSignal
L392:             then engineStarted;
L393: 
L394:         transition pushTransition
L395:             first engineStarted
L396:             accept PushSignal
L397:             then mowerPushing;
L398: 
L399:         transition shutoffTransition
L400:             first mowerPushing
L401:             accept ShutoffSignal
L402:             then mowerShutOff;
L403: 
L404:         transition resetTransition
L405:             first mowerShutOff
L406:             then mowerOff;
L407:     }
L408: 
L409:     /* ============================================================
L410:      * 12. LAWNMOWER ASSEMBLY
L411:      * ============================================================ */
L412: 
L413:     part def LawnMower {
L414:         attribute totalMass : ISQ::MassValue;
L415:         attribute wheelCount : ScalarValues::Integer = 4;
L416:         attribute pinCount : ScalarValues::Integer = 4;
L417: 
L418:         part engine : Engine[1];
L419:         part blade : Blade[1];
L420:         part deck : Deck[1];
L421:         part handle : Handle[1];
L422: 
L423:         part wheel : Wheel[4];
L424:         part frontLeftWheel : Wheel subsets wheel;
L425:         part frontRightWheel : Wheel subsets wheel;
L426:         part rearLeftWheel : Wheel subsets wheel;
L427:         part rearRightWheel : Wheel subsets wheel;
L428: 
L429:         part pin : Pin[4];
L430:         part frontLeftPin : Pin subsets pin;
L431:         part frontRightPin : Pin subsets pin;
L432:         part rearLeftPin : Pin subsets pin;
L433:         part rearRightPin : Pin subsets pin;
L434: 
L435:         port operatorPush : ForceInputPort;
L436: 
L437:         /* Structural connections */
L438:         connection engineToDeck : EngineToDeckMount
L439:             connect engine.deckMount to deck.engineMount;
L440: 
L441:         connection engineToBlade : EngineToBladeMount
L442:             connect engine.bladeMount to blade.mountPort;
L443: 
L444:         connection deckToHandle : DeckToHandleMount
L445:             connect deck.handleMount to handle.deckMount;
L446: 
L447:         /* Four pins mounting each wheel to the deck */
L448:         connection frontLeftWheelToPin : WheelToPinMount
L449:             connect frontLeftWheel.mountPort to frontLeftPin.wheelSide;
L450:         connection frontLeftPinToDeck : PinToDeckMount
L451:             connect frontLeftPin.deckSide to deck.frontLeftWheelMount;
L452: 
L453:         connection frontRightWheelToPin : WheelToPinMount
L454:             connect frontRightWheel.mountPort to frontRightPin.wheelSide;
L455:         connection frontRightPinToDeck : PinToDeckMount
L456:             connect frontRightPin.deckSide to deck.frontRightWheelMount;
L457: 
L458:         connection rearLeftWheelToPin : WheelToPinMount
L459:             connect rearLeftWheel.mountPort to rearLeftPin.wheelSide;
L460:         connection rearLeftPinToDeck : PinToDeckMount
L461:             connect rearLeftPin.deckSide to deck.rearLeftWheelMount;
L462: 
L463:         connection rearRightWheelToPin : WheelToPinMount
L464:             connect rearRightWheel.mountPort to rearRightPin.wheelSide;
L465:         connection rearRightPinToDeck : PinToDeckMount
L466:             connect rearRightPin.deckSide to deck.rearRightWheelMount;
L467: 
L468:         /* Operator push force delegation */
L469:         connect operatorPush to handle.pushForceIn;
L470:         flow from operatorPush.transmittedForce to handle.pushForceIn.transmittedForce;
L471: 
L472:         assert constraint assemblyMass {
L473:             totalMass == engine.mass + blade.mass + deck.mass + handle.mass
L474:                 + frontLeftWheel.mass + frontRightWheel.mass
L475:                 + rearLeftWheel.mass + rearRightWheel.mass
L476:                 + frontLeftPin.mass + frontRightPin.mass
L477:                 + rearLeftPin.mass + rearRightPin.mass
L478:         }
L479: 
L480:         assert constraint fourWheels { wheelCount == 4 }
L481:         assert constraint fourPins { pinCount == 4 }
L482: 
L483:         perform action cutGrass : CutGrass;
L484:         exhibit state mowerStates : CutGrassStates;
L485:     }
L486: 
L487:     /* ============================================================
L488:      * 13. REQUIREMENTS
L489:      * ============================================================ */
L490: 
L491:     requirement def EngineMassRequirement {
L492:         subject mower : LawnMower;
L493:         attribute requiredEngineMass : ISQ::MassValue = 190 [SI::kg];
L494:         require constraint { mower.engine.mass == requiredEngineMass }
L495:     }
L496: 
L497:     requirement def BladeRequirement {
L498:         subject mower : LawnMower;
L499:         attribute requiredDiameter : ISQ::LengthValue = 24 [SI::mm];
L500:         attribute requiredMass : ISQ::MassValue = 5 [SI::kg];
L501:         require constraint { mower.blade.diameter == requiredDiameter }
L502:         require constraint { mower.blade.mass == requiredMass }
L503:     }
L504: 
L505:     requirement def DeckRequirement {
L506:         subject mower : LawnMower;
L507:         attribute requiredColor : Color = Color::blue;
L508:         attribute requiredMass : ISQ::MassValue = 50 [SI::kg];
L509:         require constraint { mower.deck.color == requiredColor }
L510:         require constraint { mower.deck.mass == requiredMass }
L511:     }
L512: 
L513:     requirement def WheelRequirement {
L514:         subject mower : LawnMower;
L515:         attribute requiredWheelCount : ScalarValues::Integer = 4;
L516:         attribute requiredPinCount : ScalarValues::Integer = 4;
L517:         attribute requiredRimDiameter : ISQ::LengthValue = 5 [SI::mm];
L518:         attribute requiredRimWidth : ISQ::LengthValue = 2 [SI::mm];
L519:         attribute requiredRimMass : ISQ::MassValue = 4 [SI::kg];
L520:         attribute requiredTireMass : ISQ::MassValue = 5 [SI::kg];
L521:         attribute requiredTread : TreadPattern = TreadPattern::standardTread;
L522: 
L523:         require constraint { mower.wheelCount == requiredWheelCount }
L524:         require constraint { mower.pinCount == requiredPinCount }
L525:         require constraint {
L526:             mower.frontLeftWheel.rim.diameter == requiredRimDiameter and
L527:             mower.frontLeftWheel.rim.width == requiredRimWidth and
L528:             mower.frontLeftWheel.rim.mass == requiredRimMass and
L529:             mower.frontLeftWheel.tire.mass == requiredTireMass and
L530:             mower.frontLeftWheel.tire.tread == requiredTread
L531:         }
L532:         require constraint {
L533:             mower.frontRightWheel.rim.diameter == requiredRimDiameter and
L534:             mower.frontRightWheel.rim.width == requiredRimWidth and
L535:             mower.frontRightWheel.rim.mass == requiredRimMass and
L536:             mower.frontRightWheel.tire.mass == requiredTireMass and
L537:             mower.frontRightWheel.tire.tread == requiredTread
L538:         }
L539:         require constraint {
L540:             mower.rearLeftWheel.rim.diameter == requiredRimDiameter and
L541:             mower.rearLeftWheel.rim.width == requiredRimWidth and
L542:             mower.rearLeftWheel.rim.mass == requiredRimMass and
L543:             mower.rearLeftWheel.tire.mass == requiredTireMass and
L544:             mower.rearLeftWheel.tire.tread == requiredTread
L545:         }
L546:         require constraint {
L547:             mower.rearRightWheel.rim.diameter == requiredRimDiameter and
L548:             mower.rearRightWheel.rim.width == requiredRimWidth and
L549:             mower.rearRightWheel.rim.mass == requiredRimMass and
L550:             mower.rearRightWheel.tire.mass == requiredTireMass and
L551:             mower.rearRightWheel.tire.tread == requiredTread
L552:         }
L553:     }
L554: 
L555:     requirement def EngineConstructionRequirement {
L556:         subject mower : LawnMower;
L557:         attribute requiredMaterial : Material = Material::iron;
L558:         attribute requiredMinTemperature : ISQ::ThermodynamicTemperatureValue = 273.15 [SI::K];
L559:         attribute requiredMinTemperatureCelsius : ScalarValues::Real = 0;
L560:         attribute requiredPistonDiameter : ISQ::LengthValue = 1 [SI::mm];
L561:         attribute requiredPistonMass : ISQ::MassValue = 3 [SI::kg];
L562:         attribute requiredCrankshaftMass : ISQ::MassValue = 5 [SI::kg];
L563:         attribute requiredBearingMass : ISQ::MassValue = 2 [SI::kg];
L564:         attribute requiredBlockMass : ISQ::MassValue = 6 [SI::kg];
L565: 
L566:         require constraint { mower.engine.material == requiredMaterial }
L567:         require constraint { mower.engine.minOperatingTemperature == requiredMinTemperature }
L568:         require constraint { mower.engine.minOperatingTemperatureCelsius == requiredMinTemperatureCelsius }
L569:         require constraint {
L570:             mower.engine.piston.diameter == requiredPistonDiameter and
L571:             mower.engine.piston.mass == requiredPistonMass
L572:         }
L573:         require constraint { mower.engine.crankshaft.mass == requiredCrankshaftMass }
L574:         require constraint { mower.engine.crankshaftBearing.mass == requiredBearingMass }
L575:         require constraint { mower.engine.engineBlock.mass == requiredBlockMass }
L576:     }
L577: 
L578:     requirement def BoltVariantRequirement {
L579:         subject mower : LawnMower;
L580:         attribute requiredLength : ISQ::LengthValue = 2 [SI::mm];
L581:         attribute requiredSteelMass : ISQ::MassValue = 2.5 [SI::kg];
L582:         attribute requiredAluminumMass : ISQ::MassValue = 2.0 [SI::kg];
L583: 
L584:         doc /* The connecting rod bolt variation point offers the steel and aluminum
L585:              * bolt variants; each variant is checked against its required properties. */
L586: 
L587:         part steelBoltVariant : SteelBolt;
L588:         part aluminumBoltVariant : AluminumBolt;
L589: 
L590:         require constraint steelVariant {
L591:             steelBoltVariant.length == requiredLength and
L592:             steelBoltVariant.mass == requiredSteelMass and
L593:             steelBoltVariant.material == Material::steel
L594:         }
L595:         require constraint aluminumVariant {
L596:             aluminumBoltVariant.length == requiredLength and
L597:             aluminumBoltVariant.mass == requiredAluminumMass and
L598:             aluminumBoltVariant.material == Material::aluminum
L599:         }
L600:         require constraint boltVariantPoint {
L601:             mower.engine.connectingRod.bolt.length == requiredLength and
L602:             (
L603:                 (mower.engine.connectingRod.bolt.material == Material::steel and
L604:                  mower.engine.connectingRod.bolt.mass == requiredSteelMass) or
L605:                 (mower.engine.connectingRod.bolt.material == Material::aluminum and
L606:                  mower.engine.connectingRod.bolt.mass == requiredAluminumMass)
L607:             )
L608:         }
L609:     }
L610: 
L611:     requirement def ForceLoopRequirement {
L612:         subject mower : LawnMower;
L613:         attribute requiredLinkCount : ScalarValues::Integer = 5;
L614:         require constraint { mower.engine.forceLinkCount == requiredLinkCount }
L615:         require constraint loopClosure {
L616:             mower.engine.piston.forceOut.force == mower.engine.connectingRod.forceIn.force and
L617:             mower.engine.connectingRod.forceOut.force == mower.engine.crankshaft.forceIn.force and
L618:             mower.engine.crankshaft.forceOut.force == mower.engine.crankshaftBearing.forceIn.force and
L619:             mower.engine.crankshaftBearing.forceOut.force == mower.engine.engineBlock.forceIn.force and
L620:             mower.engine.engineBlock.forceOut.force == mower.engine.piston.forceIn.force
L621:         }
L622:     }
L623: 
L624:     requirement def CutGrassSequenceRequirement {
L625:         subject mower : LawnMower;
L626:         attribute requiredStepCount : ScalarValues::Integer = 3;
L627:         require constraint { mower.cutGrass.stepCount == requiredStepCount }
L628:         require constraint { mower.cutGrass.startEngine.ignitionCommand == true }
L629:         require constraint { mower.cutGrass.shutoffMower.stopCommand == true }
L630:     }
L631: 
L632:     requirement def StructuralConnectionRequirement {
L633:         subject mower : LawnMower;
L634:         require constraint engineMounted {
L635:             mower.engine.deckMount.transmittedLoad == mower.deck.engineMount.transmittedLoad
L636:         }
L637:         require constraint bladeMounted {
L638:             mower.engine.bladeMount.transmittedLoad == mower.blade.mountPort.transmittedLoad
L639:         }
L640:         require constraint handleMounted {
L641:             mower.deck.handleMount.transmittedLoad == mower.handle.deckMount.transmittedLoad
L642:         }
L643:         require constraint wheelsPinned {
L644:             mower.frontLeftPin.wheelSide.transmittedLoad == mower.frontLeftWheel.mountPort.transmittedLoad and
L645:             mower.frontRightPin.wheelSide.transmittedLoad == mower.frontRightWheel.mountPort.transmittedLoad and
L646:             mower.rearLeftPin.wheelSide.transmittedLoad == mower.rearLeftWheel.mountPort.transmittedLoad and
L647:             mower.rearRightPin.wheelSide.transmittedLoad == mower.rearRightWheel.mountPort.transmittedLoad
L648:         }
L649:     }
L650: 
L651:     /* ============================================================
L652:      * 14. SYSTEM INSTANCE, SATISFACTION AND ALLOCATION
L653:      * ============================================================ */
L654: 
L655:     part lawnmower : LawnMower;
L656: 
L657:     requirement engineMassReq : EngineMassRequirement;
L658:     requirement bladeReq : BladeRequirement;
L659:     requirement deckReq : DeckRequirement;
L660:     requirement wheelReq : WheelRequirement;
L661:     requirement engineConstructionReq : EngineConstructionRequirement;
L662:     requirement boltVariantReq : BoltVariantRequirement;
L663:     requirement forceLoopReq : ForceLoopRequirement;
L664:     requirement cutGrassSequenceReq : CutGrassSequenceRequirement;
L665:     requirement structuralConnectionReq : StructuralConnectionRequirement;
L666: 
L667:     satisfy engineMassReq by lawnmower;
L668:     satisfy bladeReq by lawnmower;
L669:     satisfy deckReq by lawnmower;
L670:     satisfy wheelReq by lawnmower;
L671:     satisfy engineConstructionReq by lawnmower;
L672:     satisfy boltVariantReq by lawnmower;
L673:     satisfy forceLoopReq by lawnmower;
L674:     satisfy cutGrassSequenceReq by lawnmower;
L675:     satisfy structuralConnectionReq by lawnmower;
L676: 
L677:     allocate lawnmower.cutGrass.startEngine to lawnmower.engine;
L678:     allocate lawnmower.cutGrass.pushMower to lawnmower.handle;
L679:     allocate lawnmower.cutGrass.pushMower to lawnmower.blade;
L680:     allocate lawnmower.cutGrass.shutoffMower to lawnmower.engine;
L681:     allocate lawnmower.mowerStates to lawnmower;
L682: }
```

Compare Model A and Model B against the written specification and return ONLY the JSON report.
