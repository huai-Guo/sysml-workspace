"""Case-specific Coder 1 counterfactuals added during continued adjudication.

Each operation records its candidate code and reason; results, including failed
attempts, are replayed and retained by verify_coder1_repairs.py.
"""

import re


def normalize_boolean_bodies(source):
    """Conjoin explicitly written Boolean statements in leaf constraint bodies.

    Retain every parameter declaration, expression and comment. Only bodies whose
    non-declaration statements are all visibly Boolean are eligible.
    """
    from causal_triage import masked

    clean = masked(source)
    patches = []
    for header in re.finditer(r"\bconstraint\b[^{};]*\{", clean):
        opening = header.end() - 1
        depth = 1
        closing = opening + 1
        while closing < len(clean) and depth:
            depth += (clean[closing] == "{") - (clean[closing] == "}")
            closing += 1
        closing -= 1
        if depth or "{" in clean[opening + 1 : closing]:
            continue
        body = source[opening + 1 : closing]
        body_clean = masked(body)
        pieces = []
        start = 0
        depth = 0
        for i, c in enumerate(body_clean):
            if c in "([":
                depth += 1
            elif c in ")]":
                depth -= 1
            elif c == ";" and depth == 0:
                pieces.append((body[start:i], True))
                start = i + 1
        pieces.append((body[start:], False))
        declarations = []
        expressions = []
        eligible = True
        terminated = 0
        for text, semi in pieces:
            significant = masked(text).strip()
            if not significant:
                if text.strip():
                    declarations.append(text + (";" if semi else ""))
                continue
            declaration = re.match(
                r"(?:(?:private|public|protected|constant|derived)\s+)*(?:in|out|inout|attribute|ref|part|item|port|doc|comment)\b",
                significant,
            )
            if declaration and not expressions:
                declarations.append(text + (";" if semi else ""))
            elif re.search(
                r"==|!=|<=|>=|\bimplies\b|(?<![<=>])[<>](?![<=>])", significant
            ):
                expressions.append(text.strip())
                terminated += semi
            else:
                eligible = False
                break
        if eligible and expressions and terminated:
            replacement = (
                "".join(declarations)
                + "\n"
                + " and ".join("(\n" + x + "\n)" for x in expressions)
                + "\n"
            )
            patches.append((opening + 1, closing, replacement))
    for begin, end, replacement in sorted(patches, reverse=True):
        source = source[:begin] + replacement + source[end:]
    return source, len(patches)


TRANSFORMS = {
    3: [("C1.2", "normalize_boolean_bodies")],
    6: [("C1.2", "normalize_boolean_bodies")],
    29: [("C1.2", "normalize_boolean_bodies")],
    32: [("C1.2", "normalize_boolean_bodies")],
    36: [("C1.2", "normalize_boolean_bodies")],
    35: [("C1.2", "normalize_boolean_bodies")],
    63: [("C1.2", "normalize_boolean_bodies")],
    90: [("C1.2", "normalize_boolean_bodies")],
}

