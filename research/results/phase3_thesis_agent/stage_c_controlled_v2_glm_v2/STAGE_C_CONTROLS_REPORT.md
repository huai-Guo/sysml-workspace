# Stage C controlled_v2 Mechanism Controls Report (`split1_dev_diag`, D4 Fixed OFF)

- **Models**: `zhipu/glm-5.4`
- **Samples**: `75` (`split1_dev_diag`, `RequestBudget(4)`, Pilot `0.63.1`, `enable_semantic_polish=False`)

## 1. Stage C0 — Verifiable Shared Round-1 Strata

| Model | Valid@R1 | Syntax-Blocked | Syntax-Clear Semantic | Trunc/Extract Fail | Failed R1 Pool (H1 Start) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `zhipu/glm-5.4` | 22/75 | 38 | 15 | 0 | 53 |

## 2. H1 — Staged & Clustered Diagnostics (Shared Failed R1 Start States)

| Model | Arm | Full CSR@4 | Repaired/FailedR1 | R2 Retained Syntax Clear (on syn-blocked) | Regress | Del2Pass | Avg Reqs | LLM seconds (audit only) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `zhipu/glm-5.4` | `staged_clustered` | 77.3% | 36/53 | 26/38 | 9.3% | 14.7% | 2.36 | 583.2 |
| `zhipu/glm-5.4` | `staged_unclustered` | 82.7% | 40/53 | 31/38 | 10.7% | 18.7% | 2.13 | 510.2 |
| `zhipu/glm-5.4` | `raw_flat` | 81.3% | 39/53 | 27/38 | 10.7% | 12.0% | 2.19 | 515.6 |

## 3. H2a — Local Block Patch vs Whole-File (Shared Verifiable Path C States)

| Model | Protocol | Shared Path C N | Next-Step Accepted | Next-Step Valid | Final Valid | Out-of-Scope/Proto Reject | Trunc | Avg Out Tokens |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `zhipu/glm-5.4` | `whole_file_basic` | 14 | 9/14 | 9/14 | 10/14 | 0 | 0 | 881.5 |
| `zhipu/glm-5.4` | `whole_file` | 14 | 8/14 | 8/14 | 9/14 | 0 | 0 | 891.6 |
| `zhipu/glm-5.4` | `block_patch` | 14 | 8/14 | 8/14 | 11/14 | 2 | 0 | 236.1 |

## 4. H2b — Content-Retention Guard (Offline Counterfactual + Live Shared-Start Control)

- **Offline fixed-candidate counterfactual**: `426` pairs evaluated, `0` rejected by Layer 3 content guard, `0` decision flips (triggers: `{}`).

| Model | Arm | Repaired/FailedR1 | Full CSR@4 | Del2Pass | Mean Ent-F1 (valid) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `zhipu/glm-5.4` | `guard_on (h1_clustered)` | 36/53 | 77.3% | 14.7% | 0.6634 |
| `zhipu/glm-5.4` | `guard_off (no_content_guard)` | 39/53 | 81.3% | 16.0% | 0.6428 |
