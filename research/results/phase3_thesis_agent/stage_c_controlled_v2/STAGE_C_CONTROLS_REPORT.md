# Stage C controlled_v2 Mechanism Controls Report (`split1_dev_diag`, D4 Fixed OFF)

- **Models**: `dashscope/deepseek-v4.1-flash`
- **Samples**: `75` (`split1_dev_diag`, `RequestBudget(4)`, Pilot `0.63.1`, `enable_semantic_polish=False`)

## 1. Stage C0 — Verifiable Shared Round-1 Strata

| Model | Valid@R1 | Syntax-Blocked | Syntax-Clear Semantic | Trunc/Extract Fail | Failed R1 Pool (H1 Start) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `dashscope/deepseek-v4.1-flash` | 37/75 | 29 | 9 | 0 | 38 |

## 2. H1 — Staged & Clustered Diagnostics (Shared Failed R1 Start States)

| Model | Arm | Full CSR@4 | Repaired/FailedR1 | R2 Retained Syntax Clear (on syn-blocked) | Regress | Del2Pass | Avg Reqs | LLM seconds (audit only) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `dashscope/deepseek-v4.1-flash` | `staged_clustered` | 84.0% | 26/38 | 21/29 | 4.0% | 5.3% | 1.93 | 141.1 |
| `dashscope/deepseek-v4.1-flash` | `staged_unclustered` | 85.3% | 27/38 | 21/29 | 5.3% | 8.0% | 1.89 | 138.4 |
| `dashscope/deepseek-v4.1-flash` | `raw_flat` | 81.3% | 24/38 | 20/29 | 2.7% | 6.7% | 1.88 | 132.7 |

## 3. H2a — Local Block Patch vs Whole-File (Shared Verifiable Path C States)

| Model | Protocol | Shared Path C N | Next-Step Accepted | Next-Step Valid | Final Valid | Out-of-Scope/Proto Reject | Trunc | Avg Out Tokens |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `dashscope/deepseek-v4.1-flash` | `whole_file_basic` | 11 | 6/11 | 6/11 | 6/11 | 0 | 0 | 851.1 |
| `dashscope/deepseek-v4.1-flash` | `whole_file` | 11 | 5/11 | 5/11 | 6/11 | 0 | 0 | 1043.7 |
| `dashscope/deepseek-v4.1-flash` | `block_patch` | 11 | 5/11 | 5/11 | 7/11 | 1 | 0 | 302.1 |

## 4. H2b — Content-Retention Guard (Offline Counterfactual + Live Shared-Start Control)

- **Offline fixed-candidate counterfactual**: `321` pairs evaluated, `1` rejected by Layer 3 content guard, `1` decision flips (triggers: `{'joint_statement_and_entity_drop': 1}`).

| Model | Arm | Repaired/FailedR1 | Full CSR@4 | Del2Pass | Mean Ent-F1 (valid) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `dashscope/deepseek-v4.1-flash` | `guard_on (h1_clustered)` | 26/38 | 84.0% | 5.3% | 0.6468 |
| `dashscope/deepseek-v4.1-flash` | `guard_off (no_content_guard)` | 29/38 | 88.0% | 5.3% | 0.6481 |