FOLLOWUP = {
    3: [
        (
            "C2.1",
            r"package VehicleProductLineVariability \{",
            "package VehicleProductLineVariability {\nprivate import SequenceFunctions::size;",
            "The optional sunroof constraint uses the standard sequence size function.",
        ),
        (
            "C3.2",
            r"subject vehicle = fourCylinderVehicle;",
            "subject vehicle default = fourCylinderVehicle;",
            "Permit satisfaction traces to supply their subject.",
        ),
        (
            "C3.3",
            r"(?m)^(\s*)vehicle = fourCylinderVehicle;",
            r"\1in vehicle = fourCylinderVehicle;",
            "Retain direction on the constraint input binding.",
        ),
    ],
    13: [
        (
            "C3.1",
            r"attribute target : Requirement;",
            "ref requirement target : Requirements::RequirementCheck;",
            "An annotation's requirement target is a referential requirement feature, not a scalar attribute.",
        ),
        (
            "C1.2",
            r"@GoalTag",
            "#GoalTag",
            "Use prefix metadata shorthand before declarations.",
        ),
        (
            "C1.2",
            r"@StatusInfo \{",
            "metadata statusAnnotation : StatusInfo about vehicleMassRequirement {",
            "Place the status annotation as an explicit metadata usage about its target.",
        ),
        (
            "C1.2",
            r"risk = RiskProfile \{\s*totalRisk = RiskLevel::high;\s*technicalRisk = RiskLevel::medium;\s*scheduleRisk = RiskLevel::low;\s*costRisk = RiskLevel::medium;\s*\};",
            "risk = new RiskProfile(totalRisk = RiskLevel::high, technicalRisk = RiskLevel::medium, scheduleRisk = RiskLevel::low, costRisk = RiskLevel::medium);",
            "Preserve all four structured risk values with an actual attribute constructor.",
        ),
        (
            "C4.3",
            r"metadata def GoalTag \{",
            "metadata def GoalTag :> Metaobjects::SemanticMetadata {\n:>> baseType = goals meta SysML::RequirementUsage;",
            "Retain the intended semantic Goal tag using the pinned metadata baseType protocol.",
        ),
    ],
    20: [
        (
            "C3.1",
            r"viewpoint VP \{",
            "viewpoint def VP {",
            "VP is used as a type and therefore must be a viewpoint definition.",
        ),
        (
            "C1.2",
            r"expose all elements of P including private;",
            "expose P::*;",
            "Expose has its own wildcard import syntax, including private members.",
        ),
        (
            "C1.2",
            r"render r1 : R",
            "render rendering r1 : R",
            "Declare a rendering usage when introducing a rendered feature.",
        ),
        (
            "C2.2",
            r"alias (vp[12]) for P::(p[12]);",
            r"alias \1 for \2;",
            "Reference locally exposed members rather than an inaccessible private qualified member.",
        ),
    ],
    23: [
        (
            "C1.2",
            r"subject subject;",
            "subject;",
            "Do not use the reserved subject keyword as an unquoted feature name.",
        ),
        ("C1.2", r"declare c2;", "concern c2;", "Use an actual concern declaration."),
        ("C1.2", r"expose all P::\*;", "expose P::*;", "Use wildcard expose syntax."),
        (
            "C1.2",
            r"(?m)^(\s*)render r : R;",
            r"\1rendering r : R;",
            "The standalone object is a rendering usage.",
        ),
        (
            "C1.2",
            r"render (r1|r2) : R",
            r"render rendering \1 : R",
            "Introduce the inline rendering usage after render.",
        ),
        (
            "C1.2",
            r"alias (vp[12]) = P::(p[12]);",
            r"alias \1 for \2;",
            "Use alias-for against the locally exposed membership.",
        ),
    ],
    24: [
        (
            "C1.2",
            r"first 'test x'\s*else a3;",
            "first 'test x' if not (x == 1 or x > 1) then a3;",
            "Preserve the default decision branch using the complement of its two explicit guards.",
        ),
        (
            "C1.2",
            r"(public|private) transition",
            r"\1 succession",
            "These action control edges are successions, not state transitions.",
        ),
    ],
    29: [
        (
            "C1.2",
            r"flow continuousFlow connect",
            "flow continuousFlow from",
            "Flow source syntax uses from, not connection connect.",
        )
    ],
    32: [
        (
            "C1.2",
            r"attribute m : MassValue :>> =",
            "attribute m : MassValue =",
            "Remove an empty redefinition target before a value expression.",
        ),
        (
            "C1.2",
            r"(?m)^(\s*)(totalMass|partMasses|maxMass) :",
            r"\1in \2 :",
            "Declare the intended constraint input parameters explicitly.",
        ),
        (
            "C3.3",
            r"(?m)^(\s*)(?::>> )?(totalMass|partMasses|maxMass) =",
            r"\1in \2 =",
            "Preserve input direction when binding inherited constraint parameters.",
        ),
        (
            "C1.2",
            r"m == eng.m \+ trans.m;",
            "m == eng.m + trans.m",
            "Remove the semicolon from the unnamed inline constraint expression.",
        ),
    ],
    90: [
        (
            "C1.2",
            r"constraint totalMass == sum\(partMasses\);",
            "totalMass == sum(partMasses)",
            "Use a Boolean expression rather than an incomplete nested constraint declaration.",
        ),
        (
            "C2.2",
            r"partMasses\[([12])\]",
            r"partMasses#(\1)",
            "Use sequence indexing when constraining a particular mass entry.",
        ),
    ],
    5: [
        (
            "C2.2",
            r"user\.sendOnOffCommand(?= then|\.command)",
            "sendOnOffCommand",
            "Reference local performance steps in the action context.",
        ),
        (
            "C2.2",
            r"flashlight\.produceDirectedLight(?= then|;|\.command|\.directedLight)",
            "produceDirectedLight",
            "Reference the local performed light-production step.",
        ),
        (
            "C2.2",
            r"reflectingSource\.reflectLight(?=;|\.light)",
            "reflectLight",
            "Reference the local performed reflection step.",
        ),
        (
            "C2.2",
            r"action illuminate \{",
            "action illuminate {\nperform user.sendOnOffCommand;\nperform flashlight.produceDirectedLight;\nperform reflectingSource.reflectLight;",
            "Reuse the same part-owned actions as local performances before connecting their steps.",
        ),
    ],
    2: [
        (
            "C3.1",
            r"flow (command|light) : (OnOffCommand|Light) from",
            r"flow \1 of \2 from",
            "Payload type is not a FlowDefinition.",
        )
    ],
    8: [
        (
            "C3.1",
            r"prototype = SystemOfSystems;",
            "prototype = contextNode.sos;",
            "Bind a feature value instead of a definition.",
        ),
        (
            "C3.1",
            r"prototype = ArrowheadCoreLocalCloud;",
            "prototype = contextNode.sos.localClouds;",
            "Use the existing cloud feature.",
        ),
        (
            "C3.1",
            r"prototype = DetailedServiceRegistry;",
            "prototype = contextNode.sos.localClouds.serviceRegistry;",
            "Use the registry feature.",
        ),
        (
            "C3.1",
            r"prototype = DetailedOrchestrationSystem;",
            "prototype = contextNode.sos.localClouds.orchestrationSystem;",
            "Use the orchestration feature.",
        ),
        (
            "C3.1",
            r"prototype = DetailedHttpAuthorizationSystem;",
            "prototype = contextNode.sos.localClouds.authorizationSystem;",
            "Use the authorization feature.",
        ),
        (
            "C3.1",
            r"prototype = DetailedServicePort;",
            "prototype = contextNode.sos.localClouds.serviceRegistry.detailedServicePorts;",
            "Use an existing port feature.",
        ),
        (
            "C3.1",
            r"prototype = HTTPProtocolInterfacePort;",
            "prototype = contextNode.sos.localClouds.serviceRegistry.httpInterface;",
            "Use the existing protocol port feature.",
        ),
    ],
    9: [
        (
            "C4.1",
            r"connection req1Derivation : Req1_Derivation\s*\{\s*end r1 : Req1 = req1;\s*end r1_1 : Req1_1 = req1_1;\s*end r1_2 : Req1_2 = req1_2;\s*\}",
            "connection req1Derivation : Req1_Derivation connect (req1, req1_1, req1_2);",
            "Connect the intended three inherited ends instead of declaring disconnected nested ends.",
        )
    ],
    16: [
        (
            "C4.3",
            r"subject target : V;",
            "subject 'subject' : V;",
            "Align objective's inherited subject name without using an unquoted reserved keyword.",
        ),
        (
            "C4.3",
            r"target\.m",
            "'subject'.m",
            "Keep the same mass constraint on the renamed subject.",
        ),
        (
            "C3.3",
            r":>> v =",
            "subject v =",
            "Preserve case-subject direction and first-parameter semantics.",
        ),
        (
            "C4.3",
            r"objective obj : AnalysisObjective;",
            "objective obj : AnalysisObjective { subject :>> 'subject' = AnalysisCase::v; }",
            "An explicit objective subject redefinition avoids a second inherited subject.",
        ),
        (
            "C4.3",
            r"objective planObjective : AnalysisObjective \{",
            "objective planObjective : AnalysisObjective { subject :>> 'subject' = AnalysisPlan::v;",
            "Bind the plan objective's actual inherited subject.",
        ),
        (
            "C4.3",
            r"satisfy obj by result;",
            "satisfy obj by v;",
            "The requirement's subject is the evaluated component, not its scalar mass result.",
        ),
        (
            "C4.3",
            r"subject :>> 'subject' = AnalysisCase::v;",
            "subject :>> 'subject' default = AnalysisCase::v;",
            "Allow the satisfaction trace to supply the same subject rather than overriding a fixed explicit binding.",
        ),
    ],
    18: [
        (
            "C2.3",
            r"Load :> Requirement",
            "Load :> Requirements::FunctionalRequirementCheck",
            "Resolve the actual pinned functional requirement base.",
        ),
        (
            "C2.3",
            r"(EcoFriendliness|Performance) :> Requirement",
            r"\1 :> Requirements::PerformanceRequirementCheck",
            "Resolve the actual pinned performance requirement base.",
        ),
    ],
    17: [
        (
            "C1.2",
            r"connect \(cart\[1\], products\[1\]\)",
            "connect [1] cart to [1] products",
            "End multiplicity is a prefix, not expression indexing.",
        ),
        (
            "C2.2",
            r"crosses Product::enclosingCart",
            "crosses selectedProduct.enclosingCart",
            "Chain through the opposite association end.",
        ),
        (
            "C2.2",
            r"crosses ShoppingCart::selectedProducts",
            "crosses cart.selectedProducts",
            "Use the opposite end feature, not a definition namespace.",
        ),
        (
            "C3.3",
            r"end :>> selectedProduct\[0\.\.1\];",
            "end part cart : ShoppingCart[1];\nend [0..1] part selectedProduct : Product[1];",
            "Refine association end counts without an anonymous untyped end.",
        ),
    ],
    21: [
        (
            "C1.2",
            r"allocation (internalBinding|directAllocation) connect",
            r"allocation \1 allocate",
            "Allocation grammar uses allocate, not connect.",
        ),
        (
            "C1.2",
            r"allocation allocation1 : Logical_to_Physical \(l, p\);",
            "allocation allocation1 : Logical_to_Physical allocate l to p;",
            "Use typed allocation endpoint syntax.",
        ),
        (
            "C4.1",
            r"allocation allocation2 : Logical_to_Physical \{\s*end logical = l;\s*end physical = p;\s*\}",
            "allocation allocation2 : Logical_to_Physical allocate l to p;",
            "Bind the declared allocation endpoints rather than adding disconnected nested end features.",
        ),
    ],
    26: [
        (
            "C1.2",
            r"perform action verificationPlan : VerificationPlan",
            "verification verificationPlan : VerificationPlan",
            "Verification cases are invoked through a verification usage.",
        ),
        (
            "C3.1",
            r"verify R;",
            "verify r;",
            "Verify the declared requirement usage rather than a definition.",
        ),
    ],
    27: [
        (
            "C3.3",
            r"end :>> selectedProduct\[0\.\.1\];",
            "end part cart : ShoppingCart[1];\n        end [0..1] part selectedProduct : Product[1];",
            "Refine both named association ends using the Pilot end cardinality notation.",
        ),
        (
            "C4.1",
            r"connect shoppingCart to products \{\s*end :>> cart\[1\.\.1\];\s*end :>> selectedProduct\[1\.\.1\];",
            "connect [1] shoppingCart to [1] products {",
            "Apply end counts to connected endpoints; avoid introducing extra ends.",
        ),
    ],
    30: [
        (
            "C2.3",
            r"ISQ::Length\b",
            "ISQ::LengthValue",
            "Use the actual pinned scalar quantity value type.",
        ),
        (
            "C3.2",
            r"attribute scale : ISQ::LengthValue =",
            "attribute scale : ISQ::LengthValue default =",
            "The datum specialization overrides a default, not a fixed binding.",
        ),
        (
            "C3.1",
            r"attribute (minuend\s*|subtrahend\s*): CsgShape",
            r"ref item \1: CsgShape",
            "CSG operands are item references, not scalar attributes.",
        ),
        (
            "C4.3",
            r"difference\(rawEngineBlock, cyl1, cyl2\)",
            "difference(rawEngineBlock, (cyl1, cyl2))",
            "Pass the two subtrahends as the second collection parameter.",
        ),
    ],
    33: [
        (
            "C4.2",
            r"to (stateDerivative|output);",
            r"to self.\1;",
            "Qualify boundary output features through the owning action.",
        ),
        (
            "C4.2",
            r"from (input|output) to",
            r"from self.\1 to",
            "Qualify boundary source features through the owning action.",
        ),
        (
            "C3.2",
            r"(subject :>> (?:cart|pusher|system)) = context",
            r"\1 default = context",
            "Satisfaction traces may override defaults but not an already fixed subject binding.",
        ),
    ],
    39: [
        (
            "C3.1",
            r"\b(in|out) flow (\w+) : TorqueValue;",
            r"\1 attribute \2 : TorqueValue;",
            "A torque quantity is carried as a directed value feature, not a typed flow usage.",
        ),
        (
            "C3.1",
            r"flow transferredTorque : TorqueValue from",
            "flow transferredTorque of TorqueValue from",
            "Correct conveyed payload typing.",
        ),
        (
            "C4.2",
            r"from axleMountPort to wheelHubPort",
            "from axleMountPort.outputTransferredTorque to wheelHubPort.inputAppliedTorque",
            "Resolve the actual conveyed endpoint features.",
        ),
    ],
    36: [
        (
            "C1.2",
            r"@GoalMetadata",
            "#GoalMetadata",
            "Use actual prefix metadata notation.",
        ),
        (
            "C1.2",
            r"@StatusInfo \{",
            "metadata statusAnnotation : StatusInfo about vehicleMassRequirement {",
            "Retain the target of the status annotation explicitly.",
        ),
        (
            "C1.2",
            r"risk = RiskProfile \{\s*totalRisk = RiskLevel::high;\s*technicalRisk = RiskLevel::medium;\s*scheduleRisk = RiskLevel::low;\s*costRisk = RiskLevel::medium;\s*\};",
            "risk = new RiskProfile(totalRisk = RiskLevel::high, technicalRisk = RiskLevel::medium, scheduleRisk = RiskLevel::low, costRisk = RiskLevel::medium);",
            "Preserve the complete risk record using a structured attribute value.",
        ),
        (
            "C4.3",
            r"metadata def GoalMetadata :> SemanticMetadata;",
            "metadata def GoalMetadata :> SemanticMetadata { :>> baseType = goals meta SysML::RequirementUsage; }",
            "Supply the semantic metadata's required baseType.",
        ),
    ],
    40: [
        (
            "C1.2",
            r"subdomain P;",
            "package P {}",
            "Replace an invented subdomain declaration with its intended namespace.",
        ),
        (
            "C1.2",
            r"private port interface def C",
            "private port def C",
            "Use a single actual port metaclass keyword.",
        ),
        (
            "C1.2",
            r"input ref y : A and B redefines B::b, B::c, B::x;",
            "in ref y : A, B { part B_b redefines B::b; part B_c redefines B::c; port B_x redefines B::x; }",
            "Place inherited member refinements inside the correctly typed input feature.",
        ),
        ("C1.2", r"alias (z[12]) = y;", r"alias \1 for y;", "Use alias-for syntax."),
        (
            "C1.2",
            r"attribute x : ScalarValues::Real\[0\.\.2\] const;",
            "constant attribute x : ScalarValues::Real[0..2];",
            "Use a prefix constant modifier.",
        ),
        (
            "C1.2",
            r"derived attribute y : ScalarValues::Real\[0\.\.2\] const = x;",
            "derived constant attribute y : ScalarValues::Real[0..2] = x;",
            "Preserve the value expression with legal modifier order.",
        ),
        (
            "C3.3",
            r"timeslice x1;",
            "timeslice port x1;",
            "Keep the timeslice's intended port metaclass.",
        ),
        (
            "C1.2",
            r"flow x.p -> a1.aa.receiver;",
            "flow from x.p to a1.aa.receiver;",
            "Use proper flow endpoint syntax.",
        ),
        (
            "C4.2",
            r"private port def C",
            "private port def CyclePayload { inout ref payload; }\nprivate port def C",
            "Give cyclic flow ports a shared conveyed feature.",
        ),
        (
            "C4.2",
            r"port (p[1-4]);",
            r"port \1 : CyclePayload;",
            "Type the cyclic endpoints.",
        ),
        (
            "C1.2",
            r"flow (p[1-4]) -> (p[1-4]);",
            r"ref flow from \1.payload to \2.payload;",
            "Preserve cyclic transfers with referential flow usages and payload paths.",
        ),
    ],
    41: [
        (
            "C2.2",
            r"bind target = processor;",
            "in target = processor;",
            "Use parameter value binding from the enclosing processor context.",
        )
    ],
    42: [
        (
            "C1.2",
            r"item message : Message;",
            "item conveyedMessage : Message;",
            "Quote or rename a reserved message keyword used as a member name.",
        ),
        (
            "C1.2",
            r"port (in|out) (\w+)",
            r"\1 port \2",
            "Place direction before the feature kind.",
        ),
        (
            "C1.2",
            r"constraint capacityNonNegative : capacity >= 0;",
            "constraint capacityNonNegative { capacity >= 0 }",
            "Use a constraint expression body rather than expression-as-type syntax.",
        ),
        (
            "C1.2",
            r"connector (\w+) : ([\w.]+) to ([\w.]+);",
            r"connection \1 connect \2 to \3;",
            "Use named connection syntax for the same two endpoints.",
        ),
        (
            "C1.2",
            r"bind directAB : a to b;",
            "binding directAB bind a = b;",
            "Preserve the named binding with legal grammar.",
        ),
        (
            "C1.2",
            r"flow abFlow : F \{\s*from a.outPort to b.inPort;\s*\}",
            "flow abFlow : F from a.outPort to b.inPort;",
            "Place endpoint clauses on the flow usage header.",
        ),
        (
            "C1.2",
            r"succession (s1?) : a then b;",
            r"succession \1 first a then b;",
            "Use succession source notation rather than a type colon.",
        ),
    ],
    43: [
        (
            "C2.3",
            r"connection massRequirementDerivation : DerivationConnection \{[\s\S]*?\n    \}",
            "connection chassisDerivation : DerivationConnections::Derivation connect vehicleMassRequirement to chassisMassRequirement;\nconnection engineDerivation : DerivationConnections::Derivation connect vehicleMassRequirement to engineMassRequirement;",
            "Use actual derivation contracts with the same parent and both derived requirement endpoints.",
        )
    ],
    45: [
        (
            "C3.3",
            r"timeslice x1;",
            "ref timeslice x1;",
            "Non-port occurrences within a port must be referential.",
        ),
        (
            "C3.3",
            r"(?m)^(\s*)occurrence (p[1-4]);",
            r"\1ref occurrence \2;",
            "Port-owned occurrence declarations must be referential.",
        ),
        (
            "C2.2",
            r"in ref y : A, B redefines B::b, B::c, B::x;",
            "in ref y : A, B { part B_b redefines B::b; part B_c redefines B::c; port B_x redefines B::x; }",
            "Redefine B-owned members inside the B-typed y feature's body, not in the containing port's scope.",
        ),
    ],
    49: [
        (
            "C3.1",
            r"private interface def C",
            "private port def C",
            "A conjugated port target must be a PortDefinition.",
        ),
        (
            "C2.2",
            r"in ref y : A, B redefines B::b, B::c, B::x;",
            "in ref y : A, B { part B_b redefines B::b; part B_c redefines B::c; port B_x redefines B::x; }",
            "Place member redefinitions inside the feature typed by B.",
        ),
        (
            "C3.3",
            r"timeslice x1;",
            "timeslice port x1;",
            "Retain the intended port metaclass for the timeslice usage.",
        ),
        (
            "C4.3",
            r"action aa \{\s*accept S;\s*\}",
            "action aa accept S;",
            "The named aa must itself be the accept action to expose aa.receiver.",
        ),
        (
            "C2.3",
            r"attribute x : Real\[0\.\.2\] \{\s*:>> isConst = true;\s*\}",
            "constant attribute x : Real[0..2];",
            "Represent constancy as a modifier rather than an invented isConst feature.",
        ),
        (
            "C2.3",
            r"attribute y : Real subsets x \{\s*:>> isDerived = true;\s*:>> isConst = true;\s*\}",
            "derived constant ref attribute y : Real subsets x;",
            "Represent derivation/constancy using actual usage modifiers.",
        ),
        (
            "C3.2",
            r'attribute id : String = "xx";',
            'attribute id : String default = "xx";',
            "Allow the intended specialized id override.",
        ),
        (
            "C4.2",
            r"private port def C",
            "private port def CyclePayload { inout ref payload; }\nprivate port def C",
            "Introduce a shared conveyed feature for the cyclic flow endpoints.",
        ),
        (
            "C4.2",
            r"port (p[1-4]);",
            r"port \1 : CyclePayload;",
            "Give the four cyclic ports a conveyed-feature contract.",
        ),
        (
            "C4.2",
            r"flow from (p[1-4]) to (p[1-4]);",
            r"flow from \1.payload to \2.payload;",
            "Use actual cyclic endpoint payload paths.",
        ),
        (
            "C3.3",
            r"(?m)^(\s*)flow from (p[1-4]\.payload)",
            r"\1ref flow from \2",
            "Port-owned flow occurrences must themselves be referential.",
        ),
    ],
    53: [
        (
            "C1.2",
            r'constraint x_constraint;\s*rep inOCL of x_constraint : OCL = "self.x > 0.0";',
            'constraint x_constraint { rep inOCL language "OCL" /* self.x > 0.0 */ }',
            "Attach the same OCL text using regular-comment representation syntax.",
        ),
        (
            "C1.2",
            r'rep inALF of setX : Alf =\s*"""([\s\S]*?)""";',
            r'rep inALF language "Alf" /*\1*/',
            "Preserve all external behavior text in a legal language representation.",
        ),
    ],
    57: [
        (
            "C1.2",
            r"bind s to snd2.payload;",
            "bind s = snd2.payload;",
            "Use binding equality syntax.",
        ),
        (
            "C4.3",
            r'accept at "2022-01-30T01:00:00Z";',
            'accept at new Time::Iso8601DateTime("2022-01-30T01:00:00Z");',
            "An absolute-time acceptance requires a TimeInstantValue rather than a string.",
        ),
        (
            "C2.2",
            r"action b : A;",
            "action b : A { attribute f : Boolean; }",
            "The global action used by the guard needs the declared Boolean flag, not a different nested b.",
        ),
        (
            "C3.1",
            r"send new S\(\) to b;",
            "send new S() to b;",
            "Retain payload construction pending type validation.",
        ),
    ],
    58: [
        (
            "C4.3",
            r'accept at "2022-01-30T01:00:00Z";',
            'accept at new Time::Iso8601DateTime("2022-01-30T01:00:00Z");',
            "Construct a typed time instant.",
        ),
        (
            "C1.2",
            r"send snd : S to aa.target;",
            "action snd send { in :>> payload : S; }",
            "Declare the send action before binding its receiver and payload.",
        ),
        (
            "C1.2",
            r"send snd2 : S to self;",
            "action snd2 send via this to aa.target;",
            "Use a named send action with the actual dispatch syntax.",
        ),
    ],
    61: [
        (
            "C1.2",
            r"connector (ab1?) from a to b;",
            r"binding \1 bind a = b;",
            "Keep both named bindings in legal SysML form.",
        )
    ],
    63: [
        (
            "C3.1",
            r"attribute goals : Goal",
            "requirement goals : Goal",
            "A pool of Goal requirement instances is not a scalar attribute.",
        ),
        (
            "C2.3",
            r"metadata def goal :> Req::Requirement;",
            "metadata def goal :> Metaobjects::SemanticMetadata { :>> baseType = goals meta SysML::RequirementUsage; }",
            "Use the actual semantic metadata contract rather than a nonexistent requirement namespace.",
        ),
        (
            "C1.2",
            r"metadata goal about",
            "metadata : goal about",
            "Separate metadata usage's type from its optional name.",
        ),
        (
            "C1.2",
            r"metadata StatusInfo about",
            "metadata : StatusInfo about",
            "Specify the annotation type explicitly.",
        ),
        (
            "C3.1",
            r"metadata def RiskProfile",
            "attribute def RiskProfile",
            "The status risk property is a structured attribute value.",
        ),
        (
            "C1.2",
            r"metadata risk : RiskProfile \{\s*totalRisk = RiskKind::high;\s*technicalRisk = RiskKind::medium;\s*scheduleRisk = RiskKind::low;\s*costRisk = RiskKind::medium;\s*\}",
            "risk = new RiskProfile(totalRisk = RiskKind::high, technicalRisk = RiskKind::medium, scheduleRisk = RiskKind::low, costRisk = RiskKind::medium);",
            "Retain all risk fields in the correct value metaclass.",
        ),
    ],
    71: [
        (
            "C2.1",
            r"package VehicleArchitecture \{",
            "package VehicleArchitecture {\n    private import SequenceFunctions::size;",
            "size exists in SequenceFunctions, outside the conservative six-library probe map.",
        )
    ],
    64: [
        (
            "C1.2",
            r"association def",
            "connection def",
            "Replace v1 association declaration syntax.",
        ),
        (
            "C1.2",
            r"connect productSelection : NamedProductSelection \{\s*end cart = shoppingCart;\s*end selectedProducts = selectedProduct;\s*end account = userAccount;\s*\}",
            "connection productSelection : NamedProductSelection connect (shoppingCart, selectedProduct, userAccount);",
            "Express the same ternary role endpoints as a typed connection usage.",
        ),
    ],
    65: [
        (
            "C1.2",
            r"connect cart\[1\] to products\[1\]",
            "connect [1] cart to [1] products",
            "Move end counts before endpoint expressions.",
        ),
        (
            "C3.1",
            r"item def SelectionInformation",
            "attribute def SelectionInformation",
            "Owned scalar selection-information attributes need an attribute definition.",
        ),
        (
            "C3.3",
            r"end :>> selectedProduct : Product\[0\.\.1\] nonunique;",
            "end item cart : ShoppingCart[0..1];\nend item selectedProduct : Product[0..1] nonunique;",
            "Refine both named inherited ends with typed named end usages.",
        ),
        (
            "C2.2",
            r"bind selectionInformation = selectionInfo;",
            ":>> selectionInformation = selectionInfo;",
            "Use feature value binding across the containing customer context.",
        ),
        (
            "C2.2",
            r"bind recordedCount =",
            "in recordedCount =",
            "Use a constraint parameter value binding.",
        ),
        (
            "C2.2",
            r"bind cartCount =",
            "in cartCount =",
            "Preserve the outer cart value through parameter binding.",
        ),
        (
            "C4.3",
            r"satisfy productSelectionMultiplicity by ProductSelectionWithEndNames;",
            "connection generalSelection : ProductSelectionWithEndNames;\nsatisfy productSelectionMultiplicity by generalSelection;",
            "Use a connection feature as the satisfaction target.",
        ),
        (
            "C4.3",
            r"satisfy singleProductSelectionMultiplicity by SingleProductSelectionWithEndNames;",
            "connection singleSelection : SingleProductSelectionWithEndNames;\nsatisfy singleProductSelectionMultiplicity by singleSelection;",
            "Use an instantiated feature instead of a definition.",
        ),
        (
            "C4.3",
            r"connection (generalSelection|singleSelection) : (ProductSelectionWithEndNames|SingleProductSelectionWithEndNames);",
            r"connection \1 : \2 connect onlineCustomer.cart to onlineCustomer.products;",
            "Supply actual customer endpoints for the new satisfaction target instances.",
        ),
    ],
    73: [
        (
            "C2.2",
            r"adoptiveParents\[([12])\]\.age",
            r"adoptiveParents#(\1).age",
            "Use SysML sequence indexing before member access.",
        ),
        (
            "C4.2",
            r"flow inquiry to",
            "flow self.inquiry to",
            "Qualify the boundary action input.",
        ),
        (
            "C4.2",
            r"to response;",
            "to self.response;",
            "Qualify the boundary action output.",
        ),
        (
            "C4.1",
            r"connection def (BiologicalParenthoodLink|LegalParenthoodLink);",
            r"connection def \1 { end child : Child; end parent : Person; }",
            "Declare the two intended parenthood endpoint types.",
        ),
    ],
    74: [
        (
            "C1.2",
            r"constraint x_constraint : x > 0\.0 \{\s*representation inOCL : OCL \{\s*(/\*[\s\S]*?\*/)\s*\}\s*\}",
            r'constraint x_constraint { rep inOCL language "OCL" \1 }',
            "Retain the OCL condition as an external representation instead of treating an expression as a type.",
        ),
        (
            "C1.2",
            r"representation inAlf : alf \{\s*(/\*[\s\S]*?\*/)\s*\}",
            r'rep inAlf language "Alf" \1',
            "Preserve Alf body text with the correct representation grammar.",
        ),
    ],
    76: [
        (
            "C1.2",
            r"(?m)^[ \t]*//\*+[ \t]*$",
            "// separator",
            "Disambiguate decorative slash-star line headings without changing declarations or behavior.",
        ),
        (
            "C2.3",
            r"private import Activities::ControlPerformances::\*;",
            "private import Actions::*;",
            "Use the actual control-action namespace rather than a nonexistent nested package.",
        ),
        (
            "C3.1",
            r"action J :> JoinPerformance;",
            "join J;",
            "Represent the join with its actual control-node metaclass.",
        ),
        (
            "C3.1",
            r"action F :> ForkPerformance",
            "fork F",
            "Represent the fork with its actual control-node metaclass.",
        ),
        (
            "C3.1",
            r"action M :> MergePerformance;",
            "merge M;",
            "Represent the merge with its actual control-node metaclass.",
        ),
        (
            "C3.1",
            r"perform ControlNodeBehavior;",
            "perform action behavior : ControlNodeBehavior;",
            "Instantiate the behavior definition rather than treating it as an existing performance feature.",
        ),
    ],
    80: [
        (
            "C2.2",
            r"bind presidentOfUS = john;\s*\}",
            "}\n        bind presidentOfUS = UnitedStatesWhenJohnIsPresident.john;",
            "Place the binding in the common owning context with an explicit nested path.",
        )
    ],
    84: [
        (
            "C1.2",
            r"\binput (targetProcessor|workflowProcess) :",
            r"in \1 :",
            "Use valid action input parameter grammar.",
        ),
        (
            "C1.2",
            r"(?m)^(\s*)((?:terminateWorkflowProcess|terminateProcessor|shutdownControl)\.\w+) =",
            r"\1bind \2 =",
            "Make free-standing assignment-like equations explicit binding connectors.",
        ),
    ],
    86: [
        (
            "C1.2",
            r"signal def",
            "item def",
            "Use SysML v2 item signal payload definitions.",
        ),
        (
            "C1.2",
            r"(?m)^(\s*)accept (vehicle\w+Signal) :",
            r"\1ref item \2 :",
            "Store signal references rather than declaring an accept action directly in a state body.",
        ),
        (
            "C1.2",
            r"transition first then ready;",
            "entry; then ready;",
            "Use the actual state entry succession grammar.",
        ),
        (
            "C1.2",
            r"from (\w+)\s+then (\w+)\s+trigger vehicle(Start|On|Off)Signal;",
            r"first \1 accept triggerSignal : Vehicle\3Signal then \2;",
            "Place the acceptance trigger before the target state with its payload type.",
        ),
    ],
    85: [
        (
            "C1.2",
            r"doc '([^']*)' about CommentTest \{\s*locale = 'en-US';\s*\}",
            r'doc locale "en-US" /*\1*/',
            "Preserve the localized model documentation in canonical order.",
        ),
        (
            "C1.2",
            r"comment '([^']*)' about CommentTest \{\s*locale = 'en-US';\s*\}",
            r'comment about CommentTest locale "en-US" /*\1*/',
            "Preserve the localized about-link and body.",
        ),
        (
            "C1.2",
            r"comment (\w+) '([^']*)' about (\w+);",
            r"comment \1 about \3 /*\2*/",
            "Put named comment body after its about-reference.",
        ),
        (
            "C1.2",
            r"comment '([^']*)' about (\w+);",
            r"comment about \2 /*\1*/",
            "Use regular-comment bodies for anonymous comments.",
        ),
        (
            "C1.2",
            r"doc '([^']*)' about C;",
            r"doc /*\1*/",
            "Documentation inside C already has the intended owner.",
        ),
    ],
    88: [("C1.2", r"<>", "!=", "Use SysML inequality instead of OCL inequality.")],
    89: [
        (
            "C3.1",
            r"Real \[SI::s\]",
            "ISQ::DurationValue",
            "Use a time quantity type rather than a time unit as multiplicity.",
        ),
        (
            "C1.2",
            r"exhibit timeslice",
            "timeslice",
            "A timeslice is an occurrence usage, not a state exhibition.",
        ),
        (
            "C1.2",
            r"(?:first|last) snapshot",
            "snapshot",
            "Use start/done snapshot declarations with their existing names.",
        ),
        (
            "C1.2",
            r"(?m)^(\s*)(elapseTime|pwrCmd.pwrLevel) =(?!=)",
            r"\1attribute :>> \2 =",
            "Express snapshot value refinements as feature redefinitions, preserving comparison operators.",
        ),
        (
            "C1.2",
            r"(currentTime == startTime \+ elapseTime|pwrCmd.pwrLevel == 2 \* \(elapseTime / \(1.0 \[SI::s\]\)\));",
            r"\1",
            "Constraint expression bodies do not end with statement semicolons.",
        ),
    ],
    91: [
        (
            "C1.2",
            r"profile ArrowheadProfile",
            "package ArrowheadProfile",
            "Use a package for the v1 profile container.",
        ),
        (
            "C1.2",
            r"stereotype def",
            "metadata def",
            "Use SysML metadata definitions instead of v1 stereotypes.",
        ),
    ],
    96: [
        (
            "C1.2",
            r"perform action analysisPlan : AnalysisPlan",
            "analysis analysisPlan : AnalysisPlan",
            "Use analysis usage grammar with a subject binding.",
        )
    ],
    95: [
        (
            "C3.2",
            r"(attribute (?:\w+Exponent|rankCount|zeroOffset|scaleFactor|period|conversionFactor|logarithmBase|referenceLevel|levelMultiplier|powerOfTen|factor)\s*:[^;=\n]+) =",
            r"\1 default =",
            "Make overridden template constants legal defaults while preserving their numeric values.",
        ),
        (
            "C2.2",
            r"bind (d1|d2) =",
            r"in \1 =",
            "Use parameter value bindings to reference the enclosing dimension context.",
        ),
    ],
    98: [
        (
            "C1.2",
            r"entry;\s*then ready;",
            "first start then ready;",
            "This container is an action definition, so use start rather than a state entry keyword.",
        )
    ],
    102: [
        (
            "C1.2",
            r"calc evaluationFunction\(in candidate : Engine\) : Real;",
            "calc evaluationFunction { in candidate : Engine; return : Real; }",
            "Move signature parameters into the calculation body.",
        ),
        (
            "C1.2",
            r"calc :>> evaluationFunction\(in candidate : Engine\) : Real \{[\s\S]*?return 0\.0;\s*\}",
            "calc :>> evaluationFunction { in candidate : Engine; return : Real = 0.0; }",
            "Keep the same zero-valued scoring calculation using a legal parameter/return body.",
        ),
    ],
    104: [
        (
            "C1.2",
            r"perform analysisPlan : AnalysisPlan",
            "analysis analysisPlan : AnalysisPlan",
            "Use an analysis usage, not an action performance.",
        ),
        (
            "C4.3",
            r"subject v : V;",
            "subject 'subject' : V;",
            "Align inherited objective subject naming.",
        ),
        (
            "C4.3",
            r"v\.m",
            "'subject'.m",
            "Preserve the subject mass expressions under the new subject name.",
        ),
        (
            "C4.3",
            r"subject :>> v = vv;",
            "subject 'subject' = vv;",
            "Bind the aligned subject name.",
        ),
        (
            "C4.3",
            r"objective obj : AnalysisObjective;",
            "objective obj : AnalysisObjective { subject :>> 'subject' = AnalysisCase::'subject'; }",
            "Redefine the inherited objective subject explicitly.",
        ),
        (
            "C4.3",
            r"objective obj : AnalysisObjective \{\s*doc",
            "objective obj : AnalysisObjective { subject :>> 'subject' = AnalysisPlan::'subject'; doc",
            "Bind the plan objective subject without adding an independent subject.",
        ),
    ],
    105: [
        (
            "C1.2",
            r"verdict def PassVerdict;",
            "enum def PassVerdict { enum pass; enum fail; }",
            "Use an actual enumeration for a named verdict value type.",
        ),
        (
            "C1.2",
            r"verification(?:Case|Plan) def",
            "verification def",
            "Both verification cases and plans use verification definitions.",
        ),
        (
            "C1.2",
            r"verification(?:Case|Plan) (verificationCase|verificationPlan) :",
            r"verification \1 :",
            "Use verification usage grammar.",
        ),
        (
            "C3.1",
            r"verify req : R;",
            "verify r;",
            "Verify the declared requirement usage.",
        ),
        (
            "C1.2",
            r"verdict pass : PassVerdict \{\s*if v.m == 0;\s*\}",
            "assert constraint passCondition { v.m == 0 }",
            "Keep the original pass condition as a formal Boolean constraint.",
        ),
        (
            "C4.3",
            r"subject = v;",
            "subject v = VerificationPlan::v;",
            "Bind the nested verification's subject explicitly.",
        ),
        (
            "C4.3",
            r"subject = vv;",
            "subject v = vv;",
            "Bind the plan's subject explicitly.",
        ),
        (
            "C1.2",
            r"verify r by verificationPlan;",
            "ref verification verificationEvidence : VerificationPlan = verificationPlan;",
            "Preserve a reference to the plan whose objective verifies r using legal syntax.",
        ),
    ],
    106: [
        (
            "C1.2",
            r"slice def",
            "part def",
            "Replace invented slice definition keyword.",
        ),
        (
            "C1.2",
            r"\bslice (\w+) :",
            r"timeslice \1 :",
            "Use the actual temporal usage keyword.",
        ),
        ("C1.2", r"\breference (\w+)", r"ref part \1", "Use referential part usages."),
        (
            "C1.2",
            r"\bindividual (John|UnitedStates) :",
            r"individual part \1 :",
            "Specify the occurrence metaclass of individual usages.",
        ),
        (
            "C1.2",
            r"refines presidentOfCountry",
            "redefines presidentOfCountry",
            "Use actual redefinition syntax.",
        ),
        (
            "C3.4",
            r"individual part John : Person;",
            "individual part def JohnDefinition :> Person;\nindividual part John : JohnDefinition;",
            "Give the unique John instance an individual definition.",
        ),
        (
            "C3.4",
            r"individual part UnitedStates : Country",
            "individual part def UnitedStatesDefinition :> Country;\nindividual part UnitedStates : UnitedStatesDefinition",
            "Give the unique country instance an individual definition.",
        ),
        (
            "C1.2",
            r"part def UnitedStatesWhenJohnIsPresident : UnitedStates",
            "individual part def UnitedStatesWhenJohnIsPresident :> UnitedStatesDefinition",
            "Specialize a definition rather than typing a definition by an individual usage.",
        ),
        (
            "C3.4",
            r"individual UnitedStatesWithJohnAsPresident : UnitedStates",
            "individual part UnitedStatesWithJohnAsPresident : UnitedStatesWhenJohnIsPresident",
            "Use the declared individual definition as the specialized lifetime type.",
        ),
        (
            "C2.1",
            r"package JohnIndividualExample \{",
            "package JohnIndividualExample {\nprivate import SequenceFunctions::notEmpty;",
            "The sequence non-emptiness function exists but is not imported.",
        ),
        (
            "C2.2",
            r"presidentOfUS == John",
            "presidentOfCountry == John",
            "The later definition inherits the country feature, not a feature added only on a separate country instance.",
        ),
    ],
    107: [
        (
            "C3.3",
            r"attribute :>> (transferredTorque|appliedTorque|actualMass|massLimit|tighteningTorque|minTorque|maxTorque|tolerance|nominalTorque) =",
            r"in attribute :>> \1 =",
            "Preserve the inherited input parameter direction.",
        ),
        (
            "C4.2",
            r"from inputDriveTorque to",
            "from self.inputDriveTorque to",
            "Qualify the boundary input endpoint.",
        ),
        (
            "C4.2",
            r"to (leftHubTorque|rightHubTorque);",
            r"to self.\1;",
            "Qualify boundary output endpoints.",
        ),
        (
            "C4.3",
            r"require (massLimit|lugboltTightening|mountingTorqueTransfer) : (\w+);",
            r"requirement \1 : \2;\nrequire \1;",
            "Declare each requirement usage before mandating it by reference.",
        ),
        (
            "C3.2",
            r"(in attribute nominalTorque : TorqueQuantity) =",
            r"\1 default =",
            "Allow the measured torque input's stated override.",
        ),
        (
            "C3.2",
            r"(attribute maxAllowedMass : MassQuantity) =",
            r"\1 default =",
            "Allow the intended vehicle mass-limit refinement.",
        ),
    ],
    108: [
        (
            "C1.2",
            r"enumeration RequirementCheckType",
            "enum def RequirementCheckType",
            "Use enumeration definition syntax.",
        ),
        (
            "C1.2",
            r"\bvalue (Functional|Performance|Ergonomics);",
            r"enum \1;",
            "Use enum member syntax.",
        ),
        (
            "C1.2",
            r"subrequirement",
            "requirement",
            "Use requirement usage syntax for nested requirements.",
        ),
        (
            "C1.2",
            r"requirement group HybridSUVSpec",
            "requirement HybridSUVSpec",
            "A requirement group is represented by a requirement containing nested requirements.",
        ),
    ],
    109: [
        ("C1.2", r"function def", "calc def", "Use calculation definitions."),
        (
            "C1.2",
            r"\binput candidate :",
            "in candidate :",
            "Use calculation input parameter syntax.",
        ),
        (
            "C1.2",
            r"EngineEvaluationFunction : EvaluationFunction",
            "EngineEvaluationFunction :> EvaluationFunction",
            "Use definition specialization syntax.",
        ),
        (
            "C1.2",
            r"attribute objective :",
            "attribute 'objective' :",
            "Quote the reserved objective keyword when used as an attribute name.",
        ),
        (
            "C1.2",
            r"function evaluationFunction :",
            "calc evaluationFunction :",
            "Use calculation usage grammar.",
        ),
    ],
    111: [
        (
            "C1.2",
            r"interface i1 : I1 from",
            "interface i1 : I1 connect",
            "Use interface connection grammar.",
        ),
        (
            "C1.2",
            r"ref interface i : I2 aliases i1;",
            "ref interface i : I2 = i1;",
            "Use feature binding instead of invented aliases keyword.",
        ),
        (
            "C4.1",
            r"ref interface i : I2 = i1;",
            "ref interface i : I2 connect x.p1 to y.p2;\nbind i = i1;",
            "Retain the interface identity binding and explicitly connect its inherited endpoint features.",
        ),
    ],
    110: [
        (
            "C1.2",
            r"(?m)^[ \t]*derive vehicleMassRequirement;",
            "",
            "Relocate the unsupported derive statements into explicit typed derivation connections.",
        ),
        (
            "C1.2",
            r"\n}\s*\Z",
            "\nconnection chassisDerivation : DerivationConnections::Derivation connect vehicleMassRequirement to chassisMassRequirement;\nconnection engineDerivation : DerivationConnections::Derivation connect vehicleMassRequirement to engineMassRequirement;\n}\n",
            "Preserve both original parent-to-subsystem derivation relationships.",
        ),
    ],
    117: [
        ("C2.3", r"SI::deg\b", "SI::degree", "Use the actual SI angle unit name."),
        (
            "C2.1",
            r"package VehicleGeometryPkg \{",
            "package VehicleGeometryPkg {\nprivate import SequenceFunctions::size;\nprivate import ControlFunctions::forAll;",
            "Resolve the two real standard-library functions.",
        ),
        (
            "C4.3",
            r"lugBolts->forAll\(bolt \|",
            "lugBolts->forAll { in bolt : LugBolt;",
            "Use a SysML inline expression function body instead of an OCL lambda.",
        ),
        (
            "C4.3",
            r"bolt.axialOffset == -8\.0\)",
            "bolt.axialOffset == -8.0 }",
            "Close the same quantified predicate as an expression body.",
        ),
    ],
    119: [
        (
            "C4.1",
            r"connection typedMultiCausation : MultiCausationConnection \{[\s\S]*?\n    \}",
            "connection typedMultiCausation : MultiCausationConnection connect (causeA, causeB, affectedA, affectedB);",
            "Connect the same four intended role features at the connector boundary.",
        ),
        (
            "C4.1",
            r"connection untypedMultiCausation \{\s*connect causeA to affectedB;\s*connect causeB to affectedA;\s*\}",
            "connection untypedMultiCausation connect (causeA, causeB, affectedB, affectedA);",
            "Give the outer connection its intended related features.",
        ),
        (
            "C4.1",
            r"connection inlineMultiCausation \{\s*connect eventOccurrence to affectedPart;\s*connect itemCause to operationalAction;\s*\}",
            "connection inlineMultiCausation connect (eventOccurrence, itemCause, affectedPart, operationalAction);",
            "Bind outer inline multi-causation ends.",
        ),
        (
            "C4.1",
            r"connection namedRoleCausation : MultiCausationConnection \{[\s\S]*?\n    \}",
            "connection namedRoleCausation : MultiCausationConnection connect (eventOccurrence, itemCause, affectedPart, operationalAction);",
            "Keep all four named-role endpoint values in the proper connector context.",
        ),
        (
            "C4.1",
            r"connection causationOccurrenceToPart : CausationLink \{\s*connect eventOccurrence to affectedPart;\s*\}",
            "connection causationOccurrenceToPart : CausationLink connect eventOccurrence to affectedPart;",
            "Connect the pair at the outer causation link.",
        ),
        (
            "C4.1",
            r"connection causationItemToAction : CausationLink \{\s*connect itemCause to operationalAction;",
            "connection causationItemToAction : CausationLink connect itemCause to operationalAction {",
            "Retain metadata and connect the actual causation link endpoints.",
        ),
    ],
}

