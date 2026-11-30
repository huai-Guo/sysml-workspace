"""Coder 1 requirement-by-requirement source adjudication of all 30 low-score cases.

The judgments below are authored from source inspection, not inferred from F1.
Anchors locate reproducible evidence; Pilot replays only compilation, not semantic
truth. Covered means source-level requirement coverage, not a formal equivalence
proof or an independent second rating.
"""

from __future__ import annotations

import asyncio

from causal_triage import PilotSubprocessValidator, masked
from rq1_common import INTERIM, OUT, ROOT, dump_json, load_jsonl, sha

# (codes, finding, [(requirement obligation, source anchors)], absent code patterns)
REVIEWS = {
    121: (
        ["S1.3"],
        "All three packages, roles, guarded publication loop and realization mappings exist, but none of the internal transfers is constrained isInstant=true. The explicit instantaneous-transfer obligation is missing.",
        [
            (
                "Signals and three singleton lifelines",
                [
                    "attribute def Subscribe",
                    "attribute def Publish",
                    "attribute def Deliver",
                    "ref part producer : Producer[1]",
                    "ref part server : Server[1]",
                    "ref part consumer : Consumer[1]",
                ],
            ),
            (
                "Message start/completion events bound",
                [
                    "bind subscribeStart = subscribeMessage.start",
                    "bind deliverCompletion = deliverMessage.done",
                ],
            ),
            (
                "Mating ports and conveyed interfaces",
                [
                    "end publicationServerSide : ~PublicationPort",
                    "end subscriptionServerSide : ~SubscriptionPort",
                    "flow publicationFlow of Publish",
                ],
            ),
            (
                "Performed behaviors and guarded loop",
                [
                    "perform action serverBehavior",
                    "if publishedTopic == subscribedTopic then delivering",
                    "first delivering then publishing",
                ],
            ),
            (
                "Realization event/action and multi-hop mapping",
                [
                    "allocate specification.subscribeStart",
                    "message publishHop3",
                    "message deliverHop3",
                ],
            ),
            (
                "Internal flows exist but instantaneous qualifier is absent",
                [
                    "flow publicationOut of Publish",
                    "flow deliveryIn of Deliver",
                    "flow publicationIn of Publish",
                ],
            ),
        ],
        ["isInstant"],
    ),
    122: (
        ["S1.4"],
        "The named one-to-one customer connection inherits ProductSelection's zero-or-many product end and provides no one-to-one end count. Its comment promises a cardinality that the declaration does not impose.",
        [
            (
                "Domain data, cart and product",
                [
                    "attribute def SelectionInformation",
                    "item def ShoppingCart",
                    "item def Product",
                ],
            ),
            (
                "Anonymous/named general and single-product variants",
                [
                    "connection def ProductSelection {",
                    "connection def ProductSelectionWithNamedEnds",
                    "connection def SingleProductSelection",
                    "connection def SingleProductSelectionWithNamedEnds",
                ],
            ),
            (
                "Customer-owned record and bound connections",
                [
                    "attribute selectionInformation : SelectionInformation",
                    "connection cartToProduct",
                    "connection oneCartToOneProduct",
                    "attribute :>> selectionInformation = selectionInformation",
                ],
            ),
            (
                "General zero-or-many end inherited by supposedly counted link",
                [
                    "end Product[0..*] nonunique",
                    "connection oneCartToOneProduct : ProductSelection connect cart to product",
                ],
            ),
        ],
        ["connect [1]"],
    ),
    123: (
        ["S0.1"],
        "Source-level coverage confirmed: singleton enterprises own the specified constituents and both assemblies bind exactly those shared instances. Ownership inequality/classification constraints are stronger than required; extra definitions lower graph precision.",
        [
            (
                "Enterprise and generic system structure",
                [
                    "part def Enterprise",
                    "part def System_a",
                    "part def System_b",
                    "part def System_c1",
                ],
            ),
            (
                "Distinct ownership and constituent contexts",
                [
                    "part enterprise_alpha : Enterprise",
                    "part enterprise_beta : Enterprise",
                    "ref part redefines owningEnterprise = enterprise_alpha",
                    "ref part redefines owningEnterprise = enterprise_beta",
                ],
            ),
            (
                "Non-SoS shares beta's constituents",
                [
                    "constituent1 : System_a = enterprise_beta.system_a2",
                    "constituent2 : System_b = enterprise_beta.system_b1",
                ],
            ),
            (
                "SoS shares alpha/beta constituents and asserts distinct owners",
                [
                    "constituent1 : System_a = enterprise_alpha.system_a1",
                    "constituent2 : System_a = enterprise_beta.system_a2",
                    "constituent1.owningEnterprise != constituent2.owningEnterprise",
                ],
            ),
        ],
        [],
    ),
    124: (
        ["S1.4"],
        "Configuration members are new composite parts and are never bound to the enterprise-owned systems. Owning-enterprise references and Boolean labels do not establish shared constituent identity.",
        [
            (
                "Ownership contexts declare their own members",
                [
                    "part def Enterprise_alpha",
                    "part def Enterprise_beta",
                    "part system_a1 : System_a1",
                    "part system_b1 : System_b1",
                ],
            ),
            (
                "Configurations create additional members",
                [
                    "part def NonSystemOfSystemsConfiguration",
                    "part def SystemOfSystemsConfiguration",
                    "part system_a2 : System_a2",
                ],
            ),
            (
                "Classification is represented by values, not constituent identity bindings",
                [
                    "attribute sameOwningEnterprise",
                    "attribute distinctOwningEnterprises",
                    "part enterprise_alpha : Enterprise_alpha",
                    "part systemOfSystemsAssembly : SystemOfSystemsConfiguration",
                ],
            ),
        ],
        ["bind", "= enterprise_alpha.system_a1", "= enterprise_beta.system_a2"],
    ),
    125: (
        ["S1.3"],
        "The custom StateSpaceDynamics contains derivative/output calculations but no integration/next-state relation or specialization of ContinuousStateSpaceDynamics. It omits continuous evolution although the instantaneous algebraic derivatives and signal path exist.",
        [
            (
                "Cart's mass and four state structures",
                [
                    "attribute mass : MassValue",
                    "attribute def CartInput",
                    "attribute def CartOutput",
                    "attribute def CartState {",
                    "attribute def CartStateDerivative",
                ],
            ),
            (
                "Derivative and output formulas",
                [
                    "accel = input.force / mass",
                    "velocity = stateSpace.velocity",
                    "bind derivative.stateSpace = stateSpace",
                ],
            ),
            (
                "Pusher force and output",
                [
                    "attribute pusherForce : ForceValue",
                    "force = pusherForce",
                    "perform action pusherBehavior",
                ],
            ),
            (
                "Pusher-to-cart data path",
                ["from pusher.pusherBehavior.output", "to cart.cartBehavior.input"],
            ),
            (
                "Custom dynamics defines only static calculations",
                [
                    "action def StateSpaceDynamics",
                    "calc getDerivative",
                    "calc getOutput",
                ],
            ),
        ],
        ["ContinuousStateSpaceDynamics", "Integrate", "getNextState"],
    ),
    126: (
        ["S0.1"],
        "Required vehicle configurations, torque values, wheel counts, individuals and shared-wheel movement are represented. Numeric time attributes plus explicit snapshot ordering are an alternative realization of the stated t0/t1 requirement. No explicit requirement is found absent.",
        [
            (
                "Front/rear wheel counts and torque convention",
                [
                    "tighteningTorque = 10.0",
                    "tighteningTorque = 20.0",
                    "lugbolts : FrontLugbolt[4]",
                    "lugbolts : RearLugbolt[6]",
                ],
            ),
            (
                "Progressive mounting and drive configuration",
                [
                    "part def BaselineConfiguration",
                    "part def HubConnectedConfiguration",
                    "part def DrivetrainConfiguration",
                    "from transmission.driveOut.torque to rearAxle.driveIn.torque",
                ],
            ),
            (
                "Specific vehicles/axles/wheel",
                [
                    "individual vehicle1800",
                    "mass = 1800 [kg]",
                    "individual vehicle1700",
                    "mass = 1700 [kg]",
                    "individual trackedWheelUnit",
                ],
            ),
            (
                "Lifetime, ordered snapshots and identical wheel",
                [
                    "timeslice lifetime",
                    "snapshot atT0",
                    "snapshot atT1",
                    "bind frontLeftWheel = trackedWheelUnit",
                    "bind frontRightWheel = trackedWheelUnit",
                    "atT0.timeIndex < atT1.timeIndex",
                ],
            ),
        ],
        [],
    ),
    127: (
        ["S0.1"],
        "Explicit instance bindings establish both requested enterprise ownership configurations. Initial provisional concern about missing ownership identity was disproved by reading the configuration bodies.",
        [
            (
                "Two enterprise-owned constituent contexts",
                [
                    "part enterpriseAlpha : Enterprise",
                    "part enterpriseBeta : Enterprise",
                    "part system_b1 : System_b",
                ],
            ),
            (
                "Shared-beta configuration",
                [
                    "ref part system_a2 = enterpriseBeta.system_a2",
                    "ref part system_b1 = enterpriseBeta.system_b1",
                ],
            ),
            (
                "Cross-enterprise configuration",
                [
                    "ref part system_a1 = enterpriseAlpha.system_a1",
                    "ref part system_a2 = enterpriseBeta.system_a2",
                ],
            ),
            (
                "SoS classification",
                [
                    "attribute isSystemOfSystems : Boolean = false",
                    "attribute isSystemOfSystems : Boolean = true",
                ],
            ),
        ],
        [],
    ),
    128: (
        ["S1.3"],
        "UseSystem contains documentation rather than a Goal objective relation, and the system part never includes standalone uc2. Other actor/subject bindings and composite uc3 inclusions exist.",
        [
            (
                "UseSystem subject, actor and nested includes",
                [
                    "use case def UseSystem",
                    "subject system : System",
                    "actor user : User",
                    "include uc1",
                    "include uc2",
                    "bind uc2.system = system",
                    "bind uc2.user = user",
                ],
            ),
            (
                "System performs u and owns uc1",
                ["part system : System", "perform u", "use case uc1 : UC1"],
            ),
            (
                "Composite uc3 includes both requested usages",
                ["use case uc3", "include u", "include system.uc1"],
            ),
            (
                "Goal exists but objective trace is absent",
                ["requirement Goal", "satisfy Goal"],
            ),
        ],
        ["objective"],
    ),
    129: (
        ["S0.1"],
        "All explicit termination requirements are present: owned process, active reference, input processor and ordered termination of process then processor. Extra context and bindings explain representation expansion.",
        [
            (
                "Workflow, processor ownership and reference",
                [
                    "action def WorkflowProcess",
                    "action internalProcess : WorkflowProcess",
                    "ref action activeProcess : WorkflowProcess",
                    "bind activeProcess = internalProcess",
                ],
            ),
            (
                "Input and both termination operations",
                [
                    "in item target : Processor",
                    "action terminateProcess terminate target.activeProcess",
                    "action terminateProcessor terminate target",
                ],
            ),
            (
                "Required order and invocation",
                [
                    "then terminateProcess",
                    "then terminateProcessor",
                    "action terminateProcessing : TerminateProcessing",
                    "in item target = processorUnit",
                ],
            ),
        ],
        [],
    ),
    130: (
        ["S0.1"],
        "All declared network attributes, connection multiplicities, data directions and requested SI units are present. Field renaming and extra inheritance alter the topology match without establishing omission.",
        [
            (
                "Bidirectional data and connection details",
                [
                    "attribute incomingData",
                    "attribute outgoingData",
                    "frequency : Real [1] = 0.0 [SI::Hz]",
                    "wireCount : Integer",
                ],
            ),
            (
                "Generic device and electrical units",
                [
                    "connections : Connection [1..*]",
                    "electricalInput : Electricity [1]",
                    "voltage : Real [1] = 0.0 [SI::V]",
                    "ampere : Real [1] = 0.0 [SI::A]",
                ],
            ),
            (
                "Router and mobile multiplicities",
                [
                    "wirelessConnections : WirelessConnection [1..2]",
                    "ethernetCableConnections : EthernetCableConnection [1..*]",
                    "dslCableConnection : DSLCableConnection [1]",
                    "wirelessConnections : WirelessConnection [1..3]",
                ],
            ),
        ],
        [],
    ),
    131: (
        ["S0.1"],
        "Every explicit termination obligation is represented by nested termination actions and a succession. A demonstration instance is additional reference structure, not required by the prompt.",
        [
            (
                "Process ownership and active reference",
                [
                    "action def WorkflowProcess",
                    "action internalProcess : WorkflowProcess",
                    "ref activeWorkflow : WorkflowProcess",
                ],
            ),
            (
                "Input and termination targets",
                [
                    "action def terminateProcessing",
                    "in target : Processor",
                    "terminate target.activeWorkflow",
                    "terminate target;",
                ],
            ),
            (
                "Ordered two-step behavior",
                ["first terminateWorkflow then terminateProcessor"],
            ),
        ],
        [],
    ),
    132: (
        ["S1.1"],
        "The required joint two-cause relation is weakened to two independent binary links. The source comment explicitly justifies this change by an incorrect binary-only assumption; internal battery, referenced patient and downstream cause/effect are present.",
        [
            (
                "Battery's two fault events and patient effect",
                [
                    "occurrence batteryDepletion",
                    "occurrence batteryCannotBeCharged",
                    "occurrence therapyDelayed",
                    "ref part patient : Patient",
                ],
            ),
            (
                "Two independent links instead of a joint multi-cause relation",
                [
                    "connection def MultiCausation :> Causation;",
                    "connect battery.batteryDepletion to deviceFailure",
                    "connect battery.batteryCannotBeCharged to deviceFailure",
                ],
            ),
            (
                "Device-to-patient propagation",
                ["connect deviceFailure to patient.therapyDelayed"],
            ),
        ],
        [],
    ),
    133: (
        ["S1.4"],
        "Dimensions/translations are present, but engineShape records operand names and a textual expression instead of a CSG operation referencing the actual block and cylinder objects.",
        [
            (
                "Car and engine dimensions",
                [
                    "length : LengthValue = 4800 [mm]",
                    "attribute length = 300 [mm]",
                    "attribute width = 190 [mm]",
                    "attribute height = 330 [mm]",
                ],
            ),
            (
                "Private bores and positions",
                [
                    "private part cylinder1 : Cylinder",
                    "private part cylinder2 : Cylinder",
                    "attribute radius = 55 [mm]",
                    "90 [mm] + 2 * 55 [mm] + 20 [mm]",
                ],
            ),
            (
                "Engine placement",
                [
                    "placementFromDatumX = 3800 [mm]",
                    "placementFromDatumY = (1840 [mm] - 190 [mm]) / 2",
                    "placementFromDatumZ = 40 [mm]",
                ],
            ),
            (
                "CSG is textual rather than object-linked",
                [
                    "attribute baseShapeName : String",
                    "attribute subtractedShapeNames : String",
                    'attribute expression = "rawEngineBlock - cylinder1 - cylinder2"',
                ],
            ),
        ],
        [],
    ),
    134: (
        ["S0.1"],
        "Required annotation texts, locale and about-links are present. Top-level documentation is expressed by a localized comment rather than Documentation metaclass; record this representation difference, without inventing a missing text or trace.",
        [
            (
                "Locale-tagged model text and cmt/meta-comment",
                [
                    'comment modelDoc about CommentTest locale "en_US"',
                    "comment cmt",
                    "comment cmt_cmt about cmt",
                ],
            ),
            (
                "External C annotation and internal notes",
                [
                    "comment extC about C",
                    "part def C",
                    "doc /* Component C",
                    "comment engNote about C",
                    "comment cRef about CommentTest",
                ],
            ),
            ("Placeholder A", ["part def A;"]),
        ],
        [],
    ),
    135: (
        ["S0.1"],
        "All four payload types, three input-port types, conjugated interface ends and five explicit payload paths are represented. Activation-field renaming is a metric alignment difference.",
        [
            (
                "Payload scalars",
                [
                    "attribute energyTransfer : Real",
                    "item def HighSlotCommand",
                    "item def MediumSlotCommand",
                    "item def LowSlotCommand",
                    "attribute activation : Boolean",
                ],
            ),
            (
                "Port input obligations",
                [
                    "in item power : PowerSupply",
                    "in item cmd : HighSlotCommand",
                    "in item cmd : MediumSlotCommand",
                    "in item cmd : LowSlotCommand",
                ],
            ),
            (
                "Mating ends and conveyed paths",
                [
                    "end module : ~HighSlotPort",
                    "end module : ~MediumSlotPort",
                    "end module : ~LowSlotPort",
                    "flow flowPower from hull.power to module.power",
                    "flow flowCmd from hull.cmd to module.cmd",
                ],
            ),
        ],
        [],
    ),
    136: (
        ["S0.1"],
        "Foundational mechanical types, ISQ quantity specializations, directional ports and the direct axle-to-hub torque flow are all explicit. Additional assembly structure does not imply missing requirements.",
        [
            (
                "ISQ quantities and mass/torque properties",
                [
                    "attribute def MassQuantity :> ISQ::MassValue",
                    "attribute def TorqueQuantity :> ISQ::TorqueValue",
                    "attribute tighteningTorque : TorqueQuantity",
                    "attribute mass : MassQuantity",
                ],
            ),
            (
                "Mechanical structure",
                [
                    "part def Wheel",
                    "part def Axle",
                    "part def Transmission",
                    "part def AxleAssembly",
                    "part def Vehicle",
                ],
            ),
            (
                "Port directions and torque relation",
                [
                    "in item driveTorque",
                    "out item transferredTorque",
                    "in item appliedTorque",
                    "from axleMount.transferredTorque",
                    "to wheelHub.appliedTorque",
                ],
            ),
        ],
        [],
    ),
    137: (
        ["S0.1"],
        "All requested documentation/comment structures and about-links are present. The component has no parts or attributes. This is a source-covered metric disagreement case.",
        [
            (
                "Two documentation blocks and named/cross comments",
                [
                    "doc /* Documentation block 1",
                    "doc /* Documentation block 2",
                    "comment standaloneComment",
                    "comment secondaryComment about standaloneComment",
                ],
            ),
            (
                "External C and its three internal annotations",
                [
                    "comment externalComment about C",
                    "part def C",
                    "doc /* Internal documentation",
                    "comment /* Unnamed local comment",
                    "comment containerReference about ModelContainer",
                ],
            ),
        ],
        [],
    ),
    138: (
        ["S0.1"],
        "Four payloads and all three directional interfaces with mating conjugation and five named payload paths meet the written slot-interface requirements.",
        [
            (
                "Payload definitions and scalar fields",
                [
                    "item def PowerSupply",
                    "attribute energyTransfer : Real",
                    "item def HighSlotCommand",
                    "item def MediumSlotCommand",
                    "item def LowSlotCommand",
                    "attribute activated : Boolean",
                ],
            ),
            (
                "Input directions and absence of low-slot power",
                [
                    "in item powerIn : PowerSupply",
                    "in item commandIn : HighSlotCommand",
                    "in item commandIn : MediumSlotCommand",
                    "in item commandIn : LowSlotCommand",
                ],
            ),
            (
                "Mating interface ends and payload paths",
                [
                    "modulePort : ~HighSlotPort",
                    "modulePort : ~MediumSlotPort",
                    "modulePort : ~LowSlotPort",
                    "flow highSlotCommandFlow",
                    "flow highSlotPowerFlow",
                    "flow mediumSlotCommandFlow",
                    "flow mediumSlotPowerFlow",
                    "flow lowSlotCommandFlow",
                ],
            ),
        ],
        [],
    ),
    139: (
        ["S0.1"],
        "The required package decomposition, conveyed item types, conjugated hallway ports, assembled participants and all six room payload flows are explicit. Qualified names differ from the reference graph.",
        [
            (
                "Library packages and conveyed types",
                [
                    "package Flow_Definitions",
                    "item def Air",
                    "item def Furniture",
                    "item def Student",
                    "item def Teacher",
                    "package Port_Definitions",
                    "package Part_Definitions",
                ],
            ),
            (
                "Part/port configuration",
                [
                    "port classEntry",
                    "port storageEntry",
                    "port hallExit_to_Classroom : ~",
                    "port hallExit_to_Storageroom : ~",
                    "part roomContext",
                ],
            ),
            (
                "Six flows",
                [
                    "Air from h.hallExit_to_Classroom to c.classEntry",
                    "Furniture from h.hallExit_to_Classroom to c.classEntry",
                    "Student from h.hallExit_to_Classroom to c.classEntry",
                    "Teacher from h.hallExit_to_Classroom to c.classEntry",
                    "Air from h.hallExit_to_Storageroom to s.storageEntry",
                    "Furniture from h.hallExit_to_Storageroom to s.storageEntry",
                ],
            ),
        ],
        [],
    ),
    140: (
        ["S0.1"],
        "All written flashlight structure, directions, flows, performances and ordered three-step roles are represented. Allocation links realize actor assignment through a different structure from the reference's direct performance references; no stronger execution-identity requirement is inferred.",
        [
            (
                "Signals and mating ports",
                [
                    "attribute def OnOffCommand",
                    "attribute def Light",
                    "port commandIn : ~CommandOutPort",
                    "port lightIn : ~LightOutPort",
                ],
            ),
            (
                "Command and light interfaces",
                [
                    "interface commandLink : CommandInterface",
                    "interface lightLink : LightInterface",
                    "flow userCommandFlow",
                    "flow flashlightLightFlow",
                ],
            ),
            (
                "Ordered steps",
                ["succession flow commandToLight", "succession flow lightToReflection"],
            ),
            (
                "Actor performances and realization assignments",
                [
                    "perform action sendCommand",
                    "perform action produceDirectedLight",
                    "perform action reflectLight",
                    "allocate illumination.sendCommand to user.sendCommand",
                    "allocate illumination.produceDirectedLight to flashlight.produceDirectedLight",
                    "allocate illumination.reflectLight to reflectingSource.reflectLight",
                ],
            ),
        ],
        [],
    ),
    141: (
        ["S0.1"],
        "Process ownership/reference, input processor and the explicitly sequenced two termination operations cover every written obligation. Decomposition through helper action definitions explains a graph difference.",
        [
            (
                "Processor behavior and active reference",
                [
                    "action internalProcess : WorkflowProcess",
                    "ref activeWorkflow : WorkflowProcess = internalProcess",
                ],
            ),
            (
                "Termination operations",
                [
                    "terminate process;",
                    "terminate processor;",
                    "action def terminateProcessing",
                    "in target : Processor",
                ],
            ),
            (
                "Parameter bindings and ordering",
                [
                    "in process = target.activeWorkflow",
                    "in processor = target",
                    "first stopWorkflow then stopProcessor",
                ],
            ),
        ],
        [],
    ),
    142: (
        ["S0.1"],
        "Core mechanical types, unit-bound ISQ quantities, three directional port roles and direct torque transfer are all source-covered. Extra torque distribution/assembly relations expand the graph.",
        [
            (
                "Mass and torque unit semantics",
                [
                    "MassQuantity :> ISQ::MassValue",
                    "TorqueQuantity :> ISQ::TorqueValue",
                    "mRef = SI::kg",
                    "mRef = SI::N * SI::m",
                ],
            ),
            (
                "Mechanical types/properties",
                [
                    "part def LugBolt",
                    "attribute tighteningTorque : TorqueQuantity",
                    "part def Wheel",
                    "part def Axle",
                    "part def Transmission",
                    "part def AxleAssembly",
                    "part def Vehicle",
                ],
            ),
            (
                "Direction and direct mounting flow",
                [
                    "in item driveTorque",
                    "out item transferredTorque",
                    "in item appliedTorque",
                    "from axleMountPort.transferredTorque",
                    "to wheelHubPort.appliedTorque",
                ],
            ),
        ],
        [],
    ),
    143: (
        ["S0.1"],
        "Both docs, named and cross-referenced comments, C's internal annotations and the external C comment survive actual source parsing. Long comments change entity/name matching, not requirement coverage.",
        [
            (
                "Top-level docs and comment-to-comment link",
                [
                    "doc /* Primary documentation",
                    "doc /* Secondary documentation",
                    "comment ContainerNote",
                    "comment CrossReferencedContainerNote about ContainerNote",
                ],
            ),
            (
                "C's annotations and external link",
                [
                    "part def C",
                    "doc /* Internal documentation",
                    "comment /* Unnamed local comment",
                    "comment EnclosingContainerReference about AnnotationAndDocumentationModel",
                    "comment ComponentCExternalNote about C",
                ],
            ),
        ],
        [],
    ),
    144: (
        ["S1.1"],
        "Drive and mounting interfaces declare ports/ends but have no flow usages at all; required conveyed torque relations are missing despite connected structural interface usages.",
        [
            (
                "Directional torque ports and empty interface contracts",
                [
                    "out item driveTorque",
                    "in item driveTorque",
                    "out item transferredTorque",
                    "in item transferredTorque",
                    "interface def DriveInterface",
                    "interface def MountingInterface",
                ],
            ),
            (
                "Counts and tightening torques",
                [
                    "lugbolts : NarrowRimLugbolt [4..5]",
                    "lugbolts : WideRimLugbolt [4..6]",
                    "tighteningTorque : Real = 10.0",
                    "tighteningTorque : Real = 20.0",
                ],
            ),
            (
                "Three configurations and structural links",
                [
                    "part def BaselineVehicle",
                    "part def AxleConnectionVehicle",
                    "part def DriveVehicle",
                    "interface driveLink : DriveInterface",
                ],
            ),
        ],
        ["flow"],
    ),
    145: (
        ["S0.1"],
        "Four causal/effect roles, typed/untyped and inline/named links, direct pairwise links and the explicitly requested probability/necessity metadata values are represented. The prompt does not require the exact standard-library metadata implementation.",
        [
            (
                "Four role types and multi-causation ends",
                [
                    "part def CauseEntity1",
                    "part def CauseEntity2",
                    "part def AffectedEntity1",
                    "part def AffectedEntity2",
                    "end cause1",
                    "end cause2",
                    "end effect1",
                    "end effect2",
                ],
            ),
            (
                "Typed/untyped and inline/named constructions",
                [
                    "connection multiCausationTyped",
                    "connection multiCausationUntyped",
                    "connect (occurrence1, item1, part1, operationalAction)",
                    "connect (cause1, cause2, effect1, effect2)",
                ],
            ),
            (
                "Pairwise causation with requested metadata values",
                [
                    "connection occurrenceToPartCausation",
                    "connection itemToActionCausation",
                    "metadata causation : CausationMetadata",
                    ":>> necessity = true",
                    ":>> probability = 0.1",
                ],
            ),
        ],
        [],
    ),
    146: (
        ["S0.1"],
        "Three progressive configurations, explicit torque flows, mating drive/mount ports, lugbolt ranges and baseline four-at-10/six-at-20 refinements cover the written vehicle requirements.",
        [
            (
                "Directional ports and payload paths",
                [
                    "port hub : ~MountPort",
                    "port driveIn : ~DrivePort",
                    "flow transferredTorque",
                    "flow transmittedTorque",
                ],
            ),
            (
                "Wheel template ranges and baseline counts/torques",
                [
                    "LugBolt[4..5]",
                    "LugBolt[4..6]",
                    "LugBolt[4]",
                    "LugBolt[6]",
                    "10.0 [SI::N * SI::m]",
                    "20.0 [SI::N * SI::m]",
                ],
            ),
            (
                "Progressive configurations and rear drive",
                [
                    "part def BaselineConfiguration",
                    "part def ConnectedConfiguration",
                    "part def DrivenConfiguration",
                    "flow rearDriveTorqueFlow",
                    "to rearAxleAssembly.axle.driveIn.driveTorque",
                ],
            ),
        ],
        [],
    ),
    147: (
        ["S0.1"],
        "Network data/electrical attributes and all requested multiplicity refinements are present. SI-qualified quantity type aliases express units by type rather than explicit mRef/value bindings, an acceptable source-level alternative for this prompt.",
        [
            (
                "Data directions, frequency and cable count",
                [
                    "attribute incomingData : Data[1]",
                    "attribute outgoingData : Data[1]",
                    "frequency : SI::FrequencyValue",
                    "wireCount : ScalarValues::Integer",
                ],
            ),
            (
                "Electrical attributes and generic device",
                [
                    "voltage : SI::ElectricPotentialValue",
                    "electricCharge : SI::ElectricCurrentValue",
                    "connections : Connection[1..*]",
                    "electricalInput : Electricity[1]",
                ],
            ),
            (
                "Specialized multiplicities",
                [
                    "WirelessConnection[1..2]",
                    "EthernetCableConnection[1..*]",
                    "DSLCableConnection[1]",
                    "WirelessConnection[1..3]",
                ],
            ),
        ],
        [],
    ),
    148: (
        ["S1.3"],
        "Four scalar equations and loose ordered arrays are declared, but no recurrence/indexed binding connects array elements across time. The explicit ordered time-series coupling requirement is not realized by the scalar current/next constraints alone.",
        [
            (
                "Six real-valued domain quantities",
                [
                    "Horsepower :> Real",
                    "Weight :> Real",
                    "Acceleration :> Real",
                    "Velocity :> Real",
                    "Distance :> Real",
                    "Time :> Real",
                ],
            ),
            (
                "Power, acceleration and scalar updates",
                [
                    "constraint def PowerEquation",
                    "constraint def AccelerationEquation",
                    "constraint def VelocityEquation",
                    "constraint def PositionEquation",
                    "550.0 / 32.0",
                ],
            ),
            (
                "Ordered series declared but scalar bindings do not reference them",
                [
                    "attribute velocities     : Velocity[0..*] ordered",
                    "attribute distances      : Distance[0..*] ordered",
                    "bind dynamics.v1 = currentVelocity",
                    "bind dynamics.v2 = nextVelocity",
                ],
            ),
        ],
        ["velocities#", "velocities[", "distances#", "distances["],
    ),
    149: (
        ["S0.1"],
        "The original attribute-based network obligations remain alongside the expanded port-based realization: multiplicities, SI references, incoming/outgoing data and wire count all have explicit source evidence.",
        [
            (
                "Connection attributes and SI unit references",
                [
                    "attribute incomingData : DataElement[1]",
                    "attribute outgoingData : DataElement[1]",
                    "mRef = SI::Hz",
                    "attribute wireCount : Integer",
                    "mRef = SI::V",
                    "mRef = SI::A",
                ],
            ),
            (
                "Generic device and specialization multiplicities",
                [
                    "attribute connections : Connection[1..*]",
                    "attribute electricalInput : Electricity[1]",
                    "WirelessConnection[1..2]",
                    "EthernetCableConnection[1..*]",
                    "DSLCableConnection[1]",
                    "WirelessConnection[1..3]",
                ],
            ),
            (
                "Additional realization/requirements do not delete original attributes",
                [
                    "port def ConnectionPort",
                    "requirement genericDeviceAttributes",
                    "requirement mobileDeviceConnectivity",
                ],
            ),
        ],
        [],
    ),
    150: (
        ["S0.1"],
        "Exact source duplicate of ann_140 under a different model/baseline trajectory key. The same source-level coverage judgment applies; it is not an additional independent text-level semantic failure.",
        [
            (
                "Signal/interface structure",
                [
                    "attribute def OnOffCommand",
                    "attribute def Light",
                    "port commandIn : ~CommandOutPort",
                    "port lightIn : ~LightOutPort",
                    "interface commandLink",
                    "interface lightLink",
                ],
            ),
            (
                "Ordered actor-assigned action chain",
                [
                    "succession flow commandToLight",
                    "succession flow lightToReflection",
                    "allocate illumination.sendCommand to user.sendCommand",
                    "allocate illumination.produceDirectedLight to flashlight.produceDirectedLight",
                    "allocate illumination.reflectLight to reflectingSource.reflectLight",
                ],
            ),
        ],
        [],
    ),
}


