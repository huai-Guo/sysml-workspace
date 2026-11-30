"""Agent-authored first-rater decisions, deliberately separate from triage rules.

This is an auditable Coder 1 pass, not an independent human rating or a complete
causal proof. `all_root_causes` contains the currently supported set; unresolved
residuals and incomplete interventions are explicitly flagged for adjudication.
"""

from __future__ import annotations

import json
from collections import Counter

from rq1_common import INTERIM, OUT, dump_json, dump_jsonl, load_jsonl

# Every line is a case-level decision following source/diagnostic inspection.
# Secondary labels are not assigned from all downstream diagnostic messages.
EXPLICIT = """
001 C1.2 Flow payload placed after endpoint with `of`; moving payload before `from` eliminates all 24 errors.
002 C1.2,C3.1 Missing `first` in successions; after parse repair two flow usages remain incorrectly typed by item definitions.
003 C1.2 Bare imports and semicolon-separated constraint expressions; parse recovery still blocks downstream attribution.
004 C2.3 Time import is present but `Duration` is not the expected quantity name; replacement by ISQ::DurationValue compiles.
005 C1.2,C2.2 `connects` and succession block syntax are invalid; repairing both exposes inaccessible performed-action paths.
006 C1.2 Bare imports, enum member and indexed connection tuple syntax; remaining errors are not assumed independent.
007 C1.2 Bind statements occur in constraint expression bodies and analysis-case spelling drifts; many later links are cascades.
008 C1.2,C3.1 SysML v1 profile/stereotype syntax; package/metadata substitutions expose invalid metaclass feature references.
009 C1.2,C4.1 Bare imports explain scope cascade; one under-specified connection remains after import syntax repair.
010 C1.2 Bare imports, OCL-style arrows and function declaration syntax block trade-study interpretation.
011 C1.1 Empty extraction with recorded token-budget exhaustion; no inferred semantic defects.
012 C2.1,C3.1 ScalarValues supplementation removes 10 of 12 errors; adding `new` to attribute constructors removes the other two.
013 C1.2,C2.1 Metadata shorthand/terminators parse incorrectly; ScalarValues separately removes unresolved scalar cascades.
014 C1.2 Private visibility on user-package imports compiles; SI injection is unnecessary after syntax repair, so C2.1 excluded.
015 C1.2 End name `derived` is interpreted as a modifier; renaming it compiles without changing connectivity.
016 C4.3 Analysis usages are invoked with `perform` and subjects/directions conflict; unresolved analysisCase links are downstream.
017 C1.2 Indexed expressions in tuple connector syntax block parsing; association-end diagnostics need subsequent adjudication.
018 C2.3 FunctionalRequirement/PerformanceRequirement are referenced despite not being defined by the imported libraries.
019 C1.2 Bare imports, v1 association keyword and transition grammar; unresolved scalar messages mostly disappear after import syntax repair.
020 C1.2 `stakeholder def` is unsupported; repair exposes further viewpoint grammar rather than proving semantic categories.
021 C1.2 Allocation uses `connect` and call-like tuples instead of supported allocation syntax.
022 C1.2 Replacing v1 `signal def` with `item def` compiles the stopwatch model.
023 C1.2 `stakeholder def` and concern subject declaration grammar block the model.
024 C1.2 Default decision branch uses `else` in a succession and decision chaining is malformed.
025 C1.2 Metadata slot uses `attribute :>>`; replacing with slot redefinition syntax compiles.
026 C1.2 `subject :>>` is placed inside a perform-action usage rather than the supported case parameter context.
027 C3.3,C4.1 End refinement introduces extra/multiply typed ends; connector arity remains after attempted multiplicity edits.
028 C1.1 Empty extraction with recorded token-budget exhaustion.
029 C1.2 Nested constraints have semicolon-terminated expressions in calculation-like bodies.
030 C1.2,C2.3,C3.2 `function def` to `calc def` removes syntax errors; ISQ::Length is unresolved and inherited bound geometry values conflict.
031 C1.2 Bare imports and extra semicolon after a definition; fixing them exposes additional invalid lifecycle constructs.
032 C1.2 Bare imports, expression terminators, and malformed typed redefinition `:>> =`.
033 C1.2,C3.2,C4.2 Named-end mapping uses `to` inside a tuple; repairing connector syntax exposes flow-end paths and binding-value conflicts.
034 C1.2 Invented unit/data/connector/calculation keywords and `:result` syntax; ISQ injection is not independent evidence of a missing library.
035 C1.2 Bare imports and an imperative if/else decision block, rather than valid succession/decision grammar.
036 C1.2 Bare imports and metadata/constraint terminators obstruct requirement parsing.
037 C1.2 Package-level verify-by syntax is rejected; remaining subject and flow diagnostics are not yet independently repaired.
038 C1.2 `alias Car = Vehicle` requires `for`; one-token substitution resolves all four errors.
039 C1.2,C3.1,C4.2 Bare SI import hides quantity resolution; after syntax repair a flow is typed by payload and endpoints lack feature paths.
040 C1.2 `subdomain`, arrow flows, compound port-interface keyword, alias equals and trailing const syntax are unsupported.
041 C2.2 Nested action performance resolves an inaccessible feature; simple perform/action spelling change does not resolve scope.
042 C1.2 Bare imports, reserved message name, port direction placement and succession syntax block connection model.
043 C1.2 Bare imports and reserved derived-end notation; downstream missing connector type is unresolved under parser recovery.
044 C1.2 Making two nested imports private eliminates all 23 errors; no independent port-typing defect remains.
045 C1.2,C2.2,C3.3 Successions omit `first`; after correction accessibility and referential-port ownership constraints remain.
046 C3.1,C4.2 Payload types are placed after `:` as if FlowDefinitions and endpoint port features are omitted; payload/path repair is replayed.
047 C1.2,C3.3,C4.2 Missing succession `first` and `item flow` grammar; recovered model retains direction conflicts and invalid flow endpoints.
048 C1.2 Alias target incorrectly contains an inline part definition; separate definition plus alias compiles.
049 C1.2,C2.3,C3.2,C3.3,C4.2 Bare scalar import masks other defects; recovered model uses interface C as a PortDef and invented isConst/isDerived features.
050 C1.2 `connector c2 from` is replaced by `connection c2 connect`, eliminating all errors.
051 C1.2 Bare imports, calculation keyword, bare numeric units and constraint-expression punctuation prevent reliable downstream typing attribution.
052 C1.1 Empty extraction with recorded token-budget exhaustion.
053 C1.2,C2.1 External language representations use `of`/typed OCL and triple strings; scalar import independently removes four errors.
054 C1.2 Recursive import `::*::*` must be `::**`; isolated syntax correction compiles.
055 C1.2 Invalid enum member, flow-connection compound keyword, malformed unit character and chained connector `to`.
056 C1.2 Bare imports plus definition typed by `:` instead of specialization `:>`; both syntax corrections compile.
057 C1.2,C2.1 Bind-to and decision keyword plus unquoted timestamp grammar; scalar probe removes two downstream errors.
058 C1.2 Unquoted date-time literal and invalid send/new chaining; quoting the literal exposes additional defects, not a complete repair.
059 C1.2 Constraint and external representation grammar corrected with explicit constraint and `language`; entire model compiles.
060 C1.1 Empty extraction with recorded token-budget exhaustion.
061 C1.2 Bare import and `binding ... from ... to` syntax; remaining flow-end defects await causal repair.
062 C1.1 Empty extraction with recorded token-budget exhaustion.
063 C1.2 Requirement constructs inside invalid metadata context; ISQ matches are insufficient to establish independent library omission.
064 C1.2 V1 `association def` and reversed `connect name : Type` syntax.
065 C1.2 Indexed connector expressions require supported endpoint/count notation; later association-end complaints may cascade.
066 C1.2 Comments are enclosed in braces even though grammar expects a regular comment token directly.
067 C1.2 Alias equals-to-for correction resolves all four errors, replicating the Batch 1 boundary.
068 C1.2,C3.1 Named arguments use `=>`; attribute construction also omits `new`.
069 C2.2 Root::a attempts to import a privately imported member through the wrong namespace; Root::P2::a targets the owning package.
070 C1.2 A native constraint expression is followed by a textual representation in an incompatible expression body.
071 C1.2,C2.3 OCL-style `->size()` and a semicolon-terminated constraint body; `size` is unresolved with no SequenceFunctions import.
072 C1.1 Empty extraction with recorded token-budget exhaustion.
073 C2.2,C4.2 Adoptive-parent age is not resolvable through the declared reference; action data flows also omit required endpoint qualification.
074 C1.2 Constraint expression is written as a type and `representation` is used instead of the supported `rep language` form.
075 C1.1,C2.3,C3.2,C3.3,C3.1 Truncated medical model contains independent Time::InstantValue references, bound-default conflicts and invalid causal end refinements/flow typing.
076 C1.2 Lexer reports an unterminated regular comment; exact comment boundary is unverified, so no synthetic closer is treated as a valid repair.
077 C1.1 Empty extraction with recorded token-budget exhaustion.
078 C1.2 Native expression and subsequent rep inside an incompatible constraint expression body; same boundary as ann_070.
079 C3.4 Individual action a has no individual type; giving it IA2 verifies the cardinality boundary.
080 C2.2 A nested timeslice binds presidentOfUS from an inaccessible outer context; explicit ownership path needed.
081 C1.2 `first terminate` and subsequent termination successions are not accepted in the generated ordering context.
082 C1.2 Part definition uses usage typing `:` instead of specialization `:>`.
083 C1.2 Replacing two `association def` declarations with `connection def` compiles.
084 C1.2 Bare imports plus `input` instead of `in` parameter declarations.
085 C1.2 Comment/documentation order, single-quoted text and locale assignment grammar drift.
086 C1.2 Bare imports, v1 signal definitions and accept declaration syntax block state-machine parsing.
087 C1.2 Bare imports, invented `unit def` and `frame` declarations; missing geometric names cannot be separately inferred yet.
088 C1.2 OCL `<>`, hash annotations and port/interface syntax errors block the Arrowhead model.
089 C1.2 Imperative snapshot assignments, expression semicolons and exhibit-timeslice grammar drift.
090 C1.2 Bare imports plus semicolon/malformed equality constraint bodies.
091 C1.2 V1 profile/stereotype and hash metadata notation cause extensive parser recovery noise.
092 C1.1 Empty extraction with recorded token-budget exhaustion.
093 C1.2 Flow payload is appended after endpoint `:`; relocating it to `flow of Payload` is a replayed syntax intervention.
094 C1.1,C1.2 Output is budget-truncated with unmatched braces and independent hash annotations in port declarations.
095 C1.1,C1.2,C3.2 Output stops after prefix definitions; independent `<>` syntax and inherited binding-value conflicts are visible before the cut.
096 C1.2 Subject redefinition appears inside perform-action usage with invalid grammar.
097 C3.1 Individual timeslice is typed by usage ind, not a definition; type-cardinality complaints may be cascading.
098 C1.2 Repeated `success ... then` is not succession syntax for the stopwatch state machine.
099 C1.2 Metadata shorthand before interface usage is rejected; explicit metadata usage is the scoped probe.
100 C4.3 Satisfy relations use Device and router definitions where valid feature targets are required.
101 C1.2 Bare SysML import, free id/text statements, string objective and bind-to syntax obstruct use-case model.
102 C1.2 Call-like calc parameter/return signature instead of supported calculation usage body.
103 C1.2 Connector endpoint tuples combine grouped causes/effects with `to` and equals role mapping incorrectly.
104 C1.2 Bare imports and subject inside performance usage; scope and one-subject messages need downstream repair.
105 C1.2 Invented `verdict def`/`verificationCase def` and case objective structure.
106 C1.2 Invented slice/reference/refines notation; downstream individual typing is not independently established.
107 C3.2,C3.3,C4.2,C4.3 Inherited bound nominal torque is overridden; parameter direction, flow endpoints and require-by-reference names also violate contracts.
108 C1.2,C2.1 Enumeration members and subrequirement syntax drift; adding ScalarValues independently removes four scalar errors.
109 C1.2 V1 function/input declarations and use of `:` in function specialization.
110 C1.2 Bare imports plus unsupported derive statement cause requirement scope loss.
111 C1.2 Bare imports and interface-from/aliases syntax, rather than interface connect and proper reference binding.
112 C1.2 Bare imports, item-flow and trigger/guard state-machine syntax obstruct measurement model.
113 C1.2 Constraint keyword applied directly to an expression, OCL size arrows and invalid assume usage.
114 C1.2 `performed by` inside an action body has unsupported grammar; action membership links cascade.
115 C1.2 Bare scalar import is the only independent root; adding private compiles and eliminates all 13 diagnostics.
116 C1.2 Bare imports and bind statements inside constraint parameter bodies.
117 C2.3,C4.3 SI::deg and OCL size/forAll names do not resolve; remaining bolt/index names are downstream of invalid quantified expression.
118 C1.1 Empty extraction with recorded token-budget exhaustion.
119 C1.2,C4.1 Bare import masks six unresolved connector-end constraints that remain after syntax correction.
120 C2.2 Interface end names are incorrectly prefixed as namespaces to actual endpoints; use actual feature paths.
"""