# Continued source-level adjudication. These are fixed interventions, not inferred labels.
MORE = {
    13: [
        (
            "C1.2",
            r"#GoalTag\s*metadata statusAnnotation",
            "metadata statusAnnotation",
            "A prefix tag immediately before another metadata usage composes metadata types; relocate it to the intended requirement.",
        ),
        (
            "C1.2",
            r"(?m)^(\s*)requirement vehicleMassRequirement",
            r"\1#GoalTag requirement vehicleMassRequirement",
            "Attach the Goal tag to its actual requirement target.",
        ),
    ],
    24: [
        (
            "C1.2",
            r"private succession\s+first",
            "private succession returnToTest first",
            "Give the private guarded succession its intended explicit name.",
        )
    ],
    32: [
        (
            "C1.2",
            r"in totalMass == sum\(partMasses\);",
            "totalMass == sum(partMasses)",
            "Undo an assignment-oriented match on an equality expression; keep the same equation.",
        )
    ],
    36: [
        (
            "C1.2",
            r"#GoalMetadata\s*assume constraint payloadMassLimit : PayloadMassLimit;",
            "assume constraint payloadMassLimit : PayloadMassLimit { metadata : GoalMetadata; }",
            "Attach metadata inside the assumption usage; prefix metadata cannot precede assume.",
        )
    ],
    47: [
        (
            "C3.1",
            r"in attribute heatTransfer : Real",
            "in attribute heatTransfer : ScalarValues::Real",
            "Resolve scalar Real rather than the imported quantity ambiguity.",
        ),
        (
            "C4.2",
            r"flow from gasIn to",
            "flow from self.gasIn to",
            "Qualify the action boundary input.",
        ),
        (
            "C4.2",
            r"to gasOut;",
            "to self.gasOut;",
            "Qualify the action boundary output.",
        ),
    ],
    61: [
        (
            "C4.2",
            r"part p;\s*\n\s*// Self-directed",
            "part p { item messagePayload : Message; }\n// Self-directed",
            "Declare the message feature carried by the self-directed flow.",
        ),
        (
            "C4.2",
            r"flow f : F from p to p;",
            "flow f : F from p.messagePayload to p.messagePayload;",
            "Retain self-transfer with actual payload paths.",
        ),
    ],
    90: [
        (
            "C1.2",
            r"bind mc.partMasses#\(1\) = eng.m;\s*bind mc.partMasses#\(2\) = trans.m;",
            "bind mc.partMasses = (eng.m, trans.m);",
            "Bind the same ordered collection rather than treating indexed expressions as feature references.",
        ),
        (
            "C1.2",
            r"constraint mass <=",
            "mass <=",
            "Remove incomplete nested constraint keyword from the Boolean expression.",
        ),
    ],
    103: [
        (
            "C1.2",
            r"connect (?:cause = )?\(([^()]*)\) to (?:effect = )?\(([^()]*)\);",
            r"connect (\1, \2);",
            "Express the same four causal endpoints using n-ary connector syntax.",
        ),
        (
            "C1.2",
            r"metadata CausationMetadata \{",
            "metadata : CausationMetadata {",
            "Specify the metadata usage type explicitly.",
        ),
    ],
    116: [
        (
            "C1.2",
            r"bind (lowerBound|upperBound|requiredTotal) =",
            r"in \1 =",
            "Literal parameter values require feature-value binding, not a binding connector endpoint.",
        ),
        (
            "C2.2",
            r"bind (cylinderCount|rollBarCount|lugBoltCounts) =",
            r"in \1 =",
            "Use parameter value binding across the enclosing configuration context.",
        ),
        (
            "C3.2",
            r"(subject :>> vehicle) =",
            r"\1 default =",
            "Permit the satisfaction trace to supply its subject.",
        ),
    ],
    10: [
        (
            "C1.2",
            r": (maximize|minimize);",
            r"enum \1;",
            "Use actual enumeration member grammar.",
        ),
        (
            "C1.2",
            r"(assume constraint atLeastOneCandidate) : alternatives->size\(\) >= 1;",
            r"\1 { size(alternatives) >= 1 }",
            "Place the same predicate in a constraint body.",
        ),
        (
            "C1.2",
            r"((?:require )?constraint \w+) :\s*(selectedEngine.performanceScore == alternatives.performanceScore)->max\(\);",
            r"\1 { selectedEngine.performanceScore == max(alternatives.performanceScore) }",
            "Retain maximum-score equality as a Boolean expression.",
        ),
        (
            "C2.1",
            r"package PropulsionTradeStudy \{",
            "package PropulsionTradeStudy {\nprivate import SequenceFunctions::size;",
            "Resolve the existing sequence size function.",
        ),
        (
            "C4.3",
            r"subject selectedEngine : Engine;",
            "ref part selectedEngine : Engine;",
            "Keep only one requirement subject; retain the selected-engine reference.",
        ),
        (
            "C4.3",
            r"subject selectedEngine =",
            "ref part selectedEngine =",
            "Bind the same selected-engine reference.",
        ),
        (
            "C1.2",
            r"calculation evaluationFunction\(candidate : Engine\) : ScalarValues::Real;",
            "calc evaluationFunction { in candidate : Engine; return : ScalarValues::Real; }",
            "Put calculation parameters and return inside the body.",
        ),
        (
            "C1.2",
            r"calculation evaluationFunction\(candidate : Engine\) : ScalarValues::Real redefines evaluationFunction \{\s*return candidate.performanceScore;\s*\}",
            "calc :>> evaluationFunction { in candidate : Engine; return : ScalarValues::Real = candidate.performanceScore; }",
            "Preserve the score-returning calculation with legal redefinition syntax.",
        ),
    ],
}
for _number, _operations in MORE.items():
    FOLLOWUP.setdefault(_number, []).extend(_operations)

