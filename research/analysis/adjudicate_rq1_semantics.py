"""Clause-level Coder 1 review of the 30 fixed low-topology valid trajectories.

Descriptions/patterns are explicit reviewed decisions, not an automatic F1 classifier.
"""

from __future__ import annotations

import asyncio
import re
from dataclasses import asdict

from causal_triage import PilotSubprocessValidator, masked
from code_rq1_batch import verify_seal
from rq1_common import INTERIM, OUT, ROOT, dump_json, load_jsonl, sha

# (written obligation, source witness regex, optional omission code, absence regex).
REVIEWS = {
    121: [
        (
            "Integer power command and transport time/output fields",
            r"item def PwrCmd|pwrLevel : Integer|attribute (startTime|elapseTime|currentTime)|out item pwrCmd",
        ),
        (
            "Clock equals start plus elapsed duration",
            r"currentTime == startTime \+ elapseTime",
        ),
        (
            "Life endpoints: elapsed 0/2 seconds and command 0/1",
            r"elapseTime == [02] \[s\]|pwrCmd.pwrLevel == [01]$",
        ),
        (
            "Intermediate interval 1 to 1.5 seconds and dynamic twice-elapsed power",
            r"elapseTime == 1(?:\.5)? \[s\]|pwrCmd.pwrLevel == 2 \*",
        ),
    ],
    122: [
        (
            "Mower engine/blade/deck/handle/four wheels and pins",
            r"part (engine|blade|deck|handle|wheel[1-4]|pin[1-4]) :",
        ),
        (
            "Required masses, dimensions, colors and tire/rim data",
            r"attribute (?:.*mass|diameter|width|color|tread).*=",
        ),
        (
            "Five-member engine with iron and zero temperature limit",
            r"part (piston|connectingRod|crankshaft|crankshaftBearing|engineBlock) :|material.*iron|minOperatingTemperature",
        ),
        (
            "Five directional force-loop interfaces and structural wheel mounting",
            r"interface (pistonTo|connectingRodTo|crankshaftTo|bearingTo|blockTo)|connection (engineTo|deckTo|wheelMount)",
        ),
        (
            "Bolt alternatives with length 2 and steel/aluminum masses",
            r"part def (Bolt|SteelBolt|AluminumBolt)|attribute length.*2\.0|mass = 2\.[05]|variant part",
        ),
        (
            "Cutgrass start, push and shutoff order",
            r"then (startEngine|pushMower|shutoffMower);",
        ),
    ],
    123: [
        (
            "Enterprise and generic system types and named enterprise ownership",
            r"part def (Enterprise|System_)|part enterprise_|part system_[ab][12] :",
        ),
        (
            "Same-enterprise composition retains beta references",
            r"ref part system_a2.*enterprise_beta|ref part system_b1.*enterprise_beta|isSystemOfSystems.*false",
        ),
        (
            "True SoS combines alpha and beta existing constituents",
            r"ref part system_a1.*enterprise_alpha|ref part system_a2.*enterprise_beta|isSystemOfSystems.*true",
        ),
    ],
    124: [
        (
            "Foundation, directional torque ports and mounting/drive interfaces",
            r"part def (Vehicle|Transmission|Axle|Wheel|LugBolt)|port def|flow (transferredTorque|transmittedTorque)",
        ),
        (
            "Narrow/wide lug-bolt multiplicities, torque 10/20 and baseline axles",
            r"LugBolt\[4\.\.[56]\]|LugBolt\[[46]\]|tighteningTorque.*(?:10\.0|20\.0)|part redefines (front|rear)AxleAssembly",
        ),
        ("Four wheel mounting links", r"connect (?:front|rear)AxleAssembly.axle"),
        (
            "Third configuration transmission and rear drive torque",
            r"transmission : Transmission\[1\]|connect transmission.driveOut|from transmission.driveOut.driveTorque|to rearAxleAssembly.axle.driveIn.driveTorque",
        ),
    ],
    125: [
        (
            "Reusable operations, fork and timeout branch",
            r"action def (Monitor|Execute|Wait)|fork parallelFork|first parallelFork then timeoutWait",
        ),
        (
            "Monitoring precedes critical operation and both paths reach shared stop",
            r"first monitor then criticalActivity|first criticalActivity then stop|first timeoutWait then stop",
        ),
        ("Shared stop terminates enclosing workflow", r"terminate monitoredActivity;"),
        (
            "Distinct first-branch internal termination step before shared stop is absent",
            r"criticalActivityToStop|action stop|terminate monitoredActivity",
            "S1.2",
            r"\b(?:action|terminate)\s+internal\w*",
        ),
    ],
    126: [
        (
            "Library organization, four item types, directional classroom/storage ports",
            r"package (Room|Flow|Port|Part)|item def|in item",
        ),
        (
            "Classroom/storage and hallway conjugated mating ports",
            r"part def (Classroom|Storageroom|Hallway)|port (classEntry|storageEntry|hallExit)",
        ),
        (
            "Context instances and six explicit typed flows",
            r"part [csh] :|flow of .* from h.hallExit",
        ),
    ],
    127: [
        (
            "Motor, box, camera/FOV dimensions and required placements are recorded",
            r"attribute (radius|height|size[XYZ]|coneAngle|[tr][xyz]) .*=",
        ),
        (
            "Four struts, four motors and camera are present",
            r"part (strut[1-4]|propMotor[1-4]|camera|mainBody) :",
        ),
        (
            "CSG union/difference/intersection are only string tags, without an operational shape relation",
            r"attribute operation : String|part (base|cutout|motor|stayOut|boxA|boxB) :",
            "S1.3",
            r"\b(?:calc|constraint|bind|assert)\b",
        ),
    ],
    128: [
        (
            "Base engine/transmission/optional sunroof, cylinders, ports and torque actions",
            r"part (engine|transmission|sunroof|cylinder)|action def (Generate|Amplify|Provide)|port automotivePort",
        ),
        (
            "Superset compatibility and port/bore constraints",
            r"constraint (fourCylinder|sixCylinder|manualRequires|automaticRequires|portDiameter)|implies|boreDiameter ==",
        ),
        (
            "Concrete four-cylinder/manual and selected torque actions",
            r"part selectedEngine|part selectedTransmission|part omittedSunroof|action selectedProvidePower|action omittedProvidePower",
        ),
        (
            "Behavior-presence booleans are not coupled to actual optional action occurrences",
            r"usesFourCylinderActions|usesSixCylinderActions|action providePower[46] :",
            "S1.3",
            r"(?:providePower[46]|usesFourCylinderActions|usesSixCylinderActions)\s*==\s*(?:providePower[46]|usesFourCylinderActions|usesSixCylinderActions)",
        ),
    ],
    129: [
        (
            "Chassis/wheel/bolt dimensions, datum axes and numerical frame constraints",
            r"attribute (length|width|height|radius|datumLocation|forwardAxis|upwardAxis)|constraint (chassisCentering|wheelMounting)|datum\.(?:front|rear).*==",
        ),
        (
            "Bolt count, pitch and nominal frame positions are present",
            r"EvenBoltPattern|lugBolts : LugBolt|angularInterval|boltPatternFrame.*==",
        ),
        (
            "Frame placements are not attached to the corresponding wheel/lug-bolt occurrences",
            r"part (frontLeftWheel|frontRightWheel|rearLeftWheel|rearRightWheel) : Wheel|part boltFrame[1-5]",
            "S1.3",
            r"\b(?:frontLeftWheel|frontRightWheel|rearLeftWheel|rearRightWheel)\.(?:frame|pose|placement|transform)\b|lugBolts\.[xyz]\b",
        ),
    ],
    131: [
        (
            "Internal battery, external patient and four fault/effect occurrences",
            r"part battery :|ref part patient :|occurrence (batteryDepleted|batteryCannotBeCharged|deviceFailure|therapyDelayed)",
        ),
        (
            "Joint two-cause connection and direct patient-effect connection",
            r"connection batteryFaults|connect \(battery.batteryDepleted|battery.batteryCannotBeCharged,|connection deviceFailureCauses|connect deviceFailure to patient.therapyDelayed",
        ),
        (
            "External patient shared identity is bound in care context",
            r"part externalPatient|bind device.patient = externalPatient",
        ),
    ],
    132: [
        (
            "Reusable operations, concurrent fork and ordered monitor/critical path",
            r"action def (Monitor|Execute|Wait)|fork parallelFork|first parallelFork|first monitor then critical",
        ),
        (
            "First branch goes directly to stop and omits a distinct internal termination step",
            r"first critical then stop|action stop :",
            "S1.2",
            r"\b(?:action|terminate)\s+internal\w*",
        ),
        (
            "Stop implementation contains only documentation and no termination operation",
            r"action def TerminateMonitoredActivity;|action stop :|doc /\* Shared stop",
            "S1.3",
            r"\bterminate\s+",
        ),
    ],
    135: [
        (
            "Four payloads with real energy and Boolean activation",
            r"item def|attribute (energyTransfer|activation)",
        ),
        ("High/medium input power and command, low command only", r"port def|in item"),
        (
            "Three mating interface pairs and five explicit hull-to-module flows",
            r"end (hull|module)|flow flow(Power|Cmd) from hull",
        ),
    ],
    136: [
        (
            "Command/light signal types, directional ports and mating interfaces",
            r"attribute def (OnOffCommand|Light)|port def|end port|flow (commandFlow|lightFlow)",
        ),
        (
            "Three ordered operations linked by succession flows",
            r"action (sendCommand|produceDirectedLight|reflectLight) :|succession flow|from (sendCommand|produceDirectedLight)|to (produceDirectedLight|reflectLight)",
        ),
        (
            "Context participants perform operations with data bindings and allocations",
            r"part (user|flashlight|reflectingSource) :|perform action|bind |connect |allocate illumination",
        ),
    ],
    139: [
        (
            "Trigger items and four operational mode placeholders exist",
            r"item def Vehicle|action (ready|running|paused|stopped);|accept vehicle",
        ),
        (
            "Required branching is replaced by one linear sequence; paused/resume branch is not attached to its stated source",
            r"first ready|then (runningToStopped|stopped|runningToPaused|paused|pausedToRunning|running|pausedToStopped)",
            "S1.2",
            r"\bfirst\s+(?:running|paused)\s+then\b",
        ),
    ],
    140: [
        (
            "V integer m, vv, documented R and r",
            r"part def V|attribute m : Integer|part vv|requirement def R|requirement r",
        ),
        (
            "Case/plan subjects, pass condition, nested case and vv subject binding",
            r"verification def|subject v|v.m == 0|verification verificationCase|bind verificationCase|subject :>> v = vv",
        ),
        (
            "Explicit verification-to-requirement relation is absent despite typed objective and satisfy",
            r"objective verifiedRequirement|satisfy r by vv",
            "S1.3",
            r"\bverify\s+",
        ),
    ],
    141: [
        (
            "Enterprise/system definitions and alpha/beta constituent ownership",
            r"part def (Enterprise|System_)|part enterprise(Alpha|Beta)|part system_[ab][12] :",
        ),
        (
            "Non-SoS retains beta identities; true SoS retains alpha/beta identities",
            r"attribute isSystemOfSystems|ref part system_[ab][12] = enterprise",
        ),
    ],
    142: [
        (
            "Mower structure, dimensions, material and all five engine loop connectors",
            r"part def (Rim|Tire|Blade|Deck|Engine)|attribute (diameter|width|mass|material|minOperatingTemperature)|connection (pistonTo|connectingRodTo|crankshaftTo|bearingTo|blockTo)",
        ),
        (
            "Wheels/pins, structural mounts and cutgrass three-step sequence",
            r"part (wheel[1-4]|pin[1-4])|connection (engineTo|deckTo|pin)|succession first",
        ),
        (
            "Rod alternatives replace required bolt subcomponents; no bolt definition/usage remains",
            r"part def (SteelConnectingRod|AluminumConnectingRod)|variation part connectingRod|attribute length",
            "S1.4",
            r"\bpart\s+(?:def\s+)?\w*[Bb]olt\w*\b",
        ),
        (
            "Named force-port classes lack the requested directional feature modifiers",
            r"port def (ForcePort|OutputForcePort|InputForcePort)|attribute force",
            "S1.1",
            r"\b(?:in|out|inout)\s+(?:item|attribute)?\s*force\b",
        ),
    ],
    143: [
        (
            "Foundation torque interfaces and progressive three configurations",
            r"part def (Lugbolt|NarrowRimWheel|WideRimWheel|BaselineConfiguration|HubConnectedConfiguration|DrivetrainConfiguration)|flow (torqueTransfer|rearDriveTorque)|connect .*Wheel.hubMount",
        ),
        (
            "Individual 1800/1700 kg vehicles, axle and wheel identities",
            r"individual (?:def |frontAxleUnit|rearAxleUnit|trackedWheelUnit|spareWheelUnit|vehicle1800|vehicle1700)|mass = (1800|1700)",
        ),
        (
            "Lifetime/snapshot ordering and same tracked wheel across positions",
            r"timeslice lifetime|snapshot atT[01]|timeIndex = t[01]|bind (frontLeftWheel|frontRightWheel) = trackedWheelUnit|lifetime.startTime|atT0.timeIndex < atT1.timeIndex",
        ),
    ],
    144: [
        (
            "Base structure, cylinder counts and torque action variants",
            r"part (engine|transmission|sunroof|cylinders)|action def|action :>>",
        ),
        (
            "Enum compatibility and concrete four-cylinder/manual/no-sunroof selection",
            r"constraint |implies|part engine : FourCylinderEngine|part transmission : ManualTransmission|part sunroof : Sunroof \[0\.\.0\]",
        ),
        (
            "Choice enums are disconnected from optional component occurrences and actual port/cylinder diameter fields",
            r"attribute (engineChoice|portDiameterChoice|cylinderDiameterChoice)|part (fourCylinderEngine|sixCylinderEngine)|attribute portDiameter|attribute diameter",
            "S1.3",
            r"\b(?:fourCylinderEngine|sixCylinderEngine)\.(?:automotivePort|cylinders)\b",
        ),
    ],
    145: [
        (
            "Power command/time fields, local clock and output",
            r"item def PwrCmd|attribute (pwrLevel|startTime|elapseTime|currentTime)|out item pwrCmd",
        ),
        (
            "Life and transport snapshots with 0/2/1/1.5 and power 0/1/twice elapsed",
            r"timeslice|snapshot|elapseTime =|pwrLevel =",
        ),
    ],
    146: [
        (
            "Cart/Pusher state-space inputs, outputs, velocity, acceleration and physical values",
            r"part def (Cart|Pusher)|attribute def|attribute (mass|force|velocity|accel|pusherForce)",
        ),
        (
            "Derivative input.force/mass, output velocity and all state/data bindings",
            r"accel = input.force / mass|velocity = stateSpace.velocity|bind (getDerivative|getOutput|stateDerivative|output)|perform action cartBehavior",
        ),
        (
            "Pusher output and context coupling to cart input",
            r"force = pusherForce|perform action pusherBehavior|bind pusherBehavior|flow pusherToCartSignal|from pusher.pusherBehavior.output|to cart.cartBehavior.input",
        ),
    ],
    147: [
        (
            "Requirement hierarchy/types/IDs and all composite children",
            r"requirement def|requirement (Passengers|FuelCapacity|Cargo|Acceleration|Braking|Range|Power)|Emissions|FuelEconomy",
        ),
        (
            "2010 Kyoto limit and 95-percent/2004 fuel-economy constraint",
            r"2010|95\.0|2004|measuredEmissions <=|achievedFuelEconomy >",
        ),
        (
            "Top-level group retains all four requirements by reference",
            r"requirement .*HybridSUVSpec|ref requirement",
        ),
    ],
    148: [
        (
            "Connection data, frequency, cable count and electricity quantity attributes",
            r"attribute (incoming|outgoing|frequency|wireCount|electricPotential|electricCharge)",
        ),
        (
            "Generic device connection/electrical multiplicities",
            r"attribute connectionAttributes|attribute electricalInput",
        ),
        (
            "WiFi/DSL/mobile specialization multiplicities",
            r"part def (WiFiRouter|DSLRouter|MobileDevice)|attribute (wirelessConnections|ethernetConnections|dslConnection)",
        ),
    ],
    149: [
        (
            "Base architecture, variants and torque transmission operations",
            r"part def (Engine|Vehicle|FourCylinderEngine|SixCylinderEngine|Transmission)|part cylinders|action def|flow generateTorque",
        ),
        (
            "Superset structure/behavior compatibility and concrete choices",
            r"variation part def|constraint (fourCylinder|sixCylinder|manual|automatic)|:>> (engine|transmission|sunroof|providePower)",
        ),
        (
            "Port diameter is bound to nominal scalar but not actual cylinder diameter occurrences",
            r"cylinderDiameter == engine.nominalCylinderDiameter|attribute diameter : Real|part cylinders",
            "S1.3",
            r"\bcylinders\.diameter\b",
        ),
    ],
    150: [
        (
            "Press manufacturer, asset attributes and straight-side crank count",
            r"enum def PressManufacturer|abstract part def IndustrialPress|attribute (id|name|pressModel|pressManufacturer|tonnage|crankCount)|part def StraightSidePress",
        ),
        (
            "Personnel inheritance and 3/5/7-year technician competencies",
            r"part def (Person|Technician|PressTechnician)|part (alice|bob|charlie)|competencyYears = [357]|competencyType =",
        ),
        (
            "Three presses with identifiers/capacities and shared operator references",
            r"part (heim_4|minster_8|minster_12)|tonnage =|operator =",
        ),
        (
            "November timeslices preserve press and operator identities with consistency constraint",
            r"timeslice .*NovemberOperation|operatedPress =|operatingTechnician =|operatingMonth =|operatedPress.operator == operatingTechnician",
        ),
    ],
}
# Annotation cases differ in wording/line layout but share the same written obligations.
for index in (130, 133, 134, 137, 138):
    REVIEWS[index] = [
        ("Two documentation blocks at container scope", r"\bdoc\b"),
        (
            "Named standalone and cross-referenced secondary comment",
            r"comment .*?(?:[Ss]tandalone|[Cc]ontainerNote|NamedContainerNote)|comment .* about (?:StandaloneComment|standaloneComment|ContainerNote|NamedContainerNote)",
        ),
        (
            "Leaf component C with internal doc, local comment and targeted container reference",
            r"part def C|doc|comment /\*|comment .* about (?:Annotation|ModelContainer)",
        ),
        ("External comment explicitly targets C", r"comment .* about C\b"),
    ]


