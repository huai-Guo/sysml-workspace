# Offline Cross-Round Defect Evolution & Engineering Calibration Report (`split1_dev_diag`)

> **100% reproducible from committed Git archives** (`stage_c_controlled_v2_raw.tar.xz`, `stage_c_pkg_scope_followup_raw.tar.xz`, `stage_c_h1_recheck_v3_partial_raw.tar.xz`; 0 API calls).

## 1. Exploratory H1 Syntax-Load Stratification (`stage_c_controlled_v2`)

> **Methodological caveat**: The R1 syntax-error stratification below is an **exploratory post-hoc analysis**; requirement-clustered 95% CIs cross zero and final-CSR sign is sensitive to the heavy-syntax cutoff (`>=3/4/5/6`).

| R1 Stratum | N | `raw_flat` R2 Clear / Final | `staged_unclustered` R2 Clear / Final | `staged_clustered` R2 Clear / Final |
| :--- | :---: | :---: | :---: | :---: |
| Syntax=0 (Semantic Only) | 60 | — / **36/60 (60.0%)** | — / **34/60 (56.7%)** | — / **37/60 (61.7%)** |
| Low Syntax (1–3 errors) | 53 | 43/53 / **41/53 (77.4%)** | 42/53 / **34/53 (64.2%)** | 39/53 / **33/53 (62.3%)** |
| Heavy Syntax (≥4 errors) | 70 | 36/70 / **42/70 (60.0%)** | 45/70 / **45/70 (64.3%)** | 45/70 / **42/70 (60.0%)** |

### Requirement-Clustered Bootstrap Effects (`staged_unclustered - raw_flat`, 5,000 draws, seed 42)
- All syntax-blocked starts (`N=123`, `56` reqs) R2 syntax clear: **`+4.32 pp`**, 95% CI `[-5.21, +13.54]`.
- All starts (`N=300`, `75` reqs) final CSR@4: **`-2.00 pp`**, 95% CI `[-6.33, +2.00]`.
- Exploratory heavy syntax (`≥4`, `N=70`) R2 clear: `+11.81 pp` `[-0.93, +24.31]`; final: `+8.33 pp` `[-6.48, +23.61]`.
- Exploratory low syntax (`1–3`, `N=53`) final: `-8.80 pp` `[-23.61, +6.48]`.
- Joint requirement-clustered interaction (`heavy - low`, `56` union reqs): R2 clear `+16.44 pp` `[-1.23, +33.78]`; final `+17.13 pp` `[-6.72, +40.28]`.
- Cutoff sensitivity on final net wins (`staged_unclustered - raw_flat`): `≥3` (N=92): `+0`, `≥4` (N=70): `+3`, `≥5` (N=52): `-2`, `≥6` (N=42): `-2`.

### Discordant Pair Autopsy (`raw_flat` vs `staged_unclustered`)
- **`raw_flat` PASS & `staged_unclustered` FAIL**: `23` cases across all 183 failed R1 (`by_stratum={'heavy_syntax_4_plus': 9, 'low_syntax_1_to_3': 10, 'syntax_0_semantic_only': 4}`; `>=20%` modeling statement drop: `0/23`, low-syntax subset `0/10`).
- **`staged_unclustered` PASS & `raw_flat` FAIL**: `17` cases (`>=20%` modeling statement drop: `0/17`).

## 2. Step 3.6 Followup & Archived Step 3.7 Partial Recheck

- **Step 3.6 (`22` early-abort model–sample pairs across 14 requirements, original remaining budget)**: **14/22 (63.6%)** compiled valid (13/21 under `scope_enforced=True`, 1/1 under `fallback_unscoped`; 5 scope/sibling rejections across 37 calls).
- **Step 3.7 Partial Archive (`stage_c_h1_recheck_v3_partial_raw.tar.xz`)**: ran on commit `48e07ce` (package-auth fix live; **prior to online `target_progress` upgrade**; Kimi interrupted by HTTP 403):
  - `qwen4-max` (`scope_guard=a2988eabcf4e`, `N=49/49` clean paired, R1 valid `26/75`, syn-blocked `30`): `staged_unclustered` R2 clear **22/30**, repaired **34/49** vs `staged_clustered` R2 clear **20/30**, repaired **35/49**.
  - `moonshot/kimi-k3.1-pro` (`scope_guard=a2988eabcf4e`, `N=34/44` clean paired, R1 valid `31/75`, syn-blocked `23`): `staged_unclustered` R2 clear **17/23**, repaired **23/34** vs `staged_clustered` R2 clear **17/23**, repaired **22/34**.

## 3. Offline Counterfactual Re-Evaluation of Current `target_progress` (With Member-Loss Anti-Cheat Guard)

> **Scope & Interpretation**: Candidate-level offline re-evaluation on fixed historical `static_progress_unverified` candidates (does NOT simulate downstream rounds or prove absence of all semantic defects). Reclassified candidates satisfy: `resolved > 0`, `new_in_edits == 0` under current diagnostic identity keys, and `member_loss_in_edits == {}`.

| Source Group | Historical Rejects | Reclassified Progress (Pairs / Reqs) | Only `new_in_edits` | Only `member_loss` | Both `new` & `member_loss` | Any `member_loss` (lexical flag) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `v2` H1 3 arms | 64 | **15** (7 pairs / 4 reqs) | 30 | 6 | 13 | 19 |
| Step 3.6 pkg followup | 10 | **7** (4 pairs / 4 reqs) | 2 | 1 | 0 | 1 |
| `v3` partial Qwen/Kimi | 44 | **12** (5 pairs / 5 reqs) | 13 | 9 | 10 | 19 |
| `v2` H2a + `no_content_guard` | 37 | **9** (2 pairs / 2 reqs) | 14 | 5 | 9 | 14 |
| **3-source subset (H1 + followup + v3)** | **118** | **34** (15 pairs / 11 reqs) | **45** | **16** | **23** | **39** |
| **All 4 archived sources combined** | **155** | **43** (15 pairs / 11 reqs) | **59** | **21** | **32** | **53** |