SILENT = """
121 S1.5 Extensive publish/subscribe realization is present; low relation F1 alone does not establish which required mapping is omitted.
122 S1.4 The supposed one-to-one connection inherits general zero-or-many ends without explicit one-to-one end restrictions; its comment promises a constraint absent from the declaration.
123 S1.5 Ownership assertions and both configurations are present; large generated expansion lowers precision without proving missing requirements.
124 S1.4 Configurations instantiate fresh component members instead of binding the same enterprise-owned constituent instances.
125 S1.5 Both state-space behaviors, derivative/output calculations and pusher-to-cart flow are represented; metric gap may reflect decomposition.
126 S1.5 Configurations and time-order constraints are present; snapshot/wheel identity equivalence needs domain adjudication.
127 S1.5 Source review confirms configuration references are explicitly bound to the enterprise-owned instances; low relation F1 is not evidence of an ownership omission.
128 S1.3 Required use-case Goal objective is replaced by documentation and satisfy links; full include/subject semantics require review.
129 S1.5 Workflow and processor termination ordering is explicit; relation metric mismatch is not evidence of behavioral omission.
130 S1.5 Required connection multiplicities and electrical attributes are present under renamed features.
131 S1.5 Termination action and ordered pair of termination steps are present; additional demonstration instance is not an explicit requirement.
132 S1.1 Joint two-cause semantics is replaced by separate binary links; source comment describes this weakening explicitly.
133 S1.4 CSG operands are represented using shape-name strings instead of explicit operand references; geometric equivalence is weakened.
134 S1.5 Named, nested and external comments are present; locale documentation versus comment kind explains a possible AST gap.
135 S1.5 Three directional slot interfaces and payloads are present; renamed activation fields alone do not establish missing behavior.
136 S1.5 Low topology score is a screening result; required behavior needs further source-level semantic adjudication.
137 S1.5 All requested annotation structures are visible; metric gap is not classified as confirmed omission.
138 S1.5 Ports, conjugation and five payload flows are present; endpoint names and ownership differ from the reference.
139 S1.5 Room classes, directional ports and flow declarations are present; multi-payload path equivalence still needs adjudication.
140 S1.5 Component performances and command/light data succession are present; shared identity of performed actions needs adjudication.
141 S1.5 Both explicit termination operations and ordering are present; no omission inferred from relation score alone.
142 S1.5 Foundational vehicle ports and torque interface are represented; definition expansion and low relation alignment need review.
143 S1.5 Requested comment structures are visible in the source; compiler extraction/comment interpretation needs verification.
144 S1.1 Drive/mount interfaces are declared without equivalent explicit payload flow paths; unconnected-port metric is 1.0.
145 S1.5 Cause/effect connections are present; equivalence of grouped multi-causation roles and metadata requires adjudication.
146 S1.5 Generated torque interfaces, flows and progressive configurations are present; low alignment is not alone an omission.
147 S1.5 Required network attributes and multiplicities are present despite relation F1 below threshold.
148 S1.5 Four coupled constraint equations are present; sequence indexing/bindings need equation-level adjudication.
149 S1.5 Port-based network redesign is much larger than the attribute-based reference; required observable semantics may still be represented.
150 S1.5 Flashlight performances and both interface flows are present; required single shared illumination sequence needs adjudication.
"""


