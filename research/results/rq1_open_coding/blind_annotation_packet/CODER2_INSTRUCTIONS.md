# Coder 2 independent annotation instructions

Use only the three files in this packet. Do not view the parent directory or Coder 1 outputs.
This is an independent human rating; no second LLM should fill it. Preserve all 30 IDs.
Read the requirement, exact reference, all generated rounds and neutral compiler probes.
Write one primary code and a semicolon-separated all-code set with primary first.
Order competing roots by C1.1 > C1.2 > C2.1 > C2.2 > C2.3 > C3.1 > C3.2 > C3.3 > C3.4 > C4.1 > C4.2 > C4.3.
For semantic/repair cases, use S0.1 when all written obligations are covered; otherwise S1.1-S1.5, then S2 and S3. Multiple axes may co-occur.
Do not label unresolved downstream errors as independent roots without source/counterfactual evidence.
Low topology F1 alone does not prove omission: use S1.5 when a concrete missing requirement is unconfirmed.
S2/S3 are metric/source-screen labels. Explain whether genuine semantic degradation is established.
Use notes for uncertainty. Local Pilot 0.63.1 may be used for minimal counterfactuals; do not call external LLM APIs.
Save a completed copy as CODER2_FILLED.csv. Never overwrite IDs or de-anonymize model/baseline.
The coordinator joins ratings with a private key outside this packet and computes agreement; no answers are imputed.
This packet is 24 compilation cases plus 6 semantic/repair cases: 20% of the 150 sampled cases, excluding the extra GCR census.

## Frozen codebook (no Coder 1 case assignments)

### S0.1 — Written obligations covered despite topology screen

Definition: A compiled low-topology case covers the stated source-level obligations; no missing requirement was found in Coder 1 review.
Include: Clause-by-clause source anchors support all written obligations and local Pilot reproduces compilation success.
Exclude: This does not prove formal behavioral equivalence; unresolved coverage uses S1.5 and a concrete gap uses S1.1-S1.4.
Signals: Compilation succeeds; exact source anchors cover required constructs despite low entity/relationship scores.
Generic example: Renamed helper actions retain both ordered termination steps and their processor reference.

### C1.1 — Empty or budget-truncated output

Definition: No extracted source, or a recorded budget cut leaving an incomplete model.
Include: Empty extraction; explicit round-level truncation with an unfinished continuation.
Exclude: Do not infer budget exhaustion from brace imbalance alone; use C1.2 for ordinary punctuation.
Signals: Empty extracted SysML source; EOF after a recorded length finish.
Generic example: An empty response after the reasoning budget is consumed.

### C1.2 — SysML concrete syntax and keyword drift

Definition: An unsupported token, declaration form, ordering or punctuation prevents the intended parse.
Include: Bare import without visibility; alias equals; v1 association/signal/profile; malformed expression body.
Exclude: Missing valid library import is C2.1; a parsed but semantically invalid relation is C3/C4.
Signals: mismatched input; no viable alternative; lexical regular-comment error.
Generic example: alias Car = Vehicle; is repaired to alias Car for Vehicle;.

### C2.1 — Missing standard-library import

Definition: A needed exported library symbol becomes available after a targeted valid import.
Include: Known symbol, absent effective import, counterfactual reduces matching unresolved diagnostics.
Exclude: Malformed existing import is C1.2; guessed symbols absent from library are C2.3; local paths are C2.2.
Signals: Couldn't resolve Type Real/String/Integer followed by typing cascades.
Generic example: Add private import ScalarValues::*; for an unqualified Real attribute.

### C2.2 — Scope, visibility and feature-path violation

Definition: An existing model member is referenced through an inaccessible or incorrect namespace/ownership path.
Include: Private re-export, nested ownership path, namespace `::` applied to an actual feature endpoint.
Exclude: Nonexistent symbols C2.3; downstream linking noise under syntax recovery is not sufficient.
Signals: Must be an accessible feature; unresolved known nested Feature/Membership.
Generic example: A privately imported member is addressed through its owning package.

### C2.3 — Absent or misnamed symbol / library dialect drift

Definition: A reference names a symbol unavailable under the intended valid imports or uses an unsupported library dialect.
Include: Duration versus DurationValue; nonexistent library base names; OCL function names in a SysML expression.
Exclude: Existing symbol merely missing an import C2.1; existing member at wrong scope C2.2.
Signals: Couldn't resolve Type Duration or Classifier FunctionalRequirement despite imports.
Generic example: Use ISQ::DurationValue instead of an unavailable Duration type.

### C3.1 — Metaclass or definition/usage mismatch

Definition: A parsed declaration or invocation uses a target of an incompatible metaclass.
Include: Flow typed by ItemDef; Usage typed by Usage; data constructor used without `new`.
Exclude: Typing cascades removed by C1/C2 intervention are excluded; individual type cardinality is C3.4.
Signals: must be typed by definitions; Must invoke a behavior.
Generic example: An item payload belongs after `of` on a flow, not as its FlowDefinition type.

### C3.2 — Binding value versus overridable default

Definition: An inherited fixed binding value is overridden where a default or explicit redesign is needed.
Include: Pilot reports a binding-value override on a source-confirmed inherited assignment.
Exclude: Direction/constant/member constraints use C3.3; unresolved expression names alone are insufficient.
Signals: Cannot override a binding feature value.
Generic example: An inherited bound value requires `default =` before a legal specialization override.