MORE2 = {
    10: [
        (
            "C3.2",
            r"subject alternatives =",
            "subject alternatives default =",
            "Allow the satisfaction relation to bind the requirement subject.",
        )
    ],
    23: [
        (
            "C4.3",
            r"render rendering r2 : R;",
            "rendering r2 : R;",
            "r2 is required as a rendering declaration; only r is rendered by this view.",
        )
    ],
    36: [
        (
            "C1.2",
            r"assume constraint payloadMassLimit : PayloadMassLimit \{ metadata : GoalMetadata; \}",
            "assume #GoalMetadata constraint payloadMassLimit : PayloadMassLimit;",
            "Place the semantic metadata between the assumption prefix and constraint keyword as required by the grammar.",
        )
    ],
    90: [
        (
            "C3.3",
            r"constraint c3 : MassConstraint3 \{[\s\S]*?\n}\s*\n    }",
            "constraint c3 : MassConstraint3 { in totalMass = m; in partMasses = (eng.m, trans.m); }\n    }",
            "Bind inherited constraint parameters without adding a second result expression.",
        ),
        (
            "C3.3",
            r"(?m)^(\s*)attribute (totalMass|partMasses) :",
            r"\1in attribute \2 :",
            "Give the reusable constraint parameters the intended input direction.",
        ),
        (
            "C1.2",
            r"bind mc.partMasses = \(eng.m, trans.m\);",
            "constraint massEntries { mc.partMasses == (eng.m, trans.m) }",
            "Express the same collection equality as a constraint rather than a connector endpoint expression.",
        ),
    ],
    6: [
        (
            "C1.2",
            r"\bstandard\b",
            "'standard'",
            "Quote the reserved standard keyword used as an enum value.",
        ),
        (
            "C1.2",
            r"connect \(wheel\[([1-4])\], pin\[([1-4])\], deck\)",
            r"connect (wheel#(\1), pin#(\2), deck)",
            "Use actual sequence indexing for the four wheel and pin endpoint expressions.",
        ),
    ],
    7: [
        (
            "C1.2",
            r"bind (powerEq.velocity|accelerationEq.acceleration) = ([^;]+);",
            r"constraint { \1 == \2 }",
            "Indexed sequences are expressions; retain the same equality in a constraint body.",
        ),
        (
            "C1.2",
            r"analysis case",
            "analysis",
            "Use the actual analysis case keyword form.",
        ),
    ],
    19: [
        (
            "C1.2",
            r"association def",
            "connection def",
            "Use v2 connection definitions for the same role associations.",
        ),
        (
            "C1.2",
            r"(?m)^(\s*)(accountBoundSignal|cartBoundSignal|productAddedSignal|productRemovedSignal) :",
            r"\1accept \2 :",
            "Use accept for the explicitly declared transition triggers.",
        ),
    ],
    81: [
        (
            "C2.3",
            r"import Analysis::",
            "import AnalysisCases::",
            "Use the actual pinned analysis case package.",
        ),
        (
            "C1.2",
            r"first terminate targetProcessor.activeProcess;",
            "first start; then terminate targetProcessor.activeProcess;",
            "Introduce the termination usage after a succession source.",
        ),
        (
            "C1.2",
            r"verification case",
            "verification",
            "Use actual verification definition and usage syntax.",
        ),
        (
            "C1.2",
            r"verify (orderedTermination|completeShutdown) by terminationVerification;",
            r"ref verification \1Evidence : TerminationVerification = terminationVerification;",
            "Retain references to the verification case whose objective verifies both requirements.",
        ),
    ],
    87: [
        (
            "C1.2",
            r"unit def millimeter;",
            "alias millimeter for SI::mm;",
            "Use the existing millimeter unit.",
        ),
        (
            "C1.2",
            r"unit def degree;",
            "alias degree for SI::degree;",
            "Use the existing degree unit.",
        ),
        (
            "C2.3",
            r":>> unit =",
            ":>> mRef =",
            "Bind the actual measurement-reference feature.",
        ),
        (
            "C3.1",
            r"attribute def Length :> ScalarValues::Real",
            "attribute def Length :> ISQ::LengthValue",
            "A length with a measurement reference is a quantity value.",
        ),
        (
            "C3.1",
            r"attribute def Angle :> ScalarValues::Real",
            "attribute def Angle :> ISQ::AngularMeasureValue",
            "An angle with a measurement reference is an angular quantity value.",
        ),
        (
            "C1.2",
            r"\bframe (localFrame|wheelFrame|vehicleFrame) :",
            r"part \1 :",
            "Keep coordinate-frame objects as actual part usages.",
        ),
        (
            "C1.2",
            r"(constraint \w+) : \{",
            r"\1 {",
            "Remove the empty constraint type clause.",
        ),
        (
            "C2.2",
            r"lugBolts\[([1-5])\]",
            r"lugBolts#(\1)",
            "Use sequence indexing for the five explicit bolt positions.",
        ),
    ],
    113: [
        (
            "C1.2",
            r"((?:assume |require )?constraint) ([^;{}\n]*?)->size\(\) (=|>=|<=) ([0-9]+);",
            r"\1 { size(\2) \3 \4 }",
            "Keep each cardinality predicate in a Boolean constraint body.",
        ),
        (
            "C1.2",
            r"(size\([^\n]+\)) = (\d+)",
            r"\1 == \2",
            "Use equality comparison in each cardinality expression.",
        ),
        (
            "C2.1",
            r"package ConstrainingDecomposition \{",
            "package ConstrainingDecomposition {\nprivate import SequenceFunctions::size;",
            "Import the actual size function used by the count constraints.",
        ),
    ],
    101: [
        (
            "C1.2",
            r"actor def User;",
            "part def User;",
            "Actor roles are typed by part definitions.",
        ),
        (
            "C1.2",
            r"id \"GOAL-001\";",
            "doc /* GOAL-001 */",
            "Preserve the textual goal identifier in legal documentation.",
        ),
        (
            "C1.2",
            r"text \"([^\"]+)\";",
            r"doc /* \1 */",
            "Preserve the goal's text as documentation.",
        ),
        (
            "C1.2",
            r"objective \"([^\"]+)\";",
            r"objective goalObjective { doc /* \1 */ }",
            "Retain a formal objective and its original goal text.",
        ),
        (
            "C1.2",
            r"include (uc[12]) :",
            r"include use case \1 :",
            "Introduce included use case usages explicitly.",
        ),
        (
            "C1.2",
            r"bind ([\w.]+) to ([\w.]+);",
            r"bind \1 = \2;",
            "Use binding equality grammar.",
        ),
    ],
    114: [
        (
            "C1.2",
            r"performed by (user|flashlight|reflectingSource);",
            "",
            "Relocate each invented performed-by statement into a real part-owned performance below.",
        ),
        (
            "C4.3",
            r"interface commandLink",
            "perform userAction : illuminationSequence.sendCommand;\nperform flashlightAction : illuminationSequence.produceDirectedLight;\nperform reflectionAction : illuminationSequence.reflectLight;\ninterface commandLink",
            "Retain the three action references before assigning them to their structural performers.",
        ),
        (
            "C4.3",
            r"part user : User;",
            "part user : User { perform FlashlightSystem::illuminationSequence.sendCommand; }",
            "User performs the original sending step.",
        ),
        (
            "C4.3",
            r"part flashlight : Flashlight;",
            "part flashlight : Flashlight { perform FlashlightSystem::illuminationSequence.produceDirectedLight; }",
            "Flashlight performs the original light-production step.",
        ),
        (
            "C4.3",
            r"part reflectingSource : ReflectingSource;",
            "part reflectingSource : ReflectingSource { perform FlashlightSystem::illuminationSequence.reflectLight; }",
            "Reflecting source performs the original reflection step.",
        ),
        (
            "C4.2",
            r"from src to dst;",
            "from src.command to dst.command;",
            "Use conveyed command feature paths.",
        ),
        (
            "C4.3",
            r"succession s1 first sendCommand then produceDirectedLight;",
            "succession flow s1 from sendCommand.commandOut to produceDirectedLight.commandIn;",
            "Keep ordering and convey the command along the required succession flow.",
        ),
        (
            "C4.3",
            r"succession s2 first produceDirectedLight then reflectLight;",
            "succession flow s2 from produceDirectedLight.lightOut to reflectLight.lightIn;",
            "Keep ordering and convey light along the required succession flow.",
        ),
    ],
}
for _number, _operations in MORE2.items():
    FOLLOWUP.setdefault(_number, []).extend(_operations)