async def main():
    rows = {
        int(r["annotation_id"].split("_")[1]): r
        for r in load_jsonl(INTERIM / "all_samples.jsonl")
    }
    validator = PilotSubprocessValidator(
        tooling_dir=ROOT / "backend/tooling/sysml-validator", use_daemon=True
    )
    reviews = []
    try:
        for number, (codes, finding, clauses, absent) in REVIEWS.items():
            row = rows[number]
            source = row["rounds"][-1]["source"]
            compiled = await validator.validate(source)
            assert compiled.valid and compiled.validator_version == "0.63.1", row[
                "annotation_id"
            ]
            evidence = []
            for obligation, anchors in clauses:
                hits = []
                for anchor in anchors:
                    assert anchor in source, (number, anchor)
                    lines = [
                        i + 1
                        for i, line in enumerate(source.splitlines())
                        if anchor in line
                    ]
                    hits.append({"anchor": anchor, "lines": lines})
                evidence.append({"obligation": obligation, "source_evidence": hits})
            clean = masked(source)
            for pattern in absent:
                assert pattern not in clean, (number, pattern)
            reviews.append(
                {
                    "annotation_id": row["annotation_id"],
                    "sample_id": row["sample_id"],
                    "source_sha256": sha(source),
                    "final_valid_replayed": True,
                    "validator_version": compiled.validator_version,
                    "codes": codes,
                    "status": "confirmed_requirement_gap"
                    if codes != ["S0.1"]
                    else "source_requirement_coverage_confirmed",
                    "finding": finding,
                    "clauses": evidence,
                    "absent_code_patterns": absent,
                    "reviewer": "Coder 1 (current agent); no independent second rating",
                    "scope": "Source-level written-obligation adjudication; not formal behavioral equivalence.",
                }
            )
            print(f"Adjudicated {row['annotation_id']}: {codes}", flush=True)
    finally:
        await validator.aclose()
    dump_json(OUT / "SILENT_SEMANTIC_ADJUDICATIONS.json", reviews)
    print(
        "Reviewed",
        len(reviews),
        "confirmed gaps",
        sum(r["status"] == "confirmed_requirement_gap" for r in reviews),
    )


if __name__ == "__main__":
    asyncio.run(main())
