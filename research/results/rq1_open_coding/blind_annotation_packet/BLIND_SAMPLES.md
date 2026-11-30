# Anonymous independent annotation cases

Do not inspect any Coder 1 files, source-audit labels, private key or taxonomy summary.
Requirement text, generated code and neutral compiler evidence follow. No reference label is supplied.

## blind_001

### Requirement

Specify a cause-and-effect modeling example demonstrating multi-causation and single-causation connections across structural and behavioral elements. Define four component types—two causal entities and two affected entities—and a four-way multi-causation connection linking two cause ends to two effect ends. Instantiate one part of each type and bind them through both typed and untyped multi-causation connections. Additionally, declare an occurrence, an item, a part, and an operational action, and connect them using both an inline multi-causation connection and named cause-and-effect role references where the occurrence and item act as causes and the part and action serve as effects. Finally, establish two direct pairwise causation links: one from the occurrence to the part, and another from the item to the action annotated with causation metadata specifying necessity as true and probability as 0.1.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 5,
  "usages": 64,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 20,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 1,
  "requirements": 0,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
package CauseAndEffectExample {
	private import CauseAndEffect::*;
	
	part def Causer1;
	part def Causer2;
	part def Effected1;
	part def Effected2;
	
	#multicausation connection def MultiCauseEffect {
		end #cause cause1 : Causer1;
		end #cause cause2 : Causer2;
		end #effect effect1 : Effected1;
		end #effect effect2 : Effected2;
	}
	
	part causer1 : Causer1;
	part causer2 : Causer2;
	part effected1 : Effected1;
	part effected2 : Effected2;
	
	#multicausation connection : MultiCauseEffect connect
		( cause1 ::> causer1, cause2 ::> causer2,
		  effect1 ::> effected1, effect2 ::> effected2 );
		  
	#multicausation connect
		( cause1 ::> causer1, cause2 ::> causer2,
		  effect1 ::> effected1, effect2 ::> effected2 );

    occurrence a;
    item b;
    part c;
    action d;
    
	#multicausation connection {
		end #cause ::> a;
		end #cause ::> b;
		end #effect ::> c;
		end #effect ::> d;
	}
	
	#cause causeA ::> a;
	#cause causeB ::> b;
	#effect effectC ::> c;
	#effect effectD ::> d;
	
	#multicausation connect ( causeA, causeB, effectC, effectD );
	
	#causation connect a to c;
	#causation connect b to d {
		@CausationMetadata {
			isNecessary = true;
			probability = 0.1;
		}
	}
}
```

### Generated round 1 (valid=False)

```sysml
package CauseEffectExample {
    import ScalarValues::*;

    part def CausalEntityA {}
    part def CausalEntityB {}
    part def AffectedEntityA {}
    part def AffectedEntityB {}

    connection def MultiCausationConnection {
        end cause1;
        end cause2;
        end effect1;
        end effect2;
    }

    metadata def CausationMetadata {
        attribute necessity : Boolean;
        attribute probability : Real;
    }

    connection def CausationLink {
        end cause;
        end effect;
    }

    action def OperationalAction {}

    part causeA : CausalEntityA;
    part causeB : CausalEntityB;
    part affectedA : AffectedEntityA;
    part affectedB : AffectedEntityB;

    connection typedMultiCausation : MultiCausationConnection {
        end cause1 :> causeA;
        end cause2 :> causeB;
        end effect1 :> affectedA;
        end effect2 :> affectedB;
    }

    connection untypedMultiCausation {
        connect causeA to affectedB;
        connect causeB to affectedA;
    }

    occurrence eventOccurrence;
    item itemCause;
    part affectedPart;
    action operationalAction : OperationalAction;

    connection inlineMultiCausation {
        connect eventOccurrence to affectedPart;
        connect itemCause to operationalAction;
    }

    connection namedRoleCausation : MultiCausationConnection {
        end cause1 :> eventOccurrence;
        end cause2 :> itemCause;
        end effect1 :> affectedPart;
        end effect2 :> operationalAction;
    }

    connection causationOccurrenceToPart : CausationLink {
        connect eventOccurrence to affectedPart;
    }

    connection causationItemToAction : CausationLink {
        connect itemCause to operationalAction;
        metadata causationInfo : CausationMetadata {
            necessity = true;
            probability = 0.1;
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
    "count": 1,
    "lines": [
      2
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      73
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Boolean'.",
    "count": 1,
    "lines": [
      17
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Real'.",
    "count": 1,
    "lines": [
      18
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 2,
    "lines": [
      17,
      18
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must have at least two related elements",
    "count": 6,
    "lines": [
      33,
      40,
      50,
      55,
      62,
      66
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 2,
    "lines": [
      69,
      70
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 15,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 15,
    "errors_after_import": 15,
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
        "count": 1,
        "lines": [
          2
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          73
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Boolean'.",
        "count": 1,
        "lines": [
          17
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Real'.",
        "count": 1,
        "lines": [
          18
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 2,
        "lines": [
          17,
          18
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must have at least two related elements",
        "count": 6,
        "lines": [
          33,
          40,
          50,
          55,
          62,
          66
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 2,
        "lines": [
          69,
          70
        ]
      }
    ]
  }
]
```

## blind_002

### Requirement

Specify a drivetrain interface and issue-tracking model named IssueMetadataExample that captures a port compatibility discrepancy between an engine and a transmission. Define two port types, DrivePwrPort and ClutchPort, along with an interface type named EngineToTransmissionInterface whose two ends are typed as p1 of DrivePwrPort and p2 of ClutchPort. Model an engine component exposing a drivePwrPort of type DrivePwrPort, and a transmission component exposing a clutchPort typed as a mating reversed DrivePwrPort. Connect engine.drivePwrPort to transmission.clutchPort using an interface connector named engineToTransmissionInterface typed by EngineToTransmissionInterface. Attach an Issue metadata annotation named InterfaceCompatibilityIssue to engineToTransmissionInterface, recording descriptive text that highlights the compatibility mismatch caused by connecting a mating reversed DrivePwrPort where EngineToTransmissionInterface specifies a ClutchPort end.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 3,
  "usages": 11,
  "ports": 8,
  "conjugated_ports": 2,
  "connections": 1,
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
package IssueMetadataExample {
	private import ModelingMetadata::Issue;
	
    //Example: the following identifies an issue with the interface
    
    metadata InterfaceCompatibilityIssue : Issue about engineToTransmissionInterface {
    	text = "This issue is about the interface compatability between the engine and transmission." +
               "The interface def includes an end defined by a ClutchPort." +
               "However, the interface usage connects the transmission port that is defined by ~DrivePwrPort." +
               "This should have surfaced a compatibility issue, since the interface is not really compatible with its definition";
    }
    
    interface def EngineToTransmissionInterface{
        end p1:DrivePwrPort;
        end p2:ClutchPort;
    }
    port def DrivePwrPort;
    port def ClutchPort;
    
    part engine{
        port drivePwrPort:DrivePwrPort;
    }
    part transmission{
        port clutchPort:~DrivePwrPort;
    }

    interface engineToTransmissionInterface:EngineToTransmissionInterface
        connect engine.drivePwrPort to transmission.clutchPort;       

}
```

### Generated round 1 (valid=False)

```sysml
package IssueMetadataExample {

    metadata def Issue {
        doc /* Generic issue annotation for tracking model discrepancies. */
    }

    metadata def InterfaceCompatibilityIssue :> Issue {
        doc /* Port compatibility mismatch: the interface connector engineToTransmissionInterface, typed by EngineToTransmissionInterface, connects engine.drivePwrPort : DrivePwrPort to transmission.clutchPort, which is typed as a mating reversed DrivePwrPort (~DrivePwrPort), while the p2 end of EngineToTransmissionInterface specifies a ClutchPort. The connected port transmission.clutchPort therefore does not conform to the ClutchPort end required by EngineToTransmissionInterface. */
    }

    port def DrivePwrPort;

    port def ClutchPort;

    interface def EngineToTransmissionInterface {
        end p1 : DrivePwrPort;
        end p2 : ClutchPort;
    }

    part def Engine {
        port drivePwrPort : DrivePwrPort;
    }

    part def Transmission {
        port clutchPort : ~DrivePwrPort;
    }

    part def Drivetrain {
        part engine : Engine;
        part transmission : Transmission;

        @ InterfaceCompatibilityIssue
        interface engineToTransmissionInterface : EngineToTransmissionInterface
            connect engine.drivePwrPort to transmission.clutchPort;
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'interface'",
    "count": 1,
    "lines": [
      33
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
        "message": "no viable alternative at input 'interface'",
        "count": 1,
        "lines": [
          33
        ]
      }
    ]
  }
]
```

## blind_003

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
package LawnmowerSpecification {

	doc /* Specification of a lawnmower assembly, its iron engine subcomponents,
	     * physical attributes, directional force ports, structural connections
	     * and the three-step cutgrass operation.
	     * Units: mass = SI::kg, length = SI::cm, temperature = SI::degC.
	     */

	import ScalarValues::*;
	import ISQ::*;
	import SI::*;
	import NumericalFunctions::*;
	import Time::*;

	// ==========================================================
	// 1. VALUE / ENUMERATION DEFINITIONS
	// ==========================================================

	enum def MaterialKind {
		enum iron;
		enum steel;
		enum aluminum;
		enum rubber;
	}

	enum def ColorKind {
		enum blue;
	}

	enum def TreadKind {
		enum standard;
	}

	// ==========================================================
	// 2. ITEMS, PORTS, INTERFACES, CONNECTIONS
	// ==========================================================

	item def Force {
		attribute magnitude : ISQ::ForceValue;
	}

	item def StartCommand;
	item def StopCommand;
	item def EngineStartedSignal;
	item def EngineStoppedSignal;

	port def ForcePort {
		doc /* Directional force port. Used plain it is an output (out item);
		     * used conjugated (~ForcePort) it is the mating input. */
		out item force : Force;
	}

	interface def ForceLink {
		end port source : ForcePort;
		end port target : ~ForcePort;
		flow forceTransfer from source.force to target.force;
	}

	connection def StructuralJoint {
		end part joinedA : PhysicalComponent;
		end part joinedB : PhysicalComponent;
	}

	connection def WheelMounting {
		doc /* A pin mounts one wheel to the deck. */
		end part mountedWheel : Wheel;
		end part mountingPin : Pin;
		end part mountingDeck : Deck;
	}

	// ==========================================================
	// 3. CALCULATIONS AND CONSTRAINT DEFINITIONS
	// ==========================================================

	calc def SumMasses {
		in masses : ISQ::MassValue[1..*];
		return total : ISQ::MassValue = sum(masses);
	}

	constraint def MassRollupConstraint {
		in attribute mEngine : ISQ::MassValue;
		in attribute mBlade : ISQ::MassValue;
		in attribute mDeck : ISQ::MassValue;
		in attribute mHandle : ISQ::MassValue;
		in attribute mWheels : ISQ::MassValue;
		in attribute mTotal : ISQ::MassValue;
		mTotal == mEngine + mBlade + mDeck + mHandle + mWheels
	}

	constraint def PositiveMassConstraint {
		in attribute m : ISQ::MassValue;
		m > 0 [SI::kg]
	}

	// ==========================================================
	// 4. STRUCTURE
	// ==========================================================

	part def PhysicalComponent {
		attribute mass : ISQ::MassValue;
		attribute material : MaterialKind;
		assert constraint positiveMass : PositiveMassConstraint {
			:>> m = mass;
		}
	}

	part def ForceComponent :> PhysicalComponent {
		port forceIn : ~ForcePort;
		port forceOut : ForcePort;
	}

	// ---------- Engine internals ----------

	part def Piston :> ForceComponent {
		attribute diameter : ISQ::LengthValue = 1 [SI::cm];
		attribute :>> mass = 3 [SI::kg];
	}

	part def Bolt :> PhysicalComponent {
		attribute length : ISQ::LengthValue = 2 [SI::cm];
	}

	part def SteelBolt :> Bolt {
		attribute :>> mass = 2.5 [SI::kg];
		attribute :>> material = MaterialKind::steel;
	}

	part def AluminumBolt :> Bolt {
		attribute :>> mass = 2.0 [SI::kg];
		attribute :>> material = MaterialKind::aluminum;
	}

	part def ConnectingRod :> ForceComponent {
		variation part bolt : Bolt[1] {
			variant part steelBolt : SteelBolt;
			variant part aluminumBolt : AluminumBolt;
		}
	}

	part def Crankshaft :> ForceComponent {
		attribute :>> mass = 5 [SI::kg];
	}

	part def CrankshaftBearing :> ForceComponent {
		attribute :>> mass = 2 [SI::kg];
	}

	part def EngineBlock :> ForceComponent {
		attribute :>> mass = 6 [SI::kg];
	}

	part def Engine :> PhysicalComponent {
		attribute :>> mass = 190 [SI::kg];
		attribute :>> material = MaterialKind::iron;
		attribute minOperatingTemperature : ISQ::CelsiusTemperatureValue = 0 [SI::degC];

		part piston : Piston[1];
		part connectingRod : ConnectingRod[1];
		part crankshaft : Crankshaft[1];
		part crankshaftBearing : CrankshaftBearing[1];
		part engineBlock : EngineBlock[1];

		attribute internalMass : ISQ::MassValue =
			SumMasses((piston.mass, connectingRod.mass, crankshaft.mass,
			           crankshaftBearing.mass, engineBlock.mass));

		assert constraint internalsFitEngine { internalMass <= mass }

		// Five directional connectors forming the closed force loop
		interface pistonToRod : ForceLink
			connect source ::> piston.forceOut to target ::> connectingRod.forceIn;
		interface rodToCrankshaft : ForceLink
			connect source ::> connectingRod.forceOut to target ::> crankshaft.forceIn;
		interface crankshaftToBearing : ForceLink
			connect source ::> crankshaft.forceOut to target ::> crankshaftBearing.forceIn;
		interface bearingToBlock : ForceLink
			connect source ::> crankshaftBearing.forceOut to target ::> engineBlock.forceIn;
		interface blockToPiston : ForceLink
			connect source ::> engineBlock.forceOut to target ::> piston.forceIn;

		flow pistonForce from piston.forceOut.force to connectingRod.forceIn.force;
		flow rodForce from connectingRod.forceOut.force to crankshaft.forceIn.force;
		flow crankshaftForce from crankshaft.forceOut.force to crankshaftBearing.forceIn.force;
		flow bearingForce from crankshaftBearing.forceOut.force to engineBlock.forceIn.force;
		flow blockForce from engineBlock.forceOut.force to piston.forceIn.force;
	}

	// ---------- Mower structure ----------

	part def Blade :> PhysicalComponent {
		attribute diameter : ISQ::LengthValue = 24 [SI::cm];
		attribute :>> mass = 5 [SI::kg];
	}

	part def Deck :> PhysicalComponent {
		attribute color : ColorKind = ColorKind::blue;
		attribute :>> mass = 50 [SI::kg];
	}

	part def Handle :> PhysicalComponent;

	part def Rim :> PhysicalComponent {
		attribute diameter : ISQ::LengthValue = 5 [SI::cm];
		attribute width : ISQ::LengthValue = 2 [SI::cm];
		attribute :>> mass = 4 [SI::kg];
	}

	part def Tire :> PhysicalComponent {
		attribute tread : TreadKind = TreadKind::standard;
		attribute :>> mass = 5 [SI::kg];
		attribute :>> material = MaterialKind::rubber;
	}

	part def Wheel :> PhysicalComponent {
		part rim : Rim[1];
		part tire : Tire[1];
		attribute :>> mass = SumMasses((rim.mass, tire.mass));
		connection rimToTire : StructuralJoint connect rim to tire;
	}

	part def Pin :> PhysicalComponent;

	part def Lawnmower {
		part engine : Engine[1];
		part blade : Blade[1];
		part deck : Deck[1];
		part handle : Handle[1];
		part wheel : Wheel[4];
		part pin : Pin[4];

		attribute wheelCount : Integer = 4;
		attribute pinCount : Integer = 4;
		attribute allWheelsMass : ISQ::MassValue = SumMasses(wheel.mass);
		attribute totalMass : ISQ::MassValue =
			engine.mass + blade.mass + deck.mass + handle.mass + allWheelsMass;

		// Structural connections
		connection engineToDeck : StructuralJoint connect engine to deck;
		connection engineToBlade : StructuralJoint connect engine to blade;
		connection deckToHandle : StructuralJoint connect deck to handle;

		connection wheelMount1 : WheelMounting connect (wheel[1], pin[1], deck);
		connection wheelMount2 : WheelMounting connect (wheel[2], pin[2], deck);
		connection wheelMount3 : WheelMounting connect (wheel[3], pin[3], deck);
		connection wheelMount4 : WheelMounting connect (wheel[4], pin[4], deck);

		assert constraint massRollup : MassRollupConstraint {
			:>> mEngine = engine.mass;
			:>> mBlade = blade.mass;
			:>> mDeck = deck.mass;
			:>> mHandle = handle.mass;
			:>> mWheels = allWheelsMass;
			:>> mTotal = totalMass;
		}

		assert constraint fourWheelsFourPins { wheelCount == 4 and pinCount == wheelCount }

		perform action cutGrass : CutGrass;
		exhibit state operatingStates : MowerOperatingStates;
	}

	// ==========================================================
	// 5. BEHAVIOR
	// ==========================================================

	action def StartEngine {
		out item started : EngineStartedSignal;
	}

	action def PushMower {
		attribute pushDuration : ISQ::DurationValue;
	}

	action def ShutoffMower {
		out item stopped : EngineStoppedSignal;
	}

	action def CutGrass {
		doc /* Three-step grass cutting sequence. */
		attribute stepCount : Integer = 3;

		action startEngine : StartEngine;
		action pushMower : PushMower;
		action shutoffMower : ShutoffMower;

		first start; then startEngine;
		first startEngine; then pushMower;
		first pushMower; then shutoffMower;
		first shutoffMower; then done;
	}

	state def MowerOperatingStates {
		attribute ambientTemperature : ISQ::CelsiusTemperatureValue;
		attribute minimumAmbientTemperature : ISQ::CelsiusTemperatureValue = 0 [SI::degC];
		attribute bladeEngaged : Boolean = false;

		entry action initializeMower;
		exit action secureMower;

		action releaseHandle;

		state off {
			entry action confirmEngineOff;
		}

		state starting {
			do action startEngine : StartEngine;
		}

		state running {
			entry action engageBlade;
			do action pushMower : PushMower;
			exit action disengageBlade;
		}

		state stopping {
			do action shutoffMower : ShutoffMower;
		}

		transition initial_to_off
			first start
			then off;

		transition off_to_starting
			first off
			accept startCmd : StartCommand
			if ambientTemperature >= minimumAmbientTemperature
			then starting;

		transition starting_to_running
			first starting
			accept EngineStartedSignal
			then running;

		transition running_to_stopping
			first running
			accept stopCmd : StopCommand
			do releaseHandle
			then stopping;

		transition stopping_to_off
			first stopping
			accept EngineStoppedSignal
			then off;
	}

	// ==========================================================
	// 6. REQUIREMENT DEFINITIONS
	// ==========================================================

	requirement def EngineRequirement {
		subject engine : Engine;
		attribute requiredMass : ISQ::MassValue = 190 [SI::kg];
		attribute requiredMinTemperature : ISQ::CelsiusTemperatureValue = 0 [SI::degC];
		require constraint engineMass { engine.mass == requiredMass }
		require constraint engineMaterial { engine.material == MaterialKind::iron }
		require constraint engineMinTemp { engine.minOperatingTemperature == requiredMinTemperature }
	}

	requirement def EngineComponentsRequirement {
		subject engine : Engine;
		require constraint pistonDiameter { engine.piston.diameter == 1 [SI::cm] }
		require constraint pistonMass { engine.piston.mass == 3 [SI::kg] }
		require constraint crankshaftMass { engine.crankshaft.mass == 5 [SI::kg] }
		require constraint bearingMass { engine.crankshaftBearing.mass == 2 [SI::kg] }
		require constraint blockMass { engine.engineBlock.mass == 6 [SI::kg] }
	}

	requirement def ConnectingRodBoltRequirement {
		subject rod : ConnectingRod;
		attribute requiredBoltLength : ISQ::LengthValue = 2 [SI::cm];
		attribute maxBoltMass : ISQ::MassValue = 2.5 [SI::kg];
		assume constraint boltLengthAssumed { rod.bolt.length == requiredBoltLength }
		require constraint boltMassLimit { rod.bolt.mass <= maxBoltMass }
		require constraint steelVariant {
			rod.bolt.steelBolt.length == requiredBoltLength and
			rod.bolt.steelBolt.mass == 2.5 [SI::kg] and
			rod.bolt.steelBolt.material == MaterialKind::steel
		}
		require constraint aluminumVariant {
			rod.bolt.aluminumBolt.length == requiredBoltLength and
			rod.bolt.aluminumBolt.mass == 2.0 [SI::kg] and
			rod.bolt.aluminumBolt.material == MaterialKind::aluminum
		}
	}

	requirement def BladeRequirement {
		subject blade : Blade;
		require constraint bladeDiameter { blade.diameter == 24 [SI::cm] }
		require constraint bladeMass { blade.mass == 5 [SI::kg] }
	}

	requirement def DeckRequirement {
		subject deck : Deck;
		require constraint deckColor { deck.color == ColorKind::blue }
		require constraint deckMass { deck.mass == 50 [SI::kg] }
	}

	requirement def WheelRequirement {
		subject wheel : Wheel;
		require constraint rimDiameter { wheel.rim.diameter == 5 [SI::cm] }
		require constraint rimWidth { wheel.rim.width == 2 [SI::cm] }
		require constraint rimMass { wheel.rim.mass == 4 [SI::kg] }
		require constraint tireTread { wheel.tire.tread == TreadKind::standard }
		require constraint tireMass { wheel.tire.mass == 5 [SI::kg] }
	}

	requirement def WheelCountRequirement {
		subject mower : Lawnmower;
		require constraint fourWheels { mower.wheelCount == 4 }
		require constraint fourPins { mower.pinCount == 4 }
	}

	requirement def OperatingTemperatureRequirement {
		subject mower : Lawnmower;
		attribute ambientTemperature : ISQ::CelsiusTemperatureValue;
		assume constraint aboveMinimum {
			ambientTemperature >= mower.engine.minOperatingTemperature
		}
		require constraint startableAtZero {
			mower.engine.minOperatingTemperature <= 0 [SI::degC]
		}
	}

	requirement def CutGrassSequenceRequirement {
		subject operation : CutGrass;
		require constraint threeSteps { operation.stepCount == 3 }
	}

	// ==========================================================
	// 7. SYSTEM INSTANCE, REQUIREMENT USAGES AND TRACES
	// ==========================================================

	part mower : Lawnmower;

	requirement <'R1'> engineReq : EngineRequirement {
		subject :>> engine = mower.engine;
	}
	requirement <'R2'> engineComponentsReq : EngineComponentsRequirement {
		subject :>> engine = mower.engine;
	}
	requirement <'R3'> connectingRodBoltReq : ConnectingRodBoltRequirement {
		subject :>> rod = mower.engine.connectingRod;
	}
	requirement <'R4'> bladeReq : BladeRequirement {
		subject :>> blade = mower.blade;
	}
	requirement <'R5'> deckReq : DeckRequirement {
		subject :>> deck = mower.deck;
	}
	requirement <'R6'> wheelReq : WheelRequirement {
		subject :>> wheel = mower.wheel;
	}
	requirement <'R7'> wheelCountReq : WheelCountRequirement {
		subject :>> mower = LawnmowerSpecification::mower;
	}
	requirement <'R8'> operatingTemperatureReq : OperatingTemperatureRequirement {
		subject :>> mower = LawnmowerSpecification::mower;
	}
	requirement <'R9'> cutGrassSequenceReq : CutGrassSequenceRequirement {
		subject :>> operation = mower.cutGrass;
	}

	satisfy engineReq by mower.engine;
	satisfy engineComponentsReq by mower.engine;
	satisfy connectingRodBoltReq by mower.engine.connectingRod;
	satisfy bladeReq by mower.blade;
	satisfy deckReq by mower.deck;
	satisfy wheelReq by mower.wheel;
	satisfy wheelCountReq by mower;
	satisfy operatingTemperatureReq by mower.engine;
	satisfy cutGrassSequenceReq by mower.cutGrass;

	// ==========================================================
	// 8. VERIFICATION
	// ==========================================================

	verification def MassVerification {
		subject testArticle : Lawnmower;
		objective massObjective {
			verify engineReq;
			verify bladeReq;
			verify deckReq;
			verify wheelReq;
			verify wheelCountReq;
		}
		action measureComponentMasses;
		action evaluateMassRollup;
		first start; then measureComponentMasses;
		first measureComponentMasses; then evaluateMassRollup;
		first evaluateMassRollup; then done;
	}

	verification def CutGrassVerification {
		subject testArticle : Lawnmower;
		objective cutGrassObjective {
			verify cutGrassSequenceReq;
			verify operatingTemperatureReq;
		}
		action testStartEngine : StartEngine;
		action testPushMower : PushMower;
		action testShutoffMower : ShutoffMower;
		first start; then testStartEngine;
		first testStartEngine; then testPushMower;
		first testPushMower; then testShutoffMower;
		first testShutoffMower; then done;
	}

	verification massTest : MassVerification {
		subject :>> testArticle = mower;
	}

	verification cutGrassTest : CutGrassVerification {
		subject :>> testArticle = mower;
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
      9
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 6,
    "lines": [
      9,
      10,
      11,
      12,
      13,
      404
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'enum'",
    "count": 1,
    "lines": [
      31
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input ';' expecting 'library'",
    "count": 2,
    "lines": [
      31,
      209
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'standard'",
    "count": 2,
    "lines": [
      209,
      404
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing ',' at '['",
    "count": 4,
    "lines": [
      242,
      243,
      244,
      245
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input ','",
    "count": 4,
    "lines": [
      242,
      243,
      244,
      245
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input '[' expecting ')'",
    "count": 4,
    "lines": [
      242,
      243,
      244,
      245
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input ')'",
    "count": 4,
    "lines": [
      242,
      243,
      244,
      245
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'require'",
    "count": 1,
    "lines": [
      404
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input '}' expecting 'library'",
    "count": 1,
    "lines": [
      404
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at '}'",
    "count": 1,
    "lines": [
      406
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ISQ::ForceValue'.",
    "count": 1,
    "lines": [
      39
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ISQ::MassValue'.",
    "count": 15,
    "lines": [
      76,
      77,
      81,
      82,
      83,
      84,
      85,
      86,
      91,
      100,
      163,
      233,
      234,
      353,
      372
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'sum'.",
    "count": 1,
    "lines": [
      77
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'SI::kg'.",
    "count": 24,
    "lines": [
      92,
      116,
      124,
      129,
      141,
      145,
      149,
      153,
      192,
      197,
      205,
      210,
      353,
      363,
      364,
      365,
      366,
      372,
      377,
      382,
      390,
      396,
      403,
      405
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ISQ::LengthValue'.",
    "count": 6,
    "lines": [
      115,
      120,
      191,
      203,
      204,
      371
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'SI::cm'.",
    "count": 10,
    "lines": [
      115,
      120,
      191,
      203,
      204,
      362,
      371,
      389,
      401,
      402
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ISQ::CelsiusTemperatureValue'.",
    "count": 4,
    "lines": [
      155,
      293,
      294,
      354
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'SI::degC'.",
    "count": 3,
    "lines": [
      155,
      294,
      354
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Integer'.",
    "count": 3,
    "lines": [
      231,
      232,
      280
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ISQ::DurationValue'.",
    "count": 1,
    "lines": [
      271
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Boolean'.",
    "count": 1,
    "lines": [
      295
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'wheel'.",
    "count": 2,
    "lines": [
      404,
      405
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'tire'.",
    "count": 2,
    "lines": [
      404,
      405
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'tread'.",
    "count": 1,
    "lines": [
      404
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'mass'.",
    "count": 1,
    "lines": [
      405
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 7,
    "lines": [
      30,
      404,
      226,
      242,
      243,
      244,
      245
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "User library packages should not be marked as standard",
    "count": 3,
    "lines": [
      31,
      209,
      404
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 41,
    "lines": [
      39,
      81,
      82,
      83,
      84,
      85,
      86,
      91,
      100,
      115,
      116,
      120,
      124,
      129,
      141,
      145,
      149,
      153,
      155,
      163,
      191,
      192,
      197,
      203,
      204,
      205,
      210,
      217,
      231,
      232,
      233,
      234,
      271,
      280,
      293,
      294,
      295,
      353,
      354,
      371,
      372
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 9,
    "lines": [
      76,
      77,
      103,
      248,
      249,
      250,
      251,
      252,
      253
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must invoke a behavior or a behavioral feature",
    "count": 1,
    "lines": [
      77
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Should be a measurement reference (unit).",
    "count": 37,
    "lines": [
      92,
      115,
      116,
      120,
      124,
      129,
      141,
      145,
      149,
      153,
      155,
      191,
      192,
      197,
      203,
      204,
      205,
      210,
      294,
      353,
      354,
      362,
      363,
      364,
      365,
      366,
      371,
      372,
      377,
      382,
      389,
      390,
      396,
      401,
      402,
      403,
      405
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 39,
    "lines": [
      92,
      115,
      116,
      120,
      124,
      129,
      141,
      145,
      149,
      153,
      155,
      191,
      192,
      197,
      203,
      204,
      205,
      210,
      294,
      353,
      354,
      362,
      363,
      364,
      365,
      366,
      371,
      372,
      377,
      382,
      389,
      390,
      396,
      401,
      402,
      403,
      404,
      405
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Redefining feature must have a compatible direction",
    "count": 7,
    "lines": [
      103,
      248,
      249,
      250,
      251,
      252,
      253
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must be a valid feature",
    "count": 6,
    "lines": [
      376,
      377,
      378,
      381,
      382,
      383
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 170,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 170,
    "errors_after_import": 170,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 1,
        "lines": [
          9
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 6,
        "lines": [
          9,
          10,
          11,
          12,
          13,
          404
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'enum'",
        "count": 1,
        "lines": [
          31
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input ';' expecting 'library'",
        "count": 2,
        "lines": [
          31,
          209
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'standard'",
        "count": 2,
        "lines": [
          209,
          404
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing ',' at '['",
        "count": 4,
        "lines": [
          242,
          243,
          244,
          245
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input ','",
        "count": 4,
        "lines": [
          242,
          243,
          244,
          245
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input '[' expecting ')'",
        "count": 4,
        "lines": [
          242,
          243,
          244,
          245
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input ')'",
        "count": 4,
        "lines": [
          242,
          243,
          244,
          245
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'require'",
        "count": 1,
        "lines": [
          404
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input '}' expecting 'library'",
        "count": 1,
        "lines": [
          404
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at '}'",
        "count": 1,
        "lines": [
          406
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ISQ::ForceValue'.",
        "count": 1,
        "lines": [
          39
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ISQ::MassValue'.",
        "count": 15,
        "lines": [
          76,
          77,
          81,
          82,
          83,
          84,
          85,
          86,
          91,
          100,
          163,
          233,
          234,
          353,
          372
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'sum'.",
        "count": 1,
        "lines": [
          77
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'SI::kg'.",
        "count": 24,
        "lines": [
          92,
          116,
          124,
          129,
          141,
          145,
          149,
          153,
          192,
          197,
          205,
          210,
          353,
          363,
          364,
          365,
          366,
          372,
          377,
          382,
          390,
          396,
          403,
          405
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ISQ::LengthValue'.",
        "count": 6,
        "lines": [
          115,
          120,
          191,
          203,
          204,
          371
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'SI::cm'.",
        "count": 10,
        "lines": [
          115,
          120,
          191,
          203,
          204,
          362,
          371,
          389,
          401,
          402
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ISQ::CelsiusTemperatureValue'.",
        "count": 4,
        "lines": [
          155,
          293,
          294,
          354
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'SI::degC'.",
        "count": 3,
        "lines": [
          155,
          294,
          354
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Integer'.",
        "count": 3,
        "lines": [
          231,
          232,
          280
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ISQ::DurationValue'.",
        "count": 1,
        "lines": [
          271
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Boolean'.",
        "count": 1,
        "lines": [
          295
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'wheel'.",
        "count": 2,
        "lines": [
          404,
          405
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'tire'.",
        "count": 2,
        "lines": [
          404,
          405
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'tread'.",
        "count": 1,
        "lines": [
          404
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'mass'.",
        "count": 1,
        "lines": [
          405
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 7,
        "lines": [
          30,
          404,
          226,
          242,
          243,
          244,
          245
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "User library packages should not be marked as standard",
        "count": 3,
        "lines": [
          31,
          209,
          404
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 41,
        "lines": [
          39,
          81,
          82,
          83,
          84,
          85,
          86,
          91,
          100,
          115,
          116,
          120,
          124,
          129,
          141,
          145,
          149,
          153,
          155,
          163,
          191,
          192,
          197,
          203,
          204,
          205,
          210,
          217,
          231,
          232,
          233,
          234,
          271,
          280,
          293,
          294,
          295,
          353,
          354,
          371,
          372
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 9,
        "lines": [
          76,
          77,
          103,
          248,
          249,
          250,
          251,
          252,
          253
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must invoke a behavior or a behavioral feature",
        "count": 1,
        "lines": [
          77
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Should be a measurement reference (unit).",
        "count": 37,
        "lines": [
          92,
          115,
          116,
          120,
          124,
          129,
          141,
          145,
          149,
          153,
          155,
          191,
          192,
          197,
          203,
          204,
          205,
          210,
          294,
          353,
          354,
          362,
          363,
          364,
          365,
          366,
          371,
          372,
          377,
          382,
          389,
          390,
          396,
          401,
          402,
          403,
          405
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 39,
        "lines": [
          92,
          115,
          116,
          120,
          124,
          129,
          141,
          145,
          149,
          153,
          155,
          191,
          192,
          197,
          203,
          204,
          205,
          210,
          294,
          353,
          354,
          362,
          363,
          364,
          365,
          366,
          371,
          372,
          377,
          382,
          389,
          390,
          396,
          401,
          402,
          403,
          404,
          405
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Redefining feature must have a compatible direction",
        "count": 7,
        "lines": [
          103,
          248,
          249,
          250,
          251,
          252,
          253
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must be a valid feature",
        "count": 6,
        "lines": [
          376,
          377,
          378,
          381,
          382,
          383
        ]
      }
    ]
  }
]
```

## blind_004

### Requirement

This lifecycle model integrates vehicle definitions, hierarchical configurations, and time-indexed individuals. Foundational components define vehicles with mass, lugbolts with tightening torque, directional drive and mounting ports, and torque-transferring mounting interfaces. Configurations progress across three levels. A baseline configuration assembles front narrow-rim wheels with four lugbolts at 10.0 N m and rear wide-rim wheels with six lugbolts at 20.0 N m. A second configuration connects left and right axle ports to wheel hubs. A third configuration adds a transmission with a mating output drive port connected to the rear axle input port for drive torque flow.

The individual layer defines specific 1800 kg and 1700 kg vehicles alongside individual axle and wheel units. Sequential snapshots at times t0 and t1, joined by a lifetime timeslice, track the 1800 kg vehicle as a specific wheel moves from front-left at t0 to front-right at t1.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 15,
  "usages": 81,
  "ports": 20,
  "conjugated_ports": 2,
  "connections": 5,
  "flows": 2,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 10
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

package VehicleIndividuals {
	private import VehicleUsages::*;
	private import Time::DateTime;
	private import SI::kg;
	
	package IndividualDefinitions {

		individual part def Vehicle1 :> Vehicle {
			doc
			/*
			 * This is an individual Vehicle with a mass of 1800 kg.
			 */
			
			attribute redefines mass = 1800 [kg];
		}
		
		individual part def Vehicle2 :> Vehicle {
			doc
			/*
			 * This is an individual Vehicle with a mass of 1700 kg.
			 */
		
			attribute redefines mass = 1700 [kg];
		}
		
		individual part def AxleAssembly1 :> AxleAssembly;
		
		individual part def Wheel1 :> Wheel;
		individual part def Wheel2 :> Wheel;
	}
	
	package IndividualSnapshots {
		public import IndividualDefinitions::*;
		private import Occurrences::HappensJustBefore;
	
		attribute t0: DateTime;
		attribute t1: DateTime;
		
		individual part vehicle1 : Vehicle1 {
    		snapshot vehicle1_t0 {
    			doc
    			/*
    			 * This is a snapshot of Vehicle1 at time t0;
    			 */
    		
    			attribute :>> localClock.currentTime = t0;
    		}
    		
    		succession : HappensJustBefore first vehicle1_t0 then vehicle1_t0_t1;
    		
    		timeslice vehicle1_t0_t1 {
    			doc
    			/*
    			 * This is a time slice of Vehicle1 starting at snapshot vehicle1_t0 
    			 * (time t0) and ending at time t1.
    			 */
    		
    			snapshot :>> done {
    				attribute :>> localClock.currentTime = t1;
    			}
    		}
		}	
	}
	
	package IndividualConfigurations {
		public import IndividualSnapshots::*;
	
		individual part vehicle1_C2: Vehicle1 :> vehicle_C2, vehicle1 {
			doc
			/*
			 * This asserts that for some portion of its lifetime, Vehicle1 conforms
			 * to the configuration vehicle_C2;
			 */
			
    		snapshot vehicle1_C2_t0 :> vehicle1_t0 {
    			doc
    			/*
    			 * This is a snapshot of Vehicle1 in configuration vehicle1_C2 at time t0.
    			 */
    		
    			individual axleAssembly1_t0: AxleAssembly1 :>> frontAxleAssembly {
    				doc
    				/*
    				 * frontAxleAssembly is a feature of vehicle1_C2.
    				 */
    			
    				individual leftFrontWheel_t0: Wheel1 :>> leftFrontWheel {
    					doc
    					/*
    					 * This asserts that Wheel1 is the leftFrontWheel of vehicle_C2_t0
    					 * (leftFrontWheel is a feature of vehicle_C2::frontAxleAssembly).
    					 */
    				}
    			}
    		}
		
    		snapshot vehicle1_C2_t1 :> vehicle1_t0_t1.done {
    			doc
    			/*
    			 * This is a snapshot of Vehicle1 in configuration vehicle_C2 at time t1.
    			 */
    		
    			individual axleAssembly1_t1: AxleAssembly1 :>> frontAxleAssembly {
    				individual rightFrontWheel_t1: Wheel1 :>> rightFrontWheel {
    					doc
    					/*
    					 * This asserts that Wheel1 is the rightFrontWheel of vehicle_C2_t1.
    					 */
    				}
    			}
    		}	
	       
        }
	}
}

```

### Generated round 1 (valid=False)

```sysml
package VehicleLifecycleModel {
	doc
	/*
	 * Integrated lifecycle model:
	 *  - Foundations: vehicles (mass), lugbolts (tightening torque), directional drive and
	 *    mounting ports, torque-transferring mounting and drive interfaces.
	 *  - Configurations: three progressive levels (baseline assembly, axle-hub connection,
	 *    transmission drive connection).
	 *  - Individuals: specific 1800 kg / 1700 kg vehicles, individual axle and wheel units.
	 *  - Snapshots t0 / t1 joined by a lifetime timeslice tracking one wheel from
	 *    front-left (t0) to front-right (t1).
	 */

	// =====================================================================================
	// FOUNDATIONAL DEFINITIONS
	// =====================================================================================
	package Foundations {
		private import ScalarValues::*;
		private import ISQ::*;
		private import SI::*;
		private import SequenceFunctions::*;

		// ---------------- value vocabularies ----------------
		enum def RimWidthKind {
			narrow;
			wide;
		}

		enum def WheelPositionKind {
			frontLeft;
			frontRight;
			rearLeft;
			rearRight;
		}

		enum def RotationSenseKind {
			clockwise;
			counterClockwise;
		}

		// ---------------- transferred items ----------------
		item def Torque {
			attribute magnitude : TorqueValue;
			attribute sense : RotationSenseKind;
		}

		item def DriveTorque :> Torque;
		item def MountingTorque :> Torque;

		// ---------------- reusable constraints ----------------
		constraint def TorqueContinuity {
			in attribute suppliedTorque : TorqueValue;
			in attribute receivedTorque : TorqueValue;
			suppliedTorque == receivedTorque
		}

		constraint def TorqueCompliance {
			in attribute appliedTorque : TorqueValue;
			in attribute specifiedTorque : TorqueValue;
			appliedTorque == specifiedTorque
		}

		constraint def BoltCountConsistency {
			in attribute declaredCount : Integer;
			in attribute actualCount : Integer;
			declaredCount == actualCount
		}

		constraint def PositiveMass {
			in attribute measuredMass : MassValue;
			measuredMass > 0 [kg]
		}

		constraint def TimeOrdering {
			in attribute earlier : TimeValue;
			in attribute later : TimeValue;
			earlier < later
		}

		// ---------------- foundational parts ----------------
		part def LugBolt {
			doc /* Fastener transferring mounting torque between hub and wheel. */
			attribute tighteningTorque : TorqueValue;
		}

		// ---------------- directional ports ----------------
		port def DrivePort {
			doc /* Directional drive port: drive torque leaves the source side. */
			attribute rotationSense : RotationSenseKind;
			out item driveTorque : DriveTorque;
		}

		port def MountingPort {
			doc /* Directional mounting port: mounting torque leaves the hub side. */
			attribute lugBoltCount : Integer;
			attribute tighteningTorquePerBolt : TorqueValue;
			out item mountingTorque : MountingTorque;
			in item reactionTorque : MountingTorque;
		}

		// ---------------- torque-transferring interfaces ----------------
		interface def MountingInterface {
			doc /* Bolted, torque-transferring mounting interface between axle hub and wheel. */
			end hubSide : MountingPort;
			end wheelSide : ~MountingPort;

			attribute lugBoltCount : Integer;
			attribute tighteningTorquePerBolt : TorqueValue;

			flow mountingTorqueTransfer of MountingTorque
				from hubSide.mountingTorque to wheelSide.mountingTorque;
			flow reactionTorqueTransfer of MountingTorque
				from wheelSide.reactionTorque to hubSide.reactionTorque;

			assert constraint mountingTorqueContinuous : TorqueContinuity {
				in attribute :>> suppliedTorque = hubSide.mountingTorque.magnitude;
				in attribute :>> receivedTorque = wheelSide.mountingTorque.magnitude;
			}

			assert constraint boltCountsAgree : BoltCountConsistency {
				in attribute :>> declaredCount = hubSide.lugBoltCount;
				in attribute :>> actualCount = wheelSide.lugBoltCount;
			}

			assert constraint boltTorquesAgree : TorqueCompliance {
				in attribute :>> appliedTorque = hubSide.tighteningTorquePerBolt;
				in attribute :>> specifiedTorque = tighteningTorquePerBolt;
			}
		}

		interface def DriveInterface {
			doc /* Mating drive interface carrying drive torque from source to target. */
			end driveSource : DrivePort;
			end driveTarget : ~DrivePort;

			flow driveTorqueTransfer of DriveTorque
				from driveSource.driveTorque to driveTarget.driveTorque;

			assert constraint driveTorqueContinuous : TorqueContinuity {
				in attribute :>> suppliedTorque = driveSource.driveTorque.magnitude;
				in attribute :>> receivedTorque = driveTarget.driveTorque.magnitude;
			}
		}

		// ---------------- wheels ----------------
		part def Wheel {
			attribute rimWidthClass : RimWidthKind;
			attribute rimWidth : LengthValue;
			attribute lugBoltCount : Integer;
			attribute tighteningTorquePerBolt : TorqueValue;

			part lugBolts : LugBolt[4..6];
			port mount : ~MountingPort;

			assert constraint boltCountConsistent : BoltCountConsistency {
				in attribute :>> declaredCount = lugBoltCount;
				in attribute :>> actualCount = size(lugBolts);
			}

			assert constraint hubBoltCountConsistent : BoltCountConsistency {
				in attribute :>> declaredCount = mount.lugBoltCount;
				in attribute :>> actualCount = lugBoltCount;
			}
		}

		part def NarrowRimWheel :> Wheel {
			attribute :>> rimWidthClass = RimWidthKind::narrow;
			attribute :>> lugBoltCount = 4;
			part :>> lugBolts : LugBolt[4];
		}

		part def WideRimWheel :> Wheel {
			attribute :>> rimWidthClass = RimWidthKind::wide;
			attribute :>> lugBoltCount = 6;
			part :>> lugBolts : LugBolt[6];
		}

		// ---------------- axles ----------------
		part def Axle {
			attribute hubBoltCount : Integer;
			port leftHub : MountingPort;
			port rightHub : MountingPort;
			port driveIn : ~DrivePort;
		}

		part def FrontAxle :> Axle {
			attribute :>> hubBoltCount = 4;
			port :>> leftHub {
				attribute :>> lugBoltCount = 4;
			}
			port :>> rightHub {
				attribute :>> lugBoltCount = 4;
			}
		}

		part def RearAxle :> Axle {
			attribute :>> hubBoltCount = 6;
			port :>> leftHub {
				attribute :>> lugBoltCount = 6;
			}
			port :>> rightHub {
				attribute :>> lugBoltCount = 6;
			}
		}

		// ---------------- vehicle ----------------
		part def Vehicle {
			attribute mass : MassValue;
			attribute configurationLevel : Integer;

			part wheels : Wheel[4];
			part axles : Axle[2];

			assert constraint massIsPositive : PositiveMass {
				in attribute :>> measuredMass = mass;
			}
		}
	}

	// =====================================================================================
	// BEHAVIOR: ACTIONS, SIGNALS, STATES, TRANSITIONS
	// =====================================================================================
	package Behavior {
		private import Foundations::*;
		private import ScalarValues::*;
		private import ISQ::*;
		private import SI::*;

		attribute def WheelRelocationRequested {
			attribute targetPosition : WheelPositionKind;
		}

		attribute def WheelMounted {
			attribute position : WheelPositionKind;
			attribute achievedTorquePerBolt : TorqueValue;
		}

		action def RecordPosition {
			in attribute position : WheelPositionKind;
		}

		action def TransmitTorque {
			in item inputTorque : DriveTorque;
			in attribute ratio : Real;
			out item outputTorque : DriveTorque;

			assert constraint ratioRelation {
				outputTorque.magnitude == inputTorque.magnitude * ratio
			}
		}

		action def TightenLugBolts {
			in part wheel : Wheel;
			in attribute torquePerBolt : TorqueValue;
			out attribute achievedTorquePerBolt : TorqueValue;

			assert constraint tighteningCompliant : TorqueCompliance {
				in attribute :>> appliedTorque = achievedTorquePerBolt;
				in attribute :>> specifiedTorque = torquePerBolt;
			}
		}

		action def LoosenLugBolts {
			in part wheel : Wheel;
			out attribute releasedTorquePerBolt : TorqueValue;
		}

		action def SeatWheel {
			in part wheel : Wheel;
			in part axle : Axle;
			in attribute position : WheelPositionKind;
		}

		action def LiftWheel {
			in part wheel : Wheel;
			out part removedWheel : Wheel;
		}

		action def TransferWheel {
			in part carriedWheel : Wheel;
			in attribute fromPosition : WheelPositionKind;
			in attribute toPosition : WheelPositionKind;
			out part deliveredWheel : Wheel;

			assert constraint positionActuallyChanges {
				fromPosition != toPosition
			}
		}

		action def UnmountWheel {
			in part wheel : Wheel;
			in attribute position : WheelPositionKind;
			out part removedWheel : Wheel;

			action loosen : LoosenLugBolts;
			action lift : LiftWheel;

			first loosen;
			then lift;

			flow from wheel to loosen.wheel;
			flow from wheel to lift.wheel;
			flow from lift.removedWheel to removedWheel;
		}

		action def MountWheel {
			in part wheel : Wheel;
			in part axle : Axle;
			in attribute position : WheelPositionKind;
			in attribute specifiedTorquePerBolt : TorqueValue;
			out attribute achievedTorquePerBolt : TorqueValue;

			action seat : SeatWheel;
			action tighten : TightenLugBolts {
				in attribute :>> torquePerBolt = specifiedTorquePerBolt;
			}

			first seat;
			then tighten;

			flow from wheel to seat.wheel;
			flow from axle to seat.axle;
			flow from wheel to tighten.wheel;
			flow from tighten.achievedTorquePerBolt to achievedTorquePerBolt;
		}

		action def RelocateWheel {
			doc /* Move one individual wheel from one mounting position to another. */
			in part wheel : Wheel;
			in part sourceAxle : Axle;
			in part targetAxle : Axle;
			in attribute sourcePosition : WheelPositionKind;
			in attribute targetPosition : WheelPositionKind;
			in attribute torquePerBolt : TorqueValue;
			out attribute achievedTorquePerBolt : TorqueValue;

			action unmount : UnmountWheel {
				in attribute :>> position = sourcePosition;
			}
			action transfer : TransferWheel {
				in attribute :>> fromPosition = sourcePosition;
				in attribute :>> toPosition = targetPosition;
			}
			action remount : MountWheel {
				in attribute :>> position = targetPosition;
				in attribute :>> specifiedTorquePerBolt = torquePerBolt;
			}

			first unmount;
			then transfer;
			then remount;

			flow from wheel to unmount.wheel;
			flow from sourceAxle to unmount.wheel.axle;
			flow from unmount.removedWheel to transfer.carriedWheel;
			flow from transfer.deliveredWheel to remount.wheel;
			flow from targetAxle to remount.axle;
			flow from remount.achievedTorquePerBolt to achievedTorquePerBolt;
		}

		state def WheelInstallationStates {
			doc /* Installation lifecycle of the tracked wheel across the two snapshots. */

			entry; then mountedFrontLeft;

			state mountedFrontLeft {
				entry action logFrontLeft : RecordPosition {
					in attribute :>> position = WheelPositionKind::frontLeft;
				}
			}

			state relocating {
				do action carryOutRelocation : RelocateWheel;
			}

			state mountedFrontRight {
				entry action logFrontRight : RecordPosition {
					in attribute :>> position = WheelPositionKind::frontRight;
				}
			}

			transition startRelocation
				first mountedFrontLeft
				accept request : WheelRelocationRequested
				then relocating;

			transition finishRelocation
				first relocating
				accept confirmation : WheelMounted
				then mountedFrontRight;
		}

		part def Transmission {
			attribute gearRatio : Real;
			port driveIn : ~DrivePort;
			port driveOut : DrivePort;

			perform action transmit : TransmitTorque {
				in attribute :>> ratio = gearRatio;
			}

			flow from driveIn.driveTorque to transmit.inputTorque;
			flow from transmit.outputTorque to driveOut.driveTorque;
		}
	}

	// =====================================================================================
	// CONFIGURATIONS: THREE PROGRESSIVE LEVELS
	// =====================================================================================
	package Configurations {
		private import Foundations::*;
		private import Behavior::*;
		private import ScalarValues::*;
		private import ISQ::*;
		private import SI::*;

		// ---------------- level 1: baseline assembly ----------------
		part def BaselineConfiguration :> Vehicle {
			doc /* Front narrow-rim wheels (4 lugbolts, 10.0 N m); rear wide-rim wheels (6 lugbolts, 20.0 N m). */
			attribute :>> configurationLevel = 1;

			part frontAxle : FrontAxle subsets axles;
			part rearAxle : RearAxle subsets axles;

			part frontLeftWheel : NarrowRimWheel subsets wheels {
				attribute :>> tighteningTorquePerBolt = 10.0 [N * m];
				part :>> lugBolts {
					attribute :>> tighteningTorque = 10.0 [N * m];
				}
			}

			part frontRightWheel : NarrowRimWheel subsets wheels {
				attribute :>> tighteningTorquePerBolt = 10.0 [N * m];
				part :>> lugBolts {
					attribute :>> tighteningTorque = 10.0 [N * m];
				}
			}

			part rearLeftWheel : WideRimWheel subsets wheels {
				attribute :>> tighteningTorquePerBolt = 20.0 [N * m];
				part :>> lugBolts {
					attribute :>> tighteningTorque = 20.0 [N * m];
				}
			}

			part rearRightWheel : WideRimWheel subsets wheels {
				attribute :>> tighteningTorquePerBolt = 20.0 [N * m];
				part :>> lugBolts {
					attribute :>> tighteningTorque = 20.0 [N * m];
				}
			}
		}

		// ---------------- level 2: axle ports connected to wheel hubs ----------------
		part def AxleConnectedConfiguration :> BaselineConfiguration {
			doc /* Left and right axle mounting ports connected to the wheel hub mounting ports. */
			attribute :>> configurationLevel = 2;

			interface frontLeftMounting : MountingInterface connect
				(hubSide to frontAxle.leftHub, wheelSide to frontLeftWheel.mount) {
				attribute :>> lugBoltCount = 4;
				attribute :>> tighteningTorquePerBolt = 10.0 [N * m];
			}

			interface frontRightMounting : MountingInterface connect
				(hubSide to frontAxle.rightHub, wheelSide to frontRightWheel.mount) {
				attribute :>> lugBoltCount = 4;
				attribute :>> tighteningTorquePerBolt = 10.0 [N * m];
			}

			interface rearLeftMounting : MountingInterface connect
				(hubSide to rearAxle.leftHub, wheelSide to rearLeftWheel.mount) {
				attribute :>> lugBoltCount = 6;
				attribute :>> tighteningTorquePerBolt = 20.0 [N * m];
			}

			interface rearRightMounting : MountingInterface connect
				(hubSide to rearAxle.rightHub, wheelSide to rearRightWheel.mount) {
				attribute :>> lugBoltCount = 6;
				attribute :>> tighteningTorquePerBolt = 20.0 [N * m];
			}
		}

		// ---------------- level 3: transmission drive connection ----------------
		part def DriveConnectedConfiguration :> AxleConnectedConfiguration {
			doc /* Transmission output drive port mates with the rear axle input drive port. */
			attribute :>> configurationLevel = 3;

			part transmission : Transmission;

			interface rearDriveLink : DriveInterface connect
				(driveSource to transmission.driveOut, driveTarget to rearAxle.driveIn);

			flow rearDriveTorqueFlow of DriveTorque
				from transmission.driveOut.driveTorque to rearAxle.driveIn.driveTorque;

			perform action transmitDriveTorque : TransmitTorque {
				in attribute :>> ratio = transmission.gearRatio;
			}

			assert constraint rearDriveTorqueContinuous : TorqueContinuity {
				in attribute :>> suppliedTorque = transmission.driveOut.driveTorque.magnitude;
				in attribute :>> receivedTorque = rearAxle.driveIn.driveTorque.magnitude;
			}
		}

		// ---------------- configuration instances ----------------
		part baselineConfiguration : BaselineConfiguration;
		part axleConnectedConfiguration : AxleConnectedConfiguration;
		part driveConnectedConfiguration : DriveConnectedConfiguration;
	}

	// =====================================================================================
	// INDIVIDUALS, SNAPSHOTS AND LIFETIME TIMESLICE
	// =====================================================================================
	package Individuals {
		private import Foundations::*;
		private import Configurations::*;
		private import Behavior::*;
		private import ScalarValues::*;
		private import ISQ::*;
		private import SI::*;

		// ---------------- time index ----------------
		attribute t0Instant : TimeValue;
		attribute t1Instant : TimeValue;

		assert constraint snapshotTimeOrder : TimeOrdering {
			in attribute :>> earlier = t0Instant;
			in attribute :>> later = t1Instant;
		}

		// ---------------- individual definitions ----------------
		individual part def SpecificVehicle :> DriveConnectedConfiguration;
		individual part def SpecificFrontAxle :> FrontAxle;
		individual part def SpecificRearAxle :> RearAxle;
		individual part def SpecificNarrowRimWheel :> NarrowRimWheel;
		individual part def SpecificWideRimWheel :> WideRimWheel;

		// ---------------- individual vehicles ----------------
		individual part vehicle1800 : SpecificVehicle {
			attribute :>> mass = 1800 [kg];
			bind frontAxle = frontAxleUnit;
			bind rearAxle = rearAxleUnit;
		}

		individual part vehicle1700 : SpecificVehicle {
			attribute :>> mass = 1700 [kg];
		}

		// ---------------- individual axle units ----------------
		individual part frontAxleUnit : SpecificFrontAxle;
		individual part rearAxleUnit : SpecificRearAxle;

		// ---------------- individual wheel units ----------------
		individual part wheelUnitA : SpecificNarrowRimWheel {
			attribute :>> tighteningTorquePerBolt = 10.0 [N * m];
			part :>> lugBolts {
				attribute :>> tighteningTorque = 10.0 [N * m];
			}
		}

		individual part wheelUnitB : SpecificNarrowRimWheel {
			attribute :>> tighteningTorquePerBolt = 10.0 [N * m];
			part :>> lugBolts {
				attribute :>> tighteningTorque = 10.0 [N * m];
			}
		}

		individual part wheelUnitC : SpecificWideRimWheel {
			attribute :>> tighteningTorquePerBolt = 20.0 [N * m];
			part :>> lugBolts {
				attribute :>> tighteningTorque = 20.0 [N * m];
			}
		}

		individual part wheelUnitD : SpecificWideRimWheel {
			attribute :>> tighteningTorquePerBolt = 20.0 [N * m];
			part :>> lugBolts {
				attribute :>> tighteningTorque = 20.0 [N * m];
			}
		}

		// ---------------- time-indexed occurrence definitions ----------------
		individual occurrence def VehicleSnapshot {
			attribute snapshotTime : TimeValue;

			ref part observedVehicle : SpecificVehicle;
			ref part observedFrontAxle : SpecificFrontAxle;
			ref part observedRearAxle : SpecificRearAxle;
			ref part frontLeftWheel : Wheel;
			ref part frontRightWheel : Wheel;
			ref part rearLeftWheel : Wheel;
			ref part rearRightWheel : Wheel;

			assert constraint frontWheelsDistinct {
				frontLeftWheel != frontRightWheel
			}
			assert constraint rearWheelsDistinct {
				rearLeftWheel != rearRightWheel
			}
		}

		individual occurrence def WheelRelocationTimeslice {
			ref part subjectVehicle : SpecificVehicle;
			ref part movingWheel : Wheel;
			attribute startTime : TimeValue;
			attribute endTime : TimeValue;
			attribute initialPosition : WheelPositionKind;
			attribute finalPosition : WheelPositionKind;

			assert constraint intervalOrdered : TimeOrdering {
				in attribute :>> earlier = startTime;
				in attribute :>> later = endTime;
			}
			assert constraint positionChanges {
				initialPosition != finalPosition
			}
		}

		individual occurrence def TrackedVehicleLifetime {
			ref part trackedVehicle : SpecificVehicle;
			ref part trackedWheel : Wheel;
			attribute lifeStart : TimeValue;
			attribute lifeEnd : TimeValue;

			assert constraint lifeOrdered : TimeOrdering {
				in attribute :>> earlier = lifeStart;
				in attribute :>> later = lifeEnd;
			}
		}

		// ---------------- lifetime of the 1800 kg vehicle ----------------
		individual occurrence vehicle1800Lifetime : TrackedVehicleLifetime {
			bind trackedVehicle = vehicle1800;
			bind trackedWheel = wheelUnitA;
			attribute :>> lifeStart = t0Instant;
			attribute :>> lifeEnd = t1Instant;

			timeslice lifetime : WheelRelocationTimeslice {
				bind subjectVehicle = vehicle1800;
				bind movingWheel = wheelUnitA;
				attribute :>> startTime = t0Instant;
				attribute :>> endTime = t1Instant;
				attribute :>> initialPosition = WheelPositionKind::frontLeft;
				attribute :>> finalPosition = WheelPositionKind::frontRight;

				snapshot t0 : VehicleSnapshot {
					attribute :>> snapshotTime = t0Instant;
					bind observedVehicle = vehicle1800;
					bind observedFrontAxle = frontAxleUnit;
					bind observedRearAxle = rearAxleUnit;
					bind frontLeftWheel = wheelUnitA;
					bind frontRightWheel = wheelUnitB;
					bind rearLeftWheel = wheelUnitC;
					bind rearRightWheel = wheelUnitD;
				}

				snapshot t1 : VehicleSnapshot {
					attribute :>> snapshotTime = t1Instant;
					bind observedVehicle = vehicle1800;
					bind observedFrontAxle = frontAxleUnit;
					bind observedRearAxle = rearAxleUnit;
					bind frontLeftWheel = wheelUnitB;
					bind frontRightWheel = wheelUnitA;
					bind rearLeftWheel = wheelUnitC;
					bind rearRightWheel = wheelUnitD;
				}

				succession snapshotSuccession first t0 then t1;

				perform action relocateWheelUnitA : RelocateWheel {
					bind wheel = wheelUnitA;
					bind sourceAxle = frontAxleUnit;
					bind targetAxle = frontAxleUnit;
					in attribute :>> sourcePosition = WheelPositionKind::frontLeft;
					in attribute :>> targetPosition = WheelPositionKind::frontRight;
					in attribute :>> torquePerBolt = 10.0 [N * m];
				}

				exhibit state wheelUnitAInstallation : WheelInstallationStates;

				assert constraint sameIndividualWheelAcrossSnapshots {
					t0.frontLeftWheel == t1.frontRightWheel
				}

				assert constraint otherFrontWheelSwaps {
					t0.frontRightWheel == t1.frontLeftWheel
				}

				assert constraint lifetimeBoundsSnapshots {
					startTime == t0.snapshotTime and endTime == t1.snapshotTime
				}
			}
		}
	}

	// =====================================================================================
	// REQUIREMENTS AND SATISFACTION
	// =====================================================================================
	package Requirements {
		private import Foundations::*;
		private import Configurations::*;
		private import Individuals::*;
		private import ScalarValues::*;
		private import ISQ::*;
		private import SI::*;
		private import SequenceFunctions::*;

		requirement def WheelTighteningTorqueRequirement {
			doc /* Each wheel shall carry the specified lugbolt count, each tightened to the specified torque. */
			subject wheel : Wheel;
			attribute requiredTorquePerBolt : TorqueValue;
			attribute requiredBoltCount : Integer;

			require constraint torqueCompliant : TorqueCompliance {
				in attribute :>> appliedTorque = wheel.tighteningTorquePerBolt;
				in attribute :>> specifiedTorque = requiredTorquePerBolt;
			}

			require constraint boltCountCompliant : BoltCountConsistency {
				in attribute :>> declaredCount = size(wheel.lugBolts);
				in attribute :>> actualCount = requiredBoltCount;
			}
		}

		requirement def VehicleMassRequirement {
			subject vehicle : Vehicle;
			attribute requiredMass : MassValue;

			require constraint massCompliant {
				vehicle.mass == requiredMass
			}
		}

		requirement def AxleHubConnectionRequirement {
			doc /* Left and right axle ports of both axles shall transfer torque to the wheel hubs. */
			subject configuration : AxleConnectedConfiguration;

			require constraint frontLeftContinuous : TorqueContinuity {
				in attribute :>> suppliedTorque = configuration.frontAxle.leftHub.mountingTorque.magnitude;
				in attribute :>> receivedTorque = configuration.frontLeftWheel.mount.mountingTorque.magnitude;
			}
			require constraint frontRightContinuous : TorqueContinuity {
				in attribute :>> suppliedTorque = configuration.frontAxle.rightHub.mountingTorque.magnitude;
				in attribute :>> receivedTorque = configuration.frontRightWheel.mount.mountingTorque.magnitude;
			}
			require constraint rearLeftContinuous : TorqueContinuity {
				in attribute :>> suppliedTorque = configuration.rearAxle.leftHub.mountingTorque.magnitude;
				in attribute :>> receivedTorque = configuration.rearLeftWheel.mount.mountingTorque.magnitude;
			}
			require constraint rearRightContinuous : TorqueContinuity {
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'to' expecting ','",
    "count": 4,
    "lines": [
      460,
      466,
      472,
      478
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'frontAxle'",
    "count": 2,
    "lines": [
      460,
      466
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '.'",
    "count": 8,
    "lines": [
      460,
      466,
      472,
      478
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input ','",
    "count": 4,
    "lines": [
      460,
      466,
      472,
      478
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'to'",
    "count": 4,
    "lines": [
      460,
      466,
      472,
      478
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input ')'",
    "count": 4,
    "lines": [
      460,
      466,
      472,
      478
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'rearAxle'",
    "count": 2,
    "lines": [
      472,
      478
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at '}'",
    "count": 1,
    "lines": [
      481
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'tighteningTorquePerBolt'.",
    "count": 4,
    "lines": [
      480,
      474,
      468,
      462
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'lugBoltCount'.",
    "count": 4,
    "lines": [
      479,
      473,
      467,
      461
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'wheel'.",
    "count": 1,
    "lines": [
      354
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'axle'.",
    "count": 2,
    "lines": [
      354,
      357
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'carriedWheel'.",
    "count": 1,
    "lines": [
      355
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'inputTorque'.",
    "count": 1,
    "lines": [
      402
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'hubSide'.",
    "count": 4,
    "lines": [
      460,
      466,
      472,
      478
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'MountingInterface'.",
    "count": 2,
    "lines": [
      471,
      477
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'N'.",
    "count": 2,
    "lines": [
      474,
      480
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'm'.",
    "count": 2,
    "lines": [
      474,
      480
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must have at least two related elements",
    "count": 15,
    "lines": [
      301,
      302,
      303,
      321,
      322,
      323,
      324,
      353,
      354,
      357,
      358,
      459,
      465,
      471,
      477
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot identify flow end (use dot notation)",
    "count": 11,
    "lines": [
      301,
      302,
      303,
      321,
      322,
      323,
      324,
      353,
      354,
      357,
      358
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 6,
    "lines": [
      315,
      338,
      341,
      345,
      346,
      399
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'self' from DataValue, Part",
    "count": 5,
    "lines": [
      315,
      338,
      341,
      345,
      346
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An enumeration attribute cannot have more than one type.",
    "count": 3,
    "lines": [
      338,
      341,
      345
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'self' from DataValue, Item",
    "count": 1,
    "lines": [
      399
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'frontAxle' from BaselineConfiguration",
    "count": 1,
    "lines": [
      460
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'frontLeftWheel' from BaselineConfiguration",
    "count": 1,
    "lines": [
      460
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot override a binding feature value",
    "count": 1,
    "lines": [
      457
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A package-level feature cannot be redefined",
    "count": 6,
    "lines": [
      467,
      468,
      473,
      474,
      479,
      480
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An interface must be typed by interface definitions.",
    "count": 2,
    "lines": [
      471,
      477
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Should be a measurement reference (unit).",
    "count": 2,
    "lines": [
      474,
      480
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 4,
    "lines": [
      474,
      480
    ]
  }
]
```

### Generated round 2 (valid=False)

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

### Generated round 3 (valid=True)

```sysml
package VehicleLifecycleModel {
    doc
    /*
     * Integrated vehicle lifecycle model.
     * Level 0: foundational component, port, item and interface definitions.
     * Level 1-3: progressive vehicle configurations (baseline wheels/lugbolts,
     *            axle-to-hub mounting, transmission drive coupling).
     * Individual layer: time-indexed individuals, snapshots t0/t1 and lifetime timeslice.
     */

    private import ScalarValues::*;

    package Foundation {
        private import ScalarValues::*;
        private import ISQ::*;
        private import SI::*;

        attribute def TorqueNmValue :> Real {
            doc /* Torque magnitude expressed in newton metre (N m). */
        }

        item def DriveTorque {
            attribute magnitude : TorqueNmValue;
        }

        port def DrivePort {
            out item torque : DriveTorque;
        }

        port def MountingPort {
            in item clampTorque : DriveTorque;
        }

        interface def MountingInterface {
            doc /* Torque-transferring mounting interface between axle hub and wheel. */
            end hubSide : ~MountingPort;
            end wheelSide : MountingPort;
            flow torqueTransfer of DriveTorque
                from hubSide.clampTorque to wheelSide.clampTorque;
        }

        part def Lugbolt {
            attribute tighteningTorque : TorqueNmValue;
        }

        part def FrontLugbolt :> Lugbolt {
            attribute :>> tighteningTorque = 10.0;
        }

        part def RearLugbolt :> Lugbolt {
            attribute :>> tighteningTorque = 20.0;
        }

        part def Wheel {
            attribute rimWidth : Real;
            port hubMount : MountingPort;
            part lugbolts : Lugbolt[4..6];
        }

        part def NarrowRimWheel :> Wheel {
            doc /* Narrow rim wheel with four lugbolts tightened to 10.0 N m. */
            attribute :>> rimWidth = 0.15;
            part :>> lugbolts : FrontLugbolt[4];
        }

        part def WideRimWheel :> Wheel {
            doc /* Wide rim wheel with six lugbolts tightened to 20.0 N m. */
            attribute :>> rimWidth = 0.25;
            part :>> lugbolts : RearLugbolt[6];
        }

        part def Axle {
            port driveIn : ~DrivePort;
            port leftMount : ~MountingPort;
            port rightMount : ~MountingPort;
        }

        part def Transmission {
            port driveIn : ~DrivePort;
            port driveOut : DrivePort;
            flow internalTorque of DriveTorque
                from driveIn.torque to driveOut.torque;
        }

        part def Vehicle {
            attribute mass : MassValue;
            part frontAxle : Axle;
            part rearAxle : Axle;
            part wheels : Wheel[4];
        }
    }

    package Configurations {
        private import ScalarValues::*;
        private import ISQ::*;
        private import SI::*;
        private import Foundation::*;

        part def BaselineConfiguration :> Vehicle {
            doc /* Configuration level 1: front narrow-rim and rear wide-rim wheels. */
            part frontLeftWheel : NarrowRimWheel subsets wheels;
            part frontRightWheel : NarrowRimWheel subsets wheels;
            part rearLeftWheel : WideRimWheel subsets wheels;
            part rearRightWheel : WideRimWheel subsets wheels;
        }

        part def HubConnectedConfiguration :> BaselineConfiguration {
            doc /* Configuration level 2: left and right axle ports mounted to wheel hubs. */
            interface frontLeftMount : MountingInterface
                connect frontAxle.leftMount to frontLeftWheel.hubMount;
            interface frontRightMount : MountingInterface
                connect frontAxle.rightMount to frontRightWheel.hubMount;
            interface rearLeftMount : MountingInterface
                connect rearAxle.leftMount to rearLeftWheel.hubMount;
            interface rearRightMount : MountingInterface
                connect rearAxle.rightMount to rearRightWheel.hubMount;
        }

        part def DrivetrainConfiguration :> HubConnectedConfiguration {
            doc /* Configuration level 3: transmission output drives the rear axle input. */
            part transmission : Transmission;
            connect transmission.driveOut to rearAxle.driveIn;
            flow rearDriveTorque of DriveTorque
                from transmission.driveOut.torque to rearAxle.driveIn.torque;
        }
    }

    package Individuals {
        private import ScalarValues::*;
        private import ISQ::*;
        private import SI::*;
        private import Foundation::*;
        private import Configurations::*;

        attribute t0 : Real = 0.0;
        attribute t1 : Real = 1.0;

        assert constraint timeOrder {
            t0 < t1
        }

        individual def VehicleIndividual :> DrivetrainConfiguration;
        individual def AxleIndividual :> Axle;
        individual def WheelIndividual :> NarrowRimWheel;

        individual def VehicleLifetime :> VehicleIndividual {
            attribute startTime : Real;
            attribute endTime : Real;
        }

        individual def VehicleSnapshot :> VehicleIndividual {
            attribute timeIndex : Real;
        }

        individual frontAxleUnit : AxleIndividual;
        individual rearAxleUnit : AxleIndividual;
        individual trackedWheelUnit : WheelIndividual;
        individual spareWheelUnit : WheelIndividual;

        individual vehicle1800 : VehicleIndividual {
            doc /* 1800 kg vehicle individual tracked across snapshots t0 and t1. */
            attribute :>> mass = 1800 [kg];

            bind frontAxle = frontAxleUnit;
            bind rearAxle = rearAxleUnit;

            timeslice lifetime : VehicleLifetime {
                doc /* Lifetime timeslice joining the t0 and t1 snapshots. */
                attribute :>> startTime = t0;
                attribute :>> endTime = t1;
            }

            snapshot atT0 : VehicleSnapshot {
                doc /* At t0 the tracked wheel individual is the front-left wheel. */
                attribute :>> timeIndex = t0;
                bind frontLeftWheel = trackedWheelUnit;
            }

            snapshot atT1 : VehicleSnapshot {
                doc /* At t1 the same wheel individual is the front-right wheel. */
                attribute :>> timeIndex = t1;
                bind frontRightWheel = trackedWheelUnit;
            }

            assert constraint lifetimeSpan {
                lifetime.startTime <= atT0.timeIndex and atT1.timeIndex <= lifetime.endTime
            }

            assert constraint snapshotSequence {
                atT0.timeIndex < atT1.timeIndex
            }
        }

        individual vehicle1700 : VehicleIndividual {
            doc /* 1700 kg vehicle individual. */
            attribute :>> mass = 1700 [kg];
            bind frontLeftWheel = spareWheelUnit;
        }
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
    "error_count_original": 96,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 96,
    "errors_after_import": 96,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'to' expecting ','",
        "count": 4,
        "lines": [
          460,
          466,
          472,
          478
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'frontAxle'",
        "count": 2,
        "lines": [
          460,
          466
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '.'",
        "count": 8,
        "lines": [
          460,
          466,
          472,
          478
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input ','",
        "count": 4,
        "lines": [
          460,
          466,
          472,
          478
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'to'",
        "count": 4,
        "lines": [
          460,
          466,
          472,
          478
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input ')'",
        "count": 4,
        "lines": [
          460,
          466,
          472,
          478
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'rearAxle'",
        "count": 2,
        "lines": [
          472,
          478
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at '}'",
        "count": 1,
        "lines": [
          481
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'tighteningTorquePerBolt'.",
        "count": 4,
        "lines": [
          480,
          474,
          468,
          462
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'lugBoltCount'.",
        "count": 4,
        "lines": [
          479,
          473,
          467,
          461
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'wheel'.",
        "count": 1,
        "lines": [
          354
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'axle'.",
        "count": 2,
        "lines": [
          354,
          357
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'carriedWheel'.",
        "count": 1,
        "lines": [
          355
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'inputTorque'.",
        "count": 1,
        "lines": [
          402
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'hubSide'.",
        "count": 4,
        "lines": [
          460,
          466,
          472,
          478
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'MountingInterface'.",
        "count": 2,
        "lines": [
          471,
          477
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'N'.",
        "count": 2,
        "lines": [
          474,
          480
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'm'.",
        "count": 2,
        "lines": [
          474,
          480
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must have at least two related elements",
        "count": 15,
        "lines": [
          301,
          302,
          303,
          321,
          322,
          323,
          324,
          353,
          354,
          357,
          358,
          459,
          465,
          471,
          477
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cannot identify flow end (use dot notation)",
        "count": 11,
        "lines": [
          301,
          302,
          303,
          321,
          322,
          323,
          324,
          353,
          354,
          357,
          358
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 6,
        "lines": [
          315,
          338,
          341,
          345,
          346,
          399
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'self' from DataValue, Part",
        "count": 5,
        "lines": [
          315,
          338,
          341,
          345,
          346
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An enumeration attribute cannot have more than one type.",
        "count": 3,
        "lines": [
          338,
          341,
          345
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'self' from DataValue, Item",
        "count": 1,
        "lines": [
          399
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'frontAxle' from BaselineConfiguration",
        "count": 1,
        "lines": [
          460
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'frontLeftWheel' from BaselineConfiguration",
        "count": 1,
        "lines": [
          460
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cannot override a binding feature value",
        "count": 1,
        "lines": [
          457
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A package-level feature cannot be redefined",
        "count": 6,
        "lines": [
          467,
          468,
          473,
          474,
          479,
          480
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An interface must be typed by interface definitions.",
        "count": 2,
        "lines": [
          471,
          477
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Should be a measurement reference (unit).",
        "count": 2,
        "lines": [
          474,
          480
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 4,
        "lines": [
          474,
          480
        ]
      }
    ]
  },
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

## blind_005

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
package TradeStudySpec {
    private import ScalarValues::*;

    part def Engine;

    attribute def MaximizeObjective;

    function def EvaluationFunction {
        input candidate : Engine;
        return score : Real;
    }

    function def EngineEvaluationFunction : EvaluationFunction {
        input candidate : Engine;
        return score : Real;
    }

    analysis def TradeStudy {
        doc /* Trade study that selects the highest-scoring Engine alternative. */
        subject alternatives : Engine[1..*];
        attribute objective : MaximizeObjective;
        function evaluationFunction : EvaluationFunction;
        return selected : Engine;
    }

    part contextNode {
        part engine1 : Engine;
        part engine2 : Engine;

        analysis engineTradeStudy : TradeStudy {
            subject alternatives : Engine[1..*] = (engine1, engine2);
            attribute objective : MaximizeObjective;
            function evaluationFunction : EngineEvaluationFunction;
            return selected : Engine;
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
    "message": "no viable alternative at input 'def'",
    "count": 2,
    "lines": [
      8,
      13
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'candidate'",
    "count": 2,
    "lines": [
      9,
      14
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'return' expecting '}'",
    "count": 2,
    "lines": [
      10,
      15
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at '}'",
    "count": 1,
    "lines": [
      16
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'EvaluationFunction'.",
    "count": 1,
    "lines": [
      13
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Engine'.",
    "count": 1,
    "lines": [
      14
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Real'.",
    "count": 1,
    "lines": [
      15
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 3,
    "lines": [
      13,
      14,
      15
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
        "message": "no viable alternative at input 'def'",
        "count": 2,
        "lines": [
          8,
          13
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'candidate'",
        "count": 2,
        "lines": [
          9,
          14
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'return' expecting '}'",
        "count": 2,
        "lines": [
          10,
          15
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at '}'",
        "count": 1,
        "lines": [
          16
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'EvaluationFunction'.",
        "count": 1,
        "lines": [
          13
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Engine'.",
        "count": 1,
        "lines": [
          14
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Real'.",
        "count": 1,
        "lines": [
          15
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 3,
        "lines": [
          13,
          14,
          15
        ]
      }
    ]
  }
]
```

## blind_006

### Requirement

This behavioral state machine specification defines the operating modes and event-driven transitions of a stopwatch controller. Three signal action types serve as transition triggers: a vehicle start signal, a vehicle on signal, and a vehicle off signal. The state machine encompasses four named operational states: ready, running, paused, and stopped.

Upon entry, the stopwatch immediately enters the ready state. Receiving the vehicle start signal triggers a transition from ready to the running state. While running, a vehicle on signal transitions the controller to the stopped state, whereas a vehicle off signal transitions it to the paused state. From the paused mode, receiving a vehicle off signal can either resume operation by transitioning back to running or advance to the stopped state. Finally, from the stopped state, a vehicle off signal triggers the transition to completion.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 4,
  "usages": 36,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 5,
  "transitions": 6,
  "actions": 3,
  "requirements": 0,
  "constraints": 0,
  "attributes": 0
}
```

### Reference model

```sysml
package StopWatchStates {
     state def StopWatch {
 
          entry;
              then ready;
     
          action def VehicleStartSignal;
          action def VehicleOnSignal;
          action def VehicleOffSignal;
     
          state ready;
          
          transition ready_to_running
               first ready
               accept VehicleStartSignal
               then running;
      
          state running;
      
          transition running_to_stopped
               first running
               accept VehicleOnSignal
               then stopped;
      
          transition running_to_paused
               first running
               accept VehicleOffSignal
               then paused;
       
          state paused;

          transition paused_to_running
               first paused
               accept VehicleOffSignal
               then running;
          transition paused_to_stop
               first paused
               accept VehicleOffSignal
               then stopped;
   
          state stopped;

          transition stopped_to_ready
               first stopped
               accept VehicleOffSignal
               then done;
       
     }
}

```

### Generated round 1 (valid=False)

```sysml
package StopwatchController {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import NumericalFunctions::*;
    import Time::*;

    signal def VehicleStartSignal;
    signal def VehicleOnSignal;
    signal def VehicleOffSignal;

    state def StopwatchStateMachine {
        accept vehicleStartSignal : VehicleStartSignal;
        accept vehicleOnSignal : VehicleOnSignal;
        accept vehicleOffSignal : VehicleOffSignal;

        state ready;
        state running;
        state paused;
        state stopped;
        state final;

        transition first then ready;

        transition readyToRunning
            from ready
            then running
            trigger vehicleStartSignal;

        transition runningToStoppedOn
            from running
            then stopped
            trigger vehicleOnSignal;

        transition runningToPausedOff
            from running
            then paused
            trigger vehicleOffSignal;

        transition pausedToRunningOff
            from paused
            then running
            trigger vehicleOffSignal;

        transition pausedToStoppedOff
            from paused
            then stopped
            trigger vehicleOffSignal;

        transition stoppedToCompleteOff
            from stopped
            then final
            trigger vehicleOffSignal;
    }

    part def StopwatchControllerDef {
        state operationalMode : StopwatchStateMachine;
    }

    part stopwatchController : StopwatchControllerDef;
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
    "message": "no viable alternative at input 'def'",
    "count": 3,
    "lines": [
      8,
      9,
      10
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'accept'",
    "count": 1,
    "lines": [
      13
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing '}' at 'vehicleStartSignal'",
    "count": 1,
    "lines": [
      13
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at 'accept'",
    "count": 1,
    "lines": [
      14
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 3,
    "lines": [
      8,
      9,
      10
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 1,
    "lines": [
      13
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
        "message": "no viable alternative at input 'def'",
        "count": 3,
        "lines": [
          8,
          9,
          10
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'accept'",
        "count": 1,
        "lines": [
          13
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing '}' at 'vehicleStartSignal'",
        "count": 1,
        "lines": [
          13
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at 'accept'",
        "count": 1,
        "lines": [
          14
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 3,
        "lines": [
          8,
          9,
          10
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 1,
        "lines": [
          13
        ]
      }
    ]
  }
]
```

## blind_007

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
package VehicleGeometryPkg {
    private import ScalarValues::*;
    private import SI::*;

    part def CoordinateFrame {
        doc /* Right-handed 3D coordinate frame: +X forward, +Y left, +Z upward. */
        attribute x : Real = 0.0 [SI::mm];
        attribute y : Real = 0.0 [SI::mm];
        attribute z : Real = 0.0 [SI::mm];
        attribute roll : Real = 0.0 [SI::deg];
        attribute pitch : Real = 0.0 [SI::deg];
        attribute yaw : Real = 0.0 [SI::deg];
        ref parent : CoordinateFrame[0..1];
    }

    part def Chassis {
        doc /* Chassis is a 4800 x 1840 x 1350 mm rectangular box. */
        attribute length : Real = 4800.0 [SI::mm];
        attribute width : Real = 1840.0 [SI::mm];
        attribute height : Real = 1350.0 [SI::mm];
        part localFrame : CoordinateFrame;
    }

    part def LugBolt {
        doc /* Lug bolt is a cylinder of 14 mm radius and 40 mm height. */
        attribute radius : Real = 14.0 [SI::mm];
        attribute height : Real = 40.0 [SI::mm];
        attribute index : Integer = 1;
        attribute angle : Real = 0.0 [SI::deg];
        attribute placementRadius : Real = 60.0 [SI::mm];
        attribute axialOffset : Real = -8.0 [SI::mm];
        part localFrame : CoordinateFrame;
    }

    constraint def BoltPatternConstraint {
        in boltCount : Integer;
        in angleStep : Real;
        in placementRadius : Real;
        in axialOffset : Real;
        in fullCircle : Real;
        (boltCount >= 1) and (boltCount <= 5) and
        (angleStep == 72.0) and
        (fullCircle == 360.0) and
        (placementRadius == 60.0) and
        (axialOffset == -8.0)
    }

    part def Wheel {
        doc /* Wheel is a 220 mm wide cylinder; radius = half of 22 in rim + 110 mm tire height. */
        attribute width : Real = 220.0 [SI::mm];
        attribute rimDiameter : Real = (22.0 * 25.4) [SI::mm];
        attribute tireHeight : Real = 110.0 [SI::mm];
        attribute radius : Real = rimDiameter / 2.0 + tireHeight;
        part localFrame : CoordinateFrame;
        part lugBolts[1..5] : LugBolt;

        constraint lugPattern : BoltPatternConstraint {
            in boltCount = lugBolts->size();
            in angleStep = 72.0 [SI::deg];
            in placementRadius = 60.0 [SI::mm];
            in axialOffset = -8.0 [SI::mm];
            in fullCircle = 360.0 [SI::deg];
        }

        constraint lugPositions {
            lugBolts->forAll(bolt |
                bolt.angle == ((bolt.index - 1) * 72.0) and
                bolt.placementRadius == 60.0 and
                bolt.axialOffset == -8.0)
        }
    }

    part def Vehicle {
        doc /* Three-dimensional vehicle geometric assembly with nested coordinate frames. */
        part datum : CoordinateFrame;
        part chassis : Chassis;
        part chassisFrame : CoordinateFrame;

        part frontLeftWheel : Wheel;
        part frontRightWheel : Wheel;
        part rearLeftWheel : Wheel;
        part rearRightWheel : Wheel;

        part frontLeftWheelFrame : CoordinateFrame;
        part frontRightWheelFrame : CoordinateFrame;
        part rearLeftWheelFrame : CoordinateFrame;
        part rearRightWheelFrame : CoordinateFrame;

        constraint datumPlacement {
            (datum.x == 0.0) and
            (datum.y == 0.0) and
            (datum.z == 0.0) and
            (datum.roll == 0.0) and
            (datum.pitch == 0.0) and
            (datum.yaw == 0.0)
        }

        constraint chassisPlacement {
            (chassisFrame.x == -chassis.length / 2.0) and
            (chassisFrame.y == -chassis.width / 2.0) and
            (chassisFrame.z == 0.0) and
            (chassisFrame.roll == 0.0) and
            (chassisFrame.pitch == 0.0) and
            (chassisFrame.yaw == 0.0) and
            (chassisFrame.parent == datum) and
            (chassis.localFrame.parent == chassisFrame)
        }

        constraint frontLeftWheelPlacement {
            (frontLeftWheelFrame.x == 1670.0) and
            (frontLeftWheelFrame.y == 720.0) and
            (frontLeftWheelFrame.z == 80.0) and
            (frontLeftWheelFrame.roll == 90.0) and
            (frontLeftWheelFrame.pitch == 0.0) and
            (frontLeftWheelFrame.yaw == 0.0) and
            (frontLeftWheelFrame.parent == datum)
        }

        constraint frontRightWheelPlacement {
            (frontRightWheelFrame.x == 1670.0) and
            (frontRightWheelFrame.y == -720.0) and
            (frontRightWheelFrame.z == 80.0) and
            (frontRightWheelFrame.roll == 90.0) and
            (frontRightWheelFrame.pitch == 0.0) and
            (frontRightWheelFrame.yaw == 0.0) and
            (frontRightWheelFrame.parent == datum)
        }

        constraint rearLeftWheelPlacement {
            (rearLeftWheelFrame.x == -1820.0) and
            (rearLeftWheelFrame.y == 720.0) and
            (rearLeftWheelFrame.z == 80.0) and
            (rearLeftWheelFrame.roll == 90.0) and
            (rearLeftWheelFrame.pitch == 0.0) and
            (rearLeftWheelFrame.yaw == 0.0) and
            (rearLeftWheelFrame.parent == datum)
        }

        constraint rearRightWheelPlacement {
            (rearRightWheelFrame.x == -1820.0) and
            (rearRightWheelFrame.y == -720.0) and
            (rearRightWheelFrame.z == 80.0) and
            (rearRightWheelFrame.roll == 90.0) and
            (rearRightWheelFrame.pitch == 0.0) and
            (rearRightWheelFrame.yaw == 0.0) and
            (rearRightWheelFrame.parent == datum)
        }

        constraint frontLeftWheelMount {
            (frontLeftWheel.localFrame.x == frontLeftWheelFrame.x) and
            (frontLeftWheel.localFrame.y == frontLeftWheelFrame.y) and
            (frontLeftWheel.localFrame.z == frontLeftWheelFrame.z) and
            (frontLeftWheel.localFrame.roll == frontLeftWheelFrame.roll) and
            (frontLeftWheel.localFrame.pitch == frontLeftWheelFrame.pitch) and
            (frontLeftWheel.localFrame.yaw == frontLeftWheelFrame.yaw) and
            (frontLeftWheel.localFrame.parent == frontLeftWheelFrame)
        }

        constraint frontRightWheelMount {
            (frontRightWheel.localFrame.x == frontRightWheelFrame.x) and
            (frontRightWheel.localFrame.y == frontRightWheelFrame.y) and
            (frontRightWheel.localFrame.z == frontRightWheelFrame.z) and
            (frontRightWheel.localFrame.roll == frontRightWheelFrame.roll) and
            (frontRightWheel.localFrame.pitch == frontRightWheelFrame.pitch) and
            (frontRightWheel.localFrame.yaw == frontRightWheelFrame.yaw) and
            (frontRightWheel.localFrame.parent == frontRightWheelFrame)
        }

        constraint rearLeftWheelMount {
            (rearLeftWheel.localFrame.x == rearLeftWheelFrame.x) and
            (rearLeftWheel.localFrame.y == rearLeftWheelFrame.y) and
            (rearLeftWheel.localFrame.z == rearLeftWheelFrame.z) and
            (rearLeftWheel.localFrame.roll == rearLeftWheelFrame.roll) and
            (rearLeftWheel.localFrame.pitch == rearLeftWheelFrame.pitch) and
            (rearLeftWheel.localFrame.yaw == rearLeftWheelFrame.yaw) and
            (rearLeftWheel.localFrame.parent == rearLeftWheelFrame)
        }

        constraint rearRightWheelMount {
            (rearRightWheel.localFrame.x == rearRightWheelFrame.x) and
            (rearRightWheel.localFrame.y == rearRightWheelFrame.y) and
            (rearRightWheel.localFrame.z == rearRightWheelFrame.z) and
            (rearRightWheel.localFrame.roll == rearRightWheelFrame.roll) and
            (rearRightWheel.localFrame.pitch == rearRightWheelFrame.pitch) and
            (rearRightWheel.localFrame.yaw == rearRightWheelFrame.yaw) and
            (rearRightWheel.localFrame.parent == rearRightWheelFrame)
        }
    }

    part vehicleInstance : Vehicle;
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'SI::deg'.",
    "count": 6,
    "lines": [
      10,
      11,
      12,
      29,
      59,
      62
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'size'.",
    "count": 1,
    "lines": [
      58
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'forAll'.",
    "count": 1,
    "lines": [
      66
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'bolt'.",
    "count": 5,
    "lines": [
      66,
      67,
      68,
      69
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'angle'.",
    "count": 1,
    "lines": [
      67
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'index'.",
    "count": 1,
    "lines": [
      67
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'placementRadius'.",
    "count": 1,
    "lines": [
      68
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'axialOffset'.",
    "count": 1,
    "lines": [
      69
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Should be a measurement reference (unit).",
    "count": 6,
    "lines": [
      10,
      11,
      12,
      29,
      59,
      62
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 11,
    "lines": [
      10,
      11,
      12,
      29,
      59,
      62,
      66,
      67,
      68,
      69
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must invoke a behavior or a behavioral feature",
    "count": 2,
    "lines": [
      58,
      66
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 19,
    "syntax_errors_present": false,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 19,
    "errors_after_import": 19,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'SI::deg'.",
        "count": 6,
        "lines": [
          10,
          11,
          12,
          29,
          59,
          62
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'size'.",
        "count": 1,
        "lines": [
          58
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'forAll'.",
        "count": 1,
        "lines": [
          66
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'bolt'.",
        "count": 5,
        "lines": [
          66,
          67,
          68,
          69
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'angle'.",
        "count": 1,
        "lines": [
          67
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'index'.",
        "count": 1,
        "lines": [
          67
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'placementRadius'.",
        "count": 1,
        "lines": [
          68
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'axialOffset'.",
        "count": 1,
        "lines": [
          69
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Should be a measurement reference (unit).",
        "count": 6,
        "lines": [
          10,
          11,
          12,
          29,
          59,
          62
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 11,
        "lines": [
          10,
          11,
          12,
          29,
          59,
          62,
          66,
          67,
          68,
          69
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must invoke a behavior or a behavioral feature",
        "count": 2,
        "lines": [
          58,
          66
        ]
      }
    ]
  }
]
```

## blind_008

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

### Generated round 1 (valid=False)

```sysml
package VehicleProductLineVariability {
    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import NumericalFunctions::*;

    item def Torque {
        attribute value : TorqueValue;
        attribute angularVelocity : AngularVelocityValue;
    }

    enum def TransmissionKind {
        manual;
        automatic;
    }

    enum def TorqueActionKind {
        fourCylinderMatching;
        sixCylinderMatching;
    }

    port def AutomotiveInterface {
        out torqueOut : Torque;
        in torqueIn : Torque;
        attribute interfaceDiameter : LengthValue;
    }

    interface def PowertrainInterface {
        end port engineSide : AutomotiveInterface;
        end port transmissionSide : ~AutomotiveInterface;
    }

    action def GenerateTorque {
        out generatedTorque : Torque;
    }

    action def AmplifyTorque {
        in inputTorque : Torque;
        out amplifiedTorque : Torque;
    }

    part def Cylinder {
        attribute diameter : LengthValue;
    }

    part def Engine {
        attribute cylinderCount : Integer;
        attribute nominalCylinderDiameter : LengthValue;
        attribute torqueActionKind : TorqueActionKind;
        port automotiveInterface : AutomotiveInterface;
        part cylinders : Cylinder[2..*];
        action generateTorque : GenerateTorque;
    }

    part def FourCylinderEngine :> Engine {
        attribute :>> cylinderCount = 4;
        attribute :>> nominalCylinderDiameter = 80 [mm];
        attribute :>> torqueActionKind = TorqueActionKind::fourCylinderMatching;
        part :>> cylinders : Cylinder[4];
    }

    part def SixCylinderEngine :> Engine {
        attribute :>> cylinderCount = 6;
        attribute :>> nominalCylinderDiameter = 75 [mm];
        attribute :>> torqueActionKind = TorqueActionKind::sixCylinderMatching;
        part :>> cylinders : Cylinder[6];
    }

    part def Transmission {
        attribute kind : TransmissionKind;
        attribute torqueActionKind : TorqueActionKind;
        port automotiveInterface : ~AutomotiveInterface;
        action amplifyTorque : AmplifyTorque;
    }

    part def ManualTransmission :> Transmission {
        attribute :>> kind = TransmissionKind::manual;
        attribute :>> torqueActionKind = TorqueActionKind::fourCylinderMatching;
    }

    part def AutomaticTransmission :> Transmission {
        attribute :>> kind = TransmissionKind::automatic;
        attribute :>> torqueActionKind = TorqueActionKind::sixCylinderMatching;
    }

    part def Sunroof;

    part def Vehicle {
        part engine : Engine[1];
        part transmission : Transmission[1];
        part sunroof : Sunroof[0..1];

        interface powertrainInterface : PowertrainInterface
            connect engine.automotiveInterface to transmission.automotiveInterface;

        connect engine.automotiveInterface to transmission.automotiveInterface;

        flow of Torque from engine.automotiveInterface.torqueOut
            to transmission.automotiveInterface.torqueOut;

        action providePower {
            action generate : GenerateTorque;
            action amplify : AmplifyTorque;
            first generate then amplify;
            flow of Torque from generate.generatedTorque to amplify.inputTorque;
        }
    }

    part def SupersetVehicle :> Vehicle {
        variation part :>> engine : Engine {
            variant part fourCylinder : FourCylinderEngine;
            variant part sixCylinder : SixCylinderEngine;
        }

        variation part :>> transmission : Transmission {
            variant part manual : ManualTransmission;
            variant part automatic : AutomaticTransmission;
        }

        variation part :>> sunroof : Sunroof[0..1] {
            variant part included : Sunroof[1];
            variant part omitted : Sunroof[0..0];
        }
    }

    constraint def FourCylinderManualCompatibility {
        in vehicle : Vehicle;
        (vehicle.engine.cylinderCount == 4) == (vehicle.transmission.kind == TransmissionKind::manual);
        vehicle.engine.cylinderCount == 4 implies
            vehicle.engine.torqueActionKind == vehicle.transmission.torqueActionKind;
        vehicle.engine.cylinderCount == 4 implies
            vehicle.engine.automotiveInterface.interfaceDiameter == vehicle.engine.nominalCylinderDiameter;
    }

    constraint def SixCylinderAutomaticCompatibility {
        in vehicle : Vehicle;
        (vehicle.engine.cylinderCount == 6) == (vehicle.transmission.kind == TransmissionKind::automatic);
        vehicle.engine.cylinderCount == 6 implies
            vehicle.engine.torqueActionKind == vehicle.transmission.torqueActionKind;
        vehicle.engine.cylinderCount == 6 implies
            vehicle.engine.automotiveInterface.interfaceDiameter == vehicle.engine.nominalCylinderDiameter;
    }

    requirement def FourCylinderManualCompatibilityRequirement {
        subject vehicle : Vehicle;
        assume constraint {
            vehicle.engine.cylinderCount == 4;
        }
        require constraint {
            vehicle.transmission.kind == TransmissionKind::manual;
        }
        require constraint {
            vehicle.engine.torqueActionKind == vehicle.transmission.torqueActionKind;
        }
        require constraint {
            vehicle.engine.automotiveInterface.interfaceDiameter == vehicle.engine.nominalCylinderDiameter;
        }
    }

    requirement def SixCylinderAutomaticCompatibilityRequirement {
        subject vehicle : Vehicle;
        assume constraint {
            vehicle.engine.cylinderCount == 6;
        }
        require constraint {
            vehicle.transmission.kind == TransmissionKind::automatic;
        }
        require constraint {
            vehicle.engine.torqueActionKind == vehicle.transmission.torqueActionKind;
        }
        require constraint {
            vehicle.engine.automotiveInterface.interfaceDiameter == vehicle.engine.nominalCylinderDiameter;
        }
    }

    requirement def SunroofOptionalityRequirement {
        subject vehicle : Vehicle;
        require constraint {
            vehicle.sunroof->size() <= 1;
        }
    }

    part def ConcreteFourCylinderVehicle :> Vehicle {
        part :>> engine : FourCylinderEngine;
        part :>> transmission : ManualTransmission;
        part :>> sunroof : Sunroof[0..0];

        action :>> providePower {
            action :>> generate : GenerateTorque;
            action :>> amplify : AmplifyTorque;
            first generate then amplify;
            flow of Torque from generate.generatedTorque to amplify.inputTorque;
        }
    }

    part fourCylinderVehicle : ConcreteFourCylinderVehicle;

    requirement fourCylinderManualCompatibility : FourCylinderManualCompatibilityRequirement {
        subject vehicle = fourCylinderVehicle;
    }

    requirement sixCylinderAutomaticCompatibility : SixCylinderAutomaticCompatibilityRequirement;

    requirement sunroofOptionality : SunroofOptionalityRequirement {
        subject vehicle = fourCylinderVehicle;
    }

    satisfy fourCylinderManualCompatibility by fourCylinderVehicle;
    satisfy sunroofOptionality by fourCylinderVehicle;

    assert constraint fourCylinderCompatibilityAssertion : FourCylinderManualCompatibility {
        vehicle = fourCylinderVehicle;
    }

    assert constraint sixCylinderCompatibilityAssertion : SixCylinderAutomaticCompatibility;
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
    "count": 4,
    "lines": [
      2,
      3,
      4,
      5
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input ';' expecting '}'",
    "count": 1,
    "lines": [
      128
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '.'",
    "count": 13,
    "lines": [
      129,
      130,
      131,
      132
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '=='",
    "count": 4,
    "lines": [
      129,
      130,
      131,
      132
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at '}'",
    "count": 1,
    "lines": [
      133
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'TorqueValue'.",
    "count": 1,
    "lines": [
      8
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'AngularVelocityValue'.",
    "count": 1,
    "lines": [
      9
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'LengthValue'.",
    "count": 3,
    "lines": [
      25,
      43,
      48
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Integer'.",
    "count": 1,
    "lines": [
      47
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'mm'.",
    "count": 2,
    "lines": [
      57,
      64
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 15,
    "lines": [
      129,
      130,
      131,
      132
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 10,
    "lines": [
      8,
      9,
      25,
      43,
      47,
      48,
      56,
      57,
      63,
      64
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Should be a measurement reference (unit).",
    "count": 2,
    "lines": [
      57,
      64
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 2,
    "lines": [
      57,
      64
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 42,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 42,
    "errors_after_import": 42,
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
        "count": 4,
        "lines": [
          2,
          3,
          4,
          5
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input ';' expecting '}'",
        "count": 1,
        "lines": [
          128
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '.'",
        "count": 13,
        "lines": [
          129,
          130,
          131,
          132
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '=='",
        "count": 4,
        "lines": [
          129,
          130,
          131,
          132
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at '}'",
        "count": 1,
        "lines": [
          133
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'TorqueValue'.",
        "count": 1,
        "lines": [
          8
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'AngularVelocityValue'.",
        "count": 1,
        "lines": [
          9
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'LengthValue'.",
        "count": 3,
        "lines": [
          25,
          43,
          48
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Integer'.",
        "count": 1,
        "lines": [
          47
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'mm'.",
        "count": 2,
        "lines": [
          57,
          64
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 15,
        "lines": [
          129,
          130,
          131,
          132
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 10,
        "lines": [
          8,
          9,
          25,
          43,
          47,
          48,
          56,
          57,
          63,
          64
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Should be a measurement reference (unit).",
        "count": 2,
        "lines": [
          57,
          64
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 2,
        "lines": [
          57,
          64
        ]
      }
    ]
  }
]
```

## blind_009

### Requirement

The DecisionTest specification defines a conditional branching workflow governing action execution sequences and guarded state transitions based on a numerical attribute x initialized to 1. The primary decision node, named test x, evaluates x to trigger one of three execution modes: transitioning to action A1 when x equals 1, transitioning to action A2 when x exceeds 1, or defaulting to action A3 otherwise.

A subsequent decision node D specifies explicit boolean branches directing true outcomes to step A1 and false outcomes to step A2. To model ongoing control transitions across operations, a public guarded transition S routes execution from action A1 to action A2 whenever x equals 0, while a private guarded transition starting from action A3 routes execution back to decision node test x whenever x remains strictly greater than 0.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 1,
  "usages": 26,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 7,
  "actions": 4,
  "requirements": 0,
  "constraints": 0,
  "attributes": 1
}
```

### Reference model

```sysml
action def DecisionTest {
	attribute x = 1;
	
	decide 'test x';
	if x == 1 then A1; 
	if x > 1 then A2;
	else A3; 
	
	then decide D; 
	if true then A1;
	if false then A2;
	
	action A1;
	action A2;
	action A3;
	
	public succession S first A1 
		if x == 0 then A2;
		
	private first A3;
		if x > 0 then 'test x';
}
```

### Generated round 1 (valid=False)

```sysml
package DecisionTest {
  import ScalarValues::*;
  import ISQ::*;
  import SI::*;
  import NumericalFunctions::*;

  attribute x : ScalarValues::Real [1] = 1.0;
  attribute booleanBranch : ScalarValues::Boolean [1] = false;

  item def BranchToken;
  item def TrueToken :> BranchToken;
  item def FalseToken :> BranchToken;
  item def EqualOneToken :> BranchToken;
  item def GreaterThanOneToken :> BranchToken;
  item def DefaultToken :> BranchToken;

  action def A1Def {
    in x : ScalarValues::Real;
  }

  action def A2Def {
    in x : ScalarValues::Real;
  }

  action def A3Def {
    in x : ScalarValues::Real;
  }

  action def EvaluateTestX {
    in x : ScalarValues::Real;
    out equalBranch : EqualOneToken;
    out greaterBranch : GreaterThanOneToken;
    out defaultBranch : DefaultToken;
  }

  action def EvaluateD {
    in b : ScalarValues::Boolean;
    out trueBranch : TrueToken;
    out falseBranch : FalseToken;
  }

  action def DecisionTestWorkflow {
    first {
      decision test_x {
        if (x == 1.0) then action A1 : A1Def { in x = DecisionTest::x; }
        else if (x > 1.0) then action A2 : A2Def { in x = DecisionTest::x; }
        else action A3 : A3Def { in x = DecisionTest::x; }
      }
      then decision D {
        if (booleanBranch == true) then action A1 : A1Def { in x = DecisionTest::x; }
        else action A2 : A2Def { in x = DecisionTest::x; }
      }
    }
  }

  state def DecisionTestStateMachine {
    initial state Initial;

    state test_x {
      entry action evalTestX : EvaluateTestX {
        in x = DecisionTest::x;
      }
    }

    state A1 {
      entry action a1 : A1Def {
        in x = DecisionTest::x;
      }
    }

    state A2 {
      entry action a2 : A2Def {
        in x = DecisionTest::x;
      }
    }

    state A3 {
      entry action a3 : A3Def {
        in x = DecisionTest::x;
      }
    }

    transition initialToTestX from Initial to test_x;
    transition testXToA1 from test_x to A1 if (x == 1.0);
    transition testXToA2 from test_x to A2 if (x > 1.0);
    transition testXToA3 from test_x to A3 if (x < 1.0);

    public transition S from A1 to A2 if (x == 0.0);
    private transition T from A3 to test_x if (x > 0.0);
  }

  constraint def TotalCoverageConstraint {
    in x : ScalarValues::Real;
    constraint totalCoverage {
      (x == 1.0) or (x > 1.0) or (x < 1.0);
    }
  }

  constraint testXTotalCoverage : TotalCoverageConstraint {
    in x = DecisionTest::x;
  }

  constraint def BooleanCoverageConstraint {
    in b : ScalarValues::Boolean;
    constraint booleanCoverage {
      (b == true) or (b == false);
    }
  }

  constraint booleanTotalCoverage : BooleanCoverageConstraint {
    in b = DecisionTest::booleanBranch;
  }

  part def DecisionTestSystem {
    attribute x : ScalarValues::Real [1] = DecisionTest::x;
    attribute booleanBranch : ScalarValues::Boolean [1] = DecisionTest::booleanBranch;
    action decisionTestWorkflow : DecisionTestWorkflow;
    state decisionTestStateMachine : DecisionTestStateMachine;
  }

  part decisionTestSystem : DecisionTestSystem [1];

  requirement def DecisionTestRequirementDef {
    id : ScalarValues::String [1];
    subject : DecisionTestSystem [1];

    assume constraint XInitialValue {
      subject.x == 1.0;
    }

    require constraint TestXRequirement {
      (subject.x == 1.0) or (subject.x > 1.0) or (subject.x < 1.0);
    }

    require constraint DBranchRequirement {
      (subject.booleanBranch == true) or (subject.booleanBranch == false);
    }
  }

  requirement decisionTestRequirement : DecisionTestRequirementDef {
    id = "R1";
    subject = decisionTestSystem;
  }

  satisfy decisionTestRequirement by decisionTestSystem;
  verify decisionTestRequirement by testXTotalCoverage;
  verify decisionTestRequirement by booleanTotalCoverage;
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
    "count": 4,
    "lines": [
      2,
      3,
      4,
      5
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'first'",
    "count": 1,
    "lines": [
      43
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'test_x'",
    "count": 1,
    "lines": [
      44
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'if' expecting '}'",
    "count": 1,
    "lines": [
      45
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '=='",
    "count": 1,
    "lines": [
      45
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at 'else'",
    "count": 1,
    "lines": [
      46
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ScalarValues::Real'.",
    "count": 5,
    "lines": [
      7,
      18,
      22,
      26,
      30
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ScalarValues::Boolean'.",
    "count": 2,
    "lines": [
      8,
      37
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'DecisionTest::x'.",
    "count": 1,
    "lines": [
      45
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 2,
    "lines": [
      7,
      45
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 2,
    "lines": [
      7,
      8
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 6,
    "lines": [
      18,
      22,
      26,
      30,
      37,
      45
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 1,
    "lines": [
      45
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 26,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 26,
    "errors_after_import": 26,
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
        "count": 4,
        "lines": [
          2,
          3,
          4,
          5
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'first'",
        "count": 1,
        "lines": [
          43
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'test_x'",
        "count": 1,
        "lines": [
          44
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'if' expecting '}'",
        "count": 1,
        "lines": [
          45
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '=='",
        "count": 1,
        "lines": [
          45
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at 'else'",
        "count": 1,
        "lines": [
          46
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ScalarValues::Real'.",
        "count": 5,
        "lines": [
          7,
          18,
          22,
          26,
          30
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ScalarValues::Boolean'.",
        "count": 2,
        "lines": [
          8,
          37
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'DecisionTest::x'.",
        "count": 1,
        "lines": [
          45
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 2,
        "lines": [
          7,
          45
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 2,
        "lines": [
          7,
          8
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 6,
        "lines": [
          18,
          22,
          26,
          30,
          37,
          45
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 1,
        "lines": [
          45
        ]
      }
    ]
  }
]
```

## blind_010

### Requirement

The AllocationTest architecture defines a functional-to-physical mapping framework separating logical system elements from physical hardware assemblies. The logical domain structure Logical encapsulates a nested sub-part named component, whereas the physical domain structure Physical defines a two-level hierarchy consisting of an assembly that houses a lower-level element. Concrete instances l and p instantiate these respective logical and physical architectures, with physical instance p internally binding the logical component of l to its local assembly element.

To formalize cross-domain traceability, an abstract allocation relation A is refined into a typed mapping Logical_to_Physical connecting a logical endpoint of type Logical to a physical endpoint of type Physical. Two explicit allocation instances, allocation1 and allocation2, map logical instance l to physical instance p using positional and endpoint-qualified bindings, supplemented by a direct allocation from l.component to p.assembly.element.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 4,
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
package AllocationTest {
	part def Logical {
		part component;
	}
	
	part def Physical {
		part assembly {
			part element;
		}
	}
	
	part l : Logical {
		part :>> component;
	}
	part p : Physical {
		part :>> assembly {
			part :>> element;
		}
        allocate l.component to assembly.element;
	}
	
	allocation def A;
	
	allocation def Logical_to_Physical :> A {
		end logical : Logical;
		end physical : Physical;
	}
	
	allocation allocation1 : Logical_to_Physical allocate l to p;	
	allocation allocation2 : Logical_to_Physical allocate (
		logical ::> l,
		physical ::> p
	);

	allocate l.component to p.assembly.element;
}
```

### Generated round 1 (valid=False)

```sysml
package AllocationTest {

    part def Component;

    part def Logical {
        part component : Component;
    }

    part def Element;

    part def Assembly {
        part element : Element;
    }

    part def Physical {
        part assembly : Assembly;
    }

    part l : Logical;

    part p : Physical {
        allocation internalBinding connect l.component to assembly.element;
    }

    abstract allocation def A;

    allocation def Logical_to_Physical :> A {
        end logical : Logical;
        end physical : Physical;
    }

    allocation allocation1 : Logical_to_Physical (l, p);

    allocation allocation2 : Logical_to_Physical {
        end logical = l;
        end physical = p;
    }

    allocation directAllocation connect l.component to p.assembly.element;
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'connect'",
    "count": 2,
    "lines": [
      22,
      39
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '.'",
    "count": 5,
    "lines": [
      22,
      39
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'to'",
    "count": 2,
    "lines": [
      22,
      39
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '('",
    "count": 1,
    "lines": [
      32
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'l'",
    "count": 1,
    "lines": [
      32
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input ','",
    "count": 1,
    "lines": [
      32
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input ')'",
    "count": 1,
    "lines": [
      32
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 6,
    "lines": [
      19,
      21,
      32,
      39
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'assembly' from Physical",
    "count": 1,
    "lines": [
      22
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must have at least two related elements",
    "count": 4,
    "lines": [
      22,
      32,
      34,
      39
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'assembly' from Physical, p",
    "count": 2,
    "lines": [
      36
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 17,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 17,
    "errors_after_import": 17,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'connect'",
        "count": 2,
        "lines": [
          22,
          39
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '.'",
        "count": 5,
        "lines": [
          22,
          39
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'to'",
        "count": 2,
        "lines": [
          22,
          39
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '('",
        "count": 1,
        "lines": [
          32
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'l'",
        "count": 1,
        "lines": [
          32
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input ','",
        "count": 1,
        "lines": [
          32
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input ')'",
        "count": 1,
        "lines": [
          32
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 6,
        "lines": [
          19,
          21,
          32,
          39
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'assembly' from Physical",
        "count": 1,
        "lines": [
          22
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must have at least two related elements",
        "count": 4,
        "lines": [
          22,
          32,
          34,
          39
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'assembly' from Physical, p",
        "count": 2,
        "lines": [
          36
        ]
      }
    ]
  }
]
```

## blind_011

### Requirement

Define a ternary product-selection association model representing relationships among e-commerce domain entities: a shopping cart, a product, and a user account. Establish an n-ary relationship structure linking these three item types with explicit end multiplicities so that each product-selection relationship associates zero or one shopping cart, zero or more selected products, and exactly one account. Within each association role, constrain the participating shopping cart, selected product, and account instances to single-item multiplicity. Provide an equivalent variant of the same ternary association that assigns explicit role names to the three connection ends—identifying the cart end, the selected-products end, and the account end—while preserving identical entity types and cardinality bounds across all participating ends.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 5,
  "usages": 12,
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
package ProductSelection_N_ary_SysML {
	
	item def ShoppingCart;
	item def Product;
	item def Account;
	
	// User-specified connection defiation definition
	connection def ProductSelection {
		end [0..1] item cart: ShoppingCart[1];
		end [0..*] item selectedProduct: Product[1];
		end [1..1] item account : Account[1];
	}
	
	// Equivalent connection defiation definition with named end items.
	connection def ProductSelection1 {
		end inCart[0..1] item cart: ShoppingCart[1];
		end selectedProducts[0..*] item selectedProduct: Product[1];
		end withAccount[1..1] item account : Account[1];
	}
	
}
```

### Generated round 1 (valid=False)

```sysml
package TernaryProductSelectionAssociationModel {

    doc
    /*
     * Ternary (n-ary) product-selection association model for the e-commerce domain.
     * Variant A : ProductSelection                  - three anonymous association ends.
     * Variant B : ProductSelectionWithNamedRoles    - identical types/bounds, explicit role names
     *             (cart, selectedProducts, account).
     * End bounds : ShoppingCart [0..1], Product [0..*], UserAccount [1].
     * Role bounds: exactly one participating instance per role in a single link [1].
     */

    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import NumericalFunctions::*;
    import Time::*;

    // =====================================================================
    // 1. DOMAIN ENTITY ITEM TYPES (the three participating item types)
    // =====================================================================

    item def ShoppingCart {
        doc /* Shopping-cart entity: cart end of the ternary product-selection association. */
        attribute cartId : String;
        attribute currencyCode : String = "USD";
        attribute lineItemCount : Integer;
        attribute cartTotal : Real;
        attribute sessionDuration : ISQ::TimeValue;
    }

    item def Product {
        doc /* Product entity: selected-products end of the ternary product-selection association. */
        attribute productId : String;
        attribute productName : String;
        attribute unitPrice : Real;
        attribute currencyCode : String = "USD";
        attribute selectedQuantity : Integer;
        attribute shippingMass : ISQ::MassValue;
        attribute inStock : Boolean;
    }

    item def UserAccount {
        doc /* User-account entity: account end of the ternary product-selection association. */
        attribute accountId : String;
        attribute loginName : String;
        attribute isActive : Boolean;
        attribute loyaltyPoints : Integer;
    }

    item def ProductSelectionLink {
        doc /* Reified single ternary link: exactly one participant instance in each role. */
        attribute linkId : String;
        ref cartRole : ShoppingCart[1];
        ref selectedProductRole : Product[1];
        ref accountRole : UserAccount[1];
        attribute selectionTimestamp : ISQ::TimeValue;
    }

    // =====================================================================
    // 2. SIGNAL / EVENT PAYLOADS
    // =====================================================================

    item def AccountBound {
        attribute accountId : String;
    }
    item def CartBound {
        attribute cartId : String;
    }
    item def ProductAdded {
        attribute productId : String;
        attribute quantity : Integer;
    }
    item def SelectionCommitted {
        attribute linkId : String;
    }

    // =====================================================================
    // 3. CARDINALITY CONSTRAINT DEFINITIONS
    // =====================================================================

    constraint def EndCardinalityBounds {
        doc /* Association end bounds: cart 0..1, selected products 0..*, account exactly 1. */
        in cartCount : Integer;
        in selectedProductCount : Integer;
        in accountCount : Integer;
        cartCount >= 0 and cartCount <= 1 and
        selectedProductCount >= 0 and
        accountCount == 1
    }

    constraint def SingleItemPerRole {
        doc /* Within each association role the participating instance multiplicity is 1. */
        in cartRoleCount : Integer;
        in selectedProductRoleCount : Integer;
        in accountRoleCount : Integer;
        cartRoleCount == 1 and selectedProductRoleCount == 1 and accountRoleCount == 1
    }

    // =====================================================================
    // 4. VARIANT A - TERNARY ASSOCIATION WITH ANONYMOUS ENDS
    // =====================================================================

    association def ProductSelection {
        doc
        /*
         * n-ary relationship linking ShoppingCart, Product and UserAccount.
         * Anonymous ends carry the association cardinalities 0..1, 0..* and 1.
         */

        end : ShoppingCart[0..1];   // shopping-cart end
        end : Product[0..*];        // selected-products end
        end : UserAccount[1];       // account end

        // Single-item multiplicity inside each association role.
        ref cartRole : ShoppingCart[1];
        ref selectedProductRole : Product[1];
        ref accountRole : UserAccount[1];

        attribute cartRoleInstances : Integer = 1;
        attribute selectedProductRoleInstances : Integer = 1;
        attribute accountRoleInstances : Integer = 1;

        assert constraint roleSingleton : SingleItemPerRole {
            in cartRoleCount = cartRoleInstances;
            in selectedProductRoleCount = selectedProductRoleInstances;
            in accountRoleCount = accountRoleInstances;
        }
    }

    // =====================================================================
    // 5. VARIANT B - EQUIVALENT TERNARY ASSOCIATION WITH NAMED ROLE ENDS
    // =====================================================================

    association def ProductSelectionWithNamedRoles {
        doc
        /*
         * Equivalent variant of ProductSelection with explicit role names on the
         * three connection ends; identical entity types and identical bounds.
         */

        end cart : ShoppingCart[0..1];
        end selectedProducts : Product[0..*];
        end account : UserAccount[1];

        // Single-item multiplicity inside each named association role.
        ref cartRole : ShoppingCart[1];
        ref selectedProductRole : Product[1];
        ref accountRole : UserAccount[1];

        attribute cartRoleInstances : Integer = 1;
        attribute selectedProductRoleInstances : Integer = 1;
        attribute accountRoleInstances : Integer = 1;

        assert constraint roleSingleton : SingleItemPerRole {
            in cartRoleCount = cartRoleInstances;
            in selectedProductRoleCount = selectedProductRoleInstances;
            in accountRoleCount = accountRoleInstances;
        }
    }

    dependency namedRoleEquivalence
        from ProductSelectionWithNamedRoles
        to ProductSelection {
        doc /* Variant B is the role-named equivalent of the anonymous-end ternary association. */
    }

    // =====================================================================
    // 6. PORTS, INTERFACE AND ITEM FLOWS
    // =====================================================================

    port def ProductSelectionPort {
        out item accountContext : UserAccount[1];
        out item productChoice : Product[0..*];
        in item cartContext : ShoppingCart[0..1];
    }

    interface def ProductSelectionInterface {
        end clientEnd : ProductSelectionPort;
        end serviceEnd : ~ProductSelectionPort;

        flow from clientEnd.accountContext to serviceEnd.accountContext;
        flow from clientEnd.productChoice to serviceEnd.productChoice;
        flow from serviceEnd.cartContext to clientEnd.cartContext;
    }

    part def StorefrontClient {
        port selectionRequest : ProductSelectionPort;
        item account : UserAccount[1];
        item chosenProducts : Product[0..*];
        item activeCart : ShoppingCart[0..1];
    }

    part def ProductSelectionService {
        port selectionProvide : ~ProductSelectionPort;
        item managedCart : ShoppingCart[0..1];
        item catalogProducts : Product[0..*];
        item registeredAccount : UserAccount[1];

        connection serviceSelection : ProductSelectionWithNamedRoles
            connect (managedCart, catalogProducts, registeredAccount);
    }

    // =====================================================================
    // 7. BEHAVIOR - SELECTION ACTION WITH ITEM FLOWS AND SUCCESSIONS
    // =====================================================================

    action def SelectProduct {
        in item account : UserAccount[1];
        in item cart : ShoppingCart[0..1];
        in item product : Product[0..*];
        out item selection : ProductSelectionLink[1];

        action resolveCart {
            in item acct : UserAccount[1];
            out item resolvedCart : ShoppingCart[0..1];
        }

        action addProduct {
            in item targetCart : ShoppingCart[0..1];
            in item chosen : Product[0..*];
            out item updatedCart : ShoppingCart[0..1];
            out item added : Product[1];
        }

        action recordSelection {
            in item finalCart : ShoppingCart[0..1];
            in item selected : Product[1];
            in item owner : UserAccount[1];
            out item link : ProductSelectionLink[1];
        }

        flow from account to resolveCart.acct;
        flow from resolveCart.resolvedCart to addProduct.targetCart;
        flow from product to addProduct.chosen;
        flow from addProduct.updatedCart to recordSelection.finalCart;
        flow from addProduct.added to recordSelection.selected;
        flow from account to recordSelection.owner;
        flow from recordSelection.link to selection;

        first start;
        then resolveCart;
        then addProduct;
        then recordSelection;
        then done;
    }

    action def VerifySelectionCardinality {
        in item link : ProductSelectionLink[1];
        in attribute cartEndCount : Integer;
        in attribute productEndCount : Integer;
        in attribute accountEndCount : Integer;
        out attribute verdict : Boolean;

        action checkEndBounds {
            in attribute carts : Integer;
            in attribute products : Integer;
            in attribute accounts : Integer;
            assert constraint bounds : EndCardinalityBounds {
                in cartCount = carts;
                in selectedProductCount = products;
                in accountCount = accounts;
            }
        }

        action checkRoleSingletons {
            in item checkedLink : ProductSelectionLink[1];
            assert constraint roles : SingleItemPerRole {
                in cartRoleCount = 1;
                in selectedProductRoleCount = 1;
                in accountRoleCount = 1;
            }
        }

        action reportVerdict;

        flow from cartEndCount to checkEndBounds.carts;
        flow from productEndCount to checkEndBounds.products;
        flow from accountEndCount to checkEndBounds.accounts;
        flow from link to checkRoleSingletons.checkedLink;

        first start;
        then checkEndBounds;
        then checkRoleSingletons;
        then reportVerdict;
        then done;
    }

    // =====================================================================
    // 8. STATE MACHINE - LIFECYCLE OF A TERNARY SELECTION LINK
    // =====================================================================

    state def SelectionLifecycle {
        attribute cartEndInstances : Integer;
        attribute productEndInstances : Integer;
        attribute accountEndInstances : Integer;

        entry action initializeLink;
        do action monitorSelection;
        exit action releaseLink;

        state unlinked;
        state accountBound;
        state cartBound;
        state productSelected;
        state committed;

        transition beginSelection
            first start
            then unlinked;

        transition bindAccount
            first unlinked
            accountBoundSignal : AccountBound
            if accountEndInstances == 1
            then accountBound;

        transition bindCart
            first accountBound
            cartBoundSignal : CartBound
            if cartEndInstances >= 0 and cartEndInstances <= 1
            then cartBound;

        transition selectProduct
            first cartBound
            productAddedSignal : ProductAdded
            if productEndInstances >= 0
            then productSelected;

        transition commitSelection
            first productSelected
            committedSignal : SelectionCommitted
            if accountEndInstances == 1
            then committed;

        transition finishSelection
            first committed
            then done;
    }

    // =====================================================================
    // 9. STRUCTURAL CONTEXT USING BOTH ASSOCIATION VARIANTS
    // =====================================================================

    part def ECommerceSelectionContext {
        item cart : ShoppingCart[0..1];
        item selectedProducts : Product[0..*];
        item account : UserAccount[1];

        attribute cartEndInstances : Integer;
        attribute productEndInstances : Integer;
        attribute accountEndInstances : Integer;

        // Variant A usage (anonymous ends, positional n-ary connection).
        connection selection : ProductSelection
            connect (cart, selectedProducts, account);

        // Variant B usage (named ends cart / selectedProducts / account).
        connection namedSelection : ProductSelectionWithNamedRoles
            connect (cart, selectedProducts, account);

        assert constraint endBounds : EndCardinalityBounds {
            in cartCount = cartEndInstances;
            in selectedProductCount = productEndInstances;
            in accountCount = accountEndInstances;
        }

        part client : StorefrontClient;
        part service : ProductSelectionService;

        interface selectionInterface : ProductSelectionInterface
            connect (client.selectionRequest, service.selectionProvide);

        perform action selectionBehavior : SelectProduct;
        exhibit state selectionLifecycle : SelectionLifecycle;
    }

    // =====================================================================
    // 10. REQUIREMENTS AND TRACEABILITY
    // =====================================================================

    requirement def TernaryProductSelectionCardinality {
        doc /* Ternary association end bounds and single-item role multiplicities. */
        subject ctx : ECommerceSelectionContext;

        assume constraint accountIsPresent {
            ctx.accountEndInstances == 1
        }

        require constraint cartEndMultiplicity {
            ctx.cartEndInstances >= 0 and ctx.cartEndInstances <= 1
        }

        require constraint selectedProductsEndMultiplicity {
            ctx.productEndInstances >= 0
        }

        require constraint accountEndMultiplicity {
            ctx.accountEndInstances == 1
        }

        require constraint singleItemPerRole {
            ctx.selection.cartRoleInstances == 1 and
            ctx.selection.selectedProductRoleInstances == 1 and
            ctx.selection.accountRoleInstances == 1
        }
    }

    requirement def NamedRoleVariantEquivalence {
        doc /* Named-role variant preserves entity types and cardinality bounds. */
        subject ctx : ECommerceSelectionContext;

        require constraint identicalRoleCardinality {
            ctx.namedSelection.cartRoleInstances == ctx.selection.cartRoleInstances and
            ctx.namedSelection.selectedProductRoleInstances == ctx.selection.selectedProductRoleInstances and
            ctx.namedSelection.accountRoleInstances == ctx.selection.accountRoleInstances
        }

        require constraint identicalEndBounds {
            ctx.cartEndInstances >= 0 and ctx.cartEndInstances <= 1 and
            ctx.productEndInstances >= 0 and
            ctx.accountEndInstances == 1
        }
    }

    // =====================================================================
    // 11. INSTANTIATION, REQUIREMENT USAGES, SATISFY / VERIFY
    // =====================================================================

    part selectionContext : ECommerceSelectionContext {
        attribute :>> cartEndInstances = 1;
        attribute :>> productEndInstances = 2;
        attribute :>> accountEndInstances = 1;
    }

    item demoCart : ShoppingCart {
        attribute :>> cartId = "CART-1001";
        attribute :>> lineItemCount = 2;
        attribute :>> cartTotal = 79.90;
        attribute :>> sessionDuration = 900 [SI::s];
    }

    item demoProduct : Product {
        attribute :>> productId = "SKU-42";
        attribute :>> productName = "Wireless Sensor Node";
        attribute :>> unitPrice = 39.95;
        attribute :>> selectedQuantity = 2;
        attribute :>> shippingMass = 0.45 [SI::kg];
        attribute :>> inStock = true;
    }

    item demoAccount : UserAccount {
        attribute :>> accountId = "ACC-7";
        attribute :>> loginName = "engineer@example.com";
        attribute :>> isActive = true;
        attribute :>> loyaltyPoints = 120;
    }

    connection demoSelection : ProductSelection
        connect (demoCart, demoProduct, demoAccount);

    connection demoNamedSelection : ProductSelectionWithNamedRoles
        connect (demoCart, demoProduct, demoAccount);

    requirement selectionCardinalityRequirement : TernaryProductSelectionCardinality {
        subject :>> ctx = selectionContext;
    }

    requirement namedRoleEquivalenceRequirement : NamedRoleVariantEquivalence {
        subject :>> ctx = selectionContext;
    }

    action selectionCardinalityVerification : VerifySelectionCardinality;

    satisfy selectionCardinalityRequirement by selectionContext;
    satisfy namedRoleEquivalenceRequirement by selectionContext;

    verify selectionCardinalityRequirement by selectionCardinalityVerification;
    verify namedRoleEquivalenceRequirement by selectionCardinalityVerification;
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
      13
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 5,
    "lines": [
      13,
      14,
      15,
      16,
      17
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'def'",
    "count": 2,
    "lines": [
      104,
      135
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'transition'",
    "count": 1,
    "lines": [
      312
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing '}' at 'bindAccount'",
    "count": 1,
    "lines": [
      312
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'first'",
    "count": 1,
    "lines": [
      313
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'accountBoundSignal'",
    "count": 1,
    "lines": [
      314
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'if'",
    "count": 1,
    "lines": [
      315
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '=='",
    "count": 1,
    "lines": [
      315
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at 'transition'",
    "count": 1,
    "lines": [
      318
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'String'.",
    "count": 12,
    "lines": [
      25,
      26,
      34,
      35,
      37,
      45,
      46,
      53,
      65,
      68,
      71,
      75
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Integer'.",
    "count": 25,
    "lines": [
      27,
      38,
      48,
      72,
      84,
      85,
      86,
      94,
      95,
      96,
      120,
      121,
      122,
      151,
      152,
      153,
      250,
      251,
      252,
      256,
      257,
      258,
      294,
      295,
      296
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Real'.",
    "count": 2,
    "lines": [
      28,
      36
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ISQ::TimeValue'.",
    "count": 2,
    "lines": [
      29,
      57
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ISQ::MassValue'.",
    "count": 1,
    "lines": [
      39
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Boolean'.",
    "count": 3,
    "lines": [
      40,
      47,
      253
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 2,
    "lines": [
      104,
      135
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 39,
    "lines": [
      25,
      26,
      27,
      28,
      29,
      34,
      35,
      36,
      37,
      38,
      39,
      40,
      45,
      46,
      47,
      48,
      53,
      57,
      65,
      68,
      71,
      72,
      75,
      120,
      121,
      122,
      151,
      152,
      153,
      250,
      251,
      252,
      253,
      256,
      257,
      258,
      294,
      295,
      296
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 24,
    "lines": [
      84,
      85,
      86,
      94,
      95,
      96,
      125,
      126,
      127,
      156,
      157,
      158,
      260,
      261,
      262,
      269,
      270,
      271,
      277,
      278,
      279
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "End feature must have multiplicity 1",
    "count": 4,
    "lines": [
      111,
      112,
      142,
      143
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A connection must be typed by connection definitions.",
    "count": 1,
    "lines": [
      200
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must have at least two related elements",
    "count": 8,
    "lines": [
      233,
      235,
      238,
      239,
      277,
      278,
      279,
      280
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot identify flow end (use dot notation)",
    "count": 8,
    "lines": [
      233,
      235,
      238,
      239,
      277,
      278,
      279,
      280
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 140,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 140,
    "errors_after_import": 140,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 1,
        "lines": [
          13
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 5,
        "lines": [
          13,
          14,
          15,
          16,
          17
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'def'",
        "count": 2,
        "lines": [
          104,
          135
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'transition'",
        "count": 1,
        "lines": [
          312
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing '}' at 'bindAccount'",
        "count": 1,
        "lines": [
          312
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'first'",
        "count": 1,
        "lines": [
          313
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'accountBoundSignal'",
        "count": 1,
        "lines": [
          314
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'if'",
        "count": 1,
        "lines": [
          315
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '=='",
        "count": 1,
        "lines": [
          315
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at 'transition'",
        "count": 1,
        "lines": [
          318
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'String'.",
        "count": 12,
        "lines": [
          25,
          26,
          34,
          35,
          37,
          45,
          46,
          53,
          65,
          68,
          71,
          75
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Integer'.",
        "count": 25,
        "lines": [
          27,
          38,
          48,
          72,
          84,
          85,
          86,
          94,
          95,
          96,
          120,
          121,
          122,
          151,
          152,
          153,
          250,
          251,
          252,
          256,
          257,
          258,
          294,
          295,
          296
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Real'.",
        "count": 2,
        "lines": [
          28,
          36
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ISQ::TimeValue'.",
        "count": 2,
        "lines": [
          29,
          57
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ISQ::MassValue'.",
        "count": 1,
        "lines": [
          39
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Boolean'.",
        "count": 3,
        "lines": [
          40,
          47,
          253
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 2,
        "lines": [
          104,
          135
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 39,
        "lines": [
          25,
          26,
          27,
          28,
          29,
          34,
          35,
          36,
          37,
          38,
          39,
          40,
          45,
          46,
          47,
          48,
          53,
          57,
          65,
          68,
          71,
          72,
          75,
          120,
          121,
          122,
          151,
          152,
          153,
          250,
          251,
          252,
          253,
          256,
          257,
          258,
          294,
          295,
          296
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 24,
        "lines": [
          84,
          85,
          86,
          94,
          95,
          96,
          125,
          126,
          127,
          156,
          157,
          158,
          260,
          261,
          262,
          269,
          270,
          271,
          277,
          278,
          279
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "End feature must have multiplicity 1",
        "count": 4,
        "lines": [
          111,
          112,
          142,
          143
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A connection must be typed by connection definitions.",
        "count": 1,
        "lines": [
          200
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must have at least two related elements",
        "count": 8,
        "lines": [
          233,
          235,
          238,
          239,
          277,
          278,
          279,
          280
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cannot identify flow end (use dot notation)",
        "count": 8,
        "lines": [
          233,
          235,
          238,
          239,
          277,
          278,
          279,
          280
        ]
      }
    ]
  }
]
```

## blind_012

### Requirement

Specify a building room connectivity and physical flow model named RoomModel divided into RoomDefinitionModelLibrary and Room_Configuration. Inside RoomDefinitionModelLibrary, define four conveyed item types, Air, Furniture, Student, and Teacher, in Flow_Definitions, and two directional port types in Port_Definitions: EntryWay_to_Classroom accepting student, teacher, furniture, and air inputs, and EntryWay_to_Storageroom accepting furniture and air inputs. In Part_Definitions, define Classroom with port classEntry, Storageroom with port storageEntry, and Hallway with two mating reversed ports, hallExit_to_Classroom and hallExit_to_Storageroom, providing matching output interfaces. Inside Room_Configuration, assemble a roomContext part containing Classroom c, Storageroom s, and Hallway h. Establish six explicit item flows routing Air, Furniture, Student, and Teacher from h.hallExit_to_Classroom to c.classEntry, and routing Air and Furniture from h.hallExit_to_Storageroom to s.storageEntry.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 9,
  "usages": 32,
  "ports": 6,
  "conjugated_ports": 2,
  "connections": 0,
  "flows": 6,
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
// SysML v2 Interpretation of the SysML v1 Room Connection Example
package RoomModel { 
    package RoomDefinitionModelLibrary{
        private import Port_Definitions::*;
        private import Flow_Definitions::*;
        package Part_Definitions{
            // Rooms
            part def Classroom {
                port classEntry: EntryWay_to_Classroom;
            }
            part def Storageroom {
                port storageEntry: EntryWay_to_Storageroom;
            }
            part def Hallway {
                // conjugate ports with ~
                port hallExit_to_Classroom: ~EntryWay_to_Classroom;
                port hallExit_to_Storageroom: ~EntryWay_to_Storageroom;
            }
        }
        package Port_Definitions{
            port def EntryWay_to_Classroom {
                //flow properties
                in ref student:Student;
                in ref teacher:Teacher;
                in ref furniture:Furniture;
                in ref air:Air;
            }
            port def EntryWay_to_Storageroom {
                //flow properties
                in ref furniture:  Furniture;
                in ref air: Air;
            }
        }
        package Flow_Definitions {
                // Conveyed items between Hallway, Classroom, and Storageroom
                part def Air;
                part def Furniture;
                part def Student;
                part def Teacher;
        }
    }
    package Room_Configuration{
        // defining the parts and their interconnection in context 
        private import RoomDefinitionModelLibrary::*;
        private import RoomDefinitionModelLibrary::Part_Definitions::*;
        private import RoomDefinitionModelLibrary::Port_Definitions::*;
        private import RoomDefinitionModelLibrary::Flow_Definitions::*;
        part roomContext{
            part c:Classroom;
            part s:Storageroom;
            part h:Hallway;
            
    		//  Connectors and item flows between hallway and classroom
            flow HallToClassroom_Air
                from h.hallExit_to_Classroom.air
                to c.classEntry.air;
            flow HallToClassroom_Furniture
                from h.hallExit_to_Classroom.furniture
                to c.classEntry.furniture;
            flow HallToClassroom_Student
                from h.hallExit_to_Classroom.student
                to c.classEntry.student;
            flow HallToClassroom_Teacher
                from h.hallExit_to_Classroom.teacher
                to c.classEntry.teacher;
            flow HallToStorageroom_Air
                from h.hallExit_to_Storageroom.air
                to s.storageEntry.air;
            flow HallToStorageroom_Furniture
                from h.hallExit_to_Storageroom.furniture
                to s.storageEntry.furniture;
        }
    }
}




```

### Generated round 1 (valid=False)

```sysml
package RoomModel {

    /* ============================================================
     * RoomModel : building room connectivity and physical flow
     * ============================================================ */

    /* ------------------------------------------------------------
     * Model Library : item, port, and part definitions
     * ------------------------------------------------------------ */
    library package RoomDefinitionModelLibrary {

        /* Conveyed item type definitions
         * ------------------------------------------------------------ */
        package Flow_Definitions {
            item def Air;
            item def Furniture;
            item def Student;
            item def Teacher;
        }

        /* Directional port type definitions
         * ------------------------------------------------------------ */
        package Port_Definitions {
            import Flow_Definitions::*;

            port def EntryWay_to_Classroom {
                in item studentInput : Student;
                in item teacherInput : Teacher;
                in item furnitureInput : Furniture;
                in item airInput : Air;
            }

            port def EntryWay_to_Storageroom {
                in item furnitureInput : Furniture;
                in item airInput : Air;
            }
        }

        /* Part definitions
         * ------------------------------------------------------------ */
        package Part_Definitions {
            import Port_Definitions::*;

            part def Classroom {
                port classEntry : EntryWay_to_Classroom;
            }

            part def Storageroom {
                port storageEntry : EntryWay_to_Storageroom;
            }

            part def Hallway {
                /* Mating reversed (conjugated) ports providing the
                   matching output interfaces of the entry way ports */
                port hallExit_to_Classroom : ~EntryWay_to_Classroom;
                port hallExit_to_Storageroom : ~EntryWay_to_Storageroom;
            }
        }
    }

    /* ------------------------------------------------------------
     * Room Configuration : assembled context and item flow routing
     * ------------------------------------------------------------ */
    package Room_Configuration {
        import RoomDefinitionModelLibrary::Flow_Definitions::*;
        import RoomDefinitionModelLibrary::Part_Definitions::*;

        part roomContext {
            part c : Classroom;
            part s : Storageroom;
            part h : Hallway;

            /* Item flows : Hallway -> Classroom */
            flow from h.hallExit_to_Classroom to c.classEntry : Air;
            flow from h.hallExit_to_Classroom to c.classEntry : Furniture;
            flow from h.hallExit_to_Classroom to c.classEntry : Student;
            flow from h.hallExit_to_Classroom to c.classEntry : Teacher;

            /* Item flows : Hallway -> Storageroom */
            flow from h.hallExit_to_Storageroom to s.storageEntry : Air;
            flow from h.hallExit_to_Storageroom to s.storageEntry : Furniture;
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
    "count": 2,
    "lines": [
      24,
      42
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 2,
    "lines": [
      24,
      42
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at '}'",
    "count": 1,
    "lines": [
      59
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Student'.",
    "count": 1,
    "lines": [
      27
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Teacher'.",
    "count": 1,
    "lines": [
      28
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Furniture'.",
    "count": 2,
    "lines": [
      29,
      34
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Air'.",
    "count": 2,
    "lines": [
      30,
      35
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'EntryWay_to_Classroom'.",
    "count": 1,
    "lines": [
      45
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'EntryWay_to_Storageroom'.",
    "count": 1,
    "lines": [
      49
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to ConjugatedPortDefinition '~EntryWay_to_Classroom'.",
    "count": 1,
    "lines": [
      55
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to ConjugatedPortDefinition '~EntryWay_to_Storageroom'.",
    "count": 1,
    "lines": [
      56
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 2,
    "lines": [
      14,
      24
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An occurrence, item or part must be typed by occurrence definitions.",
    "count": 6,
    "lines": [
      27,
      28,
      29,
      30,
      34,
      35
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A port must be typed by port definitions.",
    "count": 2,
    "lines": [
      45,
      49
    ]
  }
]
```

### Generated round 2 (valid=False)

```sysml
package RoomModel {

    /* ============================================================
     * RoomModel : building room connectivity and physical flow
     * ============================================================ */

    /* ------------------------------------------------------------
     * Model Library : item, port, and part definitions
     * ------------------------------------------------------------ */
    library package RoomDefinitionModelLibrary {

        /* Conveyed item type definitions
         * ------------------------------------------------------------ */
        package Flow_Definitions {
            item def Air;
            item def Furniture;
            item def Student;
            item def Teacher;
        }

        /* Directional port type definitions
         * ------------------------------------------------------------ */
        package Port_Definitions {

            port def EntryWay_to_Classroom {
                in item studentInput : RoomDefinitionModelLibrary::Flow_Definitions::Student;
                in item teacherInput : RoomDefinitionModelLibrary::Flow_Definitions::Teacher;
                in item furnitureInput : RoomDefinitionModelLibrary::Flow_Definitions::Furniture;
                in item airInput : RoomDefinitionModelLibrary::Flow_Definitions::Air;
            }

            port def EntryWay_to_Storageroom {
                in item furnitureInput : RoomDefinitionModelLibrary::Flow_Definitions::Furniture;
                in item airInput : RoomDefinitionModelLibrary::Flow_Definitions::Air;
            }
        }

        /* Part definitions
         * ------------------------------------------------------------ */
        package Part_Definitions {

            part def Classroom {
                port classEntry : RoomDefinitionModelLibrary::Port_Definitions::EntryWay_to_Classroom;
            }

            part def Storageroom {
                port storageEntry : RoomDefinitionModelLibrary::Port_Definitions::EntryWay_to_Storageroom;
            }

            part def Hallway {
                /* Mating reversed (conjugated) ports providing the
                   matching output interfaces of the entry way ports */
                port hallExit_to_Classroom : ~RoomDefinitionModelLibrary::Port_Definitions::EntryWay_to_Classroom;
                port hallExit_to_Storageroom : ~RoomDefinitionModelLibrary::Port_Definitions::EntryWay_to_Storageroom;
            }
        }
    }

    /* ------------------------------------------------------------
     * Room Configuration : assembled context and item flow routing
     * ------------------------------------------------------------ */
    package Room_Configuration {

        part roomContext {
            part c : RoomDefinitionModelLibrary::Part_Definitions::Classroom;
            part s : RoomDefinitionModelLibrary::Part_Definitions::Storageroom;
            part h : RoomDefinitionModelLibrary::Part_Definitions::Hallway;

            /* Item flows : Hallway -> Classroom */
            flow from h.hallExit_to_Classroom to c.classEntry : RoomDefinitionModelLibrary::Flow_Definitions::Air;
            flow from h.hallExit_to_Classroom to c.classEntry : RoomDefinitionModelLibrary::Flow_Definitions::Furniture;
            flow from h.hallExit_to_Classroom to c.classEntry : RoomDefinitionModelLibrary::Flow_Definitions::Student;
            flow from h.hallExit_to_Classroom to c.classEntry : RoomDefinitionModelLibrary::Flow_Definitions::Teacher;

            /* Item flows : Hallway -> Storageroom */
            flow from h.hallExit_to_Storageroom to s.storageEntry : RoomDefinitionModelLibrary::Flow_Definitions::Air;
            flow from h.hallExit_to_Storageroom to s.storageEntry : RoomDefinitionModelLibrary::Flow_Definitions::Furniture;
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
    "message": "no viable alternative at input ':'",
    "count": 6,
    "lines": [
      70,
      71,
      72,
      73,
      76,
      77
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '.'",
    "count": 6,
    "lines": [
      70,
      71,
      72,
      73,
      76,
      77
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 6,
    "lines": [
      70,
      71,
      72,
      73,
      76,
      77
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must have at least two related elements",
    "count": 6,
    "lines": [
      70,
      71,
      72,
      73,
      76,
      77
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'classEntry' from roomContext, roomContext, roomContext, roomContext",
    "count": 6,
    "lines": [
      70,
      71,
      72,
      73,
      76,
      77
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'storageEntry' from roomContext, roomContext",
    "count": 6,
    "lines": [
      70,
      71,
      72,
      73,
      76,
      77
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Flow ends should use dot notation",
    "count": 6,
    "lines": [
      70,
      71,
      72,
      73,
      76,
      77
    ]
  }
]
```

### Generated round 3 (valid=False)

```sysml
package RoomModel {

    /* ============================================================
     * RoomModel : building room connectivity and physical flow
     * ============================================================ */

    /* ------------------------------------------------------------
     * Model Library : item, port, and part definitions
     * ------------------------------------------------------------ */
    library package RoomDefinitionModelLibrary {

        /* Conveyed item type definitions
         * ------------------------------------------------------------ */
        package Flow_Definitions {
            item def Air;
            item def Furniture;
            item def Student;
            item def Teacher;
        }

        /* Directional port type definitions
         * ------------------------------------------------------------ */
        package Port_Definitions {

            port def EntryWay_to_Classroom {
                in item studentInput : RoomDefinitionModelLibrary::Flow_Definitions::Student;
                in item teacherInput : RoomDefinitionModelLibrary::Flow_Definitions::Teacher;
                in item furnitureInput : RoomDefinitionModelLibrary::Flow_Definitions::Furniture;
                in item airInput : RoomDefinitionModelLibrary::Flow_Definitions::Air;
            }

            port def EntryWay_to_Storageroom {
                in item furnitureInput : RoomDefinitionModelLibrary::Flow_Definitions::Furniture;
                in item airInput : RoomDefinitionModelLibrary::Flow_Definitions::Air;
            }
        }

        /* Part definitions
         * ------------------------------------------------------------ */
        package Part_Definitions {

            part def Classroom {
                port classEntry : RoomDefinitionModelLibrary::Port_Definitions::EntryWay_to_Classroom;
            }

            part def Storageroom {
                port storageEntry : RoomDefinitionModelLibrary::Port_Definitions::EntryWay_to_Storageroom;
            }

            part def Hallway {
                /* Mating reversed (conjugated) ports providing the
                   matching output interfaces of the entry way ports */
                port hallExit_to_Classroom : ~RoomDefinitionModelLibrary::Port_Definitions::EntryWay_to_Classroom;
                port hallExit_to_Storageroom : ~RoomDefinitionModelLibrary::Port_Definitions::EntryWay_to_Storageroom;
            }
        }
    }

    /* ------------------------------------------------------------
     * Room Configuration : assembled context and item flow routing
     * ------------------------------------------------------------ */
    package Room_Configuration {

        part roomContext {
            part c : RoomDefinitionModelLibrary::Part_Definitions::Classroom;
            part s : RoomDefinitionModelLibrary::Part_Definitions::Storageroom;
            part h : RoomDefinitionModelLibrary::Part_Definitions::Hallway;

            /* Item flows : Hallway -> Classroom */
            flow : RoomDefinitionModelLibrary::Flow_Definitions::Air from h.hallExit_to_Classroom to c.classEntry;
            flow : RoomDefinitionModelLibrary::Flow_Definitions::Furniture from h.hallExit_to_Classroom to c.classEntry;
            flow : RoomDefinitionModelLibrary::Flow_Definitions::Student from h.hallExit_to_Classroom to c.classEntry;
            flow : RoomDefinitionModelLibrary::Flow_Definitions::Teacher from h.hallExit_to_Classroom to c.classEntry;

            /* Item flows : Hallway -> Storageroom */
            flow : RoomDefinitionModelLibrary::Flow_Definitions::Air from h.hallExit_to_Storageroom to s.storageEntry;
            flow : RoomDefinitionModelLibrary::Flow_Definitions::Furniture from h.hallExit_to_Storageroom to s.storageEntry;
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
    "message": "A flow usage must be typed by flow definitions.",
    "count": 6,
    "lines": [
      70,
      71,
      72,
      73,
      76,
      77
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'self' from Action, Item",
    "count": 6,
    "lines": [
      70,
      71,
      72,
      73,
      76,
      77
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'done' from Action, Item",
    "count": 6,
    "lines": [
      70,
      71,
      72,
      73,
      76,
      77
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'start' from Action, Item",
    "count": 6,
    "lines": [
      70,
      71,
      72,
      73,
      76,
      77
    ]
  }
]
```

### Generated round 4 (valid=True)

```sysml
package RoomModel {

    /* ============================================================
     * RoomModel : building room connectivity and physical flow
     * ============================================================ */

    /* ------------------------------------------------------------
     * Model Library : item, port, and part definitions
     * ------------------------------------------------------------ */
    library package RoomDefinitionModelLibrary {

        /* Conveyed item type definitions
         * ------------------------------------------------------------ */
        package Flow_Definitions {
            item def Air;
            item def Furniture;
            item def Student;
            item def Teacher;
        }

        /* Directional port type definitions
         * ------------------------------------------------------------ */
        package Port_Definitions {

            port def EntryWay_to_Classroom {
                in item studentInput : RoomDefinitionModelLibrary::Flow_Definitions::Student;
                in item teacherInput : RoomDefinitionModelLibrary::Flow_Definitions::Teacher;
                in item furnitureInput : RoomDefinitionModelLibrary::Flow_Definitions::Furniture;
                in item airInput : RoomDefinitionModelLibrary::Flow_Definitions::Air;
            }

            port def EntryWay_to_Storageroom {
                in item furnitureInput : RoomDefinitionModelLibrary::Flow_Definitions::Furniture;
                in item airInput : RoomDefinitionModelLibrary::Flow_Definitions::Air;
            }
        }

        /* Part definitions
         * ------------------------------------------------------------ */
        package Part_Definitions {

            part def Classroom {
                port classEntry : RoomDefinitionModelLibrary::Port_Definitions::EntryWay_to_Classroom;
            }

            part def Storageroom {
                port storageEntry : RoomDefinitionModelLibrary::Port_Definitions::EntryWay_to_Storageroom;
            }

            part def Hallway {
                /* Mating reversed (conjugated) ports providing the
                   matching output interfaces of the entry way ports */
                port hallExit_to_Classroom : ~RoomDefinitionModelLibrary::Port_Definitions::EntryWay_to_Classroom;
                port hallExit_to_Storageroom : ~RoomDefinitionModelLibrary::Port_Definitions::EntryWay_to_Storageroom;
            }
        }
    }

    /* ------------------------------------------------------------
     * Room Configuration : assembled context and item flow routing
     * ------------------------------------------------------------ */
    package Room_Configuration {

        part roomContext {
            part c : RoomDefinitionModelLibrary::Part_Definitions::Classroom;
            part s : RoomDefinitionModelLibrary::Part_Definitions::Storageroom;
            part h : RoomDefinitionModelLibrary::Part_Definitions::Hallway;

            /* Item flows : Hallway -> Classroom */
            flow of RoomDefinitionModelLibrary::Flow_Definitions::Air from h.hallExit_to_Classroom to c.classEntry;
            flow of RoomDefinitionModelLibrary::Flow_Definitions::Furniture from h.hallExit_to_Classroom to c.classEntry;
            flow of RoomDefinitionModelLibrary::Flow_Definitions::Student from h.hallExit_to_Classroom to c.classEntry;
            flow of RoomDefinitionModelLibrary::Flow_Definitions::Teacher from h.hallExit_to_Classroom to c.classEntry;

            /* Item flows : Hallway -> Storageroom */
            flow of RoomDefinitionModelLibrary::Flow_Definitions::Air from h.hallExit_to_Storageroom to s.storageEntry;
            flow of RoomDefinitionModelLibrary::Flow_Definitions::Furniture from h.hallExit_to_Storageroom to s.storageEntry;
        }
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
    "error_count_original": 23,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 23,
    "errors_after_import": 23,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 2,
        "lines": [
          24,
          42
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 2,
        "lines": [
          24,
          42
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at '}'",
        "count": 1,
        "lines": [
          59
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Student'.",
        "count": 1,
        "lines": [
          27
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Teacher'.",
        "count": 1,
        "lines": [
          28
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Furniture'.",
        "count": 2,
        "lines": [
          29,
          34
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Air'.",
        "count": 2,
        "lines": [
          30,
          35
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'EntryWay_to_Classroom'.",
        "count": 1,
        "lines": [
          45
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'EntryWay_to_Storageroom'.",
        "count": 1,
        "lines": [
          49
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to ConjugatedPortDefinition '~EntryWay_to_Classroom'.",
        "count": 1,
        "lines": [
          55
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to ConjugatedPortDefinition '~EntryWay_to_Storageroom'.",
        "count": 1,
        "lines": [
          56
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 2,
        "lines": [
          14,
          24
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An occurrence, item or part must be typed by occurrence definitions.",
        "count": 6,
        "lines": [
          27,
          28,
          29,
          30,
          34,
          35
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A port must be typed by port definitions.",
        "count": 2,
        "lines": [
          45,
          49
        ]
      }
    ]
  },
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
        "message": "no viable alternative at input ':'",
        "count": 6,
        "lines": [
          70,
          71,
          72,
          73,
          76,
          77
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '.'",
        "count": 6,
        "lines": [
          70,
          71,
          72,
          73,
          76,
          77
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 6,
        "lines": [
          70,
          71,
          72,
          73,
          76,
          77
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must have at least two related elements",
        "count": 6,
        "lines": [
          70,
          71,
          72,
          73,
          76,
          77
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'classEntry' from roomContext, roomContext, roomContext, roomContext",
        "count": 6,
        "lines": [
          70,
          71,
          72,
          73,
          76,
          77
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'storageEntry' from roomContext, roomContext",
        "count": 6,
        "lines": [
          70,
          71,
          72,
          73,
          76,
          77
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Flow ends should use dot notation",
        "count": 6,
        "lines": [
          70,
          71,
          72,
          73,
          76,
          77
        ]
      }
    ]
  },
  {
    "error_count_original": 6,
    "syntax_errors_present": false,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 6,
    "errors_after_import": 6,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A flow usage must be typed by flow definitions.",
        "count": 6,
        "lines": [
          70,
          71,
          72,
          73,
          76,
          77
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'self' from Action, Item",
        "count": 6,
        "lines": [
          70,
          71,
          72,
          73,
          76,
          77
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'done' from Action, Item",
        "count": 6,
        "lines": [
          70,
          71,
          72,
          73,
          76,
          77
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'start' from Action, Item",
        "count": 6,
        "lines": [
          70,
          71,
          72,
          73,
          76,
          77
        ]
      }
    ]
  }
]
```

## blind_013

### Requirement

This enterprise architecture model distinguishes a true system-of-systems from a single-enterprise system aggregation based on organizational ownership boundaries. The foundational structure defines an enterprise concept alongside three generic system types: System_a, System_b, and System_c.

Two specific individual enterprises establish the ownership context. Enterprise alpha hosts one constituent system, system_a1, whereas enterprise beta hosts two constituent systems, system_a2 and system_b1. Using specialized configurations of System_c1, the model contrasts two composite assemblies. The first configuration combines system_a2 and system_b1 and explicitly represents a non-system-of-systems because both constituent systems operate within the same owning enterprise. Conversely, the second configuration combines system_a1 and system_a2 and constitutes a true system-of-systems because its constituent systems originate from and remain contextualized within distinct enterprises.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 10,
  "usages": 14,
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
package 'system-of-systems' {
	/* This package defines a system-of-systems as
	 * an aggregation of systems in the context of 
	 * their respective owning enterprises using 
	 * SysMLv2 notation
	 */
	//definition of parts
	part def Enterprise;
	part def System_a;
	part def System_b;
	part def System_c;
	
	//definition of individuals
	individual part def Enterprise_alpha :> Enterprise {
		part system_a_alpha : System_a;
	}
	individual part def Enterprise_beta {
		part system_a_beta : System_a;
		part system_b_beta : System_b;
	}
	
	individual part def System_a1 :> System_a;
	individual part def System_a2 :> System_a;
	individual part def System_b1 :> System_b;
	individual part def System_c1 :> System_c;
	
	//declaration of individuals
	individual part enterprise_alpha : Enterprise_alpha {
		individual part system_a1 : System_a1 :>> system_a_alpha; 
	}
	
	individual part enterprise_beta : Enterprise_beta {
		individual part system_a2 : System_a2 :>> system_a_beta;
		individual part system_b1 : System_b1 :>> system_b_beta; 
	}
	
	//definitions of possible configurations of systems
	individual part 'not system-of-systems' : System_c1 {
		doc /* This agregation of systems does
		 * not constitute a system-of-systems because
		 * all involved systems are contextualized
		 * in the same enterprise. 
		 */
		individual part system_a2 : System_a2;
		individual part system_b1 : System_b1;
	}
	individual part 'system-of-systems' : System_c1 {
		doc /* This agregation of systems does
		 * constitute a system-of-systems because
		 * the involved systems are contextualized
		 * in different enterprises. 
		 */
		individual part system_a1 : System_a1;
		individual part system_a2 : System_a2;		
	}
}
```

### Generated round 1 (valid=False)

```sysml
package EnterpriseSystemOfSystemsArchitecture {
    doc
    /*
     * Enterprise architecture model that distinguishes a TRUE system-of-systems (SoS)
     * from a single-enterprise system aggregation. The discriminating criterion is the
     * organizational ownership boundary: an assembly of constituent systems is a SoS
     * only if its constituent systems originate from, and remain contextualized within,
     * distinct owning enterprises.
     *
     * Foundational concepts : Enterprise, System_a, System_b, System_c (generic system types).
     * Individuals           : enterprise_alpha (hosts system_a1),
     *                         enterprise_beta  (hosts system_a2, system_b1).
     * Configurations        : specialized configurations of System_c1
     *                         - system_a2 + system_b1 -> NOT a system-of-systems (one enterprise)
     *                         - system_a1 + system_a2 -> IS a system-of-systems (two enterprises)
     */

    private import ScalarValues::*;

    // =========================================================================
    // Classification vocabulary
    // =========================================================================

    enum def AssemblyClassification {
        enum systemOfSystems;
        enum singleEnterpriseSystemAggregation;
    }

    // =========================================================================
    // Foundational concepts: enterprise and generic system types
    // =========================================================================

    part def Enterprise {
        doc /* An organizational ownership boundary that hosts (owns) constituent systems. */
        attribute enterpriseName : String;
        attribute enterpriseIdentifier : String;
        attribute numberOfConstituentSystems : Integer;
        part constituentSystems : System[0..*];
    }

    part def System {
        doc /* Generic system concept, always contextualized by exactly one owning enterprise. */
        attribute systemName : String;
        attribute systemIdentifier : String;
        ref part owningEnterprise : Enterprise[1];
    }

    part def System_a :> System {
        doc /* Generic system type A. */
    }

    part def System_b :> System {
        doc /* Generic system type B. */
    }

    part def System_c :> System {
        doc
        /*
         * Generic composite system type C. Constituent systems are referenced, not owned:
         * they remain the property of their own owning enterprises.
         */
        ref part constituents : System[0..*];
    }

    part def System_c1 :> System_c {
        doc
        /*
         * Specific composite configuration type of System_c, combining exactly two
         * constituent systems. Its SoS status is derived exclusively from the ownership
         * boundaries of those constituents.
         */
        attribute configurationName : String;
        attribute classification : AssemblyClassification;
        attribute isSystemOfSystems : Boolean;

        ref part constituent1 : System[1] subsets constituents;
        ref part constituent2 : System[1] subsets constituents;

        assert constraint distinctConstituents {
            constituent1 != constituent2
        }

        assert constraint ownershipBoundaryRule {
            isSystemOfSystems ==
                (constituent1.owningEnterprise != constituent2.owningEnterprise)
        }

        assert constraint classificationConsistency {
            (not isSystemOfSystems or
                classification == AssemblyClassification::systemOfSystems) and
            (isSystemOfSystems or
                classification == AssemblyClassification::singleEnterpriseSystemAggregation)
        }
    }

    // =========================================================================
    // Ownership-boundary classification calculation
    // =========================================================================

    calc def ClassifyAssembly {
        in owner1 : Enterprise;
        in owner2 : Enterprise;
        return isSoS : Boolean = owner1 != owner2;
    }

    // =========================================================================
    // Individual enterprises and their hosted constituent systems
    // =========================================================================

    part enterprise_alpha : Enterprise {
        doc /* Specific individual enterprise alpha: hosts exactly one constituent system, system_a1. */

        attribute redefines enterpriseName = "Enterprise alpha";
        attribute redefines enterpriseIdentifier = "ALPHA";
        attribute redefines numberOfConstituentSystems = 1;

        part redefines constituentSystems : System[1];

        part system_a1 : System_a subsets constituentSystems {
            attribute redefines systemName = "system_a1";
            attribute redefines systemIdentifier = "A1";
            ref part redefines owningEnterprise = enterprise_alpha;
        }

        assert constraint alphaOwnershipContext {
            system_a1.owningEnterprise == enterprise_alpha
        }
    }

    part enterprise_beta : Enterprise {
        doc /* Specific individual enterprise beta: hosts exactly two constituent systems, system_a2 and system_b1. */

        attribute redefines enterpriseName = "Enterprise beta";
        attribute redefines enterpriseIdentifier = "BETA";
        attribute redefines numberOfConstituentSystems = 2;

        part redefines constituentSystems : System[2];

        part system_a2 : System_a subsets constituentSystems {
            attribute redefines systemName = "system_a2";
            attribute redefines systemIdentifier = "A2";
            ref part redefines owningEnterprise = enterprise_beta;
        }

        part system_b1 : System_b subsets constituentSystems {
            attribute redefines systemName = "system_b1";
            attribute redefines systemIdentifier = "B1";
            ref part redefines owningEnterprise = enterprise_beta;
        }

        assert constraint betaOwnershipContext {
            system_a2.owningEnterprise == enterprise_beta and
            system_b1.owningEnterprise == enterprise_beta
        }

        assert constraint betaConstituentsDistinct {
            system_a2 != system_b1
        }
    }

    assert constraint enterprisesAreDistinct {
        enterprise_alpha != enterprise_beta
    }

    // =========================================================================
    // Specialized configurations of System_c1
    // =========================================================================

    part def System_c1_NonSoS :> System_c1 {
        doc
        /*
         * Composite assembly of system_a2 and system_b1. Both constituent systems operate
         * within the SAME owning enterprise (enterprise beta); therefore this assembly is
         * explicitly NOT a system-of-systems, but a single-enterprise system aggregation.
         */

        attribute redefines configurationName = "Non-SoS assembly: system_a2 + system_b1";
        attribute redefines isSystemOfSystems = false;
        attribute redefines classification = AssemblyClassification::singleEnterpriseSystemAggregation;

        ref part redefines constituent1 : System_a = enterprise_beta.system_a2;
        ref part redefines constituent2 : System_b = enterprise_beta.system_b1;

        assert constraint singleOwnershipBoundary {
            constituent1.owningEnterprise == constituent2.owningEnterprise
        }

        assert constraint bothConstituentsOwnedByBeta {
            constituent1.owningEnterprise == enterprise_beta and
            constituent2.owningEnterprise == enterprise_beta
        }

        assert constraint notASystemOfSystems {
            isSystemOfSystems == false
        }
    }

    part def System_c1_SoS :> System_c1 {
        doc
        /*
         * Composite assembly of system_a1 and system_a2. The constituent systems originate
         * from and remain contextualized within DISTINCT enterprises (enterprise alpha and
         * enterprise beta); therefore this assembly IS a true system-of-systems.
         */

        attribute redefines configurationName = "SoS assembly: system_a1 + system_a2";
        attribute redefines isSystemOfSystems = true;
        attribute redefines classification = AssemblyClassification::systemOfSystems;

        ref part redefines constituent1 : System_a = enterprise_alpha.system_a1;
        ref part redefines constituent2 : System_a = enterprise_beta.system_a2;

        assert constraint distinctOwnershipBoundaries {
            constituent1.owningEnterprise != constituent2.owningEnterprise
        }

        assert constraint alphaAndBetaContext {
            constituent1.owningEnterprise == enterprise_alpha and
            constituent2.owningEnterprise == enterprise_beta
        }

        assert constraint isATrueSystemOfSystems {
            isSystemOfSystems == true
        }
    }

    // =========================================================================
    // The two contrasted composite assemblies
    // =========================================================================

    part nonSystemOfSystemsAssembly : System_c1_NonSoS {
        doc /* Explicit non-system-of-systems: single owning enterprise (beta). */
    }

    part systemOfSystemsAssembly : System_c1_SoS {
        doc /* True system-of-systems: two distinct owning enterprises (alpha, beta). */
    }

    assert constraint contrastOfAssemblies {
        nonSystemOfSystemsAssembly.isSystemOfSystems == false and
        systemOfSystemsAssembly.isSystemOfSystems == true
    }

    // =========================================================================
    // Requirements formalizing the ownership-boundary criterion
    // =========================================================================

    requirement def OwnershipBoundaryDiscrimination {
        doc
        /*
         * The classification of a composite assembly shall be determined solely by the
         * owning enterprises of its constituent systems.
         */
        subject assembly : System_c1;
        require constraint discriminationRule {
            assembly.isSystemOfSystems ==
                (assembly.constituent1.owningEnterprise != assembly.constituent2.owningEnterprise)
        }
    }

    requirement def TrueSystemOfSystemsCriterion {
        doc /* Constituents of a true SoS must belong to distinct enterprises. */
        subject assembly : System_c1;
        require constraint distinctEnterpriseOwnership {
            assembly.constituent1.owningEnterprise != assembly.constituent2.owningEnterprise
        }
    }

    requirement def SingleEnterpriseAggregationCriterion {
        doc /* Constituents sharing one owning enterprise do not form a SoS. */
        subject assembly : System_c1;
        require constraint sharedEnterpriseOwnership {
            assembly.constituent1.owningEnterprise == assembly.constituent2.owningEnterprise
        }
        require constraint notSoS {
            assembly.isSystemOfSystems == false
        }
    }

    requirement ownershipBoundaryDiscrimination : OwnershipBoundaryDiscrimination;

    requirement sosCase : TrueSystemOfSystemsCriterion {
        subject assembly = systemOfSystemsAssembly;
    }

    requirement nonSoSCase : SingleEnterpriseAggregationCriterion {
        subject assembly = nonSystemOfSystemsAssembly;
    }

    satisfy ownershipBoundaryDiscrimination by systemOfSystemsAssembly;
    satisfy ownershipBoundaryDiscrimination by nonSystemOfSystemsAssembly;
    satisfy sosCase by systemOfSystemsAssembly;
    satisfy nonSoSCase by nonSystemOfSystemsAssembly;
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot override a binding feature value",
    "count": 2,
    "lines": [
      292,
      293
    ]
  }
]
```

### Generated round 2 (valid=True)

```sysml
package EnterpriseSystemOfSystemsArchitecture {
    doc
    /*
     * Enterprise architecture model that distinguishes a TRUE system-of-systems (SoS)
     * from a single-enterprise system aggregation. The discriminating criterion is the
     * organizational ownership boundary: an assembly of constituent systems is a SoS
     * only if its constituent systems originate from, and remain contextualized within,
     * distinct owning enterprises.
     *
     * Foundational concepts : Enterprise, System_a, System_b, System_c (generic system types).
     * Individuals           : enterprise_alpha (hosts system_a1),
     *                         enterprise_beta  (hosts system_a2, system_b1).
     * Configurations        : specialized configurations of System_c1
     *                         - system_a2 + system_b1 -> NOT a system-of-systems (one enterprise)
     *                         - system_a1 + system_a2 -> IS a system-of-systems (two enterprises)
     */

    private import ScalarValues::*;

    // =========================================================================
    // Classification vocabulary
    // =========================================================================

    enum def AssemblyClassification {
        enum systemOfSystems;
        enum singleEnterpriseSystemAggregation;
    }

    // =========================================================================
    // Foundational concepts: enterprise and generic system types
    // =========================================================================

    part def Enterprise {
        doc /* An organizational ownership boundary that hosts (owns) constituent systems. */
        attribute enterpriseName : String;
        attribute enterpriseIdentifier : String;
        attribute numberOfConstituentSystems : Integer;
        part constituentSystems : System[0..*];
    }

    part def System {
        doc /* Generic system concept, always contextualized by exactly one owning enterprise. */
        attribute systemName : String;
        attribute systemIdentifier : String;
        ref part owningEnterprise : Enterprise[1];
    }

    part def System_a :> System {
        doc /* Generic system type A. */
    }

    part def System_b :> System {
        doc /* Generic system type B. */
    }

    part def System_c :> System {
        doc
        /*
         * Generic composite system type C. Constituent systems are referenced, not owned:
         * they remain the property of their own owning enterprises.
         */
        ref part constituents : System[0..*];
    }

    part def System_c1 :> System_c {
        doc
        /*
         * Specific composite configuration type of System_c, combining exactly two
         * constituent systems. Its SoS status is derived exclusively from the ownership
         * boundaries of those constituents.
         */
        attribute configurationName : String;
        attribute classification : AssemblyClassification;
        attribute isSystemOfSystems : Boolean;

        ref part constituent1 : System[1] subsets constituents;
        ref part constituent2 : System[1] subsets constituents;

        assert constraint distinctConstituents {
            constituent1 != constituent2
        }

        assert constraint ownershipBoundaryRule {
            isSystemOfSystems ==
                (constituent1.owningEnterprise != constituent2.owningEnterprise)
        }

        assert constraint classificationConsistency {
            (not isSystemOfSystems or
                classification == AssemblyClassification::systemOfSystems) and
            (isSystemOfSystems or
                classification == AssemblyClassification::singleEnterpriseSystemAggregation)
        }
    }

    // =========================================================================
    // Ownership-boundary classification calculation
    // =========================================================================

    calc def ClassifyAssembly {
        in owner1 : Enterprise;
        in owner2 : Enterprise;
        return isSoS : Boolean = owner1 != owner2;
    }

    // =========================================================================
    // Individual enterprises and their hosted constituent systems
    // =========================================================================

    part enterprise_alpha : Enterprise {
        doc /* Specific individual enterprise alpha: hosts exactly one constituent system, system_a1. */

        attribute redefines enterpriseName = "Enterprise alpha";
        attribute redefines enterpriseIdentifier = "ALPHA";
        attribute redefines numberOfConstituentSystems = 1;

        part redefines constituentSystems : System[1];

        part system_a1 : System_a subsets constituentSystems {
            attribute redefines systemName = "system_a1";
            attribute redefines systemIdentifier = "A1";
            ref part redefines owningEnterprise = enterprise_alpha;
        }

        assert constraint alphaOwnershipContext {
            system_a1.owningEnterprise == enterprise_alpha
        }
    }

    part enterprise_beta : Enterprise {
        doc /* Specific individual enterprise beta: hosts exactly two constituent systems, system_a2 and system_b1. */

        attribute redefines enterpriseName = "Enterprise beta";
        attribute redefines enterpriseIdentifier = "BETA";
        attribute redefines numberOfConstituentSystems = 2;

        part redefines constituentSystems : System[2];

        part system_a2 : System_a subsets constituentSystems {
            attribute redefines systemName = "system_a2";
            attribute redefines systemIdentifier = "A2";
            ref part redefines owningEnterprise = enterprise_beta;
        }

        part system_b1 : System_b subsets constituentSystems {
            attribute redefines systemName = "system_b1";
            attribute redefines systemIdentifier = "B1";
            ref part redefines owningEnterprise = enterprise_beta;
        }

        assert constraint betaOwnershipContext {
            system_a2.owningEnterprise == enterprise_beta and
            system_b1.owningEnterprise == enterprise_beta
        }

        assert constraint betaConstituentsDistinct {
            system_a2 != system_b1
        }
    }

    assert constraint enterprisesAreDistinct {
        enterprise_alpha != enterprise_beta
    }

    // =========================================================================
    // Specialized configurations of System_c1
    // =========================================================================

    part def System_c1_NonSoS :> System_c1 {
        doc
        /*
         * Composite assembly of system_a2 and system_b1. Both constituent systems operate
         * within the SAME owning enterprise (enterprise beta); therefore this assembly is
         * explicitly NOT a system-of-systems, but a single-enterprise system aggregation.
         */

        attribute redefines configurationName = "Non-SoS assembly: system_a2 + system_b1";
        attribute redefines isSystemOfSystems = false;
        attribute redefines classification = AssemblyClassification::singleEnterpriseSystemAggregation;

        ref part redefines constituent1 : System_a = enterprise_beta.system_a2;
        ref part redefines constituent2 : System_b = enterprise_beta.system_b1;

        assert constraint singleOwnershipBoundary {
            constituent1.owningEnterprise == constituent2.owningEnterprise
        }

        assert constraint bothConstituentsOwnedByBeta {
            constituent1.owningEnterprise == enterprise_beta and
            constituent2.owningEnterprise == enterprise_beta
        }

        assert constraint notASystemOfSystems {
            isSystemOfSystems == false
        }
    }

    part def System_c1_SoS :> System_c1 {
        doc
        /*
         * Composite assembly of system_a1 and system_a2. The constituent systems originate
         * from and remain contextualized within DISTINCT enterprises (enterprise alpha and
         * enterprise beta); therefore this assembly IS a true system-of-systems.
         */

        attribute redefines configurationName = "SoS assembly: system_a1 + system_a2";
        attribute redefines isSystemOfSystems = true;
        attribute redefines classification = AssemblyClassification::systemOfSystems;

        ref part redefines constituent1 : System_a = enterprise_alpha.system_a1;
        ref part redefines constituent2 : System_a = enterprise_beta.system_a2;

        assert constraint distinctOwnershipBoundaries {
            constituent1.owningEnterprise != constituent2.owningEnterprise
        }

        assert constraint alphaAndBetaContext {
            constituent1.owningEnterprise == enterprise_alpha and
            constituent2.owningEnterprise == enterprise_beta
        }

        assert constraint isATrueSystemOfSystems {
            isSystemOfSystems == true
        }
    }

    // =========================================================================
    // The two contrasted composite assemblies
    // =========================================================================

    part nonSystemOfSystemsAssembly : System_c1_NonSoS {
        doc /* Explicit non-system-of-systems: single owning enterprise (beta). */
    }

    part systemOfSystemsAssembly : System_c1_SoS {
        doc /* True system-of-systems: two distinct owning enterprises (alpha, beta). */
    }

    assert constraint contrastOfAssemblies {
        nonSystemOfSystemsAssembly.isSystemOfSystems == false and
        systemOfSystemsAssembly.isSystemOfSystems == true
    }

    // =========================================================================
    // Requirements formalizing the ownership-boundary criterion
    // =========================================================================

    requirement def OwnershipBoundaryDiscrimination {
        doc
        /*
         * The classification of a composite assembly shall be determined solely by the
         * owning enterprises of its constituent systems.
         */
        subject assembly : System_c1;
        require constraint discriminationRule {
            assembly.isSystemOfSystems ==
                (assembly.constituent1.owningEnterprise != assembly.constituent2.owningEnterprise)
        }
    }

    requirement def TrueSystemOfSystemsCriterion {
        doc /* Constituents of a true SoS must belong to distinct enterprises. */
        subject assembly : System_c1;
        require constraint distinctEnterpriseOwnership {
            assembly.constituent1.owningEnterprise != assembly.constituent2.owningEnterprise
        }
    }

    requirement def SingleEnterpriseAggregationCriterion {
        doc /* Constituents sharing one owning enterprise do not form a SoS. */
        subject assembly : System_c1;
        require constraint sharedEnterpriseOwnership {
            assembly.constituent1.owningEnterprise == assembly.constituent2.owningEnterprise
        }
        require constraint notSoS {
            assembly.isSystemOfSystems == false
        }
    }

    requirement ownershipBoundaryDiscrimination : OwnershipBoundaryDiscrimination;

    requirement sosCase : TrueSystemOfSystemsCriterion {
        doc
        /*
         * SoS case: the subject assembly is systemOfSystemsAssembly (system_a1 + system_a2).
         * The subject is bound to that assembly by the satisfy relationship declared below.
         */
    }

    requirement nonSoSCase : SingleEnterpriseAggregationCriterion {
        doc
        /*
         * Non-SoS case: the subject assembly is nonSystemOfSystemsAssembly (system_a2 + system_b1).
         * The subject is bound to that assembly by the satisfy relationship declared below.
         */
    }

    satisfy ownershipBoundaryDiscrimination by systemOfSystemsAssembly;
    satisfy ownershipBoundaryDiscrimination by nonSystemOfSystemsAssembly;
    satisfy sosCase by systemOfSystemsAssembly;
    satisfy nonSoSCase by nonSystemOfSystemsAssembly;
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
        "message": "Cannot override a binding feature value",
        "count": 2,
        "lines": [
          292,
          293
        ]
      }
    ]
  }
]
```

## blind_014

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
package TemporalBehaviorPkg {
    private import ScalarValues::*;
    private import Time::*;

    item def PwrCmd {
        attribute pwrLevel : Integer;
    }

    part def Transport2 {
        attribute startTime : TimeOfDay;
        attribute elapseTime : Duration;
        attribute currentTime : TimeOfDay = startTime + elapseTime;
        out item pwrCmd : PwrCmd;

        timeslice portionOfLife {
            snapshot start {
                attribute :>> elapseTime = 0 [SI::s];
                attribute :>> pwrCmd.pwrLevel = 0;
            }
            snapshot done {
                attribute :>> elapseTime = 2 [SI::s];
                attribute :>> pwrCmd.pwrLevel = 1;
            }
            timeslice transportPeriod {
                attribute :>> pwrCmd.pwrLevel = 2 * elapseTime;
                snapshot start {
                    attribute :>> elapseTime = 1 [SI::s];
                }
                snapshot done {
                    attribute :>> elapseTime = 1.5 [SI::s];
                }
            }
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
    "message": "Couldn't resolve reference to Type 'Duration'.",
    "count": 1,
    "lines": [
      11
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'portionOfLife' from Occurrence",
    "count": 1,
    "lines": [
      15
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 5,
    "lines": [
      11,
      17,
      21,
      27,
      30
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 6,
    "syntax_errors_present": false,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 6,
    "errors_after_import": 6,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Duration'.",
        "count": 1,
        "lines": [
          11
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'portionOfLife' from Occurrence",
        "count": 1,
        "lines": [
          15
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 5,
        "lines": [
          11,
          17,
          21,
          27,
          30
        ]
      }
    ]
  }
]
```

## blind_015

### Requirement

This logical interface specification defines standardized power and command ports, exchangeable payloads, and slot interfaces connecting a spacecraft hull to modular equipment. Four payload types model the transmitted entities: a power supply carrying a real-valued energy transfer attribute, alongside high-slot, medium-slot, and low-slot command signals each carrying a boolean activation flag.

Three directional port definitions govern slot connectivity. High-slot and medium-slot ports each accept both power supply and slot-specific command inputs, whereas the low-slot port accepts only low-slot command inputs without power. Corresponding high-slot, medium-slot, and low-slot interfaces connect a hull port to a mating conjugated module port with reversed signal directionality. Each interface establishes explicit unidirectional flows from the hull port to the module port, transferring slot activation commands across all three tiers and electrical power across the high and medium slots.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 10,
  "usages": 30,
  "ports": 9,
  "conjugated_ports": 3,
  "connections": 0,
  "flows": 5,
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
package StdPortsAndInterfaces {
	
	private import ScalarValues::*;
	
	// **Port Definitions**
    port def HighSlotPort {
        in power : PowerSupply;
        in control : HighSlotCommand;
    }

    port def MediumSlotPort {
        in power : PowerSupply;
        in control : MediumSlotCommand;
    }

    port def LowSlotPort {
        in control : LowSlotCommand;
    }
	// **Power and Control Interfaces**
    item def PowerSupply {
        attribute energyTransfer : Real;
    }

    item def HighSlotCommand {
        attribute activation : Boolean;
    }

    item def MediumSlotCommand {
        attribute activation : Boolean;
    }

    item def LowSlotCommand {
        attribute activation : Boolean;
    }
    
    // **High Slot Interface (Power + Activation Command)**
    interface def HighSlotInterface {
        end hullPort : HighSlotPort;
        end modulePort : ~HighSlotPort;

        flow of PowerSupply from hullPort.power to modulePort.power;
        flow of HighSlotCommand from hullPort.control to modulePort.control;
    }

    // **Medium Slot Interface (Power + Activation Command)**
    interface def MediumSlotInterface {
        end hullPort : MediumSlotPort;
        end modulePort : ~MediumSlotPort;

        flow of PowerSupply from hullPort.power to modulePort.power;
        flow of MediumSlotCommand from hullPort.control to modulePort.control;
    }

    // **Low Slot Interface (Activation Command Only)**
    interface def LowSlotInterface {
        end hullPort : LowSlotPort;
        end modulePort : ~LowSlotPort;

        flow of LowSlotCommand from hullPort.control to modulePort.control;
    }
}
```

### Generated round 1 (valid=False)

```sysml
package SpacecraftLogicalInterfaces {

    private import ScalarValues::*;

    /* ============================================================
       Exchangeable payload definitions (transmitted entities)
       ============================================================ */

    item def PowerSupply {
        attribute energyTransfer : Real;    // real-valued energy transfer
    }

    item def HighSlotCommand {
        attribute activationFlag : Boolean; // boolean activation flag
    }

    item def MediumSlotCommand {
        attribute activationFlag : Boolean; // boolean activation flag
    }

    item def LowSlotCommand {
        attribute activationFlag : Boolean; // boolean activation flag
    }

    /* ============================================================
       Directional slot port definitions
       ============================================================ */

    port def HighSlotPort {
        in item powerSupply    : PowerSupply;       // accepts power input
        in item highSlotCommand : HighSlotCommand;   // accepts high-slot command input
    }

    port def MediumSlotPort {
        in item powerSupply      : PowerSupply;       // accepts power input
        in item mediumSlotCommand : MediumSlotCommand; // accepts medium-slot command input
    }

    port def LowSlotPort {
        in item lowSlotCommand : LowSlotCommand;      // accepts low-slot command input only (no power)
    }

    /* ============================================================
       Slot interface definitions
       Hull port mated to conjugated module port (reversed
       directionality), with explicit unidirectional flows
       from the hull port to the module port.
       ============================================================ */

    interface def HighSlotInterface {
        end hullPort   : HighSlotPort;
        end modulePort : ~HighSlotPort;   // conjugated, reversed directionality

        flow from hullPort.powerSupply     to modulePort.powerSupply     : PowerSupply;      // electrical power
        flow from hullPort.highSlotCommand to modulePort.highSlotCommand : HighSlotCommand;  // slot activation command
    }

    interface def MediumSlotInterface {
        end hullPort   : MediumSlotPort;
        end modulePort : ~MediumSlotPort; // conjugated, reversed directionality

        flow from hullPort.powerSupply       to modulePort.powerSupply       : PowerSupply;        // electrical power
        flow from hullPort.mediumSlotCommand to modulePort.mediumSlotCommand : MediumSlotCommand;  // slot activation command
    }

    interface def LowSlotInterface {
        end hullPort   : LowSlotPort;
        end modulePort : ~LowSlotPort;     // conjugated, reversed directionality

        flow from hullPort.lowSlotCommand to modulePort.lowSlotCommand : LowSlotCommand;          // slot activation command (no power)
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input ':'",
    "count": 4,
    "lines": [
      54,
      55,
      62,
      63
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '.'",
    "count": 4,
    "lines": [
      54,
      55,
      62,
      63
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing '}' at 'powerSupply'",
    "count": 2,
    "lines": [
      54,
      62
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
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'hullPort'.",
    "count": 2,
    "lines": [
      55,
      63
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'modulePort'.",
    "count": 2,
    "lines": [
      55,
      63
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'MediumSlotPort'.",
    "count": 1,
    "lines": [
      59
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to ConjugatedPortDefinition '~MediumSlotPort'.",
    "count": 1,
    "lines": [
      60
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'PowerSupply'.",
    "count": 1,
    "lines": [
      62
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'MediumSlotCommand'.",
    "count": 1,
    "lines": [
      63
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must have at least two related elements",
    "count": 4,
    "lines": [
      54,
      55,
      62,
      63
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot identify flow end (use dot notation)",
    "count": 4,
    "lines": [
      54,
      55,
      62,
      63
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Subsetting/redefining feature must be constant if subsetted/redefined feature is constant",
    "count": 2,
    "lines": [
      54,
      62
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An association end must have exactly one type",
    "count": 1,
    "lines": [
      60
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A port must be typed by port definitions.",
    "count": 1,
    "lines": [
      59
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 4,
    "lines": [
      62,
      63
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 35,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 35,
    "errors_after_import": 35,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input ':'",
        "count": 4,
        "lines": [
          54,
          55,
          62,
          63
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '.'",
        "count": 4,
        "lines": [
          54,
          55,
          62,
          63
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing '}' at 'powerSupply'",
        "count": 2,
        "lines": [
          54,
          62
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
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'hullPort'.",
        "count": 2,
        "lines": [
          55,
          63
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'modulePort'.",
        "count": 2,
        "lines": [
          55,
          63
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'MediumSlotPort'.",
        "count": 1,
        "lines": [
          59
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to ConjugatedPortDefinition '~MediumSlotPort'.",
        "count": 1,
        "lines": [
          60
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'PowerSupply'.",
        "count": 1,
        "lines": [
          62
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'MediumSlotCommand'.",
        "count": 1,
        "lines": [
          63
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must have at least two related elements",
        "count": 4,
        "lines": [
          54,
          55,
          62,
          63
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cannot identify flow end (use dot notation)",
        "count": 4,
        "lines": [
          54,
          55,
          62,
          63
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Subsetting/redefining feature must be constant if subsetted/redefined feature is constant",
        "count": 2,
        "lines": [
          54,
          62
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An association end must have exactly one type",
        "count": 1,
        "lines": [
          60
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A port must be typed by port definitions.",
        "count": 1,
        "lines": [
          59
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 4,
        "lines": [
          62,
          63
        ]
      }
    ]
  }
]
```

## blind_016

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

## blind_017

### Requirement

Specify an engineering design rationale and trade study model named RationaleMetadataExample that documents the selection of an engine configuration. Define a baseline engine component along with two candidate variants, engine4cyl and engine6cyl, each extending the engine component. Incorporate a trade study analysis named engineTradeOffAnalysis that evaluates the set of two subject alternatives, engine4cyl and engine6cyl, and outputs a return value named selectedEngine derived from the engine baseline. Attach a Rationale metadata annotation named engineSelectionRationale directly to the engine4cyl component to record the justification for choosing that variant. Configure engineSelectionRationale with explanatory text referencing engineTradeOffAnalysis and bind its explanation field directly to the engineTradeOffAnalysis element, establishing traceable engineering provenance between the selected component and its supporting trade-off evaluation.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 0,
  "usages": 9,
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
package RationaleMetadataExample {
	private import ModelingMetadata::Rationale;
	
    /* Example: the following provides the rationale for selecting the engine4cyl based on a trade study analysis. 
    The rationale could be contained in the vehicle configuration with the selected engine */
    
    part engine;
    part engine4cyl :> engine;
    part engine6cyl :> engine;
    
    metadata engineSelectionRationale : Rationale about engine4cyl {
    	text = "This rationale for selecting the engine4cyl refers to the engineTradeOffAnalysis.";
    	explanation = engineTradeOffAnalysis;
    }
    
    private import TradeStudies::*;
    analysis engineTradeOffAnalysis:TradeStudy{
        subject alternatives :> engine [2] = (engine4cyl, engine6cyl);

        /* ... */
        
        return selectedEngine :> engine;
     }
}
```

### Generated round 1 (valid=False)

```sysml
package RationaleMetadataExample {
    private import Base::Anything;

    doc /* Rationale and trade study model documenting the selection of an engine configuration. */

    metadata def Rationale {
        doc /* Metadata annotation recording the justification for a design decision. */
        attribute explanation : Anything[0..*];
    }

    part def Engine {
        doc /* Baseline engine configuration from which the candidate variants are derived. */
    }

    part engine : Engine {
        doc /* Baseline engine component. */
    }

    part engine4cyl :> engine {
        doc /* Four-cylinder candidate variant extending the baseline engine; the selected configuration. */

        metadata engineSelectionRationale : Rationale {
            doc /* engine4cyl is chosen on the basis of the engineTradeOffAnalysis trade study. */
            attribute :>> explanation = engineTradeOffAnalysis;
        }
    }

    part engine6cyl :> engine {
        doc /* Six-cylinder candidate variant extending the baseline engine. */
    }

    analysis engineTradeOffAnalysis {
        doc /* Trade study evaluating the set of two candidate engine configurations. */
        subject alternatives : Engine[2] = (engine4cyl, engine6cyl);
        return selectedEngine : Engine;
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input ':>>' expecting 'def'",
    "count": 1,
    "lines": [
      24
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 1,
    "lines": [
      24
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
        "message": "mismatched input ':>>' expecting 'def'",
        "count": 1,
        "lines": [
          24
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 1,
        "lines": [
          24
        ]
      }
    ]
  }
]
```

## blind_018

### Requirement

Specify a building room connectivity and physical flow model named RoomModel divided into RoomDefinitionModelLibrary and Room_Configuration. Inside RoomDefinitionModelLibrary, define four conveyed item types, Air, Furniture, Student, and Teacher, in Flow_Definitions, and two directional port types in Port_Definitions: EntryWay_to_Classroom accepting student, teacher, furniture, and air inputs, and EntryWay_to_Storageroom accepting furniture and air inputs. In Part_Definitions, define Classroom with port classEntry, Storageroom with port storageEntry, and Hallway with two mating reversed ports, hallExit_to_Classroom and hallExit_to_Storageroom, providing matching output interfaces. Inside Room_Configuration, assemble a roomContext part containing Classroom c, Storageroom s, and Hallway h. Establish six explicit item flows routing Air, Furniture, Student, and Teacher from h.hallExit_to_Classroom to c.classEntry, and routing Air and Furniture from h.hallExit_to_Storageroom to s.storageEntry.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 9,
  "usages": 32,
  "ports": 6,
  "conjugated_ports": 2,
  "connections": 0,
  "flows": 6,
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
// SysML v2 Interpretation of the SysML v1 Room Connection Example
package RoomModel { 
    package RoomDefinitionModelLibrary{
        private import Port_Definitions::*;
        private import Flow_Definitions::*;
        package Part_Definitions{
            // Rooms
            part def Classroom {
                port classEntry: EntryWay_to_Classroom;
            }
            part def Storageroom {
                port storageEntry: EntryWay_to_Storageroom;
            }
            part def Hallway {
                // conjugate ports with ~
                port hallExit_to_Classroom: ~EntryWay_to_Classroom;
                port hallExit_to_Storageroom: ~EntryWay_to_Storageroom;
            }
        }
        package Port_Definitions{
            port def EntryWay_to_Classroom {
                //flow properties
                in ref student:Student;
                in ref teacher:Teacher;
                in ref furniture:Furniture;
                in ref air:Air;
            }
            port def EntryWay_to_Storageroom {
                //flow properties
                in ref furniture:  Furniture;
                in ref air: Air;
            }
        }
        package Flow_Definitions {
                // Conveyed items between Hallway, Classroom, and Storageroom
                part def Air;
                part def Furniture;
                part def Student;
                part def Teacher;
        }
    }
    package Room_Configuration{
        // defining the parts and their interconnection in context 
        private import RoomDefinitionModelLibrary::*;
        private import RoomDefinitionModelLibrary::Part_Definitions::*;
        private import RoomDefinitionModelLibrary::Port_Definitions::*;
        private import RoomDefinitionModelLibrary::Flow_Definitions::*;
        part roomContext{
            part c:Classroom;
            part s:Storageroom;
            part h:Hallway;
            
    		//  Connectors and item flows between hallway and classroom
            flow HallToClassroom_Air
                from h.hallExit_to_Classroom.air
                to c.classEntry.air;
            flow HallToClassroom_Furniture
                from h.hallExit_to_Classroom.furniture
                to c.classEntry.furniture;
            flow HallToClassroom_Student
                from h.hallExit_to_Classroom.student
                to c.classEntry.student;
            flow HallToClassroom_Teacher
                from h.hallExit_to_Classroom.teacher
                to c.classEntry.teacher;
            flow HallToStorageroom_Air
                from h.hallExit_to_Storageroom.air
                to s.storageEntry.air;
            flow HallToStorageroom_Furniture
                from h.hallExit_to_Storageroom.furniture
                to s.storageEntry.furniture;
        }
    }
}




```

### Generated round 1 (valid=False)

```sysml
package RoomModel {

    package RoomDefinitionModelLibrary {

        package Flow_Definitions {
            item def Air;
            item def Furniture;
            item def Student;
            item def Teacher;
        }

        package Port_Definitions {
            import Flow_Definitions::*;

            port def EntryWay_to_Classroom {
                in item student : Student;
                in item teacher : Teacher;
                in item furniture : Furniture;
                in item air : Air;
            }

            port def EntryWay_to_Storageroom {
                in item furniture : Furniture;
                in item air : Air;
            }
        }

        package Part_Definitions {
            import Port_Definitions::*;

            part def Classroom {
                port classEntry : EntryWay_to_Classroom;
            }

            part def Storageroom {
                port storageEntry : EntryWay_to_Storageroom;
            }

            part def Hallway {
                port hallExit_to_Classroom : ~EntryWay_to_Classroom;
                port hallExit_to_Storageroom : ~EntryWay_to_Storageroom;
            }
        }
    }

    package Room_Configuration {
        import RoomDefinitionModelLibrary::Flow_Definitions::*;
        import RoomDefinitionModelLibrary::Port_Definitions::*;
        import RoomDefinitionModelLibrary::Part_Definitions::*;

        part roomContext {
            part c : Classroom;
            part s : Storageroom;
            part h : Hallway;

            connect h.hallExit_to_Classroom to c.classEntry;
            connect h.hallExit_to_Storageroom to s.storageEntry;

            flow airToClassroom of Air
                from h.hallExit_to_Classroom
                to c.classEntry;

            flow furnitureToClassroom of Furniture
                from h.hallExit_to_Classroom
                to c.classEntry;

            flow studentToClassroom of Student
                from h.hallExit_to_Classroom
                to c.classEntry;

            flow teacherToClassroom of Teacher
                from h.hallExit_to_Classroom
                to c.classEntry;

            flow airToStorageroom of Air
                from h.hallExit_to_Storageroom
                to s.storageEntry;

            flow furnitureToStorageroom of Furniture
                from h.hallExit_to_Storageroom
                to s.storageEntry;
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
    "count": 2,
    "lines": [
      13,
      29
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 2,
    "lines": [
      13,
      29
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at '}'",
    "count": 1,
    "lines": [
      44
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Student'.",
    "count": 1,
    "lines": [
      16
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Teacher'.",
    "count": 1,
    "lines": [
      17
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Furniture'.",
    "count": 2,
    "lines": [
      18,
      23
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'Air'.",
    "count": 2,
    "lines": [
      19,
      24
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'EntryWay_to_Classroom'.",
    "count": 1,
    "lines": [
      32
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'EntryWay_to_Storageroom'.",
    "count": 1,
    "lines": [
      36
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to ConjugatedPortDefinition '~EntryWay_to_Classroom'.",
    "count": 1,
    "lines": [
      40
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to ConjugatedPortDefinition '~EntryWay_to_Storageroom'.",
    "count": 1,
    "lines": [
      41
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 2,
    "lines": [
      5,
      13
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An occurrence, item or part must be typed by occurrence definitions.",
    "count": 6,
    "lines": [
      16,
      17,
      18,
      19,
      23,
      24
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A port must be typed by port definitions.",
    "count": 2,
    "lines": [
      32,
      36
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 23,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 23,
    "errors_after_import": 23,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 2,
        "lines": [
          13,
          29
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 2,
        "lines": [
          13,
          29
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at '}'",
        "count": 1,
        "lines": [
          44
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Student'.",
        "count": 1,
        "lines": [
          16
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Teacher'.",
        "count": 1,
        "lines": [
          17
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Furniture'.",
        "count": 2,
        "lines": [
          18,
          23
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'Air'.",
        "count": 2,
        "lines": [
          19,
          24
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'EntryWay_to_Classroom'.",
        "count": 1,
        "lines": [
          32
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'EntryWay_to_Storageroom'.",
        "count": 1,
        "lines": [
          36
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to ConjugatedPortDefinition '~EntryWay_to_Classroom'.",
        "count": 1,
        "lines": [
          40
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to ConjugatedPortDefinition '~EntryWay_to_Storageroom'.",
        "count": 1,
        "lines": [
          41
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 2,
        "lines": [
          5,
          13
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An occurrence, item or part must be typed by occurrence definitions.",
        "count": 6,
        "lines": [
          16,
          17,
          18,
          19,
          23,
          24
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A port must be typed by port definitions.",
        "count": 2,
        "lines": [
          32,
          36
        ]
      }
    ]
  }
]
```

## blind_019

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

## blind_020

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
package ProductSelectionAssociationModel {
    doc /* Product-selection association model: shopping carts and products are
         * related by an association (connection) whose ends are unowned,
         * bidirectional crossing ends.
         */

    private import ScalarValues::*;

    item def SelectionInformation {
        doc /* Information describing the selection of a product for a cart. */
    }

    part def Product {
        doc /* A product references the (at most one) cart that encloses it. */
        ref part enclosingCart : ShoppingCart[0..1];
    }

    part def ShoppingCart {
        doc /* A shopping cart owns the collection of products selected in it. */
        part selectedProducts : Product[0..*];
    }

    connection def ProductSelection {
        doc /* Bidirectional product-selection association carrying one
             * selection-information item. Both ends are unowned crossing ends
             * with single-item target multiplicity.
             */
        item info : SelectionInformation[1];

        end cart : ShoppingCart[1] crosses Product::enclosingCart;
        end selectedProduct : Product[1] crosses ShoppingCart::selectedProducts;
    }

    connection def SingleProductSelection :> ProductSelection {
        doc /* Derived selection variant restricting the selected-product end
             * to zero or one product.
             */
        end :>> selectedProduct[0..1];
    }

    part def OnlineCustomer {
        doc /* Online customer owning selection information, one shopping cart
             * and zero or more products, linked by two product selections.
             */
        item selectionInfo : SelectionInformation[1];
        part cart : ShoppingCart[1];
        part products : Product[0..*];

        connection selection1 : ProductSelection connect cart to products {
            item :>> info = selectionInfo;
        }

        connection selection2 : ProductSelection connect (cart[1], products[1]) {
            item :>> info = selectionInfo;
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
    "message": "missing ',' at '['",
    "count": 1,
    "lines": [
      53
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input ','",
    "count": 1,
    "lines": [
      53
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input '[' expecting ')'",
    "count": 1,
    "lines": [
      53
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      57
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'info'.",
    "count": 1,
    "lines": [
      54
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must be an accessible feature (use dot notation for nesting)",
    "count": 2,
    "lines": [
      30,
      31
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cross subsetting must chain through an opposite end feature",
    "count": 2,
    "lines": [
      30,
      31
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An association end must have exactly one type",
    "count": 1,
    "lines": [
      38
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "End feature must have multiplicity 1",
    "count": 1,
    "lines": [
      38
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot have more than two ends",
    "count": 1,
    "lines": [
      53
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
        "message": "missing ',' at '['",
        "count": 1,
        "lines": [
          53
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input ','",
        "count": 1,
        "lines": [
          53
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input '[' expecting ')'",
        "count": 1,
        "lines": [
          53
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          57
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'info'.",
        "count": 1,
        "lines": [
          54
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must be an accessible feature (use dot notation for nesting)",
        "count": 2,
        "lines": [
          30,
          31
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cross subsetting must chain through an opposite end feature",
        "count": 2,
        "lines": [
          30,
          31
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An association end must have exactly one type",
        "count": 1,
        "lines": [
          38
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "End feature must have multiplicity 1",
        "count": 1,
        "lines": [
          38
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cannot have more than two ends",
        "count": 1,
        "lines": [
          53
        ]
      }
    ]
  }
]
```

## blind_021

### Requirement

Specify a temporal individual entity model named JohnIndividualExample that represents individuals, time slices, and eligibility constraints for presidential office. Define a Person class with a natural-number age attribute and zero or more asPresident time slices capturing periods spent serving as president. Define John as a unique individual derived from Person, representing at most one specific person. Define a Country class referencing zero or one presidentOfCountry typed as a Person during their asPresident periods. Define UnitedStates as a unique individual country with a single instance that always requires exactly one presidentOfUS, refining presidentOfCountry and enforcing an asserted minimum age constraint of at least 35 years. Finally, model the individual instance UnitedStatesWithJohnAsPresident containing zero or more UnitedStatesWhenJohnIsPresident time slices in which the presidentOfUS reference is bound to John.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 4,
  "usages": 8,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 0,
  "constraints": 0,
  "attributes": 1
}
```

### Reference model

```sysml
package JohnIndividualExample {
	
	item def Person {
		doc	
		/*
		 * This is the definition of the class of persons, each of whom has an age.
		 */

		attribute age : ScalarValues::Natural;		
		
		timeslice asPresident : Person [0..*] {
			doc
			/*
			 * These are the periods during which a Person is president.
			 */
		}
	}
	
	individual item def John :> Person {
		doc
		/*
		 * This the definition of the individual Person who is John.
		 * There is at most one such person.
		 */
	}
	
	item def Country {
		doc
		/*
		 * This is the definition of the class of countries, each of which may have 
		 * at most one president (at any point in time).
		 */
		ref presidentOfCountry[0..1] : Person :> presidentOfCountry.asPresident;
	}
	
	individual item def UnitedStates :> Country {
		doc
		/*
		 * This is the definition of the individual country that is the
		 * United States. It contains a single instance. The United States
		 * always has a president who must be at least 35 years old.
		 */
		 
		ref presidentOfUS[1] :>> presidentOfCountry {
	   		assert constraint { age >= 35 } 
	  	}
	}
	
	individual UnitedStatesWithJohnAsPresident : UnitedStates {
    	timeslice item UnitedStatesWhenJohnIsPresident[*] : UnitedStates {
    		doc
    		/*
    		 * These are the time slices of the United States during
    		 * which John is president of the United States.
    		 */
    		ref :>> presidentOfUS : John;
    	}
	}
}
```

### Generated round 1 (valid=False)

```sysml
package JohnIndividualExample {
    private import ScalarValues::*;

    slice def AsPresidentTimeSlice;

    part def Person {
        attribute age : Natural;
        constraint { age >= 0 }
        slice asPresident : AsPresidentTimeSlice[0..*];
    }

    individual John : Person;

    part def Country {
        reference presidentOfCountry : Person[0..1];
        constraint {
            presidentOfCountry == null or presidentOfCountry.asPresident->notEmpty()
        }
    }

    individual UnitedStates : Country {
        reference presidentOfUS : Person[1] refines presidentOfCountry;
        constraint {
            presidentOfUS.age >= 35
        }
    }

    slice def UnitedStatesWhenJohnIsPresident : UnitedStates {
        constraint {
            presidentOfUS == John
        }
    }

    individual UnitedStatesWithJohnAsPresident : UnitedStates {
        reference presidentOfUS = John;
        slice whenJohnIsPresident : UnitedStatesWhenJohnIsPresident[0..*];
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
      4,
      28
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'asPresident'",
    "count": 1,
    "lines": [
      9
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'presidentOfCountry'",
    "count": 2,
    "lines": [
      15,
      22
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'presidentOfUS'",
    "count": 2,
    "lines": [
      22,
      35
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'refines'",
    "count": 1,
    "lines": [
      22
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'whenJohnIsPresident'",
    "count": 1,
    "lines": [
      36
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'notEmpty'.",
    "count": 1,
    "lines": [
      17
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 2,
    "lines": [
      4,
      28
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 3,
    "lines": [
      9,
      28,
      36
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An individual must be typed by one individual definition.",
    "count": 3,
    "lines": [
      12,
      21,
      34
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must invoke a behavior or a behavioral feature",
    "count": 1,
    "lines": [
      17
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'reference' from Country",
    "count": 1,
    "lines": [
      22
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'presidentOfCountry' from Country",
    "count": 1,
    "lines": [
      22
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'reference' from Country, UnitedStates",
    "count": 4,
    "lines": [
      28,
      35,
      34,
      36
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'presidentOfCountry' from Country, UnitedStates",
    "count": 3,
    "lines": [
      28,
      34,
      36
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
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'presidentOfUS' from UnitedStates",
    "count": 1,
    "lines": [
      35
    ]
  }
]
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
        "message": "no viable alternative at input 'def'",
        "count": 2,
        "lines": [
          4,
          28
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'asPresident'",
        "count": 1,
        "lines": [
          9
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'presidentOfCountry'",
        "count": 2,
        "lines": [
          15,
          22
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'presidentOfUS'",
        "count": 2,
        "lines": [
          22,
          35
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'refines'",
        "count": 1,
        "lines": [
          22
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'whenJohnIsPresident'",
        "count": 1,
        "lines": [
          36
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'notEmpty'.",
        "count": 1,
        "lines": [
          17
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 2,
        "lines": [
          4,
          28
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 3,
        "lines": [
          9,
          28,
          36
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An individual must be typed by one individual definition.",
        "count": 3,
        "lines": [
          12,
          21,
          34
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must invoke a behavior or a behavioral feature",
        "count": 1,
        "lines": [
          17
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'reference' from Country",
        "count": 1,
        "lines": [
          22
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'presidentOfCountry' from Country",
        "count": 1,
        "lines": [
          22
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'reference' from Country, UnitedStates",
        "count": 4,
        "lines": [
          28,
          35,
          34,
          36
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'presidentOfCountry' from Country, UnitedStates",
        "count": 3,
        "lines": [
          28,
          34,
          36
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
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'presidentOfUS' from UnitedStates",
        "count": 1,
        "lines": [
          35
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
    private import ScalarValues::*;

    item def DriveTorque;
    item def MountingTorque;

    port def DriveOutputPort {
        out item driveTorque : DriveTorque;
    }

    port def DriveInputPort {
        in item driveTorque : DriveTorque;
    }

    port def AxleMountPort {
        out item transferredTorque : MountingTorque;
    }

    port def HubPort {
        in item transferredTorque : MountingTorque;
    }

    interface def DriveInterface {
        end outputEnd : DriveOutputPort;
        end inputEnd : DriveInputPort;
    }

    interface def MountingInterface {
        end axleEnd : AxleMountPort;
        end hubEnd : HubPort;
    }

    part def Lugbolt {
    }

    part def NarrowRimLugbolt :> Lugbolt {
        attribute tighteningTorque : Real = 10.0 [SI::N*SI::m];
    }

    part def WideRimLugbolt :> Lugbolt {
        attribute tighteningTorque : Real = 20.0 [SI::N*SI::m];
    }

    part def Wheel {
        port hub : HubPort;
        attribute mass : Real;
    }

    part def NarrowRimWheel :> Wheel {
        part lugbolts : NarrowRimLugbolt [4..5];
    }

    part def WideRimWheel :> Wheel {
        part lugbolts : WideRimLugbolt [4..6];
    }

    part def NarrowRimWheel4 :> NarrowRimWheel {
        part lugbolts : NarrowRimLugbolt [4] redefines NarrowRimWheel::lugbolts;
    }

    part def WideRimWheel6 :> WideRimWheel {
        part lugbolts : WideRimLugbolt [6] redefines WideRimWheel::lugbolts;
    }

    part def Axle {
        port leftMount : AxleMountPort;
        port rightMount : AxleMountPort;
        port inputDrive : DriveInputPort;
        attribute mass : Real;
    }

    part def AxleAssembly {
        part axle : Axle;
        attribute mass : Real;
    }

    part def FrontAxleAssembly :> AxleAssembly {
        part leftWheel : NarrowRimWheel;
        part rightWheel : NarrowRimWheel;
    }

    part def RearAxleAssembly :> AxleAssembly {
        part leftWheel : WideRimWheel;
        part rightWheel : WideRimWheel;
    }

    part def BaselineFrontAxleAssembly :> FrontAxleAssembly {
        part leftWheel : NarrowRimWheel4 redefines FrontAxleAssembly::leftWheel;
        part rightWheel : NarrowRimWheel4 redefines FrontAxleAssembly::rightWheel;
    }

    part def BaselineRearAxleAssembly :> RearAxleAssembly {
        part leftWheel : WideRimWheel6 redefines RearAxleAssembly::leftWheel;
        part rightWheel : WideRimWheel6 redefines RearAxleAssembly::rightWheel;
    }

    part def Transmission {
        port outputDrive : DriveOutputPort;
        attribute mass : Real;
    }

    part def Vehicle {
        attribute mass : Real;
        part transmission : Transmission [0..1];
        part frontAxleAssembly : AxleAssembly;
        part rearAxleAssembly : AxleAssembly;
    }

    part def BaselineVehicle :> Vehicle {
        part transmission : Transmission [0] redefines Vehicle::transmission;
        part frontAxleAssembly : BaselineFrontAxleAssembly redefines Vehicle::frontAxleAssembly;
        part rearAxleAssembly : BaselineRearAxleAssembly redefines Vehicle::rearAxleAssembly;
    }

    part def AxleConnectionVehicle :> BaselineVehicle {
        interface frontLeftMount : MountingInterface connect frontAxleAssembly.axle.leftMount to frontAxleAssembly.leftWheel.hub;
        interface frontRightMount : MountingInterface connect frontAxleAssembly.axle.rightMount to frontAxleAssembly.rightWheel.hub;
        interface rearLeftMount : MountingInterface connect rearAxleAssembly.axle.leftMount to rearAxleAssembly.leftWheel.hub;
        interface rearRightMount : MountingInterface connect rearAxleAssembly.axle.rightMount to rearAxleAssembly.rightWheel.hub;
    }

    part def DriveVehicle :> AxleConnectionVehicle {
        part transmission : Transmission [1] redefines BaselineVehicle::transmission;
        interface driveLink : DriveInterface connect transmission.outputDrive to rearAxleAssembly.axle.inputDrive;
    }
}
```

Compiler errors:

```json
[
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Subsetting/redefining feature should not have larger multiplicity upper bound",
    "count": 1,
    "lines": [
      123
    ]
  }
]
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

    item def Data { }

    attribute def Connection {
        attribute incomingData : Data[1];
        attribute outgoingData : Data[1];
    }

    attribute def WirelessConnection :> Connection {
        attribute frequency : FrequencyValue[1];
    }

    attribute def CableConnection :> Connection {
        attribute wireCount : Integer[1];
    }

    attribute def EthernetCableConnection :> CableConnection { }

    attribute def DSLCableConnection :> CableConnection { }

    attribute def Electricity {
        attribute voltage : ElectricPotentialValue[1];
        attribute electricCharge : ElectricCurrentValue[1];
    }

    part def Device {
        attribute connections : Connection[1..*];
        attribute electricalInput : Electricity[1];
    }

    part def WiFiRouter :> Device {
        attribute wirelessConnections : WirelessConnection[1..2] subsets connections;
        attribute ethernetConnections : EthernetCableConnection[1..*] subsets connections;
    }

    part def DSLRouter :> Device {
        attribute dslConnection : DSLCableConnection[1] subsets connections;
        attribute ethernetConnections : EthernetCableConnection[1..*] subsets connections;
    }

    part def MobileDevice :> Device {
        attribute wirelessConnections : WirelessConnection[1..3] subsets connections;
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
      48
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'FrequencyValue'.",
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
    "message": "Couldn't resolve reference to Type 'ElectricPotentialValue'.",
    "count": 1,
    "lines": [
      26
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'ElectricCurrentValue'.",
    "count": 1,
    "lines": [
      27
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 6,
    "lines": [
      9,
      10,
      14,
      18,
      26,
      27
    ]
  }
]
```

### Generated round 2 (valid=True)

```sysml
package NetworkHardware {
    attribute def Data { }

    attribute def Connection {
        attribute incomingData : Data[1];
        attribute outgoingData : Data[1];
    }

    attribute def WirelessConnection :> Connection {
        attribute frequency : SI::FrequencyValue[1];
    }

    attribute def CableConnection :> Connection {
        attribute wireCount : ScalarValues::Integer[1];
    }

    attribute def EthernetCableConnection :> CableConnection { }

    attribute def DSLCableConnection :> CableConnection { }

    attribute def Electricity {
        attribute voltage : SI::ElectricPotentialValue[1];
        attribute electricCharge : SI::ElectricCurrentValue[1];
    }

    part def Device {
        attribute connections : Connection[1..*];
        attribute electricalInput : Electricity[1];
    }

    part def WiFiRouter :> Device {
        attribute wirelessConnections : WirelessConnection[1..2] subsets connections;
        attribute ethernetConnections : EthernetCableConnection[1..*] subsets connections;
    }

    part def DSLRouter :> Device {
        attribute dslConnection : DSLCableConnection[1] subsets connections;
        attribute ethernetConnections : EthernetCableConnection[1..*] subsets connections;
    }

    part def MobileDevice :> Device {
        attribute wirelessConnections : WirelessConnection[1..3] subsets connections;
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
    "error_count_original": 15,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 15,
    "errors_after_import": 15,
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
          48
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'FrequencyValue'.",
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
        "message": "Couldn't resolve reference to Type 'ElectricPotentialValue'.",
        "count": 1,
        "lines": [
          26
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'ElectricCurrentValue'.",
        "count": 1,
        "lines": [
          27
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 6,
        "lines": [
          9,
          10,
          14,
          18,
          26,
          27
        ]
      }
    ]
  }
]
```

## blind_025

### Requirement

Define a ternary product-selection association model representing relationships among e-commerce domain entities: a shopping cart, a product, and a user account. Establish an n-ary relationship structure linking these three item types with explicit end multiplicities so that each product-selection relationship associates zero or one shopping cart, zero or more selected products, and exactly one account. Within each association role, constrain the participating shopping cart, selected product, and account instances to single-item multiplicity. Provide an equivalent variant of the same ternary association that assigns explicit role names to the three connection ends—identifying the cart end, the selected-products end, and the account end—while preserving identical entity types and cardinality bounds across all participating ends.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 5,
  "usages": 12,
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
package ProductSelection_N_ary_SysML {
	
	item def ShoppingCart;
	item def Product;
	item def Account;
	
	// User-specified connection defiation definition
	connection def ProductSelection {
		end [0..1] item cart: ShoppingCart[1];
		end [0..*] item selectedProduct: Product[1];
		end [1..1] item account : Account[1];
	}
	
	// Equivalent connection defiation definition with named end items.
	connection def ProductSelection1 {
		end inCart[0..1] item cart: ShoppingCart[1];
		end selectedProducts[0..*] item selectedProduct: Product[1];
		end withAccount[1..1] item account : Account[1];
	}
	
}
```

### Generated round 1 (valid=False)

```sysml
package ECommerceProductSelection {

    doc
    /*
     * Ternary product-selection association model for the e-commerce domain.
     *
     * A product-selection relationship associates:
     *   - zero or one shopping cart,
     *   - zero or more selected products, and
     *   - exactly one user account.
     *
     * Within every association role, each participating shopping cart,
     * selected product, and account instance is constrained to
     * single-item multiplicity: every end is typed directly by a
     * single-item item definition, so each role value is exactly one
     * ShoppingCart item, one Product item, or one UserAccount item.
     */

    /* ===================================================================== */
    /* Item definitions - the three e-commerce domain entity types           */
    /* ===================================================================== */

    item def ShoppingCart {
        doc /* A shopping cart in which products are collected for checkout. */
    }

    item def Product {
        doc /* A product offered for sale in the e-commerce domain. */
    }

    item def UserAccount {
        doc /* A registered user account of the e-commerce platform. */
    }

    /* ===================================================================== */
    /* Variant 1 - ternary product-selection association (anonymous ends)    */
    /* ===================================================================== */

    association def ProductSelection {
        doc /*
             * N-ary (ternary) relationship structure linking the three item
             * types: shopping cart, selected products, and user account.
             */

        /* Zero-or-one shopping cart end.
           Each participating instance is a single ShoppingCart item. */
        end ShoppingCart [0..1];

        /* Zero-or-more selected-products end.
           Each participating instance is a single Product item. */
        end Product [0..*];

        /* Exactly-one account end.
           Each participating instance is a single UserAccount item. */
        end UserAccount [1];
    }

    /* ===================================================================== */
    /* Variant 2 - equivalent ternary association with explicit role names    */
    /* ===================================================================== */

    association def NamedProductSelection {
        doc /*
             * Equivalent variant of ProductSelection that assigns explicit
             * role names to the three connection ends, while preserving the
             * identical entity types and cardinality bounds on all ends.
             */

        /* The cart end: zero or one ShoppingCart.
           Each participating instance is a single ShoppingCart item. */
        end cart : ShoppingCart [0..1];

        /* The selected-products end: zero or more Products.
           Each participating instance is a single Product item. */
        end selectedProducts : Product [0..*];

        /* The account end: exactly one UserAccount.
           Each participating instance is a single UserAccount item. */
        end account : UserAccount [1];
    }

    /* ===================================================================== */
    /* Illustrative usage of the named ternary association                    */
    /* ===================================================================== */

    part def ECommerceSystem {
        item shoppingCart : ShoppingCart [0..1];
        item selectedProduct : Product [0..*];
        item userAccount : UserAccount [1];

        connect productSelection : NamedProductSelection {
            end cart = shoppingCart;
            end selectedProducts = selectedProduct;
            end account = userAccount;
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
    "message": "no viable alternative at input 'def'",
    "count": 2,
    "lines": [
      39,
      62
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input ':' expecting 'to'",
    "count": 1,
    "lines": [
      91
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'productSelection'.",
    "count": 1,
    "lines": [
      91
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 2,
    "lines": [
      39,
      62
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "End feature must have multiplicity 1",
    "count": 4,
    "lines": [
      47,
      51,
      71,
      75
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must have at least two related elements",
    "count": 1,
    "lines": [
      91
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 5,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 5,
    "errors_after_import": 5,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'def'",
        "count": 2,
        "lines": [
          39,
          62
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input ':' expecting 'to'",
        "count": 1,
        "lines": [
          91
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'productSelection'.",
        "count": 1,
        "lines": [
          91
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 2,
        "lines": [
          39,
          62
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "End feature must have multiplicity 1",
        "count": 4,
        "lines": [
          47,
          51,
          71,
          75
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must have at least two related elements",
        "count": 1,
        "lines": [
          91
        ]
      }
    ]
  }
]
```

## blind_026

### Requirement

Specify a Hybrid SUV requirements hierarchy named HSUVRequirements grounded in standard requirement check types. Define functional requirement UR1.1 Load containing three composite sub-requirements: Passengers, FuelCapacity, and Cargo. Define performance requirement UR1.2 EcoFriendliness containing sub-requirement URI1.2.1 Emissions, specifying that the car shall meet 2010 Kyoto Accord emissions standards as a regulatory limit. Define performance requirement UR1.3 Performance decomposing into Acceleration, Braking, Range, Power, and sub-requirement UR1.3.1 FuelEconomy, which stipulates that the user shall obtain fuel economy exceeding the threshold provided by 95% of cars built in 2004. Also define requirement UR1.4 Ergonomics. Finally, establish a top-level requirement group named HybridSUVSpec that mandates Load, EcoFriendliness, Performance, and Ergonomics by reference so all four top-level stakeholder requirements must be satisfied.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 0,
  "usages": 18,
  "ports": 0,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 0,
  "states": 0,
  "transitions": 0,
  "actions": 0,
  "requirements": 14,
  "constraints": 4,
  "attributes": 0
}
```

### Reference model

```sysml
package HSUVRequirements {
	private import Requirements::*;
	
	requirement <'UR1.1'> Load: FunctionalRequirementCheck {
		// The following requirements are composite sub-requirements.
		requirement Passengers;
		requirement FuelCapacity;
		requirement Cargo;
	}
	
	requirement <'UR1.2'> EcoFriendliness: PerformanceRequirementCheck {
		requirement <'URI1.2.1'> Emissions: PerformanceRequirementCheck {
			/* The car shall meet 2010 Kyoto Accord emissions standards. */
		}
	}
	
	requirement <'UR1.3'> Performance: PerformanceRequirementCheck {
		requirement Acceleration;
		requirement <'UR1.3.1'> FuelEconomy: PerformanceRequirementCheck {
			/* User shall obtain fuel economy better than that provided by
			 * 95% of cars built in 2004.
			 */
		}
		requirement Braking;
		requirement Range;
		requirement Power;
	}
	
	requirement <'UR1.4'> Ergonomics;
	
	// Syntactically, should this be explicitly marked as a "group"?
	requirement HybridSUVSpec {		
		// The following requirements are required by reference.
		require Load;
		require EcoFriendliness;
		require Performance;
		require Ergonomics;
	}
}
```

### Generated round 1 (valid=False)

```sysml
package HSUVRequirements {
	doc /*
	 * Stakeholder requirements hierarchy for the Hybrid SUV (HSUV).
	 * All requirement definitions are grounded in the standard
	 * requirement check types provided by the RequirementCheck library.
	 * The top-level requirement group HybridSUVSpec mandates the four
	 * top-level stakeholder requirements (Load, EcoFriendliness,
	 * Performance, Ergonomics) by reference.
	 */

	private import RequirementCheck::*;
	private import Requirements::*;
	private import ScalarValues::*;

	/* ------------------------------------------------------------------
	 * UR1.1 Load - functional requirement with three composite
	 *             sub-requirements: Passengers, FuelCapacity, Cargo
	 * ------------------------------------------------------------------ */
	requirement def <'UR1.1'> Load :> FunctionalRequirement {
		doc /* The Hybrid SUV shall carry passengers, fuel and cargo. */

		requirement Passengers {
			doc /* The Hybrid SUV shall carry the required passengers. */
		}

		requirement FuelCapacity {
			doc /* The Hybrid SUV shall carry the required fuel capacity. */
		}

		requirement Cargo {
			doc /* The Hybrid SUV shall carry the required cargo. */
		}
	}

	/* ------------------------------------------------------------------
	 * UR1.2 EcoFriendliness - performance requirement with the
	 *                         sub-requirement URI1.2.1 Emissions
	 * ------------------------------------------------------------------ */
	requirement def <'UR1.2'> EcoFriendliness :> PerformanceRequirement {
		doc /* The Hybrid SUV shall be environmentally friendly. */

		requirement <'URI1.2.1'> Emissions {
			doc /*
			 * The car shall meet the 2010 Kyoto Accord emissions standards.
			 * This standard is imposed as a regulatory limit.
			 */

			attribute regulatoryStandard : String = "2010 Kyoto Accord";
			attribute regulatoryStandardYear : Integer = 2010;

			attribute measuredEmissions : Real;
			attribute regulatoryEmissionsLimit : Real;

			require constraint emissionsWithinRegulatoryLimit {
				doc /* Emissions shall not exceed the regulatory limit. */
				measuredEmissions <= regulatoryEmissionsLimit
			}
		}
	}

	/* ------------------------------------------------------------------
	 * UR1.3 Performance - performance requirement decomposed into
	 *                     Acceleration, Braking, Range, Power and
	 *                     UR1.3.1 FuelEconomy
	 * ------------------------------------------------------------------ */
	requirement def <'UR1.3'> Performance :> PerformanceRequirement {
		doc /* The Hybrid SUV shall provide the required performance. */

		requirement Acceleration {
			doc /* The Hybrid SUV shall provide the required acceleration. */
		}

		requirement Braking {
			doc /* The Hybrid SUV shall provide the required braking. */
		}

		requirement Range {
			doc /* The Hybrid SUV shall provide the required driving range. */
		}

		requirement Power {
			doc /* The Hybrid SUV shall provide the required power. */
		}

		requirement <'UR1.3.1'> FuelEconomy {
			doc /*
			 * The user shall obtain fuel economy exceeding the threshold
			 * provided by 95% of the cars built in 2004.
			 */

			attribute benchmarkPercentile : Real = 95.0;
			attribute benchmarkModelYear : Integer = 2004;

			attribute achievedFuelEconomy : Real;
			attribute fuelEconomyThreshold : Real;

			require constraint fuelEconomyAboveBenchmarkThreshold {
				doc /*
				 * Achieved fuel economy shall exceed the fuel economy
				 * threshold of the 95th percentile of 2004 model year cars.
				 */
				achievedFuelEconomy > fuelEconomyThreshold
			}
		}
	}

	/* ------------------------------------------------------------------
	 * UR1.4 Ergonomics
	 * ------------------------------------------------------------------ */
	requirement def <'UR1.4'> Ergonomics {
		doc /* The Hybrid SUV shall satisfy the required ergonomics. */
	}

	/* ------------------------------------------------------------------
	 * UR1 HybridSUVSpec - top-level requirement group mandating, by
	 *                     reference, all four top-level stakeholder
	 *                     requirements. All referenced requirements
	 *                     must be satisfied for the group to be satisfied.
	 * ------------------------------------------------------------------ */
	requirement <'UR1'> HybridSUVSpec {
		doc /*
		 * Specification of the Hybrid SUV: Load, EcoFriendliness,
		 * Performance and Ergonomics are all required to be satisfied.
		 */

		ref requirement <'UR1.1'> load : Load;
		ref requirement <'UR1.2'> ecoFriendliness : EcoFriendliness;
		ref requirement <'UR1.3'> performance : Performance;
		ref requirement <'UR1.4'> ergonomics : Ergonomics;
	}
}
```

Compiler errors:

```json
[
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Classifier 'FunctionalRequirement'.",
    "count": 1,
    "lines": [
      19
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Classifier 'PerformanceRequirement'.",
    "count": 2,
    "lines": [
      39,
      66
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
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
        "message": "Couldn't resolve reference to Classifier 'FunctionalRequirement'.",
        "count": 1,
        "lines": [
          19
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Classifier 'PerformanceRequirement'.",
        "count": 2,
        "lines": [
          39,
          66
        ]
      }
    ]
  }
]
```

## blind_027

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
package VerificationPkg {
    private import ScalarValues::*;

    part def V {
        attribute m : Integer;
    }

    part vv : V;

    requirement def R {
        doc /* Documentation metadata for formal requirement R: attribute m shall be 0. */
        subject target : V;
        require constraint { target.m == 0 }
    }

    requirement r : R;

    verdict def PassVerdict;

    verificationCase def VerificationCase {
        subject v : V;
        objective {
            verify req : R;
        }
        verdict pass : PassVerdict {
            if v.m == 0;
        }
    }

    verificationPlan def VerificationPlan {
        subject v : V;
        objective {
            verify r;
        }
        verificationCase verificationCase : VerificationCase {
            subject = v;
        }
    }

    part verificationContext {
        verificationPlan verificationPlan : VerificationPlan {
            subject = vv;
        }
        verify r by verificationPlan;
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
    "message": "no viable alternative at input 'def'",
    "count": 2,
    "lines": [
      18,
      20
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'subject' expecting '}'",
    "count": 1,
    "lines": [
      21
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "mismatched input 'objective' expecting '}'",
    "count": 1,
    "lines": [
      22
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at '}'",
    "count": 1,
    "lines": [
      24
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'R'.",
    "count": 1,
    "lines": [
      23
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 1,
    "lines": [
      23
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
        "message": "no viable alternative at input 'def'",
        "count": 2,
        "lines": [
          18,
          20
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'subject' expecting '}'",
        "count": 1,
        "lines": [
          21
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'objective' expecting '}'",
        "count": 1,
        "lines": [
          22
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at '}'",
        "count": 1,
        "lines": [
          24
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'R'.",
        "count": 1,
        "lines": [
          23
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 1,
        "lines": [
          23
        ]
      }
    ]
  }
]
```

## blind_028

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
    doc /*
     * Vehicle mass roll-up and constraint verification model.
     * Five alternative vehicle architectures (Vehicle1 through Vehicle5), each
     * aggregating an Engine part eng and a Transmission part trans, whose
     * masses govern the total vehicle mass m.
     */

    import ScalarValues::*;
    import ISQ::*;
    import SI::*;
    import NumericalFunctions::*;

    /* ---------- Component types ---------- */

    part def Engine {
        doc /* Vehicle engine component carrying mass attribute m. */
        attribute m : MassValue;
    }

    part def Transmission {
        doc /* Vehicle transmission component carrying mass attribute m. */
        attribute m : MassValue;
    }

    /* ---------- Reusable constraint definitions ---------- */

    constraint def MassConstraint3 {
        doc /* Total mass equals the sum of the part masses. */
        totalMass : MassValue;
        partMasses : MassValue[0..*];
        totalMass == sum(partMasses);
    }

    constraint def MassConstraint4 {
        doc /* Reusable summation constraint: totalMass equals the sum of partMasses. */
        totalMass : MassValue;
        partMasses : MassValue[0..*];
        totalMass == sum(partMasses);
    }

    constraint def MassLimit {
        doc /* Total mass must not exceed the maximum allowed mass. */
        totalMass : MassValue;
        maxMass : MassValue;
        totalMass <= maxMass;
    }

    /* ---------- Vehicle1: derived mass attribute ---------- */

    part def Vehicle1 {
        doc /* Architecture 1: m is derived directly as eng.m + trans.m. */
        attribute m : MassValue :>> = eng.m + trans.m;
        part eng : Engine;
        part trans : Transmission;
    }

    /* ---------- Vehicle2: inline equality constraint ---------- */

    part def Vehicle2 {
        doc /* Architecture 2: inline equality constraint asserting m == eng.m + trans.m. */
        attribute m : MassValue;
        part eng : Engine;
        part trans : Transmission;
        assert constraint {
            m == eng.m + trans.m;
        }
    }

    /* ---------- Vehicle3: asserted MassConstraint3 ---------- */

    part def Vehicle3 {
        doc /* Architecture 3: MassConstraint3 asserts totalMass == sum(partMasses). */
        attribute m : MassValue;
        part eng : Engine;
        part trans : Transmission;
        assert constraint : MassConstraint3 {
            totalMass = m;
            partMasses = (eng.m, trans.m);
        }
    }

    /* ---------- Vehicle4: bound reusable constraint instance ---------- */

    part def Vehicle4 {
        doc /* Architecture 4: reusable constraint instance mc : MassConstraint4 bound to the summation equation. */
        attribute m : MassValue;
        part eng : Engine;
        part trans : Transmission;
        constraint mc : MassConstraint4 {
            :>> totalMass = m;
            :>> partMasses = (eng.m, trans.m);
        }
    }

    /* ---------- Vehicle5: computed component sum with mass limit ---------- */

    part def Vehicle5 {
        doc /* Architecture 5: m computed as the component sum; MassLimit asserts m <= 2500 kg. */
        attribute m : MassValue :>> = sum((eng.m, trans.m));
        part eng : Engine;
        part trans : Transmission;
        assert constraint : MassLimit {
            totalMass = m;
            maxMass = 2500 [kg];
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
      9
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 4,
    "lines": [
      9,
      10,
      11,
      12
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input ';' expecting '}'",
    "count": 4,
    "lines": [
      32,
      39,
      46,
      66
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '='",
    "count": 2,
    "lines": [
      53,
      100
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '.'",
    "count": 4,
    "lines": [
      53,
      100
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '+'",
    "count": 1,
    "lines": [
      53
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '('",
    "count": 1,
    "lines": [
      100
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input ','",
    "count": 1,
    "lines": [
      100
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input ')'",
    "count": 1,
    "lines": [
      100
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "extraneous input '}' expecting EOF",
    "count": 1,
    "lines": [
      108
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'MassValue'.",
    "count": 13,
    "lines": [
      18,
      23,
      30,
      31,
      37,
      38,
      44,
      45,
      53,
      62,
      74,
      87,
      100
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'sum'.",
    "count": 2,
    "lines": [
      32,
      39
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'kg'.",
    "count": 1,
    "lines": [
      105
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 7,
    "lines": [
      18,
      23,
      53,
      62,
      74,
      87,
      100
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 10,
    "lines": [
      30,
      31,
      37,
      38,
      44,
      45,
      78,
      91,
      92,
      104
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must invoke a behavior or a behavioral feature",
    "count": 2,
    "lines": [
      32,
      39
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of other owned member name",
    "count": 14,
    "lines": [
      53,
      54,
      55,
      100,
      101,
      102
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'totalMass' from MassConstraint3",
    "count": 1,
    "lines": [
      78
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'partMasses' from MassConstraint3",
    "count": 1,
    "lines": [
      79
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'totalMass' from MassLimit",
    "count": 1,
    "lines": [
      104
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Duplicate of inherited member name 'maxMass' from MassLimit",
    "count": 1,
    "lines": [
      105
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Should be a measurement reference (unit).",
    "count": 1,
    "lines": [
      105
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 1,
    "lines": [
      105
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 55,
    "syntax_errors_present": true,
    "probe_executed": false,
    "targeted_imports": [],
    "errors_before_same_runtime": 55,
    "errors_after_import": 55,
    "new_error_introduced": false,
    "diagnostics_after_import": [
      {
        "severity": "error",
        "kind": "syntax",
        "message": "mismatched input 'import' expecting '}'",
        "count": 1,
        "lines": [
          9
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 4,
        "lines": [
          9,
          10,
          11,
          12
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input ';' expecting '}'",
        "count": 4,
        "lines": [
          32,
          39,
          46,
          66
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '='",
        "count": 2,
        "lines": [
          53,
          100
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '.'",
        "count": 4,
        "lines": [
          53,
          100
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '+'",
        "count": 1,
        "lines": [
          53
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '('",
        "count": 1,
        "lines": [
          100
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input ','",
        "count": 1,
        "lines": [
          100
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input ')'",
        "count": 1,
        "lines": [
          100
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "extraneous input '}' expecting EOF",
        "count": 1,
        "lines": [
          108
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'MassValue'.",
        "count": 13,
        "lines": [
          18,
          23,
          30,
          31,
          37,
          38,
          44,
          45,
          53,
          62,
          74,
          87,
          100
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'sum'.",
        "count": 2,
        "lines": [
          32,
          39
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'kg'.",
        "count": 1,
        "lines": [
          105
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 7,
        "lines": [
          18,
          23,
          53,
          62,
          74,
          87,
          100
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 10,
        "lines": [
          30,
          31,
          37,
          38,
          44,
          45,
          78,
          91,
          92,
          104
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must invoke a behavior or a behavioral feature",
        "count": 2,
        "lines": [
          32,
          39
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of other owned member name",
        "count": 14,
        "lines": [
          53,
          54,
          55,
          100,
          101,
          102
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'totalMass' from MassConstraint3",
        "count": 1,
        "lines": [
          78
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'partMasses' from MassConstraint3",
        "count": 1,
        "lines": [
          79
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'totalMass' from MassLimit",
        "count": 1,
        "lines": [
          104
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'maxMass' from MassLimit",
        "count": 1,
        "lines": [
          105
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Should be a measurement reference (unit).",
        "count": 1,
        "lines": [
          105
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 1,
        "lines": [
          105
        ]
      }
    ]
  }
]
```

## blind_029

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
    doc /*
     * Structured engineering verification and mass-evaluation framework
     * for a target system component.
     */

    import ScalarValues::*;
    import ISQ::*;
    import SI::*;

    /* ---------- Structure & Quantities ---------- */

    part def V {
        doc /* Component type representing the system under evaluation. */
        attribute m : MassValue {
            doc /* Intrinsic mass property of the component. */
        }
    }

    part vv : V {
        doc /* Concrete component instance of type V under evaluation. */
    }

    /* ---------- Constraints & Requirements ---------- */

    requirement def AnalysisObjective {
        doc /* Verification criteria that an analytical study must satisfy. */
        subject v : V;
        require constraint {
            /* The analyzed mass shall not exceed the maximum allowed mass. */
            v.m <= 10.0[kg]
        }
    }

    /* ---------- Analysis Cases ---------- */

    analysis def AnalysisCase {
        doc /*
         * Evaluates subject v of type V, links the analysis objective to the
         * analysis result, and computes the mass property v.m.
         */
        subject v : V;

        objective obj : AnalysisObjective;

        return result : MassValue = v.m;
    }

    analysis def AnalysisPlan {
        doc /*
         * Higher-level analysis plan that targets subject v of type V,
         * declares its own documented verification objective, and invokes
         * the nested study analysisCase to return the resulting mass value.
         */
        subject v : V;

        objective obj : AnalysisObjective {
            doc /* Documented verification objective of this analysis plan. */
        }

        /* Nested study invoked by the plan. */
        analysis analysisCase : AnalysisCase;

        /* Resulting mass value returned by the nested analysis case. */
        return result : MassValue = analysisCase.result;
    }

    /* ---------- System Context Assembly ---------- */

    part analysisContext {
        doc /*
         * System context assembly that executes analysisPlan while binding
         * its subject parameter directly to the concrete instance vv, so the
         * requirement verification operates on the physical component.
         */
        perform analysisPlan : AnalysisPlan {
            subject :>> v = vv;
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
      7
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input '::'",
    "count": 3,
    "lines": [
      7,
      8,
      9
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "no viable alternative at input 'subject'",
    "count": 1,
    "lines": [
      77
    ]
  },
  {
    "severity": "error",
    "kind": "syntax",
    "message": "missing EOF at '}'",
    "count": 1,
    "lines": [
      79
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'MassValue'.",
    "count": 3,
    "lines": [
      15,
      46,
      65
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Element 'kg'.",
    "count": 1,
    "lines": [
      31
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'v'.",
    "count": 1,
    "lines": [
      77
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Feature 'analysisPlan'.",
    "count": 1,
    "lines": [
      76
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 1,
    "lines": [
      15
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Should be a measurement reference (unit).",
    "count": 1,
    "lines": [
      31
    ]
  },
  {
    "severity": "warning",
    "kind": "semantic",
    "message": "Bound features should have conforming types",
    "count": 1,
    "lines": [
      31
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Only one subject is allowed.",
    "count": 2,
    "lines": [
      44,
      57
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A usage must be typed by definitions.",
    "count": 2,
    "lines": [
      46,
      65
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must reference an action.",
    "count": 1,
    "lines": [
      76
    ]
  }
]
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
        "message": "mismatched input 'import' expecting '}'",
        "count": 1,
        "lines": [
          7
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input '::'",
        "count": 3,
        "lines": [
          7,
          8,
          9
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "no viable alternative at input 'subject'",
        "count": 1,
        "lines": [
          77
        ]
      },
      {
        "severity": "error",
        "kind": "syntax",
        "message": "missing EOF at '}'",
        "count": 1,
        "lines": [
          79
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Type 'MassValue'.",
        "count": 3,
        "lines": [
          15,
          46,
          65
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Element 'kg'.",
        "count": 1,
        "lines": [
          31
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'v'.",
        "count": 1,
        "lines": [
          77
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Couldn't resolve reference to Feature 'analysisPlan'.",
        "count": 1,
        "lines": [
          76
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "An attribute must be typed by attribute definitions.",
        "count": 1,
        "lines": [
          15
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Should be a measurement reference (unit).",
        "count": 1,
        "lines": [
          31
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Bound features should have conforming types",
        "count": 1,
        "lines": [
          31
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Only one subject is allowed.",
        "count": 2,
        "lines": [
          44,
          57
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A usage must be typed by definitions.",
        "count": 2,
        "lines": [
          46,
          65
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must reference an action.",
        "count": 1,
        "lines": [
          76
        ]
      }
    ]
  }
]
```

## blind_030

### Requirement

This foundational vehicle library defines core mechanical components, directional ports, physical quantities, and mounting interfaces based on international standard quantities. A vehicle is characterized by a mass attribute, while lugbolts carry a tightening torque attribute. Structural elements include transmissions, axle assemblies, axles, wheels, and lugbolts. Each axle exposes left and right mounting point ports, and each wheel provides a hub port.

Three directional port types govern rotational torque exchange: a drive interface accepting input drive torque, an axle mount interface delivering output transferred torque, and a wheel hub interface receiving input applied torque. Finally, a mounting interface connects an axle mount port to a wheel hub port, defining a direct torque flow that transfers rotational torque from the axle to the wheel hub.

### Reference structure summary (no coding labels)

```json
{
  "definitions": 10,
  "usages": 13,
  "ports": 8,
  "conjugated_ports": 0,
  "connections": 0,
  "flows": 1,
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
```

### Generated round 1 (valid=False)

```sysml
package VehicleLibrary {
    import SI::*;

    port def DriveInterface {
        in flow inputDriveTorque : TorqueValue;
    }

    port def AxleMountInterface {
        out flow outputTransferredTorque : TorqueValue;
    }

    port def WheelHubInterface {
        in flow inputAppliedTorque : TorqueValue;
    }

    interface def MountingInterface {
        end axleMountPort : AxleMountInterface;
        end wheelHubPort : WheelHubInterface;
        flow transferredTorque : TorqueValue from axleMountPort to wheelHubPort;
    }

    part def Vehicle {
        attribute mass : MassValue;
    }

    part def Transmission {
    }

    part def AxleAssembly {
    }

    part def Axle {
        port leftMountingPoint : AxleMountInterface;
        port rightMountingPoint : AxleMountInterface;
    }

    part def Wheel {
        port hub : WheelHubInterface;
    }

    part def Lugbolt {
        attribute tighteningTorque : TorqueValue;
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
    "count": 1,
    "lines": [
      2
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
    "message": "Couldn't resolve reference to Type 'TorqueValue'.",
    "count": 5,
    "lines": [
      5,
      9,
      13,
      19,
      42
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Couldn't resolve reference to Type 'MassValue'.",
    "count": 1,
    "lines": [
      23
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "A flow usage must be typed by flow definitions.",
    "count": 4,
    "lines": [
      5,
      9,
      13,
      19
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Must have at least two related elements",
    "count": 1,
    "lines": [
      19
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Cannot identify flow end (use dot notation)",
    "count": 2,
    "lines": [
      19
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "Subsetting/redefining feature must be constant if subsetted/redefined feature is constant",
    "count": 2,
    "lines": [
      19
    ]
  },
  {
    "severity": "error",
    "kind": "semantic",
    "message": "An attribute must be typed by attribute definitions.",
    "count": 2,
    "lines": [
      23,
      42
    ]
  }
]
```

### Neutral import counterfactuals

```json
[
  {
    "error_count_original": 20,
    "syntax_errors_present": true,
    "probe_executed": true,
    "targeted_imports": [
      "ISQ"
    ],
    "errors_before_same_runtime": 20,
    "errors_after_import": 12,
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
          45
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "A flow usage must be typed by flow definitions.",
        "count": 4,
        "lines": [
          6,
          10,
          14,
          20
        ]
      },
      {
        "severity": "warning",
        "kind": "semantic",
        "message": "Duplicate of inherited member name 'self' from Action, DataValue",
        "count": 4,
        "lines": [
          6,
          10,
          14,
          20
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Must have at least two related elements",
        "count": 1,
        "lines": [
          20
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Cannot identify flow end (use dot notation)",
        "count": 2,
        "lines": [
          20
        ]
      },
      {
        "severity": "error",
        "kind": "semantic",
        "message": "Subsetting/redefining feature must be constant if subsetted/redefined feature is constant",
        "count": 2,
        "lines": [
          20
        ]
      }
    ]
  }
]
```
