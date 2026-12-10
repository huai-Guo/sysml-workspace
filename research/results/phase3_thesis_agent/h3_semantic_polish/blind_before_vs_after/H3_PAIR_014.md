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

Specify a Hybrid SUV requirements hierarchy named HSUVRequirements grounded in standard requirement check types. Define functional requirement UR1.1 Load containing three composite sub-requirements: Passengers, FuelCapacity, and Cargo. Define performance requirement UR1.2 EcoFriendliness containing sub-requirement URI1.2.1 Emissions, specifying that the car shall meet 2010 Kyoto Accord emissions standards as a regulatory limit. Define performance requirement UR1.3 Performance decomposing into Acceleration, Braking, Range, Power, and sub-requirement UR1.3.1 FuelEconomy, which stipulates that the user shall obtain fuel economy exceeding the threshold provided by 95% of cars built in 2004. Also define requirement UR1.4 Ergonomics. Finally, establish a top-level requirement group named HybridSUVSpec that mandates Load, EcoFriendliness, Performance, and Ergonomics by reference so all four top-level stakeholder requirements must be satisfied.

## Model A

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
L219: 	 * mandated by reference (referential required requirement usages plus
L220: 	 * explicit 'require' requirement constraint memberships).
L221: 	 * ------------------------------------------------------------------ */
L222: 
L223: 	requirement HybridSUVSpec : RequirementCheck {
L224: 		doc
L225: 		/*
L226: 		 * Top-level Hybrid SUV specification requirement group. Load,
L227: 		 * EcoFriendliness, Performance and Ergonomics are each required,
L228: 		 * by reference, so all four top-level stakeholder requirements
L229: 		 * must be satisfied.
L230: 		 */
L231: 
L232: 		subject vehicle : HybridSUV;
L233: 
L234: 		ref requirement load :> Load;
L235: 		ref requirement ecoFriendliness :> EcoFriendliness;
L236: 		ref requirement performance :> Performance;
L237: 		ref requirement ergonomics :> Ergonomics;
L238: 
L239: 		require load;
L240: 		require ecoFriendliness;
L241: 		require performance;
L242: 		require ergonomics;
L243: 	}
L244: }
```

## Model B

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

Compare Model A and Model B against the written specification and return ONLY the JSON report.