### C3.3 — Specialization, redefinition or member invariant

Definition: A parsed specialization/subsetting/redefinition violates target, direction, constancy or ownership constraints.
Include: Incompatible parameter direction; port-owned nonreferential usage; incompatible end refinement.
Exclude: Fixed bound-value override C3.2; pure connector arity without refinement C4.1.
Signals: Redefining feature must have compatible direction; referential/constant constraints.
Generic example: Retain an inherited parameter's in/out direction in its redefinition.

### C3.4 — Individual-definition cardinality

Definition: An individual usage lacks exactly one suitable individual definition type.
Include: Untyped individual action with Pilot's individual-type diagnostic.
Exclude: A Usage used as a type is C3.1 unless a separate individual-cardinality violation remains.
Signals: An individual must be typed by one individual definition.
Generic example: Give a nested individual action its declared individual action definition type.

### C4.1 — Connector/interface ends and arity

Definition: A parsed connector or interface has missing, extra or incompatible endpoint structure.
Include: Under-specified connection ends; binary connector with extra ends; independent conjugation conflict.
Exclude: Wrong endpoint feature path C4.2/C2.2; parser-produced empty connector noise is excluded.
Signals: Must have at least two related elements; Cannot have more than two ends.
Generic example: A binary connector must resolve exactly its intended two endpoints.

### C4.2 — Flow endpoint feature path

Definition: A parsed flow does not resolve the conveyed source/target features.
Include: A port is used where its conveyed feature must be specified; malformed flow-end path after syntax repair.
Exclude: Payload metaclass mismatch C3.1 is independently coded only if it survives the relevant intervention.
Signals: Cannot identify flow end (use dot notation).
Generic example: Route hull.command to module.command rather than only hull to module.

### C4.3 — Behavioral/case/requirement contract

Definition: Parsed behavior, analysis, verification or satisfy invocation violates its semantic contract.
Include: perform of analysis; multiple subjects; satisfy-by definition; invalid quantified behavior/expression contract.
Exclude: Unsupported grammar C1.2; a referenced symbol absent under valid imports C2.3.
Signals: Only one subject; Must reference an action; Must be a valid feature.
Generic example: Instantiate a feature before using it as a satisfy-by target.

### S1.1 — Missing or weakened interface/flow relation

Definition: Compilation succeeds but a requirement-level interface, conveyed-flow or joint-causation relation is absent/weakened.
Include: Source comparison identifies an omitted payload path or replaces joint causation with independent links.
Exclude: Low relation F1 alone uses S1.5; simple renaming is not an omission.
Signals: Compilation pass; missing requirement-level structural relation.
Generic example: A required torque-transfer interface has ends but no conveyed torque flow.

### S1.2 — Missing behavioral sequence/state transition

Definition: A required ordering or transition is absent from a compiled model.
Include: Requirement explicitly demands an ordering/transition and source has no equivalent representation.
Exclude: Different decomposition with retained sequence uses S1.5 until adjudicated.
Signals: Compilation pass with source-confirmed absent ordering.
Generic example: Two required steps exist with no succession between them.

### S1.3 — Missing constraint/requirement trace

Definition: A required formal objective, constraint or trace link is replaced by text or omitted.
Include: An explicit required Goal objective is documented without the corresponding formal objective relation.
Exclude: Pure metric mismatch S1.5; omitted structure/identity uses S1.4.
Signals: Compilation pass; trace/objective gap visible in source.
Generic example: A use-case objective appears only in documentation.

### S1.4 — Missing structural identity or partial representation

Definition: Required object identity or explicit structural operands are absent or replaced by a partial representation.
Include: Fresh components replace shared enterprise instances; CSG operands represented only by name strings.
Exclude: No omission inferred from lower entity count alone; valid alternative representation needs adjudication.
Signals: Compilation pass; source-level identity/reference gap.
Generic example: Configuration members are freshly instantiated instead of bound to enterprise-owned constituents.

### S1.5 — Topology gap without confirmed omission

Definition: A low entity/relationship metric screens a compiled model, but a concrete missing requirement has not been established.
Include: Required constructs are visible or semantic equivalence needs review; metric/refactoring disagreement possible.
Exclude: Use confirmed S1.1-S1.4 only when the missing requirement is identified; this is not an error prevalence label.
Signals: Entity-R < .60 or Rel-F1 < .40 with no confirmed source-level omission.
Generic example: A fully ordered termination model scores poorly because it uses different decomposition.

### S2 — Delete-to-pass screening signal

Definition: Saved GCR metric flags fail-to-pass with fewer compiler entities; semantic deletion remains subject to source audit.
Include: Saved delete_to_pass flag, accompanied by before/after counts and lexical disappearance candidates.
Exclude: Do not equate partial-AST count reduction or renaming with proven requirement deletion.
Signals: Round 1 invalid, final valid, final entity count smaller.
Generic example: A failing 100-entity partial model becomes a valid 80-entity model: inspect actual removed declarations.

### S3 — Cross-block regression screening signal

Definition: A matched named block with no recorded errors acquires errors in a later rewrite.
Include: Adjacent-round diagnostic-scope comparison reproduces zero-to-positive block errors.
Exclude: Newly visible errors after parser recovery are not automatically proven introduced semantic damage.
Signals: Saved regression flag with exact adjacent block diagnostic counts.
Generic example: A previously diagnostic-free block gains errors after full-file rewrite.
