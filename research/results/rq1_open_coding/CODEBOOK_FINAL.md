# RQ1 Coder 1 codebook

Frozen Coder 1 source adjudication. Independent human ratings are pending; exhaustive causal claims are withheld.

- Sensitizing C/S skeleton came from the handoff; discovered boundaries are not de novo grounded theory.
- V1/V2 are retrospective batch-restricted snapshots, not prospectively sealed independent experiments; later diagnostics were visible before freezing.
- Code-count plateau is descriptive coverage only. No claim of theoretical saturation is made with unresolved roots.
- All-root sets are conservative first-rater decisions; incomplete causal verification is explicit per annotation.
- S1.5 prevents conflating a topology metric screen with established requirement omission.
- S2/S3 retain saved screening definitions; source disappearance/regression does not alone prove semantic harm.
- S1.2 remains a prespecified unused category if no confirmed omission is found.
- S0.1 records source-covered screen negatives. Thirty low-topology cases have clause-level Coder 1 reviews; no independent rating or formal equivalence is implied.
- A passing scoped compiler counterfactual does not establish uniqueness/minimality of the all-root set. Exhaustive causal verification remains unclaimed even when compilation succeeds.
- The legacy minimal_fix_verified field denotes a successful scoped compiler intervention on a nontruncated source; global edit minimality is not proven (repair_minimality_proven=false). Truncated prefix passes are reported separately.

## S0.1 — Written obligations covered despite topology screen

**axis**: 2
**parent_category**: Screen adjudication
**definition**: A compiled low-topology case covers the stated source-level obligations; no missing requirement was found in Coder 1 review.
**inclusion_criteria**: Clause-by-clause source anchors support all written obligations and local Pilot reproduces compilation success.
**exclusion_criteria**: This does not prove formal behavioral equivalence; unresolved coverage uses S1.5 and a concrete gap uses S1.1-S1.4.
**typical_pilot_signals**: Compilation succeeds; exact source anchors cover required constructs despite low entity/relationship scores.
**positive_example**: Renamed helper actions retain both ordered termination steps and their processor reference.
**phase3_target_mechanism**: Metric calibration and source-level requirement coverage review

## C1.1 — Empty or budget-truncated output

**axis**: 1
**parent_category**: Output completeness
**definition**: No extracted source, or a recorded budget cut leaving an incomplete model.
**inclusion_criteria**: Empty extraction; explicit round-level truncation with an unfinished continuation.
**exclusion_criteria**: Do not infer budget exhaustion from brace imbalance alone; use C1.2 for ordinary punctuation.
**typical_pilot_signals**: Empty extracted SysML source; EOF after a recorded length finish.
**positive_example**: An empty response after the reasoning budget is consumed.
**phase3_target_mechanism**: Generation budget control and continuation recovery

## C1.2 — SysML concrete syntax and keyword drift

**axis**: 1
**parent_category**: Concrete syntax
**definition**: An unsupported token, declaration form, ordering or punctuation prevents the intended parse.
**inclusion_criteria**: Bare import without visibility; alias equals; v1 association/signal/profile; malformed expression body.
**exclusion_criteria**: Missing valid library import is C2.1; a parsed but semantically invalid relation is C3/C4.
**typical_pilot_signals**: mismatched input; no viable alternative; lexical regular-comment error.
**positive_example**: alias Car = Vehicle; is repaired to alias Car for Vehicle;.
**phase3_target_mechanism**: Grammar-constrained local syntax repair

## C2.1 — Missing standard-library import

**axis**: 1
**parent_category**: Name resolution
**definition**: A needed exported library symbol becomes available after a targeted valid import.
**inclusion_criteria**: Known symbol, absent effective import, counterfactual reduces matching unresolved diagnostics.
**exclusion_criteria**: Malformed existing import is C1.2; guessed symbols absent from library are C2.3; local paths are C2.2.
**typical_pilot_signals**: Couldn't resolve Type Real/String/Integer followed by typing cascades.
**positive_example**: Add private import ScalarValues::*; for an unqualified Real attribute.
**phase3_target_mechanism**: Symbol-indexed import retrieval with counterfactual validation

## C2.2 — Scope, visibility and feature-path violation

**axis**: 1
**parent_category**: Name resolution
**definition**: An existing model member is referenced through an inaccessible or incorrect namespace/ownership path.
**inclusion_criteria**: Private re-export, nested ownership path, namespace `::` applied to an actual feature endpoint.
**exclusion_criteria**: Nonexistent symbols C2.3; downstream linking noise under syntax recovery is not sufficient.
**typical_pilot_signals**: Must be an accessible feature; unresolved known nested Feature/Membership.
**positive_example**: A privately imported member is addressed through its owning package.
**phase3_target_mechanism**: Owner-aware symbol resolution and path repair

## C2.3 — Absent or misnamed symbol / library dialect drift