TRANSFORMS.setdefault(87, []).append(("C1.2", "normalize_boolean_bodies"))

MORE3 = {
    6: [
        (
            "C1.2",
            r"connect \(wheel#\(([1-4])\), pin#\(([1-4])\), deck\)",
            r"connect ([1] wheel, [1] pin, deck)",
            "Use legal singleton endpoint counts; indexing is not a feature reference in connector syntax. The original per-index identity remains a separate semantic limitation.",
        )
    ],
    7: [
        (
            "C3.2",
            r"((?:in|inout) attribute (?:\w*Conversion|\w*Factor)\s*:[^=;]+) =",
            r"\1 default =",
            "Permit explicit conversion-factor rebindings while retaining the same defaults.",
        )
    ],
    19: [
        (
            "C1.2",
            r"(?m)^(\s*)committedSignal :",
            r"\1accept committedSignal :",
            "Supply accept for the remaining commit transition trigger.",
        )
    ],
    36: [
        (
            "C3.3",
            r"assume #GoalMetadata constraint payloadMassLimit : PayloadMassLimit;",
            "assume #GoalMetadata constraint payloadMassLimit;",
            "Semantic metadata already supplies the constraint's Goal-based type; avoid a second incompatible explicit constraint definition. The unbound optional payload limits were not part of the stated formula.",
        )
    ],
    42: [
        (
            "C1.2",
            r"connector\b",
            "connection",
            "Use actual v2 connection definition and usage grammar.",
        ),
        ("C1.2", r"@M", "#M", "Place metadata before its annotated declaration."),
        (
            "C4.1",
            r"connection (fourWayBus|explicitThreeEnd|q|abLink) : (\w+) \{\s*end end1 = ([^;]+);\s*end end2 = ([^;]+);(?:\s*end end3 = ([^;]+);)?(?:\s*end end4 = ([^;]+);)?\s*\}",
            r"connection \1 : \2 connect (\3, \4\g<5>\g<6>);",
            "Move end values to the connected outer context; n-ary comma separation is completed in the next intervention.",
        ),
        (
            "C1.2",
            r"connect \(d1, d2d3d4\)",
            "connect (d1, d2, d3, d4)",
            "Retain all four bus ends with separators.",
        ),
        (
            "C1.2",
            r"connect \(d1, d2d3\)",
            "connect (d1, d2, d3)",
            "Retain all three explicit connector ends with separators.",
        ),
        (
            "C1.2",
            r"flow selfDirected : F \{\s*from p.outPort to p.inPort;\s*\}",
            "flow selfDirected : F from p.outPort.outgoing to p.inPort.incoming;",
            "Put the flow endpoints on the header with payload feature paths.",
        ),
        (
            "C4.2",
            r"from a.outPort to b.inPort;",
            "from a.outPort.outgoing to b.inPort.incoming;",
            "Use actual message features.",
        ),
        (
            "C4.1",
            r"interface selfInterface : BinaryInterface \{\s*end source = p.outPort;\s*end target = p.inPort;\s*\}",
            "interface selfInterface : BinaryInterface connect p.outPort to p.inPort;",
            "Connect the actual interface ends.",
        ),
    ],
    55: [
        ("C1.2", r"\bstandard\b", "'standard'", "Quote the reserved enum value."),
        (
            "C1.2",
            r"flow connection",
            "interface",
            "Represent port-to-port flow connectors as interfaces.",
        ),
        (
            "C2.3",
            r": (Length|Mass|Temp)\b",
            lambda m: (
                ": "
                + {
                    "Length": "LengthValue",
                    "Mass": "MassValue",
                    "Temp": "TemperatureValue",
                }[m[1]]
            ),
            "Use actual pinned quantity value type names.",
        ),
        ("C1.2", r"\[°C\]", "[SI::'°C']", "Quote the degree-Celsius unit name."),
        (
            "C1.2",
            r"connect wheel to mountPin to deck",
            "connect (wheel, mountPin, deck)",
            "Retain the same ternary role endpoints.",
        ),
        (
            "C3.3",
            r"variant part bolt : SteelBolt;\s*variant part bolt : AluminumBolt;",
            "variation part bolt : Bolt { variant part steelBolt : SteelBolt; variant part aluminumBolt : AluminumBolt; }",
            "Place both choices inside one named variation rather than colliding member names.",
        ),
    ],
    81: [
        (
            "C1.2",
            r"state terminating\b",
            "state stopping",
            "Quote or rename the reserved terminating keyword used as a state name.",
        ),
        (
            "C1.2",
            r"then terminating;",
            "then stopping;",
            "Keep transitions targeting the renamed state.",
        ),
        (
            "C1.2",
            r"first terminating\b",
            "first stopping",
            "Keep transitions from the renamed state.",
        ),
        (
            "C1.2",
            r"first terminate activeProcess;",
            "first start; then terminate activeProcess;",
            "Use an initial succession before the nested terminate action.",
        ),
    ],
    88: [
        (
            "C1.2",
            r"#(sosTag|cloudTag|systemTag|serviceTag|serviceDefinitionTag|serviceInterfaceTag|protocolTag|encodingTag)\b",
            lambda m: (
                "metadata : "
                + {
                    "sosTag": "SystemOfSystemsTag",
                    "cloudTag": "LocalCloudTag",
                    "systemTag": "ArrowheadSystemTag",
                    "serviceTag": "ArrowheadServiceTag",
                    "serviceDefinitionTag": "ServiceDefinitionTag",
                    "serviceInterfaceTag": "ServiceInterfaceTag",
                    "protocolTag": "InterfaceProtocolTag",
                    "encodingTag": "EncodingKindTag",
                }[m[1]]
                + ";"
            ),
            "Annotate the containing owner explicitly using the actual metadata definition rather than an instance name.",
        )
    ],
    90: [
        (
            "C3.3",
            r"constraint c3 : MassConstraint3 \{[\s\S]*?\n\}\s*\n    }",
            "constraint c3 : MassConstraint3 { in totalMass = m; in partMasses = (eng.m, trans.m); }\n    }",
            "Replace the extra result body with input-value bindings; the reusable summation predicate remains inherited.",
        )
    ],
    114: [
        (
            "C3.1",
            r"(in|out) item (command|light) :",
            r"\1 attribute \2 :",
            "Scalar signal attributes are not item-typed occurrences.",
        ),
        (
            "C1.2",
            r"perform (?:userAction|flashlightAction|reflectionAction) : illuminationSequence.\w+;",
            "",
            "Remove the unsuccessful additional typed performances; the intended part-owned feature performances remain.",
        ),
    ],
}
# Keep serialized replacement strings in the replay evidence.
MORE3[55][2:3] = [
    ("C2.3", r": Length\b", ": LengthValue", "Use the actual length value type."),
    ("C2.3", r": Mass\b", ": MassValue", "Use the actual mass value type."),
    (
        "C2.3",
        r": Temp\b",
        ": TemperatureValue",
        "Use the actual temperature value type.",
    ),
]
MORE3[88] = [
    (
        "C1.2",
        "#" + tag + r"\b",
        "metadata : " + definition + ";",
        "Place the same annotation on its enclosing owner using its metadata definition.",
    )
    for tag, definition in {
        "sosTag": "SystemOfSystemsTag",
        "cloudTag": "LocalCloudTag",
        "systemTag": "ArrowheadSystemTag",
        "serviceTag": "ArrowheadServiceTag",
        "serviceDefinitionTag": "ServiceDefinitionTag",
        "serviceInterfaceTag": "ServiceInterfaceTag",
        "protocolTag": "InterfaceProtocolTag",
        "encodingTag": "EncodingKindTag",
    }.items()
]
MORE3[6] = [
    (
        "C4.1",
        r"connect \(wheel#\((" + str(i) + r")\), pin#\((" + str(i) + r")\), deck\)",
        "connect (wheel" + str(i) + ", pin" + str(i) + ", deck)",
        "Name the indexed wheel/pin references so connector ends remain feature references.",
    )
    for i in range(1, 5)
] + [
    (
        "C2.2",
        r"connection wheelMount1",
        "\n".join(
            "ref part wheel"
            + str(i)
            + " : Wheel = wheel#("
            + str(i)
            + ");\nref part pin"
            + str(i)
            + " : Pin = pin#("
            + str(i)
            + ");"
            for i in range(1, 5)
        )
        + "\nconnection wheelMount1",
        "Retain each original per-index wheel and pin identity explicitly.",
    )
]
MORE3[36] = [
    (
        "C3.3",
        r"assume #GoalMetadata constraint payloadMassLimit : PayloadMassLimit;",
        "assume #GoalMetadata constraint payloadMassLimit { attribute payloadMass : MassValue; attribute payloadMassLimitValue : MassValue; payloadMass <= payloadMassLimitValue }",
        "Keep the payload inequality in an inline constraint while the semantic metadata supplies the Goal-based type.",
    )
]
for _number, _operations in MORE3.items():
    FOLLOWUP.setdefault(_number, []).extend(_operations)

