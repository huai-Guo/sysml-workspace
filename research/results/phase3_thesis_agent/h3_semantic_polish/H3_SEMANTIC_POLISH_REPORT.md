# H3 Mechanism Control Report: M6 v2 Evidence-Grounded Semantic Polish (`D4` ON vs OFF)

## 1. Overall Summary (`split1_dev_diag`, identical frozen first-valid start states, `RequestBudget(4)`)

- **Triggered H3 Cohort (`rem >= 1`)**: **21** compiled-valid baseline outputs
- **Final Compilation Preservation (`D4` ON)**: **21/21 (100.0%)** (S2 auto-reverts rejected/broken candidates)
- **Path D Candidate Compilation Rate**: **18/21 (85.7%)**
- **Strict S2 Acceptance Rate (`missing -> covered` with witness & 0 covered regressions)**: **18/21 (85.7%)**
- **Max Outbound HTTP Requests**: **4 <= 4** (Transport errors: **0**)
- **Chen Topology $\Delta$ (All 21)**: $\Delta$Ent-F1 = `+0.0132`, $\Delta$Rel-F1 = `+0.0210`
- **Chen Topology $\Delta$ (S2-Accepted 18)**: $\Delta$Ent-F1 = `+0.0154`, $\Delta$Rel-F1 = `+0.0245`
- **Decision Breakdown**: `{'broke_valid_compilation': 3, 'semantic_polish_verified_coverage_gain': 18}`
- **Blind Pairwise Comparison Packets Exported**: **18** (`blind_before_vs_after/H3_PAIR_001..018.md`)

## 2. By Generator Model

| Model | N | Cand Valid | S2 Accepted | Final Valid |
| :--- | :---: | :---: | :---: | :---: |
| `MiniMax-M3.1-Flash` | 1 | 0/1 | **0/1** | 1/1 |
| `dashscope/deepseek-v4.1-flash` | 6 | 6/6 | **6/6** | 6/6 |
| `doubao-seed-2.1-pro` | 1 | 1/1 | **1/1** | 1/1 |
| `hy4` | 7 | 6/7 | **6/7** | 7/7 |
| `qwen4-max` | 4 | 4/4 | **4/4** | 4/4 |
| `zhipu/glm-5.4` | 2 | 1/2 | **1/2** | 2/2 |

## 3. By M6 v2 Missing Obligation Code

| Obligation Code | Targeted Cases | S2 Accepted Cases |
| :--- | :---: | :---: |
| `connection_end_multiplicity_offloaded` | 1 | **1/1** |
| `event_occurrence_degraded_to_occurrence` | 1 | **0/1** |
| `missing_terminate_action` | 4 | **4/4** |
| `nested_aggregate_multiplicity_conflict` | 1 | **0/1** |
| `requirement_group_missing_require` | 2 | **2/2** |
| `split_multicausation_connection` | 1 | **0/1** |
| `stubbed_control_flow_action` | 1 | **0/1** |
| `temporal_portion_degraded_to_occurrence` | 1 | **1/1** |
| `terminate_wrong_enclosing_scope` | 2 | **2/2** |
| `unasserted_part_constraint` | 6 | **6/6** |
| `unattached_package_metadata` | 2 | **2/2** |

## 4. Per-Case Results

| Model / Sample | Rem | Req | M6 Codes | Cand Valid | S2 Decision | Newly Covered | $\Delta$Ent-F1 | $\Delta$Rel-F1 |
| :--- | :---: | :---: | :--- | :---: | :--- | :---: | :---: | :---: |
| `MiniMax-M3.1-Flash` / `dev_src04_011` | 2 | 3 | `event_occurrence_degraded_to_occurrence, split_multicausation_connection` | No | broke_valid_compilation | 0 | +0.0000 | +0.0000 |
| `dashscope/deepseek-v4.1-flash` / `dev_src04_010` | 1 | 4 | `unattached_package_metadata` | Yes | **ACCEPT** | 1 | +0.0000 | +0.0000 |
| `dashscope/deepseek-v4.1-flash` / `dev_src04_018` | 1 | 4 | `unasserted_part_constraint` | Yes | **ACCEPT** | 1 | +0.0000 | +0.0000 |
| `dashscope/deepseek-v4.1-flash` / `dev_src04_035` | 2 | 3 | `requirement_group_missing_require` | Yes | **ACCEPT** | 1 | +0.0409 | +0.0531 |
| `dashscope/deepseek-v4.1-flash` / `dev_src04_074` | 1 | 4 | `unasserted_part_constraint` | Yes | **ACCEPT** | 1 | +0.0000 | +0.0000 |
| `dashscope/deepseek-v4.1-flash` / `dev_src04_083` | 2 | 3 | `terminate_wrong_enclosing_scope` | Yes | **ACCEPT** | 1 | -0.0144 | +0.0017 |
| `dashscope/deepseek-v4.1-flash` / `dev_src04_084` | 3 | 2 | `missing_terminate_action` | Yes | **ACCEPT** | 1 | +0.0139 | +0.1269 |
| `doubao-seed-2.1-pro` / `dev_src04_074` | 1 | 4 | `unasserted_part_constraint` | Yes | **ACCEPT** | 1 | +0.0000 | +0.0000 |
| `hy4` / `dev_src04_007` | 2 | 3 | `connection_end_multiplicity_offloaded` | Yes | **ACCEPT** | 2 | -0.0032 | -0.0007 |
| `hy4` / `dev_src04_010` | 2 | 3 | `unattached_package_metadata` | Yes | **ACCEPT** | 1 | +0.0000 | -0.0057 |
| `hy4` / `dev_src04_018` | 1 | 4 | `unasserted_part_constraint` | Yes | **ACCEPT** | 8 | +0.0000 | +0.0000 |
| `hy4` / `dev_src04_065` | 1 | 4 | `stubbed_control_flow_action` | No | broke_valid_compilation | 0 | +0.0000 | +0.0000 |
| `hy4` / `dev_src04_074` | 1 | 4 | `unasserted_part_constraint` | Yes | **ACCEPT** | 1 | +0.0000 | +0.0000 |
| `hy4` / `dev_src04_083` | 1 | 4 | `terminate_wrong_enclosing_scope` | Yes | **ACCEPT** | 1 | -0.0087 | +0.0065 |
| `hy4` / `dev_src04_084` | 1 | 4 | `missing_terminate_action` | Yes | **ACCEPT** | 1 | +0.2418 | +0.1755 |
| `qwen4-max` / `dev_src04_035` | 2 | 3 | `requirement_group_missing_require` | Yes | **ACCEPT** | 1 | -0.0080 | +0.0271 |
| `qwen4-max` / `dev_src04_083` | 1 | 4 | `missing_terminate_action` | Yes | **ACCEPT** | 1 | +0.0117 | -0.0054 |
| `qwen4-max` / `dev_src04_084` | 2 | 3 | `missing_terminate_action` | Yes | **ACCEPT** | 1 | +0.0030 | +0.0614 |
| `qwen4-max` / `dev_src05_092` | 1 | 4 | `unasserted_part_constraint` | Yes | **ACCEPT** | 2 | +0.0000 | +0.0000 |
| `zhipu/glm-5.4` / `dev_src04_059` | 3 | 2 | `temporal_portion_degraded_to_occurrence` | Yes | **ACCEPT** | 7 | +0.0000 | +0.0000 |
| `zhipu/glm-5.4` / `dev_src04_076` | 3 | 2 | `nested_aggregate_multiplicity_conflict` | No | broke_valid_compilation | 0 | +0.0000 | +0.0000 |
