# Anonymized Blind Semantic Audit Packet (For External Web ChatGPT & Web Gemini Evaluation)

> **Instructions for External Reviewer (Web ChatGPT / Web Gemini)**:
> Each `CASE_XXX` below contains ONLY the written engineering specification and a compiled-valid OMG SysML v2 candidate model (generator identity and prior prescreen verdicts are completely hidden).
> Please evaluate each case across **Elements**, **Relations (endpoints/direction/payload/state transitions/performers/multiplicities)**, and **Constraints**, accepting legitimate equivalent SysML v2 encodings, and return for each `CASE_XXX`:
> `verdict` (`clean` | `confirmed_defect` | `needs_review`), `severity` (`high` | `medium` | `low`), `m6_automatable` (`yes`/`no`), `h3_fixable_1round` (`yes`/`no`), verbatim requirement quote, line-numbered source evidence, and concise judgment.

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