MORE4 = {
    6: [
        ("C2.3", r"SI::degC\b", "SI::'°C'", "Use the actual Celsius unit name."),
        (
            "C3.3",
            r"(?m)^(\s*):>> (m|mEngine|mBlade|mDeck|mHandle|mWheels|mTotal) =",
            r"\1in :>> \2 =",
            "Retain the input directions of inherited mass-constraint parameters.",
        ),
        (
            "C3.2",
            r"(subject[^;\n=]+) =",
            r"\1 default =",
            "Allow satisfaction traces to supply the same subject instead of overriding fixed bindings.",
        ),
    ],
    19: [
        (
            "C4.2",
            r"flow from (account|product|cartEndCount|productEndCount|accountEndCount|link) to",
            r"flow from self.\1 to",
            "Qualify action-boundary input features.",
        ),
        (
            "C4.2",
            r"to selection;",
            "to self.selection;",
            "Qualify the action boundary output feature.",
        ),
        (
            "C3.2",
            r"(subject[^;\n=]+) =",
            r"\1 default =",
            "Allow the satisfaction traces to provide their subjects.",
        ),
        (
            "C1.2",
            r"verify (selectionCardinalityRequirement|namedRoleEquivalenceRequirement) by selectionCardinalityVerification;",
            r"ref verification \1Evidence = selectionCardinalityVerification;",
            "Retain the existing verification usage by reference; its objective names the requirements.",
        ),
    ],
    37: [
        (
            "C1.2",
            r"verify analysisObjective by analysisContext.analysisPlan;",
            "ref analysis analysisEvidence = analysisContext.analysisPlan;",
            "Preserve the analysis evidence reference using an actual typed usage.",
        ),
        (
            "C4.3",
            r"subject v : V \[1\];",
            "subject 'subject' : V [1];",
            "Align the objective and case inherited subject names.",
        ),
        (
            "C2.2",
            r"\bv\.m\b",
            "'subject'.m",
            "Keep all subject mass expressions on the aligned feature.",
        ),
        (
            "C4.3",
            r"objective obj : AnalysisObjective \[1\];",
            "objective obj : AnalysisObjective [1] { subject :>> 'subject' default = AnalysisCase::'subject'; }",
            "Explicitly redefine the inherited objective subject.",
        ),
        (
            "C4.3",
            r"objective planObjective : AnalysisObjective \[1\] \{",
            "objective planObjective : AnalysisObjective [1] { subject :>> 'subject' default = AnalysisPlan::'subject';",
            "Bind the plan objective's inherited subject.",
        ),
        (
            "C2.2",
            r"\bobj\.v\b",
            "obj.'subject'",
            "Keep the existing objective-to-subject binding.",
        ),
        (
            "C2.2",
            r"\banalysisCase\.v\b",
            "analysisCase.'subject'",
            "Keep the nested analysis subject binding.",
        ),
        (
            "C2.2",
            r"\bsubject :>> v\b",
            "subject :>> 'subject'",
            "Bind the aligned subject in usages.",
        ),
        (
            "C2.2",
            r"\b(in item :>> component|in item component) = v;",
            r"\1 = 'subject';",
            "Keep the computation on the case's subject.",
        ),
        (
            "C2.2",
            r"satisfy obj by v;",
            "satisfy obj by 'subject';",
            "Satisfy the objective by the aligned component subject.",
        ),
        (
            "C4.2",
            r"to planReport;",
            "to self.planReport;",
            "Qualify the action/case boundary output.",
        ),
        (
            "C4.2",
            r"to contextReport;",
            "to self.contextReport;",
            "Qualify the enclosing context boundary output.",
        ),
        (
            "C3.2",
            r"(subject :>> 'subject') =",
            r"\1 default =",
            "Allow satisfaction links to bind the objective subject.",
        ),
    ],
    47: [
        (
            "C2.2",
            r"\Aprivate import ISQ::\*;\s*",
            "",
            "Revert the unsuccessful import probe: all generated thermodynamic variables are scalar Real; the extra wildcard import masks inherited/local names.",
        )
    ],
    81: [
        (
            "C2.2",
            r"assign target.isActive := true;",
            "assign TerminationVerification::target.isActive := true;",
            "Resolve the verification's target outside the assignment action's inherited target parameter.",
        ),
        (
            "C2.3",
            r"return verdict : VerdictKind;",
            "return verdict : VerificationCases::VerdictKind;",
            "Resolve the actual verification verdict enumeration.",
        ),
        (
            "C2.2",
            r"allocate activeWorkflow to hostProcessor;",
            "allocation workflowAllocation allocate activeWorkflow to hostProcessor;",
            "Declare the allocation usage explicitly in the structural context.",
        ),
        (
            "C3.2",
            r"(subject processor) =",
            r"\1 default =",
            "Allow satisfaction traces to bind the same processor subject.",
        ),
    ],
    88: [
        (
            "C1.2",
            r"require requirement (\w+) : (\w+);",
            r"requirement \1 : \2; require \1;",
            "Declare each nested requirement before requiring it by reference.",
        ),
        (
            "C3.3",
            r"assert constraint serviceDescriptionValid",
            "ref assert constraint serviceDescriptionValid",
            "Port-owned non-port usages must be referential.",
        ),
        (
            "C4.2",
            r"flow from request to",
            "flow from self.request to",
            "Qualify the behavior boundary request.",
        ),
        (
            "C4.2",
            r"to response;",
            "to self.response;",
            "Qualify the behavior boundary response.",
        ),
    ],
}
for _number, _operations in MORE4.items():
    FOLLOWUP.setdefault(_number, []).extend(_operations)

