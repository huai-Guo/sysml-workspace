# Stage C controlled_v2 Mechanism Controls Report (`split1_dev_diag`, D4 Fixed OFF)

- **Models**: `moonshot/kimi-k3.1-pro`
- **Samples**: `75` (`split1_dev_diag`, `RequestBudget(4)`, Pilot `0.63.1`, `enable_semantic_polish=False`)

## 1. Stage C0 — Verifiable Shared Round-1 Strata

| Model | Valid@R1 | Syntax-Blocked | Syntax-Clear Semantic | Trunc/Extract Fail | Failed R1 Pool (H1 Start) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `moonshot/kimi-k3.1-pro` | 31/75 | 29 | 15 | 0 | 44 |

## 2. H1 — Staged & Clustered Diagnostics (Shared Failed R1 Start States)

| Model | Arm | Full CSR@4 | Repaired/FailedR1 | R2 Retained Syntax Clear (on syn-blocked) | Regress | Del2Pass | Avg Reqs | LLM seconds (audit only) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `moonshot/kimi-k3.1-pro` | `staged_clustered` | 74.7% | 25/44 | 17/29 | 8.0% | 6.7% | 2.05 | 428.3 |
| `moonshot/kimi-k3.1-pro` | `staged_unclustered` | 70.7% | 22/44 | 15/29 | 12.0% | 2.7% | 2.11 | 432.1 |
| `moonshot/kimi-k3.1-pro` | `raw_flat` | 76.0% | 26/44 | 14/29 | 5.3% | 5.3% | 2.13 | 472.7 |

## 3. H2a — Local Block Patch vs Whole-File (Shared Verifiable Path C States)

| Model | Protocol | Shared Path C N | Next-Step Accepted | Next-Step Valid | Final Valid | Out-of-Scope/Proto Reject | Trunc | Avg Out Tokens |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `moonshot/kimi-k3.1-pro` | `whole_file_basic` | 9 | 4/9 | 4/9 | 6/9 | 0 | 0 | 938.6 |
| `moonshot/kimi-k3.1-pro` | `whole_file` | 9 | 4/9 | 4/9 | 5/9 | 1 | 0 | 1596.1 |
| `moonshot/kimi-k3.1-pro` | `block_patch` | 9 | 4/9 | 4/9 | 5/9 | 0 | 0 | 672.3 |

## 4. H2b — Content-Retention Guard (Offline Counterfactual + Live Shared-Start Control)

- **Offline fixed-candidate counterfactual**: `358` pairs evaluated, `0` rejected by Layer 3 content guard, `0` decision flips (triggers: `{}`).

| Model | Arm | Repaired/FailedR1 | Full CSR@4 | Del2Pass | Mean Ent-F1 (valid) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `moonshot/kimi-k3.1-pro` | `guard_on (h1_clustered)` | 25/44 | 74.7% | 6.7% | 0.7122 |
| `moonshot/kimi-k3.1-pro` | `guard_off (no_content_guard)` | 23/44 | 72.0% | 6.7% | 0.7205 |
