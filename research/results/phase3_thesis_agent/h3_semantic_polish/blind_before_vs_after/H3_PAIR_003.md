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
L002:     abstract requirement def FunctionalRequirement :> Requirements::RequirementCheck;
L003:     abstract requirement def PerformanceRequirement :> Requirements::RequirementCheck;
L004:     abstract requirement def RegulatoryRequirement :> Requirements::RequirementCheck;
L005: 
L006:     requirement def Passengers :> FunctionalRequirement {
L007:         doc /* Composite sub-requirement Passengers of UR1.1 Load. */
L008:     }
L009: 
L010:     requirement def FuelCapacity :> FunctionalRequirement {
L011:         doc /* Composite sub-requirement FuelCapacity of UR1.1 Load. */
L012:     }
L013: 
L014:     requirement def Cargo :> FunctionalRequirement {
L015:         doc /* Composite sub-requirement Cargo of UR1.1 Load. */
L016:     }
L017: 
L018:     requirement def 'UR1.1 Load' :> FunctionalRequirement {
L019:         doc /* Functional requirement UR1.1 Load. */
L020:         requirement passengers : Passengers;
L021:         requirement fuelCapacity : FuelCapacity;
L022:         requirement cargo : Cargo;
L023:     }
L024: 
L025:     requirement def 'URI1.2.1 Emissions' :> PerformanceRequirement, RegulatoryRequirement {
L026:         doc /* URI1.2.1 Emissions: The car shall meet 2010 Kyoto Accord emissions standards as a regulatory limit. */
L027:         attribute meets2010KyotoAccordEmissionsStandards : ScalarValues::Boolean;
L028:         attribute isRegulatoryLimit : ScalarValues::Boolean = true;
L029:         require constraint { meets2010KyotoAccordEmissionsStandards and isRegulatoryLimit }
L030:     }
L031: 
L032:     requirement def 'UR1.2 EcoFriendliness' :> PerformanceRequirement {
L033:         doc /* Performance requirement UR1.2 EcoFriendliness. */
L034:         requirement emissions : 'URI1.2.1 Emissions';
L035:     }
L036: 
L037:     requirement def Acceleration :> PerformanceRequirement {
L038:         doc /* Sub-requirement Acceleration of UR1.3 Performance. */
L039:     }
L040: 
L041:     requirement def Braking :> PerformanceRequirement {
L042:         doc /* Sub-requirement Braking of UR1.3 Performance. */
L043:     }
L044: 
L045:     requirement def Range :> PerformanceRequirement {
L046:         doc /* Sub-requirement Range of UR1.3 Performance. */
L047:     }
L048: 
L049:     requirement def Power :> PerformanceRequirement {
L050:         doc /* Sub-requirement Power of UR1.3 Performance. */
L051:     }
L052: 
L053:     requirement def 'UR1.3.1 FuelEconomy' :> PerformanceRequirement {
L054:         doc /* UR1.3.1 FuelEconomy: The user shall obtain fuel economy exceeding the threshold provided by 95% of cars built in 2004. */
L055:         attribute userFuelEconomy : ScalarValues::Real;
L056:         attribute thresholdFuelEconomy95Percent2004 : ScalarValues::Real;
L057:         require constraint { userFuelEconomy > thresholdFuelEconomy95Percent2004 }
L058:     }
L059: 
L060:     requirement def 'UR1.3 Performance' :> PerformanceRequirement {
L061:         doc /* Performance requirement UR1.3 Performance. */
L062:         requirement acceleration : Acceleration;
L063:         requirement braking : Braking;
L064:         requirement range : Range;
L065:         requirement power : Power;
L066:         requirement fuelEconomy : 'UR1.3.1 FuelEconomy';
L067:     }
L068: 
L069:     requirement def 'UR1.4 Ergonomics' :> Requirements::RequirementCheck {
L070:         doc /* Requirement UR1.4 Ergonomics. */
L071:     }
L072: 
L073:     requirement def HybridSUVSpec :> Requirements::RequirementCheck {
L074:         doc /* Top-level requirement group mandating Load, EcoFriendliness, Performance, and Ergonomics by reference. */
L075:         ref requirement load : 'UR1.1 Load';
L076:         ref requirement ecoFriendliness : 'UR1.2 EcoFriendliness';
L077:         ref requirement performance : 'UR1.3 Performance';
L078:         ref requirement ergonomics : 'UR1.4 Ergonomics';
L079:     }
L080: }
```

## Model B

```sysml
L001: package HSUVRequirements {
L002:     abstract requirement def FunctionalRequirement :> Requirements::RequirementCheck;
L003:     abstract requirement def PerformanceRequirement :> Requirements::RequirementCheck;
L004:     abstract requirement def RegulatoryRequirement :> Requirements::RequirementCheck;
L005: 
L006:     requirement def Passengers :> FunctionalRequirement {
L007:         doc /* Composite sub-requirement Passengers of UR1.1 Load. */
L008:     }
L009: 
L010:     requirement def FuelCapacity :> FunctionalRequirement {
L011:         doc /* Composite sub-requirement FuelCapacity of UR1.1 Load. */
L012:     }
L013: 
L014:     requirement def Cargo :> FunctionalRequirement {
L015:         doc /* Composite sub-requirement Cargo of UR1.1 Load. */
L016:     }
L017: 
L018:     requirement def 'UR1.1 Load' :> FunctionalRequirement {
L019:         doc /* Functional requirement UR1.1 Load. */
L020:         requirement passengers : Passengers;
L021:         requirement fuelCapacity : FuelCapacity;
L022:         requirement cargo : Cargo;
L023:     }
L024: 
L025:     requirement def 'URI1.2.1 Emissions' :> PerformanceRequirement, RegulatoryRequirement {
L026:         doc /* URI1.2.1 Emissions: The car shall meet 2010 Kyoto Accord emissions standards as a regulatory limit. */
L027:         attribute meets2010KyotoAccordEmissionsStandards : ScalarValues::Boolean;
L028:         attribute isRegulatoryLimit : ScalarValues::Boolean = true;
L029:         require constraint { meets2010KyotoAccordEmissionsStandards and isRegulatoryLimit }
L030:     }
L031: 
L032:     requirement def 'UR1.2 EcoFriendliness' :> PerformanceRequirement {
L033:         doc /* Performance requirement UR1.2 EcoFriendliness. */
L034:         requirement emissions : 'URI1.2.1 Emissions';
L035:     }
L036: 
L037:     requirement def Acceleration :> PerformanceRequirement {
L038:         doc /* Sub-requirement Acceleration of UR1.3 Performance. */
L039:     }
L040: 
L041:     requirement def Braking :> PerformanceRequirement {
L042:         doc /* Sub-requirement Braking of UR1.3 Performance. */
L043:     }
L044: 
L045:     requirement def Range :> PerformanceRequirement {
L046:         doc /* Sub-requirement Range of UR1.3 Performance. */
L047:     }
L048: 
L049:     requirement def Power :> PerformanceRequirement {
L050:         doc /* Sub-requirement Power of UR1.3 Performance. */
L051:     }
L052: 
L053:     requirement def 'UR1.3.1 FuelEconomy' :> PerformanceRequirement {
L054:         doc /* UR1.3.1 FuelEconomy: The user shall obtain fuel economy exceeding the threshold provided by 95% of cars built in 2004. */
L055:         attribute userFuelEconomy : ScalarValues::Real;
L056:         attribute thresholdFuelEconomy95Percent2004 : ScalarValues::Real;
L057:         require constraint { userFuelEconomy > thresholdFuelEconomy95Percent2004 }
L058:     }
L059: 
L060:     requirement def 'UR1.3 Performance' :> PerformanceRequirement {
L061:         doc /* Performance requirement UR1.3 Performance. */
L062:         requirement acceleration : Acceleration;
L063:         requirement braking : Braking;
L064:         requirement range : Range;
L065:         requirement power : Power;
L066:         requirement fuelEconomy : 'UR1.3.1 FuelEconomy';
L067:     }
L068: 
L069:     requirement def 'UR1.4 Ergonomics' :> Requirements::RequirementCheck {
L070:         doc /* Requirement UR1.4 Ergonomics. */
L071:     }
L072: 
L073:     requirement def HybridSUVSpec :> Requirements::RequirementCheck {
L074:         doc /* Top-level requirement group mandating Load, EcoFriendliness, Performance, and Ergonomics by reference. */
L075:         ref requirement load : 'UR1.1 Load';
L076:         require load;
L077:         ref requirement ecoFriendliness : 'UR1.2 EcoFriendliness';
L078:         require ecoFriendliness;
L079:         ref requirement performance : 'UR1.3 Performance';
L080:         require performance;
L081:         ref requirement ergonomics : 'UR1.4 Ergonomics';
L082:         require ergonomics;
L083:     }
L084: }
```

Compare Model A and Model B against the written specification and return ONLY the JSON report.