MORE5 = {
    31: [
        (
            "C1.2",
            r"port (\w+) : ([~\w]+) \{ direction : (inout|in|out); \}",
            r"\3 port \1 : \2;",
            "Use the prefix direction modifier on the same port usages.",
        ),
        (
            "C1.2",
            r"(part def \w+) : (\w+)",
            r"\1 :> \2",
            "Use specialization between definitions.",
        ),
        (
            "C1.2",
            r"connect ([\w.]+) to ([\w.]+) with (\w+);",
            r"interface : \3 connect \1 to \2;",
            "Preserve all typed interface connections using actual grammar.",
        ),
        (
            "C3.1",
            r"flow (driveTorque|mountingTorque) : Torque;",
            r"flow \1 of Torque;",
            "Torque is a conveyed item type, not a flow definition.",
        ),
        (
            "C4.1",
            r"interface def DriveConnection \{\s*flow driveTorque of Torque;\s*\}",
            "interface def DriveConnection { end source : DrivePort; end target : ~DrivePort; flow driveTorque from source.nominalTorque to target.nominalTorque; }",
            "Declare the two actual port ends and their conveyed torque path.",
        ),
        (
            "C4.1",
            r"interface def MountTorqueConnection \{\s*flow mountingTorque of Torque;\s*\}",
            "interface def MountTorqueConnection { end source : MountPort; end target : MountPort; flow mountingTorque from source.tighteningTorque to target.tighteningTorque; }",
            "Declare mounting ends and their existing scalar torque feature paths.",
        ),
        (
            "C3.1",
            r"flow (\w+) : Torque from",
            r"flow \1 of Torque from",
            "Use conveyed payload typing for each explicit transfer.",
        ),
        (
            "C4.2",
            r"from ([\w.]+(?:Mount|\.mount)) to ([\w.]+(?:Mount|\.mount));",
            r"from \1.tighteningTorque to \2.tighteningTorque;",
            "Keep mounting flows on the existing torque features.",
        ),
        (
            "C4.2",
            r"from ([\w.]+(?:Drive|\.hub)) to ([\w.]+(?:Drive|\.hub));",
            r"from \1.nominalTorque to \2.nominalTorque;",
            "Keep drive flows on the existing torque features.",
        ),
        (
            "C1.2",
            r"occ def",
            "part def",
            "Lifecycle snapshot/lifetime containers are used as part types.",
        ),
        (
            "C1.2",
            r"bind ([\w.]+) to ([\w.]+);",
            r"bind \1 = \2;",
            "Use binding equality for the same identity links.",
        ),
        (
            "C1.2",
            r"((?:assume |require )?constraint) ([^;{}\n]+);",
            r"\1 { \2 }",
            "Preserve bare constraint expressions in Boolean bodies.",
        ),
        (
            "C1.2",
            r"id \"([^\"]+)\";",
            r"doc /* \1 */",
            "Preserve requirement identifiers as documentation.",
        ),
        (
            "C2.2",
            r"\b(FRONT_LEFT|FRONT_RIGHT)\b(?!;\s*FRONT|;\s*\})",
            r"WheelPosition::\1",
            "Resolve wheel-position enumeration values explicitly.",
        ),
        (
            "C1.2",
            r"subject vehicle1800.frontLeft.lugbolts;",
            "subject lugbolt default = vehicle1800.frontLeft.lugbolts;",
            "Bind the actual inherited requirement subject.",
        ),
        (
            "C1.2",
            r"subject vehicle1700.rearRight.lugbolts;",
            "subject lugbolt default = vehicle1700.rearRight.lugbolts;",
            "Bind the corresponding rear lugbolt subject.",
        ),
        (
            "C1.2",
            r"subject vehicle1800Lifetime;",
            "subject lifetime default = vehicle1800Lifetime;",
            "Bind the movement requirement lifetime subject.",
        ),
        (
            "C1.2",
            r"verify wheelMovement by vehicle1800Lifetime;",
            "verification wheelMovementVerification { subject lifetime = vehicle1800Lifetime; objective { verify wheelMovement; } }",
            "Retain the requested verification trace using an actual verification case objective.",
        ),
    ],
    34: [
        (
            "C1.2",
            r"unit def kg;",
            "alias kg for SI::kg;",
            "Use the existing mass unit.",
        ),
        ("C1.2", r"unit def N;", "alias N for SI::N;", "Use the existing force unit."),
        (
            "C1.2",
            r"unit def m_per_s;",
            "attribute m_per_s = SI::m / SI::s;",
            "Preserve the compound speed unit as an expression.",
        ),
        (
            "C1.2",
            r"unit def m_per_s2;",
            "attribute m_per_s2 = SI::m / SI::s**2;",
            "Preserve the compound acceleration unit as an expression.",
        ),
        (
            "C1.2",
            r"connector def",
            "flow def",
            "The continuous-flow base must be an actual flow definition.",
        ),
        (
            "C1.2",
            r"data def",
            "attribute def",
            "Data records are represented by structured attribute definitions.",
        ),
        (
            "C1.2",
            r"input input :",
            "in 'input' :",
            "Use input parameter syntax and quote the reserved feature name.",
        ),
        (
            "C1.2",
            r"output output :",
            "out 'output' :",
            "Use output parameter syntax and quote the reserved feature name.",
        ),
        (
            "C3.1",
            r"state stateSpace :",
            "attribute stateSpace :",
            "The cart state record is an attribute value, not a state machine.",
        ),
        (
            "C1.2",
            r"ref state :",
            "ref attribute 'state' :",
            "Keep the derivative's reference to the structured state attribute.",
        ),
        (
            "C1.2",
            r"calculation getDerivative : CartStateDerivative \{\s*:result.state = stateSpace;\s*:result.accel = input.force / mass;\s*\}",
            "calc getDerivative { return result : CartStateDerivative = new CartStateDerivative('state' = stateSpace, accel = 'input'.force / mass); }",
            "Preserve both derivative fields using a structured return constructor.",
        ),
        (
            "C1.2",
            r"calculation getOutput : CartOutput \{\s*:result.velocity = stateSpace.velocity;\s*\}",
            "calc getOutput { return result : CartOutput = new CartOutput(velocity = stateSpace.velocity); }",
            "Preserve the output velocity calculation.",
        ),
        (
            "C1.2",
            r"calculation getOutput : PusherOutput \{\s*:result.force = pusherForce;\s*\}",
            "calc getOutput { return result : PusherOutput = new PusherOutput(force = pusherForce); }",
            "Preserve the pusher force output calculation.",
        ),
        (
            "C1.2",
            r"flow connection continuousSignalFlow :> ContinuousFlow \{\s*connect pusher.pusherBehavior.output to cart.cartBehavior.input;\s*\}",
            "flow continuousSignalFlow : ContinuousFlow from pusher.pusherBehavior.'output' to cart.cartBehavior.'input';",
            "Use the same behavioral endpoints in actual flow syntax.",
        ),
    ],
    35: [
        (
            "C1.2",
            r"action def DecisionTestWorkflow \{[\s\S]*?\n  \}\s*\n\s*state def",
            "action def DecisionTestWorkflow {\n action A1 : A1Def { in x = DecisionTest::x; }\n action A2 : A2Def { in x = DecisionTest::x; }\n action A3 : A3Def { in x = DecisionTest::x; }\n first start; then decide test_x;\n first test_x if x == 1.0 then A1;\n first test_x if x > 1.0 then A2;\n first test_x if not (x == 1.0 or x > 1.0) then A3;\n first A1; then decide D;\n first D if booleanBranch == true then A1;\n first D if booleanBranch == false then A2;\n }\n state def",
            "Retain the two decisions, three actions, parameter bindings and all five branch predicates in actual control-flow grammar.",
        ),
        (
            "C1.2",
            r"initial state Initial;",
            "state Initial; entry; then Initial;",
            "Use a state entry succession for the same initial state.",
        ),
        (
            "C1.2",
            r"transition (\w+) from (\w+) to (\w+) if (\([^;]+\));",
            r"transition \1 first \2 if \4 then \3;",
            "Move transition guards before the target state.",
        ),
        (
            "C1.2",
            r"transition (\w+) from (\w+) to (\w+);",
            r"transition \1 first \2 then \3;",
            "Use actual transition source and target notation.",
        ),
        (
            "C1.2",
            r"id : ScalarValues::String \[1\];",
            "attribute id : ScalarValues::String [1];",
            "Declare the textual identifier attribute explicitly.",
        ),
        (
            "C1.2",
            r"subject : DecisionTestSystem \[1\];",
            "subject system : DecisionTestSystem [1];",
            "Name the requirement's subject feature.",
        ),
        (
            "C2.2",
            r"\bsubject\.(x|booleanBranch)",
            r"system.\1",
            "Keep all predicates bound to the named subject.",
        ),
        (
            "C1.2",
            r"subject = decisionTestSystem;",
            "subject system default = decisionTestSystem;",
            "Bind the same system subject while allowing its satisfaction trace.",
        ),
        (
            "C1.2",
            r"verify decisionTestRequirement by (testXTotalCoverage|booleanTotalCoverage);",
            r"verification \1Evidence { subject system = decisionTestSystem; objective { verify decisionTestRequirement; } assert constraint : BooleanCoverageConstraint { in b = DecisionTest::booleanBranch; } }",
            "Preserve actual verification evidence and the Boolean coverage check in a verification usage.",
        ),
    ],
    51: [
        ("C1.2", r"calculation def", "calc def", "Use calculation definition grammar."),
        (
            "C1.2",
            r"return range \* tan\(angle / 2\);",
            "return radius : LengthValue = range * tan(angle / 2);",
            "Preserve the cone radius return expression with a named return parameter.",
        ),
        (
            "C1.2",
            r"(-?\d+(?:\.\d+)?) (mm|deg)\b",
            r"\1 [\2]",
            "Preserve numeric length and angle literals using quantity brackets.",
        ),
        (
            "C2.3",
            r"\bAngleValue\b",
            "AngularMeasureValue",
            "Use the actual angular quantity value type.",
        ),
        ("C2.3", r"\bRealValue\b", "Real", "Use the actual scalar Real type."),
        ("C2.3", r"\bStringValue\b", "String", "Use the actual scalar String type."),
        ("C2.3", r"\[deg\]", "[SI::degree]", "Use the actual SI degree unit."),
        (
            "C2.1",
            r"package QuadcopterAssembly \{",
            "package QuadcopterAssembly {\nprivate import TrigFunctions::tan;",
            "Resolve the actual trigonometric function.",
        ),
        (
            "C1.2",
            r"transition (\w+) : (\w+) -> (\w+);",
            r"transition \1 first \2 then \3;",
            "Use actual state transition notation.",
        ),
        (
            "C1.2",
            r"id \"([^\"]+)\";",
            r"doc /* \1 */",
            "Preserve textual requirement identifiers.",
        ),
        (
            "C1.2",
            r"text \"([^\"]+)\";",
            r"doc /* \1 */",
            "Preserve requirement prose in documentation.",
        ),
        (
            "C1.2",
            r"first action mountBody : MountBodyAction;",
            "first start; then action mountBody : MountBodyAction;",
            "Introduce the first assembly action after a valid initial succession.",
        ),
    ],
}
for _number, _operations in MORE5.items():
    FOLLOWUP.setdefault(_number, []).extend(_operations)
TRANSFORMS.setdefault(51, []).append(("C1.2", "normalize_boolean_bodies"))

MORE6 = {
    6: [
        (
            "C2.2",
            r"require constraint steelVariant \{\s*rod.bolt.steelBolt.length == requiredBoltLength and\s*rod.bolt.steelBolt.mass == 2.5 \[SI::kg\] and\s*rod.bolt.steelBolt.material == MaterialKind::steel\s*\}",
            "require constraint steelVariant { (rod.bolt istype SteelBolt) implies (rod.bolt.length == requiredBoltLength and rod.bolt.mass == 2.5 [SI::kg] and rod.bolt.material == MaterialKind::steel) }",
            "Variant memberships are alternatives, not nested feature paths; guard the same steel constraints by the selected bolt's type.",
        ),
        (
            "C2.2",
            r"require constraint aluminumVariant \{\s*rod.bolt.aluminumBolt.length == requiredBoltLength and\s*rod.bolt.aluminumBolt.mass == 2.0 \[SI::kg\] and\s*rod.bolt.aluminumBolt.material == MaterialKind::aluminum\s*\}",
            "require constraint aluminumVariant { (rod.bolt istype AluminumBolt) implies (rod.bolt.length == requiredBoltLength and rod.bolt.mass == 2.0 [SI::kg] and rod.bolt.material == MaterialKind::aluminum) }",
            "Retain the corresponding aluminum variant constraints without dereferencing a variant membership.",
        ),
    ],
    19: [
        (
            "C3.1",
            r"ref verification (\w+Evidence) = selectionCardinalityVerification;",
            r"ref action \1 = selectionCardinalityVerification;",
            "The existing verification behavior is an action, so preserve an action evidence reference.",
        )
    ],
    34: [
        (
            "C4.1",
            r"flow def ContinuousFlow;",
            "flow def ContinuousFlow { end source; end target; }",
            "Give the reusable flow definition its required two ends.",
        ),
        (
            "C3.2",
            r"(attribute (?:force|velocity|accel) : [^;=]+) =",
            r"\1 default =",
            "Constructed state/output records may supply their declared defaults.",
        ),
        (
            "C2.2",
            r"'input'.force / mass",
            "'input'.force / Cart::mass",
            "Resolve the cart-owned mass from the nested calculation.",
        ),
        (
            "C2.2",
            r"force = pusherForce",
            "force = Pusher::pusherForce",
            "Resolve the pusher-owned force from the nested calculation.",
        ),
    ],
    35: [
        (
            "C4.3",
            r"verification testXTotalCoverageEvidence \{([\s\S]*?)assert constraint : BooleanCoverageConstraint \{ in b = DecisionTest::booleanBranch; \} \}",
            r"verification testXTotalCoverageEvidence {\1assert constraint : TotalCoverageConstraint { in x = DecisionTest::x; } }",
            "Keep the numerical coverage constraint in its own verification case.",
        )
    ],
    37: [
        (
            "C2.2",
            r"\b(planObjective|analysisPlan).v\b",
            r"\1.'subject'",
            "Use the aligned subject member on the remaining plan paths.",
        ),
        (
            "C2.2",
            r"= v;",
            "= 'subject';",
            "Keep remaining subject bindings on the aligned feature.",
        ),
        (
            "C2.2",
            r"satisfy planObjective by v;",
            "satisfy planObjective by 'subject';",
            "Use the actual plan subject as satisfaction target.",
        ),
    ],
    47: [
        (
            "C3.3",
            r"action def AdiabaticProcess :> ThermodynamicProcess \{",
            "action def AdiabaticProcess :> ThermodynamicProcess {\nin item :>> gasIn : IdealGasParcel;\nout item :>> gasOut : IdealGasParcel;",
            "Preserve inherited input/output parameter positions before adding the scalar heat-transfer input.",
        ),
        (
            "C3.3",
            r"action def ReversibleAdiabaticProcess :> AdiabaticProcess \{",
            "action def ReversibleAdiabaticProcess :> AdiabaticProcess {\nin item :>> gasIn : IdealGasParcel;\nout item :>> gasOut : IdealGasParcel;\nin attribute :>> heatTransfer : Real;",
            "Preserve all inherited parameter positions before introducing compression parameters.",
        ),
    ],
    81: [
        (
            "C2.2",
            r"allocate activeWorkflow to hostProcessor;",
            "allocate self.activeWorkflow to self.hostProcessor;",
            "Use explicit feature paths at the allocation boundary.",
        )
    ],
    88: [
        (
            "C4.1",
            r"interface crossCloudServiceProvision : ServiceInterface;",
            "interface crossCloudServiceProvision : ServiceInterface connect clouds.systems.servicePorts to clouds.systems.servicePorts;",
            "Bind the two ends to the existing cross-cloud service collections.",
        ),
        (
            "C2.2",
            r"port requiredTemperatureService : ~DetailedServicePort \{",
            "port requiredTemperatureService : ~DetailedServicePort { port jsonInterface : ~ProtocolInterfaceDescriptionPort subsets protocolInterfaceDescriptions;",
            "Declare the consumer's JSON subport used by the explicit encoded-request/response paths.",
        ),
    ],
    90: [
        (
            "C3.3",
            r"constraint c3 : MassConstraint3 \{[\s\S]*?\n\s*\}\s*\n    }",
            "constraint c3 : MassConstraint3 { in totalMass = m; in partMasses = (eng.m, trans.m); }\n    }",
            "Bind inherited inputs rather than introducing another constraint result expression.",
        )
    ],
}
for _number, _operations in MORE6.items():
    FOLLOWUP.setdefault(_number, []).extend(_operations)