**axis**: 1
**parent_category**: Name resolution
**definition**: A reference names a symbol unavailable under the intended valid imports or uses an unsupported library dialect.
**inclusion_criteria**: Duration versus DurationValue; nonexistent library base names; OCL function names in a SysML expression.
**exclusion_criteria**: Existing symbol merely missing an import C2.1; existing member at wrong scope C2.2.
**typical_pilot_signals**: Couldn't resolve Type Duration or Classifier FunctionalRequirement despite imports.
**positive_example**: Use ISQ::DurationValue instead of an unavailable Duration type.
**phase3_target_mechanism**: Pinned-library symbol lookup and explicit unknown-symbol abstention

## C3.1 — Metaclass or definition/usage mismatch

**axis**: 1
**parent_category**: Typing
**definition**: A parsed declaration or invocation uses a target of an incompatible metaclass.
**inclusion_criteria**: Flow typed by ItemDef; Usage typed by Usage; data constructor used without `new`.
**exclusion_criteria**: Typing cascades removed by C1/C2 intervention are excluded; individual type cardinality is C3.4.
**typical_pilot_signals**: must be typed by definitions; Must invoke a behavior.
**positive_example**: An item payload belongs after `of` on a flow, not as its FlowDefinition type.
**phase3_target_mechanism**: Metaclass-aware typing and constructor validation

## C3.2 — Binding value versus overridable default

**axis**: 1
**parent_category**: Typing
**definition**: An inherited fixed binding value is overridden where a default or explicit redesign is needed.
**inclusion_criteria**: Pilot reports a binding-value override on a source-confirmed inherited assignment.
**exclusion_criteria**: Direction/constant/member constraints use C3.3; unresolved expression names alone are insufficient.
**typical_pilot_signals**: Cannot override a binding feature value.
**positive_example**: An inherited bound value requires `default =` before a legal specialization override.
**phase3_target_mechanism**: Default/binding semantics and minimal inherited-value repair

## C3.3 — Specialization, redefinition or member invariant

**axis**: 1
**parent_category**: Typing
**definition**: A parsed specialization/subsetting/redefinition violates target, direction, constancy or ownership constraints.
**inclusion_criteria**: Incompatible parameter direction; port-owned nonreferential usage; incompatible end refinement.
**exclusion_criteria**: Fixed bound-value override C3.2; pure connector arity without refinement C4.1.
**typical_pilot_signals**: Redefining feature must have compatible direction; referential/constant constraints.
**positive_example**: Retain an inherited parameter's in/out direction in its redefinition.
**phase3_target_mechanism**: Feature-diff constraints and inheritance-aware local edits

## C3.4 — Individual-definition cardinality

**axis**: 1
**parent_category**: Typing
**definition**: An individual usage lacks exactly one suitable individual definition type.
**inclusion_criteria**: Untyped individual action with Pilot's individual-type diagnostic.
**exclusion_criteria**: A Usage used as a type is C3.1 unless a separate individual-cardinality violation remains.
**typical_pilot_signals**: An individual must be typed by one individual definition.
**positive_example**: Give a nested individual action its declared individual action definition type.
**phase3_target_mechanism**: Individual/temporal type-cardinality checks

## C4.1 — Connector/interface ends and arity

**axis**: 1
**parent_category**: Structural contracts
**definition**: A parsed connector or interface has missing, extra or incompatible endpoint structure.
**inclusion_criteria**: Under-specified connection ends; binary connector with extra ends; independent conjugation conflict.
**exclusion_criteria**: Wrong endpoint feature path C4.2/C2.2; parser-produced empty connector noise is excluded.
**typical_pilot_signals**: Must have at least two related elements; Cannot have more than two ends.
**positive_example**: A binary connector must resolve exactly its intended two endpoints.
**phase3_target_mechanism**: Port compatibility and endpoint-arity validator

## C4.2 — Flow endpoint feature path

**axis**: 1
**parent_category**: Structural contracts
**definition**: A parsed flow does not resolve the conveyed source/target features.
**inclusion_criteria**: A port is used where its conveyed feature must be specified; malformed flow-end path after syntax repair.
**exclusion_criteria**: Payload metaclass mismatch C3.1 is independently coded only if it survives the relevant intervention.
**typical_pilot_signals**: Cannot identify flow end (use dot notation).
**positive_example**: Route hull.command to module.command rather than only hull to module.
**phase3_target_mechanism**: Payload-aware flow path completion

## C4.3 — Behavioral/case/requirement contract

**axis**: 1
**parent_category**: Behavior and requirements
**definition**: Parsed behavior, analysis, verification or satisfy invocation violates its semantic contract.
**inclusion_criteria**: perform of analysis; multiple subjects; satisfy-by definition; invalid quantified behavior/expression contract.
**exclusion_criteria**: Unsupported grammar C1.2; a referenced symbol absent under valid imports C2.3.
**typical_pilot_signals**: Only one subject; Must reference an action; Must be a valid feature.
**positive_example**: Instantiate a feature before using it as a satisfy-by target.
**phase3_target_mechanism**: Behavior/case contract validation and context-aware target repair

