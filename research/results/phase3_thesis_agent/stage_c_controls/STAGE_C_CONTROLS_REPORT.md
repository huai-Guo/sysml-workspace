# Stage C Four-Model Mechanism Controls Report (`split1_dev_diag`, D4 Fixed OFF)

- **Models**: `dashscope/deepseek-v4.1-flash`, `qwen4-max`, `zhipu/glm-5.4`, `moonshot/kimi-k3.1-pro`
- **Samples**: `75` (`split1_dev_diag`, `RequestBudget(4)`, Pilot `0.63.1`, `enable_semantic_polish=False`)

## 1. Stage C0 — Verifiable Shared Round-1 Strata

| Model | Valid@R1 | Syntax-Blocked | Syntax-Clear Semantic | Trunc/Extract Fail | Failed R1 Pool (H1 Start) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `dashscope/deepseek-v4.1-flash` | 36/75 | 23 | 16 | 0 | 39 |
| `qwen4-max` | 31/75 | 22 | 22 | 0 | 44 |
| `zhipu/glm-5.4` | 28/75 | 30 | 16 | 1 | 47 |
| `moonshot/kimi-k3.1-pro` | 36/75 | 25 | 14 | 0 | 39 |

## 2. H1 — Staged & Clustered Diagnostics (Shared Failed R1 Start States)

| Model | Arm | Full CSR@4 | Repaired/FailedR1 | R2 Syntax Clear (on syn-blocked) | Regress | Del2Pass | Avg Reqs | Avg Lat (s) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `dashscope/deepseek-v4.1-flash` | `staged_clustered` | 85.3% | 28/39 | 16/23 | 5.3% | 6.7% | 1.89 | 88.9 |
| `dashscope/deepseek-v4.1-flash` | `staged_unclustered` | 86.7% | 29/39 | 16/23 | 6.7% | 6.7% | 1.85 | 100.2 |
| `dashscope/deepseek-v4.1-flash` | `raw_flat` | 89.3% | 31/39 | 13/23 | 4.0% | 9.3% | 1.85 | 91.8 |
| `qwen4-max` | `staged_clustered` | 81.3% | 30/44 | 18/22 | 5.3% | 22.7% | 1.97 | 155.5 |
| `qwen4-max` | `staged_unclustered` | 74.7% | 25/44 | 18/22 | 6.7% | 14.7% | 1.97 | 166.1 |
| `qwen4-max` | `raw_flat` | 81.3% | 30/44 | 16/22 | 4.0% | 18.7% | 1.87 | 139.4 |
| `zhipu/glm-5.4` | `staged_clustered` | 76.0% | 29/47 | 17/30 | 6.7% | 8.0% | 2.20 | 283.4 |
| `zhipu/glm-5.4` | `staged_unclustered` | 74.7% | 28/47 | 15/30 | 9.3% | 6.7% | 2.29 | 358.4 |
| `zhipu/glm-5.4` | `raw_flat` | 73.3% | 27/47 | 15/30 | 8.0% | 8.0% | 2.27 | 386.0 |
| `moonshot/kimi-k3.1-pro` | `staged_clustered` | 78.7% | 23/39 | 16/25 | 4.0% | 16.0% | 2.00 | 271.7 |
| `moonshot/kimi-k3.1-pro` | `staged_unclustered` | 81.3% | 25/39 | 17/25 | 4.0% | 13.3% | 1.97 | 267.8 |
| `moonshot/kimi-k3.1-pro` | `raw_flat` | 80.0% | 24/39 | 16/25 | 5.3% | 9.3% | 1.99 | 288.2 |

## 3. H2a — Local Block Patch vs Whole-File (Shared Verifiable Path C States)

| Model | Protocol | Shared Path C N | Next-Step Accepted | Next-Step Valid | Final Valid | Out-of-Scope/Proto Reject | Trunc | Avg Out Tokens |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `dashscope/deepseek-v4.1-flash` | `block_patch` | 18 | 14/18 | 12/18 | 12/18 | 0 | 0 | 235.4 |
| `dashscope/deepseek-v4.1-flash` | `whole_file` | 18 | 11/18 | 9/18 | 11/18 | 0 | 0 | 851.3 |
| `qwen4-max` | `block_patch` | 15 | 12/15 | 9/15 | 13/15 | 0 | 0 | 262.1 |
| `qwen4-max` | `whole_file` | 15 | 11/15 | 8/15 | 10/15 | 3 | 0 | 879.8 |
| `zhipu/glm-5.4` | `block_patch` | 17 | 9/17 | 8/17 | 12/17 | 0 | 0 | 257.5 |
| `zhipu/glm-5.4` | `whole_file` | 17 | 7/17 | 6/17 | 13/17 | 2 | 0 | 867.8 |
| `moonshot/kimi-k3.1-pro` | `block_patch` | 16 | 12/16 | 9/16 | 13/16 | 0 | 0 | 187.0 |
| `moonshot/kimi-k3.1-pro` | `whole_file` | 16 | 8/16 | 5/16 | 7/16 | 0 | 0 | 721.3 |

## 4. H2b — Content-Retention Guard (Offline Counterfactual + Live Shared-Start Control)

- **Offline fixed-candidate counterfactual**: `1357` pairs evaluated, `2` rejected by Layer 3 content guard, `1` decision flips (triggers: `{'extreme_statement_drop': 1, 'joint_statement_and_entity_drop': 1}`).

| Model | Arm | Repaired/FailedR1 | Full CSR@4 | Del2Pass | Mean Ent-F1 (valid) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `dashscope/deepseek-v4.1-flash` | `guard_on (h1_clustered)` | 28/39 | 85.3% | 6.7% | 0.6510 |
| `dashscope/deepseek-v4.1-flash` | `guard_off (no_content_guard)` | 25/39 | 81.3% | 6.7% | 0.6528 |
| `qwen4-max` | `guard_on (h1_clustered)` | 30/44 | 81.3% | 22.7% | 0.6273 |
| `qwen4-max` | `guard_off (no_content_guard)` | 30/44 | 81.3% | 17.3% | 0.6338 |
| `zhipu/glm-5.4` | `guard_on (h1_clustered)` | 29/47 | 76.0% | 8.0% | 0.6686 |
| `zhipu/glm-5.4` | `guard_off (no_content_guard)` | 27/47 | 73.3% | 6.7% | 0.6733 |
| `moonshot/kimi-k3.1-pro` | `guard_on (h1_clustered)` | 23/39 | 78.7% | 16.0% | 0.7048 |
| `moonshot/kimi-k3.1-pro` | `guard_off (no_content_guard)` | 26/39 | 82.7% | 16.0% | 0.7079 |
