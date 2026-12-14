# Stage C `controlled_v2` 4-Model Combined Report (`split1_dev_diag`, D4 Fixed OFF)

- **Models (4)**: `dashscope/deepseek-v4.1-flash, qwen4-max, zhipu/glm-5.4, moonshot/kimi-k3.1-pro` (`75` samples each, `RequestBudget(4)`, Pilot `0.63.1`, **0 transport errors**)
- **Shared Failed R1 Pool**: **183** (`117/300` R1 valid; **123** syntax-blocked, `60` syntax-clear semantic)
- **Archive**: `research/results/archives/stage_c_controlled_v2_raw.tar.xz` (`392.57 MB -> 9.48 MB`, `44` files, `sha256=b7a10eda939e`)

## 1. H1 — Staged & Clustered Diagnostics (Identical Retrieval/Cards/Windows/Cap Across Arms)

- **Primary Endpoint — R2 Retained Syntax Clear (`N=123` syntax-blocked starts)**:
  - `staged_unclustered`: **87/123 (70.7%)** | vs `raw_flat`: +0.0432 (95% CI [-0.0521, +0.1354])
  - `staged_clustered`: **84/123 (68.3%)** | vs `raw_flat`: +0.0223 (95% CI [-0.0655, +0.1101])
  - `raw_flat`: **79/123 (64.2%)**
- **Secondary Endpoint — Final CSR@4 (`N=300` full trajectories; `183` failed-R1 pool reported separately)**:
  - `raw_flat`: **236/300 (78.7%)** (`119/183` repaired)
  - `staged_unclustered`: **230/300 (76.7%)** (`113/183` repaired) | Full N=300 vs `raw_flat`: -0.0200 (95% CI [-0.0633, +0.0200]) | Failed-R1 N=183: -0.0253 (95% CI [-0.0846, +0.0366])
  - `staged_clustered`: **229/300 (76.3%)** (`112/183` repaired) | Full N=300 vs `raw_flat`: -0.0233 (95% CI [-0.0633, +0.0167]) | Failed-R1 N=183: -0.0189 (95% CI [-0.0783, +0.0429])

| Model | R1 Valid | Syn-Blk | `staged_unclustered` R2 / CSR@4 | `staged_clustered` R2 / CSR@4 | `raw_flat` R2 / CSR@4 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `dashscope/deepseek-v4.1-flash` | 37/75 | 29 | 21/29 / **85.3%** | 21/29 / **84.0%** | 20/29 / **81.3%** |
| `qwen4-max` | 27/75 | 27 | 20/27 / **68.0%** | 20/27 / **69.3%** | 18/27 / **76.0%** |
| `zhipu/glm-5.4` | 22/75 | 38 | 31/38 / **82.7%** | 26/38 / **77.3%** | 27/38 / **81.3%** |
| `moonshot/kimi-k3.1-pro` | 31/75 | 29 | 15/29 / **70.7%** | 17/29 / **74.7%** | 14/29 / **76.0%** |

## 2. H2a — 3-Arm Fixed-Boundary Patch Protocol (`N=46` Shared Path C Starts)

| Protocol | Next-Step Accepted | Next-Step Valid | Final Valid | Proto/Scope Reject | Avg Out Tokens |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `whole_file_basic` | 26/46 (56.5%) | 26/46 (56.5%) | **32/46 (69.6%)** | 0 | **1010.1** |
| `whole_file` | 25/46 (54.3%) | 24/46 (52.2%) | **28/46 (60.9%)** | 1 | **1161.8** |
| `block_patch` | 23/46 (50.0%) | 23/46 (50.0%) | **31/46 (67.4%)** | 3 | **383.7** |

- `block_patch` vs `whole_file` (Final Valid): +0.0703 (95% CI [-0.0156, +0.1797])
- `block_patch` vs `whole_file_basic` (Final Valid): -0.0547 (95% CI [-0.1953, +0.0703])

## 3. H2b — Content-Retention Guard & Semantic Observer

- **Offline Fixed-Candidate Counterfactual**: `1444` pairs, `1` old Layer-3 rejects, `1` decision flips
- **4-Way Offline Retention Screen (`1444` non-truncated pairs)**:
  - `old_3threshold_guard`: `1` | `external_70pct_or_pkg`: `3` | `overlap`: `0`
  - `clause_change_audit` (both-valid pairs): `{}`
- **Live Shared-Start Control (`guard_on` vs `guard_off`, `N=183`)**: `guard_on` = `112/183` vs `guard_off` = `117/183` | -0.0126 (95% CI [-0.0694, +0.0442])
  *(Note: with only 1 offline Layer-3 trigger across 1,444 pairs, live arm differences should NOT be attributed to the count guard.)*

## 4. R1 Deterministic Semantic Evidence Coverage Cross-Check (`controlled_v2` Valid R1 Drafts)

- **Compiled R1 outputs**: `117` across `51` unique requirements
- **Outputs with any deterministic evidence**: `59/117` (`50.4%`) — container-only: `34` (`29.1%`), **non-container substantive**: `25` (`21.4%`)
- **Obligation records**: `57` container-level, **`52` non-container substantive**, `601` unverifiable
- **Requirement-level coverage**: any `23/51` (`45.1%`), **non-container** `11/51` (`21.6%`)
  *(Precision and recall on real distributions still require independent human dual-blind calibration; zero `missing` outputs on valid drafts does not establish accuracy.)*
