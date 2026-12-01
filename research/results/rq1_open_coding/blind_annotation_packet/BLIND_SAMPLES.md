# Anonymous independent annotation cases

Do not inspect any Coder 1 files, source-audit labels, private key or taxonomy summary.
Requirement text, generated code and neutral compiler evidence follow. No reference label is supplied.

## blind_001

### Requirement

The AnalysisTest model establishes a structured engineering verification and mass evaluation framework for a target system component. Component type V represents the system under evaluation and contains an intrinsic mass property m, instantiated by concrete component vv. A formal requirement specification named AnalysisObjective defines the verification criteria that an analytical study must satisfy.

To perform the evaluation, AnalysisCase evaluates a subject v of type V, links objective obj of type AnalysisObjective to the analysis result, and computes property v.m. A higher-level AnalysisPlan also targets subject v of type V, declares its own documented verification objective, and invokes nested study analysisCase to return the resulting mass value. Finally, the system context assembly analysisContext executes analysisPlan while binding its subject parameter directly to concrete instance vv so the requirement verification operates on the physical component.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 4,
  "usages": 12,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 3,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
package AnalysisTest {

	part def V {
		m;
	}
	
	part vv : V;
	
	requirement def AnalysisObjective {
		doc /* ... */
	}

	analysis def AnalysisCase {
		subject v : V;
		
		objective obj : AnalysisObjective { 
			subject = result;
		}
		
		v.m
	}
	
	analysis def AnalysisPlan {
		subject v : V;
		
		objective {
			doc /* ... */
		}
		
		analysis analysisCase : AnalysisCase { return mass; }
	}
	
	part analysisContext {
		analysis analysisPlan : AnalysisPlan {
			subject v = vv;
		}
	}
}
```

### Generated round 1 (valid=False)

```sysml
package AnalysisTest {

    import ISQ::*;

    /*--------------------------------------------------------------
      Component type V : system under evaluation,
      with intrinsic mass property m.
    --------------------------------------------------------------*/
    part def V {
        attribute m : MassValue;
    }

    /*--------------------------------------------------------------
      Formal requirement specification defining the verification
      criteria that the analytical study must satisfy.
    --------------------------------------------------------------*/
    requirement def AnalysisObjective {
        doc /* The analytical study shall verify that the intrinsic mass m
               of the evaluated component satisfies the specified
               verification criteria. */
    }

    /*--------------------------------------------------------------
      AnalysisCase : evaluates subject v of type V, links the
      objective obj to the analysis result and computes v.m.
    --------------------------------------------------------------*/
    analysis def AnalysisCase {
        subject v : V;

        objective obj : AnalysisObjective;

        return result : MassValue = v.m;
    }

    /*--------------------------------------------------------------
      AnalysisPlan : higher-level study targeting subject v of
      type V, declaring its own documented verification objective
      and invoking the nested analysis case to obtain the mass.
    --------------------------------------------------------------*/
    analysis def AnalysisPlan {
        subject v : V;

        objective obj : AnalysisObjective {
            doc /* The analysis plan shall verify the mass of the evaluated
                   component by performing the nested analysis case. */
        }

        analysis analysisCase : AnalysisCase {
            subject v = v;   /* bind nested case subject to the plan subject */
        }

        return result : MassValue = analysisCase.result;
    }

    /*--------------------------------------------------------------
      System context assembly : executes analysisPlan with its
      subject parameter bound to the concrete component vv.
    --------------------------------------------------------------*/
    part analysisContext {
        part vv : V;   /* concrete component under evaluation */

        analysis analysisPlan : AnalysisPlan {
            subject v = vv;   /* bind subject parameter to concrete instance vv */
        }
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'import' expecting '}'",
    "count": 1,
    "lines": [
      3
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 1,
    "lines": [
      3
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      66
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'MassValue'.",
    "count": 3,
    "lines": [
      10,
      32,
      52
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 1,
    "lines": [
      10
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 2,
    "lines": [
      32,
      52
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 9,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 9,
    "errors_after_import": 9,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 1,
        "lines": [
          3
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 1,
        "lines": [
          3
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          66
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'MassValue'.",
        "count": 3,
        "lines": [
          10,
          32,
          52
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 1,
        "lines": [
          10
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 2,
        "lines": [
          32,
          52
        ]
      }
    ]
  }
]
```

## blind_002

### Requirement

Specify a battery-unit geometry model demonstrating external CAD shape referencing via custom metadata alongside a simplified enveloping bounding box. Define a metadata structure named ExternalShapeRef containing two mandatory single-valued string attributes: a purpose descriptor and a shape IRI locating an external geometric resource. Instantiate a battery-unit part whose shell shape is annotated with this external reference metadata, setting the purpose to 'highLoD' and the shape IRI to the STEP file path 'file:/detailed-geometry/LEMS-250W_BatteryHousing_Example.step'. Complement the detailed external shell reference with a private three-dimensional rectangular enveloping box representing the overall spatial footprint of the battery unit, dimensioned in millimeters with a length of 140 millimeters, a width of 148 millimeters, and a height of 90 millimeters.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 1,
  "usages": 11,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 2
}
```

### Reference model

```sysml
package ExternalShapeRefExample {
	private import ScalarValues::String;
	private import ShapeItems::*;
	private import ISQ::mass;
	private import SI::mm;

	metadata def ExternalShapeRef {
		doc
		/*
		 * Metadata to reference an externally defined shape.
		 */
	
		attribute purpose : String[1];
		attribute shapeIri : String[1];
	}
	
	part myBatteryUnit {
	    item :>> shape : Shell {
			metadata ExternalShapeRef {
				purpose = "highLoD";
				shapeIri = "file:/detailed-geometry/LEMS-250W_BatteryHousing_Example.step";
			}
		}		

		private item envelopingBoxBatteryUnit : Box :> envelopingShapes {
			:>> length = 140[mm];
			:>> width = 148[mm];
			:>> height = 90[mm];
		}
	}
}
```

### Generated round 1 (valid=False)

```sysml
package BatteryUnitGeometryModel {

    private import ScalarValues::String;
    private import ISQ::Length;
    private import SI::Metre;

    doc /*
     * Battery-unit geometry model demonstrating external CAD shape referencing
     * via custom metadata (high level of detail), alongside a simplified,
     * enveloping bounding box (low level of detail) representing the overall
     * spatial footprint of the battery unit.
     */;

    //--------------------------------------------------------------------------
    // Measurement unit: millimetre (1 mm = 10^-3 metre)
    //--------------------------------------------------------------------------
    unit mm :> Metre {
        doc /* Millimetre - SI unit of length, 1 mm = 0.001 m. */;
    }

    //--------------------------------------------------------------------------
    // Custom metadata structure for referencing externally managed CAD shapes
    //--------------------------------------------------------------------------
    metadata def ExternalShapeRef {
        doc /*
         * Annotates a part with a reference to an externally managed geometric
         * shape resource (e.g., a CAD STEP file) instead of an internally
         * modeled shape.
         */;

        attribute purpose : String [1] {
            doc /* Purpose / level-of-detail descriptor of the referenced shape. */;
        }

        attribute shapeIri : String [1] {
            doc /* IRI locating the external geometric shape resource. */;
        }
    }

    //--------------------------------------------------------------------------
    // Simplified enveloping bounding box (low-LoD geometry)
    //--------------------------------------------------------------------------
    part def EnvelopingBox {
        doc /*
         * Three-dimensional rectangular box enveloping the overall spatial
         * footprint of a part.
         */;

        attribute length : Length [1];
        attribute width  : Length [1];
        attribute height : Length [1];
    }

    //--------------------------------------------------------------------------
    // Battery unit with externally referenced shell shape
    //--------------------------------------------------------------------------
    part def BatteryUnit {
        doc /*
         * Battery unit whose shell shape is referenced from an external CAD
         * model at a high level of detail (highLoD), complemented by a private
         * simplified enveloping box for the overall spatial footprint.
         */;

        // External high-LoD CAD shell shape reference (metadata annotation).
        #ExternalShapeRef {
            :>> purpose  = "highLoD";
            :>> shapeIri = "file:/detailed-geometry/LEMS-250W_BatteryHousing_Example.step";
        }

        // Private enveloping box: overall spatial footprint, 140 mm x 148 mm x 90 mm.
        private part envelopingBox : EnvelopingBox [1] {
            :>> length = 140 [mm];
            :>> width  = 148 [mm];
            :>> height = 90 [mm];
        }
    }

    //--------------------------------------------------------------------------
    // Instantiation of the battery-unit part
    //--------------------------------------------------------------------------
    part batteryUnit : BatteryUnit [1];
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input ';' expecting '}'",
    "count": 2,
    "lines": [
      12,
      29
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'mm'",
    "count": 1,
    "lines": [
      17
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input ';' expecting '}'",
    "count": 3,
    "lines": [
      18,
      32,
      36
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'Metre'.",
    "count": 1,
    "lines": [
      17
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'String'.",
    "count": 2,
    "lines": [
      31,
      35
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Membership 'SI::Metre'.",
    "count": 1,
    "lines": [
      5
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Membership 'ISQ::Length'.",
    "count": 1,
    "lines": [
      4
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 2,
    "lines": [
      31,
      35
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 13,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 13,
    "errors_after_import": 13,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input ';' expecting '}'",
        "count": 2,
        "lines": [
          12,
          29
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'mm'",
        "count": 1,
        "lines": [
          17
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input ';' expecting '}'",
        "count": 3,
        "lines": [
          18,
          32,
          36
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'Metre'.",
        "count": 1,
        "lines": [
          17
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'String'.",
        "count": 2,
        "lines": [
          31,
          35
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Membership 'SI::Metre'.",
        "count": 1,
        "lines": [
          5
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Membership 'ISQ::Length'.",
        "count": 1,
        "lines": [
          4
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 2,
        "lines": [
          31,
          35
        ]
      }
    ]
  }
]
```

## blind_003

### Requirement

Specify a requirement governance and semantic metadata model named RequirementMetadataExample for tracking vehicle mass and payload objectives. Define a Goal requirement type, a nonunique goals collection, and a custom goal semantic metadata tag targeting the standard requirement element. Specify requirement 1 named vehicleMassRequirement stating that total vehicle mass shall be less than or equal to the required mass threshold. Annotate vehicleMassRequirement with StatusInfo metadata setting status to tbd, originator to Bob, owner to Mary, and a risk profile with high totalRisk, medium technicalRisk, low scheduleRisk, and medium costRisk. Finally, define a goal-tagged requirement named deliverPayload that assumes a goal-tagged payloadMassLimit constraint and requires the goal-tagged vehicleMassRequirement to be satisfied.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 2,
  "usages": 18,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 4,
  "constraints": 2,
  "attributes": 0
}
```

### Reference model

```sysml
package RequirementMetadataExample {
	private import Metaobjects::SemanticMetadata;
	private import ModelingMetadata::*;
	private import RiskMetadata::*;
	private import RiskLevelEnum::*;
	
	requirement def Goal;
	requirement goals : Goal[*] nonunique;
	metadata def goal :> SemanticMetadata {
	    :>> baseType = goals meta SysML::RequirementUsage;
	}

    requirement <'1'> vehicleMassRequirement {
        doc /* The total mass of a vehicle shall be less than or equal to the required mass. */
 
        @StatusInfo {
            status = StatusKind::tbd;
            risk {
		    	totalRisk = high;
		    	technicalRisk = medium;
		    	scheduleRisk = low;
		    	costRisk = medium;
		    }            
		    originator = "Bob";
            owner = "Mary";
        }
    }
    
    #goal requirement deliverPayload {
    	assume #goal constraint payloadMassLimit;
    	require #goal vehicleMassRequirement;
    }
    
}
```

### Generated round 1 (valid=False)

```sysml
package RequirementMetadataExample {
    import ScalarValues::*;
    import SysML::*;

    enum def StatusKind {
        tbd;
        approved;
        rejected;
    }

    enum def RiskLevel {
        high;
        medium;
        low;
    }

    metadata def RiskProfile {
        attribute totalRisk : RiskLevel;
        attribute technicalRisk : RiskLevel;
        attribute scheduleRisk : RiskLevel;
        attribute costRisk : RiskLevel;
    }

    metadata def StatusInfo {
        :> annotatedElement : SysML::Requirement;
        attribute status : StatusKind;
        attribute originator : String;
        attribute owner : String;
        attribute riskProfile : RiskProfile;
    }

    metadata def goal {
        :> annotatedElement : SysML::Requirement;
    }

    requirement def Goal;

    requirement goals[0..*] nonunique : Goal;

    @StatusInfo {
        status = StatusKind::tbd;
        originator = "Bob";
        owner = "Mary";
        riskProfile = RiskProfile {
            totalRisk = RiskLevel::high;
            technicalRisk = RiskLevel::medium;
            scheduleRisk = RiskLevel::low;
            costRisk = RiskLevel::medium;
        };
    }
    @goal
    requirement vehicleMassRequirement {
        id = "1";
        text = "Total vehicle mass shall be less than or equal to the required mass threshold.";
        attribute totalVehicleMass : Real;
        attribute requiredMassThreshold : Real;
        require constraint massConstraint {
            totalVehicleMass <= requiredMassThreshold
        }
    }

    constraint def PayloadMassLimitConstraint {
        attribute payloadMass : Real;
        attribute maxPayloadMass : Real;
        payloadMass <= maxPayloadMass
    }

    @goal
    constraint payloadMassLimit : PayloadMassLimitConstraint;

    @goal
    requirement deliverPayload {
        assume payloadMassLimit;
        require vehicleMassRequirement;
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'import' expecting '}'",
    "count": 1,
    "lines": [
      2
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 2,
    "lines": [
      2,
      3
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input ';' expecting '}'",
    "count": 1,
    "lines": [
      49
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'requirement'",
    "count": 2,
    "lines": [
      52,
      72
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'constraint'",
    "count": 1,
    "lines": [
      69
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      76
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'SysML::Requirement'.",
    "count": 2,
    "lines": [
      25,
      33
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'String'.",
    "count": 2,
    "lines": [
      27,
      28
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Real'.",
    "count": 4,
    "lines": [
      55,
      56,
      63,
      64
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 4,
    "lines": [
      25,
      33,
      42,
      43
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 7,
    "lines": [
      27,
      28,
      29,
      55,
      56,
      63,
      64
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must be a valid feature",
    "count": 1,
    "lines": [
      44
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 28,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 28,
    "errors_after_import": 28,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 1,
        "lines": [
          2
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 2,
        "lines": [
          2,
          3
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input ';' expecting '}'",
        "count": 1,
        "lines": [
          49
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'requirement'",
        "count": 2,
        "lines": [
          52,
          72
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'constraint'",
        "count": 1,
        "lines": [
          69
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          76
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'SysML::Requirement'.",
        "count": 2,
        "lines": [
          25,
          33
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'String'.",
        "count": 2,
        "lines": [
          27,
          28
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Real'.",
        "count": 4,
        "lines": [
          55,
          56,
          63,
          64
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 4,
        "lines": [
          25,
          33,
          42,
          43
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 7,
        "lines": [
          27,
          28,
          29,
          55,
          56,
          63,
          64
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must be a valid feature",
        "count": 1,
        "lines": [
          44
        ]
      }
    ]
  }
]
```

## blind_004

### Requirement

This network hardware specification models internet-connected devices, their communication attributes, and electrical characteristics. A generic device requires one or more connection attributes and exactly one electrical input attribute. Three specialized device classes refine these connectivity multiplicities. A WiFi router provides one to two wireless connections and at least one ethernet cable connection. A DSL router provides one DSL cable connection and at least one ethernet cable connection. A mobile device supports one to three wireless connections to accommodate technologies such as Bluetooth, WiFi, and cellular networks.

Each connection defines bidirectional data exchange through incoming and outgoing data elements. Wireless connections add a frequency attribute using SI frequency units, whereas cable connections add an integer wire count. Finally, the electricity attribute captures electric potential (voltage) and electric charge (ampere) units.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 9,
  "usages": 13,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 15
}
```

### Reference model

```sysml
package InternetModel_v1 {
    part def Data;
    part def Device {
        attribute connType: Connection[1.. * ];
        attribute voltageIn: Electricity[1];
    }
    part def WiFiRouter :> Device {
        attribute wirelessConnection : WirelessConnection[1..2];
        attribute ethernetConnection : CableConnection[1..*];
    }
    part def DSLRouter :> Device {
        attribute dslConnection : CableConnection[1];
        attribute ethernetConnection : CableConnection[1..*];
    }
    part def MobileDevice :> Device {
        doc /** Bluetooth, WiFi, 5G/4G ... so at least 3 wireless connections **/
        attribute wirelessConnection : WirelessConnection[1..3];
    }
    attribute def Connection {
        in item inData: Data;
        out item outData: Data;
    }
    attribute def WirelessConnection :> Connection {
        attribute frequency: SI::FrequencyUnit;
    }
    attribute def CableConnection :> Connection {
        attribute wireCount: ScalarValues::Integer;
    }
    attribute def Electricity {
        attribute voltage: ISQElectromagnetism::ElectricPotentialUnit;
        attribute ampere: ISQElectromagnetism::ElectricChargeUnit;
    }
}
```

### Generated round 1 (valid=False)

```sysml
package NetworkHardware {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    attribute def DataElement { }

    attribute def Connection {
        attribute incoming : DataElement[1];
        attribute outgoing : DataElement[1];
    }

    attribute def WirelessConnection :> Connection {
        attribute frequency : ISQ::FrequencyValue[1];
    }

    attribute def CableConnection :> Connection {
        attribute wireCount : Integer[1];
    }

    attribute def EthernetCableConnection :> CableConnection { }
    attribute def DslCableConnection :> CableConnection { }

    attribute def Electricity {
        attribute electricPotential : ISQ::ElectricPotentialValue[1];
        attribute electricCharge : ISQ::ElectricCurrentValue[1];
    }

    part def Device {
        attribute connectionAttributes : Connection[1..*];
        attribute electricalInput : Electricity[1];
    }

    part def WiFiRouter :> Device {
        attribute wirelessConnections : WirelessConnection[1..2] subsets connectionAttributes;
        attribute ethernetConnections : EthernetCableConnection[1..*] subsets connectionAttributes;
    }

    part def DSLRouter :> Device {
        attribute dslConnection : DslCableConnection[1] subsets connectionAttributes;
        attribute ethernetConnections : EthernetCableConnection[1..*] subsets connectionAttributes;
    }

    part def MobileDevice :> Device {
        attribute wirelessConnections : WirelessConnection[1..3] subsets connectionAttributes;
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'import' expecting '}'",
    "count": 1,
    "lines": [
      2
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 3,
    "lines": [
      2,
      3,
      4
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      47
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ISQ::FrequencyValue'.",
    "count": 1,
    "lines": [
      14
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Integer'.",
    "count": 1,
    "lines": [
      18
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ISQ::ElectricPotentialValue'.",
    "count": 1,
    "lines": [
      25
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ISQ::ElectricCurrentValue'.",
    "count": 1,
    "lines": [
      26
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 4,
    "lines": [
      14,
      18,
      25,
      26
    ]
  }
]
```

### Generated round 2 (valid=True)

```sysml
package NetworkHardware {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;

    attribute def DataElement { }

    attribute def Connection {
        attribute incoming : DataElement[1];
        attribute outgoing : DataElement[1];
    }

    attribute def WirelessConnection :> Connection {
        attribute frequency : FrequencyValue[1];
    }

    attribute def CableConnection :> Connection {
        attribute wireCount : Integer[1];
    }

    attribute def EthernetCableConnection :> CableConnection { }
    attribute def DslCableConnection :> CableConnection { }

    attribute def Electricity {
        attribute electricPotential : ElectricPotentialValue[1];
        attribute electricCharge : ElectricCurrentValue[1];
    }

    part def Device {
        attribute connectionAttributes : Connection[1..*];
        attribute electricalInput : Electricity[1];
    }

    part def WiFiRouter :> Device {
        attribute wirelessConnections : WirelessConnection[1..2] subsets connectionAttributes;
        attribute ethernetConnections : EthernetCableConnection[1..*] subsets connectionAttributes;
    }

    part def DSLRouter :> Device {
        attribute dslConnection : DslCableConnection[1] subsets connectionAttributes;
        attribute ethernetConnections : EthernetCableConnection[1..*] subsets connectionAttributes;
    }

    part def MobileDevice :> Device {
        attribute wirelessConnections : WirelessConnection[1..3] subsets connectionAttributes;
    }
}
```

Compiler errors:

```json
[]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 13,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 13,
    "errors_after_import": 13,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 1,
        "lines": [
          2
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 3,
        "lines": [
          2,
          3,
          4
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          47
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ISQ::FrequencyValue'.",
        "count": 1,
        "lines": [
          14
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Integer'.",
        "count": 1,
        "lines": [
          18
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ISQ::ElectricPotentialValue'.",
        "count": 1,
        "lines": [
          25
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ISQ::ElectricCurrentValue'.",
        "count": 1,
        "lines": [
          26
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 4,
        "lines": [
          14,
          18,
          25,
          26
        ]
      }
    ]
  }
]
```

## blind_005

### Requirement

The ConjugationTest architecture specifies complementary directional port pairing and structural mating across component interfaces and connectors. It introduces a base port type P and defines component B with an outbound-style port p1 of type P alongside a mating port p2 of complementary directional type P to represent opposite interface directions.

Two connection abstractions formalize this pairing: connection type A defines two port endpoints p1 and p2 of complementary types, while interface type I defines matching endpoints p1 and p2 for structured boundary linkage. Composite component B1 contains an internal subcomponent p exposing both port p1 and its mating counterpart p2. Within B1, a concrete connector a of type A and an interface instance i of type I each bind complementary endpoints p3 and p4 directly to p.p1 and p.p2.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 5,
  "usages": 15,
  "ports": 13,
  "conjugated_ports": 6,
  "connections": 3,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
package ConjugationTest {
	port def P;
	
	part def B {
		port p1: P;
		port p2: ~P;
	}
	
	connection def A {
		end port p1: P;
		end port p2: ~P;
	}
	
	interface def I {
		end p1: P;
		end p2: ~P;
	}
	
	part def B1 {
		part p {
			port p1: P;
			port p2: ~P;		
		}
	
		connection a: A {
			end port p3: P ::> p.p1;
			end port p4: ~P ::> p.p2;
		}
		interface i: I {
			end port p3: P ::> p.p1;
			end port p4: ~P ::> p.p2;
		}
	}
	
}
```

### Generated round 1 (valid=False)

```sysml
package ConjugationTest {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import NumericalFunctions::*;
    import Time::*;

    port def P;

    part def B {
        port p1 : P;
        port p2 : ~P;
    }

    connection def A {
        end port p1 : P;
        end port p2 : ~P;
    }

    interface def I {
        end port p1 : P;
        end port p2 : ~P;
    }

    part def B1 {
        part p : B;

        connection a : A {
            end p3 ::> p.p1;
            end p4 ::> p.p2;
        }

        interface i : I {
            end p3 ::> p.p1;
            end p4 ::> p.p2;
        }
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'import' expecting '}'",
    "count": 1,
    "lines": [
      2
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 5,
    "lines": [
      2,
      3,
      4,
      5,
      6
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      38
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 7,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 7,
    "errors_after_import": 7,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 1,
        "lines": [
          2
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 5,
        "lines": [
          2,
          3,
          4,
          5,
          6
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          38
        ]
      }
    ]
  }
]
```

## blind_006

### Requirement

This structural decomposition model (subclause 8.4.5 Constraining Decomposition) defines a Vehicle product architecture and two constrained configuration variants. Core component types include Vehicle, Chassis Assembly, Wheel, LugBolt, RollBar (extended by HeavyRollBar and LightRollBar), Engine, and Cylinder. The baseline vehicle comprises 1 Chassis Assembly chs (housing 0 to 1 RollBar rb and 4 Wheels w each with 6 to 10 LugBolts lb) and 1 Engine eng containing 4 to 8 Cylinders cyl.

Two refined configurations extend this baseline by tightening multiplicities. Variant vehicle model 1 narrows chs to use 0 to 1 LightRollBar for rb, fixes eng to exactly 4 cylinders, and constrains the total count of lugBolts across all four wheels to 24. Variant vehicle model 2 omits the roll bar (multiplicity 0 for rb), restricts each wheel to 6 to 7 lug bolts lb, and configures eng with 6 to 8 cylinders.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 9,
  "usages": 22,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
package 'Vehicle Decomposition - Updated' {
	doc
	/*
	 * Example from the SysML 1.6 spec, subclause 8.4.5 Constraining Decomposition,
	 * updated for usage-focused approach.
	 */
	
	// Blocks
	
	part def Vehicle;
	
	part def 'Chassis Assembly';
	
	part def Wheel;
	
	part def LugBolt;
	
	part def RollBar;
	part def HeavyRollBar :> RollBar;
	part def LightRollBar :> RollBar;
	
	part def Engine;
	
	part def Cylinder;
	
	// Parts
	
	part vehicle : Vehicle {
		part chs : 'Chassis Assembly'[1] {
			part rb : RollBar[0..1];
			part w : Wheel[4] {
				part lb : LugBolt[6..10];
			}
		}
		part eng: Engine[1] {
			part cyl : Cylinder[4..8];
		}
	}
	
	
	part 'vehicle model 1' :> vehicle {
		part redefines chs {
			part redefines rb : LightRollBar[0..1];
			part redefines w {
				part redefines lb;
			}
		}
		part redefines eng {
			part redefines cyl[4];
		}
		
		// Constrains total number of lugbolts.
		ref lugBolts[24] = chs.w.lb;
	}
	
	part 'vehicle model 2' :> vehicle {
		part redefines chs {
			part redefines rb[0];
			part redefines w {
				// Constrains number of lugbolts per wheel.
				part redefines lb[6..7];
			}
		}
		part redefines eng {
			part redefines cyl[6..8];
		}
	}
}
```

### Generated round 1 (valid=False)

```sysml
package ConstrainingDecomposition {
    private import ScalarValues::*;

    part def LugBolt;
    part def Cylinder;

    part def RollBar;
    part def HeavyRollBar :> RollBar;
    part def LightRollBar :> RollBar;

    part def Wheel {
        part lb : LugBolt [6..10];
    }

    part def ChassisAssembly {
        part rb : RollBar [0..1];
        part w : Wheel [4];
    }

    part def Engine {
        part cyl : Cylinder [4..8];
    }

    part def Vehicle {
        part chs : ChassisAssembly [1];
        part eng : Engine [1];
    }

    part def ChassisAssemblyVariant1 :> ChassisAssembly {
        part :>> rb : LightRollBar [0..1];
    }

    part def EngineVariant1 :> Engine {
        part :>> cyl : Cylinder [4];
    }

    part def VehicleVariant1 :> Vehicle {
        part :>> chs : ChassisAssemblyVariant1 [1];
        part :>> eng : EngineVariant1 [1];

        constraint lugBoltTotal {
            chs.w.lb->size() == 24
        }
    }

    part def WheelVariant2 :> Wheel {
        part :>> lb : LugBolt [6..7];
    }

    part def ChassisAssemblyVariant2 :> ChassisAssembly {
        part :>> rb : RollBar [0..0];
        part :>> w : WheelVariant2 [4];
    }

    part def EngineVariant2 :> Engine {
        part :>> cyl : Cylinder [6..8];
    }

    part def VehicleVariant2 :> Vehicle {
        part :>> chs : ChassisAssemblyVariant2 [1];
        part :>> eng : EngineVariant2 [1];
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'size'.",
    "count": 1,
    "lines": [
      42
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must invoke a behavior or a behavioral feature",
    "count": 1,
    "lines": [
      42
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 2,
    "syntax_errors_present": false,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 2,
    "errors_after_import": 2,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'size'.",
        "count": 1,
        "lines": [
          42
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must invoke a behavior or a behavioral feature",
        "count": 1,
        "lines": [
          42
        ]
      }
    ]
  }
]
```

## blind_007

### Requirement

This behavioral workflow specification models a monitored activity with concurrent execution and forced termination control. The process relies on three reusable operations: monitoring a critical activity, executing the critical activity itself, and waiting for a timeout condition.

Upon starting, the monitored activity immediately forks into two parallel branches that execute concurrently. The first branch performs the monitoring action and the critical activity operation, followed by an internal termination step. The second branch performs the timeout wait action. Both parallel paths transition directly to a shared stop step configured to terminate the enclosing monitored activity. Consequently, whether the critical task sequence finishes normally or the timeout branch elapses first, reaching the termination action halts all remaining concurrent execution within the overall workflow.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 1,
  "usages": 19,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 6,
  "requirements": 0,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
package 'Terminate Actions Example-1' {
	private import ScalarValues::Boolean;
	
	action monitorCriticalActivity;
	action criticalActivity;
	action waitForTimeOut;
	
	action def MonitoredActivity {
		first start;

		then fork;
			then performCriticalActivity;
			then waitForTimeOut;
					
		action performCriticalActivity {
			perform monitorCriticalActivity;
			
			perform criticalActivity;
			then terminate;
		}
		then stop;
		
		action waitForTimeOut;
		then stop;
				
		action stop terminate;
	}
}
```

### Generated round 1 (valid=False)

```sysml
package MonitoredActivityWorkflow {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import NumericalFunctions::*;
    private import Time::*;

    action def MonitorCriticalActivity {
        attribute monitoringInterval : Time::Duration = 1.0 [s];
        first start;
        then action monitorTask;
        then done;
    }

    action def ExecuteCriticalActivity {
        attribute criticalActivityId : String;
        attribute expectedDuration : Time::Duration = 10.0 [s];
        first start;
        then action executeCriticalTask;
        then done;
    }

    action def WaitForTimeout {
        attribute timeoutDuration : Time::Duration = 30.0 [s];
        first start;
        then action waitForTimeout;
        then done;
    }

    action def MonitoredActivity {
        attribute workflowId : String;

        action monitor : MonitorCriticalActivity;
        action critical : ExecuteCriticalActivity;
        action timeout : WaitForTimeout;

        fork parallelStart;
        merge stopEntry;

        first start then parallelStart;
        first parallelStart then monitor;
        first parallelStart then timeout;
        first monitor then critical;
        first critical then stopEntry;
        first timeout then stopEntry;
        first stopEntry then terminate;
    }

    action monitoredWorkflow : MonitoredActivity;
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'first'",
    "count": 1,
    "lines": [
      46
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'then'",
    "count": 1,
    "lines": [
      46
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      50
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Time::Duration'.",
    "count": 3,
    "lines": [
      9,
      17,
      24
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'MonitoredActivity'.",
    "count": 1,
    "lines": [
      49
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 3,
    "lines": [
      9,
      17,
      24
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An action must be typed by action definitions.",
    "count": 1,
    "lines": [
      49
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 11,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 11,
    "errors_after_import": 11,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'first'",
        "count": 1,
        "lines": [
          46
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'then'",
        "count": 1,
        "lines": [
          46
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          50
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Time::Duration'.",
        "count": 3,
        "lines": [
          9,
          17,
          24
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'MonitoredActivity'.",
        "count": 1,
        "lines": [
          49
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 3,
        "lines": [
          9,
          17,
          24
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An action must be typed by action definitions.",
        "count": 1,
        "lines": [
          49
        ]
      }
    ]
  }
]
```

## blind_008

### Requirement

This verification architecture specifies a test case and hierarchical verification plan to verify system compliance against a formal requirement. System component V defines an integer attribute m, and a concrete instance vv is created from V. A formal requirement R (carrying documentation metadata) is instantiated as r.

To validate compliance, a verification case named VerificationCase operates on a subject v of type V, establishes an objective to verify requirement type R, and evaluates a pass condition requiring that attribute m of v equals 0. A higher-level verification plan named VerificationPlan also targets subject v of type V, sets an objective to verify requirement instance r, and incorporates verificationCase. Finally, a verificationContext assembly executes verificationPlan with subject v bound directly to system instance vv so that the requirement must be satisfied.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 4,
  "usages": 13,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 6,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
package VerificationTest {

	part def V {
		m : ScalarValues::Integer;
	}
	
	part vv : V;
	
	requirement def R {
		doc /* ... */
	}
	
	requirement r : R;

	verification def VerificationCase {		
		subject v : V;	
		objective {
			verify requirement : R;
		}
		
		VerificationCases::PassIf(v.m == 0)
	}
	
	verification def VerificationPlan {
		subject v : V;
		
		objective {
			verify r;
		}
		
		verification verificationCase : VerificationCase;
	}
	
	part verificationContext {
		verification verificationPlan : VerificationPlan {
			subject v = vv;
		}
	}
}
```

### Generated round 1 (valid=False)

```sysml
package VerificationArchitecture {
    private import ScalarValues::*;

    part def V {
        attribute m : Integer;
    }

    requirement def R {
        doc /* Formal requirement R carrying documentation metadata. */
        subject target : V;
    }

    requirement r : R;

    verification case def VerificationCase {
        subject v : V;
        objective {
            verify requirement R;
        }
        assert constraint passCondition {
            v.m == 0
        }
    }

    verification case def VerificationPlan {
        subject v : V;
        objective {
            verify requirement r;
        }
        verification case verificationCase : VerificationCase;
    }

    part verificationContext {
        part vv : V;
        verification case verificationPlan : VerificationPlan;

        bind verificationPlan.v = vv;
        bind verificationPlan.verificationCase.v = vv;
        bind r.target = vv;

        satisfy r by vv;
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'case'",
    "count": 3,
    "lines": [
      15,
      25,
      35
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'verification'",
    "count": 1,
    "lines": [
      30
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      43
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'V'.",
    "count": 1,
    "lines": [
      34
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'VerificationPlan'.",
    "count": 1,
    "lines": [
      35
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'v'.",
    "count": 2,
    "lines": [
      37,
      38
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'verificationCase'.",
    "count": 1,
    "lines": [
      38
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'r'.",
    "count": 2,
    "lines": [
      39,
      41
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'target'.",
    "count": 1,
    "lines": [
      39
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A requirement verification must be in the objective of a verification case.",
    "count": 2,
    "lines": [
      18,
      28
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An occurrence, item or part must be typed by occurrence definitions.",
    "count": 1,
    "lines": [
      34
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A case must be typed by one case definition.",
    "count": 1,
    "lines": [
      35
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 3,
    "lines": [
      37,
      38,
      39
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must reference a constraint.",
    "count": 1,
    "lines": [
      41
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must reference a requirement.",
    "count": 1,
    "lines": [
      41
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 22,
    "syntax_errors_present": true,
    "probe_executed": true,
    "targeted_imports": [
      "SI"
    ],
    "errors_before_same_runtime": 22,
    "errors_after_import": 21,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'case'",
        "count": 3,
        "lines": [
          16,
          26,
          36
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'verification'",
        "count": 1,
        "lines": [
          31
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          44
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'VerificationPlan'.",
        "count": 1,
        "lines": [
          36
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'v'.",
        "count": 2,
        "lines": [
          38,
          39
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'verificationCase'.",
        "count": 1,
        "lines": [
          39
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'r'.",
        "count": 2,
        "lines": [
          40,
          42
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'target'.",
        "count": 1,
        "lines": [
          40
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A requirement verification must be in the objective of a verification case.",
        "count": 2,
        "lines": [
          19,
          29
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An occurrence, item or part must be typed by occurrence definitions.",
        "count": 1,
        "lines": [
          35
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'self' from DataValue, Part",
        "count": 5,
        "lines": [
          35,
          38,
          39,
          40,
          42
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A case must be typed by one case definition.",
        "count": 1,
        "lines": [
          36
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 3,
        "lines": [
          38,
          39,
          40
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must reference a requirement.",
        "count": 1,
        "lines": [
          42
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must reference a constraint.",
        "count": 1,
        "lines": [
          42
        ]
      }
    ]
  }
]
```

## blind_009

### Requirement

Specify a modular system architecture model named CircularImport that organizes mutually referencing component libraries and validates transitive visibility across them. Within CircularImport, define two peer namespaces, P1 and P2, that establish bidirectional public visibility to each other. Library P1 defines component type A while exposing all definitions from P2, and library P2 defines component type B while exposing all definitions from P1. Include two verification namespaces, Test1 and Test2, where Test1 draws visibility from P1 and Test2 draws visibility from P2. Each instantiates a component x typed as A and a component y typed as B. Additionally, at the top level of CircularImport, instantiate component x typed by P1's A and component y typed by B accessed transitively through P1, confirming that circular cross-library references resolve cleanly.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 2,
  "usages": 6,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
package CircularImport {

	package P1 {
		public import P2::*;
		part def A;
	}
	package P2 {
		public import P1::*;
		part def B;
	}
	package Test1 {
		public import P1::*;
		part x: A;
		part y: B;
	}
	package Test2 {
		public import P2::*;
		part x: A;
		part y: B;
	}
	
	part x: P1::A;
	
	// The following should not fail.
	part y: P1::B;
	
}
```

### Generated round 1 (valid=False)

```sysml
package CircularImport {

    // ============================================================
    // CircularImport : modular system architecture organizing
    // mutually referencing component libraries, validating
    // transitive visibility across circular public imports.
    // ============================================================

    // ------------------------------------------------------------
    // Peer library P1
    // - defines component type A
    // - exposes all definitions from P2 (bidirectional visibility)
    // ------------------------------------------------------------
    package P1 {
        public import P2::*;

        part def A;
    }

    // ------------------------------------------------------------
    // Peer library P2
    // - defines component type B
    // - exposes all definitions from P1 (bidirectional visibility)
    // ------------------------------------------------------------
    package P2 {
        public import P1::*;

        part def B;
    }

    // ------------------------------------------------------------
    // Verification namespace Test1 : draws visibility from P1
    // ------------------------------------------------------------
    package Test1 {
        import P1::*;

        part x : A;  // A defined directly in P1
        part y : B;  // B visible transitively through P1 -> P2
    }

    // ------------------------------------------------------------
    // Verification namespace Test2 : draws visibility from P2
    // ------------------------------------------------------------
    package Test2 {
        import P2::*;

        part x : A;  // A visible transitively through P2 -> P1
        part y : B;  // B defined directly in P2
    }

    // ------------------------------------------------------------
    // Top-level instantiation within CircularImport
    // confirming circular cross-library references resolve cleanly.
    // ------------------------------------------------------------
    part x : P1::A;  // A accessed directly through P1
    part y : P1::B;  // B accessed transitively through P1's exposure of P2
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'import' expecting '}'",
    "count": 2,
    "lines": [
      35,
      45
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 2,
    "lines": [
      35,
      45
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at '}'",
    "count": 1,
    "lines": [
      49
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'A'.",
    "count": 2,
    "lines": [
      37,
      47
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'B'.",
    "count": 2,
    "lines": [
      38,
      48
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 2,
    "lines": [
      14,
      35
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An occurrence, item or part must be typed by occurrence definitions.",
    "count": 4,
    "lines": [
      37,
      38,
      47,
      48
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 13,
    "syntax_errors_present": true,
    "probe_executed": true,
    "targeted_imports": [
      "SI"
    ],
    "errors_before_same_runtime": 13,
    "errors_after_import": 9,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 2,
        "lines": [
          36,
          46
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 2,
        "lines": [
          36,
          46
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at '}'",
        "count": 1,
        "lines": [
          50
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 2,
        "lines": [
          15,
          36
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An occurrence, item or part must be typed by occurrence definitions.",
        "count": 4,
        "lines": [
          38,
          39,
          48,
          49
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'self' from DataValue, Part",
        "count": 4,
        "lines": [
          38,
          39,
          48,
          49
        ]
      }
    ]
  }
]
```

## blind_010

### Requirement

Specify a vehicle mass requirement derivation model named VehicleRequirementDerivation linking structural mass properties to derived subsystem limits. Define a vehicle component carrying an ISQ mass attribute and decomposing into two subcomponents, chassis and engine, each also carrying an ISQ mass attribute. Define a reusable requirement type named MassRequirement whose subject is a mass quantity, paired with a massLimit threshold attribute and a required constraint stating that mass must be less than or equal to massLimit. Instantiate three requirements from MassRequirement: vehicleMassRequirement bound to vehicle.mass, chassisMassRequirement bound to vehicle.chassis.mass, and engineMassRequirement bound to vehicle.engine.mass. Finally, establish a derivation connection linking vehicleMassRequirement as the original parent requirement to both chassisMassRequirement and engineMassRequirement as derived subsystem requirements.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 1,
  "usages": 23,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 3,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 4,
  "constraints": 1,
  "attributes": 4
}
```

### Reference model

```sysml
package VehicleRequirementDerivation {
	private import RequirementDerivation::*;
	
	part vehicle {
		attribute mass :> ISQ::mass;
		
		part chassis {
			attribute mass :> ISQ::mass;
		}
		
		part engine {
			attribute mass :> ISQ::mass;
		}
	}
	
	requirement def MassRequirement {
		subject mass :> ISQ::mass;
		attribute massLimit :> ISQ::mass;
		require constraint { mass <= massLimit }
	}
	
	requirement vehicleMassRequirement : MassRequirement {
		subject :>> mass = vehicle.mass;
	}
	
	requirement chassisMassRequirement : MassRequirement {
		subject :>> mass = vehicle.chassis.mass;
	}
	
	requirement engineMassRequirement : MassRequirement {
		subject :>> mass = vehicle.engine.mass;
	}
	
	#derivation connection {
		end #original ::> vehicleMassRequirement;
		end #derive ::> chassisMassRequirement;
		end #derive ::> engineMassRequirement;
	}
	
}
```

### Generated round 1 (valid=False)

```sysml
package VehicleRequirementDerivation {
    private import ISQ::*;

    part def Chassis {
        attribute mass : MassValue;
    }

    part def Engine {
        attribute mass : MassValue;
    }

    part def Vehicle {
        attribute mass : MassValue;
        part chassis : Chassis;
        part engine : Engine;
    }

    requirement def MassRequirement {
        subject mass : MassValue;
        attribute massLimit : MassValue;
        require constraint { mass <= massLimit }
    }

    part vehicle : Vehicle;

    requirement vehicleMassRequirement : MassRequirement {
        subject mass = vehicle.mass;
    }

    requirement chassisMassRequirement : MassRequirement {
        subject mass = vehicle.chassis.mass;
    }

    requirement engineMassRequirement : MassRequirement {
        subject mass = vehicle.engine.mass;
    }

    derive chassisMassRequirement from vehicleMassRequirement;
    derive engineMassRequirement from vehicleMassRequirement;
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'chassisMassRequirement'",
    "count": 1,
    "lines": [
      38
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'from'",
    "count": 2,
    "lines": [
      38,
      39
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'engineMassRequirement'",
    "count": 1,
    "lines": [
      39
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 9,
    "lines": [
      26,
      30,
      34,
      38,
      39
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 4,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 4,
    "errors_after_import": 4,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'chassisMassRequirement'",
        "count": 1,
        "lines": [
          38
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'from'",
        "count": 2,
        "lines": [
          38,
          39
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'engineMassRequirement'",
        "count": 1,
        "lines": [
          39
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 9,
        "lines": [
          26,
          30,
          34,
          38,
          39
        ]
      }
    ]
  }
]
```

## blind_011

### Requirement

The ControlNodeTest behavioral specification models a concurrent execution sequence coordinated by join, fork, and merge control nodes with explicit data flows. The workflow begins with two parallel prerequisite steps, action A1 and action A2, where A2 generates an output parameter a. Both A1 and A2 synchronize at join node J, ensuring completion before execution proceeds.

Immediately following join J, control passes to fork node F, which accepts input parameter a via a direct data flow from A2.a and splits execution into two concurrent branches targeting actions B1 and B2. Two parallel flows transfer F.b1 to input b of action B1 and F.b2 to input b of action B2. Upon completing their respective operations, both B1 and B2 converge at a final merge node M to unify the control path.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 1,
  "usages": 32,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 3,
  "states": 0,
  "transitions": 0,
  "actions": 5,
  "requirements": 0,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
action def ControlNodeTest {
	action A1;
	then J;
	
	action A2 {
	    out a;
	}
	then J;
	
	flow A2.a to F.a;
	
	join J;
	then fork F {
	    in a;
	    out b1;
	    out b2;
	}
	then B1;
	then B2;
	
	flow F.b1 to B1.b;
	flow F.b2 to B2.b;
		
	action B1 {
	    in b;
	}
	then M;
	
	action B2 {
	    in b;
	}
	then M; 
	
	merge M;
}
```

### Generated round 1 (valid=False)

```sysml
package ControlNodeTestModel {
    action def ControlNodeTest {
        action A1;
        action A2 {
            out a;
        }

        join J;
        fork F {
            in a;
            out b1;
            out b2;
        }

        action B1 {
            in b;
        }
        action B2 {
            in b;
        }

        merge M;

        succession A1 then J;
        succession A2 then J;
        succession J then F;
        succession F then B1;
        succession F then B2;
        succession B1 then M;
        succession B2 then M;

        flow from A2.a to F.a;
        flow from F.b1 to B1.b;
        flow from F.b2 to B2.b;
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'succession'",
    "count": 1,
    "lines": [
      24
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'then'",
    "count": 1,
    "lines": [
      24
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'then' expecting 'first'",
    "count": 6,
    "lines": [
      25,
      26,
      27,
      28,
      29,
      30
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      36
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'a'.",
    "count": 2,
    "lines": [
      32
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'b1'.",
    "count": 1,
    "lines": [
      33
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'b'.",
    "count": 2,
    "lines": [
      33,
      34
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'b2'.",
    "count": 1,
    "lines": [
      34
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 12,
    "lines": [
      24,
      25,
      26,
      27,
      28,
      29,
      30
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must have at least two related elements",
    "count": 6,
    "lines": [
      25,
      26,
      27,
      28,
      29,
      30
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 21,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 21,
    "errors_after_import": 21,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'succession'",
        "count": 1,
        "lines": [
          24
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'then'",
        "count": 1,
        "lines": [
          24
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'then' expecting 'first'",
        "count": 6,
        "lines": [
          25,
          26,
          27,
          28,
          29,
          30
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          36
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'a'.",
        "count": 2,
        "lines": [
          32
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'b1'.",
        "count": 1,
        "lines": [
          33
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'b'.",
        "count": 2,
        "lines": [
          33,
          34
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'b2'.",
        "count": 1,
        "lines": [
          34
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 12,
        "lines": [
          24,
          25,
          26,
          27,
          28,
          29,
          30
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must have at least two related elements",
        "count": 6,
        "lines": [
          25,
          26,
          27,
          28,
          29,
          30
        ]
      }
    ]
  }
]
```

## blind_012

### Requirement

This specification defines a lawnmower assembly, its engine subcomponents, physical attributes, force ports, and grass-cutting operation. The lawnmower comprises a 190-mass engine, a 24-diameter 5-mass blade, a blue 50-mass deck, a handle, and four wheels with 5-diameter 2-width 4-mass rims and standard-tread 5-mass tires. Structural connections join engine to deck and blade, deck to handle, and four pins mounting each wheel to the deck. Behaviorally, the cutgrass action performs a three-step sequence: start engine, push mower, and shutoff mower.

The iron engine (minimum operating temperature 0) contains a 1-diameter 3-mass piston, connecting rod, 5-mass crankshaft, 2-mass crankshaft bearing, and 6-mass engine block. Five directional connectors link mating output and input force ports in a closed loop from piston through connecting rod, crankshaft, and bearing to the block and back. The connecting rod offers two length-2 bolt variants: 2.5-mass steel and 2.0-mass aluminum.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 12,
  "usages": 100,
  "ports": 11,
  "conjugated_ports": 5,
  "connections": 24,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 4,
  "requirements": 0,
  "constraints": 0,
  "attributes": 27
}
```

### Reference model

```sysml
package lawnmowerPackage {

item def Force;
attribute def EngineMass;
attribute def DeckMass;



part lawnmower {
    doc /*This is the lawnmower model A assembly */
        
    action cutgrass {
        first start;
        then action 'Start Engine';
        then action 'Push mower';
        then action 'Shutoff mower';
        then done;
    }
    part engine : Engine {
        doc /*This is the engine usage */
        attribute redefines engineMass = 190;
    }
    part blade : Blade;
    part deck : Deck {
        attribute redefines deckMass = 50;
    }
    part frontLeftWheel[1] : Wheel;
    part frontRightWheel[1] : Wheel;
    part rearLeftWheel[1] : Wheel;
    part rearRightWheel[1] : Wheel;
    part handle;
    
    connect engine to deck;
    connect engine to blade;
    connection frontLeftPin connect deck to frontLeftWheel;
    connection frontRightPin connect deck to frontRightWheel;
    connection rearLeftPin connect deck to rearLeftWheel;
    connection rearRightPin connect deck to rearRightWheel;
    connect deck to handle;
}

port def ForcePort {
    out force : Force;
}

part def Engine {
    doc /*This is the Engine definition*/
    attribute engineMass : EngineMass;
    attribute BlockMaterial = "Iron";
    attribute MinimumOperatingTemp = 0;
    part piston : Piston {
        port pistonPort : ForcePort;
        port cylinderPort : ~ForcePort;
    }
    part connectingRod : ConnectingRod {
        port connectingRodPort : ~ForcePort;
        port connectingRodCrankPort : ForcePort;
    }
    part crankshaft {
        attribute Mass = 5;
        port crankshaftPort : ~ForcePort;
        port crankshaftBearingPort : ForcePort;
    }
    part crankshaftBearing {
        attribute Mass = 2;
        port bearingPort : ~ForcePort;
        port bearingBlockPort : ForcePort;
    }
    part engineBlock {
        attribute Mass = 6;
        port engineBlockPort : ~ForcePort;
        port cylinderPort : ForcePort;
    }
    
        

    connection e1 connect piston.pistonPort to connectingRod.connectingRodPort;
    connection e2 connect connectingRod.connectingRodCrankPort to crankshaft.crankshaftPort;
    connection e3 connect crankshaft.crankshaftBearingPort to crankshaftBearing.bearingPort;
    connection e4 connect crankshaftBearing.bearingBlockPort to engineBlock.engineBlockPort;
    connection e5 connect engineBlock.cylinderPort to piston.cylinderPort;
}

part def Wheel {
        part rim : Rim;
        part tire : Tire;
}

part def Rim {
    attribute Diameter = 5;
    attribute Width = 2;
    attribute Mass = 4;
}

part def Tire {
    attribute Tread = "standard";
    attribute Mass = 5;
}

part def Blade {
    attribute Diameter = 24;
    attribute Mass = 5;
}

part def Deck {
    attribute Color = "Blue";
    attribute deckMass : DeckMass;
}

part def ConnectingRod {
    variation part rodBolt[2] {
    variant part rodBoltA {
        attribute Mass = 2.5;
        attribute Length = 2;
        attribute Material = "Steel";
    }
    variant part rodBoltB {  
        attribute Mass = 2.0;
        attribute Length = 2;
        attribute Material = "Aluminum";
    }
    }
}

part def Piston {
    attribute Diameter = 1;
    attribute Mass = 3;
}
/*
requirement <'REQ-1234'> EngineTotalMass {
    subject engineMass :>> lawnmower.engine;        
    assert constraint {
            engine.engineMass <= 200;
        }
} */
}
```

### Generated round 1 (valid=False)

```sysml
package LawnmowerModel {
    doc
    /*
     * Complete model of a lawnmower assembly: structure (engine, blade, deck,
     * handle, four wheels with rims and tires, four mounting pins), engine
     * internals (piston, connecting rod with bolt variants, crankshaft,
     * crankshaft bearing, engine block), directional force-port interfaces
     * forming a closed loop, the cutgrass behavior sequence, operating states,
     * and the requirements derived from the specification.
     */

    private import ScalarValues::*;

    package LawnmowerValueDefinitions {
        private import ScalarValues::*;

        attribute def MassValue :> Real;
        attribute def DiameterValue :> Real;
        attribute def WidthValue :> Real;
        attribute def LengthValue :> Real;
        attribute def TemperatureValue :> Real;
        attribute def ForceMagnitudeValue :> Real;

        enumeration def ColorValue {
            enum blue;
        }

        enumeration def MaterialValue {
            enum iron;
            enum steel;
            enum aluminum;
        }

        enumeration def TreadPatternValue {
            enum standardTread;
        }
    }

    package LawnmowerInterfaceDefinitions {
        private import ScalarValues::*;
        private import LawnmowerValueDefinitions::*;

        item def Force {
            attribute magnitude : ForceMagnitudeValue;
        }

        port def ForceOutputPort {
            out item forceOut : Force;
        }

        port def ForceInputPort {
            in item forceIn : Force;
        }

        interface def ForceTransferInterface {
            doc /* Directional transfer of force from an output force port to a mating input force port. */
            end port sourcePort : ForceOutputPort;
            end port targetPort : ForceInputPort;
            flow forceTransfer of Force from sourcePort.forceOut to targetPort.forceIn;
        }
    }

    package LawnmowerStates {
        private import ScalarValues::*;

        attribute def StartEngineSignal;
        attribute def PushMowerSignal;
        attribute def ShutoffMowerSignal;

        state def LawnmowerOperatingStates {
            doc /* Off -> running (start engine) -> cutting (push mower) -> off (shutoff mower). */

            entry; then off;

            state off;
            state running;
            state cutting;

            transition startEngineTransition
                first off
                accept startSignal : StartEngineSignal
                then running;

            transition pushMowerTransition
                first running
                accept pushSignal : PushMowerSignal
                then cutting;

            transition shutoffWhileCutting
                first cutting
                accept shutoffCuttingSignal : ShutoffMowerSignal
                then off;

            transition shutoffWhileRunning
                first running
                accept shutoffRunningSignal : ShutoffMowerSignal
                then off;
        }
    }

    package LawnmowerStructure {
        private import ScalarValues::*;
        private import LawnmowerValueDefinitions::*;
        private import LawnmowerInterfaceDefinitions::*;
        private import LawnmowerStates::*;

        abstract part def MechanicalComponent {
            attribute mass : MassValue;
        }

        connection def StructuralJoint {
            end part memberA : MechanicalComponent;
            end part memberB : MechanicalComponent;
        }

        connection def WheelMountingJoint {
            doc /* A pin mounts one wheel to the deck. */
            end part mountingPin : Pin;
            end part mountedWheel : Wheel;
            end part mountingDeck : Deck;
        }

        // ---------------- Engine internals ----------------

        part def Piston :> MechanicalComponent {
            attribute diameter : DiameterValue = 1.0;
            attribute :>> mass = 3.0;
            port forceIn : ForceInputPort;
            port forceOut : ForceOutputPort;
        }

        abstract part def Bolt :> MechanicalComponent {
            attribute length : LengthValue = 2.0;
            attribute material : MaterialValue;
        }

        part def SteelBolt :> Bolt {
            attribute :>> mass = 2.5;
            attribute :>> material = MaterialValue::steel;
        }

        part def AluminumBolt :> Bolt {
            attribute :>> mass = 2.0;
            attribute :>> material = MaterialValue::aluminum;
        }

        part def ConnectingRod :> MechanicalComponent {
            port forceIn : ForceInputPort;
            port forceOut : ForceOutputPort;

            variation part bolt : Bolt[1] {
                doc /* Two length-2 bolt variants are offered for the connecting rod. */
                variant part steelBolt : SteelBolt;
                variant part aluminumBolt : AluminumBolt;
            }
        }

        part def Crankshaft :> MechanicalComponent {
            attribute :>> mass = 5.0;
            port forceIn : ForceInputPort;
            port forceOut : ForceOutputPort;
        }

        part def CrankshaftBearing :> MechanicalComponent {
            attribute :>> mass = 2.0;
            port forceIn : ForceInputPort;
            port forceOut : ForceOutputPort;
        }

        part def EngineBlock :> MechanicalComponent {
            attribute :>> mass = 6.0;
            port forceIn : ForceInputPort;
            port forceOut : ForceOutputPort;
        }

        part def Engine :> MechanicalComponent {
            attribute :>> mass = 190.0;
            attribute material : MaterialValue = MaterialValue::iron;
            attribute minOperatingTemperature : TemperatureValue = 0.0;

            part piston : Piston[1];
            part connectingRod : ConnectingRod[1];
            part crankshaft : Crankshaft[1];
            part crankshaftBearing : CrankshaftBearing[1];
            part engineBlock : EngineBlock[1];

            // Five directional connectors: closed force loop
            interface pistonToConnectingRod : ForceTransferInterface
                connect piston.forceOut to connectingRod.forceIn;

            interface connectingRodToCrankshaft : ForceTransferInterface
                connect connectingRod.forceOut to crankshaft.forceIn;

            interface crankshaftToBearing : ForceTransferInterface
                connect crankshaft.forceOut to crankshaftBearing.forceIn;

            interface bearingToBlock : ForceTransferInterface
                connect crankshaftBearing.forceOut to engineBlock.forceIn;

            interface blockToPiston : ForceTransferInterface
                connect engineBlock.forceOut to piston.forceIn;

            constraint operatingTemperatureLimit {
                minOperatingTemperature >= 0.0
            }
        }

        // ---------------- Lawnmower components ----------------

        part def Blade :> MechanicalComponent {
            attribute diameter : DiameterValue = 24.0;
            attribute :>> mass = 5.0;
        }

        part def Deck :> MechanicalComponent {
            attribute color : ColorValue = ColorValue::blue;
            attribute :>> mass = 50.0;
        }

        part def Handle :> MechanicalComponent;

        part def Pin :> MechanicalComponent;

        part def Rim :> MechanicalComponent {
            attribute diameter : DiameterValue = 5.0;
            attribute width : WidthValue = 2.0;
            attribute :>> mass = 4.0;
        }

        part def Tire :> MechanicalComponent {
            attribute tread : TreadPatternValue = TreadPatternValue::standardTread;
            attribute :>> mass = 5.0;
        }

        part def Wheel :> MechanicalComponent {
            part rim : Rim[1];
            part tire : Tire[1];

            connection rimToTire : StructuralJoint connect rim to tire;
        }

        part def Lawnmower :> MechanicalComponent {
            part engine : Engine[1];
            part blade : Blade[1];
            part deck : Deck[1];
            part handle : Handle[1];
            part wheel : Wheel[4];
            part pin : Pin[4];

            connection engineToDeck : StructuralJoint connect engine to deck;
            connection engineToBlade : StructuralJoint connect engine to blade;
            connection deckToHandle : StructuralJoint connect deck to handle;

            connection wheelMount1 : WheelMountingJoint connect (pin[1], wheel[1], deck);
            connection wheelMount2 : WheelMountingJoint connect (pin[2], wheel[2], deck);
            connection wheelMount3 : WheelMountingJoint connect (pin[3], wheel[3], deck);
            connection wheelMount4 : WheelMountingJoint connect (pin[4], wheel[4], deck);

            exhibit state operatingStates : LawnmowerOperatingStates;
        }
    }

    package LawnmowerBehavior {
        private import ScalarValues::*;
        private import LawnmowerStructure::*;
        private import LawnmowerStates::*;

        action def StartEngine {
            in part targetEngine : Engine;
        }

        action def PushMower {
            in part targetMower : Lawnmower;
        }

        action def ShutoffMower {
            in part targetMower : Lawnmower;
        }

        action def CutGrass {
            doc /* Three-step sequence: start engine, push mower, shutoff mower. */
            in part targetMower : Lawnmower;

            action startEngine : StartEngine {
                in part :>> targetEngine = targetMower.engine;
            }

            action pushMower : PushMower {
                in part :>> targetMower = CutGrass::targetMower;
            }

            action shutoffMower : ShutoffMower {
                in part :>> targetMower = CutGrass::targetMower;
            }

            first start;
            then startEngine;
            then pushMower;
            then shutoffMower;
            then done;
        }

        action def LawnmowerOperation {
            in part targetMower : Lawnmower;
            perform action cutgrass : CutGrass {
                in part :>> targetMower = LawnmowerOperation::targetMower;
            }
        }
    }

    package LawnmowerRequirements {
        private import ScalarValues::*;
        private import LawnmowerValueDefinitions::*;
        private import LawnmowerStructure::*;
        private import LawnmowerBehavior::*;

        requirement def EngineRequirement {
            doc /* The engine shall be iron, have mass 190, and minimum operating temperature 0. */
            subject engine : Engine;
            attribute requiredMass : MassValue = 190.0;
            attribute requiredMinOperatingTemperature : TemperatureValue = 0.0;
            require constraint { engine.mass == requiredMass }
            require constraint { engine.material == MaterialValue::iron }
            require constraint { engine.minOperatingTemperature == requiredMinOperatingTemperature }
        }

        requirement def PistonRequirement {
            subject piston : Piston;
            require constraint { piston.diameter == 1.0 }
            require constraint { piston.mass == 3.0 }
        }

        requirement def ConnectingRodBoltRequirement {
            doc /* The connecting rod shall offer a length-2 steel bolt of mass 2.5 and a length-2 aluminum bolt of mass 2.0. */
            subject rod : ConnectingRod;
            require constraint { rod.bolt.length == 2.0 }
            require constraint {
                (rod.bolt.material == MaterialValue::steel and rod.bolt.mass == 2.5) or
                (rod.bolt.material == MaterialValue::aluminum and rod.bolt.mass == 2.0)
            }
        }

        requirement def CrankshaftRequirement {
            subject crankshaft : Crankshaft;
            require constraint { crankshaft.mass == 5.0 }
        }

        requirement def CrankshaftBearingRequirement {
            subject bearing : CrankshaftBearing;
            require constraint { bearing.mass == 2.0 }
        }

        requirement def EngineBlockRequirement {
            subject block : EngineBlock;
            require constraint { block.mass == 6.0 }
        }

        requirement def EngineForceLoopRequirement {
            doc
            /*
             * Five directional connectors shall link mating output and input force ports
             * in a closed loop: piston -> connecting rod -> crankshaft -> crankshaft bearing
             * -> engine block -> piston.
             */
            subject engine : Engine;
            require constraint { engine.piston.forceOut.magnitude >= 0.0 }
        }

        requirement def BladeRequirement {
            subject blade : Blade;
            require constraint { blade.diameter == 24.0 }
            require constraint { blade.mass == 5.0 }
        }

        requirement def DeckRequirement {
            subject deck : Deck;
            require constraint { deck.color == ColorValue::blue }
            require constraint { deck.mass == 50.0 }
        }

        requirement def WheelRequirement {
            subject wheel : Wheel;
            require constraint { wheel.rim.diameter == 5.0 }
            require constraint { wheel.rim.width == 2.0 }
            require constraint { wheel.rim.mass == 4.0 }
            require constraint { wheel.tire.tread == TreadPatternValue::standardTread }
            require constraint { wheel.tire.mass == 5.0 }
        }

        requirement def LawnmowerConfigurationRequirement {
            doc
            /*
             * The lawnmower shall comprise one engine, one blade, one deck, one handle,
             * four wheels and four pins; each wheel is mounted to the deck by one pin.
             * Engine is joined to deck and blade; deck is joined to handle.
             */
            subject mower : Lawnmower;
            require constraint { mower.engine.mass == 190.0 }
            require constraint { mower.deck.mass == 50.0 }
        }

        requirement def CutGrassSequenceRequirement {
            doc /* cutgrass shall execute startEngine, then pushMower, then shutoffMower. */
            subject cutGrassAction : CutGrass;
        }

        requirement engineRequirement : EngineRequirement;
        requirement pistonRequirement : PistonRequirement;
        requirement connectingRodBoltRequirement : ConnectingRodBoltRequirement;
        requirement crankshaftRequirement : CrankshaftRequirement;
        requirement crankshaftBearingRequirement : CrankshaftBearingRequirement;
        requirement engineBlockRequirement : EngineBlockRequirement;
        requirement engineForceLoopRequirement : EngineForceLoopRequirement;
        requirement bladeRequirement : BladeRequirement;
        requirement deckRequirement : DeckRequirement;
        requirement wheelRequirement : WheelRequirement;
        requirement lawnmowerConfigurationRequirement : LawnmowerConfigurationRequirement;
        requirement cutGrassSequenceRequirement : CutGrassSequenceRequirement;
    }

    package LawnmowerSystem {
        private import ScalarValues::*;
        private import LawnmowerValueDefinitions::*;
        private import LawnmowerInterfaceDefinitions::*;
        private import LawnmowerStructure::*;
        private import LawnmowerStates::*;
        private import LawnmowerBehavior::*;
        private import LawnmowerRequirements::*;

        part def LawnmowerOperatingContext {
            part mower : Lawnmower[1];

            perform action cutgrass : CutGrass {
                in part :>> targetMower = mower;
            }

            perform action operation : LawnmowerOperation {
                in part :>> targetMower = mower;
            }
        }

        part lawnmowerOperatingContext : LawnmowerOperatingContext;

        satisfy engineRequirement by lawnmowerOperatingContext.mower.engine;
        satisfy pistonRequirement by lawnmowerOperatingContext.mower.engine.piston;
        satisfy connectingRodBoltRequirement by lawnmowerOperatingContext.mower.engine.connectingRod;
        satisfy crankshaftRequirement by lawnmowerOperatingContext.mower.engine.crankshaft;
        satisfy crankshaftBearingRequirement by lawnmowerOperatingContext.mower.engine.crankshaftBearing;
        satisfy engineBlockRequirement by lawnmowerOperatingContext.mower.engine.engineBlock;
        satisfy engineForceLoopRequirement by lawnmowerOperatingContext.mower.engine;
        satisfy bladeRequirement by lawnmowerOperatingContext.mower.blade;
        satisfy deckRequirement by lawnmowerOperatingContext.mower.deck;
        satisfy wheelRequirement by lawnmowerOperatingContext.mower.wheel;
        satisfy lawnmowerConfigurationRequirement by lawnmowerOperatingContext.mower;
        satisfy cutGrassSequenceRequirement by lawnmowerOperatingContext.cutgrass;
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'def'",
    "count": 3,
    "lines": [
      24,
      28,
      34
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing ',' at '['",
    "count": 4,
    "lines": [
      254,
      255,
      256,
      257
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input ','",
    "count": 4,
    "lines": [
      254,
      255,
      256,
      257
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input '[' expecting ')'",
    "count": 4,
    "lines": [
      254,
      255,
      256,
      257
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input ')'",
    "count": 4,
    "lines": [
      254,
      255,
      256,
      257
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'magnitude'.",
    "count": 1,
    "lines": [
      366
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 8,
    "lines": [
      24,
      28,
      34,
      245,
      254,
      255,
      256,
      257
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An enumeration must be typed by one enumeration definition.",
    "count": 5,
    "lines": [
      25,
      29,
      30,
      31,
      35
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 6,
    "lines": [
      134,
      139,
      144,
      178,
      216,
      231
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must be an accessible feature (use dot notation for nesting)",
    "count": 10,
    "lines": [
      139,
      144,
      178,
      216,
      231,
      323,
      338,
      339,
      377,
      386
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 10,
    "lines": [
      139,
      144,
      178,
      216,
      231,
      323,
      338,
      339,
      377,
      386
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'deck' from Lawnmower, Lawnmower, Lawnmower, Lawnmower, Lawnmower",
    "count": 22,
    "lines": [
      273,
      277,
      282,
      285,
      289,
      293,
      304,
      306,
      397,
      398,
      399,
      431,
      434,
      438,
      454
    ]
  }
]
```

### Generated round 2 (valid=True)

```sysml
package LawnmowerModel {
    doc
    /*
     * Complete model of a lawnmower assembly: structure (engine, blade, deck,
     * handle, four wheels with rims and tires, four mounting pins), engine
     * internals (piston, connecting rod with bolt variants, crankshaft,
     * crankshaft bearing, engine block), directional force-port interfaces
     * forming a closed loop, the cutgrass behavior sequence, operating states,
     * and the requirements derived from the specification.
     */

    private import ScalarValues::*;

    package LawnmowerValueDefinitions {
        private import ScalarValues::*;

        attribute def MassValue :> Real;
        attribute def DiameterValue :> Real;
        attribute def WidthValue :> Real;
        attribute def LengthValue :> Real;
        attribute def TemperatureValue :> Real;
        attribute def ForceMagnitudeValue :> Real;

        enum def ColorValue {
            enum blue;
        }

        enum def MaterialValue {
            enum iron;
            enum steel;
            enum aluminum;
        }

        enum def TreadPatternValue {
            enum standardTread;
        }
    }

    package LawnmowerInterfaceDefinitions {
        private import ScalarValues::*;
        private import LawnmowerValueDefinitions::*;

        item def Force {
            attribute magnitude : ForceMagnitudeValue;
        }

        port def ForceOutputPort {
            out item force : Force;
        }

        port def ForceInputPort {
            in item force : Force;
        }

        interface def ForceTransferInterface {
            doc /* Directional transfer of force from an output force port to a mating input force port. */
            end port sourcePort : ForceOutputPort;
            end port targetPort : ForceInputPort;
            flow forceTransfer of Force from sourcePort.force to targetPort.force;
        }
    }

    package LawnmowerStates {
        private import ScalarValues::*;

        attribute def StartEngineSignal;
        attribute def PushMowerSignal;
        attribute def ShutoffMowerSignal;

        state def LawnmowerOperatingStates {
            doc /* Off -> running (start engine) -> cutting (push mower) -> off (shutoff mower). */

            entry; then off;

            state off;
            state running;
            state cutting;

            transition startEngineTransition
                first off
                accept startSignal : StartEngineSignal
                then running;

            transition pushMowerTransition
                first running
                accept pushSignal : PushMowerSignal
                then cutting;

            transition shutoffWhileCutting
                first cutting
                accept shutoffCuttingSignal : ShutoffMowerSignal
                then off;

            transition shutoffWhileRunning
                first running
                accept shutoffRunningSignal : ShutoffMowerSignal
                then off;
        }
    }

    package LawnmowerStructure {
        private import ScalarValues::*;
        private import LawnmowerValueDefinitions::*;
        private import LawnmowerInterfaceDefinitions::*;
        private import LawnmowerStates::*;

        abstract part def MechanicalComponent {
            attribute mass : MassValue;
        }

        connection def StructuralJoint {
            end part memberA : MechanicalComponent;
            end part memberB : MechanicalComponent;
        }

        connection def WheelMountingJoint {
            doc /* A pin mounts one wheel to the deck. */
            end part mountingPin : Pin;
            end part mountedWheel : Wheel;
            end part mountingDeck : Deck;
        }

        // ---------------- Engine internals ----------------

        part def Piston :> MechanicalComponent {
            attribute diameter : DiameterValue = 1.0;
            attribute :>> mass = 3.0;
            port forceIn : ForceInputPort;
            port forceOut : ForceOutputPort;
        }

        abstract part def Bolt :> MechanicalComponent {
            attribute length : LengthValue = 2.0;
            attribute material : MaterialValue;
        }

        part def SteelBolt :> Bolt {
            attribute :>> mass = 2.5;
            attribute :>> material = MaterialValue::steel;
        }

        part def AluminumBolt :> Bolt {
            attribute :>> mass = 2.0;
            attribute :>> material = MaterialValue::aluminum;
        }

        part def ConnectingRod :> MechanicalComponent {
            port forceIn : ForceInputPort;
            port forceOut : ForceOutputPort;

            variation part bolt : Bolt[1] {
                doc /* Two length-2 bolt variants are offered for the connecting rod. */
                variant part steelBolt : SteelBolt;
                variant part aluminumBolt : AluminumBolt;
            }
        }

        part def Crankshaft :> MechanicalComponent {
            attribute :>> mass = 5.0;
            port forceIn : ForceInputPort;
            port forceOut : ForceOutputPort;
        }

        part def CrankshaftBearing :> MechanicalComponent {
            attribute :>> mass = 2.0;
            port forceIn : ForceInputPort;
            port forceOut : ForceOutputPort;
        }

        part def EngineBlock :> MechanicalComponent {
            attribute :>> mass = 6.0;
            port forceIn : ForceInputPort;
            port forceOut : ForceOutputPort;
        }

        part def Engine :> MechanicalComponent {
            attribute :>> mass = 190.0;
            attribute material : MaterialValue = MaterialValue::iron;
            attribute minOperatingTemperature : TemperatureValue = 0.0;

            part piston : Piston[1];
            part connectingRod : ConnectingRod[1];
            part crankshaft : Crankshaft[1];
            part crankshaftBearing : CrankshaftBearing[1];
            part engineBlock : EngineBlock[1];

            // Five directional connectors: closed force loop
            interface pistonToConnectingRod : ForceTransferInterface
                connect piston.forceOut to connectingRod.forceIn;

            interface connectingRodToCrankshaft : ForceTransferInterface
                connect connectingRod.forceOut to crankshaft.forceIn;

            interface crankshaftToBearing : ForceTransferInterface
                connect crankshaft.forceOut to crankshaftBearing.forceIn;

            interface bearingToBlock : ForceTransferInterface
                connect crankshaftBearing.forceOut to engineBlock.forceIn;

            interface blockToPiston : ForceTransferInterface
                connect engineBlock.forceOut to piston.forceIn;

            constraint operatingTemperatureLimit {
                minOperatingTemperature >= 0.0
            }
        }

        // ---------------- Lawnmower components ----------------

        part def Blade :> MechanicalComponent {
            attribute diameter : DiameterValue = 24.0;
            attribute :>> mass = 5.0;
        }

        part def Deck :> MechanicalComponent {
            attribute color : ColorValue = ColorValue::blue;
            attribute :>> mass = 50.0;
        }

        part def Handle :> MechanicalComponent;

        part def Pin :> MechanicalComponent;

        part def Rim :> MechanicalComponent {
            attribute diameter : DiameterValue = 5.0;
            attribute width : WidthValue = 2.0;
            attribute :>> mass = 4.0;
        }

        part def Tire :> MechanicalComponent {
            attribute tread : TreadPatternValue = TreadPatternValue::standardTread;
            attribute :>> mass = 5.0;
        }

        part def Wheel :> MechanicalComponent {
            part rim : Rim[1];
            part tire : Tire[1];

            connection rimToTire : StructuralJoint connect rim to tire;
        }

        part def Lawnmower :> MechanicalComponent {
            part engine : Engine[1];
            part blade : Blade[1];
            part deck : Deck[1];
            part handle : Handle[1];

            // Four wheels and four mounting pins
            part wheel1 : Wheel[1];
            part wheel2 : Wheel[1];
            part wheel3 : Wheel[1];
            part wheel4 : Wheel[1];

            part pin1 : Pin[1];
            part pin2 : Pin[1];
            part pin3 : Pin[1];
            part pin4 : Pin[1];

            connection engineToDeck : StructuralJoint connect engine to deck;
            connection engineToBlade : StructuralJoint connect engine to blade;
            connection deckToHandle : StructuralJoint connect deck to handle;

            connection wheelMount1 : WheelMountingJoint connect (pin1, wheel1, deck);
            connection wheelMount2 : WheelMountingJoint connect (pin2, wheel2, deck);
            connection wheelMount3 : WheelMountingJoint connect (pin3, wheel3, deck);
            connection wheelMount4 : WheelMountingJoint connect (pin4, wheel4, deck);

            exhibit state operatingStates : LawnmowerOperatingStates;
        }
    }

    package LawnmowerBehavior {
        private import ScalarValues::*;
        private import LawnmowerStructure::*;
        private import LawnmowerStates::*;

        action def StartEngine {
            in part targetEngine : Engine;
        }

        action def PushMower {
            in part targetMower : Lawnmower;
        }

        action def ShutoffMower {
            in part targetMower : Lawnmower;
        }

        action def CutGrass {
            doc /* Three-step sequence: start engine, push mower, shutoff mower. */
            in part targetMower : Lawnmower;

            action startEngine : StartEngine {
                in part :>> targetEngine = CutGrass::targetMower.engine;
            }

            action pushMower : PushMower {
                in part :>> targetMower = CutGrass::targetMower;
            }

            action shutoffMower : ShutoffMower {
                in part :>> targetMower = CutGrass::targetMower;
            }

            first start;
            then startEngine;
            then pushMower;
            then shutoffMower;
            then done;
        }

        action def LawnmowerOperation {
            in part targetMower : Lawnmower;
            perform action cutgrass : CutGrass {
                in part :>> targetMower = LawnmowerOperation::targetMower;
            }
        }
    }

    package LawnmowerRequirements {
        private import ScalarValues::*;
        private import LawnmowerValueDefinitions::*;
        private import LawnmowerStructure::*;
        private import LawnmowerBehavior::*;

        requirement def EngineRequirement {
            doc /* The engine shall be iron, have mass 190, and minimum operating temperature 0. */
            subject engine : Engine;
            attribute requiredMass : MassValue = 190.0;
            attribute requiredMinOperatingTemperature : TemperatureValue = 0.0;
            require constraint { engine.mass == requiredMass }
            require constraint { engine.material == MaterialValue::iron }
            require constraint { engine.minOperatingTemperature == requiredMinOperatingTemperature }
        }

        requirement def PistonRequirement {
            subject piston : Piston;
            require constraint { piston.diameter == 1.0 }
            require constraint { piston.mass == 3.0 }
        }

        requirement def ConnectingRodBoltRequirement {
            doc /* The connecting rod shall offer a length-2 steel bolt of mass 2.5 and a length-2 aluminum bolt of mass 2.0. */
            subject rod : ConnectingRod;
            require constraint { rod.bolt.length == 2.0 }
            require constraint {
                (rod.bolt.material == MaterialValue::steel and rod.bolt.mass == 2.5) or
                (rod.bolt.material == MaterialValue::aluminum and rod.bolt.mass == 2.0)
            }
        }

        requirement def CrankshaftRequirement {
            subject crankshaft : Crankshaft;
            require constraint { crankshaft.mass == 5.0 }
        }

        requirement def CrankshaftBearingRequirement {
            subject bearing : CrankshaftBearing;
            require constraint { bearing.mass == 2.0 }
        }

        requirement def EngineBlockRequirement {
            subject block : EngineBlock;
            require constraint { block.mass == 6.0 }
        }

        requirement def EngineForceLoopRequirement {
            doc
            /*
             * Five directional connectors shall link mating output and input force ports
             * in a closed loop: piston -> connecting rod -> crankshaft -> crankshaft bearing
             * -> engine block -> piston.
             */
            subject engine : Engine;
            require constraint { engine.piston.forceOut.force.magnitude >= 0.0 }
        }

        requirement def BladeRequirement {
            subject blade : Blade;
            require constraint { blade.diameter == 24.0 }
            require constraint { blade.mass == 5.0 }
        }

        requirement def DeckRequirement {
            subject deck : Deck;
            require constraint { deck.color == ColorValue::blue }
            require constraint { deck.mass == 50.0 }
        }

        requirement def WheelRequirement {
            subject wheel : Wheel;
            require constraint { wheel.rim.diameter == 5.0 }
            require constraint { wheel.rim.width == 2.0 }
            require constraint { wheel.rim.mass == 4.0 }
            require constraint { wheel.tire.tread == TreadPatternValue::standardTread }
            require constraint { wheel.tire.mass == 5.0 }
        }

        requirement def LawnmowerConfigurationRequirement {
            doc
            /*
             * The lawnmower shall comprise one engine, one blade, one deck, one handle,
             * four wheels and four pins; each wheel is mounted to the deck by one pin.
             * Engine is joined to deck and blade; deck is joined to handle.
             */
            subject mower : Lawnmower;
            require constraint { mower.engine.mass == 190.0 }
            require constraint { mower.deck.mass == 50.0 }
        }

        requirement def CutGrassSequenceRequirement {
            doc /* cutgrass shall execute startEngine, then pushMower, then shutoffMower. */
            subject cutGrassAction : CutGrass;
        }

        requirement engineRequirement : EngineRequirement;
        requirement pistonRequirement : PistonRequirement;
        requirement connectingRodBoltRequirement : ConnectingRodBoltRequirement;
        requirement crankshaftRequirement : CrankshaftRequirement;
        requirement crankshaftBearingRequirement : CrankshaftBearingRequirement;
        requirement engineBlockRequirement : EngineBlockRequirement;
        requirement engineForceLoopRequirement : EngineForceLoopRequirement;
        requirement bladeRequirement : BladeRequirement;
        requirement deckRequirement : DeckRequirement;
        requirement wheelRequirement : WheelRequirement;
        requirement lawnmowerConfigurationRequirement : LawnmowerConfigurationRequirement;
        requirement cutGrassSequenceRequirement : CutGrassSequenceRequirement;
    }

    package LawnmowerSystem {
        private import ScalarValues::*;
        private import LawnmowerValueDefinitions::*;
        private import LawnmowerInterfaceDefinitions::*;
        private import LawnmowerStructure::*;
        private import LawnmowerStates::*;
        private import LawnmowerBehavior::*;
        private import LawnmowerRequirements::*;

        part def LawnmowerOperatingContext {
            part mower : Lawnmower[1];

            perform action cutgrass : CutGrass {
                in part :>> targetMower = LawnmowerOperatingContext::mower;
            }

            perform action operation : LawnmowerOperation {
                in part :>> targetMower = LawnmowerOperatingContext::mower;
            }
        }

        part lawnmowerOperatingContext : LawnmowerOperatingContext;

        satisfy engineRequirement by lawnmowerOperatingContext.mower.engine;
        satisfy pistonRequirement by lawnmowerOperatingContext.mower.engine.piston;
        satisfy connectingRodBoltRequirement by lawnmowerOperatingContext.mower.engine.connectingRod;
        satisfy crankshaftRequirement by lawnmowerOperatingContext.mower.engine.crankshaft;
        satisfy crankshaftBearingRequirement by lawnmowerOperatingContext.mower.engine.crankshaftBearing;
        satisfy engineBlockRequirement by lawnmowerOperatingContext.mower.engine.engineBlock;
        satisfy engineForceLoopRequirement by lawnmowerOperatingContext.mower.engine;
        satisfy bladeRequirement by lawnmowerOperatingContext.mower.blade;
        satisfy deckRequirement by lawnmowerOperatingContext.mower.deck;
        satisfy wheelRequirement by lawnmowerOperatingContext.mower.wheel1;
        satisfy wheelRequirement by lawnmowerOperatingContext.mower.wheel2;
        satisfy wheelRequirement by lawnmowerOperatingContext.mower.wheel3;
        satisfy wheelRequirement by lawnmowerOperatingContext.mower.wheel4;
        satisfy lawnmowerConfigurationRequirement by lawnmowerOperatingContext.mower;
        satisfy cutGrassSequenceRequirement by lawnmowerOperatingContext.cutgrass;
    }
}
```

Compiler errors:

```json
[]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 41,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 41,
    "errors_after_import": 41,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'def'",
        "count": 3,
        "lines": [
          24,
          28,
          34
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing ',' at '['",
        "count": 4,
        "lines": [
          254,
          255,
          256,
          257
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input ','",
        "count": 4,
        "lines": [
          254,
          255,
          256,
          257
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input '[' expecting ')'",
        "count": 4,
        "lines": [
          254,
          255,
          256,
          257
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input ')'",
        "count": 4,
        "lines": [
          254,
          255,
          256,
          257
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'magnitude'.",
        "count": 1,
        "lines": [
          366
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 8,
        "lines": [
          24,
          28,
          34,
          245,
          254,
          255,
          256,
          257
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An enumeration must be typed by one enumeration definition.",
        "count": 5,
        "lines": [
          25,
          29,
          30,
          31,
          35
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 6,
        "lines": [
          134,
          139,
          144,
          178,
          216,
          231
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must be an accessible feature (use dot notation for nesting)",
        "count": 10,
        "lines": [
          139,
          144,
          178,
          216,
          231,
          323,
          338,
          339,
          377,
          386
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 10,
        "lines": [
          139,
          144,
          178,
          216,
          231,
          323,
          338,
          339,
          377,
          386
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'deck' from Lawnmower, Lawnmower, Lawnmower, Lawnmower, Lawnmower",
        "count": 22,
        "lines": [
          273,
          277,
          282,
          285,
          289,
          293,
          304,
          306,
          397,
          398,
          399,
          431,
          434,
          438,
          454
        ]
      }
    ]
  }
]
```

## blind_013

### Requirement

This specification defines a lawnmower assembly, its engine subcomponents, physical attributes, force ports, and grass-cutting operation. The lawnmower comprises a 190-mass engine, a 24-diameter 5-mass blade, a blue 50-mass deck, a handle, and four wheels with 5-diameter 2-width 4-mass rims and standard-tread 5-mass tires. Structural connections join engine to deck and blade, deck to handle, and four pins mounting each wheel to the deck. Behaviorally, the cutgrass action performs a three-step sequence: start engine, push mower, and shutoff mower.

The iron engine (minimum operating temperature 0) contains a 1-diameter 3-mass piston, connecting rod, 5-mass crankshaft, 2-mass crankshaft bearing, and 6-mass engine block. Five directional connectors link mating output and input force ports in a closed loop from piston through connecting rod, crankshaft, and bearing to the block and back. The connecting rod offers two length-2 bolt variants: 2.5-mass steel and 2.0-mass aluminum.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 12,
  "usages": 100,
  "ports": 11,
  "conjugated_ports": 5,
  "connections": 24,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 4,
  "requirements": 0,
  "constraints": 0,
  "attributes": 27
}
```

### Reference model

```sysml
package lawnmowerPackage {

item def Force;
attribute def EngineMass;
attribute def DeckMass;



part lawnmower {
    doc /*This is the lawnmower model A assembly */
        
    action cutgrass {
        first start;
        then action 'Start Engine';
        then action 'Push mower';
        then action 'Shutoff mower';
        then done;
    }
    part engine : Engine {
        doc /*This is the engine usage */
        attribute redefines engineMass = 190;
    }
    part blade : Blade;
    part deck : Deck {
        attribute redefines deckMass = 50;
    }
    part frontLeftWheel[1] : Wheel;
    part frontRightWheel[1] : Wheel;
    part rearLeftWheel[1] : Wheel;
    part rearRightWheel[1] : Wheel;
    part handle;
    
    connect engine to deck;
    connect engine to blade;
    connection frontLeftPin connect deck to frontLeftWheel;
    connection frontRightPin connect deck to frontRightWheel;
    connection rearLeftPin connect deck to rearLeftWheel;
    connection rearRightPin connect deck to rearRightWheel;
    connect deck to handle;
}

port def ForcePort {
    out force : Force;
}

part def Engine {
    doc /*This is the Engine definition*/
    attribute engineMass : EngineMass;
    attribute BlockMaterial = "Iron";
    attribute MinimumOperatingTemp = 0;
    part piston : Piston {
        port pistonPort : ForcePort;
        port cylinderPort : ~ForcePort;
    }
    part connectingRod : ConnectingRod {
        port connectingRodPort : ~ForcePort;
        port connectingRodCrankPort : ForcePort;
    }
    part crankshaft {
        attribute Mass = 5;
        port crankshaftPort : ~ForcePort;
        port crankshaftBearingPort : ForcePort;
    }
    part crankshaftBearing {
        attribute Mass = 2;
        port bearingPort : ~ForcePort;
        port bearingBlockPort : ForcePort;
    }
    part engineBlock {
        attribute Mass = 6;
        port engineBlockPort : ~ForcePort;
        port cylinderPort : ForcePort;
    }
    
        

    connection e1 connect piston.pistonPort to connectingRod.connectingRodPort;
    connection e2 connect connectingRod.connectingRodCrankPort to crankshaft.crankshaftPort;
    connection e3 connect crankshaft.crankshaftBearingPort to crankshaftBearing.bearingPort;
    connection e4 connect crankshaftBearing.bearingBlockPort to engineBlock.engineBlockPort;
    connection e5 connect engineBlock.cylinderPort to piston.cylinderPort;
}

part def Wheel {
        part rim : Rim;
        part tire : Tire;
}

part def Rim {
    attribute Diameter = 5;
    attribute Width = 2;
    attribute Mass = 4;
}

part def Tire {
    attribute Tread = "standard";
    attribute Mass = 5;
}

part def Blade {
    attribute Diameter = 24;
    attribute Mass = 5;
}

part def Deck {
    attribute Color = "Blue";
    attribute deckMass : DeckMass;
}

part def ConnectingRod {
    variation part rodBolt[2] {
    variant part rodBoltA {
        attribute Mass = 2.5;
        attribute Length = 2;
        attribute Material = "Steel";
    }
    variant part rodBoltB {  
        attribute Mass = 2.0;
        attribute Length = 2;
        attribute Material = "Aluminum";
    }
    }
}

part def Piston {
    attribute Diameter = 1;
    attribute Mass = 3;
}
/*
requirement <'REQ-1234'> EngineTotalMass {
    subject engineMass :>> lawnmower.engine;        
    assert constraint {
            engine.engineMass <= 200;
        }
} */
}
```

### Generated round 1 (valid=False)

```sysml
package LawnmowerAssembly {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    port def MechanicalMount;

    port def ForcePort {
        attribute force : ForceValue;
    }

    port def OutputForcePort :> ForcePort;
    port def InputForcePort :> ForcePort;

    connection def StructuralConnection {
        end mountA : MechanicalMount;
        end mountB : MechanicalMount;
    }

    connection def ForceConnection {
        end source : OutputForcePort;
        end target : InputForcePort;
    }

    part def Pin {
        port wheelMount : MechanicalMount;
        port deckMount : MechanicalMount;
    }

    part def Rim {
        attribute diameter : LengthValue = 5 [cm];
        attribute width : LengthValue = 2 [cm];
        attribute mass : MassValue = 4 [kg];
    }

    part def Tire {
        attribute tread : String = "standard-tread";
        attribute mass : MassValue = 5 [kg];
    }

    part def Wheel {
        part rim : Rim;
        part tire : Tire;
        port axleMount : MechanicalMount;
    }

    part def Blade {
        attribute diameter : LengthValue = 24 [cm];
        attribute mass : MassValue = 5 [kg];
        port engineMount : MechanicalMount;
    }

    part def Handle {
        port deckMount : MechanicalMount;
    }

    part def Deck {
        attribute mass : MassValue = 50 [kg];
        attribute color : String = "blue";
        port engineMount : MechanicalMount;
        port handleMount : MechanicalMount;
        port wheelMount1 : MechanicalMount;
        port wheelMount2 : MechanicalMount;
        port wheelMount3 : MechanicalMount;
        port wheelMount4 : MechanicalMount;
    }

    part def Piston {
        attribute diameter : LengthValue = 1 [cm];
        attribute mass : MassValue = 3 [kg];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    part def Crankshaft {
        attribute mass : MassValue = 5 [kg];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    part def CrankshaftBearing {
        attribute mass : MassValue = 2 [kg];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    part def EngineBlock {
        attribute mass : MassValue = 6 [kg];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    abstract part def ConnectingRod {
        attribute length : LengthValue = 2 [cm];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    part def SteelConnectingRod :> ConnectingRod {
        attribute mass : MassValue = 2.5 [kg];
        attribute material : String = "steel";
    }

    part def AluminumConnectingRod :> ConnectingRod {
        attribute mass : MassValue = 2.0 [kg];
        attribute material : String = "aluminum";
    }

    part def Engine {
        attribute mass : MassValue = 190 [kg];
        attribute material : String = "iron";
        attribute minOperatingTemperature : TemperatureValue = 0 [degC];

        part piston : Piston;
        variation part connectingRod : ConnectingRod {
            variant steelConnectingRod : SteelConnectingRod;
            variant aluminumConnectingRod : AluminumConnectingRod;
        }
        part crankshaft : Crankshaft;
        part crankshaftBearing : CrankshaftBearing;
        part engineBlock : EngineBlock;

        port deckMount : MechanicalMount;
        port bladeMount : MechanicalMount;

        connection pistonToConnectingRod : ForceConnection connect piston.outputForce to connectingRod.inputForce;
        connection connectingRodToCrankshaft : ForceConnection connect connectingRod.outputForce to crankshaft.inputForce;
        connection crankshaftToBearing : ForceConnection connect crankshaft.outputForce to crankshaftBearing.inputForce;
        connection bearingToBlock : ForceConnection connect crankshaftBearing.outputForce to engineBlock.inputForce;
        connection blockToPiston : ForceConnection connect engineBlock.outputForce to piston.inputForce;
    }

    action def StartEngine;
    action def PushMower;
    action def ShutoffMower;

    action def CutGrass {
        action startEngine : StartEngine;
        action pushMower : PushMower;
        action shutoffMower : ShutoffMower;
        succession first startEngine then pushMower;
        succession first pushMower then shutoffMower;
    }

    part def Lawnmower {
        part engine : Engine;
        part blade : Blade;
        part deck : Deck;
        part handle : Handle;

        part wheel1 : Wheel;
        part wheel2 : Wheel;
        part wheel3 : Wheel;
        part wheel4 : Wheel;

        part pin1 : Pin;
        part pin2 : Pin;
        part pin3 : Pin;
        part pin4 : Pin;

        action cutgrass : CutGrass;

        connection engineToDeck : StructuralConnection connect engine.deckMount to deck.engineMount;
        connection engineToBlade : StructuralConnection connect engine.bladeMount to blade.engineMount;
        connection deckToHandle : StructuralConnection connect deck.handleMount to handle.deckMount;

        connection pin1ToWheel1 : StructuralConnection connect pin1.wheelMount to wheel1.axleMount;
        connection pin1ToDeck : StructuralConnection connect pin1.deckMount to deck.wheelMount1;
        connection pin2ToWheel2 : StructuralConnection connect pin2.wheelMount to wheel2.axleMount;
        connection pin2ToDeck : StructuralConnection connect pin2.deckMount to deck.wheelMount2;
        connection pin3ToWheel3 : StructuralConnection connect pin3.wheelMount to wheel3.axleMount;
        connection pin3ToDeck : StructuralConnection connect pin3.deckMount to deck.wheelMount3;
        connection pin4ToWheel4 : StructuralConnection connect pin4.wheelMount to wheel4.axleMount;
        connection pin4ToDeck : StructuralConnection connect pin4.deckMount to deck.wheelMount4;
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'import' expecting '}'",
    "count": 1,
    "lines": [
      2
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 3,
    "lines": [
      2,
      3,
      4
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      176
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ForceValue'.",
    "count": 1,
    "lines": [
      9
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'LengthValue'.",
    "count": 5,
    "lines": [
      31,
      32,
      48,
      69,
      94
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'cm'.",
    "count": 5,
    "lines": [
      31,
      32,
      48,
      69,
      94
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'MassValue'.",
    "count": 11,
    "lines": [
      33,
      38,
      49,
      58,
      70,
      76,
      82,
      88,
      100,
      105,
      110
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'kg'.",
    "count": 11,
    "lines": [
      33,
      38,
      49,
      58,
      70,
      76,
      82,
      88,
      100,
      105,
      110
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'String'.",
    "count": 5,
    "lines": [
      37,
      59,
      101,
      106,
      111
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'TemperatureValue'.",
    "count": 1,
    "lines": [
      112
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'degC'.",
    "count": 1,
    "lines": [
      112
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'steelConnectingRod'.",
    "count": 1,
    "lines": [
      116
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'aluminumConnectingRod'.",
    "count": 1,
    "lines": [
      117
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 23,
    "lines": [
      9,
      31,
      32,
      33,
      37,
      38,
      48,
      49,
      58,
      59,
      69,
      70,
      76,
      82,
      88,
      94,
      100,
      101,
      105,
      106,
      110,
      111,
      112
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Should be a measurement reference (unit).",
    "count": 17,
    "lines": [
      31,
      32,
      33,
      38,
      48,
      49,
      58,
      69,
      70,
      76,
      82,
      88,
      94,
      100,
      105,
      110,
      112
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 17,
    "lines": [
      31,
      32,
      33,
      38,
      48,
      49,
      58,
      69,
      70,
      76,
      82,
      88,
      94,
      100,
      105,
      110,
      112
    ]
  }
]
```

### Generated round 2 (valid=False)

```sysml
package LawnmowerAssembly {
    port def MechanicalMount;

    port def ForcePort {
        attribute force : ISQ::ForceValue;
    }

    port def OutputForcePort :> ForcePort;
    port def InputForcePort :> ForcePort;

    connection def StructuralConnection {
        end mountA : MechanicalMount;
        end mountB : MechanicalMount;
    }

    connection def ForceConnection {
        end source : OutputForcePort;
        end target : InputForcePort;
    }

    part def Pin {
        port wheelMount : MechanicalMount;
        port deckMount : MechanicalMount;
    }

    part def Rim {
        attribute diameter : ISQ::LengthValue = 5 [SI::cm];
        attribute width : ISQ::LengthValue = 2 [SI::cm];
        attribute mass : ISQ::MassValue = 4 [SI::kg];
    }

    part def Tire {
        attribute tread : ScalarValues::String = "standard-tread";
        attribute mass : ISQ::MassValue = 5 [SI::kg];
    }

    part def Wheel {
        part rim : Rim;
        part tire : Tire;
        port axleMount : MechanicalMount;
    }

    part def Blade {
        attribute diameter : ISQ::LengthValue = 24 [SI::cm];
        attribute mass : ISQ::MassValue = 5 [SI::kg];
        port engineMount : MechanicalMount;
    }

    part def Handle {
        port deckMount : MechanicalMount;
    }

    part def Deck {
        attribute mass : ISQ::MassValue = 50 [SI::kg];
        attribute color : ScalarValues::String = "blue";
        port engineMount : MechanicalMount;
        port handleMount : MechanicalMount;
        port wheelMount1 : MechanicalMount;
        port wheelMount2 : MechanicalMount;
        port wheelMount3 : MechanicalMount;
        port wheelMount4 : MechanicalMount;
    }

    part def Piston {
        attribute diameter : ISQ::LengthValue = 1 [SI::cm];
        attribute mass : ISQ::MassValue = 3 [SI::kg];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    part def Crankshaft {
        attribute mass : ISQ::MassValue = 5 [SI::kg];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    part def CrankshaftBearing {
        attribute mass : ISQ::MassValue = 2 [SI::kg];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    part def EngineBlock {
        attribute mass : ISQ::MassValue = 6 [SI::kg];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    abstract part def ConnectingRod {
        attribute length : ISQ::LengthValue = 2 [SI::cm];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    part def SteelConnectingRod :> ConnectingRod {
        attribute mass : ISQ::MassValue = 2.5 [SI::kg];
        attribute material : ScalarValues::String = "steel";
    }

    part def AluminumConnectingRod :> ConnectingRod {
        attribute mass : ISQ::MassValue = 2.0 [SI::kg];
        attribute material : ScalarValues::String = "aluminum";
    }

    part def Engine {
        attribute mass : ISQ::MassValue = 190 [SI::kg];
        attribute material : ScalarValues::String = "iron";
        attribute minOperatingTemperature : ISQ::TemperatureValue = 0 [SI::degC];

        part piston : Piston;
        variation part connectingRod : ConnectingRod {
            variant part steelConnectingRod : SteelConnectingRod;
            variant part aluminumConnectingRod : AluminumConnectingRod;
        }
        part crankshaft : Crankshaft;
        part crankshaftBearing : CrankshaftBearing;
        part engineBlock : EngineBlock;

        port deckMount : MechanicalMount;
        port bladeMount : MechanicalMount;

        connection pistonToConnectingRod : ForceConnection connect piston.outputForce to connectingRod.inputForce;
        connection connectingRodToCrankshaft : ForceConnection connect connectingRod.outputForce to crankshaft.inputForce;
        connection crankshaftToBearing : ForceConnection connect crankshaft.outputForce to crankshaftBearing.inputForce;
        connection bearingToBlock : ForceConnection connect crankshaftBearing.outputForce to engineBlock.inputForce;
        connection blockToPiston : ForceConnection connect engineBlock.outputForce to piston.inputForce;
    }

    action def StartEngine;
    action def PushMower;
    action def ShutoffMower;

    action def CutGrass {
        action startEngine : StartEngine;
        action pushMower : PushMower;
        action shutoffMower : ShutoffMower;
        succession first startEngine then pushMower;
        succession first pushMower then shutoffMower;
    }

    part def Lawnmower {
        part engine : Engine;
        part blade : Blade;
        part deck : Deck;
        part handle : Handle;

        part wheel1 : Wheel;
        part wheel2 : Wheel;
        part wheel3 : Wheel;
        part wheel4 : Wheel;

        part pin1 : Pin;
        part pin2 : Pin;
        part pin3 : Pin;
        part pin4 : Pin;

        action cutgrass : CutGrass;

        connection engineToDeck : StructuralConnection connect engine.deckMount to deck.engineMount;
        connection engineToBlade : StructuralConnection connect engine.bladeMount to blade.engineMount;
        connection deckToHandle : StructuralConnection connect deck.handleMount to handle.deckMount;

        connection pin1ToWheel1 : StructuralConnection connect pin1.wheelMount to wheel1.axleMount;
        connection pin1ToDeck : StructuralConnection connect pin1.deckMount to deck.wheelMount1;
        connection pin2ToWheel2 : StructuralConnection connect pin2.wheelMount to wheel2.axleMount;
        connection pin2ToDeck : StructuralConnection connect pin2.deckMount to deck.wheelMount2;
        connection pin3ToWheel3 : StructuralConnection connect pin3.wheelMount to wheel3.axleMount;
        connection pin3ToDeck : StructuralConnection connect pin3.deckMount to deck.wheelMount3;
        connection pin4ToWheel4 : StructuralConnection connect pin4.wheelMount to wheel4.axleMount;
        connection pin4ToDeck : StructuralConnection connect pin4.deckMount to deck.wheelMount4;
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'SI::degC'.",
    "count": 1,
    "lines": [
      108
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Should be a measurement reference (unit).",
    "count": 1,
    "lines": [
      108
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 1,
    "lines": [
      108
    ]
  }
]
```

### Generated round 3 (valid=True)

```sysml
package LawnmowerAssembly {
    port def MechanicalMount;

    port def ForcePort {
        attribute force : ISQ::ForceValue;
    }

    port def OutputForcePort :> ForcePort;
    port def InputForcePort :> ForcePort;

    connection def StructuralConnection {
        end mountA : MechanicalMount;
        end mountB : MechanicalMount;
    }

    connection def ForceConnection {
        end source : OutputForcePort;
        end target : InputForcePort;
    }

    part def Pin {
        port wheelMount : MechanicalMount;
        port deckMount : MechanicalMount;
    }

    part def Rim {
        attribute diameter : ISQ::LengthValue = 5 [SI::cm];
        attribute width : ISQ::LengthValue = 2 [SI::cm];
        attribute mass : ISQ::MassValue = 4 [SI::kg];
    }

    part def Tire {
        attribute tread : ScalarValues::String = "standard-tread";
        attribute mass : ISQ::MassValue = 5 [SI::kg];
    }

    part def Wheel {
        part rim : Rim;
        part tire : Tire;
        port axleMount : MechanicalMount;
    }

    part def Blade {
        attribute diameter : ISQ::LengthValue = 24 [SI::cm];
        attribute mass : ISQ::MassValue = 5 [SI::kg];
        port engineMount : MechanicalMount;
    }

    part def Handle {
        port deckMount : MechanicalMount;
    }

    part def Deck {
        attribute mass : ISQ::MassValue = 50 [SI::kg];
        attribute color : ScalarValues::String = "blue";
        port engineMount : MechanicalMount;
        port handleMount : MechanicalMount;
        port wheelMount1 : MechanicalMount;
        port wheelMount2 : MechanicalMount;
        port wheelMount3 : MechanicalMount;
        port wheelMount4 : MechanicalMount;
    }

    part def Piston {
        attribute diameter : ISQ::LengthValue = 1 [SI::cm];
        attribute mass : ISQ::MassValue = 3 [SI::kg];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    part def Crankshaft {
        attribute mass : ISQ::MassValue = 5 [SI::kg];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    part def CrankshaftBearing {
        attribute mass : ISQ::MassValue = 2 [SI::kg];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    part def EngineBlock {
        attribute mass : ISQ::MassValue = 6 [SI::kg];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    abstract part def ConnectingRod {
        attribute length : ISQ::LengthValue = 2 [SI::cm];
        port inputForce : InputForcePort;
        port outputForce : OutputForcePort;
    }

    part def SteelConnectingRod :> ConnectingRod {
        attribute mass : ISQ::MassValue = 2.5 [SI::kg];
        attribute material : ScalarValues::String = "steel";
    }

    part def AluminumConnectingRod :> ConnectingRod {
        attribute mass : ISQ::MassValue = 2.0 [SI::kg];
        attribute material : ScalarValues::String = "aluminum";
    }

    part def Engine {
        attribute mass : ISQ::MassValue = 190 [SI::kg];
        attribute material : ScalarValues::String = "iron";
        attribute minOperatingTemperature : ISQ::TemperatureValue = 0 [SI::K];

        part piston : Piston;
        variation part connectingRod : ConnectingRod {
            variant part steelConnectingRod : SteelConnectingRod;
            variant part aluminumConnectingRod : AluminumConnectingRod;
        }
        part crankshaft : Crankshaft;
        part crankshaftBearing : CrankshaftBearing;
        part engineBlock : EngineBlock;

        port deckMount : MechanicalMount;
        port bladeMount : MechanicalMount;

        connection pistonToConnectingRod : ForceConnection connect piston.outputForce to connectingRod.inputForce;
        connection connectingRodToCrankshaft : ForceConnection connect connectingRod.outputForce to crankshaft.inputForce;
        connection crankshaftToBearing : ForceConnection connect crankshaft.outputForce to crankshaftBearing.inputForce;
        connection bearingToBlock : ForceConnection connect crankshaftBearing.outputForce to engineBlock.inputForce;
        connection blockToPiston : ForceConnection connect engineBlock.outputForce to piston.inputForce;
    }

    action def StartEngine;
    action def PushMower;
    action def ShutoffMower;

    action def CutGrass {
        action startEngine : StartEngine;
        action pushMower : PushMower;
        action shutoffMower : ShutoffMower;
        succession first startEngine then pushMower;
        succession first pushMower then shutoffMower;
    }

    part def Lawnmower {
        part engine : Engine;
        part blade : Blade;
        part deck : Deck;
        part handle : Handle;

        part wheel1 : Wheel;
        part wheel2 : Wheel;
        part wheel3 : Wheel;
        part wheel4 : Wheel;

        part pin1 : Pin;
        part pin2 : Pin;
        part pin3 : Pin;
        part pin4 : Pin;

        action cutgrass : CutGrass;

        connection engineToDeck : StructuralConnection connect engine.deckMount to deck.engineMount;
        connection engineToBlade : StructuralConnection connect engine.bladeMount to blade.engineMount;
        connection deckToHandle : StructuralConnection connect deck.handleMount to handle.deckMount;

        connection pin1ToWheel1 : StructuralConnection connect pin1.wheelMount to wheel1.axleMount;
        connection pin1ToDeck : StructuralConnection connect pin1.deckMount to deck.wheelMount1;
        connection pin2ToWheel2 : StructuralConnection connect pin2.wheelMount to wheel2.axleMount;
        connection pin2ToDeck : StructuralConnection connect pin2.deckMount to deck.wheelMount2;
        connection pin3ToWheel3 : StructuralConnection connect pin3.wheelMount to wheel3.axleMount;
        connection pin3ToDeck : StructuralConnection connect pin3.deckMount to deck.wheelMount3;
        connection pin4ToWheel4 : StructuralConnection connect pin4.wheelMount to wheel4.axleMount;
        connection pin4ToDeck : StructuralConnection connect pin4.deckMount to deck.wheelMount4;
    }
}
```

Compiler errors:

```json
[]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 70,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 70,
    "errors_after_import": 70,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 1,
        "lines": [
          2
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 3,
        "lines": [
          2,
          3,
          4
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          176
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ForceValue'.",
        "count": 1,
        "lines": [
          9
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'LengthValue'.",
        "count": 5,
        "lines": [
          31,
          32,
          48,
          69,
          94
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'cm'.",
        "count": 5,
        "lines": [
          31,
          32,
          48,
          69,
          94
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'MassValue'.",
        "count": 11,
        "lines": [
          33,
          38,
          49,
          58,
          70,
          76,
          82,
          88,
          100,
          105,
          110
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'kg'.",
        "count": 11,
        "lines": [
          33,
          38,
          49,
          58,
          70,
          76,
          82,
          88,
          100,
          105,
          110
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'String'.",
        "count": 5,
        "lines": [
          37,
          59,
          101,
          106,
          111
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'TemperatureValue'.",
        "count": 1,
        "lines": [
          112
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'degC'.",
        "count": 1,
        "lines": [
          112
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'steelConnectingRod'.",
        "count": 1,
        "lines": [
          116
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'aluminumConnectingRod'.",
        "count": 1,
        "lines": [
          117
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 23,
        "lines": [
          9,
          31,
          32,
          33,
          37,
          38,
          48,
          49,
          58,
          59,
          69,
          70,
          76,
          82,
          88,
          94,
          100,
          101,
          105,
          106,
          110,
          111,
          112
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Should be a measurement reference (unit).",
        "count": 17,
        "lines": [
          31,
          32,
          33,
          38,
          48,
          49,
          58,
          69,
          70,
          76,
          82,
          88,
          94,
          100,
          105,
          110,
          112
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 17,
        "lines": [
          31,
          32,
          33,
          38,
          48,
          49,
          58,
          69,
          70,
          76,
          82,
          88,
          94,
          100,
          105,
          110,
          112
        ]
      }
    ]
  },
  {
    "error_count_original": 1,
    "syntax_errors_present": false,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 1,
    "errors_after_import": 1,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'SI::degC'.",
        "count": 1,
        "lines": [
          108
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Should be a measurement reference (unit).",
        "count": 1,
        "lines": [
          108
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 1,
        "lines": [
          108
        ]
      }
    ]
  }
]
```

## blind_014

### Requirement

This trade study specification establishes an analytical decision framework for comparing and selecting candidate propulsion components against a maximization requirement. A component type Engine is instantiated into two alternative design candidates, engine1 and engine2. To determine the optimal configuration, an analysis named engineTradeStudy instantiates a TradeStudy over a subject collection containing one or more Engine alternatives, specifically bound to the candidate pair engine1 and engine2.

The trade study operates under a MaximizeObjective goal, which requires evaluating each candidate so the highest-scoring option is chosen. For this purpose, the analysis overrides the evaluationFunction calculation, taking an Engine candidate as input and returning a real-valued performance score. Upon evaluating all candidates against this scoring requirement, the trade study must return the selected Engine part as its final analysis output.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 1,
  "usages": 9,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 1,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
package TradeStudyTest {
	private import ScalarValues::Real;
	private import TradeStudies::*;
	
	part def Engine;
	part engine1: Engine;
	part engine2: Engine;
	
	analysis engineTradeStudy : TradeStudy {
		subject : Engine[1..*] = (engine1, engine2);
		objective : MaximizeObjective;

		calc :>> evaluationFunction {
			in part : Engine;
			return : Real;
		}
		
		return part : Engine;
	}
	
}
```

### Generated round 1 (valid=False)

```sysml
package EngineTradeStudySpecification {
    doc
    /*
     * Analytical decision framework for comparing and selecting candidate propulsion
     * components (Engine alternatives) against a maximization requirement.
     * The analysis engineTradeStudy instantiates TradeStudy over the candidate pair
     * (engine1, engine2), overrides evaluationFunction, and returns the selected Engine.
     */

    // ------------------------------------------------------------------
    // Standard library imports
    // ------------------------------------------------------------------
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import NumericalFunctions::*;
    private import AnalysisCases::*;
    private import VerificationCases::*;

    // ==================================================================
    // 1. STRUCTURE & QUANTITIES
    // ==================================================================

    part def Engine {
        doc /* Candidate propulsion component evaluated by the trade study. */

        attribute engineName : String;

        attribute thrust : ISQ::ForceValue;
        doc /* Nominal thrust, expressed in newtons [N]. */

        attribute dryMass : ISQ::MassValue;
        doc /* Dry mass of the propulsion component, expressed in kilograms [kg]. */

        attribute efficiency : Real;
        doc /* Dimensionless propulsive efficiency in the range 0.0 .. 1.0. */

        attribute thrustToWeightRatio : Real;
        doc /* Dimensionless metric: thrust / (dryMass * standard gravity). */

        attribute performanceScore : Real;
        doc /* Real-valued score produced by the trade study evaluationFunction. */

        assert constraint positiveMass {
            dryMass > 0 [SI::kg]
        }

        assert constraint validEfficiency {
            efficiency >= 0.0 and efficiency <= 1.0
        }

        assert constraint nonNegativeScore {
            performanceScore >= 0.0
        }

        port evaluationAccess : ~CandidateEvaluationPort;
    }

    // ==================================================================
    // 2. INTERFACES & FLOWS
    // ==================================================================

    item def EvaluationRequest {
        doc /* Request to score one Engine candidate. */
        ref candidate : Engine;
    }

    item def EvaluationResult {
        doc /* Score returned for one Engine candidate. */
        ref candidate : Engine;
        attribute score : Real;
    }

    port def CandidateEvaluationPort {
        in item request : EvaluationRequest;
        out item result : EvaluationResult;
    }

    interface def EvaluationInterface {
        end studySide : CandidateEvaluationPort;
        end candidateSide : ~CandidateEvaluationPort;

        flow requestFlow of EvaluationRequest
            from studySide.request to candidateSide.request;
        flow resultFlow of EvaluationResult
            from candidateSide.result to studySide.result;
    }

    // ==================================================================
    // 3. BEHAVIOR & STATES
    // ==================================================================

    calc def EvaluationFunction {
        doc /* Maps an Engine candidate to a real-valued performance score. */
        in candidate : Engine;
        return score : Real;
    }

    calc def EnginePerformanceScore :> EvaluationFunction {
        doc /* Score = thrust-to-weight ratio weighted by propulsive efficiency. */
        in :>> candidate : Engine;
        return :>> score : Real = candidate.thrustToWeightRatio * candidate.efficiency;
    }

    action def EvaluateCandidate {
        doc /* Apply the evaluationFunction to a single Engine candidate. */
        in candidate : Engine;
        in item request : EvaluationRequest;
        out attribute score : Real;
        out item result : EvaluationResult;

        calc scoring : EvaluationFunction {
            in :>> candidate = EvaluateCandidate::candidate;
        }

        bind score = scoring.score;
        bind result.score = scoring.score;
        bind result.candidate = EvaluateCandidate::candidate;
    }

    action def EvaluateCandidates {
        doc /* Evaluate every Engine alternative of the subject collection. */
        in candidates : Engine[1..*];
        in item requests : EvaluationRequest[1..*];
        out attribute scores : Real[1..*];
        out item results : EvaluationResult[1..*];

        action evaluateEach : EvaluateCandidate[1..*];

        flow candidateFlow from candidates to evaluateEach.candidate;
        flow requestFlow from requests to evaluateEach.request;
        flow scoreFlow from evaluateEach.score to scores;
        flow resultFlow from evaluateEach.result to results;
    }

    action def SelectBestCandidate {
        doc /* Choose the candidate whose score is maximal. */
        in candidates : Engine[1..*];
        in attribute scores : Real[1..*];
        out best : Engine;
        out attribute bestScore : Real;

        assert constraint scoreIsMaximal : ScoreIsMaximal {
            in :>> selectedScore = bestScore;
        }
    }

    attribute def StartTradeStudy;
    attribute def EvaluationComplete;
    attribute def SelectionComplete;

    state def TradeStudyExecution {
        doc /* Lifecycle of the trade study analysis run. */

        attribute allCandidatesScored : Boolean;
        attribute selectionValid : Boolean;

        entry; then awaitingCandidates;

        state awaitingCandidates {
            doc /* Candidate collection bound, study not yet started. */
        }

        state evaluating {
            entry action initializeScores;
            do action evaluateAll : EvaluateCandidates;
            exit action recordScores;
        }

        state selecting {
            entry action initializeSelection;
            do action selectHighest : SelectBestCandidate;
            exit action recordSelection;
        }

        state completed {
            entry action publishSelectedEngine;
        }

        state aborted {
            entry action reportFailure;
        }

        transition beginStudy
            first awaitingCandidates
            accept start : StartTradeStudy
            then evaluating;

        transition scoresReady
            first evaluating
            accept evaluated : EvaluationComplete
            if allCandidatesScored
            then selecting;

        transition evaluationFailed
            first evaluating
            accept evaluated : EvaluationComplete
            if not allCandidatesScored
            then aborted;

        transition selectionDone
            first selecting
            accept selected : SelectionComplete
            if selectionValid
            then completed;

        transition selectionInvalid
            first selecting
            accept selected : SelectionComplete
            if not selectionValid
            then aborted;

        transition restart
            first aborted
            accept start : StartTradeStudy
            then awaitingCandidates;
    }

    // ==================================================================
    // 4. CONSTRAINTS & REQUIREMENTS
    // ==================================================================

    constraint def ScoreIsMaximal {
        doc /* The selected score shall be greater than or equal to a comparison score. */
        in attribute selectedScore : Real;
        in attribute comparisonScore : Real;
        selectedScore >= comparisonScore
    }

    constraint def CandidateCoversScore {
        in attribute boundScore : Real;
        in attribute candidateScore : Real;
        boundScore >= candidateScore
    }

    requirement def MaximizeObjective {
        doc
        /*
         * Maximization goal: every Engine alternative is evaluated and the
         * highest-scoring option is the one returned by the trade study.
         */
        subject candidates : Engine[1..*];

        attribute selectedScore : Real;
        attribute highestAlternativeScore : Real;

        assume constraint scoresAvailable {
            selectedScore >= 0.0 and highestAlternativeScore >= 0.0
        }

        require constraint maximality {
            selectedScore >= highestAlternativeScore
        }
    }

    // ==================================================================
    // TRADE STUDY ANALYSIS DEFINITION
    // ==================================================================

    analysis def TradeStudy {
        doc
        /*
         * Analysis over a subject collection of one or more Engine alternatives.
         * Returns the selected Engine part as the final analysis output.
         */

        subject alternatives : Engine[1..*];

        objective maximizeObjective : MaximizeObjective {
            subject :>> candidates = alternatives;
            attribute :>> selectedScore = selected.performanceScore;
            attribute :>> highestAlternativeScore = highestScore;
        }

        attribute candidateScores : Real[1..*];
        attribute highestScore : Real = selectBest.bestScore;

        calc evaluationFunction : EvaluationFunction;

        port candidateAccess : CandidateEvaluationPort[1..*];

        action evaluateCandidates : EvaluateCandidates {
            in :>> candidates = alternatives;
            out :>> scores = candidateScores;
        }

        action selectBest : SelectBestCandidate {
            in :>> candidates = alternatives;
            out :>> bestScore = highestScore;
        }

        succession evaluateThenSelect first evaluateCandidates then selectBest;

        flow scoresFlow from evaluateCandidates.scores to selectBest.scores;
        flow candidatesFlow from alternatives to selectBest.candidates;

        flow requestFlow of EvaluationRequest
            from candidateAccess.request to evaluateCandidates.requests;
        flow resultFlow of EvaluationResult
            from evaluateCandidates.results to candidateAccess.result;

        state execution : TradeStudyExecution;

        return selected : Engine = selectBest.best;
    }

    // ==================================================================
    // CANDIDATE DESIGN ALTERNATIVES
    // ==================================================================

    part engine1 : Engine {
        attribute :>> engineName = "Engine 1";
        attribute :>> thrust = 120000 [SI::N];
        attribute :>> dryMass = 1500 [SI::kg];
        attribute :>> efficiency = 0.92;
        attribute :>> thrustToWeightRatio = 8.158;
        attribute :>> performanceScore = thrustToWeightRatio * efficiency;
    }

    part engine2 : Engine {
        attribute :>> engineName = "Engine 2";
        attribute :>> thrust = 150000 [SI::N];
        attribute :>> dryMass = 2200 [SI::kg];
        attribute :>> efficiency = 0.95;
        attribute :>> thrustToWeightRatio = 6.953;
        attribute :>> performanceScore = thrustToWeightRatio * efficiency;
    }

    // ==================================================================
    // TRADE STUDY ANALYSIS USAGE (candidate pair binding + override)
    // ==================================================================

    analysis engineTradeStudy : TradeStudy {
        doc /* Trade study over the candidate pair engine1 and engine2. */

        subject :>> alternatives = (engine1, engine2);

        calc :>> evaluationFunction : EnginePerformanceScore {
            in :>> candidate : Engine;
            return :>> score : Real =
                candidate.thrustToWeightRatio * candidate.efficiency;
        }

        port engine1Access :> candidateAccess;
        port engine2Access :> candidateAccess;

        objective :>> maximizeObjective {
            attribute :>> selectedScore = engineTradeStudy.selected.performanceScore;
            attribute :>> highestAlternativeScore = engineTradeStudy.highestScore;
        }

        assert constraint coversEngine1 : CandidateCoversScore {
            in :>> boundScore = highestScore;
            in :>> candidateScore = engine1.performanceScore;
        }

        assert constraint coversEngine2 : CandidateCoversScore {
            in :>> boundScore = highestScore;
            in :>> candidateScore = engine2.performanceScore;
        }

        assert constraint selectedBeatsEngine1 : ScoreIsMaximal {
            in :>> selectedScore = selected.performanceScore;
            in :>> comparisonScore = engine1.performanceScore;
        }

        assert constraint selectedBeatsEngine2 : ScoreIsMaximal {
            in :>> selectedScore = selected.performanceScore;
            in :>> comparisonScore = engine2.performanceScore;
        }

        state :>> execution {
            attribute :>> allCandidatesScored = true;
            attribute :>> selectionValid = true;
        }
    }

    // ------------------------------------------------------------------
    // Structural interfaces between the study and each candidate
    // ------------------------------------------------------------------

    interface engine1Evaluation : EvaluationInterface {
        end :>> studySide = engineTradeStudy.engine1Access;
        end :>> candidateSide = engine1.evaluationAccess;
    }

    interface engine2Evaluation : EvaluationInterface {
        end :>> studySide = engineTradeStudy.engine2Access;
        end :>> candidateSide = engine2.evaluationAccess;
    }

    // ------------------------------------------------------------------
    // Top-level maximization requirement and traces
    // ------------------------------------------------------------------

    requirement maximizePerformance : MaximizeObjective {
        subject :>> candidates = (engine1, engine2);
        attribute :>> selectedScore = engineTradeStudy.selected.performanceScore;
        attribute :>> highestAlternativeScore = engineTradeStudy.highestScore;

        require constraint coversEngine1 {
            highestAlternativeScore >= engine1.performanceScore
        }
        require constraint coversEngine2 {
            highestAlternativeScore >= engine2.performanceScore
        }
    }

    verification def TradeStudyVerification {
        doc /* Verify that the returned Engine has the highest candidate score. */

        subject candidates : Engine[1..*];
        attribute selectedScore : Real;
        attribute highestScore : Real;

        objective verifyMaximization {
            doc /* Confirm maximality of the selected candidate score. */
        }

        action checkSelection : SelectBestCandidate {
            in :>> candidates = TradeStudyVerification::candidates;
            out :>> bestScore = TradeStudyVerification::highestScore;
        }

        assert constraint maximalityCheck {
            selectedScore >= highestScore
        }

        return verdict : Boolean = selectedScore >= highestScore;
    }

    verification engineTradeStudyVerification : TradeStudyVerification {
        subject :>> candidates = (engine1, engine2);
        attribute :>> selectedScore = engineTradeStudy.selected.performanceScore;
        attribute :>> highestScore = engineTradeStudy.highestScore;
    }

    satisfy maximizePerformance by engineTradeStudy;
    verify maximizePerformance by engineTradeStudyVerification;
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'verify' expecting '}'",
    "count": 1,
    "lines": [
      439
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'by'",
    "count": 1,
    "lines": [
      439
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      440
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'scores'.",
    "count": 1,
    "lines": [
      294
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'requests'.",
    "count": 1,
    "lines": [
      298
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must have at least two related elements",
    "count": 7,
    "lines": [
      130,
      131,
      132,
      133,
      295,
      382,
      387
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot identify flow end (use dot notation)",
    "count": 5,
    "lines": [
      130,
      131,
      132,
      133,
      295
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'start' from Action",
    "count": 4,
    "lines": [
      185,
      186,
      214,
      215
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'self' from DataValue, Item",
    "count": 2,
    "lines": [
      284,
      294
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Redefining feature must have a compatible direction",
    "count": 3,
    "lines": [
      284,
      289,
      422
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot override a binding feature value",
    "count": 4,
    "lines": [
      340,
      348,
      349,
      438
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 1,
    "lines": [
      438
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 24,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 24,
    "errors_after_import": 24,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'verify' expecting '}'",
        "count": 1,
        "lines": [
          439
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'by'",
        "count": 1,
        "lines": [
          439
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          440
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'scores'.",
        "count": 1,
        "lines": [
          294
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'requests'.",
        "count": 1,
        "lines": [
          298
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must have at least two related elements",
        "count": 7,
        "lines": [
          130,
          131,
          132,
          133,
          295,
          382,
          387
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cannot identify flow end (use dot notation)",
        "count": 5,
        "lines": [
          130,
          131,
          132,
          133,
          295
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'start' from Action",
        "count": 4,
        "lines": [
          185,
          186,
          214,
          215
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'self' from DataValue, Item",
        "count": 2,
        "lines": [
          284,
          294
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Redefining feature must have a compatible direction",
        "count": 3,
        "lines": [
          284,
          289,
          422
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cannot override a binding feature value",
        "count": 4,
        "lines": [
          340,
          348,
          349,
          438
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 1,
        "lines": [
          438
        ]
      }
    ]
  }
]
```

## blind_015

### Requirement

Specify a product-selection association model using unowned bidirectional crossing ends between shopping carts and products. Define selection information alongside a shopping cart that owns zero or more selected products, and a product that references zero or one enclosing shopping cart. Model a product-selection connection carrying one selection-information item where the cart end crosses the product reference to its enclosing cart and the selected-product end crosses the cart collection of selected products, each with single-item target multiplicity. Derive a single-product selection variant that restricts the selected-product end multiplicity to zero or one. Within an online customer entity owning selection information, one shopping cart, and zero or more products, instantiate two product-selection links connecting the cart to the products—one default link and one enforcing one-to-one endpoint multiplicities—while assigning the customer selection information to both.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 6,
  "usages": 19,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 4,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
package ProductSelection_UnownedEnds_SysML {
	
	item def SelectionInfo;
	item def ShoppingCart {
		item selectedProducts : Product[0..*];
	}
	item def Product {
		item inCart: ShoppingCart[0..1];
	}
	
	connection def ProductSelection {
		item info: SelectionInfo[1];
		
		end item cart: ShoppingCart[1] crosses selectedProduct.inCart;
		end item selectedProduct: Product[1] crosses cart.selectedProducts;
	}
	
	connection def SingleProductSelection :> ProductSelection {
		end item cart: ShoppingCart[1];
		end [0..1] item selectedProduct: Product[1];
	}
	
	item def OnlineCustomer {
		item info1: SelectionInfo;	
		item myCart: ShoppingCart[1];	
		item products: Product[0..*];
		
		connection ps1 : ProductSelection connect myCart to products {
			:>> info = info1;
		}
		
		connection ps2 : ProductSelection connect [1] myCart to [1] products {
			:>> info = info1;
		}
	}
	
}
```

### Generated round 1 (valid=False)

```sysml
package ProductSelectionPkg {

    /* Selection information carried by each product-selection link. */
    item def SelectionInformation;

    /* A shopping cart that owns zero or more selected products. */
    part def ShoppingCart {
        part selectedProducts : Product[0..*];
    }

    /* A product that references zero or one enclosing shopping cart. */
    part def Product {
        ref part enclosingCart : ShoppingCart[0..1];
    }

    /* Product-selection association with unowned bidirectional crossing ends.
       - the cart end crosses the product reference to its enclosing cart
       - the selected-product end crosses the cart collection of selected products
       - each end has single-item target multiplicity
       - each link carries one selection-information item. */
    association def ProductSelection {
        item selectionInformation : SelectionInformation[1];
        ref end cart : ShoppingCart[1] :> Product::enclosingCart;
        ref end selectedProduct : Product[1] :> ShoppingCart::selectedProducts;
    }

    /* Single-product selection variant restricting the
       selected-product end multiplicity to zero or one. */
    association def SingleProductSelection :> ProductSelection {
        ref end selectedProduct : Product[0..1] :>> ProductSelection::selectedProduct;
    }

    /* Online customer entity owning selection information, one shopping cart,
       and zero or more products, with two instantiated product-selection links. */
    part def OnlineCustomer {
        part cart : ShoppingCart[1];
        part products : Product[0..*];

        /* Default product-selection link connecting the cart to the products. */
        connection selection1 : ProductSelection connect cart to products;

        /* Link enforcing one-to-one endpoint multiplicities. */
        connection selection2 : SingleProductSelection connect cart to products;

        /* Customer-owned selection information assigned to both links. */
        item selectionInformation : SelectionInformation[1]
            :> selection1::selectionInformation, selection2::selectionInformation;
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'def'",
    "count": 2,
    "lines": [
      21,
      29
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'end'",
    "count": 3,
    "lines": [
      23,
      24,
      30
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 2,
    "lines": [
      21,
      29
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must be an accessible feature (use dot notation for nesting)",
    "count": 4,
    "lines": [
      23,
      24,
      47
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "End feature must have multiplicity 1",
    "count": 1,
    "lines": [
      30
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A connection must be typed by connection definitions.",
    "count": 2,
    "lines": [
      40,
      43
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 11,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 11,
    "errors_after_import": 11,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'def'",
        "count": 2,
        "lines": [
          21,
          29
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'end'",
        "count": 3,
        "lines": [
          23,
          24,
          30
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 2,
        "lines": [
          21,
          29
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must be an accessible feature (use dot notation for nesting)",
        "count": 4,
        "lines": [
          23,
          24,
          47
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "End feature must have multiplicity 1",
        "count": 1,
        "lines": [
          30
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A connection must be typed by connection definitions.",
        "count": 2,
        "lines": [
          40,
          43
        ]
      }
    ]
  }
]
```

## blind_016

### Requirement

This behavioral workflow specification models a monitored activity with concurrent execution and forced termination control. The process relies on three reusable operations: monitoring a critical activity, executing the critical activity itself, and waiting for a timeout condition.

Upon starting, the monitored activity immediately forks into two parallel branches that execute concurrently. The first branch performs the monitoring action and the critical activity operation, followed by an internal termination step. The second branch performs the timeout wait action. Both parallel paths transition directly to a shared stop step configured to terminate the enclosing monitored activity. Consequently, whether the critical task sequence finishes normally or the timeout branch elapses first, reaching the termination action halts all remaining concurrent execution within the overall workflow.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 1,
  "usages": 19,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 6,
  "requirements": 0,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
package 'Terminate Actions Example-1' {
	private import ScalarValues::Boolean;
	
	action monitorCriticalActivity;
	action criticalActivity;
	action waitForTimeOut;
	
	action def MonitoredActivity {
		first start;

		then fork;
			then performCriticalActivity;
			then waitForTimeOut;
					
		action performCriticalActivity {
			perform monitorCriticalActivity;
			
			perform criticalActivity;
			then terminate;
		}
		then stop;
		
		action waitForTimeOut;
		then stop;
				
		action stop terminate;
	}
}
```

### Generated round 1 (valid=False)

```sysml
package MonitoredActivityWorkflow {
    doc
    /*
     * Behavioral workflow specification of a monitored activity with concurrent
     * execution (fork) and forced termination control. Three reusable operations
     * are provided: monitoring the critical activity, executing the critical
     * activity, and waiting for a timeout condition. The monitored activity
     * forks on start into two parallel branches that both lead directly to a
     * shared stop step which terminates the enclosing monitored activity.
     */

    private import Actions::*;

    // ------------------------------------------------------------------
    // Reusable operations
    // ------------------------------------------------------------------

    action def MonitorCriticalActivity {
        doc /* Reusable operation: monitor the critical activity. */
    }

    action def ExecuteCriticalActivity {
        doc /* Reusable operation: execute the critical activity itself. */
    }

    action def WaitForTimeout {
        doc /* Reusable operation: wait for the timeout condition to elapse. */
    }

    // ------------------------------------------------------------------
    // Monitored activity: concurrent branches + forced termination
    // ------------------------------------------------------------------

    action def MonitoredActivity {
        doc
        /*
         * Upon starting, the monitored activity immediately forks into two
         * parallel branches executing concurrently:
         *   Branch 1: monitor action -> critical activity operation ->
         *             internal termination step (shared stop).
         *   Branch 2: timeout wait action -> shared stop.
         * The shared stop step is a terminate action node: reaching it halts
         * all remaining concurrent execution within this enclosing activity,
         * whether the critical task sequence completes normally or the timeout
         * branch elapses first.
         */

        // Branch 1 steps (monitoring path)
        action monitor : MonitorCriticalActivity;
        action criticalActivity : ExecuteCriticalActivity;

        // Branch 2 step (timeout path)
        action timeoutWait : WaitForTimeout;

        // Control nodes
        fork parallelFork;

        // Internal termination step, shared by both parallel paths.
        // Terminates the enclosing MonitoredActivity and all of its
        // remaining concurrent execution.
        terminate stop;

        // Control flow: start -> fork
        first start;
        then parallelFork;

        // Control flow: fork -> both concurrent branches
        succession forkToMonitor from parallelFork to monitor;
        succession forkToTimeoutWait from parallelFork to timeoutWait;

        // Control flow: branch 1 sequence
        succession monitorToCriticalActivity from monitor to criticalActivity;
        succession criticalActivityToStop from criticalActivity to stop;

        // Control flow: branch 2 sequence
        succession timeoutWaitToStop from timeoutWait to stop;
    }

    // ------------------------------------------------------------------
    // Workflow usage
    // ------------------------------------------------------------------

    action monitoredActivity : MonitoredActivity {
        doc /* The overall monitored workflow instance. */
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'succession'",
    "count": 1,
    "lines": [
      68
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'from'",
    "count": 1,
    "lines": [
      68
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'to'",
    "count": 5,
    "lines": [
      68,
      69,
      72,
      73,
      76
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing 'first' at 'from'",
    "count": 4,
    "lines": [
      69,
      72,
      73,
      76
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      86
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'MonitoredActivity'.",
    "count": 1,
    "lines": [
      83
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 2,
    "lines": [
      73,
      76
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must have at least two related elements",
    "count": 4,
    "lines": [
      69,
      72,
      73,
      76
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An action must be typed by action definitions.",
    "count": 1,
    "lines": [
      83
    ]
  }
]
```

### Generated round 2 (valid=False)

```sysml
package MonitoredActivityWorkflow {
    doc
    /*
     * Behavioral workflow specification of a monitored activity with concurrent
     * execution (fork) and forced termination control. Three reusable operations
     * are provided: monitoring the critical activity, executing the critical
     * activity, and waiting for a timeout condition. The monitored activity
     * forks on start into two parallel branches that both lead directly to a
     * shared stop step which terminates the enclosing monitored activity.
     */

    private import Actions::*;

    // ------------------------------------------------------------------
    // Reusable operations
    // ------------------------------------------------------------------

    action def MonitorCriticalActivity {
        doc /* Reusable operation: monitor the critical activity. */
    }

    action def ExecuteCriticalActivity {
        doc /* Reusable operation: execute the critical activity itself. */
    }

    action def WaitForTimeout {
        doc /* Reusable operation: wait for the timeout condition to elapse. */
    }

    // ------------------------------------------------------------------
    // Monitored activity: concurrent branches + forced termination
    // ------------------------------------------------------------------

    action def MonitoredActivity {
        doc
        /*
         * Upon starting, the monitored activity immediately forks into two
         * parallel branches executing concurrently:
         *   Branch 1: monitor action -> critical activity operation ->
         *             internal termination step (shared stop).
         *   Branch 2: timeout wait action -> shared stop.
         * The shared stop step is a terminate action node: reaching it halts
         * all remaining concurrent execution within this enclosing activity,
         * whether the critical task sequence completes normally or the timeout
         * branch elapses first.
         */

        // Branch 1 steps (monitoring path)
        action monitor : MonitorCriticalActivity;
        action criticalActivity : ExecuteCriticalActivity;

        // Branch 2 step (timeout path)
        action timeoutWait : WaitForTimeout;

        // Control nodes
        fork parallelFork;

        // Internal termination step, shared by both parallel paths.
        // Terminates the enclosing MonitoredActivity and all of its
        // remaining concurrent execution.
        terminate stop;

        // Control flow: start -> fork
        first start;
        then parallelFork;

        // Control flow: fork -> both concurrent branches
        succession forkToMonitor first parallelFork then monitor;
        succession forkToTimeoutWait first parallelFork then timeoutWait;

        // Control flow: branch 1 sequence
        succession monitorToCriticalActivity first monitor then criticalActivity;
        succession criticalActivityToStop first criticalActivity then stop;

        // Control flow: branch 2 sequence
        succession timeoutWaitToStop first timeoutWait then stop;
    }

    // ------------------------------------------------------------------
    // Workflow usage
    // ------------------------------------------------------------------

    action monitoredActivity : MonitoredActivity {
        doc /* The overall monitored workflow instance. */
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'stop'.",
    "count": 1,
    "lines": [
      61
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'stop'.",
    "count": 2,
    "lines": [
      73,
      76
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 1,
    "lines": [
      61
    ]
  }
]
```

### Generated round 3 (valid=False)

```sysml
package MonitoredActivityWorkflow {
    doc
    /*
     * Behavioral workflow specification of a monitored activity with concurrent
     * execution (fork) and forced termination control. Three reusable operations
     * are provided: monitoring the critical activity, executing the critical
     * activity, and waiting for a timeout condition. The monitored activity
     * forks on start into two parallel branches that both lead directly to a
     * shared stop step which terminates the enclosing monitored activity.
     */

    private import Actions::*;

    // ------------------------------------------------------------------
    // Reusable operations
    // ------------------------------------------------------------------

    action def MonitorCriticalActivity {
        doc /* Reusable operation: monitor the critical activity. */
    }

    action def ExecuteCriticalActivity {
        doc /* Reusable operation: execute the critical activity itself. */
    }

    action def WaitForTimeout {
        doc /* Reusable operation: wait for the timeout condition to elapse. */
    }

    // ------------------------------------------------------------------
    // Monitored activity: concurrent branches + forced termination
    // ------------------------------------------------------------------

    action def MonitoredActivity {
        doc
        /*
         * Upon starting, the monitored activity immediately forks into two
         * parallel branches executing concurrently:
         *   Branch 1: monitor action -> critical activity operation ->
         *             internal termination step (shared stop).
         *   Branch 2: timeout wait action -> shared stop.
         * The shared stop step is a named terminate action node whose
         * terminated occurrence is the enclosing monitored activity: reaching
         * it halts all remaining concurrent execution within this enclosing
         * activity, whether the critical task sequence completes normally or
         * the timeout branch elapses first.
         */

        // Branch 1 steps (monitoring path)
        action monitor : MonitorCriticalActivity;
        action criticalActivity : ExecuteCriticalActivity;

        // Branch 2 step (timeout path)
        action timeoutWait : WaitForTimeout;

        // Control nodes
        fork parallelFork;

        // Internal termination step, shared by both parallel paths.
        // Terminates the enclosing monitored activity and all of its
        // remaining concurrent execution.
        terminate action stop terminate monitoredActivity;

        // Control flow: start -> fork
        first start;
        then parallelFork;

        // Control flow: fork -> both concurrent branches
        succession forkToMonitor first parallelFork then monitor;
        succession forkToTimeoutWait first parallelFork then timeoutWait;

        // Control flow: branch 1 sequence
        succession monitorToCriticalActivity first monitor then criticalActivity;
        succession criticalActivityToStop first criticalActivity then stop;

        // Control flow: branch 2 sequence
        succession timeoutWaitToStop first timeoutWait then stop;
    }

    // ------------------------------------------------------------------
    // Workflow usage
    // ------------------------------------------------------------------

    action monitoredActivity : MonitoredActivity {
        doc /* The overall monitored workflow instance. */
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'terminate'",
    "count": 2,
    "lines": [
      62
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input ';' expecting 'then'",
    "count": 1,
    "lines": [
      65
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      87
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'start'.",
    "count": 1,
    "lines": [
      65
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'parallelFork'.",
    "count": 3,
    "lines": [
      66,
      69,
      70
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'monitor'.",
    "count": 2,
    "lines": [
      69,
      73
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'timeoutWait'.",
    "count": 2,
    "lines": [
      70,
      77
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'criticalActivity'.",
    "count": 2,
    "lines": [
      73,
      74
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'MonitoredActivity'.",
    "count": 1,
    "lines": [
      84
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An action must be typed by action definitions.",
    "count": 1,
    "lines": [
      84
    ]
  }
]
```

### Generated round 4 (valid=True)

```sysml
package MonitoredActivityWorkflow {
    doc
    /*
     * Behavioral workflow specification of a monitored activity with concurrent
     * execution (fork) and forced termination control. Three reusable operations
     * are provided: monitoring the critical activity, executing the critical
     * activity, and waiting for a timeout condition. The monitored activity
     * forks on start into two parallel branches that both lead directly to a
     * shared stop step which terminates the enclosing monitored activity.
     */

    private import Actions::*;

    // ------------------------------------------------------------------
    // Reusable operations
    // ------------------------------------------------------------------

    action def MonitorCriticalActivity {
        doc /* Reusable operation: monitor the critical activity. */
    }

    action def ExecuteCriticalActivity {
        doc /* Reusable operation: execute the critical activity itself. */
    }

    action def WaitForTimeout {
        doc /* Reusable operation: wait for the timeout condition to elapse. */
    }

    // ------------------------------------------------------------------
    // Monitored activity: concurrent branches + forced termination
    // ------------------------------------------------------------------

    action def MonitoredActivity {
        doc
        /*
         * Upon starting, the monitored activity immediately forks into two
         * parallel branches executing concurrently:
         *   Branch 1: monitor action -> critical activity operation ->
         *             internal termination step (shared stop).
         *   Branch 2: timeout wait action -> shared stop.
         * The shared stop step is a named action node that performs a terminate
         * action whose terminated occurrence is the enclosing monitored
         * activity: reaching it halts all remaining concurrent execution within
         * this enclosing activity, whether the critical task sequence completes
         * normally or the timeout branch elapses first.
         */

        // Branch 1 steps (monitoring path)
        action monitor : MonitorCriticalActivity;
        action criticalActivity : ExecuteCriticalActivity;

        // Branch 2 step (timeout path)
        action timeoutWait : WaitForTimeout;

        // Control nodes
        fork parallelFork;

        // Internal termination step, shared by both parallel paths.
        // Terminates the enclosing monitored activity and all of its
        // remaining concurrent execution.
        action stop {
            doc
            /*
             * Forced termination of the enclosing monitored activity occurrence,
             * halting every remaining concurrent branch of the workflow.
             */
            terminate monitoredActivity;
        }

        // Control flow: start -> fork
        first start then parallelFork;

        // Control flow: fork -> both concurrent branches
        succession forkToMonitor first parallelFork then monitor;
        succession forkToTimeoutWait first parallelFork then timeoutWait;

        // Control flow: branch 1 sequence
        succession monitorToCriticalActivity first monitor then criticalActivity;
        succession criticalActivityToStop first criticalActivity then stop;

        // Control flow: branch 2 sequence
        succession timeoutWaitToStop first timeoutWait then stop;
    }

    // ------------------------------------------------------------------
    // Workflow usage
    // ------------------------------------------------------------------

    action monitoredActivity : MonitoredActivity {
        doc /* The overall monitored workflow instance. */
    }
}
```

Compiler errors:

```json
[]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 18,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 18,
    "errors_after_import": 18,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'succession'",
        "count": 1,
        "lines": [
          68
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'from'",
        "count": 1,
        "lines": [
          68
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'to'",
        "count": 5,
        "lines": [
          68,
          69,
          72,
          73,
          76
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing 'first' at 'from'",
        "count": 4,
        "lines": [
          69,
          72,
          73,
          76
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          86
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'MonitoredActivity'.",
        "count": 1,
        "lines": [
          83
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 2,
        "lines": [
          73,
          76
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must have at least two related elements",
        "count": 4,
        "lines": [
          69,
          72,
          73,
          76
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An action must be typed by action definitions.",
        "count": 1,
        "lines": [
          83
        ]
      }
    ]
  },
  {
    "error_count_original": 3,
    "syntax_errors_present": false,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 3,
    "errors_after_import": 3,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'stop'.",
        "count": 1,
        "lines": [
          61
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'stop'.",
        "count": 2,
        "lines": [
          73,
          76
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 1,
        "lines": [
          61
        ]
      }
    ]
  },
  {
    "error_count_original": 16,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 16,
    "errors_after_import": 16,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'terminate'",
        "count": 2,
        "lines": [
          62
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input ';' expecting 'then'",
        "count": 1,
        "lines": [
          65
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          87
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'start'.",
        "count": 1,
        "lines": [
          65
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'parallelFork'.",
        "count": 3,
        "lines": [
          66,
          69,
          70
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'monitor'.",
        "count": 2,
        "lines": [
          69,
          73
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'timeoutWait'.",
        "count": 2,
        "lines": [
          70,
          77
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'criticalActivity'.",
        "count": 2,
        "lines": [
          73,
          74
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'MonitoredActivity'.",
        "count": 1,
        "lines": [
          84
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An action must be typed by action definitions.",
        "count": 1,
        "lines": [
          84
        ]
      }
    ]
  }
]
```

## blind_017

### Requirement

Specify a vehicle mass requirement derivation model named VehicleRequirementDerivation linking structural mass properties to derived subsystem limits. Define a vehicle component carrying an ISQ mass attribute and decomposing into two subcomponents, chassis and engine, each also carrying an ISQ mass attribute. Define a reusable requirement type named MassRequirement whose subject is a mass quantity, paired with a massLimit threshold attribute and a required constraint stating that mass must be less than or equal to massLimit. Instantiate three requirements from MassRequirement: vehicleMassRequirement bound to vehicle.mass, chassisMassRequirement bound to vehicle.chassis.mass, and engineMassRequirement bound to vehicle.engine.mass. Finally, establish a derivation connection linking vehicleMassRequirement as the original parent requirement to both chassisMassRequirement and engineMassRequirement as derived subsystem requirements.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 1,
  "usages": 23,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 3,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 4,
  "constraints": 1,
  "attributes": 4
}
```

### Reference model

```sysml
package VehicleRequirementDerivation {
	private import RequirementDerivation::*;
	
	part vehicle {
		attribute mass :> ISQ::mass;
		
		part chassis {
			attribute mass :> ISQ::mass;
		}
		
		part engine {
			attribute mass :> ISQ::mass;
		}
	}
	
	requirement def MassRequirement {
		subject mass :> ISQ::mass;
		attribute massLimit :> ISQ::mass;
		require constraint { mass <= massLimit }
	}
	
	requirement vehicleMassRequirement : MassRequirement {
		subject :>> mass = vehicle.mass;
	}
	
	requirement chassisMassRequirement : MassRequirement {
		subject :>> mass = vehicle.chassis.mass;
	}
	
	requirement engineMassRequirement : MassRequirement {
		subject :>> mass = vehicle.engine.mass;
	}
	
	#derivation connection {
		end #original ::> vehicleMassRequirement;
		end #derive ::> chassisMassRequirement;
		end #derive ::> engineMassRequirement;
	}
	
}
```

### Generated round 1 (valid=False)

```sysml
package VehicleRequirementDerivation {
    doc
    /*
     * Vehicle mass requirement derivation model.
     * Links the structural mass properties of the vehicle and its subsystems
     * to derived subsystem mass limits, with the vehicle mass requirement as
     * the original (parent) requirement of the derivation.
     */

    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import NumericalFunctions::*;

    /* ---------------------------------------------------------------
     * Structural mass properties
     * --------------------------------------------------------------- */

    part def Chassis {
        doc /* Vehicle chassis subcomponent carrying its own mass property. */
        attribute mass : ISQ::mass;
    }

    part def Engine {
        doc /* Vehicle engine subcomponent carrying its own mass property. */
        attribute mass : ISQ::mass;
    }

    part def Vehicle {
        doc /* Vehicle component decomposed into chassis and engine. */
        attribute mass : ISQ::mass;

        part chassis : Chassis[1];
        part engine : Engine[1];
    }

    part vehicle : Vehicle[1];

    /* ---------------------------------------------------------------
     * Reusable mass requirement type
     * --------------------------------------------------------------- */

    requirement def MassRequirement {
        doc
        /*
         * The mass of the subject shall be less than or equal to the
         * specified massLimit threshold.
         */

        subject mass : ISQ::mass;
        attribute massLimit : ISQ::mass;

        require constraint massWithinLimit {
            mass <= massLimit
        }
    }

    /* ---------------------------------------------------------------
     * Requirement instantiations bound to structural mass properties
     * --------------------------------------------------------------- */

    requirement vehicleMassRequirement : MassRequirement {
        doc /* Mass limit on the complete vehicle. */
        subject :>> mass = vehicle.mass;
    }

    requirement chassisMassRequirement : MassRequirement {
        doc /* Derived mass limit on the chassis subsystem. */
        subject :>> mass = vehicle.chassis.mass;
    }

    requirement engineMassRequirement : MassRequirement {
        doc /* Derived mass limit on the engine subsystem. */
        subject :>> mass = vehicle.engine.mass;
    }

    /* ---------------------------------------------------------------
     * Requirement derivation connection
     * --------------------------------------------------------------- */

    connection def MassRequirementDerivation {
        doc
        /*
         * Derivation link from one original parent requirement to the
         * subsystem requirements derived from it.
         */
        end originalRequirement : MassRequirement[1];
        end derivedRequirement : MassRequirement[1..*];
    }

    connection massRequirementDerivation : MassRequirementDerivation
        connect (vehicleMassRequirement, chassisMassRequirement, engineMassRequirement);
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 4,
    "lines": [
      21,
      26,
      31,
      51
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 4,
    "lines": [
      50,
      64,
      69,
      74
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 5,
    "lines": [
      54,
      64,
      69,
      74
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "End feature must have multiplicity 1",
    "count": 1,
    "lines": [
      88
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot have more than two ends",
    "count": 1,
    "lines": [
      92
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 9,
    "syntax_errors_present": false,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 9,
    "errors_after_import": 9,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 4,
        "lines": [
          21,
          26,
          31,
          51
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 4,
        "lines": [
          50,
          64,
          69,
          74
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 5,
        "lines": [
          54,
          64,
          69,
          74
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "End feature must have multiplicity 1",
        "count": 1,
        "lines": [
          88
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cannot have more than two ends",
        "count": 1,
        "lines": [
          92
        ]
      }
    ]
  }
]
```

## blind_018

### Requirement

This vehicle architecture pairs foundational component and interface definitions with three progressive configurations. The base library defines vehicles with mass, transmissions, axle assemblies, axles with left and right mounting ports, wheels with hub ports, and lugbolts with tightening torque. Directional ports carry drive and mounting torques, while a mounting interface routes transferred torque from an axle port to a hub port. Narrow-rim and wide-rim wheel templates specify four to five and four to six lugbolts, respectively.

The baseline configuration builds a front axle assembly with two narrow-rim wheels (four lugbolts at 10.0 N m) and a rear axle assembly with two wide-rim wheels (six lugbolts at 20.0 N m). The second configuration connects left and right axle ports to corresponding wheel hubs. The third configuration adds a transmission with a mating output drive port wired to a rear axle input port, establishing drive torque flow.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 10,
  "usages": 61,
  "ports": 20,
  "conjugated_ports": 2,
  "connections": 5,
  "flows": 2,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 4
}
```

### Reference model

```sysml
package VehicleDefinitions {
	doc
	/*
	 * Example vehicle definitions model.
	 */

	private import ScalarValues::*;
	private import Quantities::*;
	private import MeasurementReferences::*;
	private import ISQ::*;
	private import SI::*;
	
	/* PART DEFINITIONS */
	
	part def Vehicle {
		attribute mass :> ISQ::mass;
	}
	part def Transmission;	
	part def AxleAssembly;
	part def Axle {
		port leftMountingPoint: AxleMountIF;
		port rightMountingPoint: AxleMountIF;
	}
	part def Wheel {
		port hub: WheelHubIF;
	}
	part def Lugbolt {
		attribute tighteningTorque :> ISQ::torque;
	}
	
	/* PORT DEFINITIONS */
	
	port def DriveIF { 
		in driveTorque :> ISQ::torque;
	}
	
	port def AxleMountIF { 
		out transferredTorque :> ISQ::torque;
	}
	
	port def WheelHubIF { 
		in appliedTorque :> ISQ::torque;
	}
	
	/* INTERFACE DEFINITIONS */
	
	interface def Mounting {
		doc /* The definition of the interface for mounting a Wheel to an Axle. */
		end axleMount: AxleMountIF;
		end hub: WheelHubIF;
		
		flow axleMount.transferredTorque to hub.appliedTorque;
	}
}

package VehicleUsages {
	doc
	/*
	 * Example usages of elements from the vehicle definitions model.
	 */

	private import SI::N;
	private import SI::m;
	private import ScalarFunctions::*;

	public import VehicleDefinitions::*;

	/* VALUES */	 
	T1 = 10.0 [N * m];
	T2 = 20.0 [N * m];
	
	/* PARTS */	
	part narrowRimWheel: Wheel {
		doc /* Narrow-rim wheel configuration with 4 to 5 lugbolts. */

		part lugbolt: Lugbolt[4..5];
	}
	
	part wideRimWheel: Wheel {
		doc /* Wide-rim wheel configuration with 4 to 6 lugbolts. */	

		part lugbolt: Lugbolt[4..6];
	}

	part vehicle_C1: Vehicle {
		doc /* Basic Vehicle configuration showing a part hierarchy. */

		part frontAxleAssembly: AxleAssembly {
			part frontWheel[2] subsets narrowRimWheel {
				part redefines lugbolt[4] {
					attribute redefines tighteningTorque = T1;
				}
			}
			part frontAxle: Axle;
		}		
		part rearAxleAssembly: AxleAssembly {
			part rearWheel[2] subsets wideRimWheel {
				part redefines lugbolt[6] {
					attribute redefines tighteningTorque = T2;
				}
			}
			part rearAxle: Axle;			
		}
	}
	
	part vehicle_C2 subsets vehicle_C1 {
		doc /* Specialized configuration with part-specific ports. */

		part redefines frontAxleAssembly {
			part leftFrontWheel subsets frontWheel = frontWheel#(1);
			part rightFrontWheel subsets frontWheel = frontWheel#(2);
			
			interface leftFrontMount: Mounting connect 
				frontAxle.leftMountingPoint to leftFrontWheel.hub;
				
			interface rightFrontMount: Mounting connect 
				frontAxle.rightMountingPoint to rightFrontWheel.hub;
		}
		
		part rearAxleAssembly redefines vehicle_C1::rearAxleAssembly {
			part leftRearWheel subsets rearWheel = rearWheel#(1);
			part rightRearWheel subsets rearWheel = rearWheel#(2);

			interface leftRearMount: Mounting connect 
				rearAxle.leftMountingPoint to leftRearWheel.hub;
				
			interface rightRearMount: Mounting connect 
				rearAxle.rightMountingPoint to rightRearWheel.hub;
		}		
	}
	
	part vehicle_C3 subsets vehicle_C2 {
		doc /* Further specialized configuration with a connection to a deeply-nested port. */

		
		part transmission: Transmission {
			port drive: ~DriveIF;
		}
		
		part redefines rearAxleAssembly {
			part redefines rearAxle {
				port drive: DriveIF;
			}
		}
		
		interface driveShaft connect 
			transDrive ::> transmission.drive to axleDrive ::> rearAxleAssembly.rearAxle.drive {
			flow transDrive.driveTorque to axleDrive.driveTorque;
		}		
	}
}

```

### Generated round 1 (valid=False)

```sysml
package VehicleArchitecture {

    import ISQ::*;
    import SI::*;

    package VehicleLibrary {

        port def DriveOutputPort {
            out item driveTorque : ISQ::TorqueValue;
        }

        port def DriveInputPort {
            in item driveTorque : ISQ::TorqueValue;
        }

        port def AxleMountingPort {
            out item mountingTorque : ISQ::TorqueValue;
        }

        port def HubPort {
            in item mountingTorque : ISQ::TorqueValue;
        }

        connection def MountingInterface {
            end axleSide : AxleMountingPort;
            end hubSide : HubPort;
        }

        part def Lugbolt {
            attribute tighteningTorque : ISQ::TorqueValue;
        }

        part def NarrowRimLugbolt :> Lugbolt {
            attribute tighteningTorque : ISQ::TorqueValue :>> Lugbolt::tighteningTorque = 10.0 [N*m];
        }

        part def WideRimLugbolt :> Lugbolt {
            attribute tighteningTorque : ISQ::TorqueValue :>> Lugbolt::tighteningTorque = 20.0 [N*m];
        }

        part def Wheel {
            port hubPort : HubPort;
            part lugbolts[0..*] : Lugbolt;
        }

        part def NarrowRimWheel :> Wheel {
            part lugbolts[4..5] : NarrowRimLugbolt :>> Wheel::lugbolts;
        }

        part def WideRimWheel :> Wheel {
            part lugbolts[4..6] : WideRimLugbolt :>> Wheel::lugbolts;
        }

        part def FrontNarrowRimWheel :> NarrowRimWheel {
            part lugbolts[4] : NarrowRimLugbolt :>> NarrowRimWheel::lugbolts;
        }

        part def RearWideRimWheel :> WideRimWheel {
            part lugbolts[6] : WideRimLugbolt :>> WideRimWheel::lugbolts;
        }

        part def Axle {
            port leftMountingPort : AxleMountingPort;
            port rightMountingPort : AxleMountingPort;
        }

        part def AxleAssembly {
            part axle : Axle;
            part leftWheel : Wheel;
            part rightWheel : Wheel;
            port inputDrivePort : DriveInputPort;
        }

        part def FrontAxleAssembly :> AxleAssembly {
            part leftWheel : FrontNarrowRimWheel :>> AxleAssembly::leftWheel;
            part rightWheel : FrontNarrowRimWheel :>> AxleAssembly::rightWheel;
        }

        part def RearAxleAssembly :> AxleAssembly {
            part leftWheel : RearWideRimWheel :>> AxleAssembly::leftWheel;
            part rightWheel : RearWideRimWheel :>> AxleAssembly::rightWheel;
        }

        part def Transmission {
            port outputDrivePort : DriveOutputPort;
        }

        part def Vehicle {
            attribute mass : ISQ::MassValue;
            part transmission[0..1] : Transmission;
            part frontAxleAssembly : AxleAssembly;
            part rearAxleAssembly : AxleAssembly;
        }
    }

    package VehicleConfigurations {
        import VehicleLibrary::*;

        part def BaselineVehicle :> Vehicle {
            part frontAxleAssembly : FrontAxleAssembly :>> Vehicle::frontAxleAssembly;
            part rearAxleAssembly : RearAxleAssembly :>> Vehicle::rearAxleAssembly;
        }

        part def ConnectedVehicle :> BaselineVehicle {
            connect frontAxleAssembly.axle.leftMountingPort to frontAxleAssembly.leftWheel.hubPort;
            connect frontAxleAssembly.axle.rightMountingPort to frontAxleAssembly.rightWheel.hubPort;
            connect rearAxleAssembly.axle.leftMountingPort to rearAxleAssembly.leftWheel.hubPort;
            connect rearAxleAssembly.axle.rightMountingPort to rearAxleAssembly.rightWheel.hubPort;

            flow frontLeftMountingTorque : ISQ::TorqueValue from frontAxleAssembly.axle.leftMountingPort to frontAxleAssembly.leftWheel.hubPort;
            flow frontRightMountingTorque : ISQ::TorqueValue from frontAxleAssembly.axle.rightMountingPort to frontAxleAssembly.rightWheel.hubPort;
            flow rearLeftMountingTorque : ISQ::TorqueValue from rearAxleAssembly.axle.leftMountingPort to rearAxleAssembly.leftWheel.hubPort;
            flow rearRightMountingTorque : ISQ::TorqueValue from rearAxleAssembly.axle.rightMountingPort to rearAxleAssembly.rightWheel.hubPort;
        }

        part def DrivenVehicle :> ConnectedVehicle {
            part transmission[1] : Transmission :>> Vehicle::transmission;
            connect transmission.outputDrivePort to rearAxleAssembly.inputDrivePort;
            flow rearDriveTorque : ISQ::TorqueValue from transmission.outputDrivePort to rearAxleAssembly.inputDrivePort;
        }

        part baselineVehicle : BaselineVehicle;
        part connectedVehicle : ConnectedVehicle;
        part drivenVehicle : DrivenVehicle;
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'import' expecting '}'",
    "count": 2,
    "lines": [
      3,
      97
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 3,
    "lines": [
      3,
      4,
      97
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at '}'",
    "count": 1,
    "lines": [
      125
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ISQ::TorqueValue'.",
    "count": 12,
    "lines": [
      9,
      13,
      17,
      21,
      30,
      34,
      38,
      110,
      111,
      112,
      113,
      119
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'N'.",
    "count": 2,
    "lines": [
      34,
      38
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'm'.",
    "count": 2,
    "lines": [
      34,
      38
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ISQ::MassValue'.",
    "count": 1,
    "lines": [
      89
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Classifier 'Vehicle'.",
    "count": 1,
    "lines": [
      99
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'Vehicle::frontAxleAssembly'.",
    "count": 1,
    "lines": [
      100
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'Vehicle::rearAxleAssembly'.",
    "count": 1,
    "lines": [
      101
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'FrontAxleAssembly'.",
    "count": 1,
    "lines": [
      100
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'RearAxleAssembly'.",
    "count": 1,
    "lines": [
      101
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'axle'.",
    "count": 8,
    "lines": [
      105,
      106,
      107,
      108,
      110,
      111,
      112,
      113
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'leftMountingPort'.",
    "count": 4,
    "lines": [
      105,
      107,
      110,
      112
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'leftWheel'.",
    "count": 4,
    "lines": [
      105,
      107,
      110,
      112
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'hubPort'.",
    "count": 8,
    "lines": [
      105,
      106,
      107,
      108,
      110,
      111,
      112,
      113
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'rightMountingPort'.",
    "count": 4,
    "lines": [
      106,
      108,
      111,
      113
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'rightWheel'.",
    "count": 4,
    "lines": [
      106,
      108,
      111,
      113
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'Vehicle::transmission'.",
    "count": 1,
    "lines": [
      117
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Transmission'.",
    "count": 1,
    "lines": [
      117
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'outputDrivePort'.",
    "count": 2,
    "lines": [
      118,
      119
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'inputDrivePort'.",
    "count": 2,
    "lines": [
      118,
      119
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 2,
    "lines": [
      6,
      97
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An occurrence, item or part must be typed by occurrence definitions.",
    "count": 7,
    "lines": [
      9,
      13,
      17,
      21,
      100,
      101,
      117
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 4,
    "lines": [
      30,
      34,
      38,
      89
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Should be a measurement reference (unit).",
    "count": 2,
    "lines": [
      34,
      38
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 4,
    "lines": [
      34,
      38
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A flow usage must be typed by flow definitions.",
    "count": 5,
    "lines": [
      110,
      111,
      112,
      113,
      119
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 82,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 82,
    "errors_after_import": 82,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 2,
        "lines": [
          3,
          97
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 3,
        "lines": [
          3,
          4,
          97
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at '}'",
        "count": 1,
        "lines": [
          125
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ISQ::TorqueValue'.",
        "count": 12,
        "lines": [
          9,
          13,
          17,
          21,
          30,
          34,
          38,
          110,
          111,
          112,
          113,
          119
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'N'.",
        "count": 2,
        "lines": [
          34,
          38
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'm'.",
        "count": 2,
        "lines": [
          34,
          38
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ISQ::MassValue'.",
        "count": 1,
        "lines": [
          89
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Classifier 'Vehicle'.",
        "count": 1,
        "lines": [
          99
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'Vehicle::frontAxleAssembly'.",
        "count": 1,
        "lines": [
          100
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'Vehicle::rearAxleAssembly'.",
        "count": 1,
        "lines": [
          101
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'FrontAxleAssembly'.",
        "count": 1,
        "lines": [
          100
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'RearAxleAssembly'.",
        "count": 1,
        "lines": [
          101
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'axle'.",
        "count": 8,
        "lines": [
          105,
          106,
          107,
          108,
          110,
          111,
          112,
          113
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'leftMountingPort'.",
        "count": 4,
        "lines": [
          105,
          107,
          110,
          112
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'leftWheel'.",
        "count": 4,
        "lines": [
          105,
          107,
          110,
          112
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'hubPort'.",
        "count": 8,
        "lines": [
          105,
          106,
          107,
          108,
          110,
          111,
          112,
          113
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'rightMountingPort'.",
        "count": 4,
        "lines": [
          106,
          108,
          111,
          113
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'rightWheel'.",
        "count": 4,
        "lines": [
          106,
          108,
          111,
          113
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'Vehicle::transmission'.",
        "count": 1,
        "lines": [
          117
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Transmission'.",
        "count": 1,
        "lines": [
          117
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'outputDrivePort'.",
        "count": 2,
        "lines": [
          118,
          119
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'inputDrivePort'.",
        "count": 2,
        "lines": [
          118,
          119
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 2,
        "lines": [
          6,
          97
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An occurrence, item or part must be typed by occurrence definitions.",
        "count": 7,
        "lines": [
          9,
          13,
          17,
          21,
          100,
          101,
          117
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 4,
        "lines": [
          30,
          34,
          38,
          89
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Should be a measurement reference (unit).",
        "count": 2,
        "lines": [
          34,
          38
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 4,
        "lines": [
          34,
          38
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A flow usage must be typed by flow definitions.",
        "count": 5,
        "lines": [
          110,
          111,
          112,
          113,
          119
        ]
      }
    ]
  }
]
```

## blind_019

### Requirement

This specification defines a framework for systems of measurement units and scales aligned with the International System of Units (ISO/IEC 80000) and US Customary Units (NIST SP 811). Measurement units and scales generalize under a shared measurement reference abstraction, allowing any quantity to be represented as a numerical value paired with a reference. Actual units instantiate simple or derived unit types with matching quantity dimensions, and each system of units designates exactly one base unit per base quantity, such as m, kg, s, A, K, mol, and cd for SI, to enable automated unit conversion.

Standalone units represent ratio scales with shared zero points and conversion factors defined by convention or decimal and binary prefixes. The architecture also supports ordinal, interval, cyclic ratio, and logarithmic scales alongside custom unit libraries.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 0,
  "usages": 0,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
package '15_07-System of Units and Scales' {
    private import ISQ::*;
    private import USCustomaryUnits::*;

	/*
	 * A System of Units and Scales is represented by a model library package.
	 * 
	 * Its structure is modeled after the International System of Units -- Système Internationale d'Unités, abbreviated to SI -- as defined in ISO/IEC 80000:
	 * - Measurement units and scales are generalized to a common super type MeasurementReference.
	 * - A particular quantity is modeled as the tuple of a numerical value (i.e. a mathematical number) and a MeasurementReference.
	 * - An actual measurement unit is modeled as a usage of a specialization of either SimpleUnit or DerivedUnit, e.g. TimeUnit or ForceUnit,
	 *   see the SI package.
	 * - The quantity dimension of the actual unit usage must match the quantity dimension of the generic quantity unit definition that it is a usage of.
	 * - A system of units and scales must define exactly one selected base unit for each base quantity in the associated system of quantities. The collection of 
	 *   base units forms the foundation for automated quantity value conversion between any pair of compatible units and/or scales.
	 * - If only a measurement unit is used on a quantity value, it implies expression on a ratio scale, in other words only the ratio between the actual quantity value,
	 *   and the defined unit value is of importance. On ratio scales for one kind of quantity that only differ in their unit (e.g. metre and inch) 
	 *   zero is zero no matter what unit is selected.
	 * - A unit may carry a conversion factor definition w.r.t. to another reference unit. It can be a conversion by convention (e.g. between metre and foot) or 
	 *   via an ISO/IEC 80000 prefix symbol that indicates a decimal or binary multiple or sub-multiple (e.g. kilo, nano, mega, kibi, mebi, ...). See package SIPrefixes. 
	 * - In addition to measurement units / ratio scales also other types of measurement scales are supported. The additional scales are:
	 *   - ordinal scales (e.g. Beaufort wind force, Richter Scale, Rockwell C hardness scale), 
	 *   - interval scales (e.g. absolute temperature in deg C or F), 
	 *   - cyclic ratio scales (e.g. rotation angle with modulus 360 degree), 
	 *   - logarithmic scales (e.g. dB(A) or dBA sound pressure level w.r.t. a reference ambient pressure, dB(m) or dBm power ratio w.r.t. 1 mW).
	 * - Any base unit quantity is modeled as a specialization of a SimpleUnit. This specialized SimpleUnit (e.g. MassUnit) defines one base unit vector (with power one by definition)
	 *   that establishes a base quantity dimension for the system of quantities, without committing yet to a particular choice of measurement unit.
	 * 
	 * The International System of Units (SI) as defined in ISO/IEC 80000 as well as the US Customary System of Units as defined by NIST SP 811
	 * are added as predefined model libraries to SysML v2.
	 * However, this does not prevent to model any other system of units and scales in another model library and use it.
	 */
	 
	 /*
	  * Above capabilities were implemented in:
	  * - standard library MeasurementReferences:
      *   TensorMeasurementReference, VectorMeasurementReference, ScalarMeasurementReference,
      *   MeasurementUnit, OrdinalScale, IntervalScale, CyclicRatioScale, LogarithmicScale, 
      *   SystemOfUnits
	  * - standard library SI:
	  *   attribute <si> 'ISO/IEC 80000 International System of Units' : SystemOfUnits
      *     :>> systemOfQuantities = isq;
      *     :>> baseUnits = (m, kg, s, A, K, mol, cd);
      *   }
	  */
}

```

### Generated round 1 (valid=False)

```sysml
// No extracted source
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "Empty extracted SysML source.",
    "count": 1,
    "lines": [
      1
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 1,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 1,
    "errors_after_import": 1,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "Empty extracted SysML source.",
        "count": 1,
        "lines": [
          1
        ]
      }
    ]
  }
]
```

## blind_020

### Requirement

Model an Arrowhead Framework profile, metadata, core cloud library, and Norwegian chemical factory monitoring use case. Define systems of systems, local clouds, systems, service ports, nested interface ports, service method actions, semantic metadata, and core registry, authorization, and orchestration systems. In the Norwegian cloud, specify a JSON pull service with directional HTTP and MQTT interface ports exchanging call, result, publish, subscribe, and item return signals. Connect TellUConsumer, APISProducer on port 6565, and APISConsumer on port 1 to an MQTTServer broker and the service registry via mating ports. Define node state machines: TellUConsumer sends a call and transitions to a wait state, APISProducer publishes a topic and handles call triggers via a give items action, APISConsumer subscribes and enters an idle state, and MQTTServer transitions across publish, subscribe, and idle forwarding states.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 30,
  "usages": 222,
  "ports": 17,
  "conjugated_ports": 1,
  "connections": 13,
  "flows": 0,
  "states": 10,
  "transitions": 6,
  "actions": 4,
  "requirements": 0,
  "constraints": 0,
  "attributes": 23
}
```

### Reference model

```sysml
library package AHFProfileLib {
	// Systems and Services and their functionalities
	private import ScalarValues::*;
	
	// Design level
	port def SD{
		doc /* Service definition */
		
		attribute serviceDefinition:String;
		attribute serviceURL:String;
		attribute intrfce_protocol:String; // which may be "REST" or "MQTT" etc.		 
	}	
		
	part def SysLocalCloudsDesign {
		doc /* System of Systems Definition */	

		// System of Local Clouds 
		part locclouds:LocalCloudDesign[1..*];
	}
	
	part system_of_systems:SysLocalCloudsDD; // defining a top level usage
	
	part def LocalCloudDesign {
		doc /* Local Cloud definition */

		part systems:SysD[1..*];	
	}

	part def SysD {
		doc /* System definitions */	

		port services: SD[1..*];
		attribute systemname: String;
		attribute address: String;
		attribute portno: Integer;
	}	

	// Design Description level
	port def IDD :> SD{
		doc /* Interface Design Description of services */
		
		attribute encoding_kind:String;
	}
	
	port def SDDD :> SD{
		doc /* Service Definition Design Description */
		
		port idds:IDD[*]; // nested protocol-specific services
	}	

	part def SysLocalCloudsDD :> SysLocalCloudsDesign {
		doc /* System of Systems Detailed Description */	

		part :>> locclouds:LocalCloudDD[1..*]; // the descriptions
	}

	part def LocalCloudDD :> LocalCloudDesign {
		part :>> systems:SysDD[1..*];
	}

	part def SysDD :> SysD{
		doc /* System Detailed Description */

		port :>> services:SDDD;
		action ServiceMethod[1..*]; //means general behaviors
	}
}

library package AHFProfileMetadata{
	private import Metaobjects::SemanticMetadata;
	private import AHFProfileLib::*;

	port global_sd:SD;
	metadata def <service> SDMetadata :> SemanticMetadata{
		// :>> baseType = system_of_systems.locclouds.systems.services meta SysML::PortUsage;
		// :>> baseType = SysD::services meta SysML::PortUsage;
		:>> baseType default global_sd meta SysML::PortUsage;
	}
	
	metadata def <sos> SysLocalCloudsMetadata :> SemanticMetadata{
		:>> baseType = system_of_systems meta SysML::PartUsage;
	}
	
	metadata def <cloud> LocalCloudsMetadata :> SemanticMetadata{
		:>> baseType default system_of_systems::locclouds meta SysML::PartUsage;
	}
	
	metadata def <system> SysDMetadata :> SemanticMetadata{
		:>> baseType default system_of_systems::locclouds::systems meta SysML::PartUsage;
		// :>> baseType default LocalCloudDesign::systems meta SysML::PartUsage;
	}

	metadata def <idd> IDDMetadata :> SDMetadata{
		// :>> baseType = system_of_systems.locclouds.systems.services.idd meta SysML::PortUsage;
		:>> baseType = SDDD::idds meta SysML::PortUsage;
		// :>> global_sddd.idd;
	}

	port global_sddd:SDDD;
	metadata def <servicedd> SDDDMetadata :> SDMetadata {
		// :>> baseType = system_of_systems.locclouds.systems.services meta SysML::PortUsage;
		:>> baseType = global_sddd meta SysML::PortUsage;
	}
	
	metadata def <clouddd> LocalCloudsDDMetadata :> LocalCloudsMetadata{
		:>> baseType = system_of_systems::locclouds meta SysML::PartUsage;
	}
	
	part global_clouddd:LocalCloudDD;
	part global_systemsdd:SysDD;
	metadata def <systemdd> SysDDMetadata :> SysDMetadata{
		// :>> baseType = system_of_systems.locclouds.systems meta SysML::PartUsage;
		//:>> baseType = LocalCloudDD::systems meta SysML::PartUsage;
		:>> baseType = global_systemsdd meta SysML::PartUsage;
	}	
	
}

// /** Mandatory Services and Systems */
library package AHFCoreLib {
	private import AHFProfileLib::*;
	private import ScalarValues::*;
	private import AHFProfileMetadata::*;

	#service port def ServiceDiscovery {
		// The functionalities as Requests (Operations) cannot be defined yet
		// We could consider using flows to designate the functionalities
	}
	
	#service port def ServiceDiscoveryDD :> ServiceDiscovery{
	}
		
	#service port def Authorisation {
		attribute publickey:String; // just as examples
	}

	#service port def AuthorisationDD :> Authorisation{
	}

	
	#clouddd ArrowheadCore{
		// /** Design Level */
		// First the system definitions (SysD) of core systems
		
		#system service_registry {
			#service serviceDiscovery : ServiceDiscovery ;
		}
		
		#system authorization{
			#service authorisation : Authorisation;
			attribute protocol:String = "HTTP";
		}
		
		#system orchestrationDesign; // just indicated for now
		
		// /** Design Description level */		
		#systemdd service_registry_DD :> service_registry{
			#servicedd :>> serviceDiscovery:ServiceDiscoveryDD {
				#idd serviceDiscovery_HTTP ;// nested port for HTTP protocol
				// here we refer the functionalities like operation Register etc.
				#idd serviceDiscovery_MQTT ; // nested port for MQTT protocol
			}
		}
		
		#systemdd authorization_DD :> authorization{
			#servicedd :>> authorisation {
				#idd authorisation_HTTP ; // nested port for HTTP protocol
				#idd authorisation_MQTT ; // nested port for MQTT protocol
			}
			action Echo_behavior :> ServiceMethod;
		}
	}
}

package AHFNorway {
	doc /* This is the Norwegian use-case for Arrowhead Framework */
	// The use-case is for Productive4.0 and Arrowhead Tools
	// The system is taken from a chemical factory
	// This is focusing on the monitoring of products when delivered
	private import AHFProfileLib::*;
	private import AHFProfileMetadata::*;
	private import AHFCoreLib::**;
	private import ScalarValues::*;

	#service def APISService {
		doc /* Service design */		

		attribute :>> serviceDefinition = "APISPullService";
		attribute :>> intrfce_protocol = "{JSON}";
		attribute :>> serviceURL = "pull";
	}

	#servicedd port def APIS_DD :> APISService {
		doc /* Service design description with nested protocol-specific ports */	

		#idd port APIS_HTTP {
			// the asynch implementation of synchronous remote calls
			out cll:CallGiveItems;
			in retrn:ResultGiveItems;
		}
		
		#idd port APIS_MQTT  {
			// GetAllItems functionality
			out pub:Publish;
			out retall:Return_AllItems;
			in subscr:Subscribe;
		}
	}
	
	// Asynchronous signals
	attribute def Publish {nametopic:String;}
	attribute def Subscribe{nametopic:String;}
	attribute def Return_AllItems {itms:String;}
	attribute def Subscribe_giveItems{itms:String;}
	attribute def Return_Ack{ack:Boolean;}
	
	// Signals for implementing the remote procedure call by asynch signals
	attribute def CallGiveItems{itms:String; } 
	attribute def ResultGiveItems{ack:Boolean;}
	
	#clouddd AHFNorway_LocalCloudDD :> ArrowheadCore {	
		#systemdd TellUConsumer {
			#servicedd serviceDiscovery:~ServiceDiscoveryDD ; // communicating with ServiceRegistry
			#servicedd apisp:APIS_DD ;
			
			attribute :>> systemname = "UngerApisClient";
			attribute :>> address = "Unger_network_ip";
			attribute :>> portno = 0;
						
			// We want an operation call to GiveItems, and actually sending the payload
			// Call apisp::APIS_HTTP::giveItems(in allitems: String = "All the items", out ackback:Boolean);
			
			state TellUbehavior{
				entry send new CallGiveItems("All the items") via apisp.APIS_HTTP;
				then Wait;
				state Wait;
					accept rs:ResultGiveItems
					// Here do whatever about the result rs.ret 
				then Wait;
			}
						
		}
		
		#systemdd APISProducer {
			#servicedd serviceDiscovery:~ServiceDiscoveryDD ; // communicating with ServiceRegistry
			#servicedd tellu:~APIS_DD; // providing the APISService
			#servicedd apisc:APIS_DD ; // talking to APISConsumer
			
			:>> systemname = "PrediktorApisServer";
			:>> address = "Prediktor_network_ip";
			:>> portno = 6565;
			attribute x:Boolean;
			
			action giveItems :> ServiceMethod
			 {  in itms:String; out ack:Boolean;
			 	/* Forward itms and return an ack */
			 	first start;
			 	then send new Return_AllItems(itms) via apisc.APIS_MQTT;
			 	success = true;
			 	bind ack = success;
			 }
			
			state APISPbehavior{
				entry send new Publish("Return_AllItems") via apisc.APIS_MQTT;
				then WaitOnData; 
				
				state WaitOnData;
					accept cl:CallGiveItems via tellu.APIS_HTTP
					do action {
						first start;
						then action giveItems{ in itms=cl.itms; out ack=x; }
						then send new ResultGiveItems(x) via tellu.APIS_HTTP;
					}
				then WaitOnData;		
			}
		}
		
		#systemdd APISConsumer {
			#servicedd serviceDiscovery:~ServiceDiscovery ; // communicating with ServiceRegistry
			#servicedd apisp:~APIS_DD ;
			:>> systemname = "TellUClient";
			:>> address = "Prediktor_network_ip";
			:>> portno = 1;
			
			// Now sending signal to the remote behavior through the port functionality
			state MQTT_APISP {
				entry send new Subscribe("Return_AllItems") via apisp.APIS_MQTT; 
				then Idle;		
				state Idle;
					accept Return_AllItems via apisp.APIS_MQTT
					// Get the stuff and do something with them
					then Idle;
			}
		}
 		
 		part MQTTServer {
 			port getTopic:~APIS_DD;
 			port giveTopic:APIS_DD;
 			
 			state Serve{				
 				entry;
 				then Publ;
 				state Publ;
 					accept pub:Publish via getTopic.APIS_MQTT
 					// store information about who will provide "Publish::nametopic"
 				then Subsr;
 				
 				state Subsr;
 					accept Subscribe via giveTopic.APIS_MQTT
 					// store information about who want to receive "Subscribe::nametopic"
 				then Idle;
 				
 				state Idle;
 					accept retrnall:Return_AllItems via getTopic.APIS_MQTT
 					do send retrnall via giveTopic.APIS_MQTT
 				then Idle;
 			} 			
 		}
 				
 		connect APISProducer.apisc to MQTTServer.getTopic; 
 		connect MQTTServer.giveTopic to APISConsumer.apisp; 
		
 		connect TellUConsumer.apisp to APISProducer.tellu; 
 		
 		// Then we need to connect the application systems to the mandatory systems
 		connect APISProducer.serviceDiscovery to service_registry.serviceDiscovery;
 		connect TellUConsumer.serviceDiscovery to service_registry.serviceDiscovery;
 		connect APISConsumer.serviceDiscovery to service_registry.serviceDiscovery;
 		
 		// Same procedure for the other mandatory services
		
	}
	
}

```

### Generated round 1 (valid=False)

```sysml
package ArrowheadFrameworkModel {
    doc
    /*
     * Arrowhead Framework model:
     *   1. ArrowheadProfile          - SysML v2 profile (metadata / stereotypes)
     *   2. ArrowheadSemanticMetadata - semantic (ontology based) metadata
     *   3. ArrowheadCoreLibrary      - core cloud library: items, ports, interfaces,
     *                                  service method actions, state machines,
     *                                  registry / authorization / orchestration systems
     *   4. ArrowheadRequirements     - constraint and requirement definitions
     *   5. NorwegianChemicalFactoryUseCase - Norwegian local cloud, JSON pull service,
     *                                  TellUConsumer, APISProducer (6565), APISConsumer (1),
     *                                  MQTTServer broker, chemical plant, verification.
     */

    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import NumericalFunctions::*;
    private import Time::*;

    // =====================================================================
    // 1. ARROWHEAD FRAMEWORK PROFILE
    // =====================================================================
    package ArrowheadProfile {
        private import ScalarValues::*;

        metadata def ArrowheadElementMetadata {
            attribute identifier : String;
            attribute description : String;
        }

        metadata def SystemOfSystemsMetadata :> ArrowheadElementMetadata {
            attribute soSName : String;
            attribute soSOwner : String;
        }

        metadata def LocalCloudMetadata :> ArrowheadElementMetadata {
            attribute cloudName : String;
            attribute cloudOperator : String;
            attribute secureMode : Boolean;
        }

        metadata def ArrowheadSystemMetadata :> ArrowheadElementMetadata {
            attribute systemName : String;
            attribute address : String;
            attribute portNumber : Integer;
            attribute authenticationInfo : String;
        }

        metadata def ProducerMetadata :> ArrowheadSystemMetadata;
        metadata def ConsumerMetadata :> ArrowheadSystemMetadata;

        metadata def CoreSystemMetadata :> ArrowheadSystemMetadata {
            attribute mandatory : Boolean;
            attribute coreServiceName : String;
        }

        metadata def ServiceRegistryMetadata :> CoreSystemMetadata;
        metadata def AuthorizationMetadata :> CoreSystemMetadata;
        metadata def OrchestrationMetadata :> CoreSystemMetadata;

        metadata def ArrowheadServiceMetadata :> ArrowheadElementMetadata {
            attribute serviceDefinition : String;
            attribute serviceURI : String;
            attribute serviceVersion : Integer;
        }

        metadata def ServicePortMetadata :> ArrowheadElementMetadata {
            attribute interfaceName : String;
            attribute secure : Boolean;
        }

        metadata def InterfacePortMetadata :> ArrowheadElementMetadata {
            attribute protocolName : String;
            attribute direction : String;
        }

        metadata def SemanticAnnotationMetadata :> ArrowheadElementMetadata {
            attribute typeIRI : String;
            attribute ontologyIRI : String;
        }
    }

    // =====================================================================
    // 2. SEMANTIC METADATA
    // =====================================================================
    package ArrowheadSemanticMetadata {
        private import ScalarValues::*;
        private import ISQ::*;

        enum def InteractionPattern {
            enum pull;
            enum push;
            enum publishSubscribe;
        }

        enum def Encoding {
            enum JSON;
            enum XML;
            enum SenML;
            enum CBOR;
        }

        enum def Protocol {
            enum HTTP;
            enum HTTPS;
            enum MQTT;
            enum CoAP;
            enum TCP;
        }

        enum def SecurityType {
            enum NONE;
            enum CERTIFICATE;
            enum TOKEN;
        }

        enum def Ontology {
            enum SOSA_SSN;
            enum SAREF;
            enum QUDT;
            enum ArrowheadOntology;
        }

        item def SemanticTriple {
            attribute subjectIRI : String;
            attribute predicateIRI : String;
            attribute objectIRI : String;
        }

        item def SemanticAnnotation {
            attribute annotationIRI : String;
            attribute ontology : Ontology;
            item triple : SemanticTriple[1..*];
        }

        item def SystemMetadata {
            attribute systemName : String;
            attribute address : String;
            attribute portNumber : Integer;
            attribute authenticationInfo : String;
            item semantics : SemanticAnnotation[0..*];
        }

        item def ServiceMetadata {
            attribute serviceDefinition : String;
            attribute serviceURI : String;
            attribute version : Integer;
            attribute interaction : InteractionPattern;
            attribute encoding : Encoding;
            attribute protocol : Protocol;
            attribute security : SecurityType;
            attribute validUntil : ISQ::TimeValue;
            item semantics : SemanticAnnotation[0..*];
        }
    }

    // =====================================================================
    // 3. ARROWHEAD CORE CLOUD LIBRARY
    // =====================================================================
    package ArrowheadCoreLibrary {
        private import ScalarValues::*;
        private import ISQ::*;
        private import SI::*;
        private import NumericalFunctions::*;
        private import ArrowheadProfile::*;
        private import ArrowheadSemanticMetadata::*;

        // -----------------------------------------------------------------
        // 3.1 Items / signals exchanged by the JSON pull service
        // -----------------------------------------------------------------
        item def ArrowheadSignal {
            attribute serviceDefinition : String;
            attribute timeStamp : ISQ::TimeValue;
        }

        item def JSONDocument {
            attribute encoding : Encoding = Encoding::JSON;
            attribute schemaIRI : String;
            attribute content : String;
        }

        item def MeasurementItem {
            attribute itemName : String;
            attribute semanticTypeIRI : String;
            attribute measuredValue : Real;
            attribute unitIRI : String;
            attribute qualityFlag : String;
            attribute sampleTime : ISQ::TimeValue;
        }

        item def CallSignal :> ArrowheadSignal {
            attribute callerSystemName : String;
            attribute requestedServiceDefinition : String;
            attribute requestURI : String;
            item requestBody : JSONDocument;
        }

        item def ResultSignal :> ArrowheadSignal {
            attribute statusCode : Integer;
            item responseBody : JSONDocument;
        }

        item def PublishSignal :> ArrowheadSignal {
            attribute topic : String;
            attribute qosLevel : Integer;
            attribute retainFlag : Boolean;
            item payload : JSONDocument;
        }

        item def SubscribeSignal :> ArrowheadSignal {
            attribute topicFilter : String;
            attribute qosLevel : Integer;
            attribute subscriberSystemName : String;
        }

        item def ItemReturnSignal :> ArrowheadSignal {
            attribute topic : String;
            attribute itemCount : Integer;
            item returnedItems : MeasurementItem[0..*];
        }

        // Trigger signals used by the node state machines
        item def CallTrigger {
            attribute requestedServiceDefinition : String;
        }
        item def PublishTrigger {
            attribute topic : String;
        }
        item def SubscribeTrigger {
            attribute topicFilter : String;
        }
        item def TimeoutSignal {
            attribute elapsed : ISQ::TimeValue;
        }

        // Core service payloads
        item def ServiceRegistrationRequest {
            item provider : SystemMetadata;
            item service : ServiceMetadata;
        }
        item def ServiceRegistrationResponse {
            attribute accepted : Boolean;
            attribute registryEntryId : String;
        }
        item def ServiceQueryRequest {
            attribute serviceDefinition : String;
            attribute consumerSystemName : String;
        }
        item def ServiceQueryResponse {
            item entries : ServiceMetadata[0..*];
        }
        item def AuthorizationRequest {
            item consumer : SystemMetadata;
            item provider : SystemMetadata;
            item service : ServiceMetadata;
        }
        item def AuthorizationResponse {
            attribute authorized : Boolean;
            attribute token : String;
        }
        item def OrchestrationRequest {
            item consumer : SystemMetadata;
            attribute requestedServiceDefinition : String;
        }
        item def OrchestrationResponse {
            item providers : ServiceMetadata[0..*];
            attribute orchestrationFlags : String;
        }

        // -----------------------------------------------------------------
        // 3.2 Directional interface ports and (nested) service ports
        // -----------------------------------------------------------------
        port def #InterfacePortMetadata HTTPInterfacePort {
            doc /* Client side directional HTTP port: sends call, receives result. */
            attribute protocol : Protocol = Protocol::HTTP;
            out item call : CallSignal;
            in item result : ResultSignal;
        }

        port def #InterfacePortMetadata MQTTInterfacePort {
            doc /* Client side directional MQTT port: publishes, subscribes, receives items. */
            attribute protocol : Protocol = Protocol::MQTT;
            attribute qosLevel : Integer = 1;
            out item publish : PublishSignal;
            out item subscribe : SubscribeSignal;
            in item itemReturn : ItemReturnSignal;
        }

        port def #InterfacePortMetadata RegistryInterfacePort {
            out item register : ServiceRegistrationRequest;
            in item registerAck : ServiceRegistrationResponse;
            out item query : ServiceQueryRequest;
            in item queryResult : ServiceQueryResponse;
        }

        port def #InterfacePortMetadata AuthorizationInterfacePort {
            out item authRequest : AuthorizationRequest;
            in item authResponse : AuthorizationResponse;
        }

        port def #InterfacePortMetadata OrchestrationInterfacePort {
            out item orchRequest : OrchestrationRequest;
            in item orchResponse : OrchestrationResponse;
        }

        port def #ServicePortMetadata JSONPullServicePort {
            doc
            /*
             * Arrowhead service port of the JSON pull service. It nests the
             * directional HTTP provider interface port (conjugated) and the
             * directional MQTT client interface port.
             */
            attribute serviceDefinition : String = "JSONPull";
            attribute serviceURI : String = "/apis/pull";
            attribute serviceVersion : Integer = 1;
            attribute httpPort : Integer = 6565;
            attribute interaction : InteractionPattern = InteractionPattern::pull;
            attribute encoding : Encoding = Encoding::JSON;
            attribute security : SecurityType = SecurityType::CERTIFICATE;
            item serviceMetadata : ServiceMetadata;
            port http : ~HTTPInterfacePort;
            port mqtt : MQTTInterfacePort;
        }

        port def MeasurementPort {
            out item measurement : MeasurementItem[1..*];
        }

        port def AcquisitionPort {
            in item measurement : MeasurementItem[1..*];
        }

        // -----------------------------------------------------------------
        // 3.3 Interfaces (mating ends + item flows)
        // -----------------------------------------------------------------
        interface def HTTPPullInterface {
            end consumerEnd : HTTPInterfacePort;
            end providerEnd : ~HTTPInterfacePort;
            flow callFlow from consumerEnd.call to providerEnd.call;
            flow resultFlow from providerEnd.result to consumerEnd.result;
        }

        interface def MQTTClientInterface {
            end clientEnd : MQTTInterfacePort;
            end brokerEnd : ~MQTTInterfacePort;
            flow publishFlow from clientEnd.publish to brokerEnd.publish;
            flow subscribeFlow from clientEnd.subscribe to brokerEnd.subscribe;
            flow itemReturnFlow from brokerEnd.itemReturn to clientEnd.itemReturn;
        }

        interface def RegistryInterface {
            end systemEnd : RegistryInterfacePort;
            end registryEnd : ~RegistryInterfacePort;
            flow registerFlow from systemEnd.register to registryEnd.register;
            flow registerAckFlow from registryEnd.registerAck to systemEnd.registerAck;
            flow queryFlow from systemEnd.query to registryEnd.query;
            flow queryResultFlow from registryEnd.queryResult to systemEnd.queryResult;
        }

        interface def AuthorizationInterface {
            end systemEnd : AuthorizationInterfacePort;
            end authorizationEnd : ~AuthorizationInterfacePort;
            flow authRequestFlow from systemEnd.authRequest to authorizationEnd.authRequest;
            flow authResponseFlow from authorizationEnd.authResponse to systemEnd.authResponse;
        }

        interface def OrchestrationInterface {
            end systemEnd : OrchestrationInterfacePort;
            end orchestratorEnd : ~OrchestrationInterfacePort;
            flow orchRequestFlow from systemEnd.orchRequest to orchestratorEnd.orchRequest;
            flow orchResponseFlow from orchestratorEnd.orchResponse to systemEnd.orchResponse;
        }

        interface def MeasurementInterface {
            end sensorEnd : MeasurementPort;
            end acquisitionEnd : AcquisitionPort;
            flow measurementFlow from sensorEnd.measurement to acquisitionEnd.measurement;
        }

        // -----------------------------------------------------------------
        // 3.4 Service method actions
        // -----------------------------------------------------------------
        action def InitializeSystem {
            out item registration : ServiceRegistrationRequest;
        }
        action def SendCall {
            in attribute targetServiceURI : String;
            out item call : CallSignal;
        }
        action def AwaitResult {
            in item result : ResultSignal;
        }
        action def ReceiveResult {
            in item result : ResultSignal;
            out item items : MeasurementItem[0..*];
        }
        action def LogMeasurement {
            in item items : MeasurementItem[0..*];
        }
        action def ReportError {
            in attribute errorCode : Integer;
        }
        action def PublishTopic {
            in attribute topic : String;
            in item payload : JSONDocument;
            out item publish : PublishSignal;
        }
        action def StreamMeasurements {
            in item measurements : MeasurementItem[1..*];
            out item publish : PublishSignal;
        }
        action def ConfirmPublish {
            in item publish : PublishSignal;
        }
        action def GiveItems {
            doc /* Service method action answering a call trigger with the requested items. */
            in item call : CallSignal;
            out item items : ItemReturnSignal;
        }
        action def SubscribeTopic {
            in attribute topicFilter : String;
            out item subscribe : SubscribeSignal;
        }
        action def AwaitItems {
            in item items : ItemReturnSignal;
        }
        action def ReceiveItems {
            in item items : ItemReturnSignal;
            out item stored : MeasurementItem[0..*];
        }
        action def UpdateDashboard {
            in item stored : MeasurementItem[0..*];
        }
        action def InitializeBroker;
        action def AcceptPublish {
            in item publish : PublishSignal;
            out item buffered : PublishSignal;
        }
        action def AcceptSubscribe {
            in item subscribe : SubscribeSignal;
            out item entry : SubscribeSignal;
        }
        action def UpdateSubscriptions {
            in item entry : SubscribeSignal;
        }
        action def MonitorTopics {
            in item subscriptions : SubscribeSignal[0..*];
        }
        action def ForwardItems {
            in item publish : PublishSignal;
            in item subscriptions : SubscribeSignal[0..*];
            out item itemReturn : ItemReturnSignal[0..*];
        }
        action def RegisterService {
            in item request : ServiceRegistrationRequest;
            out item response : ServiceRegistrationResponse;
        }
        action def UnregisterService {
            in item request : ServiceRegistrationRequest;
            out item response : ServiceRegistrationResponse;
        }
        action def QueryRegistry {
            in item query : ServiceQueryRequest;
            out item response : ServiceQueryResponse;
        }
        action def AuthorizeAccess {
            in item request : AuthorizationRequest;
            out item response : AuthorizationResponse;
            out attribute authorized : Boolean;
        }
        action def OrchestrateService {
            in item request : OrchestrationRequest;
            out item response : OrchestrationResponse;
        }
        action def DecodeJSONRequest {
            in item body : JSONDocument;
            out item request : CallSignal;
        }
        action def EncodeJSONResult {
            in item items : ItemReturnSignal;
            out item result : ResultSignal;
        }
        action def ReturnResult {
            in item items : ItemReturnSignal;
            out item result : ResultSignal;
        }
        action def RejectRequest {
            out item result : ResultSignal;
        }

        action def JSONPullMethod {
            doc /* Service method of the JSON pull service (HTTP provider side). */
            in item call : CallSignal;
            out item result : ResultSignal;

            action decodeRequest : DecodeJSONRequest;
            action authorize : AuthorizeAccess;
            action giveItems : GiveItems;
            action encodeResponse : EncodeJSONResult;

            first start;
            then decodeRequest;
            then authorize;
            then giveItems;
            then encodeResponse;
            then done;

            flow from decodeRequest.request to giveItems.call;
            flow from giveItems.items to encodeResponse.items;
        }

        action def JSONPullMonitoringScenario {
            doc /* End to end orchestration, authorization, pull, publish and forward scenario. */
            in item pullRequest : CallSignal;
            out item pullResult : ResultSignal;
            out item deliveredItems : ItemReturnSignal;

            action discoverService : QueryRegistry;
            action checkAuthorization : AuthorizeAccess;
            action subscribeTopic : SubscribeTopic;
            action sendCall : SendCall;
            action giveItems : GiveItems;
            action publishTopic : PublishTopic;
            action forwardItems : ForwardItems;
            action receiveItems : ReceiveItems;
            action returnResult : ReturnResult;
            action rejectRequest : RejectRequest;

            fork forkAfterItems;
            join joinBeforeDone;
            decide authorizationDecision;

            first start;
            then discoverService;
            then checkAuthorization;
            then authorizationDecision;

            first authorizationDecision then subscribeTopic if checkAuthorization.authorized;
            first authorizationDecision then rejectRequest if not checkAuthorization.authorized;

            first subscribeTopic then sendCall;
            first sendCall then giveItems;
            first giveItems then forkAfterItems;
            first forkAfterItems then publishTopic;
            first forkAfterItems then returnResult;
            first publishTopic then forwardItems;
            first forwardItems then receiveItems;
            first receiveItems then joinBeforeDone;
            first returnResult then joinBeforeDone;
            first joinBeforeDone then done;
            first rejectRequest then done;

            flow from sendCall.call to giveItems.call;
            flow from giveItems.items to returnResult.items;
            flow from publishTopic.publish to forwardItems.publish;
            flow from subscribeTopic.subscribe to forwardItems.subscriptions;
            flow from forwardItems.itemReturn to receiveItems.items;
        }

        // -----------------------------------------------------------------
        // 3.5 Node state machines
        // -----------------------------------------------------------------
        state def TellUConsumerStates {
            doc /* TellUConsumer sends a call and transitions to a wait state. */
            entry action initialize : InitializeSystem;
            then idle;

            state idle;
            state sendingCall {
                entry action sendCall : SendCall;
            }
            state wait {
                do action awaitResult : AwaitResult;
            }
            state processingResult {
                entry action handleResult : ReceiveResult;
                exit action logResult : LogMeasurement;
            }
            state failure {
                entry action reportError : ReportError;
            }

            transition idleToCall first idle accept trigger : CallTrigger then sendingCall;
            transition callSent first sendingCall then wait;
            transition resultOk first wait accept result : ResultSignal
                if result.statusCode == 200 then processingResult;
            transition resultError first wait accept result : ResultSignal
                if not (result.statusCode == 200) then failure;
            transition waitTimeout first wait accept timeout : TimeoutSignal then failure;
            transition processed first processingResult then idle;
            transition retry first failure then idle;
        }

        state def APISProducerStates {
            doc /* APISProducer publishes a topic and handles call triggers with give items. */
            entry action initialize : InitializeSystem;
            then idle;

            state idle;
            state publishingTopic {
                entry action publishTopic : PublishTopic;
                do action streamMeasurements : StreamMeasurements;
                exit action confirmPublish : ConfirmPublish;
            }
            state givingItems {
                entry action giveItems : GiveItems;
            }

            transition idleToPublish first idle accept trigger : PublishTrigger then publishingTopic;
            transition published first publishingTopic then idle;
            transition idleToGiveItems first idle accept call : CallSignal then givingItems;
            transition itemsGiven first givingItems then idle;
        }

        state def APISConsumerStates {
            doc /* APISConsumer subscribes and then enters an idle state. */
            entry action initialize : InitializeSystem;
            then subscribing;

            state subscribing {
                entry action subscribeTopic : SubscribeTopic;
            }
            state idle {
                do action awaitItems : AwaitItems;
            }
            state receivingItems {
                entry action storeItems : ReceiveItems;
                exit action updateDashboard : UpdateDashboard;
            }

            transition subscribed first subscribing then idle;
            transition itemsArrived first idle accept items : ItemReturnSignal then receivingItems;
            transition stored first receivingItems then idle;
        }

        state def MQTTServerStates {
            doc /* MQTTServer forwards across publish, subscribe and idle forwarding states. */
            entry action initialize : InitializeBroker;
            then idleForwarding;

            state idleForwarding {
                do action monitorTopics : MonitorTopics;
            }
            state publishHandling {
                entry action acceptPublish : AcceptPublish;
                do action forwardItems : ForwardItems;
            }
            state subscribeHandling {
                entry action acceptSubscribe : AcceptSubscribe;
                exit action updateSubscriptions : UpdateSubscriptions;
            }

            transition publishReceived first idleForwarding accept p : PublishSignal then publishHandling;
            transition subscribeReceived first idleForwarding accept s : SubscribeSignal then subscribeHandling;
            transition forwarded first publishHandling then idleForwarding;
            transition subscribed first subscribeHandling then idleForwarding;
        }

        state def ServiceRegistryStates {
            entry; then waiting;
            state waiting;
            state registering {
                entry action register : RegisterService;
            }
            state unregistering {
                entry action
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '#'",
    "count": 6,
    "lines": [
      275,
      282,
      291,
      298,
      303,
      308
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'out'",
    "count": 1,
    "lines": [
      443
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'entry'",
    "count": 2,
    "lines": [
      443,
      446
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'in'",
    "count": 1,
    "lines": [
      446
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'first'",
    "count": 1,
    "lines": [
      540
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'then'",
    "count": 1,
    "lines": [
      540
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'if'",
    "count": 2,
    "lines": [
      540,
      541
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '.'",
    "count": 2,
    "lines": [
      540,
      541
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at '}'",
    "count": 1,
    "lines": [
      560
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to ConjugatedPortDefinition '~HTTPInterfacePort'.",
    "count": 2,
    "lines": [
      323,
      340
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'call'.",
    "count": 3,
    "lines": [
      341,
      555
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'result'.",
    "count": 1,
    "lines": [
      342
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to ConjugatedPortDefinition '~MQTTInterfacePort'.",
    "count": 1,
    "lines": [
      347
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'publish'.",
    "count": 3,
    "lines": [
      348,
      557
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'subscribe'.",
    "count": 2,
    "lines": [
      349,
      558
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'itemReturn'.",
    "count": 2,
    "lines": [
      350,
      559
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to ConjugatedPortDefinition '~RegistryInterfacePort'.",
    "count": 1,
    "lines": [
      355
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'register'.",
    "count": 1,
    "lines": [
      356
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'registerAck'.",
    "count": 1,
    "lines": [
      357
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'query'.",
    "count": 1,
    "lines": [
      358
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'queryResult'.",
    "count": 1,
    "lines": [
      359
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to ConjugatedPortDefinition '~AuthorizationInterfacePort'.",
    "count": 1,
    "lines": [
      364
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'authRequest'.",
    "count": 1,
    "lines": [
      365
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'authResponse'.",
    "count": 1,
    "lines": [
      366
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to ConjugatedPortDefinition '~OrchestrationInterfacePort'.",
    "count": 1,
    "lines": [
      371
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'orchRequest'.",
    "count": 1,
    "lines": [
      372
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'orchResponse'.",
    "count": 1,
    "lines": [
      373
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'SubscribeSignal'.",
    "count": 3,
    "lines": [
      446,
      449,
      453
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'PublishSignal'.",
    "count": 1,
    "lines": [
      452
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ItemReturnSignal'.",
    "count": 4,
    "lines": [
      454,
      482,
      486,
      518
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ServiceRegistrationRequest'.",
    "count": 2,
    "lines": [
      457,
      461
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ServiceRegistrationResponse'.",
    "count": 2,
    "lines": [
      458,
      462
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ServiceQueryRequest'.",
    "count": 1,
    "lines": [
      465
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ServiceQueryResponse'.",
    "count": 1,
    "lines": [
      466
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'AuthorizationRequest'.",
    "count": 1,
    "lines": [
      469
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'AuthorizationResponse'.",
    "count": 1,
    "lines": [
      470
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Boolean'.",
    "count": 1,
    "lines": [
      471
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'OrchestrationRequest'.",
    "count": 1,
    "lines": [
      474
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'OrchestrationResponse'.",
    "count": 1,
    "lines": [
      475
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'JSONDocument'.",
    "count": 1,
    "lines": [
      478
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'CallSignal'.",
    "count": 3,
    "lines": [
      479,
      495,
      516
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ResultSignal'.",
    "count": 5,
    "lines": [
      483,
      487,
      490,
      496,
      517
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'GiveItems'.",
    "count": 2,
    "lines": [
      500,
      524
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'items'.",
    "count": 4,
    "lines": [
      511,
      556,
      559
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'SubscribeTopic'.",
    "count": 1,
    "lines": [
      522
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'SendCall'.",
    "count": 1,
    "lines": [
      523
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'PublishTopic'.",
    "count": 1,
    "lines": [
      525
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ReceiveItems'.",
    "count": 1,
    "lines": [
      527
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'rejectRequest'.",
    "count": 2,
    "lines": [
      541,
      553
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'sendCall'.",
    "count": 3,
    "lines": [
      543,
      544,
      555
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'giveItems'.",
    "count": 4,
    "lines": [
      544,
      545,
      555,
      556
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'forkAfterItems'.",
    "count": 3,
    "lines": [
      545,
      546,
      547
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'publishTopic'.",
    "count": 3,
    "lines": [
      546,
      548,
      557
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'returnResult'.",
    "count": 3,
    "lines": [
      547,
      551,
      556
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'forwardItems'.",
    "count": 5,
    "lines": [
      548,
      549,
      557,
      558,
      559
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'receiveItems'.",
    "count": 3,
    "lines": [
      549,
      550,
      559
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'joinBeforeDone'.",
    "count": 3,
    "lines": [
      550,
      551,
      552
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'done'.",
    "count": 2,
    "lines": [
      552,
      553
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'subscriptions'.",
    "count": 1,
    "lines": [
      558
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 4,
    "lines": [
      540,
      541
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A port must be typed by port definitions.",
    "count": 6,
    "lines": [
      324,
      339,
      346,
      354,
      363,
      370
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An association end must have exactly one type",
    "count": 5,
    "lines": [
      340,
      347,
      355,
      364,
      371
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 5,
    "lines": [
      446,
      506,
      510,
      511
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An occurrence, item or part must be typed by occurrence definitions.",
    "count": 26,
    "lines": [
      449,
      452,
      453,
      454,
      457,
      458,
      461,
      462,
      465,
      466,
      469,
      470,
      474,
      475,
      478,
      479,
      482,
      483,
      486,
      487,
      490,
      495,
      496,
      516,
      517,
      518
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 1,
    "lines": [
      471
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An action must be typed by action definitions.",
    "count": 6,
    "lines": [
      500,
      522,
      523,
      524,
      525,
      527
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 161,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 161,
    "errors_after_import": 161,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '#'",
        "count": 6,
        "lines": [
          275,
          282,
          291,
          298,
          303,
          308
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'out'",
        "count": 1,
        "lines": [
          443
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'entry'",
        "count": 2,
        "lines": [
          443,
          446
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'in'",
        "count": 1,
        "lines": [
          446
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'first'",
        "count": 1,
        "lines": [
          540
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'then'",
        "count": 1,
        "lines": [
          540
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'if'",
        "count": 2,
        "lines": [
          540,
          541
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '.'",
        "count": 2,
        "lines": [
          540,
          541
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at '}'",
        "count": 1,
        "lines": [
          560
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to ConjugatedPortDefinition '~HTTPInterfacePort'.",
        "count": 2,
        "lines": [
          323,
          340
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'call'.",
        "count": 3,
        "lines": [
          341,
          555
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'result'.",
        "count": 1,
        "lines": [
          342
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to ConjugatedPortDefinition '~MQTTInterfacePort'.",
        "count": 1,
        "lines": [
          347
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'publish'.",
        "count": 3,
        "lines": [
          348,
          557
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'subscribe'.",
        "count": 2,
        "lines": [
          349,
          558
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'itemReturn'.",
        "count": 2,
        "lines": [
          350,
          559
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to ConjugatedPortDefinition '~RegistryInterfacePort'.",
        "count": 1,
        "lines": [
          355
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'register'.",
        "count": 1,
        "lines": [
          356
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'registerAck'.",
        "count": 1,
        "lines": [
          357
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'query'.",
        "count": 1,
        "lines": [
          358
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'queryResult'.",
        "count": 1,
        "lines": [
          359
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to ConjugatedPortDefinition '~AuthorizationInterfacePort'.",
        "count": 1,
        "lines": [
          364
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'authRequest'.",
        "count": 1,
        "lines": [
          365
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'authResponse'.",
        "count": 1,
        "lines": [
          366
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to ConjugatedPortDefinition '~OrchestrationInterfacePort'.",
        "count": 1,
        "lines": [
          371
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'orchRequest'.",
        "count": 1,
        "lines": [
          372
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'orchResponse'.",
        "count": 1,
        "lines": [
          373
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'SubscribeSignal'.",
        "count": 3,
        "lines": [
          446,
          449,
          453
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'PublishSignal'.",
        "count": 1,
        "lines": [
          452
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ItemReturnSignal'.",
        "count": 4,
        "lines": [
          454,
          482,
          486,
          518
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ServiceRegistrationRequest'.",
        "count": 2,
        "lines": [
          457,
          461
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ServiceRegistrationResponse'.",
        "count": 2,
        "lines": [
          458,
          462
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ServiceQueryRequest'.",
        "count": 1,
        "lines": [
          465
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ServiceQueryResponse'.",
        "count": 1,
        "lines": [
          466
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'AuthorizationRequest'.",
        "count": 1,
        "lines": [
          469
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'AuthorizationResponse'.",
        "count": 1,
        "lines": [
          470
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Boolean'.",
        "count": 1,
        "lines": [
          471
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'OrchestrationRequest'.",
        "count": 1,
        "lines": [
          474
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'OrchestrationResponse'.",
        "count": 1,
        "lines": [
          475
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'JSONDocument'.",
        "count": 1,
        "lines": [
          478
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'CallSignal'.",
        "count": 3,
        "lines": [
          479,
          495,
          516
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ResultSignal'.",
        "count": 5,
        "lines": [
          483,
          487,
          490,
          496,
          517
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'GiveItems'.",
        "count": 2,
        "lines": [
          500,
          524
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'items'.",
        "count": 4,
        "lines": [
          511,
          556,
          559
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'SubscribeTopic'.",
        "count": 1,
        "lines": [
          522
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'SendCall'.",
        "count": 1,
        "lines": [
          523
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'PublishTopic'.",
        "count": 1,
        "lines": [
          525
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ReceiveItems'.",
        "count": 1,
        "lines": [
          527
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'rejectRequest'.",
        "count": 2,
        "lines": [
          541,
          553
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'sendCall'.",
        "count": 3,
        "lines": [
          543,
          544,
          555
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'giveItems'.",
        "count": 4,
        "lines": [
          544,
          545,
          555,
          556
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'forkAfterItems'.",
        "count": 3,
        "lines": [
          545,
          546,
          547
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'publishTopic'.",
        "count": 3,
        "lines": [
          546,
          548,
          557
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'returnResult'.",
        "count": 3,
        "lines": [
          547,
          551,
          556
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'forwardItems'.",
        "count": 5,
        "lines": [
          548,
          549,
          557,
          558,
          559
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'receiveItems'.",
        "count": 3,
        "lines": [
          549,
          550,
          559
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'joinBeforeDone'.",
        "count": 3,
        "lines": [
          550,
          551,
          552
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'done'.",
        "count": 2,
        "lines": [
          552,
          553
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'subscriptions'.",
        "count": 1,
        "lines": [
          558
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 4,
        "lines": [
          540,
          541
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A port must be typed by port definitions.",
        "count": 6,
        "lines": [
          324,
          339,
          346,
          354,
          363,
          370
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An association end must have exactly one type",
        "count": 5,
        "lines": [
          340,
          347,
          355,
          364,
          371
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 5,
        "lines": [
          446,
          506,
          510,
          511
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An occurrence, item or part must be typed by occurrence definitions.",
        "count": 26,
        "lines": [
          449,
          452,
          453,
          454,
          457,
          458,
          461,
          462,
          465,
          466,
          469,
          470,
          474,
          475,
          478,
          479,
          482,
          483,
          486,
          487,
          490,
          495,
          496,
          516,
          517,
          518
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 1,
        "lines": [
          471
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An action must be typed by action definitions.",
        "count": 6,
        "lines": [
          500,
          522,
          523,
          524,
          525,
          527
        ]
      }
    ]
  }
]
```

## blind_021

### Requirement

This temporal behavior specification models time-varying attribute evolution for a transport component Transport2 using seconds as the unit of duration. An item type PwrCmd encapsulates an integer attribute pwrLevel. Component Transport2 tracks its startTime, a duration attribute elapseTime, and sets its local clock currentTime equal to startTime plus elapseTime, while producing an output item pwrCmd of type PwrCmd.

Across its overall portionOfLife timeslice, Transport2 initializes at the start snapshot with elapseTime equal to 0 s and pwrCmd.pwrLevel equal to 0, and concludes at the done snapshot with elapseTime equal to 2 s and pwrCmd.pwrLevel equal to 1. During an intermediate timeslice named transportPeriod spanning from a start snapshot at elapseTime 1 s to a done snapshot at elapseTime 1.5 s, pwrCmd.pwrLevel varies dynamically as twice the numeric value of elapseTime.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 2,
  "usages": 18,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 4
}
```

### Reference model

```sysml
package TimeVaryingAttribute {
    private import SI::s;
    
    item def PwrCmd {
        attribute pwrLevel: ScalarValues::Integer;
    }
    
    part def Transport2 {
        private import Time::*;
        attribute startTime = TimeOf(start);
        attribute elapseTime :> ISQ::duration;
        attribute :>> localClock.currentTime = startTime + elapseTime;
        
        out item pwrCmd:PwrCmd;
        // Lifetime conditions
        timeslice :>> portionOfLife {
            snapshot :>> start {
                :>> elapseTime = 0 [s];
                :>> pwrCmd.pwrLevel = 0;
            }
            snapshot :>> done {
                :>> elapseTime = 2 [s];
                :>> pwrCmd.pwrLevel = 1;
            }
        }
        
 //     Alternative:
 //       // initial conditions
 //       :>> portionOfLife.start : C {
 //           :>> elapseTime = 0 [s];
 //           :>> pwrCmd.pwrLevel = 0;
 //       }
 
        timeslice transportPeriod {
            snapshot :>> start{
                :>> elapseTime = 1 [s];
            }
            snapshot :>> done {
                :>> elapseTime = 1.5 [s];
            }
           :>> pwrCmd.pwrLevel = 2*elapseTime.num;
        }
        
//      Alternative:
//        // final conditions
//        :>> portionOfLife.done {
//            :>> elapseTime = 2 [s];
//            :>> pwrCmd.pwrLevel = 1;
//        }
    }
}
```

### Generated round 1 (valid=False)

```sysml
package Transport2TemporalModel {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import NumericalFunctions::*;
    import Time::*;

    item def PwrCmd {
        attribute pwrLevel: Integer;
    }

    port def PwrCmdOutPort {
        out item pwrCmd: PwrCmd;
    }

    constraint def CurrentTimeEquation {
        in startTime: Time;
        in elapseTime: Duration;
        in currentTime: Time;
        currentTime == startTime + elapseTime
    }

    constraint def PwrLevelElapseTimeRelation {
        in elapseTime: Duration;
        in pwrLevel: Integer;
        pwrLevel * 1 [s] == 2 * elapseTime
    }

    part def Transport2 {
        attribute startTime: Time;
        attribute elapseTime: Duration;
        attribute currentTime: Time;

        port pwrCmdOut: PwrCmdOutPort;

        assert constraint {
            currentTime == startTime + elapseTime
        }

        timeslice portionOfLife {
            snapshot start {
                assert constraint {
                    elapseTime == 0 [s] and pwrCmdOut.pwrCmd.pwrLevel == 0
                }
            }

            snapshot done {
                assert constraint {
                    elapseTime == 2 [s] and pwrCmdOut.pwrCmd.pwrLevel == 1
                }
            }

            timeslice transportPeriod {
                snapshot start {
                    assert constraint {
                        elapseTime == 1 [s] and pwrCmdOut.pwrCmd.pwrLevel == 2
                    }
                }

                snapshot done {
                    assert constraint {
                        elapseTime == 1.5 [s] and pwrCmdOut.pwrCmd.pwrLevel == 3
                    }
                }

                assert constraint {
                    pwrCmdOut.pwrCmd.pwrLevel * 1 [s] == 2 * elapseTime
                }
            }
        }
    }

    requirement def TransportTemporalBehaviorRequirement {
        subject transport: Transport2;
        require constraint {
            transport.currentTime == transport.startTime + transport.elapseTime
        }
        require constraint {
            transport.elapseTime >= 0 [s]
        }
    }

    requirement transportTemporalBehaviorRequirement : TransportTemporalBehaviorRequirement;

    part transport2: Transport2 {
        satisfy transportTemporalBehaviorRequirement;
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'import' expecting '}'",
    "count": 1,
    "lines": [
      2
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 5,
    "lines": [
      2,
      3,
      4,
      5,
      6
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      88
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Integer'.",
    "count": 2,
    "lines": [
      9,
      25
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Duration'.",
    "count": 3,
    "lines": [
      18,
      24,
      31
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 's'.",
    "count": 7,
    "lines": [
      26,
      43,
      49,
      56,
      62,
      67,
      79
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 4,
    "lines": [
      9,
      30,
      31,
      32
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 5,
    "lines": [
      17,
      18,
      19,
      24,
      25
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 10,
    "lines": [
      20,
      26,
      43,
      49,
      56,
      62,
      67,
      79
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Should be a measurement reference (unit).",
    "count": 7,
    "lines": [
      26,
      43,
      49,
      56,
      62,
      67,
      79
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'portionOfLife' from Occurrence",
    "count": 1,
    "lines": [
      40
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'portionOfLife' from Occurrence, Transport2",
    "count": 6,
    "lines": [
      74,
      76,
      79,
      85
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 28,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 28,
    "errors_after_import": 28,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 1,
        "lines": [
          2
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 5,
        "lines": [
          2,
          3,
          4,
          5,
          6
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          88
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Integer'.",
        "count": 2,
        "lines": [
          9,
          25
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Duration'.",
        "count": 3,
        "lines": [
          18,
          24,
          31
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 's'.",
        "count": 7,
        "lines": [
          26,
          43,
          49,
          56,
          62,
          67,
          79
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 4,
        "lines": [
          9,
          30,
          31,
          32
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 5,
        "lines": [
          17,
          18,
          19,
          24,
          25
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 10,
        "lines": [
          20,
          26,
          43,
          49,
          56,
          62,
          67,
          79
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Should be a measurement reference (unit).",
        "count": 7,
        "lines": [
          26,
          43,
          49,
          56,
          62,
          67,
          79
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'portionOfLife' from Occurrence",
        "count": 1,
        "lines": [
          40
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'portionOfLife' from Occurrence, Transport2",
        "count": 6,
        "lines": [
          74,
          76,
          79,
          85
        ]
      }
    ]
  }
]
```

## blind_022

### Requirement

This vehicle architecture pairs foundational component and interface definitions with three progressive configurations. The base library defines vehicles with mass, transmissions, axle assemblies, axles with left and right mounting ports, wheels with hub ports, and lugbolts with tightening torque. Directional ports carry drive and mounting torques, while a mounting interface routes transferred torque from an axle port to a hub port. Narrow-rim and wide-rim wheel templates specify four to five and four to six lugbolts, respectively.

The baseline configuration builds a front axle assembly with two narrow-rim wheels (four lugbolts at 10.0 N m) and a rear axle assembly with two wide-rim wheels (six lugbolts at 20.0 N m). The second configuration connects left and right axle ports to corresponding wheel hubs. The third configuration adds a transmission with a mating output drive port wired to a rear axle input port, establishing drive torque flow.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 10,
  "usages": 61,
  "ports": 20,
  "conjugated_ports": 2,
  "connections": 5,
  "flows": 2,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 4
}
```

### Reference model

```sysml
package VehicleDefinitions {
	doc
	/*
	 * Example vehicle definitions model.
	 */

	private import ScalarValues::*;
	private import Quantities::*;
	private import MeasurementReferences::*;
	private import ISQ::*;
	private import SI::*;
	
	/* PART DEFINITIONS */
	
	part def Vehicle {
		attribute mass :> ISQ::mass;
	}
	part def Transmission;	
	part def AxleAssembly;
	part def Axle {
		port leftMountingPoint: AxleMountIF;
		port rightMountingPoint: AxleMountIF;
	}
	part def Wheel {
		port hub: WheelHubIF;
	}
	part def Lugbolt {
		attribute tighteningTorque :> ISQ::torque;
	}
	
	/* PORT DEFINITIONS */
	
	port def DriveIF { 
		in driveTorque :> ISQ::torque;
	}
	
	port def AxleMountIF { 
		out transferredTorque :> ISQ::torque;
	}
	
	port def WheelHubIF { 
		in appliedTorque :> ISQ::torque;
	}
	
	/* INTERFACE DEFINITIONS */
	
	interface def Mounting {
		doc /* The definition of the interface for mounting a Wheel to an Axle. */
		end axleMount: AxleMountIF;
		end hub: WheelHubIF;
		
		flow axleMount.transferredTorque to hub.appliedTorque;
	}
}

package VehicleUsages {
	doc
	/*
	 * Example usages of elements from the vehicle definitions model.
	 */

	private import SI::N;
	private import SI::m;
	private import ScalarFunctions::*;

	public import VehicleDefinitions::*;

	/* VALUES */	 
	T1 = 10.0 [N * m];
	T2 = 20.0 [N * m];
	
	/* PARTS */	
	part narrowRimWheel: Wheel {
		doc /* Narrow-rim wheel configuration with 4 to 5 lugbolts. */

		part lugbolt: Lugbolt[4..5];
	}
	
	part wideRimWheel: Wheel {
		doc /* Wide-rim wheel configuration with 4 to 6 lugbolts. */	

		part lugbolt: Lugbolt[4..6];
	}

	part vehicle_C1: Vehicle {
		doc /* Basic Vehicle configuration showing a part hierarchy. */

		part frontAxleAssembly: AxleAssembly {
			part frontWheel[2] subsets narrowRimWheel {
				part redefines lugbolt[4] {
					attribute redefines tighteningTorque = T1;
				}
			}
			part frontAxle: Axle;
		}		
		part rearAxleAssembly: AxleAssembly {
			part rearWheel[2] subsets wideRimWheel {
				part redefines lugbolt[6] {
					attribute redefines tighteningTorque = T2;
				}
			}
			part rearAxle: Axle;			
		}
	}
	
	part vehicle_C2 subsets vehicle_C1 {
		doc /* Specialized configuration with part-specific ports. */

		part redefines frontAxleAssembly {
			part leftFrontWheel subsets frontWheel = frontWheel#(1);
			part rightFrontWheel subsets frontWheel = frontWheel#(2);
			
			interface leftFrontMount: Mounting connect 
				frontAxle.leftMountingPoint to leftFrontWheel.hub;
				
			interface rightFrontMount: Mounting connect 
				frontAxle.rightMountingPoint to rightFrontWheel.hub;
		}
		
		part rearAxleAssembly redefines vehicle_C1::rearAxleAssembly {
			part leftRearWheel subsets rearWheel = rearWheel#(1);
			part rightRearWheel subsets rearWheel = rearWheel#(2);

			interface leftRearMount: Mounting connect 
				rearAxle.leftMountingPoint to leftRearWheel.hub;
				
			interface rightRearMount: Mounting connect 
				rearAxle.rightMountingPoint to rightRearWheel.hub;
		}		
	}
	
	part vehicle_C3 subsets vehicle_C2 {
		doc /* Further specialized configuration with a connection to a deeply-nested port. */

		
		part transmission: Transmission {
			port drive: ~DriveIF;
		}
		
		part redefines rearAxleAssembly {
			part redefines rearAxle {
				port drive: DriveIF;
			}
		}
		
		interface driveShaft connect 
			transDrive ::> transmission.drive to axleDrive ::> rearAxleAssembly.rearAxle.drive {
			flow transDrive.driveTorque to axleDrive.driveTorque;
		}		
	}
}

```

### Generated round 1 (valid=True)

```sysml
package VehicleArchitecture {
    doc /*
         * Vehicle architecture model:
         *  - foundational component, item, port and interface library
         *  - three progressive configurations (baseline, connected, driven)
         */

    private import ScalarValues::*;
    private import SI::*;

    // ============================================================
    // Item definitions (torques carried by directional ports)
    // ============================================================
    item def Torque {
        doc /* Rotational load; magnitude expressed in newton metres [SI::N * SI::m]. */
        attribute magnitude : Real;
    }

    item def DriveTorque :> Torque {
        doc /* Torque delivered by the transmission to an axle input. */
    }

    item def MountingTorque :> Torque {
        doc /* Torque transferred from an axle mounting port to a wheel hub port. */
    }

    // ============================================================
    // Port definitions (directional)
    // ============================================================
    port def DrivePort {
        out item driveTorque : DriveTorque;
    }

    port def MountPort {
        out item mountingTorque : MountingTorque;
    }

    // ============================================================
    // Interface definitions
    // ============================================================
    interface def MountingInterface {
        doc /* Routes transferred torque from an axle mounting port to a wheel hub port. */
        end axleEnd : MountPort;
        end hubEnd : ~MountPort;
        flow transferredTorque from axleEnd.mountingTorque to hubEnd.mountingTorque;
    }

    interface def DriveInterface {
        doc /* Routes drive torque from a transmission output port to an axle input port. */
        end driveSource : DrivePort;
        end driveTarget : ~DrivePort;
        flow transmittedTorque from driveSource.driveTorque to driveTarget.driveTorque;
    }

    // ============================================================
    // Foundational component definitions
    // ============================================================
    part def LugBolt {
        attribute tighteningTorque : Real;
    }

    part def Wheel {
        port hub : ~MountPort;
        part lugbolts : LugBolt[4..6];
    }

    part def NarrowRimWheel :> Wheel {
        part redefines lugbolts : LugBolt[4..5];
    }

    part def WideRimWheel :> Wheel {
        part redefines lugbolts : LugBolt[4..6];
    }

    part def Axle {
        port left : MountPort;
        port right : MountPort;
        port driveIn : ~DrivePort;
    }

    part def AxleAssembly {
        part axle : Axle;
        part leftWheel : Wheel;
        part rightWheel : Wheel;
    }

    part def Transmission {
        port driveOut : DrivePort;
    }

    part def Vehicle {
        attribute mass : Real;
        part transmission : Transmission[0..1];
        part frontAxleAssembly : AxleAssembly;
        part rearAxleAssembly : AxleAssembly;
    }

    // ============================================================
    // Baseline axle assembly templates (rim / lugbolt / torque detail)
    // ============================================================
    part def FrontAxleAssembly :> AxleAssembly {
        doc /* Two narrow-rim wheels, four lugbolts each, tightened to 10.0 N m. */
        part redefines leftWheel : NarrowRimWheel {
            part redefines lugbolts : LugBolt[4] {
                attribute redefines tighteningTorque : Real = 10.0 [SI::N * SI::m];
            }
        }
        part redefines rightWheel : NarrowRimWheel {
            part redefines lugbolts : LugBolt[4] {
                attribute redefines tighteningTorque : Real = 10.0 [SI::N * SI::m];
            }
        }
    }

    part def RearAxleAssembly :> AxleAssembly {
        doc /* Two wide-rim wheels, six lugbolts each, tightened to 20.0 N m. */
        part redefines leftWheel : WideRimWheel {
            part redefines lugbolts : LugBolt[6] {
                attribute redefines tighteningTorque : Real = 20.0 [SI::N * SI::m];
            }
        }
        part redefines rightWheel : WideRimWheel {
            part redefines lugbolts : LugBolt[6] {
                attribute redefines tighteningTorque : Real = 20.0 [SI::N * SI::m];
            }
        }
    }

    // ============================================================
    // Configuration 1 : baseline structure
    // ============================================================
    part def BaselineConfiguration :> Vehicle {
        doc /* Front axle assembly with narrow-rim wheels, rear axle assembly with wide-rim wheels. */
        part redefines frontAxleAssembly : FrontAxleAssembly;
        part redefines rearAxleAssembly : RearAxleAssembly;
    }

    // ============================================================
    // Configuration 2 : baseline + axle-to-hub mounting interfaces
    // ============================================================
    part def ConnectedConfiguration :> BaselineConfiguration {
        doc /* Left and right axle mounting ports connected to the corresponding wheel hubs. */

        interface frontLeftMount : MountingInterface
            connect frontAxleAssembly.axle.left to frontAxleAssembly.leftWheel.hub;
        interface frontRightMount : MountingInterface
            connect frontAxleAssembly.axle.right to frontAxleAssembly.rightWheel.hub;
        interface rearLeftMount : MountingInterface
            connect rearAxleAssembly.axle.left to rearAxleAssembly.leftWheel.hub;
        interface rearRightMount : MountingInterface
            connect rearAxleAssembly.axle.right to rearAxleAssembly.rightWheel.hub;
    }

    // ============================================================
    // Configuration 3 : connected + transmission drive path
    // ============================================================
    part def DrivenConfiguration :> ConnectedConfiguration {
        doc /* Transmission output drive port mated to the rear axle input drive port. */

        part redefines transmission : Transmission[1];

        interface rearDriveLink : DriveInterface
            connect transmission.driveOut to rearAxleAssembly.axle.driveIn;

        flow rearDriveTorqueFlow
            from transmission.driveOut.driveTorque
            to rearAxleAssembly.axle.driveIn.driveTorque;
    }

    // ============================================================
    // Configuration usages
    // ============================================================
    part vehicleConfigurations {
        part baseline : BaselineConfiguration;
        part connected : ConnectedConfiguration;
        part driven : DrivenConfiguration;
    }
}
```

Compiler errors:

```json
[]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 0,
    "syntax_errors_present": false,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 0,
    "errors_after_import": 0,
    "new_error_introduced": false,
    "diagnostics_after_import": []
  }
]
```

## blind_023

### Requirement

Model an Arrowhead Framework profile, metadata, core cloud library, and Norwegian chemical factory monitoring use case. Define systems of systems, local clouds, systems, service ports, nested interface ports, service method actions, semantic metadata, and core registry, authorization, and orchestration systems. In the Norwegian cloud, specify a JSON pull service with directional HTTP and MQTT interface ports exchanging call, result, publish, subscribe, and item return signals. Connect TellUConsumer, APISProducer on port 6565, and APISConsumer on port 1 to an MQTTServer broker and the service registry via mating ports. Define node state machines: TellUConsumer sends a call and transitions to a wait state, APISProducer publishes a topic and handles call triggers via a give items action, APISConsumer subscribes and enters an idle state, and MQTTServer transitions across publish, subscribe, and idle forwarding states.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 30,
  "usages": 222,
  "ports": 17,
  "conjugated_ports": 1,
  "connections": 13,
  "flows": 0,
  "states": 10,
  "transitions": 6,
  "actions": 4,
  "requirements": 0,
  "constraints": 0,
  "attributes": 23
}
```

### Reference model

```sysml
library package AHFProfileLib {
	// Systems and Services and their functionalities
	private import ScalarValues::*;
	
	// Design level
	port def SD{
		doc /* Service definition */
		
		attribute serviceDefinition:String;
		attribute serviceURL:String;
		attribute intrfce_protocol:String; // which may be "REST" or "MQTT" etc.		 
	}	
		
	part def SysLocalCloudsDesign {
		doc /* System of Systems Definition */	

		// System of Local Clouds 
		part locclouds:LocalCloudDesign[1..*];
	}
	
	part system_of_systems:SysLocalCloudsDD; // defining a top level usage
	
	part def LocalCloudDesign {
		doc /* Local Cloud definition */

		part systems:SysD[1..*];	
	}

	part def SysD {
		doc /* System definitions */	

		port services: SD[1..*];
		attribute systemname: String;
		attribute address: String;
		attribute portno: Integer;
	}	

	// Design Description level
	port def IDD :> SD{
		doc /* Interface Design Description of services */
		
		attribute encoding_kind:String;
	}
	
	port def SDDD :> SD{
		doc /* Service Definition Design Description */
		
		port idds:IDD[*]; // nested protocol-specific services
	}	

	part def SysLocalCloudsDD :> SysLocalCloudsDesign {
		doc /* System of Systems Detailed Description */	

		part :>> locclouds:LocalCloudDD[1..*]; // the descriptions
	}

	part def LocalCloudDD :> LocalCloudDesign {
		part :>> systems:SysDD[1..*];
	}

	part def SysDD :> SysD{
		doc /* System Detailed Description */

		port :>> services:SDDD;
		action ServiceMethod[1..*]; //means general behaviors
	}
}

library package AHFProfileMetadata{
	private import Metaobjects::SemanticMetadata;
	private import AHFProfileLib::*;

	port global_sd:SD;
	metadata def <service> SDMetadata :> SemanticMetadata{
		// :>> baseType = system_of_systems.locclouds.systems.services meta SysML::PortUsage;
		// :>> baseType = SysD::services meta SysML::PortUsage;
		:>> baseType default global_sd meta SysML::PortUsage;
	}
	
	metadata def <sos> SysLocalCloudsMetadata :> SemanticMetadata{
		:>> baseType = system_of_systems meta SysML::PartUsage;
	}
	
	metadata def <cloud> LocalCloudsMetadata :> SemanticMetadata{
		:>> baseType default system_of_systems::locclouds meta SysML::PartUsage;
	}
	
	metadata def <system> SysDMetadata :> SemanticMetadata{
		:>> baseType default system_of_systems::locclouds::systems meta SysML::PartUsage;
		// :>> baseType default LocalCloudDesign::systems meta SysML::PartUsage;
	}

	metadata def <idd> IDDMetadata :> SDMetadata{
		// :>> baseType = system_of_systems.locclouds.systems.services.idd meta SysML::PortUsage;
		:>> baseType = SDDD::idds meta SysML::PortUsage;
		// :>> global_sddd.idd;
	}

	port global_sddd:SDDD;
	metadata def <servicedd> SDDDMetadata :> SDMetadata {
		// :>> baseType = system_of_systems.locclouds.systems.services meta SysML::PortUsage;
		:>> baseType = global_sddd meta SysML::PortUsage;
	}
	
	metadata def <clouddd> LocalCloudsDDMetadata :> LocalCloudsMetadata{
		:>> baseType = system_of_systems::locclouds meta SysML::PartUsage;
	}
	
	part global_clouddd:LocalCloudDD;
	part global_systemsdd:SysDD;
	metadata def <systemdd> SysDDMetadata :> SysDMetadata{
		// :>> baseType = system_of_systems.locclouds.systems meta SysML::PartUsage;
		//:>> baseType = LocalCloudDD::systems meta SysML::PartUsage;
		:>> baseType = global_systemsdd meta SysML::PartUsage;
	}	
	
}

// /** Mandatory Services and Systems */
library package AHFCoreLib {
	private import AHFProfileLib::*;
	private import ScalarValues::*;
	private import AHFProfileMetadata::*;

	#service port def ServiceDiscovery {
		// The functionalities as Requests (Operations) cannot be defined yet
		// We could consider using flows to designate the functionalities
	}
	
	#service port def ServiceDiscoveryDD :> ServiceDiscovery{
	}
		
	#service port def Authorisation {
		attribute publickey:String; // just as examples
	}

	#service port def AuthorisationDD :> Authorisation{
	}

	
	#clouddd ArrowheadCore{
		// /** Design Level */
		// First the system definitions (SysD) of core systems
		
		#system service_registry {
			#service serviceDiscovery : ServiceDiscovery ;
		}
		
		#system authorization{
			#service authorisation : Authorisation;
			attribute protocol:String = "HTTP";
		}
		
		#system orchestrationDesign; // just indicated for now
		
		// /** Design Description level */		
		#systemdd service_registry_DD :> service_registry{
			#servicedd :>> serviceDiscovery:ServiceDiscoveryDD {
				#idd serviceDiscovery_HTTP ;// nested port for HTTP protocol
				// here we refer the functionalities like operation Register etc.
				#idd serviceDiscovery_MQTT ; // nested port for MQTT protocol
			}
		}
		
		#systemdd authorization_DD :> authorization{
			#servicedd :>> authorisation {
				#idd authorisation_HTTP ; // nested port for HTTP protocol
				#idd authorisation_MQTT ; // nested port for MQTT protocol
			}
			action Echo_behavior :> ServiceMethod;
		}
	}
}

package AHFNorway {
	doc /* This is the Norwegian use-case for Arrowhead Framework */
	// The use-case is for Productive4.0 and Arrowhead Tools
	// The system is taken from a chemical factory
	// This is focusing on the monitoring of products when delivered
	private import AHFProfileLib::*;
	private import AHFProfileMetadata::*;
	private import AHFCoreLib::**;
	private import ScalarValues::*;

	#service def APISService {
		doc /* Service design */		

		attribute :>> serviceDefinition = "APISPullService";
		attribute :>> intrfce_protocol = "{JSON}";
		attribute :>> serviceURL = "pull";
	}

	#servicedd port def APIS_DD :> APISService {
		doc /* Service design description with nested protocol-specific ports */	

		#idd port APIS_HTTP {
			// the asynch implementation of synchronous remote calls
			out cll:CallGiveItems;
			in retrn:ResultGiveItems;
		}
		
		#idd port APIS_MQTT  {
			// GetAllItems functionality
			out pub:Publish;
			out retall:Return_AllItems;
			in subscr:Subscribe;
		}
	}
	
	// Asynchronous signals
	attribute def Publish {nametopic:String;}
	attribute def Subscribe{nametopic:String;}
	attribute def Return_AllItems {itms:String;}
	attribute def Subscribe_giveItems{itms:String;}
	attribute def Return_Ack{ack:Boolean;}
	
	// Signals for implementing the remote procedure call by asynch signals
	attribute def CallGiveItems{itms:String; } 
	attribute def ResultGiveItems{ack:Boolean;}
	
	#clouddd AHFNorway_LocalCloudDD :> ArrowheadCore {	
		#systemdd TellUConsumer {
			#servicedd serviceDiscovery:~ServiceDiscoveryDD ; // communicating with ServiceRegistry
			#servicedd apisp:APIS_DD ;
			
			attribute :>> systemname = "UngerApisClient";
			attribute :>> address = "Unger_network_ip";
			attribute :>> portno = 0;
						
			// We want an operation call to GiveItems, and actually sending the payload
			// Call apisp::APIS_HTTP::giveItems(in allitems: String = "All the items", out ackback:Boolean);
			
			state TellUbehavior{
				entry send new CallGiveItems("All the items") via apisp.APIS_HTTP;
				then Wait;
				state Wait;
					accept rs:ResultGiveItems
					// Here do whatever about the result rs.ret 
				then Wait;
			}
						
		}
		
		#systemdd APISProducer {
			#servicedd serviceDiscovery:~ServiceDiscoveryDD ; // communicating with ServiceRegistry
			#servicedd tellu:~APIS_DD; // providing the APISService
			#servicedd apisc:APIS_DD ; // talking to APISConsumer
			
			:>> systemname = "PrediktorApisServer";
			:>> address = "Prediktor_network_ip";
			:>> portno = 6565;
			attribute x:Boolean;
			
			action giveItems :> ServiceMethod
			 {  in itms:String; out ack:Boolean;
			 	/* Forward itms and return an ack */
			 	first start;
			 	then send new Return_AllItems(itms) via apisc.APIS_MQTT;
			 	success = true;
			 	bind ack = success;
			 }
			
			state APISPbehavior{
				entry send new Publish("Return_AllItems") via apisc.APIS_MQTT;
				then WaitOnData; 
				
				state WaitOnData;
					accept cl:CallGiveItems via tellu.APIS_HTTP
					do action {
						first start;
						then action giveItems{ in itms=cl.itms; out ack=x; }
						then send new ResultGiveItems(x) via tellu.APIS_HTTP;
					}
				then WaitOnData;		
			}
		}
		
		#systemdd APISConsumer {
			#servicedd serviceDiscovery:~ServiceDiscovery ; // communicating with ServiceRegistry
			#servicedd apisp:~APIS_DD ;
			:>> systemname = "TellUClient";
			:>> address = "Prediktor_network_ip";
			:>> portno = 1;
			
			// Now sending signal to the remote behavior through the port functionality
			state MQTT_APISP {
				entry send new Subscribe("Return_AllItems") via apisp.APIS_MQTT; 
				then Idle;		
				state Idle;
					accept Return_AllItems via apisp.APIS_MQTT
					// Get the stuff and do something with them
					then Idle;
			}
		}
 		
 		part MQTTServer {
 			port getTopic:~APIS_DD;
 			port giveTopic:APIS_DD;
 			
 			state Serve{				
 				entry;
 				then Publ;
 				state Publ;
 					accept pub:Publish via getTopic.APIS_MQTT
 					// store information about who will provide "Publish::nametopic"
 				then Subsr;
 				
 				state Subsr;
 					accept Subscribe via giveTopic.APIS_MQTT
 					// store information about who want to receive "Subscribe::nametopic"
 				then Idle;
 				
 				state Idle;
 					accept retrnall:Return_AllItems via getTopic.APIS_MQTT
 					do send retrnall via giveTopic.APIS_MQTT
 				then Idle;
 			} 			
 		}
 				
 		connect APISProducer.apisc to MQTTServer.getTopic; 
 		connect MQTTServer.giveTopic to APISConsumer.apisp; 
		
 		connect TellUConsumer.apisp to APISProducer.tellu; 
 		
 		// Then we need to connect the application systems to the mandatory systems
 		connect APISProducer.serviceDiscovery to service_registry.serviceDiscovery;
 		connect TellUConsumer.serviceDiscovery to service_registry.serviceDiscovery;
 		connect APISConsumer.serviceDiscovery to service_registry.serviceDiscovery;
 		
 		// Same procedure for the other mandatory services
		
	}
	
}

```

### Generated round 1 (valid=False)

```sysml
// No extracted source
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "Empty extracted SysML source.",
    "count": 1,
    "lines": [
      1
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 1,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 1,
    "errors_after_import": 1,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "Empty extracted SysML source.",
        "count": 1,
        "lines": [
          1
        ]
      }
    ]
  }
]
```

## blind_024

### Requirement

This product-line variability specification organizes a vehicle family across a base design architecture, a superset variability model, and a concrete product configuration. In the base design, a vehicle comprises one engine, one transmission, and an optional sunroof. Each engine provides an automotive interface port and two or more cylinders with diameter attributes, supporting four-cylinder and six-cylinder engine variants alongside manual and automatic transmissions. Behaviorally, the vehicle performs power provision operations through torque generation and torque amplification actions.

The superset model introduces compatibility constraints across structural and behavioral variation points. A four-cylinder engine pairs exclusively with a manual transmission and corresponding torque actions, whereas a six-cylinder engine pairs exclusively with an automatic transmission, matching actions, and coupled port-to-diameter choices. The concrete four-cylinder vehicle configuration resolves all variation points by selecting the four-cylinder engine, manual transmission, omitted sunroof, and matching torque actions.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 12,
  "usages": 54,
  "ports": 5,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 12,
  "requirements": 0,
  "constraints": 0,
  "attributes": 6
}
```

### Reference model

```sysml
package VehicleVariabilityModel {

	package DesignModel {
		public import PartDefinitions::*;
		public import PartsTree::*;
		public import ActionDefinitions::*;
		public import ActionTree::*;
	
		package PartDefinitions {
			part def Vehicle;
			
		    attribute def Diameter;
		    part def Cylinder {
		        attribute diameter : Diameter[1];
		    }
		
		    part def Engine;
		    part def Transmission;
		    part def Sunroof;
		
		    port def AutoPort;
	    }
	    
	    package PartsTree {
	    	part vehicle : Vehicle {
	    		part engine : Engine[1];
	    		part transmission : Transmission[1];
	    		part sunroof : Sunroof[0..1];
	    	}
	    	
		    part engine : Engine {
		        port autoPort : AutoPort;
		        part cylinder : Cylinder[2..*];
		    }
		    
		    part '4cylEngine' :> engine {
		    	part :>> cylinder[4];
		    }
		    
		    part '6cylEngine' :> engine {
		    	part :>> cylinder[6];
		    }
		
			part transmission : Transmission;
		    part manualTransmission :> transmission;
		    part automaticTransmission :> transmission;
	    }
	
		package ActionDefinitions {   
		    action def GenerateTorque;
		    action def AmplifyTorque;
		    action def ProvidePower;
	    }
	    
	    package ActionTree {    
		    action generateTorque4Cyl : GenerateTorque;
		    action generateTorque6Cyl : GenerateTorque;
		    
		    action amplifyTorqueManual : AmplifyTorque;
		    action amplifyTorqueAutomatic : AmplifyTorque;
	    }	
	}
		
	package '150% Model' {
		private import DesignModel::*;
	
		package PartsTree {
		
		    // Variation point definitions
		
		    variation attribute def DiameterChoices :> Diameter {
		    	variant attribute diameterSmall;
		    	variant attribute diameterLarge;
		    }
		
		    variation part def EngineChoices :> Engine {
		        variant '4cylEngine';
		        variant '6cylEngine' {
		        	variation port :>> autoPort {
		        		variant port autoPort1;
		        		variant port autoPort2;
		        	}
		        	
		        	part :>> cylinder {
		        		attribute :>> diameter : DiameterChoices;
		        	}
		        	
		          	assert constraint {
		            	(autoPort == autoPort::autoPort1 and cylinder.diameter == cylinder::diameter::diameterSmall) xor
		             	(autoPort == autoPort::autoPort2 and cylinder.diameter == cylinder::diameter::diameterLarge)
		        	}
		        }
		    }
		
		    // Part superset model
		    
		    abstract part vehicleFamily :> vehicle {
		    	// Variation point usage
		        part :>> engine : EngineChoices[1];
		        
		        // Variation point with embedded variant definitions
		        variation part :>> transmission : Transmission[1] {
		        	variant manualTransmission;
		        	variant automaticTransmission;
		        }
		        
		        assert constraint {
		            (engine == engine::'4cylEngine' and transmission == transmission::manualTransmission) xor
		            (engine == engine::'6cylEngine' and transmission == transmission::automaticTransmission)
		        }
		        
		        // Variation point on variant multiplicity (inherited multiplicity is [0..1]) 
		        variation part :>> sunroof {
		        	variant part withSunroof[1];
		        	variant part withoutSunroof[0];
		        }
		        
		        perform ActionTree::providePowerFamily;
		    }
		}
		
		package ActionTree {
		
		    // Action superset Model
		    
		    action providePowerFamily : ProvidePower {
		        variation action generateTorque : GenerateTorque {
		        	variant generateTorque4Cyl;
		        	variant generateTorque6Cyl;
		        }
		        
		        variation action amplifyTorque : AmplifyTorque {
		        	variant amplifyTorqueManual;
		        	variant amplifyTorqueAutomatic;
		        }
		        
			    assert constraint {
			        (generateTorque == generateTorque::generateTorque4Cyl and 
			        	amplifyTorque == amplifyTorque::amplifyTorqueManual
			        ) xor
			        (generateTorque == generateTorque::generateTorque6Cyl and 
			        	amplifyTorque == amplifyTorque::amplifyTorqueAutomatic
			        )
			    }		   
		    }		    
		}
	}
	
	package '100% Model' {
		private import '150% Model'::*;
		
		// Vehicle instance model
		
	    part vehicle4Cyl :> PartsTree::vehicleFamily {
	        part :>> engine = engine::'4cylEngine';
	        part :>> transmission = transmission::manualTransmission;
	        part :>> sunroof = sunroof::withoutSunroof;
	        
	        perform action :>> providePowerFamily {
	            action :>> generateTorque = generateTorque::generateTorque4Cyl;
	            action :>> amplifyTorque = amplifyTorque::amplifyTorqueManual;
	        }
	    }
	}
}
```

### Generated round 1 (valid=True)

```sysml
package VehicleProductLine {
    private import ScalarValues::*;

    item def Torque;

    port def AutomotiveInterfacePort {
        out item torque : Torque;
        attribute portDiameter : Real;
    }

    part def Cylinder {
        attribute diameter : Real;
    }

    part def Engine {
        port automotivePort : AutomotiveInterfacePort;
        part cylinders : Cylinder [2..*];
        attribute cylinderCount : Integer;
    }

    part def FourCylinderEngine :> Engine {
        part :>> cylinders : Cylinder [4];
        attribute :>> cylinderCount : Integer = 4;
    }

    part def SixCylinderEngine :> Engine {
        part :>> cylinders : Cylinder [6];
        attribute :>> cylinderCount : Integer = 6;
    }

    part def Transmission;
    part def ManualTransmission :> Transmission;
    part def AutomaticTransmission :> Transmission;
    part def Sunroof;

    action def GenerateTorque;
    action def AmplifyTorque;

    action def PowerProvision {
        action generateTorque : GenerateTorque;
        action amplifyTorque : AmplifyTorque;
    }

    action def FourCylinderTorqueGeneration :> GenerateTorque;
    action def FourCylinderTorqueAmplification :> AmplifyTorque;
    action def SixCylinderTorqueGeneration :> GenerateTorque;
    action def SixCylinderTorqueAmplification :> AmplifyTorque;

    action def FourCylinderPowerProvision :> PowerProvision {
        action :>> generateTorque : FourCylinderTorqueGeneration;
        action :>> amplifyTorque : FourCylinderTorqueAmplification;
    }

    action def SixCylinderPowerProvision :> PowerProvision {
        action :>> generateTorque : SixCylinderTorqueGeneration;
        action :>> amplifyTorque : SixCylinderTorqueAmplification;
    }

    part def Vehicle {
        part engine : Engine [1];
        part transmission : Transmission [1];
        part sunroof : Sunroof [0..1];
        action powerProvision : PowerProvision;
    }

    enum def EngineChoice {
        fourCylinder;
        sixCylinder;
    }

    enum def TransmissionChoice {
        manual;
        automatic;
    }

    enum def TorqueActionChoice {
        fourCylinderTorque;
        sixCylinderTorque;
    }

    enum def DiameterChoice {
        small;
        large;
    }

    part def SupersetVehicle {
        attribute engineChoice : EngineChoice;
        attribute transmissionChoice : TransmissionChoice;
        attribute torqueActionChoice : TorqueActionChoice;
        attribute portDiameterChoice : DiameterChoice;
        attribute cylinderDiameterChoice : DiameterChoice;

        part fourCylinderEngine : FourCylinderEngine [0..1];
        part sixCylinderEngine : SixCylinderEngine [0..1];
        part manualTransmission : ManualTransmission [0..1];
        part automaticTransmission : AutomaticTransmission [0..1];
        part sunroofOption : Sunroof [0..1];
        action fourCylinderPowerProvision : FourCylinderPowerProvision [0..1];
        action sixCylinderPowerProvision : SixCylinderPowerProvision [0..1];

        constraint fourCylinderPairsManual {
            (engineChoice == EngineChoice::fourCylinder) implies (transmissionChoice == TransmissionChoice::manual)
        }

        constraint manualImpliesFourCylinder {
            (transmissionChoice == TransmissionChoice::manual) implies (engineChoice == EngineChoice::fourCylinder)
        }

        constraint fourCylinderPairsTorque {
            (engineChoice == EngineChoice::fourCylinder) implies (torqueActionChoice == TorqueActionChoice::fourCylinderTorque)
        }

        constraint fourCylinderTorqueImpliesFourCylinder {
            (torqueActionChoice == TorqueActionChoice::fourCylinderTorque) implies (engineChoice == EngineChoice::fourCylinder)
        }

        constraint sixCylinderPairsAutomatic {
            (engineChoice == EngineChoice::sixCylinder) implies (transmissionChoice == TransmissionChoice::automatic)
        }

        constraint automaticImpliesSixCylinder {
            (transmissionChoice == TransmissionChoice::automatic) implies (engineChoice == EngineChoice::sixCylinder)
        }

        constraint sixCylinderPairsTorque {
            (engineChoice == EngineChoice::sixCylinder) implies (torqueActionChoice == TorqueActionChoice::sixCylinderTorque)
        }

        constraint sixCylinderTorqueImpliesSixCylinder {
            (torqueActionChoice == TorqueActionChoice::sixCylinderTorque) implies (engineChoice == EngineChoice::sixCylinder)
        }

        constraint fourCylinderPortDiameter {
            (engineChoice == EngineChoice::fourCylinder) implies (portDiameterChoice == DiameterChoice::small)
        }

        constraint smallPortImpliesFourCylinder {
            (portDiameterChoice == DiameterChoice::small) implies (engineChoice == EngineChoice::fourCylinder)
        }

        constraint sixCylinderPortDiameter {
            (engineChoice == EngineChoice::sixCylinder) implies (portDiameterChoice == DiameterChoice::large)
        }

        constraint largePortImpliesSixCylinder {
            (portDiameterChoice == DiameterChoice::large) implies (engineChoice == EngineChoice::sixCylinder)
        }

        constraint portMatchesCylinderDiameterSmall {
            (portDiameterChoice == DiameterChoice::small) implies (cylinderDiameterChoice == DiameterChoice::small)
        }

        constraint portMatchesCylinderDiameterLarge {
            (portDiameterChoice == DiameterChoice::large) implies (cylinderDiameterChoice == DiameterChoice::large)
        }
    }

    part def FourCylinderVehicleConfiguration {
        part engine : FourCylinderEngine [1];
        part transmission : ManualTransmission [1];
        part sunroof : Sunroof [0..0];
        action powerProvision : FourCylinderPowerProvision;

        attribute engineChoice : EngineChoice = EngineChoice::fourCylinder;
        attribute transmissionChoice : TransmissionChoice = TransmissionChoice::manual;
        attribute torqueActionChoice : TorqueActionChoice = TorqueActionChoice::fourCylinderTorque;
        attribute portDiameterChoice : DiameterChoice = DiameterChoice::small;
        attribute cylinderDiameterChoice : DiameterChoice = DiameterChoice::small;
    }

    part fourCylinderVehicle : FourCylinderVehicleConfiguration;
}
```

Compiler errors:

```json
[]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 0,
    "syntax_errors_present": false,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 0,
    "errors_after_import": 0,
    "new_error_introduced": false,
    "diagnostics_after_import": []
  }
]
```

## blind_025

### Requirement

Specify a modular system architecture model named CircularImport that organizes mutually referencing component libraries and validates transitive visibility across them. Within CircularImport, define two peer namespaces, P1 and P2, that establish bidirectional public visibility to each other. Library P1 defines component type A while exposing all definitions from P2, and library P2 defines component type B while exposing all definitions from P1. Include two verification namespaces, Test1 and Test2, where Test1 draws visibility from P1 and Test2 draws visibility from P2. Each instantiates a component x typed as A and a component y typed as B. Additionally, at the top level of CircularImport, instantiate component x typed by P1's A and component y typed by B accessed transitively through P1, confirming that circular cross-library references resolve cleanly.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 2,
  "usages": 6,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
package CircularImport {

	package P1 {
		public import P2::*;
		part def A;
	}
	package P2 {
		public import P1::*;
		part def B;
	}
	package Test1 {
		public import P1::*;
		part x: A;
		part y: B;
	}
	package Test2 {
		public import P2::*;
		part x: A;
		part y: B;
	}
	
	part x: P1::A;
	
	// The following should not fail.
	part y: P1::B;
	
}
```

### Generated round 1 (valid=False)

```sysml
package CircularImport {
    doc
    /*
     * Modular system architecture model demonstrating mutually referencing
     * component libraries (circular public imports) and validating that
     * transitive visibility resolves cleanly across them.
     */

    // ------------------------------------------------------------------
    // Peer library P1: defines component type A and publicly exposes all
    // definitions of peer library P2 (bidirectional public visibility).
    // ------------------------------------------------------------------
    package P1 {
        doc /* Library P1: owns A, publicly re-exports everything from P2. */

        public import P2::*;

        part def A {
            doc /* Component type A defined in library P1. */
        }
    }

    // ------------------------------------------------------------------
    // Peer library P2: defines component type B and publicly exposes all
    // definitions of peer library P1 (bidirectional public visibility).
    // ------------------------------------------------------------------
    package P2 {
        doc /* Library P2: owns B, publicly re-exports everything from P1. */

        public import P1::*;

        part def B {
            doc /* Component type B defined in library P2. */
        }
    }

    // ------------------------------------------------------------------
    // Verification namespace Test1: draws visibility from P1 only.
    // A is owned by P1; B is reached transitively through P1's public
    // import of P2.
    // ------------------------------------------------------------------
    package Test1 {
        doc /* Verifies direct (A) and transitive (B) visibility via P1. */

        import P1::*;

        part x : A;
        part y : B;
    }

    // ------------------------------------------------------------------
    // Verification namespace Test2: draws visibility from P2 only.
    // B is owned by P2; A is reached transitively through P2's public
    // import of P1.
    // ------------------------------------------------------------------
    package Test2 {
        doc /* Verifies direct (B) and transitive (A) visibility via P2. */

        import P2::*;

        part x : A;
        part y : B;
    }

    // ------------------------------------------------------------------
    // Top-level instantiation: x is typed by P1's own A, y is typed by B
    // accessed transitively through P1, confirming that circular
    // cross-library references resolve cleanly.
    // ------------------------------------------------------------------
    part x : P1::A;
    part y : P1::B;
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'import' expecting '}'",
    "count": 2,
    "lines": [
      45,
      59
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 2,
    "lines": [
      45,
      59
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at '}'",
    "count": 1,
    "lines": [
      63
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'A'.",
    "count": 2,
    "lines": [
      47,
      61
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'B'.",
    "count": 2,
    "lines": [
      48,
      62
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 2,
    "lines": [
      13,
      45
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An occurrence, item or part must be typed by occurrence definitions.",
    "count": 4,
    "lines": [
      47,
      48,
      61,
      62
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 13,
    "syntax_errors_present": true,
    "probe_executed": true,
    "targeted_imports": [
      "SI"
    ],
    "errors_before_same_runtime": 13,
    "errors_after_import": 9,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 2,
        "lines": [
          46,
          60
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 2,
        "lines": [
          46,
          60
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at '}'",
        "count": 1,
        "lines": [
          64
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 2,
        "lines": [
          14,
          46
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An occurrence, item or part must be typed by occurrence definitions.",
        "count": 4,
        "lines": [
          48,
          49,
          62,
          63
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'self' from DataValue, Part",
        "count": 4,
        "lines": [
          48,
          49,
          62,
          63
        ]
      }
    ]
  }
]
```

## blind_026

### Requirement

Specify a vehicle mass roll-up and constraint verification model named MassConstraintExample using standard mass quantities and kilogram units. Define component types Engine and Transmission, each carrying a mass attribute m, and model five alternative vehicle architectures, Vehicle1 through Vehicle5, each aggregating engine part eng and transmission part trans to govern total vehicle mass m. In Vehicle1, derive m directly as the sum of eng.m and trans.m. In Vehicle2, assert an inline equality constraint equating m to eng.m plus trans.m. In Vehicle3, assert MassConstraint3 enforcing totalMass equal to the sum of partMasses for eng.m and trans.m. In Vehicle4, bind reusable constraint instance mc of MassConstraint4 to the same summation equation. Finally, in Vehicle5, compute m as the component sum and assert MassLimit enforcing a maximum mass threshold of 2500 kg.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 10,
  "usages": 46,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 4,
  "attributes": 17
}
```

### Reference model

```sysml
package MassConstraintExample {
	private import ISQ::*;
	private import SI::*;
	private import NumericalFunctions::*;
	
	part def Engine {
		attribute m :> mass;
	}
	
	part def Transmission {
		attribute m :> mass;
	}
	
	part def Vehicle1 {
		attribute m : MassValue = eng.m + trans.m;
		
		part eng : Engine {
			attribute :>> m : MassValue;
		}
		
		part trans : Transmission {
			attribute :>> m : MassValue;
		}
	}
	
	part def Vehicle2 {
		assert constraint { m == eng.m + trans.m }
		
		attribute m : MassValue;
		
		part eng : Engine {
			attribute :>> m : MassValue;
		}
		
		part trans : Transmission {
			attribute :>> m : MassValue;
		}
	}
	
	constraint def MassConstraint3 {
		in totalMass : MassValue; 
		in partMasses : MassValue[0..*];
			
		totalMass == sum(partMasses)
	}
	
	part def Vehicle3 {
		assert constraint massConstraint : MassConstraint3 {
			in totalMass = m;
			in partMasses = (eng.m, trans.m);
		}
		
		attribute m : MassValue;
		
		part eng {
			attribute m : MassValue;
		}
		
		part trans {
			attribute m : MassValue;
		}
	}
	
	constraint def MassConstraint4 {
		in totalMass : MassValue;
		in partMasses : MassValue[0..*];
	}
	
	constraint mc : MassConstraint4 {
		in totalMass : MassValue; 
		in partMasses : MassValue[0..*];
		
		totalMass == sum(partMasses)
	}
	
	part def Vehicle4 {
		assert mc {
			in totalMass = m;
			in partMasses = (eng.m, trans.m);
		}
		
		attribute m : MassValue;
		
		part eng : Engine {
			attribute :>> m : MassValue;
		}
		
		part trans : Transmission {
			attribute :>> m : MassValue;
		}
	}
	
	constraint def MassLimit {
		in mass : MassValue; 
		in maxMass : MassValue;
			
		mass <= maxMass
	}
	
	part def Vehicle5 {
		assert constraint ml : MassLimit {
			in mass = m;
			in maxMass = 2500 [kg];
		}
		
		attribute m : MassValue = eng.m + trans.m;
		
		part eng : Engine {
			attribute :>> m : MassValue;
		}
		
		part trans : Transmission {
			attribute :>> m : MassValue;
		}
	}	
	
}
```

### Generated round 1 (valid=False)

```sysml
package MassConstraintExample {
    doc /* Vehicle mass roll-up and constraint verification using standard
         * ISQ mass quantities and SI kilogram units.
         */

    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import SequenceFunctions::*;

    // ---------------------------------------------------------------
    // Component types carrying mass
    // ---------------------------------------------------------------
    part def Engine {
        attribute m : MassValue;
    }

    part def Transmission {
        attribute m : MassValue;
    }

    // ---------------------------------------------------------------
    // Reusable constraint definitions
    // ---------------------------------------------------------------
    constraint def MassConstraint3 {
        doc /* Total mass equals the sum of the contributing part masses. */
        attribute totalMass : MassValue;
        attribute partMasses : MassValue[2];
        totalMass == sum(partMasses)
    }

    constraint def MassConstraint4 {
        doc /* Reusable mass roll-up equation, bound through constraint usage mc. */
        attribute totalMass : MassValue;
        attribute partMasses : MassValue[2];
        totalMass == sum(partMasses)
    }

    constraint def MassLimit {
        doc /* Actual mass shall not exceed the maximum allowed mass. */
        attribute actualMass : MassValue;
        attribute maxMass : MassValue = 2500 [kg];
        actualMass <= maxMass
    }

    // ---------------------------------------------------------------
    // Alternative vehicle architectures
    // ---------------------------------------------------------------
    part def Vehicle1 {
        doc /* Mass derived directly by an attribute value expression. */
        part eng : Engine;
        part trans : Transmission;
        attribute m : MassValue = eng.m + trans.m;
    }

    part def Vehicle2 {
        doc /* Mass roll-up asserted by an inline equality constraint. */
        part eng : Engine;
        part trans : Transmission;
        attribute m : MassValue;
        assert constraint massRollup2 {
            m == eng.m + trans.m
        }
    }

    part def Vehicle3 {
        doc /* Mass roll-up asserted using MassConstraint3. */
        part eng : Engine;
        part trans : Transmission;
        attribute m : MassValue;
        assert constraint massRollup3 : MassConstraint3 {
            attribute :>> totalMass = m;
            attribute :>> partMasses = (eng.m, trans.m);
        }
    }

    part def Vehicle4 {
        doc /* Reusable constraint instance mc bound to the summation equation. */
        part eng : Engine;
        part trans : Transmission;
        attribute m : MassValue;
        assert constraint mc : MassConstraint4 {
            attribute :>> totalMass = m;
            attribute :>> partMasses = (eng.m, trans.m);
        }
    }

    part def Vehicle5 {
        doc /* Mass computed as component sum and limited to 2500 kg. */
        part eng : Engine;
        part trans : Transmission;
        attribute m : MassValue = eng.m + trans.m;
        assert constraint massLimit5 : MassLimit {
            attribute :>> actualMass = m;
            attribute :>> maxMass = 2500 [kg];
        }
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'sum'.",
    "count": 2,
    "lines": [
      29,
      36
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must invoke a behavior or a behavioral feature",
    "count": 2,
    "lines": [
      29,
      36
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot override a binding feature value",
    "count": 1,
    "lines": [
      95
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 5,
    "syntax_errors_present": false,
    "probe_executed": true,
    "targeted_imports": [
      "NumericalFunctions"
    ],
    "errors_before_same_runtime": 5,
    "errors_after_import": 1,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cannot override a binding feature value",
        "count": 1,
        "lines": [
          96
        ]
      }
    ]
  }
]
```

## blind_027

### Requirement

The EnumerationTest model defines discrete value sets, attribute-backed enumerations, and numeric choice constraints for system parameters. Base attribute type Color declares a natural-number property val. The enumeration ColorKind extends Color with three distinct members (red, blue, and green), assigning val to 0, 1, and 2 respectively. Three variables capture color selections: color typed as ColorKind, color1 initialized to blue, and attribute color2 bound to color1.

Additionally, enumeration E1 defines three symbolic choices (a, b, and c), while E2 defines an empty choice domain. For continuous engineering dimensions, attribute type Size extends real numbers, and enumeration SizeChoice constrains Size to three discrete real values: 60.0, 70.0, and 80.0. Finally, variable size selects 60.0 from SizeChoice.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 6,
  "usages": 17,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 4
}
```

### Reference model

```sysml
package EnumerationTest {
	
	attribute def Color {
		attribute val : ScalarValues::Natural;
	}
	
	enum def ColorKind :> Color {
		doc
		/*
		 * An EnumerationDefinition can contain only EnumerationUsages. However,
		 * it can specialize an AttributeDefinition in order to inherit
		 * common features for its enumeration values.
		 */
	
		enum red {
			:>> val = 0;
		}
		enum blue {
			:>> val = 1;
		}
		enum green {
			:>> val = 2;
		}
	}
	
	enum color : ColorKind;
	enum color1 = ColorKind::blue;	// Implicitly typed by ColorKind.
	attribute color2 : ColorKind = color1;
	
	enum def E1 { a; b; c; 
		doc
		/*
		 * The "enum" keyword is optional for EnumerationUsages used to define the
		 * enumerated values of an EnumerationDefinition.
		 */
	}
	
	enum def E2;
	
	attribute def Size :> ScalarValues::Real {
		doc
		/*
		 * An EnumerationDefinition can also be used to restrict a supertype to
		 * specific values.
		 */
	}		
	enum def SizeChoice :> Size {
		= 60.0;
		= 70.0;
		= 80.0;
	}	
	enum size: SizeChoice = 60.0;
	
}
```

### Generated round 1 (valid=False)

```sysml
package EnumerationTest {
    private import ScalarValues::*;

    // Base attribute type for colors: carries a natural-number property val
    attribute def Color {
        attribute val : Natural;
    }

    // Enumeration of colors, extending Color and assigning val per literal
    enum def ColorKind :> Color {
        red   : val = 0;
        blue  : val = 1;
        green : val = 2;
    }

    // Color selection variables
    attribute color  : ColorKind;                 // typed color selection
    attribute color1 : ColorKind = ColorKind::blue; // initialized to blue
    attribute color2 : ColorKind = color1;          // bound to color1

    // Symbolic choice domain
    enum def E1 {
        a;
        b;
        c;
    }

    // Empty choice domain
    enum def E2 {
    }

    // Continuous engineering dimension: Size extends real numbers
    attribute def Size :> Real;

    // Size constrained to three discrete real values
    enum def SizeChoice :> Size {
        60.0;
        70.0;
        80.0;
    }

    // Size selection variable: selects 60.0 from SizeChoice
    attribute size : SizeChoice = 60.0;
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '60'",
    "count": 1,
    "lines": [
      37
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      44
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'SizeChoice'.",
    "count": 1,
    "lines": [
      43
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An enumeration must be typed by one enumeration definition.",
    "count": 3,
    "lines": [
      11,
      12,
      13
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 4,
    "lines": [
      11,
      12,
      13,
      43
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 3,
    "lines": [
      11,
      12,
      13
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 10,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 10,
    "errors_after_import": 10,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '60'",
        "count": 1,
        "lines": [
          37
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          44
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'SizeChoice'.",
        "count": 1,
        "lines": [
          43
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An enumeration must be typed by one enumeration definition.",
        "count": 3,
        "lines": [
          11,
          12,
          13
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 4,
        "lines": [
          11,
          12,
          13,
          43
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 3,
        "lines": [
          11,
          12,
          13
        ]
      }
    ]
  }
]
```

## blind_028

### Requirement

Model a three-dimensional vehicle geometric assembly with nested coordinate-frame transformations and parametric bolt-pattern constraints. Define a chassis as a 4800x1840x1350 mm box, a lug bolt as a cylinder (14 mm radius, 40 mm height), and a wheel as a 220 mm wide cylinder whose radius equals half of 22 inches plus 110 mm of tire height. Equip each wheel with one to five lug bolts constrained evenly over 360 degrees at 72-degree intervals along a 60 mm placement circle at -8 mm axial offset. Instantiate a vehicle with a millimeter datum at the chassis bottom center (+X forward, +Z upward), center the chassis via negative half-length and half-width translation, and mount four wheels—front at x=1670, rear at x=-1820, y=±720, and z=80 mm—oriented via 90-degree X-axis rotations.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 4,
  "usages": 54,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 32
}
```

### Reference model

```sysml
package VehicleGeometryAndCoordinateFrames {
    private import TrigFunctions::*;
    private import ISQ::*;
    private import SI::*;
    private import Time::*;

    private import ShapeItems::*;
    private import SpatialItems::*;

    private import MeasurementReferences::CoordinateFrame;
    private import MeasurementReferences::TranslationRotationSequence;
    private import MeasurementReferences::Translation;
    private import MeasurementReferences::Rotation;
    
    private import Collections::Array;
    private import ScalarValues::Boolean;
    private import ScalarValues::Real;
    private import ScalarValues::Natural;
	private import ControlFunctions::forAll;
    
    part def Vehicle :> SpatialItem;

    part def Chassis :> SpatialItem {
        item :>> shape = new Box(4800 [mm], 1840 [mm], 1350 [mm]);
    }

    part def Wheel :> SpatialItem {
		doc
		/*
		 * Generic wheel with lugbolts
		 * 
		 * The radius is estimated for a 22 inch hub plus 110 mm tire height.
		 * The wheel width is equal to the cylinder height.
		 * The wheel has 5 lugbolts that are evenly distributed along a circle centered at the wheel's center.
		 */
	
        item :>> shape : Cylinder {
            :>> radius = 22/2*25.4 + 110 [mm]; 
            :>> height = 220 [mm];
        }
        attribute <wcf> wheelCoordinateFrame : CoordinateFrame;
        
        attribute numberOfBolts : Natural = 5;	
		part lugBolts : LugBolt[1..numberOfBolts] :> subSpatialParts;
		
		/* 
		 * As an example of a more involved placement of composite parts, constrain the positions of the coordinate frame origins 
		 * of the lugbolts to a circle with radius lbpr distributed evenly over 360°.
		 */
        attribute <lbpr> lugBoltPlacementRadius :>> radius default 60 [mm];
		private attribute lugBoltDistributionAngle :>> planeAngle = 360/numberOfBolts ['°'];
        private attribute lbda : Real = lugBoltDistributionAngle.num * (pi/180); // lugBoltDistributionAngle in radian
		assert constraint {
			(1..numberOfBolts)->forAll {
				in i : Natural;
				private attribute lbcf = lugBolts#(i).coordinateFrame; 
				private attribute trs : TranslationRotationSequence {
					:>> source = wcf;
					:>> target = lbcf;
					:>> elements = new Translation((lbpr*cos((i-1)*lbda), lbpr*sin((i-1)*lbda), -8)[wcf]); 
				}
				lbcf.transformation == trs
			}
		}
    }

    part def LugBolt :> SpatialItem {
    	item :>> shape : Cylinder {
    		:>> radius = 14 [mm];
    		:>> height = 40 [mm];
    	}
    }

    part vehicle : Vehicle, SpatialItem {
		/* 
		 * Vehicle frame origin at center of bottom plate of chassis
		 * with +Z upwards and +X in the forward (front) direction
		 */
        attribute datum :>> coordinateFrame {
            :>> mRefs = (mm, mm, mm);
        }

        part chassis : Chassis[1] :> componentParts {
			attribute :>> coordinateFrame {
				attribute :>> transformation : TranslationRotationSequence {
	 	          	attribute :>> source = datum;
                	attribute :>> elements = new Translation((-(shape as Box).length/2, -(shape as Box).width/2, 0)[datum]);
                }
			}
        }

        private attribute plusXAxis : Array { :>> dimensions = 3; :>> elements : Real[3] = (1, 0, 0); }
        private attribute frontWheelXShift : Real = 1670;
        private attribute rearWheelXShift : Real = -1820;
        private attribute wheelYShift : Real = 720;

        part leftFrontWheel : Wheel[1] :> componentParts {
            attribute :>> coordinateFrame {
                attribute :>> transformation : TranslationRotationSequence {
	            	attribute :>> source = datum;
                	attribute :>> elements = (new Translation((frontWheelXShift, wheelYShift, 80)[datum]), new Rotation(plusXAxis[datum], -90['°']));
                }
            }
        }
        part rightFrontWheel : Wheel[1] :> componentParts {
            attribute :>> coordinateFrame {
                attribute :>> transformation : TranslationRotationSequence {
                	attribute :>> source = datum;
                	attribute :>> elements = (new Translation((frontWheelXShift, -wheelYShift, 80)[datum]), new Rotation((1, 0, 0)[datum], 90['°']));
                }
            }
        }
        part leftRearWheel : Wheel[1] :> componentParts {
            attribute :>> coordinateFrame {
                attribute :>> transformation : TranslationRotationSequence {
                	attribute :>> source = datum;
                	attribute :>> elements = (new Translation((rearWheelXShift, wheelYShift, 80)[datum]), new Rotation((1, 0, 0)[datum], 90['°']));
                }
            }
        }
        part rightRearWheel : Wheel[1] :> componentParts {
            attribute :>> coordinateFrame {
                attribute :>> transformation : TranslationRotationSequence {
					attribute :>> source = datum;
                	attribute :>> elements = (new Translation((rearWheelXShift, -wheelYShift, 80)[datum]), new Rotation((-1, 0, 0)[datum], 90['°']));
                }
            }
        }
    }
}

```

### Generated round 1 (valid=False)

```sysml
package VehicleGeometricAssemblyModel {

	doc
	/*
	 * Three-dimensional vehicle geometric assembly with nested coordinate-frame
	 * transformations and parametric lug-bolt pattern constraints.
	 * Linear unit  : millimetre (mm)  [SI::mm]
	 * Angular unit : degree (deg)
	 * Datum        : chassis bottom centre, +X forward, +Y left, +Z upward, right handed.
	 */

	private import ScalarValues::*;
	private import ISQ::*;
	private import SI::*;
	private import ScalarFunctions::*;

	// =========================================================================
	// 1. VALUE TYPES, UNITS AND GLOBAL CONSTANTS
	// =========================================================================

	attribute def LengthMM :> ISQ::LengthValue {
		doc /* Length quantity expressed in millimetres, unit symbol mm. */
	}

	attribute def AngleDeg :> Real {
		doc /* Plane angle quantity expressed in degrees, unit symbol deg. */
	}

	attribute mmPerInch : Real = 25.4;
	attribute piConst : Real = 3.141592653589793;
	attribute fullCircle : AngleDeg = 360.0;
	attribute nominalBoltPitch : AngleDeg = 72.0;
	attribute minBoltCount : Integer = 1;
	attribute maxBoltCount : Integer = 5;

	attribute def Vector3D {
		attribute x : LengthMM = 0.0 [mm];
		attribute y : LengthMM = 0.0 [mm];
		attribute z : LengthMM = 0.0 [mm];
	}

	attribute def Translation3D :> Vector3D;

	attribute def Rotation3D {
		attribute aboutX : AngleDeg = 0.0;
		attribute aboutY : AngleDeg = 0.0;
		attribute aboutZ : AngleDeg = 0.0;
		attribute angleUnit : String = "deg";
		attribute rotationOrder : String = "X then Y then Z (intrinsic)";
	}

	attribute def CoordinateFrame3D {
		attribute frameName : String = "unnamed";
		attribute lengthUnit : String = "mm";
		attribute angleUnit : String = "deg";
		attribute origin : Translation3D;
		attribute orientation : Rotation3D;
		attribute xAxisSense : String = "+X forward";
		attribute yAxisSense : String = "+Y left";
		attribute zAxisSense : String = "+Z upward";
		attribute rightHanded : Boolean = true;
	}

	attribute def BoxShape {
		attribute length : LengthMM;
		attribute width : LengthMM;
		attribute height : LengthMM;
		attribute localDatum : String = "minimum corner at local origin (0,0,0)";
	}

	attribute def CylinderShape {
		attribute radius : LengthMM;
		attribute height : LengthMM;
		attribute axis : String = "+Z";
		attribute localDatum : String = "centre of bottom face";
	}

	// =========================================================================
	// 2. ITEMS, PORTS AND INTERFACES (frame nesting / wheel mounting)
	// =========================================================================

	item def PlacementTransform {
		attribute parentFrameName : String;
		attribute childFrameName : String;
		attribute translation : Translation3D;
		attribute rotation : Rotation3D;
	}

	item def EstablishDatumCommand;
	item def CenterChassisCommand;
	item def MountWheelsCommand;
	item def PatternBoltsCommand;
	item def CompleteAssemblyCommand;

	port def FramePort {
		out attribute frame : CoordinateFrame3D;
		out item placement : PlacementTransform;
	}

	port def WheelMountPort {
		out attribute mountPoint : Vector3D;
		out attribute mountOrientation : Rotation3D;
		out item mountPlacement : PlacementTransform;
		in attribute hubAxialOffset : LengthMM;
	}

	interface def FrameNestingInterface {
		end parentSide : FramePort;
		end childSide : ~FramePort;
		flow transformFlow of PlacementTransform
			from parentSide.placement to childSide.placement;
	}

	interface def WheelMountInterface {
		end chassisSide : WheelMountPort;
		end wheelSide : ~WheelMountPort;
		flow mountFlow of PlacementTransform
			from chassisSide.mountPlacement to wheelSide.mountPlacement;
	}

	// =========================================================================
	// 3. PARAMETRIC CALCULATIONS
	// =========================================================================

	calc def InchToMillimeter {
		in attribute value_in : Real;
		return attribute value_mm : LengthMM = value_in * 25.4 [mm];
	}

	calc def HalfExtent {
		in attribute extent : LengthMM;
		return attribute half : LengthMM = extent / 2.0;
	}

	calc def WheelRadiusCalc {
		in attribute rimDiameter_in : Real;
		in attribute tireHeight : LengthMM;
		return attribute radius : LengthMM = rimDiameter_in * 12.7 [mm] + tireHeight;
	}

	calc def BoltPatternAngleCalc {
		in attribute patternIndex : Integer;
		in attribute pitch : AngleDeg;
		return attribute angle : AngleDeg = (patternIndex - 1) * pitch;
	}

	calc def BoltPatternXCalc {
		in attribute circleRadius : LengthMM;
		in attribute angle : AngleDeg;
		return attribute x : LengthMM = circleRadius * cos(angle * piConst / 180.0);
	}

	calc def BoltPatternYCalc {
		in attribute circleRadius : LengthMM;
		in attribute angle : AngleDeg;
		return attribute y : LengthMM = circleRadius * sin(angle * piConst / 180.0);
	}

	calc def RotateAboutX {
		doc /* Rotates a vector about the frame X axis; angle given in degrees. */
		in attribute v : Vector3D;
		in attribute angle : AngleDeg;
		return attribute result : Vector3D {
			attribute :>> x = v.x;
			attribute :>> y = v.y * cos(angle * piConst / 180.0) - v.z * sin(angle * piConst / 180.0);
			attribute :>> z = v.y * sin(angle * piConst / 180.0) + v.z * cos(angle * piConst / 180.0);
		}
	}

	calc def ComposeNestedFrame {
		doc /* Child origin = parent origin + parent-rotation applied to local translation. */
		in attribute parent : CoordinateFrame3D;
		in attribute localTranslation : Translation3D;
		in attribute localRotation : Rotation3D;
		return attribute child : CoordinateFrame3D {
			attribute :>> origin {
				attribute :>> x = parent.origin.x + localTranslation.x;
				attribute :>> y = parent.origin.y
					+ localTranslation.y * cos(localRotation.aboutX * piConst / 180.0)
					- localTranslation.z * sin(localRotation.aboutX * piConst / 180.0);
				attribute :>> z = parent.origin.z
					+ localTranslation.y * sin(localRotation.aboutX * piConst / 180.0)
					+ localTranslation.z * cos(localRotation.aboutX * piConst / 180.0);
			}
			attribute :>> orientation {
				attribute :>> aboutX = parent.orientation.aboutX + localRotation.aboutX;
				attribute :>> aboutY = parent.orientation.aboutY + localRotation.aboutY;
				attribute :>> aboutZ = parent.orientation.aboutZ + localRotation.aboutZ;
			}
		}
	}

	// =========================================================================
	// 4. CONSTRAINT DEFINITIONS
	// =========================================================================

	constraint def ChassisBoxConstraint {
		in attribute boxLength : LengthMM;
		in attribute boxWidth : LengthMM;
		in attribute boxHeight : LengthMM;
		constraint lengthEq { boxLength == 4800.0 [mm] }
		constraint widthEq { boxWidth == 1840.0 [mm] }
		constraint heightEq { boxHeight == 1350.0 [mm] }
	}

	constraint def ChassisCenteringConstraint {
		in attribute tx : LengthMM;
		in attribute ty : LengthMM;
		in attribute tz : LengthMM;
		in attribute boxLength : LengthMM;
		in attribute boxWidth : LengthMM;
		constraint negativeHalfLength { tx == -boxLength / 2.0 }
		constraint negativeHalfWidth { ty == -boxWidth / 2.0 }
		constraint bottomOnDatum { tz == 0.0 [mm] }
	}

	constraint def LugBoltGeometryConstraint {
		in attribute boltRadius : LengthMM;
		in attribute boltHeight : LengthMM;
		constraint radiusEq { boltRadius == 14.0 [mm] }
		constraint heightEq { boltHeight == 40.0 [mm] }
	}

	constraint def WheelGeometryConstraint {
		in attribute rimDiameter_in : Real;
		in attribute tireHeight : LengthMM;
		in attribute wheelRadius : LengthMM;
		in attribute wheelWidth : LengthMM;
		constraint rimEq { rimDiameter_in == 22.0 }
		constraint tireEq { tireHeight == 110.0 [mm] }
		constraint radiusEq { wheelRadius == rimDiameter_in * 12.7 [mm] + tireHeight }
		constraint radiusValue { wheelRadius == 389.4 [mm] }
		constraint widthEq { wheelWidth == 220.0 [mm] }
	}

	constraint def EvenBoltSpacingConstraint {
		in attribute boltCount : Integer;
		in attribute pitch : AngleDeg;
		in attribute sweep : AngleDeg;
		constraint countLower { boltCount >= 1 }
		constraint countUpper { boltCount <= 5 }
		constraint sweepEq { sweep == 360.0 }
		constraint pitchEq { pitch == sweep / 5.0 }
		constraint pitchValue { pitch == 72.0 }
		constraint closure { 5.0 * pitch == sweep }
		constraint noOverlap { boltCount * pitch <= sweep }
	}

	constraint def BoltPlacementCircleConstraint {
		in attribute circleRadius : LengthMM;
		in attribute axialOffset : LengthMM;
		in attribute boltX : LengthMM;
		in attribute boltY : LengthMM;
		in attribute boltZ : LengthMM;
		constraint onCircle { boltX * boltX + boltY * boltY == circleRadius * circleRadius }
		constraint axialEq { boltZ == axialOffset }
		constraint circleValue { circleRadius == 60.0 [mm] }
		constraint offsetValue { axialOffset == -8.0 [mm] }
	}

	constraint def DatumConventionConstraint {
		in attribute datum : CoordinateFrame3D;
		constraint linearUnit { datum.lengthUnit == "mm" }
		constraint angularUnit { datum.angleUnit == "deg" }
		constraint xForward { datum.xAxisSense == "+X forward" }
		constraint zUp { datum.zAxisSense == "+Z upward" }
		constraint rightHanded { datum.rightHanded == true }
		constraint originX { datum.origin.x == 0.0 [mm] }
		constraint originY { datum.origin.y == 0.0 [mm] }
		constraint originZ { datum.origin.z == 0.0 [mm] }
	}

	constraint def WheelPlacementConstraint {
		in attribute isFront : Boolean;
		in attribute px : LengthMM;
		in attribute py : LengthMM;
		in attribute pz : LengthMM;
		in attribute rotX : AngleDeg;
		constraint frontX { (not isFront) or (px == 1670.0 [mm]) }
		constraint rearX { isFront or (px == -1820.0 [mm]) }
		constraint lateralY { (py == 720.0 [mm]) or (py == -720.0 [mm]) }
		constraint verticalZ { pz == 80.0 [mm] }
		constraint orientationX { rotX == 90.0 }
	}

	// =========================================================================
	// 5. STRUCTURAL / GEOMETRIC PART DEFINITIONS
	// =========================================================================

	part def GeometricComponent {
		attribute componentName : String = "component";
		attribute localFrame : CoordinateFrame3D;
		port frameIn : ~FramePort;
		port frameOut : FramePort;
	}

	part def FrameTransform {
		doc /* Rigid nested coordinate-frame transformation: translation then rotation. */
		attribute transformName : String = "transform";
		attribute translation : Translation3D;
		attribute rotation : Rotation3D;
		port parentFrame : ~FramePort;
		port childFrame : FramePort;
	}

	part def DatumFrame {
		attribute datumName : String = "VehicleDatum";
		attribute datumLocation : String = "chassis bottom centre";
		attribute frame : CoordinateFrame3D {
			attribute :>> frameName = "VehicleDatum";
			attribute :>> lengthUnit = "mm";
			attribute :>> angleUnit = "deg";
			attribute :>> origin {
				attribute :>> x = 0.0 [mm];
				attribute :>> y = 0.0 [mm];
				attribute :>> z = 0.0 [mm];
			}
			attribute :>> orientation {
				attribute :>> aboutX = 0.0;
				attribute :>> aboutY = 0.0;
				attribute :>> aboutZ = 0.0;
			}
			attribute :>> xAxisSense = "+X forward";
			attribute :>> yAxisSense = "+Y left";
			attribute :>> zAxisSense = "+Z upward";
			attribute :>> rightHanded = true;
		}
		port frameOut : FramePort;
		assert constraint datumConvention : DatumConventionConstraint {
			attribute :>> datum = frame;
		}
	}

	part def Chassis :> GeometricComponent {
		attribute :>> componentName = "Chassis";
		attribute shape : BoxShape {
			attribute :>> length = 4800.0 [mm];
			attribute :>> width = 1840.0 [mm];
			attribute :>> height = 1350.0 [mm];
		}
		attribute halfLength : LengthMM = shape.length / 2.0;
		attribute halfWidth : LengthMM = shape.width / 2.0;
		attribute centeringTranslation : Translation3D {
			attribute :>> x = -halfLength;
			attribute :>> y = -halfWidth;
			attribute :>> z = 0.0 [mm];
		}
		port frontLeftMount : WheelMountPort;
		port frontRightMount : WheelMountPort;
		port rearLeftMount : WheelMountPort;
		port rearRightMount : WheelMountPort;

		assert constraint chassisBox : ChassisBoxConstraint {
			attribute :>> boxLength = shape.length;
			attribute :>> boxWidth = shape.width;
			attribute :>> boxHeight = shape.height;
		}
		assert constraint chassisCentered : ChassisCenteringConstraint {
			attribute :>> tx = centeringTranslation.x;
			attribute :>> ty = centeringTranslation.y;
			attribute :>> tz = centeringTranslation.z;
			attribute :>> boxLength = shape.length;
			attribute :>> boxWidth = shape.width;
		}
	}

	part def LugBolt :> GeometricComponent {
		attribute :>> componentName = "LugBolt";
		attribute shape : CylinderShape {
			attribute :>> radius = 14.0 [mm];
			attribute :>> height = 40.0 [mm];
			attribute :>> axis = "+Z";
		}
		attribute patternIndex : Integer = 1;
		attribute patternPitch : AngleDeg = 72.0;
		attribute placementAngle : AngleDeg = (patternIndex - 1) * patternPitch;
		attribute placementCircleRadius : LengthMM = 60.0 [mm];
		attribute axialOffset : LengthMM = -8.0 [mm];
		attribute placementX : LengthMM = placementCircleRadius * cos(placementAngle * piConst / 180.0);
		attribute placementY : LengthMM = placementCircleRadius * sin(placementAngle * piConst / 180.0);
		attribute placementZ : LengthMM = axialOffset;

		part boltPlacementFrame : FrameTransform {
			attribute :>> transformName = "BoltPatternFrame->Bolt";
			attribute :>> translation {
				attribute :>> x = placementX;
				attribute :>> y = placementY;
				attribute :>> z = placementZ;
			}
			attribute :>> rotation {
				attribute :>> aboutX = 0.0;
				attribute :>> aboutY = 0.0;
				attribute :>> aboutZ = placementAngle;
			}
		}

		connect frameIn to boltPlacementFrame.parentFrame;
		connect boltPlacementFrame.childFrame to frameOut;

		assert constraint boltGeometry : LugBoltGeometryConstraint {
			attribute :>> boltRadius = shape.radius;
			attribute :>> boltHeight = shape.height;
		}
		assert constraint boltOnCircle : BoltPlacementCircleConstraint {
			attribute :>> circleRadius = placementCircleRadius;
			attribute :>> axialOffset = axialOffset;
			attribute :>> boltX = placementX;
			attribute :>> boltY = placementY;
			attribute :>> boltZ = placementZ;
		}
		constraint indexRange { patternIndex >= 1 and patternIndex <= 5 }
	}

	part def Wheel :> GeometricComponent {
		attribute :>> componentName = "Wheel";

		// --- parametric wheel geometry -------------------------------------
		attribute rimDiameter_in : Real = 22.0;
		attribute rimDiameter : LengthMM = rimDiameter_in * 25.4 [mm];
		attribute rimRadius : LengthMM = rimDiameter / 2.0;
		attribute tireHeight : LengthMM = 110.0 [mm];
		attribute wheelRadius : LengthMM = rimRadius + tireHeight;
		attribute wheelWidth : LengthMM = 220.0 [mm];
		attribute shape : CylinderShape {
			attribute :>> radius = wheelRadius;
			attribute :>> height = wheelWidth;
			attribute :>> axis = "+Z";
		}

		// --- parametric bolt pattern ---------------------------------------
		attribute boltCount : Integer = 5;
		attribute boltPitch : AngleDeg = 72.0;
		attribute patternSweep : AngleDeg = 360.0;
		attribute boltCircleRadius : LengthMM = 60.0 [mm];
		attribute boltAxialOffset : LengthMM = -8.0 [mm];

		// --- mounting placement in the parent (datum) frame -----------------
		attribute isFrontAxle : Boolean = true;
		attribute mountLocation : Translation3D;
		attribute mountOrientation : Rotation3D {
			attribute :>> aboutX = 90.0;
			attribute :>> aboutY = 0.0;
			attribute :>> aboutZ = 0.0;
		}

		port hubMount : ~WheelMountPort;

		part boltPatternFrame : FrameTransform {
			attribute :>> transformName = "WheelFrame->BoltPatternDatum";
			attribute :>> translation {
				attribute :>> x = 0.0 [mm];
				attribute :>> y = 0.0 [mm];
				attribute :>> z = boltAxialOffset;
			}
			attribute :>> rotation {
				attribute :>> aboutX = 0.0;
				attribute :>> aboutY = 0.0;
				attribute :>> aboutZ = 0.0;
			}
		}

		part lugBolt : LugBolt[1..5] ordered {
			attribute :>> patternPitch = boltPitch;
			attribute :>> placementCircleRadius = boltCircleRadius;
			attribute :>> axialOffset = boltAxialOffset;
		}

		connect frameIn to boltPatternFrame.parentFrame;
		connect boltPatternFrame.childFrame to lugBolt.frameIn;

		assert constraint wheelGeometry : WheelGeometryConstraint {
			attribute :>> rimDiameter_in = rimDiameter_in;
			attribute :>> tireHeight = tireHeight;
			attribute :>> wheelRadius = wheelRadius;
			attribute :>> wheelWidth = wheelWidth;
		}
		assert constraint evenSpacing : EvenBoltSpacingConstraint {
			attribute :>> boltCount = boltCount;
			attribute :>> pitch = boltPitch;
			attribute :>> sweep = patternSweep;
		}
		constraint boltCountBounds { boltCount >= 1 and boltCount <= 5 }
	}

	part def FiveLugWheel :> Wheel {
		doc /* Wheel realised with the full five-bolt, 72-degree pattern. */
		attribute :>> boltCount = 5;

		part bolt1 :> lugBolt {
			attribute :>> componentName = "LugBolt1";
			attribute :>> patternIndex = 1;
			attribute :>> placementAngle = 0.0;
			attribute :>> placementX = 60.0 [mm];
			attribute :>> placementY = 0.0 [mm];
		}
		part bolt2 :> lugBolt {
			attribute :>> componentName = "LugBolt2";
			attribute :>> patternIndex = 2;
			attribute :>> placementAngle = 72.0;
			attribute :>> placementX = 18.5410 [mm];
			attribute :>> placementY = 57.0634 [mm];
		}
		part bolt3 :> lugBolt {
			attribute :>> componentName = "LugBolt3";
			attribute :>> patternIndex = 3;
			attribute :>> placementAngle = 144.0;
			attribute :>> placementX = -48.5410 [mm];
			attribute :>> placementY = 35.2671 [mm];
		}
		part bolt4 :> lugBolt {
			attribute :>> componentName = "LugBolt4";
			attribute :>> patternIndex = 4;
			attribute :>> placementAngle = 216.0;
			attribute :>> placementX = -48.5410 [mm];
			attribute :>> placementY = -35.2671 [mm];
		}
		part bolt5 :> lugBolt {
			attribute :>> componentName = "LugBolt5";
			attribute :>> patternIndex = 5;
			attribute :>> placementAngle = 288.0;
			attribute :>> placementX = 18.5410 [mm];
			attribute :>> placementY = -57.0634 [mm];
		}
	}

	part def Vehicle :> GeometricComponent {
		attribute :>> componentName = "Vehicle";
		attribute lengthUnit : String = "mm";
		attribute angleUnit : String = "deg";

		// --- global placement parameters ------------------------------------
		attribute frontAxleX : LengthMM = 1670.0 [mm];
		attribute rearAxleX : LengthMM = -1820.0 [mm];
		attribute halfTrack : LengthMM = 720.0 [mm];
		attribute wheelCenterHeight : LengthMM = 80.0 [mm];
		attribute wheelCount : Integer = 4;

		// --- datum and nested frame transformations --------------------------
		part datum : DatumFrame;

		part chassisCenteringTransform : FrameTransform {
			attribute :>> transformName = "Datum->ChassisBoxCorner";
			attribute :>> translation {
				attribute :>> x = -chassis.halfLength;
				attribute :>> y = -chassis.halfWidth;
				attribute :>> z = 0.0 [mm];
			}
			attribute :>> rotation {
				attribute :>> aboutX = 0.0;
				attribute :>> aboutY = 0.0;
				attribute :>> aboutZ = 0.0;
			}
		}

		part chassis : Chassis;

		part frontLeftMountTransform : FrameTransform {
			attribute :>> transformName = "Datum->FrontLeftWheel";
			attribute :>> translation {
				attribute :>> x = frontLeftWheel.mountLocation.x;
				attribute :>> y = frontLeftWheel.mountLocation.y;
				attribute :>> z = frontLeftWheel.mountLocation.z;
			}
			attribute :>> rotation {
				attribute :>> aboutX = frontLeftWheel.mountOrientation.aboutX;
				attribute :>> aboutY = 0.0;
				attribute :>> aboutZ = 0.0;
			}
		}
		part frontRightMountTransform : FrameTransform {
			attribute :>> transformName = "Datum->FrontRightWheel";
			attribute :>> translation {
				attribute :>> x = frontRightWheel.mountLocation.x;
				attribute :>> y = frontRightWheel.mountLocation.y;
				attribute :>> z = frontRightWheel.mountLocation.z;
			}
			attribute :>> rotation {
				attribute :>> aboutX = frontRightWheel.mountOrientation.aboutX;
				attribute :>> aboutY = 0.0;
				attribute :>> aboutZ = 0.0;
			}
		}
		part rearLeftMountTransform : FrameTransform {
			attribute :>> transformName = "Datum->RearLeftWheel";
			attribute :>> translation {
				attribute :>> x = rearLeftWheel.mountLocation.x;
				attribute :>> y = rearLeftWheel.mountLocation.y;
				attribute :>> z = rearLeftWheel.mountLocation.z;
			}
			attribute :>> rotation {
				attribute :>> aboutX = rearLeftWheel.mountOrientation.aboutX;
				attribute :>> aboutY = 0.0;
				attribute :>> aboutZ = 0.0;
			}
		}
		part rearRightMountTransform : FrameTransform {
			attribute :>> transformName = "Datum->RearRightWheel";
			attribute :>> translation {
				attribute :>> x = rearRightWheel.mountLocation.x;
				attribute :>> y = rearRightWheel.mountLocation.y;
				attribute :>> z = rearRightWheel.mountLocation.z;
			}
			attribute :>> rotation {
				attribute :>> aboutX = rearRightWheel.mountOrientation.aboutX;
				attribute :>> aboutY = 0.0;
				attribute :>> aboutZ = 0.0;
			}
		}

		// --- four wheels ------------------------------------------------------
		part wheel : FiveLugWheel[4] ordered;

		part frontLeftWheel :> wheel {
			attribute :>> componentName = "FrontLeftWheel";
			attribute :>> isFrontAxle = true;
			attribute :>> mountLocation {
				attribute :>> x = frontAxleX;
				attribute :>> y = halfTrack;
				attribute :>> z = wheelCenterHeight;
			}
			attribute :>> mountOrientation { attribute :>> aboutX = 90.0; }
		}
		part frontRightWheel :> wheel {
			attribute :>> componentName = "FrontRightWheel";
			attribute :>> isFrontAxle = true;
			attribute :>> mountLocation {
				attribute :>> x = frontAxleX;
				attribute :>> y = -halfTrack;
				attribute :>> z = wheelCenterHeight;
			}
			attribute :>> mountOrientation { attribute :>> aboutX = 90.0; }
		}
		part rearLeftWheel :> wheel {
			attribute :>> componentName = "RearLeftWheel";
			attribute :>> isFrontAxle = false;
			attribute :>> mountLocation {
				attribute :>> x = rearAxleX;
				attribute :>> y = halfTrack;
				attribute :>> z = wheelCenterHeight;
			}
			attribute :>> mountOrientation { attribute :>> aboutX = 90.0; }
		}
		part rearRightWheel :> wheel {
			attribute :>> componentName = "RearRightWheel";
			attribute :>> isFrontAxle = false;
			attribute :>> mountLocation {
				attribute :>> x = rearAxleX;
				attribute :>> y = -halfTrack;
				attribute :>> z = wheelCenterHeight;
			}
			attribute :>> mountOrientation { attribute :>> aboutX = 90.0; }
		}

		// --- nested frame chain: datum -> centering -> chassis -> mounts -> wheels
		interface datumToCentering : FrameNestingInterface
			connect datum.frameOut to chassisCenteringTransform.parentFrame;
		interface centeringToChassis : FrameNestingInterface
			connect chassisCenteringTransform.childFrame to chassis.frameIn;

		interface chassisToFL : FrameNestingInterface
			connect chassis.frameOut to frontLeftMountTransform.parentFrame;
		interface chassisToFR : FrameNestingInterface
			connect chassis.frameOut to frontRightMountTransform.parentFrame;
		interface chassisToRL : FrameNestingInterface
			connect chassis.frameOut to rearLeftMountTransform.parentFrame;
		interface chassisToRR : FrameNestingInterface
			connect chassis.frameOut to rearRightMountTransform.parentFrame;

		interface flMountToWheel : FrameNestingInterface
			connect frontLeftMountTransform.childFrame to frontLeftWheel.frameIn;
		interface frMountToWheel : FrameNestingInterface
			connect frontRightMountTransform.childFrame to frontRightWheel.frameIn;
		interface rlMountToWheel : FrameNestingInterface
			connect rearLeftMountTransform.childFrame to rearLeftWheel.frameIn;
		interface rrMountToWheel : FrameNestingInterface
			connect rearRightMountTransform.childFrame to rearRightWheel.frameIn;

		// --- physical hub mounting interfaces ---------------------------------
		interface flHub : WheelMountInterface
			connect chassis.frontLeftMount to frontLeftWheel.hubMount;
		interface frHub : WheelMountInterface
			connect chassis.frontRightMount to frontRightWheel.hubMount;
		interface rlHub : WheelMountInterface
			connect chassis.rearLeftMount to rearLeftWheel.hubMount;
		interface rrHub : WheelMountInterface
			connect chassis.rearRightMount to rearRightWheel.hubMount;

		// --- placement constraints --------------------------------------------
		assert constraint flPlacement : WheelPlacementConstraint {
			attribute :>> isFront = frontLeftWheel.isFrontAxle;
			attribute :>> px = frontLeftWheel.mountLocation.x;
			attribute :>> py = frontLeftWheel.mountLocation.y;
			attribute :>> pz = frontLeftWheel.mountLocation.z;
			attribute :>> rotX = frontLeftWheel.mountOrientation.aboutX;
		}
		assert constraint frPlacement : WheelPlacementConstraint {
			attribute :>> isFront = frontRightWheel.isFrontAxle;
			attribute :>> px = frontRightWheel.mountLocation.x;
			attribute :>> py = frontRightWheel.mountLocation.y;
			attribute :>> pz = frontRightWheel.mountLocation.z;
			attribute :>> rotX = frontRightWheel.mountOrientation.aboutX;
		}
		assert constraint rlPlacement : WheelPlacementConstraint {
			attribute :>> isFront = rearLeftWheel.isFrontAxle;
			attribute :>> px = rearLeftWheel.mountLocation.x;
			attribute :>> py = rearLeftWheel.mountLocation.y;
			attribute :>> pz = rearLeftWheel.mountLocation.z;
			attribute :>> rotX = rearLeftWheel.mountOrientation.aboutX;
		}
		assert constraint rrPlacement : WheelPlacementConstraint {
			attribute :>> isFront = rearRightWheel.isFrontAxle;
			attribute :>> px = rearRightWheel.mountLocation.x;
			attribute :>> py = rearRightWheel.mountLocation.y;
			attribute :>> pz = rearRightWheel.mountLocation.z;
			attribute :>> rotX = rearRightWheel.mountOrientation.aboutX;
		}
		constraint fourWheels { wheelCount == 4 }
	}

	// =========================================================================
	// 6. ASSEMBLY BEHAVIOUR (ACTIONS)
	// =========================================================================

	action def EstablishDatum {
		out item datumPlacement : PlacementTransform;
	}

	action def CenterChassis {
		in item datumPlacement : PlacementTransform;
		in attribute boxLength : LengthMM;
		in attribute boxWidth : LengthMM;
		out item chassisPlacement : PlacementTransform;
	}

	action def MountWheel {
		in item parentPlacement : PlacementTransform;
		in attribute px : LengthMM;
		in attribute py : LengthMM;
		in attribute pz : LengthMM;
		in attribute rotX : AngleDeg;
		out item wheelPlacement : PlacementTransform;
	}

	action def ApplyBoltPattern {
		in item wheelPlacements : PlacementTransform[4];
		in attribute boltCount : Integer;
		in attribute pitch : AngleDeg;
		in attribute circleRadius : LengthMM;
		in attribute axialOffset : LengthMM;
		out item boltPlacements : PlacementTransform[1..5];
	}

	action def AssembleVehicle {
		in attribute boxLength : LengthMM = 4800.0 [mm];
		in attribute boxWidth : LengthMM = 1840.0 [mm];
		in attribute boltCount : Integer = 5;
		out item assembledGeometry : PlacementTransform;

		first start;
		then action establishDatum : EstablishDatum;
		then action centerChassis : CenterChassis {
			attribute :>> boxLength = 4800.0 [mm];
			attribute :>> boxWidth = 1840.0 [mm];
		}
		then action mountFrontLeft : MountWheel {
			attribute :>> px = 1670.0 [mm];
			attribute :>> py = 720.0 [mm];
			attribute :>> pz = 80.0 [mm];
			attribute :>> rotX = 90.0;
		}
		then action mountFrontRight : MountWheel {
			attribute :>> px = 1670.0 [mm];
			attribute :>> py = -720.0 [mm];
			attribute :>> pz = 80.0 [mm];
			attribute :>> rotX = 90.0;
		}
		then action mountRearLeft : MountWheel {
			attribute :>> px = -1820.0 [mm];
			attribute :>> py = 720.0 [mm];
			attribute :>> pz = 80.0 [mm];
			attribute :>> rotX = 90.0;
		}
		then action mountRearRight : MountWheel {
			attribute :>> px = -1820.0 [mm];
			attribute :>> py = -720.0 [mm];
			attribute :>> pz = 80.0 [mm];
			attribute :>> rotX = 90.0;
		}
		then action applyBoltPattern : ApplyBoltPattern {
			attribute :>> boltCount = 5;
			attribute :>> pitch = 72.0;
			attribute :>> circleRadius = 60.0 [mm];
			attribute :>> axialOffset = -8.0 [mm];
		}
		then done;

		flow of PlacementTransform from establishDatum.datumPlacement to centerChassis.datumPlacement;
		flow of PlacementTransform from centerChassis.chassisPlacement to mountFrontLeft.parentPlacement;
		flow of PlacementTransform from centerChassis.chassisPlacement to mountFrontRight.parentPlacement;
		flow of PlacementTransform from centerChassis.chassisPlacement to mountRearLeft.parentPlacement;
		flow of PlacementTransform from centerChassis.chassisPlacement to mountRearRight.parentPlacement;
		flow of PlacementTransform from mountFrontLeft.wheelPlacement to applyBoltPattern.wheelPlacements;
		flow of PlacementTransform from mountFrontRight.wheelPlacement to applyBoltPattern.wheelPlacements;
		flow of PlacementTransform from mountRearLeft.wheelPlacement to applyBoltPattern.wheelPlacements;
		flow of PlacementTransform from mountRearRight.wheelPlacement to applyBoltPattern.wheelPlacements;
	}

	// =========================================================================
	// 7. ASSEMBLY LIFECYCLE (STATES AND TRANSITIONS)
	// =========================================================================

	state def VehicleAssemblyStates {
		attribute wheelCount : Integer = 4;
		attribute boltCount : Integer = 5;

		entry; then uninitialized;

		state uninitialized;
		state datumEstablished;
		state chassisCentered;
		state wheelsMounted;
		state boltsPatterned;
		state assemblyComplete;

		transition establishDatum
			first uninitialized
			accept cmd : EstablishDatumCommand
			then datumEstablished;

		transition centerChassis
			first datumEstablished
			accept cmd : CenterChassisCommand
			then chassisCentered;

		transition mountWheels
			first chassisCentered
			accept cmd : MountWheelsCommand
			if wheelCount == 4
			then wheelsMounted;

		transition patternBolts
			first wheelsMounted
			accept cmd : PatternBoltsCommand
			if boltCount >= 1 and boltCount <= 5
			then boltsPatterned;

		transition completeAssembly
			first boltsPatterned
			accept cmd : CompleteAssemblyCommand
			then assemblyComplete;
	}

	// =========================================================================
	// 8. REQUIREMENTS
	// =========================================================================

	requirement def ChassisBoxRequirement {
		doc /* The chassis shall be a box of 4800 mm x 1840 mm x 1350 mm. */
		subject chassis : Chassis;
		attribute requiredLength : LengthMM = 4800.0 [mm];
		attribute requiredWidth : LengthMM = 1840.0 [mm];
		attribute requiredHeight : LengthMM = 1350.0 [mm];
		require constraint {
			chassis.shape.length == requiredLength and
			chassis.shape.width == requiredWidth and
			chassis.shape.height == requiredHeight
		}
	}

	requirement def ChassisCenteringRequirement {
		doc /* The chassis shall be centred by negative half-length / half-width translation. */
		subject chassis : Chassis;
		require constraint {
			chassis.centeringTranslation.x == -chassis.shape.length / 2.0 and
			chassis.centeringTranslation.y == -chassis.shape.width / 2.0 and
			chassis.centeringTranslation.z == 0.0 [mm]
		}
	}

	requirement def LugBoltGeometryRequirement {
		doc /* Each lug bolt shall be a cylinder of radius 14 mm and height 40 mm. */
		subject bolt : LugBolt;
		require constraint {
			bolt.shape.radius == 14.0 [mm] and bolt.shape.height == 40.0 [mm]
		}
	}

	requirement def WheelGeometryRequirement {
		doc /* Wheel radius = half of a 22 inch rim plus 110 mm tyre height; width 220 mm. */
		subject wheel : Wheel;
		require constraint {
			wheel.rimDiameter_in == 22.0 and
			wheel.tireHeight == 110.0 [mm] and
			wheel.wheelRadius == wheel.rimDiameter_in * 12.7 [mm] + wheel.tireHeight and
			wheel.wheelRadius == 389.4 [mm] and
			wheel.wheelWidth == 220.0 [mm]
		}
	}

	requirement def BoltPatternRequirement {
		doc /* One to five lug bolts evenly spaced over 360 deg at 72 deg pitch,
		     * on a 60 mm placement circle at -8 mm axial offset. */
		subject wheel : Wheel;
		require constraint countBounds { wheel.boltCount >= 1 and wheel.boltCount <= 5 }
		require constraint spacing {
			wheel.patternSweep == 360.0 and
			wheel.boltPitch == 72.0 and
			wheel.boltPitch == wheel.patternSweep / 5.0
		}
		require constraint circle {
			wheel.boltCircleRadius == 60.0 [mm] and wheel.boltAxialOffset == -8.0 [mm]
		}
		require constraint perBolt {
			wheel.lugBolt.placementAngle == (wheel.lugBolt.patternIndex - 1) * wheel.boltPitch and
			wheel.lugBolt.placementZ == -8.0 [mm]
		}
	}

	requirement def DatumRequirement {
		doc /* Millimetre datum at chassis bottom centre, +X forward, +Z upward. */
		subject datum : DatumFrame;
		require constraint {
			datum.frame.lengthUnit == "mm" and
			datum.frame.xAxisSense == "+X forward" and
			datum.frame.zAxisSense == "+Z upward" and
			datum.frame.origin.x == 0.0 [mm] and
			datum.frame.origin.y == 0.0 [mm] and
			datum.frame.origin.z == 0.0 [mm]
		}
	}

	requirement def WheelPlacementRequirement {
		doc /* Four wheels: front x = 1670 mm, rear x = -1820 mm, y = +/-720 mm,
		     * z = 80 mm, each rotated 90 deg about X. */
		subject vehicle : Vehicle;
		require constraint count { vehicle.wheelCount == 4 }
		require constraint front {
			vehicle.frontLeftWheel.mountLocation.x == 1670.0 [mm] and
			vehicle.frontRightWheel.mountLocation
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'frame'",
    "count": 4,
    "lines": [
      96,
      309,
      330,
      923
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'attribute'",
    "count": 1,
    "lines": [
      330
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'require'",
    "count": 2,
    "lines": [
      922,
      937
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '.'",
    "count": 9,
    "lines": [
      923,
      924,
      925,
      926,
      927,
      928
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '=='",
    "count": 6,
    "lines": [
      923,
      924,
      925,
      926,
      927,
      928
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'and'",
    "count": 2,
    "lines": [
      926,
      927
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input ']'",
    "count": 3,
    "lines": [
      926,
      927,
      928
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '}'",
    "count": 1,
    "lines": [
      928
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input '<EOF>' expecting '}'",
    "count": 1,
    "lines": [
      939
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'cos'.",
    "count": 6,
    "lines": [
      150,
      165,
      166,
      179,
      183,
      379
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'sin'.",
    "count": 6,
    "lines": [
      156,
      165,
      166,
      180,
      182,
      380
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Classifier 'GeometricComponent'.",
    "count": 4,
    "lines": [
      334,
      367,
      414,
      526
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'componentName'.",
    "count": 13,
    "lines": [
      335,
      368,
      415,
      490,
      497,
      504,
      511,
      518,
      527,
      614,
      624,
      634,
      644
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'BoxShape'.",
    "count": 1,
    "lines": [
      336
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'length'.",
    "count": 3,
    "lines": [
      337,
      864,
      874
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'width'.",
    "count": 3,
    "lines": [
      338,
      865,
      875
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'height'.",
    "count": 5,
    "lines": [
      339,
      371,
      426,
      866,
      884
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'LengthMM'.",
    "count": 30,
    "lines": [
      341,
      342,
      377,
      378,
      379,
      380,
      381,
      419,
      420,
      421,
      422,
      423,
      434,
      435,
      532,
      533,
      534,
      535,
      730,
      731,
      737,
      738,
      739,
      748,
      749,
      754,
      755,
      860,
      861,
      862
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'length'.",
    "count": 3,
    "lines": [
      341,
      354,
      362
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'width'.",
    "count": 3,
    "lines": [
      342,
      355,
      363
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Translation3D'.",
    "count": 2,
    "lines": [
      343,
      439
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'WheelMountPort'.",
    "count": 4,
    "lines": [
      348,
      349,
      350,
      351
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ChassisBoxConstraint'.",
    "count": 1,
    "lines": [
      353
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'boxLength'.",
    "count": 2,
    "lines": [
      354,
      362
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'boxWidth'.",
    "count": 2,
    "lines": [
      355,
      363
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'boxHeight'.",
    "count": 1,
    "lines": [
      356
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'height'.",
    "count": 2,
    "lines": [
      356,
      402
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ChassisCenteringConstraint'.",
    "count": 1,
    "lines": [
      358
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'tx'.",
    "count": 1,
    "lines": [
      359
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'ty'.",
    "count": 1,
    "lines": [
      360
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'tz'.",
    "count": 1,
    "lines": [
      361
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'CylinderShape'.",
    "count": 2,
    "lines": [
      369,
      424
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'radius'.",
    "count": 3,
    "lines": [
      370,
      425,
      884
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'axis'.",
    "count": 2,
    "lines": [
      372,
      427
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Integer'.",
    "count": 7,
    "lines": [
      374,
      431,
      536,
      746,
      756,
      813,
      814
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'AngleDeg'.",
    "count": 6,
    "lines": [
      375,
      376,
      432,
      433,
      740,
      747
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'piConst'.",
    "count": 2,
    "lines": [
      379,
      380
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'FrameTransform'.",
    "count": 7,
    "lines": [
      383,
      448,
      541,
      557,
      570,
      583,
      596
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'transformName'.",
    "count": 7,
    "lines": [
      384,
      449,
      542,
      558,
      571,
      584,
      597
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'translation'.",
    "count": 7,
    "lines": [
      385,
      450,
      543,
      559,
      572,
      585,
      598
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'rotation'.",
    "count": 7,
    "lines": [
      390,
      455,
      548,
      564,
      577,
      590,
      603
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'aboutX'.",
    "count": 20,
    "lines": [
      391,
      441,
      456,
      549,
      565,
      621,
      578,
      631,
      591,
      641,
      604,
      651,
      694,
      701,
      708,
      715
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'aboutY'.",
    "count": 8,
    "lines": [
      392,
      442,
      457,
      550,
      566,
      579,
      592,
      605
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'aboutZ'.",
    "count": 8,
    "lines": [
      393,
      443,
      458,
      551,
      567,
      580,
      593,
      606
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'frameIn'.",
    "count": 8,
    "lines": [
      397,
      468,
      469,
      658,
      670,
      672,
      674,
      676
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'parentFrame'.",
    "count": 7,
    "lines": [
      397,
      468,
      656,
      661,
      663,
      665,
      667
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'frameOut'.",
    "count": 6,
    "lines": [
      398,
      656,
      661,
      663,
      665,
      667
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'childFrame'.",
    "count": 7,
    "lines": [
      398,
      469,
      658,
      670,
      672,
      674,
      676
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'LugBoltGeometryConstraint'.",
    "count": 1,
    "lines": [
      400
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'boltRadius'.",
    "count": 1,
    "lines": [
      401
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'boltHeight'.",
    "count": 1,
    "lines": [
      402
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'radius'.",
    "count": 1,
    "lines": [
      401
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'BoltPlacementCircleConstraint'.",
    "count": 1,
    "lines": [
      404
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'circleRadius'.",
    "count": 1,
    "lines": [
      405
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'boltX'.",
    "count": 1,
    "lines": [
      407
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'boltY'.",
    "count": 1,
    "lines": [
      408
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'boltZ'.",
    "count": 1,
    "lines": [
      409
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Real'.",
    "count": 1,
    "lines": [
      418
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Boolean'.",
    "count": 1,
    "lines": [
      438
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Rotation3D'.",
    "count": 1,
    "lines": [
      440
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to ConjugatedPortDefinition '~WheelMountPort'.",
    "count": 1,
    "lines": [
      446
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'WheelGeometryConstraint'.",
    "count": 1,
    "lines": [
      471
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'EvenBoltSpacingConstraint'.",
    "count": 1,
    "lines": [
      477
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'pitch'.",
    "count": 1,
    "lines": [
      479
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'sweep'.",
    "count": 1,
    "lines": [
      480
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'String'.",
    "count": 2,
    "lines": [
      528,
      529
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'DatumFrame'.",
    "count": 2,
    "lines": [
      539,
      921
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'FrameNestingInterface'.",
    "count": 10,
    "lines": [
      655,
      657,
      660,
      662,
      664,
      666,
      669,
      671,
      673,
      675
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'WheelMountInterface'.",
    "count": 4,
    "lines": [
      679,
      681,
      683,
      685
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'WheelPlacementConstraint'.",
    "count": 4,
    "lines": [
      689,
      696,
      703,
      710
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'isFront'.",
    "count": 4,
    "lines": [
      690,
      697,
      704,
      711
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'px'.",
    "count": 4,
    "lines": [
      691,
      698,
      705,
      712
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'py'.",
    "count": 4,
    "lines": [
      692,
      699,
      706,
      713
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'pz'.",
    "count": 4,
    "lines": [
      693,
      700,
      707,
      714
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'rotX'.",
    "count": 4,
    "lines": [
      694,
      701,
      708,
      715
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'PlacementTransform'.",
    "count": 17,
    "lines": [
      725,
      729,
      732,
      736,
      741,
      745,
      750,
      757,
      797,
      798,
      799,
      800,
      801,
      802,
      803,
      804,
      805
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'EstablishDatumCommand'.",
    "count": 1,
    "lines": [
      827
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'CenterChassisCommand'.",
    "count": 1,
    "lines": [
      832
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'MountWheelsCommand'.",
    "count": 1,
    "lines": [
      837
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'PatternBoltsCommand'.",
    "count": 1,
    "lines": [
      843
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'CompleteAssemblyCommand'.",
    "count": 1,
    "lines": [
      849
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'vehicle'.",
    "count": 2,
    "lines": [
      938,
      939
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'frontLeftWheel'.",
    "count": 1,
    "lines": [
      938
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'mountLocation'.",
    "count": 2,
    "lines": [
      938,
      939
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'x'.",
    "count": 1,
    "lines": [
      938
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'frontRightWheel'.",
    "count": 1,
    "lines": [
      939
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 12,
    "lines": [
      923,
      924,
      925,
      926,
      927,
      928
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must invoke a behavior or a behavioral feature",
    "count": 12,
    "lines": [
      150,
      156,
      165,
      166,
      179,
      180,
      182,
      183,
      379,
      380
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot override a binding feature value",
    "count": 56,
    "lines": [
      164,
      165,
      166,
      177,
      178,
      181,
      186,
      187,
      188,
      310,
      311,
      312,
      314,
      315,
      316,
      319,
      320,
      321,
      323,
      324,
      325,
      326,
      406,
      463,
      464,
      465,
      472,
      473,
      474,
      475,
      478,
      487,
      491,
      492,
      493,
      494,
      498,
      499,
      500,
      501,
      505,
      506,
      507,
      508,
      512,
      513,
      514,
      515,
      519,
      520,
      521,
      522,
      615,
      625,
      635,
      645
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'shape' from Item",
    "count": 3,
    "lines": [
      336,
      369,
      424
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 117,
    "lines": [
      336,
      341,
      342,
      343,
      369,
      374,
      375,
      376,
      377,
      378,
      379,
      380,
      381,
      406,
      418,
      419,
      420,
      421,
      422,
      423,
      424,
      431,
      432,
      433,
      434,
      435,
      438,
      439,
      440,
      463,
      464,
      465,
      472,
      473,
      474,
      475,
      478,
      487,
      491,
      492,
      493,
      494,
      498,
      499,
      500,
      501,
      505,
      506,
      507,
      508,
      512,
      513,
      514,
      515,
      519,
      520,
      521,
      522,
      528,
      529,
      532,
      533,
      534,
      535,
      536,
      615,
      616,
      621,
      625,
      626,
      631,
      635,
      636,
      641,
      645,
      646,
      651,
      730,
      731,
      737,
      738,
      739,
      740,
      746,
      747,
      748,
      749,
      754,
      755,
      756,
      762,
      763,
      766,
      767,
      768,
      769,
      772,
      773,
      774,
      775,
      778,
      779,
      780,
      781,
      784,
      785,
      786,
      787,
      790,
      791,
      792,
      793,
      813,
      814,
      860,
      861,
      862
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Should be a measurement reference (unit).",
    "count": 62,
    "lines": [
      337,
      338,
      339,
      346,
      370,
      371,
      377,
      378,
      419,
      421,
      423,
      434,
      435,
      451,
      452,
      493,
      494,
      500,
      501,
      507,
      508,
      514,
      515,
      521,
      522,
      532,
      533,
      534,
      535,
      546,
      754,
      755,
      762,
      763,
      766,
      767,
      768,
      772,
      773,
      774,
      778,
      779,
      780,
      784,
      785,
      786,
      792,
      793,
      860,
      861,
      862,
      876,
      884,
      893,
      894,
      895,
      896,
      911,
      915,
      938
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A port must be typed by port definitions.",
    "count": 8,
    "lines": [
      348,
      349,
      350,
      351,
      680,
      682,
      684,
      686
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A constraint must be typed by one constraint definition.",
    "count": 10,
    "lines": [
      353,
      358,
      400,
      404,
      471,
      477,
      689,
      696,
      703,
      710
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 4,
    "lines": [
      379,
      380,
      938,
      939
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An occurrence, item or part must be typed by occurrence definitions.",
    "count": 16,
    "lines": [
      383,
      448,
      539,
      541,
      557,
      570,
      583,
      596,
      725,
      729,
      732,
      736,
      741,
      745,
      750,
      757
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'shape' from Item, LugBolt",
    "count": 9,
    "lines": [
      462,
      489,
      496,
      503,
      510,
      517,
      882,
      884
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'shape' from Item, Wheel",
    "count": 63,
    "lines": [
      485,
      560,
      561,
      562,
      565,
      573,
      574,
      575,
      578,
      586,
      587,
      588,
      591,
      599,
      600,
      601,
      604,
      611,
      613,
      623,
      633,
      643,
      690,
      691,
      692,
      693,
      694,
      697,
      698,
      699,
      700,
      701,
      704,
      705,
      706,
      707,
      708,
      711,
      712,
      713,
      714,
      715,
      890,
      892,
      893,
      894,
      895,
      896,
      903,
      904,
      906,
      907,
      908,
      911,
      914,
      915
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'shape' from Chassis, Item",
    "count": 13,
    "lines": [
      544,
      545,
      555,
      859,
      864,
      865,
      866,
      872,
      874,
      875,
      876
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An interface must be typed by interface definitions.",
    "count": 14,
    "lines": [
      655,
      657,
      660,
      662,
      664,
      666,
      669,
      671,
      673,
      675,
      679,
      681,
      683,
      685
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Redefining feature must have a compatible direction",
    "count": 22,
    "lines": [
      762,
      763,
      766,
      767,
      768,
      769,
      772,
      773,
      774,
      775,
      778,
      779,
      780,
      781,
      784,
      785,
      786,
      787,
      790,
      791,
      792,
      793
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 29,
    "lines": [
      797,
      798,
      799,
      800,
      801,
      802,
      803,
      804,
      805,
      826,
      827,
      831,
      832,
      836,
      837,
      842,
      843,
      848,
      849,
      921
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 610,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 610,
    "errors_after_import": 610,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'frame'",
        "count": 4,
        "lines": [
          96,
          309,
          330,
          923
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'attribute'",
        "count": 1,
        "lines": [
          330
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'require'",
        "count": 2,
        "lines": [
          922,
          937
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '.'",
        "count": 9,
        "lines": [
          923,
          924,
          925,
          926,
          927,
          928
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '=='",
        "count": 6,
        "lines": [
          923,
          924,
          925,
          926,
          927,
          928
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'and'",
        "count": 2,
        "lines": [
          926,
          927
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input ']'",
        "count": 3,
        "lines": [
          926,
          927,
          928
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '}'",
        "count": 1,
        "lines": [
          928
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input '<EOF>' expecting '}'",
        "count": 1,
        "lines": [
          939
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'cos'.",
        "count": 6,
        "lines": [
          150,
          165,
          166,
          179,
          183,
          379
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'sin'.",
        "count": 6,
        "lines": [
          156,
          165,
          166,
          180,
          182,
          380
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Classifier 'GeometricComponent'.",
        "count": 4,
        "lines": [
          334,
          367,
          414,
          526
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'componentName'.",
        "count": 13,
        "lines": [
          335,
          368,
          415,
          490,
          497,
          504,
          511,
          518,
          527,
          614,
          624,
          634,
          644
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'BoxShape'.",
        "count": 1,
        "lines": [
          336
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'length'.",
        "count": 3,
        "lines": [
          337,
          864,
          874
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'width'.",
        "count": 3,
        "lines": [
          338,
          865,
          875
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'height'.",
        "count": 5,
        "lines": [
          339,
          371,
          426,
          866,
          884
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'LengthMM'.",
        "count": 30,
        "lines": [
          341,
          342,
          377,
          378,
          379,
          380,
          381,
          419,
          420,
          421,
          422,
          423,
          434,
          435,
          532,
          533,
          534,
          535,
          730,
          731,
          737,
          738,
          739,
          748,
          749,
          754,
          755,
          860,
          861,
          862
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'length'.",
        "count": 3,
        "lines": [
          341,
          354,
          362
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'width'.",
        "count": 3,
        "lines": [
          342,
          355,
          363
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Translation3D'.",
        "count": 2,
        "lines": [
          343,
          439
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'WheelMountPort'.",
        "count": 4,
        "lines": [
          348,
          349,
          350,
          351
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ChassisBoxConstraint'.",
        "count": 1,
        "lines": [
          353
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'boxLength'.",
        "count": 2,
        "lines": [
          354,
          362
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'boxWidth'.",
        "count": 2,
        "lines": [
          355,
          363
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'boxHeight'.",
        "count": 1,
        "lines": [
          356
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'height'.",
        "count": 2,
        "lines": [
          356,
          402
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ChassisCenteringConstraint'.",
        "count": 1,
        "lines": [
          358
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'tx'.",
        "count": 1,
        "lines": [
          359
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'ty'.",
        "count": 1,
        "lines": [
          360
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'tz'.",
        "count": 1,
        "lines": [
          361
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'CylinderShape'.",
        "count": 2,
        "lines": [
          369,
          424
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'radius'.",
        "count": 3,
        "lines": [
          370,
          425,
          884
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'axis'.",
        "count": 2,
        "lines": [
          372,
          427
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Integer'.",
        "count": 7,
        "lines": [
          374,
          431,
          536,
          746,
          756,
          813,
          814
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'AngleDeg'.",
        "count": 6,
        "lines": [
          375,
          376,
          432,
          433,
          740,
          747
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'piConst'.",
        "count": 2,
        "lines": [
          379,
          380
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'FrameTransform'.",
        "count": 7,
        "lines": [
          383,
          448,
          541,
          557,
          570,
          583,
          596
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'transformName'.",
        "count": 7,
        "lines": [
          384,
          449,
          542,
          558,
          571,
          584,
          597
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'translation'.",
        "count": 7,
        "lines": [
          385,
          450,
          543,
          559,
          572,
          585,
          598
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'rotation'.",
        "count": 7,
        "lines": [
          390,
          455,
          548,
          564,
          577,
          590,
          603
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'aboutX'.",
        "count": 20,
        "lines": [
          391,
          441,
          456,
          549,
          565,
          621,
          578,
          631,
          591,
          641,
          604,
          651,
          694,
          701,
          708,
          715
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'aboutY'.",
        "count": 8,
        "lines": [
          392,
          442,
          457,
          550,
          566,
          579,
          592,
          605
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'aboutZ'.",
        "count": 8,
        "lines": [
          393,
          443,
          458,
          551,
          567,
          580,
          593,
          606
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'frameIn'.",
        "count": 8,
        "lines": [
          397,
          468,
          469,
          658,
          670,
          672,
          674,
          676
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'parentFrame'.",
        "count": 7,
        "lines": [
          397,
          468,
          656,
          661,
          663,
          665,
          667
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'frameOut'.",
        "count": 6,
        "lines": [
          398,
          656,
          661,
          663,
          665,
          667
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'childFrame'.",
        "count": 7,
        "lines": [
          398,
          469,
          658,
          670,
          672,
          674,
          676
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'LugBoltGeometryConstraint'.",
        "count": 1,
        "lines": [
          400
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'boltRadius'.",
        "count": 1,
        "lines": [
          401
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'boltHeight'.",
        "count": 1,
        "lines": [
          402
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'radius'.",
        "count": 1,
        "lines": [
          401
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'BoltPlacementCircleConstraint'.",
        "count": 1,
        "lines": [
          404
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'circleRadius'.",
        "count": 1,
        "lines": [
          405
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'boltX'.",
        "count": 1,
        "lines": [
          407
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'boltY'.",
        "count": 1,
        "lines": [
          408
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'boltZ'.",
        "count": 1,
        "lines": [
          409
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Real'.",
        "count": 1,
        "lines": [
          418
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Boolean'.",
        "count": 1,
        "lines": [
          438
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Rotation3D'.",
        "count": 1,
        "lines": [
          440
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to ConjugatedPortDefinition '~WheelMountPort'.",
        "count": 1,
        "lines": [
          446
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'WheelGeometryConstraint'.",
        "count": 1,
        "lines": [
          471
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'EvenBoltSpacingConstraint'.",
        "count": 1,
        "lines": [
          477
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'pitch'.",
        "count": 1,
        "lines": [
          479
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'sweep'.",
        "count": 1,
        "lines": [
          480
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'String'.",
        "count": 2,
        "lines": [
          528,
          529
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'DatumFrame'.",
        "count": 2,
        "lines": [
          539,
          921
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'FrameNestingInterface'.",
        "count": 10,
        "lines": [
          655,
          657,
          660,
          662,
          664,
          666,
          669,
          671,
          673,
          675
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'WheelMountInterface'.",
        "count": 4,
        "lines": [
          679,
          681,
          683,
          685
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'WheelPlacementConstraint'.",
        "count": 4,
        "lines": [
          689,
          696,
          703,
          710
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'isFront'.",
        "count": 4,
        "lines": [
          690,
          697,
          704,
          711
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'px'.",
        "count": 4,
        "lines": [
          691,
          698,
          705,
          712
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'py'.",
        "count": 4,
        "lines": [
          692,
          699,
          706,
          713
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'pz'.",
        "count": 4,
        "lines": [
          693,
          700,
          707,
          714
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'rotX'.",
        "count": 4,
        "lines": [
          694,
          701,
          708,
          715
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'PlacementTransform'.",
        "count": 17,
        "lines": [
          725,
          729,
          732,
          736,
          741,
          745,
          750,
          757,
          797,
          798,
          799,
          800,
          801,
          802,
          803,
          804,
          805
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'EstablishDatumCommand'.",
        "count": 1,
        "lines": [
          827
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'CenterChassisCommand'.",
        "count": 1,
        "lines": [
          832
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'MountWheelsCommand'.",
        "count": 1,
        "lines": [
          837
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'PatternBoltsCommand'.",
        "count": 1,
        "lines": [
          843
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'CompleteAssemblyCommand'.",
        "count": 1,
        "lines": [
          849
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'vehicle'.",
        "count": 2,
        "lines": [
          938,
          939
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'frontLeftWheel'.",
        "count": 1,
        "lines": [
          938
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'mountLocation'.",
        "count": 2,
        "lines": [
          938,
          939
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'x'.",
        "count": 1,
        "lines": [
          938
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'frontRightWheel'.",
        "count": 1,
        "lines": [
          939
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 12,
        "lines": [
          923,
          924,
          925,
          926,
          927,
          928
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must invoke a behavior or a behavioral feature",
        "count": 12,
        "lines": [
          150,
          156,
          165,
          166,
          179,
          180,
          182,
          183,
          379,
          380
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cannot override a binding feature value",
        "count": 56,
        "lines": [
          164,
          165,
          166,
          177,
          178,
          181,
          186,
          187,
          188,
          310,
          311,
          312,
          314,
          315,
          316,
          319,
          320,
          321,
          323,
          324,
          325,
          326,
          406,
          463,
          464,
          465,
          472,
          473,
          474,
          475,
          478,
          487,
          491,
          492,
          493,
          494,
          498,
          499,
          500,
          501,
          505,
          506,
          507,
          508,
          512,
          513,
          514,
          515,
          519,
          520,
          521,
          522,
          615,
          625,
          635,
          645
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'shape' from Item",
        "count": 3,
        "lines": [
          336,
          369,
          424
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 117,
        "lines": [
          336,
          341,
          342,
          343,
          369,
          374,
          375,
          376,
          377,
          378,
          379,
          380,
          381,
          406,
          418,
          419,
          420,
          421,
          422,
          423,
          424,
          431,
          432,
          433,
          434,
          435,
          438,
          439,
          440,
          463,
          464,
          465,
          472,
          473,
          474,
          475,
          478,
          487,
          491,
          492,
          493,
          494,
          498,
          499,
          500,
          501,
          505,
          506,
          507,
          508,
          512,
          513,
          514,
          515,
          519,
          520,
          521,
          522,
          528,
          529,
          532,
          533,
          534,
          535,
          536,
          615,
          616,
          621,
          625,
          626,
          631,
          635,
          636,
          641,
          645,
          646,
          651,
          730,
          731,
          737,
          738,
          739,
          740,
          746,
          747,
          748,
          749,
          754,
          755,
          756,
          762,
          763,
          766,
          767,
          768,
          769,
          772,
          773,
          774,
          775,
          778,
          779,
          780,
          781,
          784,
          785,
          786,
          787,
          790,
          791,
          792,
          793,
          813,
          814,
          860,
          861,
          862
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Should be a measurement reference (unit).",
        "count": 62,
        "lines": [
          337,
          338,
          339,
          346,
          370,
          371,
          377,
          378,
          419,
          421,
          423,
          434,
          435,
          451,
          452,
          493,
          494,
          500,
          501,
          507,
          508,
          514,
          515,
          521,
          522,
          532,
          533,
          534,
          535,
          546,
          754,
          755,
          762,
          763,
          766,
          767,
          768,
          772,
          773,
          774,
          778,
          779,
          780,
          784,
          785,
          786,
          792,
          793,
          860,
          861,
          862,
          876,
          884,
          893,
          894,
          895,
          896,
          911,
          915,
          938
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A port must be typed by port definitions.",
        "count": 8,
        "lines": [
          348,
          349,
          350,
          351,
          680,
          682,
          684,
          686
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A constraint must be typed by one constraint definition.",
        "count": 10,
        "lines": [
          353,
          358,
          400,
          404,
          471,
          477,
          689,
          696,
          703,
          710
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 4,
        "lines": [
          379,
          380,
          938,
          939
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An occurrence, item or part must be typed by occurrence definitions.",
        "count": 16,
        "lines": [
          383,
          448,
          539,
          541,
          557,
          570,
          583,
          596,
          725,
          729,
          732,
          736,
          741,
          745,
          750,
          757
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'shape' from Item, LugBolt",
        "count": 9,
        "lines": [
          462,
          489,
          496,
          503,
          510,
          517,
          882,
          884
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'shape' from Item, Wheel",
        "count": 63,
        "lines": [
          485,
          560,
          561,
          562,
          565,
          573,
          574,
          575,
          578,
          586,
          587,
          588,
          591,
          599,
          600,
          601,
          604,
          611,
          613,
          623,
          633,
          643,
          690,
          691,
          692,
          693,
          694,
          697,
          698,
          699,
          700,
          701,
          704,
          705,
          706,
          707,
          708,
          711,
          712,
          713,
          714,
          715,
          890,
          892,
          893,
          894,
          895,
          896,
          903,
          904,
          906,
          907,
          908,
          911,
          914,
          915
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'shape' from Chassis, Item",
        "count": 13,
        "lines": [
          544,
          545,
          555,
          859,
          864,
          865,
          866,
          872,
          874,
          875,
          876
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An interface must be typed by interface definitions.",
        "count": 14,
        "lines": [
          655,
          657,
          660,
          662,
          664,
          666,
          669,
          671,
          673,
          675,
          679,
          681,
          683,
          685
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Redefining feature must have a compatible direction",
        "count": 22,
        "lines": [
          762,
          763,
          766,
          767,
          768,
          769,
          772,
          773,
          774,
          775,
          778,
          779,
          780,
          781,
          784,
          785,
          786,
          787,
          790,
          791,
          792,
          793
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 29,
        "lines": [
          797,
          798,
          799,
          800,
          801,
          802,
          803,
          804,
          805,
          826,
          827,
          831,
          832,
          836,
          837,
          842,
          843,
          848,
          849,
          921
        ]
      }
    ]
  }
]
```

## blind_029

### Requirement

Specify a flow-based publish-subscribe realization model spanning ServerSequenceModel, ServerSequenceModelOutside, and ServerSequenceOutsideRealization_3. ServerSequenceModel defines Subscribe, Publish, and Deliver signals and PubSubSequence with singleton producer, singleton server, and consumer lifelines exchanging three messages, while ServerSequenceModelOutside binds events to message start and completion. In ServerSequenceOutsideRealization_3, define directional PublicationPort and SubscriptionPort with input and output signal flows, plus PublicationInterface and SubscriptionInterface connecting mating reversed ports to standard ports. Instantiate singleton parts producer_3, server_3, and consumer_3 using instantaneous internal flows between ports and performed behaviors. Model producerBehavior outputting Publish, consumerBehavior performing subscribe then delivery, and serverBehavior executing subscribing followed by a publishing loop whose decision transition triggers delivering whenever topics match. Finally, realization_2 maps specification events to behavioral actions and routes multi-hop message transfers across participants and interfaces.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 9,
  "usages": 167,
  "ports": 14,
  "conjugated_ports": 6,
  "connections": 2,
  "flows": 15,
  "states": 0,
  "transitions": 2,
  "actions": 6,
  "requirements": 0,
  "constraints": 0,
  "attributes": 12
}
```

### Reference model

```sysml
package ServerSequenceModel {
	private import ScalarValues::String;
	public import SignalDefinitions::*;

	package SignalDefinitions {
	    item def Subscribe {
	    	attribute topic : String;
	    	ref part subscriber;
	    }
	    
		item def Publish {
			attribute topic : String;
			ref publication;
		}
		
		item def Deliver {
			ref publication;
		}
	}

	part def PubSubSequence {
		part producer[1] {
			event occurrence publish_source_event;
		}
		
		message publish_message from producer.publish_source_event to server.publish_target_event;
		
		part server[1] {
			event occurrence subscribe_target_event;
			then event occurrence publish_target_event;
			then event occurrence deliver_source_event;
		}
		
		message subscribe_message from consumer.subscribe_source_event to server.subscribe_target_event;
		message deliver_message from server.deliver_source_event to consumer.deliver_target_event;
		
		part consumer {
			event occurrence subscribe_source_event;
			then event occurrence deliver_target_event;
		}
	}
}

package ServerSequenceModelOutside {
	public import ServerSequenceModel::*;

	part def PubSubSequenceOutside :> PubSubSequence {
		part :>> producer {
			event publish_source_event = publish_message.start;
		}
		
		part :>> server {
			event occurrence :>> subscribe_target_event = subscribe_message.done;
			then event occurrence :>> publish_target_event = publish_message.done;
			then event occurrence :>> deliver_source_event = deliver_message.start;
		}
		
		part :>> consumer {  /* Redundant with timing constraints on server and generic transfers. */
			event occurrence :>> subscribe_source_event = subscribe_message.start;
			then event occurrence :>> deliver_target_event = deliver_message.done;
		}
	}
}

package ServerSequenceOutsideRealization_3 {
	private import ScalarValues::String;
	private import ServerSequenceModelOutside::*;
	private import Configuration::*;
	
	package Configuration {
		
		port def PublicationPort {
			in ref publish : Publish;
		}
		
		port def SubscriptionPort {
			in ref subscribe : Subscribe;
			out ref deliver : Deliver;
		}
		
		interface def PublicationInterface {
			end source : ~PublicationPort;
			end target : PublicationPort;
		}
		
		interface def SubscriptionInterface {
			end source : ~SubscriptionPort;
			end target : SubscriptionPort;
		}
		
		part producer_3[1] {
			attribute someTopic : String;
			private item somePublication;
			
			port publicationPort : ~PublicationPort {
				out ref :>> publish;
			}
			
			perform action producerBehavior {
				action publish {
					out ref request : Publish[1] = new Publish(someTopic, somePublication);
				}
			}
			
			/* Internal flows are instantaneous to make arrival/leave ordering in SequenceModelOutside.sysml
			 * equivalent to ordering participant internals in ServerSequenceRealization-3.sysml. */
			flow publish_request from producerBehavior.publish.request to publicationPort.publish
				{ attribute :>> isInstant = true;}
		}
		
		interface publication_interface : PublicationInterface connect producer_3.publicationPort to server_3.publicationPort {
			flow publish_request from publication_interface.source.publish to publication_interface.target.publish;
		}
		
		part server_3[1] {
			port publicationPort : PublicationPort {
				in ref :>> publish;
			}
			port subscriptionPort : SubscriptionPort {
				in ref :>> subscribe;
				out ref :>> deliver;
			}
						
			flow subscribe_request from subscriptionPort.subscribe to serverBehavior.subscribing.request
				{ attribute :>> isInstant = true;}
			flow publish_request from publicationPort.publish to serverBehavior.publishing.request
				{ attribute :>> isInstant = true;}
			flow deliver_response from serverBehavior.delivering.response to subscriptionPort.deliver
				{ attribute :>> isInstant = true;}
			
			perform action serverBehavior {
				
				action subscribing {
					in ref request : Subscribe[1];
					out attribute topic : String[1] = request.topic;
				}
				
				then merge continuePublishing;			
				then action publishing {
					in ref request : Publish[1];
					out attribute topic[1] = request.topic;
					out ref publication[1] = request.publication;
				}
				
				then decide;
					if publishing.topic == subscribing.topic then delivering;
					else continuePublishing;
					
				then action delivering {
					in topic : String[1] = subscribing.topic;
					in publication[1] = publishing.publication;
					out ref response : Deliver = new Deliver(publication);
				}
				then continuePublishing;
				
			}
		}
		
		interface subscription_interface : SubscriptionInterface connect consumer_3.subscriptionPort to server_3.subscriptionPort {
			flow subscribe_request from subscription_interface.source.subscribe to subscription_interface.target.subscribe;
			flow deliver_response from subscription_interface.target.deliver to subscription_interface.source.deliver;
		}
		
		part consumer_3[1] {
			attribute myTopic : String;
			
			port subscriptionPort : ~SubscriptionPort {
				out ref :>> subscribe;
				in ref :>> deliver;
			}
			
			flow subscribe_request from consumerBehavior.subscribe.request to subscriptionPort.subscribe
				{ attribute :>> isInstant = true;}
			flow deliver_response from subscriptionPort.deliver to consumerBehavior.delivery.response
				{ attribute :>> isInstant = true;}

			perform action consumerBehavior {
				action subscribe {
					out ref request : Subscribe = new Subscribe(myTopic);
				}
				then action delivery {
					in ref response : Deliver;
				}
			}
		}
		
	}
	
	part realization_2 : PubSubSequence {
		part :>> producer :> producer_3 {
			event producerBehavior.publish[1] :>> publish_source_event;
		}

		part :>> server :> server_3 {
			event serverBehavior.subscribing[1] :>> subscribe_target_event;
			event serverBehavior.publishing[1] :>> publish_target_event;
			event serverBehavior.delivering[1] :>> deliver_source_event;
		}
		
		part :>> consumer :> consumer_3 {
			event consumerBehavior.subscribe[1] :>> subscribe_source_event;
			event consumerBehavior.delivery[1] :>> deliver_target_event;
		}
		
		flow :>> publish_message from producer.producerBehavior.publish.request to server.serverBehavior.publishing.request {
			event producer.publish_request[1];
			then event publication_interface.publish_request[1];
			then event server.publish_request[1];
		}
		
		flow :>> subscribe_message from consumer.consumerBehavior.subscribe.request to server.serverBehavior.subscribing.request {
			event consumer.subscribe_request[1];
			then event subscription_interface.subscribe_request[1];
			then event server.subscribe_request[1];
		}
		
		flow :>> deliver_message from server.serverBehavior.delivering.response to consumer.consumerBehavior.delivery.response {
			event server.deliver_response[1];
			then event subscription_interface.deliver_response[1];
			then event consumer.deliver_response[1];
		}
	}
}

```

### Generated round 1 (valid=False)

```sysml
package ServerSequenceModel {
    private import ScalarValues::*;

    item def Subscribe {
        attribute topic : String;
    }

    item def Publish {
        attribute topic : String;
        attribute payload : String;
    }

    item def Deliver {
        attribute topic : String;
        attribute payload : String;
    }

    part def Producer;
    part def Server;
    part def Consumer;

    interaction def PubSubSequence {
        participant producer[1] : Producer;
        participant server[1] : Server;
        participant consumer[1] : Consumer;

        message subscribeMessage of Subscribe {
            sender consumer;
            receiver server;
        }

        message publishMessage of Publish {
            sender producer;
            receiver server;
        }

        message deliverMessage of Deliver {
            sender server;
            receiver consumer;
        }

        first subscribeMessage then publishMessage then deliverMessage;
    }
}

package ServerSequenceModelOutside {
    private import ServerSequenceModel::*;

    event def MessageStart {
        ref message;
    }

    event def MessageCompletion {
        ref message;
    }

    interaction def ServerSequenceModelOutside {
        ref sequence[1] : PubSubSequence;

        occurrence subscribeMessageStart : MessageStart;
        occurrence subscribeMessageCompletion : MessageCompletion;
        occurrence publishMessageStart : MessageStart;
        occurrence publishMessageCompletion : MessageCompletion;
        occurrence deliverMessageStart : MessageStart;
        occurrence deliverMessageCompletion : MessageCompletion;

        bind subscribeMessageStart.message = sequence.subscribeMessage;
        bind subscribeMessageCompletion.message = sequence.subscribeMessage;
        bind publishMessageStart.message = sequence.publishMessage;
        bind publishMessageCompletion.message = sequence.publishMessage;
        bind deliverMessageStart.message = sequence.deliverMessage;
        bind deliverMessageCompletion.message = sequence.deliverMessage;

        first subscribeMessageStart then subscribeMessageCompletion
            then publishMessageStart then publishMessageCompletion
            then deliverMessageStart then deliverMessageCompletion;
    }
}

package ServerSequenceOutsideRealization_3 {
    private import ScalarValues::*;
    private import ServerSequenceModel::*;

    port def PublicationPort {
        out item publish : Publish;
    }

    port def SubscriptionPort {
        out item subscribe : Subscribe;
        in item deliver : Deliver;
    }

    interface def PublicationInterface {
        end producerPublicationPort : PublicationPort;
        end serverPublicationPort : ~PublicationPort;
    }

    interface def SubscriptionInterface {
        end consumerSubscriptionPort : SubscriptionPort;
        end serverSubscriptionPort : ~SubscriptionPort;
    }

    action def producerBehavior {
        out item publishOut : Publish;

        action producePublish {
            out item publish : Publish;
        }

        flow from producePublish.publish to publishOut;
    }

    action def consumerBehavior {
        out item subscribeOut : Subscribe;
        in item deliverIn : Deliver;

        action subscribeAction {
            out item subscribe : Subscribe;
        }

        action receiveDelivery {
            in item deliver : Deliver;
        }

        first subscribeAction then receiveDelivery;

        flow from subscribeAction.subscribe to subscribeOut;
        flow from deliverIn to receiveDelivery.deliver;
    }

    action def serverBehavior {
        in item subscribeIn : Subscribe;
        in item publishIn : Publish;
        out item deliverOut : Deliver;

        action subscribeInput {
            in item subscribe : Subscribe;
            out attribute topic : String :>> subscribe.topic;
        }

        action publishingLoop {
            in item publish : Publish;
            out item deliver : Deliver;

            action receivePublish {
                in item receivedPublish : Publish;
                out item checkedPublish : Publish;
            }

            decision topicsMatch;

            action deliverMatchingPublish {
                in item receivedPublish : Publish;
                out item deliver : Deliver;
            }

            first receivePublish then topicsMatch;

            flow from topicsMatch to receivePublish
                if publish.topic != subscribeInput.topic;

            flow from topicsMatch to deliverMatchingPublish
                if publish.topic == subscribeInput.topic;

            flow from deliverMatchingPublish to receivePublish;

            flow from publish to receivePublish.receivedPublish;
            flow from receivePublish.receivedPublish to receivePublish.checkedPublish;
            flow from receivePublish.checkedPublish
                to deliverMatchingPublish.receivedPublish;
            flow from deliverMatchingPublish.deliver to deliver;
        }

        first subscribeInput then publishingLoop;

        flow from subscribeIn to subscribeInput.subscribe;
        flow from publishIn to publishingLoop.publish;
        flow from publishingLoop.deliver to deliverOut;
    }

    part def ServerSequenceOutsideRealization_3 {
        part producer_3[1] {
            port publicationPort : PublicationPort;

            perform producerBehaviorUsage : producerBehavior;

            flow from producerBehaviorUsage.publishOut to publicationPort.publish;
        }

        part consumer_3[1] {
            port subscriptionPort : SubscriptionPort;

            perform consumerBehaviorUsage : consumerBehavior;

            flow from consumerBehaviorUsage.subscribeOut to subscriptionPort.subscribe;
            flow from subscriptionPort.deliver to consumerBehaviorUsage.deliverIn;
        }

        part server_3[1] {
            port publicationPort : ~PublicationPort;
            port subscriptionPort : ~SubscriptionPort;

            perform serverBehaviorUsage : serverBehavior;

            flow from publicationPort.publish to serverBehaviorUsage.publishIn;
            flow from subscriptionPort.subscribe to serverBehaviorUsage.subscribeIn;
            flow from serverBehaviorUsage.deliverOut to subscriptionPort.deliver;
        }

        interface publicationInterface : PublicationInterface;
        interface subscriptionInterface : SubscriptionInterface;

        connect producer_3.publicationPort to server_3.publicationPort
            via publicationInterface;

        connect consumer_3.subscriptionPort to server_3.subscriptionPort
            via subscriptionInterface;
    }

    part serverSequenceOutsideRealization_3[1]
        : ServerSequenceOutsideRealization_3;
}

package ServerSequenceOutsideRealization_2 {
    private import ServerSequenceModel::*;
    private import ServerSequenceModelOutside::*;
    private import ServerSequenceOutsideRealization_3::*;

    part def ServerSequenceOutsideRealization_2 {
        part realization_3[1] : ServerSequenceOutsideRealization_3;

        interaction specificationEvents[1] : ServerSequenceModelOutside;

        allocate specificationEvents.sequence.producer to realization_3.producer_3;
        allocate specificationEvents.sequence.server to realization_3.server_3;
        allocate specificationEvents.sequence.consumer to realization_3.consumer_3;

        allocate specificationEvents.subscribeMessageStart
            to realization_3.consumer_3.consumerBehaviorUsage.subscribeAction;

        allocate specificationEvents.subscribeMessageCompletion
            to realization_3.server_3.serverBehaviorUsage.subscribeInput;

        allocate specificationEvents.publishMessageStart
            to realization_3.producer_3.producerBehaviorUsage.producePublish;

        allocate specificationEvents.publishMessageCompletion
            to realization_3.server_3.serverBehaviorUsage.publishingLoop.receivePublish;

        allocate specificationEvents.deliverMessageStart
            to realization_3.server_3.serverBehaviorUsage.publishingLoop.deliverMatchingPublish;

        allocate specificationEvents.deliverMessageCompletion
            to realization_3.consumer_3.consumerBehaviorUsage.receiveDelivery;

        flow subscribeGeneration of Subscribe
            from realization_3.consumer_3.consumerBehaviorUsage.subscribeOut
            to realization_3.consumer_3.subscriptionPort.subscribe;

        flow subscribeInterfaceTransfer of Subscribe
            from realization_3.consumer_3.subscriptionPort.subscribe
            to realization_3.server_3.subscriptionPort.subscribe
            via realization_3.subscriptionInterface;

        flow subscribeConsumption of Subscribe
            from realization_3.server_3.subscriptionPort.subscribe
            to realization_3.server_3.serverBehaviorUsage.subscribeIn;

        flow publishGeneration of Publish
            from realization_3.producer_3.producerBehaviorUsage.publishOut
            to realization_3.producer_3.publicationPort.publish;

        flow publishInterfaceTransfer of Publish
            from realization_3.producer_3.publicationPort.publish
            to realization_3.server_3.publicationPort.publish
            via realization_3.publicationInterface;

        flow publishConsumption of Publish
            from realization_3.server_3.publicationPort.publish
            to realization_3.server_3.serverBehaviorUsage.publishIn;

        flow deliverGeneration of Deliver
            from realization_3.server_3.serverBehaviorUsage.deliverOut
            to realization_3.server_3.subscriptionPort.deliver;

        flow deliverInterfaceTransfer of Deliver
            from realization_3.server_3.subscriptionPort.deliver
            to realization_3.consumer_3.subscriptionPort.deliver
            via realization_3.subscriptionInterface;

        flow deliverConsumption of Deliver
            from realization_3.consumer_3.subscriptionPort.deliver
            to realization_3.consumer_3.consumerBehaviorUsage.deliverIn;
    }

    part realization_2[1] : ServerSequenceOutsideRealization_2;
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'def'",
    "count": 4,
    "lines": [
      22,
      49,
      53,
      57
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'producer'",
    "count": 2,
    "lines": [
      23,
      33
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'server'",
    "count": 4,
    "lines": [
      24,
      29,
      34,
      38
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'consumer'",
    "count": 3,
    "lines": [
      25,
      28,
      39
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'then'",
    "count": 5,
    "lines": [
      42,
      75,
      76
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'deliverMessage'",
    "count": 1,
    "lines": [
      42
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "required (...)+ loop did not match anything at input '.'",
    "count": 6,
    "lines": [
      67,
      68,
      69,
      70,
      71,
      72
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'publishMessageStart'",
    "count": 1,
    "lines": [
      75
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'publishMessageCompletion'",
    "count": 1,
    "lines": [
      75
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'deliverMessageStart'",
    "count": 1,
    "lines": [
      76
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'deliverMessageCompletion'",
    "count": 1,
    "lines": [
      76
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'action'",
    "count": 1,
    "lines": [
      141
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'decision'",
    "count": 1,
    "lines": [
      150
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'topicsMatch'",
    "count": 1,
    "lines": [
      150
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'if'",
    "count": 2,
    "lines": [
      159,
      162
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '.'",
    "count": 4,
    "lines": [
      160,
      163
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '!='",
    "count": 1,
    "lines": [
      160
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '=='",
    "count": 1,
    "lines": [
      163
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at '}'",
    "count": 1,
    "lines": [
      179
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'subscribe'.",
    "count": 2,
    "lines": [
      138,
      176
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'topic'.",
    "count": 1,
    "lines": [
      138
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'receivePublish'.",
    "count": 6,
    "lines": [
      157,
      165,
      167,
      168,
      169
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'receivedPublish'.",
    "count": 2,
    "lines": [
      167,
      168
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'checkedPublish'.",
    "count": 2,
    "lines": [
      168,
      169
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'deliver'.",
    "count": 2,
    "lines": [
      171,
      178
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'subscribeInput'.",
    "count": 2,
    "lines": [
      174,
      176
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'publishingLoop'.",
    "count": 3,
    "lines": [
      174,
      177,
      178
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'subscribeIn'.",
    "count": 1,
    "lines": [
      176
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'publishIn'.",
    "count": 1,
    "lines": [
      177
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'publish'.",
    "count": 1,
    "lines": [
      177
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'deliverOut'.",
    "count": 1,
    "lines": [
      178
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 21,
    "lines": [
      23,
      24,
      25,
      37,
      42,
      62,
      63,
      64,
      65,
      75,
      76,
      160,
      163
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must have at least two related elements",
    "count": 16,
    "lines": [
      42,
      75,
      76,
      110,
      127,
      128,
      159,
      162,
      165,
      167,
      171,
      176,
      177,
      178
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 10,
    "lines": [
      58,
      67,
      68,
      69,
      70,
      71,
      72,
      74,
      75
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'deliverMessage' from PubSubSequence, PubSubSequence",
    "count": 1,
    "lines": [
      58
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'participant' from PubSubSequence, PubSubSequence, PubSubSequence",
    "count": 1,
    "lines": [
      58
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An occurrence, item or part must be typed by occurrence definitions.",
    "count": 6,
    "lines": [
      60,
      61,
      62,
      63,
      64,
      65
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot have only one chaining feature",
    "count": 6,
    "lines": [
      67,
      68,
      69,
      70,
      71,
      72
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot identify flow end (use dot notation)",
    "count": 12,
    "lines": [
      110,
      127,
      128,
      159,
      162,
      165,
      167,
      171,
      176,
      177,
      178
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 115,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 115,
    "errors_after_import": 115,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'def'",
        "count": 4,
        "lines": [
          22,
          49,
          53,
          57
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'producer'",
        "count": 2,
        "lines": [
          23,
          33
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'server'",
        "count": 4,
        "lines": [
          24,
          29,
          34,
          38
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'consumer'",
        "count": 3,
        "lines": [
          25,
          28,
          39
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'then'",
        "count": 5,
        "lines": [
          42,
          75,
          76
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'deliverMessage'",
        "count": 1,
        "lines": [
          42
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "required (...)+ loop did not match anything at input '.'",
        "count": 6,
        "lines": [
          67,
          68,
          69,
          70,
          71,
          72
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'publishMessageStart'",
        "count": 1,
        "lines": [
          75
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'publishMessageCompletion'",
        "count": 1,
        "lines": [
          75
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'deliverMessageStart'",
        "count": 1,
        "lines": [
          76
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'deliverMessageCompletion'",
        "count": 1,
        "lines": [
          76
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'action'",
        "count": 1,
        "lines": [
          141
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'decision'",
        "count": 1,
        "lines": [
          150
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'topicsMatch'",
        "count": 1,
        "lines": [
          150
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'if'",
        "count": 2,
        "lines": [
          159,
          162
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '.'",
        "count": 4,
        "lines": [
          160,
          163
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '!='",
        "count": 1,
        "lines": [
          160
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '=='",
        "count": 1,
        "lines": [
          163
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at '}'",
        "count": 1,
        "lines": [
          179
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'subscribe'.",
        "count": 2,
        "lines": [
          138,
          176
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'topic'.",
        "count": 1,
        "lines": [
          138
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'receivePublish'.",
        "count": 6,
        "lines": [
          157,
          165,
          167,
          168,
          169
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'receivedPublish'.",
        "count": 2,
        "lines": [
          167,
          168
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'checkedPublish'.",
        "count": 2,
        "lines": [
          168,
          169
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'deliver'.",
        "count": 2,
        "lines": [
          171,
          178
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'subscribeInput'.",
        "count": 2,
        "lines": [
          174,
          176
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'publishingLoop'.",
        "count": 3,
        "lines": [
          174,
          177,
          178
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'subscribeIn'.",
        "count": 1,
        "lines": [
          176
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'publishIn'.",
        "count": 1,
        "lines": [
          177
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'publish'.",
        "count": 1,
        "lines": [
          177
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'deliverOut'.",
        "count": 1,
        "lines": [
          178
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 21,
        "lines": [
          23,
          24,
          25,
          37,
          42,
          62,
          63,
          64,
          65,
          75,
          76,
          160,
          163
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must have at least two related elements",
        "count": 16,
        "lines": [
          42,
          75,
          76,
          110,
          127,
          128,
          159,
          162,
          165,
          167,
          171,
          176,
          177,
          178
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 10,
        "lines": [
          58,
          67,
          68,
          69,
          70,
          71,
          72,
          74,
          75
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'deliverMessage' from PubSubSequence, PubSubSequence",
        "count": 1,
        "lines": [
          58
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'participant' from PubSubSequence, PubSubSequence, PubSubSequence",
        "count": 1,
        "lines": [
          58
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An occurrence, item or part must be typed by occurrence definitions.",
        "count": 6,
        "lines": [
          60,
          61,
          62,
          63,
          64,
          65
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cannot have only one chaining feature",
        "count": 6,
        "lines": [
          67,
          68,
          69,
          70,
          71,
          72
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cannot identify flow end (use dot notation)",
        "count": 12,
        "lines": [
          110,
          127,
          128,
          159,
          162,
          165,
          167,
          171,
          176,
          177,
          178
        ]
      }
    ]
  }
]
```

## blind_030

### Requirement

The CommentTest specification defines a structured system documentation and annotation taxonomy organized within a top-level model namespace. At the namespace level, it establishes locale-tagged US English documentation describing the overall model, alongside a named annotation cmt and a nested meta-annotation cmt_cmt attached specifically to cmt. It further binds an external descriptive annotation directly to component type C prior to its declaration.

The architecture declares two primary component types, C and A. Component C encapsulates internal documentation explaining its role, a general internal engineering note, and a US English annotation referencing the enclosing CommentTest model, whereas component A serves as a minimal placeholder entity without internal properties or nested annotations. Together, these elements verify localization metadata, cross-referenced annotations, and hierarchical documentation attachment across system elements.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 2,
  "usages": 0,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
  /* AAA */
  //a lexical comment ("note") is not a part of model
package CommentTest {
	// inside package
	/*
*AAA
 * BBB*/	
 /*
    *
    *
    * AAA  ***   
    *BBB
    								*/

   /*
 *       AAAA
 *       BBBB           */	
 /* AAAA
 
 
  * BBBB
 *
 * CCCC
 */
 locale "en_US" /*
 * AAAA
 * BBBB
 *    CCC DDD    
 */
	
	/* comment inside a package */
	doc locale "en_US" /* Documentation about Package */
	comment cmt /* Named Comment */	
	comment cmt_cmt about cmt /* Comment about Comment */
	
	comment about C /* Documention Comment about Part Def */
	part def C {
		doc /* Documentation in Part Def */
		comment /* Comment in Part Def */
		comment about CommentTest locale "en_US" /* Comment about Package */
	}
	/* abc */
	part def A;
}
```

### Generated round 1 (valid=False)

```sysml
package CommentTest {
    // Locale-tagged US English documentation describing the overall model.
    doc (locale = "en_US") /* The CommentTest model verifies localization metadata, cross-referenced annotations, and hierarchical documentation attachment across system elements. */

    // Named annotation at the namespace level.
    comment cmt /* Named annotation cmt attached at the CommentTest model level. */

    // Nested meta-annotation attached specifically to the annotation cmt.
    comment cmt_cmt about cmt /* Meta-annotation cmt_cmt annotating the annotation cmt. */

    /* External descriptive annotation bound directly to the component type C. */
    part def C {
        doc /* Internal documentation explaining the role of component C within the CommentTest model. */

        // General internal engineering note.

        comment (locale = "en_US") /* US English annotation referencing the enclosing CommentTest model. */
    }

    part def A;
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input '(' expecting RULE_REGULAR_COMMENT",
    "count": 2,
    "lines": [
      3,
      17
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '=' expecting RULE_STRING_VALUE",
    "count": 2,
    "lines": [
      3,
      17
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 4,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 4,
    "errors_after_import": 4,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input '(' expecting RULE_REGULAR_COMMENT",
        "count": 2,
        "lines": [
          3,
          17
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '=' expecting RULE_STRING_VALUE",
        "count": 2,
        "lines": [
          3,
          17
        ]
      }
    ]
  }
]
```
