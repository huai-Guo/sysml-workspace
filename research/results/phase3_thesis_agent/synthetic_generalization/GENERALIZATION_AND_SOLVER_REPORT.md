# Offline Generalization & Algorithmic Solver Report (Zero Paid LLM API Calls)

> **Methodological Boundary (`THESIS_GUIDE.md` Section 04)**: Synthetic mutation pass/catch rates in this report measure rule sensitivity, specificity, and cross-domain generalization under controlled Pilot-compiled perturbations ONLY. They MUST NOT be extrapolated to estimate real-world LLM error or semantic-loss frequencies.

## 1. Real Archive Before-vs-After Replay (50 M5 Disagreements + 11 A1 Collapses + H2a Patch Headers)

### 1.1 M5 Static-Progress Disagreements (`a2_rule_replay.csv`, n=50)

| `source_status` | Total | BEFORE `member_loss` | AFTER `member_loss` | AFTER Accepted | `bind` Substitution Advisory |
|---|---:|---:|---:|---:|---:|
| `alternative` | 16 | 15 | 5 | 3 | 7 |
| `mixed` | 4 | 4 | 4 | 0 | 0 |
| `risk` | 19 | 3 | 3 | 0 | 0 |
| `unknown` | 11 | 0 | 0 | 0 | 0 |

- **False `member_loss_in_edits` eliminated**: `22 -> 12` (every eliminated case is in `alternative`: `ref timeslice` modifier stacking + `attribute :>> -> bind` substitution).
- **Rule-change acceptances (pending independent human verification)**: `['M5D_025', 'M5D_030', 'M5D_031']` (3 `alternative`-tagged `dev_src04_061` pairs where `ref timeslice x1;` was previously misparsed as `kind=ref, name=timeslice`).
- **Zero acceptances on `risk` or `mixed`**: `0 / 19` `risk` and `0 / 4` `mixed` accepted; genuine deletions (`M5D_042..045`, `M5D_047`, `M5D_048`) remain 100% caught.

### 1.2 A1 `compiled_valid` Block-to-Semicolon Collapses (`a1_binding_review.csv`, n=11 groups across 7 unique before/after pairs)

- **Exact target-scope detection coverage**: `BEFORE (pre-fix replay) 0 / 11` -> **`AFTER 11 / 11`** (across `7` unique `(before, after)` pairs) surfaced via `collapsed_binding_advisory` without falsely blocking valid compilation.
- **Witness stratification**: `3` tagged `external_witness_present` (`satisfy ... by ...` retained on `A1G_004`, `A1G_005`, `A1G_008`), `8` tagged `no_external_witness` (`A1G_012..014`, `A1G_019`, `A1G_021..024`).

### 1.3 H2a `block_patch` Prompt-Echo Header Fix (`Qualified::` prefix)

- **Archived impact**: 3 of 7 H2a `block_patch` protocol failures (`dev_src04_041` on Qwen r2 and GLM r3/r4) were caused by prompt placeholder `<<<BLOCK Qualified::TargetName>>>` eliciting `Qualified::AllocationTest::allocation2`.
- **Fix**: Prompt placeholder updated to `<<<BLOCK ExactAuthorizedTargetName>>>` AND `patch_engine._normalize_patch_target_key` unambiguously normalizes prompt-echo `Qualified::` / backtick wrappers ONLY when the unwrapped name matches an authorized `target_spans` key (locked targets remain 100% rejected as `patch_target_out_of_scope`).

## 2. 5-Domain Real-Pilot Synthetic Generalization Suite (`OMG Pilot 0.63.1`)

- **Unseen Domains (zero overlap with `split1`/`split2`)**: AeroThermalControl, AutonomousRailSignal, BioReactorControl, SmartGridInverter, SurgicalRobotArm
- **Overall Result**: **31 / 31 PASS**

| Family | Passed | Total |
|---|---:|---:|
| `G1_valid_refactoring` | 8 | 8 |
| `G2_subtle_semantic_loss` | 8 | 8 |
| `G3_multi_round_erosion` | 2 | 2 |
| `G4_stage_progression` | 4 | 4 |
| `G5_patch_and_lexical` | 6 | 6 |
| `G6_abstention_controls` | 3 | 3 |