CODE_ROWS = [
    (
        "S0.1",
        2,
        "Screen adjudication",
        "Written obligations covered despite topology screen",
        "A compiled low-topology case covers the stated source-level obligations; no missing requirement was found in Coder 1 review.",
        "Clause-by-clause source anchors support all written obligations and local Pilot reproduces compilation success.",
        "This does not prove formal behavioral equivalence; unresolved coverage uses S1.5 and a concrete gap uses S1.1-S1.4.",
        "Compilation succeeds; exact source anchors cover required constructs despite low entity/relationship scores.",
        "Renamed helper actions retain both ordered termination steps and their processor reference.",
        "Metric calibration and source-level requirement coverage review",
    ),
    (
        "C1.1",
        1,
        "Output completeness",
        "Empty or budget-truncated output",
        "No extracted source, or a recorded budget cut leaving an incomplete model.",
        "Empty extraction; explicit round-level truncation with an unfinished continuation.",
        "Do not infer budget exhaustion from brace imbalance alone; use C1.2 for ordinary punctuation.",
        "Empty extracted SysML source; EOF after a recorded length finish.",
        "An empty response after the reasoning budget is consumed.",
        "Generation budget control and continuation recovery",
    ),
    (
        "C1.2",
        1,
        "Concrete syntax",
        "SysML concrete syntax and keyword drift",
        "An unsupported token, declaration form, ordering or punctuation prevents the intended parse.",
        "Bare import without visibility; alias equals; v1 association/signal/profile; malformed expression body.",
        "Missing valid library import is C2.1; a parsed but semantically invalid relation is C3/C4.",
        "mismatched input; no viable alternative; lexical regular-comment error.",
        "alias Car = Vehicle; is repaired to alias Car for Vehicle;.",
        "Grammar-constrained local syntax repair",
    ),
    (
        "C2.1",
        1,
        "Name resolution",
        "Missing standard-library import",
        "A needed exported library symbol becomes available after a targeted valid import.",
        "Known symbol, absent effective import, counterfactual reduces matching unresolved diagnostics.",
        "Malformed existing import is C1.2; guessed symbols absent from library are C2.3; local paths are C2.2.",
        "Couldn't resolve Type Real/String/Integer followed by typing cascades.",
        "Add private import ScalarValues::*; for an unqualified Real attribute.",
        "Symbol-indexed import retrieval with counterfactual validation",
    ),
    (
        "C2.2",
        1,
        "Name resolution",
        "Scope, visibility and feature-path violation",
        "An existing model member is referenced through an inaccessible or incorrect namespace/ownership path.",
        "Private re-export, nested ownership path, namespace `::` applied to an actual feature endpoint.",
        "Nonexistent symbols C2.3; downstream linking noise under syntax recovery is not sufficient.",
        "Must be an accessible feature; unresolved known nested Feature/Membership.",
        "A privately imported member is addressed through its owning package.",
        "Owner-aware symbol resolution and path repair",
    ),
    (
        "C2.3",
        1,
        "Name resolution",
        "Absent or misnamed symbol / library dialect drift",
        "A reference names a symbol unavailable under the intended valid imports or uses an unsupported library dialect.",
        "Duration versus DurationValue; nonexistent library base names; OCL function names in a SysML expression.",
        "Existing symbol merely missing an import C2.1; existing member at wrong scope C2.2.",
        "Couldn't resolve Type Duration or Classifier FunctionalRequirement despite imports.",
        "Use ISQ::DurationValue instead of an unavailable Duration type.",
        "Pinned-library symbol lookup and explicit unknown-symbol abstention",
    ),
    (
        "C3.1",
        1,
        "Typing",
        "Metaclass or definition/usage mismatch",
        "A parsed declaration or invocation uses a target of an incompatible metaclass.",
        "Flow typed by ItemDef; Usage typed by Usage; data constructor used without `new`.",
        "Typing cascades removed by C1/C2 intervention are excluded; individual type cardinality is C3.4.",
        "must be typed by definitions; Must invoke a behavior.",
        "An item payload belongs after `of` on a flow, not as its FlowDefinition type.",
        "Metaclass-aware typing and constructor validation",
    ),
    (
        "C3.2",
        1,
        "Typing",
        "Binding value versus overridable default",
        "An inherited fixed binding value is overridden where a default or explicit redesign is needed.",
        "Pilot reports a binding-value override on a source-confirmed inherited assignment.",
        "Direction/constant/member constraints use C3.3; unresolved expression names alone are insufficient.",
        "Cannot override a binding feature value.",
        "An inherited bound value requires `default =` before a legal specialization override.",
        "Default/binding semantics and minimal inherited-value repair",
    ),
    (
        "C3.3",
        1,
        "Typing",
        "Specialization, redefinition or member invariant",
        "A parsed specialization/subsetting/redefinition violates target, direction, constancy or ownership constraints.",
        "Incompatible parameter direction; port-owned nonreferential usage; incompatible end refinement.",
        "Fixed bound-value override C3.2; pure connector arity without refinement C4.1.",
        "Redefining feature must have compatible direction; referential/constant constraints.",
        "Retain an inherited parameter's in/out direction in its redefinition.",
        "Feature-diff constraints and inheritance-aware local edits",
    ),
    (
        "C3.4",
        1,
        "Typing",
        "Individual-definition cardinality",
        "An individual usage lacks exactly one suitable individual definition type.",
        "Untyped individual action with Pilot's individual-type diagnostic.",
        "A Usage used as a type is C3.1 unless a separate individual-cardinality violation remains.",
        "An individual must be typed by one individual definition.",
        "Give a nested individual action its declared individual action definition type.",
        "Individual/temporal type-cardinality checks",
    ),
    (
        "C4.1",
        1,
        "Structural contracts",
        "Connector/interface ends and arity",
        "A parsed connector or interface has missing, extra or incompatible endpoint structure.",
        "Under-specified connection ends; binary connector with extra ends; independent conjugation conflict.",
        "Wrong endpoint feature path C4.2/C2.2; parser-produced empty connector noise is excluded.",
        "Must have at least two related elements; Cannot have more than two ends.",
        "A binary connector must resolve exactly its intended two endpoints.",
        "Port compatibility and endpoint-arity validator",
    ),
    (
        "C4.2",
        1,
        "Structural contracts",
        "Flow endpoint feature path",
        "A parsed flow does not resolve the conveyed source/target features.",
        "A port is used where its conveyed feature must be specified; malformed flow-end path after syntax repair.",
        "Payload metaclass mismatch C3.1 is independently coded only if it survives the relevant intervention.",
        "Cannot identify flow end (use dot notation).",
        "Route hull.command to module.command rather than only hull to module.",
        "Payload-aware flow path completion",
    ),
    (
        "C4.3",
        1,
        "Behavior and requirements",
        "Behavioral/case/requirement contract",
        "Parsed behavior, analysis, verification or satisfy invocation violates its semantic contract.",
        "perform of analysis; multiple subjects; satisfy-by definition; invalid quantified behavior/expression contract.",
        "Unsupported grammar C1.2; a referenced symbol absent under valid imports C2.3.",
        "Only one subject; Must reference an action; Must be a valid feature.",
        "Instantiate a feature before using it as a satisfy-by target.",
        "Behavior/case contract validation and context-aware target repair",
    ),
    (
        "S1.1",
        2,
        "Semantic omission",
        "Missing or weakened interface/flow relation",
        "Compilation succeeds but a requirement-level interface, conveyed-flow or joint-causation relation is absent/weakened.",
        "Source comparison identifies an omitted payload path or replaces joint causation with independent links.",
        "Low relation F1 alone uses S1.5; simple renaming is not an omission.",
        "Compilation pass; missing requirement-level structural relation.",
        "A required torque-transfer interface has ends but no conveyed torque flow.",
        "Requirement-to-graph relation preservation checks",
    ),
    (
        "S1.2",
        2,
        "Semantic omission",
        "Missing behavioral sequence/state transition",
        "A required ordering or transition is absent from a compiled model.",
        "Requirement explicitly demands an ordering/transition and source has no equivalent representation.",
        "Different decomposition with retained sequence uses S1.5 until adjudicated.",
        "Compilation pass with source-confirmed absent ordering.",
        "Two required steps exist with no succession between them.",
        "Behavior coverage and transition preservation",
    ),
    (
        "S1.3",
        2,
        "Semantic omission",
        "Missing constraint/requirement trace",
        "A required formal objective, constraint or trace link is replaced by text or omitted.",
        "An explicit required Goal objective is documented without the corresponding formal objective relation.",
        "Pure metric mismatch S1.5; omitted structure/identity uses S1.4.",
        "Compilation pass; trace/objective gap visible in source.",
        "A use-case objective appears only in documentation.",
        "Formal requirement/trace coverage checks",
    ),
    (
        "S1.4",
        2,
        "Semantic omission",
        "Missing structural identity or partial representation",
        "Required object identity or explicit structural operands are absent or replaced by a partial representation.",
        "Fresh components replace shared enterprise instances; CSG operands represented only by name strings.",
        "No omission inferred from lower entity count alone; valid alternative representation needs adjudication.",
        "Compilation pass; source-level identity/reference gap.",
        "Configuration members are freshly instantiated instead of bound to enterprise-owned constituents.",
        "Identity-preserving structural coverage checks",
    ),
    (
        "S1.5",
        2,
        "Screen adjudication",
        "Topology gap without confirmed omission",
        "A low entity/relationship metric screens a compiled model, but a concrete missing requirement has not been established.",
        "Required constructs are visible or semantic equivalence needs review; metric/refactoring disagreement possible.",
        "Use confirmed S1.1-S1.4 only when the missing requirement is identified; this is not an error prevalence label.",
        "Entity-R < .60 or Rel-F1 < .40 with no confirmed source-level omission.",
        "A fully ordered termination model scores poorly because it uses different decomposition.",
        "Metric calibration and human semantic-equivalence adjudication",
    ),
    (
        "S2",
        2,
        "Repair degradation",
        "Delete-to-pass screening signal",
        "Saved GCR metric flags fail-to-pass with fewer compiler entities; semantic deletion remains subject to source audit.",
        "Saved delete_to_pass flag, accompanied by before/after counts and lexical disappearance candidates.",
        "Do not equate partial-AST count reduction or renaming with proven requirement deletion.",
        "Round 1 invalid, final valid, final entity count smaller.",
        "A failing 100-entity partial model becomes a valid 80-entity model: inspect actual removed declarations.",
        "Graph/requirement preservation guards during repair",
    ),
    (
        "S3",
        2,
        "Repair degradation",
        "Cross-block regression screening signal",
        "A matched named block with no recorded errors acquires errors in a later rewrite.",
        "Adjacent-round diagnostic-scope comparison reproduces zero-to-positive block errors.",
        "Newly visible errors after parser recovery are not automatically proven introduced semantic damage.",
        "Saved regression flag with exact adjacent block diagnostic counts.",
        "A previously diagnostic-free block gains errors after full-file rewrite.",
        "Scoped edit boundaries and regression acceptance checks",
    ),
]


