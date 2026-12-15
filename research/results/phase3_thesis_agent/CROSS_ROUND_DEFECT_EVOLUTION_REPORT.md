# Offline Cross-Round Defect Evolution & Engineering Calibration Report (`split1_dev_diag`)

> **Zero-API-cost offline analysis** synthesizing `stage_c_controlled_v2` (300 traj/arm), Step 3.6 layered package-scope followup (22 pairs), and Step 3.7 clean post-fix paired trajectories (`qwen4-max` 49/49 complete, `kimi-k3.1-pro` 34/44 clean).

## 1. H1 Mechanistic Finding: Syntax-Load Stratification (`stage_c_controlled_v2`, `N=183` Failed R1)

| R1 Stratum | N | `raw_flat` R2 Clear / Final | `staged_unclustered` R2 Clear / Final | `staged_clustered` R2 Clear / Final |
| :--- | :---: | :---: | :---: | :---: |
| Syntax=0 (Semantic Only) | 60 | — / **36/60 (60.0%)** | — / **34/60 (56.7%)** | — / **37/60 (61.7%)** |
| Low Syntax (1–3 errors) | 53 | 43/53 / **41/53 (77.4%)** | 42/53 / **34/53 (64.2%)** | 39/53 / **33/53 (62.3%)** |
| Heavy Syntax (≥4 errors) | 70 | 36/70 / **42/70 (60.0%)** | 45/70 / **45/70 (64.3%)** | 45/70 / **42/70 (60.0%)** |

### Discordant Pair Autopsy (`raw_flat` vs `staged_unclustered`)
- **`raw_flat` PASS & `staged_unclustered` FAIL**: `23` cases (`>=20%` modeling statement drop in winning `raw_flat`: `0/23`). Loser rejections: `{'no_compile_progress': 24, 'static_progress_unverified': 6, 'out_of_scope_modification': 4, 'ambiguous_authorization_scope': 3, 'patch_target_out_of_scope': 3, 'unbalanced_braces': 3, 'extraction_failed': 1}`.
- **`staged_unclustered` PASS & `raw_flat` FAIL**: `17` cases (`>=20%` modeling statement drop in winning `staged_unclustered`: `0/17`). Loser rejections: `{'no_compile_progress': 23, 'static_progress_unverified': 9, 'ambiguous_authorization_scope': 1, 'out_of_scope_modification': 3}`.
- **Mechanistic insight**: Under a tight 4-request budget, hiding semantic diagnostics in R2 accelerates syntax recovery on heavy-cascade inputs (4/4 model sweep on R2 syntax clear), but on low-syntax mixed inputs (1–3 syntax + few independent semantic errors) `raw_flat` occasionally clears both in a single R2 call.

## 2. Post-Fix Step 3.6 & Step 3.7 Evidence (Layered Package-Level Scope Live)

- **Step 3.6 (22 early-abort pairs, original remaining budget)**: **14/22 (63.6%)** recovered valid (`0` transport errors, `21/22` `scope_enforced=True`, `0` remaining `ambiguous_authorization_scope_retained`).
- **Step 3.7 Clean Paired Post-Fix Overlap (`0` ambiguous aborts across all completed records)**:
  - `qwen4-max` (`N=49/49` clean paired, R1 valid `26/75`, syn-blocked `30`): `staged_unclustered` R2 clear **22/30**, repaired **34/49** vs `staged_clustered` R2 clear **20/30**, repaired **35/49**.
  - `moonshot/kimi-k3.1-pro` (`N=34/44` clean paired, R1 valid `31/75`, syn-blocked `23`): `staged_unclustered` R2 clear **17/23**, repaired **23/34** vs `staged_clustered` R2 clear **17/23**, repaired **22/34**.
  - **Selection decision (pre-declared rule)**: `staged_clustered` shows no consistent gain over `staged_unclustered` on either R2 syntax clear or final repair; lock **`controlled_v2_unclustered` (`diagnostic_mode='staged_unclustered'`)** as the simpler full-system default and retain `staged_clustered` as an ablation/negative result.

## 3. Offline Counterfactual Audit of the `target_progress` Three-Part Fix

- **Root cause fixed in `scope_guard.py`**: Old `target_progress` required quoted symbol `k[3]` (blind to unquoted Pilot semantic diagnostics), restricted scopes to `block_sha256` (blind to `pkg:<PkgName>` package-level diagnostics), and required strict zeroing `not after[k]` (blind to partial multiset reductions).
- **Replay across all `118` historical `static_progress_unverified` rejections (v2 + v3 + Step 3.6)**:
  - **Clean zero-regression progress rescued**: **`50/118 (42.4%)`** (including `qwen/dev_src04_086` `526 -> 2` errors and `kimi/dev_src04_081` `18 -> 1` errors).
  - **True regressions (`new_in_edits > 0`) still strictly blocked**: **`68/118 (57.6%)`**.
  - **Remaining unverified blind spots**: **`0/118`**.
- **Historical `STAGE_C_PROTOCOL_AUDIT` locatable Path C starts (`block_patch`)**: **`23/66 (34.8%) -> 66/66 (100.0%)`**.

## 4. Ready-to-Resume Queue Once API Balance Is Restored

1. Optional Step 3.7 tail (only `28` `raw_flat` on Qwen + `10` `staged_unclustered` + `44` `raw_flat` on Kimi; note if re-run after `target_progress` fix, use a fresh dir to keep `CONTROL_PROTOCOL.json` code hash clean).
2. **Step 4 — 7-Model Full-System Development Comparison (`split1_dev_diag`, 75 samples)**: run `python -m research.thesis_agent.agent --split split1_dev_diag --ablation controlled_v2_unclustered ...` (with D4 ON, extracting paired D4-OFF from native `first_valid_round` / `first_valid_topology`) against verified historical Phase 2 `vanilla_gcr`.
3. **Parallel Human Dual-Blind Review**: score exported external packets in `review-local/{h2b_review,h3_review}` via `paired_review.py` before Gate 4 freeze.