| Case | Family | Domain | Pilot Before→After Errs | Observed Outcome | Status |
|---|---|---|---:|---|---|
| `G1_01` | `G1_valid_refactoring` | `AeroThermalControl` | 4→2 | `semantic_errors_reduced` | PASS |
| `G1_02` | `G1_valid_refactoring` | `SurgicalRobotArm` | 4→2 | `semantic_errors_reduced` | PASS |
| `G1_03` | `G1_valid_refactoring` | `SmartGridInverter` | 4→2 | `semantic_errors_reduced` | PASS |
| `G1_04` | `G1_valid_refactoring` | `BioReactorControl` | 3→2 | `semantic_errors_reduced` | PASS |
| `G1_05` | `G1_valid_refactoring` | `AutonomousRailSignal` | 1→0 | `compiled_valid` | PASS |
| `G1_06` | `G1_valid_refactoring` | `SurgicalRobotArm` | 1→0 | `compiled_valid` | PASS |
| `G1_07` | `G1_valid_refactoring` | `AeroThermalControl` | 4→2 | `semantic_errors_reduced` | PASS |
| `G1_08` | `G1_valid_refactoring` | `SmartGridInverter` | 3→2 | `semantic_errors_reduced` | PASS |
| `G2_01` | `G2_subtle_semantic_loss` | `BioReactorControl` | 1→0 | `compiled_valid` | PASS |
| `G2_02` | `G2_subtle_semantic_loss` | `AutonomousRailSignal` | 2→0 | `compiled_valid` | PASS |
| `G2_03` | `G2_subtle_semantic_loss` | `AeroThermalControl` | 3→2 | `static_progress_unverified` | PASS |
| `G2_04` | `G2_subtle_semantic_loss` | `SmartGridInverter` | 3→2 | `static_progress_unverified` | PASS |
| `G2_05` | `G2_subtle_semantic_loss` | `SurgicalRobotArm` | 4→2 | `static_progress_unverified` | PASS |
| `G2_06` | `G2_subtle_semantic_loss` | `BioReactorControl` | 4→3 | `static_progress_unverified` | PASS |
| `G2_07` | `G2_subtle_semantic_loss` | `AutonomousRailSignal` | 2→0 | `content_deletion_guard` | PASS |
| `G2_08` | `G2_subtle_semantic_loss` | `AeroThermalControl` | 2→0 | `content_deletion_guard` | PASS |
| `G3_01` | `G3_multi_round_erosion` | `AeroThermalControl` | 0→0 | `step_ratios=[0.1176, 0.1333, 0.1538]; cum_drop=0.3529; wiped=[]` | PASS |
| `G3_02` | `G3_multi_round_erosion` | `BioReactorControl` | 0→0 | `step_ratios=[0.125, 0.1429]; cum_drop=0.25; wiped=['constraint_requirement']` | PASS |
| `G4_01` | `G4_stage_progression` | `SmartGridInverter` | 4→2 | `semantic_errors_reduced` | PASS |
| `G4_02` | `G4_stage_progression` | `SurgicalRobotArm` | 4→2 | `static_progress_unverified` | PASS |
| `G4_03` | `G4_stage_progression` | `AutonomousRailSignal` | 6→4 | `syntax_unblocked_progress` | PASS |
| `G4_04` | `G4_stage_progression` | `BioReactorControl` | 2→-1 | `out_of_scope_modification` | PASS |
| `G5_01` | `G5_patch_and_lexical` | `AutonomousRailSignal` | 2→0 | `explicit_block_patch_applied` | PASS |
| `G5_02` | `G5_patch_and_lexical` | `AeroThermalControl` | 2→0 | `explicit_block_patch_applied` | PASS |
| `G5_03` | `G5_patch_and_lexical` | `SurgicalRobotArm` | 2→-1 | `patch_target_out_of_scope` | PASS |
| `G5_04` | `G5_patch_and_lexical` | `SmartGridInverter` | 4→2 | `static_progress_unverified` | PASS |
| `G5_05` | `G5_patch_and_lexical` | `BioReactorControl` | 2→-1 | `unauthorized_sibling_declaration` | PASS |
| `G5_06` | `G5_patch_and_lexical` | `AeroThermalControl` | 2→-1 | `unbalanced_braces` | PASS |
| `G6_01` | `G6_abstention_controls` | `SmartGridInverter` | 1→0 | `compiled_valid` | PASS |
| `G6_02` | `G6_abstention_controls` | `SurgicalRobotArm` | 1→0 | `compiled_valid` | PASS |
| `G6_03` | `G6_abstention_controls` | `AutonomousRailSignal` | 2→0 | `compiled_valid` | PASS |