async def main():
    verify_seal(3)
    rows = load_jsonl(INTERIM / "silent_omission_batch.jsonl")
    validator = PilotSubprocessValidator(
        tooling_dir=ROOT / "backend/tooling/sysml-validator", use_daemon=True
    )
    results = []
    try:
        for row in rows:
            source = row["rounds"][-1]["source"]
            compiled = await validator.validate(source)
            assert compiled.validator_version == "0.63.1" and compiled.valid
            obligations = []
            for item in REVIEWS[int(row["annotation_id"][4:])]:
                description, pattern, *gap = item
                anchors = [
                    {"line": n, "text": line}
                    for n, line in enumerate(source.splitlines(), 1)
                    if re.search(pattern, line)
                ]
                assert anchors, (row["annotation_id"], description)
                absent = gap[1] if gap else None
                assert not absent or not re.search(absent, masked(source)), (
                    row["annotation_id"],
                    absent,
                )
                obligations.append(
                    {
                        "written_obligation": description,
                        "source_pattern": pattern,
                        "source_anchors": anchors,
                        "judgment": "missing_or_weakened" if gap else "source_covered",
                        "code": gap[0] if gap else None,
                        "absent_code_patterns": [absent] if absent else [],
                    }
                )
            labels = sorted({o["code"] for o in obligations if o["code"]})
            results.append(
                {
                    "annotation_id": row["annotation_id"],
                    "sample_id": row["sample_id"],
                    "model": row["model"],
                    "baseline": row["baseline"],
                    "requirement": row["requirement"],
                    "source_sha256": sha(source),
                    "source": source,
                    "obligations": obligations,
                    "labels": labels,
                    "status": "confirmed_requirement_gap"
                    if labels
                    else "source_requirement_coverage_confirmed",
                    "audit_status": None if labels else "S0.1",
                    "pilot_version": compiled.validator_version,
                    "compiler_valid": compiled.valid,
                    "diagnostics": [asdict(d) for d in compiled.diagnostics],
                    "reviewer": "Coder 1 agent source review; no independent human agreement claimed",
                    "scope": "Written-obligation source adjudication only; no formal equivalence or exhaustive semantic guarantee.",
                }
            )
            dump_json(OUT / "SILENT_SEMANTIC_ADJUDICATIONS.json", results)
            print(row["annotation_id"], labels or ["S0.1"], flush=True)
    finally:
        await validator.aclose()


if __name__ == "__main__":
    asyncio.run(main())