## S1.1 — Missing or weakened interface/flow relation

**axis**: 2
**parent_category**: Semantic omission
**definition**: Compilation succeeds but a requirement-level interface, conveyed-flow or joint-causation relation is absent/weakened.
**inclusion_criteria**: Source comparison identifies an omitted payload path or replaces joint causation with independent links.
**exclusion_criteria**: Low relation F1 alone uses S1.5; simple renaming is not an omission.
**typical_pilot_signals**: Compilation pass; missing requirement-level structural relation.
**positive_example**: A required torque-transfer interface has ends but no conveyed torque flow.
**phase3_target_mechanism**: Requirement-to-graph relation preservation checks

## S1.2 — Missing behavioral sequence/state transition

**axis**: 2
**parent_category**: Semantic omission
**definition**: A required ordering or transition is absent from a compiled model.
**inclusion_criteria**: Requirement explicitly demands an ordering/transition and source has no equivalent representation.
**exclusion_criteria**: Different decomposition with retained sequence uses S1.5 until adjudicated.
**typical_pilot_signals**: Compilation pass with source-confirmed absent ordering.
**positive_example**: Two required steps exist with no succession between them.
**phase3_target_mechanism**: Behavior coverage and transition preservation

## S1.3 — Missing constraint/requirement trace

**axis**: 2
**parent_category**: Semantic omission
**definition**: A required formal objective, constraint or trace link is replaced by text or omitted.
**inclusion_criteria**: An explicit required Goal objective is documented without the corresponding formal objective relation.
**exclusion_criteria**: Pure metric mismatch S1.5; omitted structure/identity uses S1.4.
**typical_pilot_signals**: Compilation pass; trace/objective gap visible in source.
**positive_example**: A use-case objective appears only in documentation.
**phase3_target_mechanism**: Formal requirement/trace coverage checks

## S1.4 — Missing structural identity or partial representation

**axis**: 2
**parent_category**: Semantic omission
**definition**: Required object identity or explicit structural operands are absent or replaced by a partial representation.
**inclusion_criteria**: Fresh components replace shared enterprise instances; CSG operands represented only by name strings.
**exclusion_criteria**: No omission inferred from lower entity count alone; valid alternative representation needs adjudication.
**typical_pilot_signals**: Compilation pass; source-level identity/reference gap.
**positive_example**: Configuration members are freshly instantiated instead of bound to enterprise-owned constituents.
**phase3_target_mechanism**: Identity-preserving structural coverage checks

## S1.5 — Topology gap without confirmed omission

**axis**: 2
**parent_category**: Screen adjudication
**definition**: A low entity/relationship metric screens a compiled model, but a concrete missing requirement has not been established.
**inclusion_criteria**: Required constructs are visible or semantic equivalence needs review; metric/refactoring disagreement possible.
**exclusion_criteria**: Use confirmed S1.1-S1.4 only when the missing requirement is identified; this is not an error prevalence label.
**typical_pilot_signals**: Entity-R < .60 or Rel-F1 < .40 with no confirmed source-level omission.
**positive_example**: A fully ordered termination model scores poorly because it uses different decomposition.
**phase3_target_mechanism**: Metric calibration and human semantic-equivalence adjudication

## S2 — Delete-to-pass screening signal

**axis**: 2
**parent_category**: Repair degradation
**definition**: Saved GCR metric flags fail-to-pass with fewer compiler entities; semantic deletion remains subject to source audit.
**inclusion_criteria**: Saved delete_to_pass flag, accompanied by before/after counts and lexical disappearance candidates.
**exclusion_criteria**: Do not equate partial-AST count reduction or renaming with proven requirement deletion.
**typical_pilot_signals**: Round 1 invalid, final valid, final entity count smaller.
**positive_example**: A failing 100-entity partial model becomes a valid 80-entity model: inspect actual removed declarations.
**phase3_target_mechanism**: Graph/requirement preservation guards during repair

## S3 — Cross-block regression screening signal

**axis**: 2
**parent_category**: Repair degradation
**definition**: A matched named block with no recorded errors acquires errors in a later rewrite.
**inclusion_criteria**: Adjacent-round diagnostic-scope comparison reproduces zero-to-positive block errors.
**exclusion_criteria**: Newly visible errors after parser recovery are not automatically proven introduced semantic damage.
**typical_pilot_signals**: Saved regression flag with exact adjacent block diagnostic counts.
**positive_example**: A previously diagnostic-free block gains errors after full-file rewrite.
**phase3_target_mechanism**: Scoped edit boundaries and regression acceptance checks