def relocate_postfix_metadata(source):
    """Retain postfix tags and their property values as explicit owned annotations."""

    def block(match):
        values = re.sub(r":>>\s*", "", match[3])
        return match[1] + " { metadata : " + match[2] + " {" + values + "}\n"

    source, blocks = re.subn(
        r"(?m)^([ \t]*(?:part|port|action)\b[^\n{};#]+)\s+#(\w+)\s*\{((?:\s*:>>\s*\w+\s*=\s*[^;{}]+;)*)",
        block,
        source,
    )
    source, leaves = re.subn(
        r"(?m)^([ \t]*)([^\n{};#]+)\s+#(\w+)\s*;", r"\1#\3 \2;", source
    )
    return source, blocks + leaves


MORE7 = {
    91: [
        (
            "C2.1",
            r"package ArrowheadProfile \{",
            "package ArrowheadProfile {\nprivate import SysML::*;",
            "Resolve actual metamodel metadata definitions used as tag parents.",
        ),
        (
            "C1.2",
            r"# SemanticMetadata \{",
            "metadata : SemanticMetadata {",
            "Use an owned metadata annotation on the enclosing element.",
        ),
        (
            "C1.2",
            r'(:>> keywords = )((?:"[^"\n]+",\s*)+"[^"\n]+");',
            r"\1(\2);",
            "Preserve all keyword strings as a sequence value expression.",
        ),
    ],
    112: [
        (
            "C1.2",
            r"item flow request : ConversionRequest from source to target;",
            "flow request of UnitDefinitionItem from source.unitDefinition to target.unitDefinition;",
            "The existing provider ports convey unit definitions; retain that interface's actual conveyed type and path.",
        ),
        (
            "C4.1",
            r"port (source|target) : ([~\w]+);",
            r"end \1 : \2;",
            "Declare actual interface ends rather than nested free ports.",
        ),
        (
            "C1.2",
            r"first resolve then applyPrefix then compute;",
            "first resolve then applyPrefix; first applyPrefix then compute;",
            "Keep both ordered action edges as separate successions.",
        ),
        (
            "C1.2",
            r"transition (\w+)\s+first (\w+)\s+then (\w+)\s+trigger (\w+)\s+guard \{ true \}\s+effect (\w+);",
            r"transition \1 first \2 accept : \4 if true do \5 then \3;",
            "Retain each source, signal, guard, effect and target using actual transition grammar.",
        ),
        (
            "C1.2",
            r"constraint def ExactlyOneBaseUnitPerBaseQuantity \{\s*subject system : UnitSystem;\s*system.baseQuantities->forAll\(q \|\s*system.baseUnits->select\(b \| b.quantity == q\)->size\(\) == 1\s*\)\s*\}",
            "constraint def ExactlyOneBaseUnitPerBaseQuantity { in system : UnitSystem; system.baseQuantities->forAll { in q : BaseQuantity; size(system.baseUnits->select { in b : BaseUnitDesignation; b.quantity == q }) == 1 } }",
            "Preserve the nested uniqueness quantifier using inline expression function bodies.",
        ),
        (
            "C3.1",
            r"subject request : ConversionRequest;\s*request.sourceUnit.dimension",
            "in request : ConversionRequest; request.sourceUnit.dimension",
            "Constraint inputs are parameters, not requirement subject declarations.",
        ),
        (
            "C2.1",
            r"package ([\w]+) \{",
            r"package \1 {\nprivate import ControlFunctions::forAll;\nprivate import ControlFunctions::select;\nprivate import SequenceFunctions::size;",
            "Resolve only the actual quantified-predicate functions used by the model.",
        ),
        (
            "C1.2",
            r"result = value \* factor;",
            "return : Real = value * factor;",
            "Preserve the conversion result in an actual return parameter.",
        ),
        (
            "C1.2",
            r"verify UnitConversionRequirement by conversionTest;",
            "requirement conversionRequirement : UnitConversionRequirement; verification conversionVerification { subject test = conversionTest; objective { verify conversionRequirement; } }",
            "Create the actual requirement usage and verification objective needed for the requested trace.",
        ),
    ],
}
for _number, _operations in MORE7.items():
    FOLLOWUP.setdefault(_number, []).extend(_operations)
TRANSFORMS.setdefault(91, []).append(("C1.2", "relocate_postfix_metadata"))

MORE8 = {
    34: [
        (
            "C2.2",
            r"action def cartBehavior \{",
            "action def cartBehavior { in mass : Mass;",
            "Make the cart mass an explicit nested-behavior input.",
        ),
        (
            "C2.2",
            r"action cartBehavior : cartBehavior;",
            "action cartBehavior : cartBehavior { in mass = Cart::mass; }",
            "Bind the input from its actual cart instance context.",
        ),
        (
            "C2.2",
            r" / Cart::mass",
            " / cartBehavior::mass",
            "Use the behavior parameter in its nested calculation.",
        ),
        (
            "C2.2",
            r"action def pusherBehavior \{",
            "action def pusherBehavior { in appliedForce : Force;",
            "Make pusher force an explicit behavior input.",
        ),
        (
            "C2.2",
            r"action pusherBehavior : pusherBehavior;",
            "action pusherBehavior : pusherBehavior { in appliedForce = Pusher::pusherForce; }",
            "Bind the input from the pusher instance context.",
        ),
        (
            "C2.2",
            r"force = Pusher::pusherForce",
            "force = pusherBehavior::appliedForce",
            "Use the nested behavior's explicit force parameter.",
        ),
    ],
    51: [
        (
            "C1.2",
            r"verify cameraRequirement by cameraFovVerification;",
            "verification cameraEvidence { subject camera = quadcopter.cameraDevice; objective { verify cameraRequirement; } ref part procedure = cameraFovVerification; }",
            "Retain the same requirement and procedure as actual verification evidence.",
        ),
        (
            "C3.1",
            r"part (source|sink) : ([~\w]+);",
            r"end \1 : \2;",
            "Interface ends must be port-typed end features rather than parts.",
        ),
        (
            "C4.1",
            r"connection def MountConnection \{",
            "interface def MountConnection :> MountInterface {",
            "Reuse the two mount-interface ends in the conveyed-load connection definition.",
        ),
        (
            "C3.1",
            r"flow load : MountingLoad from",
            "flow load of MountingLoad from",
            "Use the load as conveyed payload type.",
        ),
        (
            "C4.2",
            r"from source to sink;",
            "from source.load to sink.load;",
            "Use the actual load features at interface ends.",
        ),
        (
            "C4.1",
            r"connection (\w+) : MountConnection \{\s*connect ([\w.]+) to ([\w.]+);\s*flow load of MountingLoad from [\w.]+ to [\w.]+;\s*\}",
            r"interface \1 : MountConnection connect \2 to \3;",
            "Bind the same mounting endpoints at the interface boundary; the exact load flow is inherited.",
        ),
        (
            "C4.1",
            r"interface bodyToStrut([1-4])Interface : MountInterface;",
            r"interface bodyToStrut\1Interface : MountInterface connect body.mount\1 to strut\1.bodyMount;",
            "Connect the declared body-to-strut interface ends.",
        ),
        (
            "C4.1",
            r"interface strutToProp([1-4])Interface : MountInterface;",
            r"interface strutToProp\1Interface : MountInterface connect strut\1.propMount to prop\1.mount;",
            "Connect the declared strut-to-propeller interface ends.",
        ),
        (
            "C4.1",
            r"interface bodyToCameraInterface : MountInterface;",
            "interface bodyToCameraInterface : MountInterface connect body.cameraMount to cameraDevice.mount;",
            "Connect the camera's mounting interface ends.",
        ),
    ],
    81: [
        (
            "C2.2",
            r"allocate self.activeWorkflow to self.hostProcessor;",
            "allocate TerminationSystem::activeWorkflow to TerminationSystem::hostProcessor;",
            "Resolve both allocation endpoint features from the containing definition rather than allocation self.",
        )
    ],
    91: [
        (
            "C1.2",
            r'(?m)^(\s*):>> httpMethod = ("[^"\n]+");',
            r"\1metadata : ServiceMethodAction { httpMethod = \2; }",
            "Keep method-property values on their actual metadata usages after intervening documentation.",
        ),
        (
            "C3.1",
            r"attribute payload : JsonItem;",
            "ref item payload : JsonItem;",
            "A JSON item payload is referential item data, not a scalar attribute.",
        ),
        (
            "C3.2",
            r"attribute nestingLevel : Integer = 1;",
            "attribute nestingLevel : Integer default = 1;",
            "Permit the explicitly stated nesting-level override.",
        ),
        (
            "C2.2",
            r"do send call via pHTTP",
            "do send pHTTP.call via pHTTP",
            "Use the actual HTTP call payload feature.",
        ),
        (
            "C2.2",
            r"do send publish via pMQTT",
            "do send pMQTT.publish via pMQTT",
            "Use the actual MQTT publish payload feature.",
        ),
        (
            "C2.2",
            r"do send subscribe via pMQTT",
            "do send pMQTT.subscribe via pMQTT",
            "Use the actual MQTT subscribe payload feature.",
        ),
        (
            "C2.2",
            r"do send itemReturn via pBrokerService",
            "do send pBrokerService.itemReturn via pBrokerService",
            "Use the broker's actual return payload feature.",
        ),
    ],
    112: [
        (
            "C3.1",
            r"attribute systems : UnitSystem",
            "ref part systems : UnitSystem",
            "Unit systems are part-defined objects, not scalar attributes.",
        ),
        (
            "C3.1",
            r"attribute libraries : CustomUnitLibrary",
            "ref part libraries : CustomUnitLibrary",
            "Unit libraries are referenced part-defined objects.",
        ),
        (
            "C4.3",
            r"satisfy UnitConversionRequirement by",
            "satisfy conversionRequirement by",
            "Satisfy the actual requirement usage rather than its definition.",
        ),
        (
            "C4.1",
            r"interface unitConversionInterface : UnitConversionInterface;",
            "interface unitConversionInterface : UnitConversionInterface connect unitRegistry.unitProvider to conversionService.unitConsumer;",
            "Bind the named interface's existing provider/consumer endpoints.",
        ),
    ],
}
for _number, _operations in MORE8.items():
    FOLLOWUP.setdefault(_number, []).extend(_operations)

FOLLOWUP[81].extend(
    [
        (
            "C2.2",
            r"allocation workflowAllocation allocate TerminationSystem::activeWorkflow to TerminationSystem::hostProcessor;",
            "",
            "Relocate the allocation to the common concrete-instance context.",
        ),
        (
            "C2.2",
            r"part terminationSystem : TerminationSystem\[1\];",
            "part terminationSystem : TerminationSystem[1];\nallocation workflowAllocation allocate terminationSystem.activeWorkflow to terminationSystem.hostProcessor;",
            "Retain the exact action-to-processor allocation using accessible nested instance feature paths.",
        ),
    ]
)
FOLLOWUP[75] = [
    (
        "C2.3",
        r"Time::InstantValue\b",
        "Time::TimeInstantValue",
        "Resolve actual instant value types in the observed truncated prefix; no missing continuation is generated.",
    ),
    (
        "C3.2",
        r"(attribute (?:logic|severity|detected|failureMode|therapyInterrupted|patientHarm|clinicianNotified)\s*:[^;=]+) =",
        r"\1 default =",
        "Permit the stated refinements of inherited defaults in the available prefix.",
    ),
]
FOLLOWUP[94] = [
    (
        "C1.2",
        r"port def #(\w+) (\w+)",
        r"#\1 port def \2",
        "Place the original metadata prefix before the entire port declaration in the observed prefix.",
    ),
    (
        "C1.2",
        r"\b(in|out) item entry :",
        r"\1 item 'entry' :",
        "Quote the reserved entry keyword used for payloads.",
    ),
    (
        "C1.2",
        r"first authorizationDecision then (\w+) if ([^;]+);",
        r"first authorizationDecision if \2 then \1;",
        "Keep both authorization guards before their target actions.",
    ),
    (
        "C3.3",
        r"item serviceMetadata : ServiceMetadata;",
        "ref item serviceMetadata : ServiceMetadata;",
        "Port-owned non-port usages must be referential even in the observed truncated prefix.",
    ),
]
FOLLOWUP[75].extend(
    [
        (
            "C3.1",
            r"flow (\w+) : (ElectricalEnergy|TherapyDelivery|FaultPropagation|BatteryStatus) from",
            r"flow \1 of \2 from",
            "Use item definitions as conveyed payload types in the available prefix.",
        ),
        (
            "C3.1",
            r"in item signal : (BatteryDepletedSignal|BatteryNotChargeableSignal|BatteryRechargedSignal)",
            r"in attribute signal : \1",
            "The observed battery signals are structured attribute definitions, not item definitions.",
        ),
        (
            "C3.3",
            r"end causeA :>> cause\[1\];\s*end causeB :>> cause\[1\];",
            "end causeA :>> cause[1];\nend effect :>> effect[1];\nend causeB : FailureEvent[1];",
            "Retain the inherited effect parameter position before adding the second independent cause end.",
        ),
    ]
)
FOLLOWUP[75].append(
    (
        "C3.3",
        r"end causeA :>> cause\[1\];\s*end effect :>> effect\[1\];\s*end causeB : FailureEvent\[1\];",
        "end cause :>> cause[2];\nend effect :>> effect[1];\nref occurrence causeA : FailureEvent[1] subsets cause;\nref occurrence causeB : FailureEvent[1] subsets cause;",
        "Preserve the binary cause-collection/effect contract while naming the two distinct cause references; no missing continuation is supplied.",
    )
)