def make_codebook(version, codes, notes):
    fields = (
        "code",
        "axis",
        "parent_category",
        "name",
        "definition",
        "inclusion_criteria",
        "exclusion_criteria",
        "typical_pilot_signals",
        "positive_example",
        "phase3_target_mechanism",
    )
    return {
        "version": version,
        "coder": "Codex agent, Coder 1 only",
        "status": "frozen Coder 1 source adjudication; independent human review pending; exhaustive causal claims withheld",
        "primary_priority": [
            "C1.1",
            "C1.2",
            "C2.1",
            "C2.2",
            "C2.3",
            "C3.1",
            "C3.2",
            "C3.3",
            "C3.4",
            "C4.1",
            "C4.2",
            "C4.3",
            "S0.1",
            "S1.1",
            "S1.2",
            "S1.3",
            "S1.4",
            "S1.5",
            "S2",
            "S3",
        ],
        "methodology": notes,
        "codes": [dict(zip(fields, r)) for r in CODE_ROWS if r[0] in codes],
    }


def parse_decisions(text):
    result = {}
    for line in text.strip().splitlines():
        number, labels, note = line.split(" ", 2)
        result[f"ann_{number}"] = (labels.split(","), note)
    return result


def main():
    rows = load_jsonl(INTERIM / "all_samples.jsonl")
    decisions = parse_decisions(EXPLICIT)
    decisions.update(parse_decisions(SILENT))
    # Explicit human-readable Coder 1 adjudications, not a union of edit labels.
    # Several edit labels describe unsuccessful/introduced intermediate defects;
    # those must not be promoted to independent roots of the original output.
    updated = {
        3: "C1.2,C2.1,C3.2,C3.3",
        6: "C1.2,C2.2,C2.3,C3.2,C3.3",
        7: "C1.2,C3.2",
        10: "C1.2,C2.1,C3.2,C4.3",
        13: "C1.2,C2.1,C3.1,C4.3",
        16: "C1.2,C3.3,C4.3",
        17: "C1.2,C2.2,C3.3",
        19: "C1.2,C3.2,C4.2",
        20: "C1.2,C2.2,C3.1",
        21: "C1.2,C4.1",
        26: "C1.2,C3.1",
        30: "C1.2,C2.3,C3.1,C3.2,C4.3",
        31: "C1.2,C2.2,C3.1,C4.1,C4.2",
        32: "C1.2,C3.3",
        34: "C1.2,C2.2,C3.1,C3.2",
        35: "C1.2",
        36: "C1.2,C4.3",
        37: "C1.2,C3.2,C4.2,C4.3",
        40: "C1.2,C3.3,C4.2",
        42: "C1.2,C4.1,C4.2",
        43: "C1.2,C2.3",
        47: "C1.2,C3.3,C4.2",
        49: "C1.2,C2.2,C2.3,C3.1,C3.2,C3.3,C4.2,C4.3",
        51: "C1.2,C2.1,C2.3,C3.1,C4.1,C4.2",
        55: "C1.2,C2.3,C3.3",
        57: "C1.2,C2.1,C2.2,C4.3",
        58: "C1.2,C4.3",
        61: "C1.2,C4.2",
        63: "C1.2,C2.3,C3.1",
        65: "C1.2,C2.2,C3.1,C3.3,C4.3",
        71: "C1.2,C2.1",
        73: "C2.2,C4.1,C4.2",
        76: "C1.2,C2.3,C3.1",
        81: "C1.2,C2.2,C2.3,C3.2",
        87: "C1.2,C2.2,C2.3,C3.1",
        88: "C1.2,C2.2,C3.3,C4.1,C4.2",
        89: "C1.2,C3.1",
        90: "C1.2,C2.2,C3.3",
        91: "C1.2,C2.1,C2.2,C3.1,C3.2",
        94: "C1.1,C1.2,C3.3",
        95: "C1.1,C1.2,C2.2,C3.2",
        104: "C1.2,C4.3",
        105: "C1.2,C3.1,C4.3",
        106: "C1.2,C2.1,C2.2,C3.4",
        111: "C1.2,C4.1",
        112: "C1.2,C2.1,C3.1,C4.1,C4.3",
        113: "C1.2,C2.1",
        114: "C1.2,C3.1,C4.2",
        116: "C1.2,C2.2,C3.2",
        117: "C2.1,C2.3,C4.3",
    }
    for number, codes in updated.items():
        aid = f"ann_{number:03d}"
        decisions[aid] = (
            codes.split(","),
            "Continued Coder 1 review supersedes the first-pass candidate set. Exact case-specific interventions and diagnostic changes are retained in CODER1_REPAIR_EVIDENCE.json; intermediate edit codes are not automatically treated as original roots.",
        )
    semantic = {
        r["annotation_id"]: r
        for r in json.loads(
            (OUT / "SILENT_SEMANTIC_ADJUDICATIONS.json").read_text(encoding="utf-8")
        )
    }
    for aid, review in semantic.items():
        decisions[aid] = (list(review["codes"]), review["finding"])
    repairs = {
        r["annotation_id"]: r
        for r in json.loads(
            (OUT / "CODER1_REPAIR_EVIDENCE.json").read_text(encoding="utf-8")
        )
    }
    audits = {
        r["annotation_id"]: r
        for r in json.loads((OUT / "GCR_SOURCE_AUDIT.json").read_text(encoding="utf-8"))
    }
    priority = make_codebook("FINAL", [r[0] for r in CODE_ROWS], [])["primary_priority"]
    order = {c: i for i, c in enumerate(priority)}
    annotations = []
    for row in rows:
        aid = row["annotation_id"]
        if aid in decisions:
            labels, note = decisions[aid]
        else:
            labels = []
            note = "GCR screen audited against adjacent source revisions; semantic degradation is not presumed from counts alone."
        if "gcr_degradation" in row["pool_memberships"]:
            if row["stability"]["delete_to_pass"]:
                labels.append("S2")
            if row["stability"]["cross_block_regression"]:
                labels.append("S3")
            audit = audits[aid]
            note += f" Source audit: {audit['replayed_regression_events']} matched-block regression events; saved entity delta {row['stability']['entity_delta']}."
        labels = sorted(set(labels), key=lambda c: order[c])
        t = row["triage"][0] if row["triage"] else None
        repair = repairs.get(aid)
        compiler_pass = bool(repair and repair["final_valid"])
        truncated = bool(row["rounds"][0].get("llm", {}).get("truncated"))
        fully_compiled = compiler_pass and not truncated
        actual_steps = bool(repair and repair["steps"])
        review = semantic.get(aid)
        if repair:
            note += (
                " Full scoped counterfactual compiles."
                if fully_compiled
                else " Only the observed truncated prefix was probed; no missing continuation or full-output repair is claimed."
                if truncated
                else " Residual independent-root set is not exhaustively verified."
                if actual_steps
                else " No successful case-level counterfactual repair is claimed."
            )
        ann = {
            k: row[k]
            for k in (
                "annotation_id",
                "pool",
                "pool_memberships",
                "batch",
                "sample_id",
                "model",
                "baseline",
                "subset",
                "difficulty",
            )
        }
        ann.update(
            primary_root_cause=labels[0],
            all_root_causes=labels,
            raw_error_count=t["raw_error_count"] if t else 0,
            post_import_error_count=t["post_import_error_count"] if t else 0,
            distinct_cluster_count=t["distinct_cluster_count"] if t else 0,
            minimal_fix_verified=fully_compiled,
            counterfactual_replayed=actual_steps,
            # A passing expanded counterfactual does not prove a unique minimal
            # cause set, semantic preservation or absence of masked causes.
            root_set_exhaustively_verified=False,
            compilation_counterfactual_verified=compiler_pass,
            original_output_truncated=truncated,
            repair_minimality_proven=False,
            semantic_adjudication_status=review["status"] if review else None,
            evidence_status="complete_local_repair"
            if fully_compiled
            else "observed_empty_output"
            if repair and not row["rounds"][0]["source"]
            else "observed_truncated_output_prefix_only"
            if truncated
            else "candidate_root_set_pending_adjudication"
            if row["pool"] == "explicit_failure"
            else review["status"]
            if review
            else "source_screen_coder1_review_pending_semantic_adjudication",
            evidence_note=note,
            source_sha256=t["source_sha256"] if t else None,
        )
        annotations.append(ann)
    notes = [
        "Sensitizing C/S skeleton came from the handoff; discovered boundaries are not de novo grounded theory.",
        "V1/V2 are retrospective batch-restricted snapshots, not prospectively sealed independent experiments; later diagnostics were visible before freezing.",
        "Code-count plateau is descriptive coverage only. No claim of theoretical saturation is made with unresolved roots.",
        "All-root sets are conservative first-rater decisions; incomplete causal verification is explicit per annotation.",
        "S1.5 prevents conflating a topology metric screen with established requirement omission.",
        "S2/S3 retain saved screening definitions; source disappearance/regression does not alone prove semantic harm.",
        "S1.2 remains a prespecified unused category if no confirmed omission is found.",
        "S0.1 records source-covered screen negatives. Thirty low-topology cases have clause-level Coder 1 reviews; no independent rating or formal equivalence is implied.",
        "A passing scoped compiler counterfactual does not establish uniqueness/minimality of the all-root set. Exhaustive causal verification remains unclaimed even when compilation succeeds.",
        "The legacy minimal_fix_verified field denotes a successful scoped compiler intervention on a nontruncated source; global edit minimality is not proven (repair_minimality_proven=false). Truncated prefix passes are reported separately.",
    ]
    v1codes = {c for a in annotations[:60] for c in a["all_root_causes"]}
    v2codes = {c for a in annotations[:90] for c in a["all_root_causes"]}
    for name, codes in (("v1", v1codes), ("v2", v2codes), ("FINAL", set(priority))):
        book = make_codebook(name, codes, notes)
        dump_json(OUT / f"CODEBOOK_{name}.json", book)
    book = make_codebook("FINAL", set(priority), notes)
    md = [
        "# RQ1 Coder 1 codebook",
        "",
        "Frozen Coder 1 source adjudication. Independent human ratings are pending; exhaustive causal claims are withheld.",
        "",
    ]
    md += [f"- {n}" for n in notes]
    for c in book["codes"]:
        md += ["", f"## {c['code']} — {c['name']}", ""]
        md += [f"**{k}**: {v}" for k, v in c.items() if k not in ("code", "name")]
    (OUT / "CODEBOOK_FINAL.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    dump_jsonl(OUT / "CODER1_ANNOTATIONS.jsonl", annotations)
    print(Counter(a["primary_root_cause"] for a in annotations))
    print("Complete local repairs", sum(a["minimal_fix_verified"] for a in annotations))


if __name__ == "__main__":
    main()
