# Stage C controlled_v2 Mechanism Controls Report (`split1_dev_diag`, D4 Fixed OFF)

- **Models**: `qwen4-max`
- **Samples**: `75` (`split1_dev_diag`, `RequestBudget(4)`, Pilot `0.63.1`, `enable_semantic_polish=False`)

## 1. Stage C0 — Verifiable Shared Round-1 Strata

| Model | Valid@R1 | Syntax-Blocked | Syntax-Clear Semantic | Trunc/Extract Fail | Failed R1 Pool (H1 Start) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `qwen4-max` | 27/75 | 27 | 21 | 0 | 48 |

## 2. H1 — Staged & Clustered Diagnostics (Shared Failed R1 Start States)

| Model | Arm | Full CSR@4 | Repaired/FailedR1 | R2 Retained Syntax Clear (on syn-blocked) | Regress | Del2Pass | Avg Reqs | LLM seconds (audit only) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `qwen4-max` | `staged_clustered` | 69.3% | 25/48 | 20/27 | 12.0% | 10.7% | 2.04 | 239.5 |
| `qwen4-max` | `staged_unclustered` | 68.0% | 24/48 | 20/27 | 12.0% | 10.7% | 2.09 | 254.3 |
| `qwen4-max` | `raw_flat` | 76.0% | 30/48 | 18/27 | 10.7% | 10.7% | 1.96 | 225.1 |

## 3. H2a — Local Block Patch vs Whole-File (Shared Verifiable Path C States)

| Model | Protocol | Shared Path C N | Next-Step Accepted | Next-Step Valid | Final Valid | Out-of-Scope/Proto Reject | Trunc | Avg Out Tokens |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `qwen4-max` | `whole_file_basic` | 12 | 7/12 | 7/12 | 10/12 | 0 | 0 | 1359.7 |
| `qwen4-max` | `whole_file` | 12 | 8/12 | 7/12 | 8/12 | 0 | 0 | 1259.6 |
| `qwen4-max` | `block_patch` | 12 | 6/12 | 6/12 | 8/12 | 2 | 0 | 414.0 |

## 4. H2b — Content-Retention Guard (Offline Counterfactual + Live Shared-Start Control)

- **Offline fixed-candidate counterfactual**: `339` pairs evaluated, `0` rejected by Layer 3 content guard, `0` decision flips (triggers: `{}`).

| Model | Arm | Repaired/FailedR1 | Full CSR@4 | Del2Pass | Mean Ent-F1 (valid) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `qwen4-max` | `guard_on (h1_clustered)` | 25/48 | 69.3% | 10.7% | 0.6018 |
| `qwen4-max` | `guard_off (no_content_guard)` | 26/48 | 70.7% | 12.0% | 0.5980 |
