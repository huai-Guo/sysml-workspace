# Step 3.6 — Layered Package-Level Scope Followup (22 Affected Pairs, 14 Requirements)

- **Cohort**: `22` unique `(model, sample_id)` pairs (`14` unique requirements) that early-aborted under `unscoped_diagnostics_present` in `stage_c_controlled_v2`
- **Recovered Valid within Original Remaining Budget**: **14/22 (63.6%)** | **Transport Errors**: `0` | **New HTTP Calls**: `37`
- **First-Step Authorization Plans**: `{'scoped_compatible_only': 6, 'scoped_patch_ready': 15, 'fallback_unscoped': 1}`
- **Stop Reasons**: `{'compiled_valid': 14, 'budget_exhausted': 8}`
- **Rejected Step Reasons**: `{'mismatched_block_name': 1, 'no_compile_progress': 4, 'static_progress_unverified': 10, 'out_of_scope_modification': 4, 'unauthorized_sibling_declaration': 1, 'unterminated_package_statement': 2}`

| Model | Pairs | Recovered Valid | New HTTP | OOS/Proto Rejects | Response Models |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `dashscope/deepseek-v4.1-flash` | 2 | **2/2 (100.0%)** | 2 | 0 | `deepseek-v4.1-flash-1017` |
| `moonshot/kimi-k3.1-pro` | 6 | **4/6 (66.7%)** | 9 | 0 | `kimi-k3.1-pro` |
| `qwen4-max` | 10 | **6/10 (60.0%)** | 20 | 5 | `qwen4-max` |
| `zhipu/glm-5.4` | 4 | **2/4 (50.0%)** | 6 | 0 | `glm-5.4` |

| Model | Sample | Arm | Prior/Rem | Plan Status | New HTTP | Recovered | Stop Reason |
| :--- | :--- | :--- | :---: | :--- | :---: | :---: | :--- |
| `dashscope/deepseek-v4.1-flash` | `dev_src04_030` | `staged_clustered` | 1/3 | `scoped_compatible_only` | 1 | **PASS** | `compiled_valid` |
| `dashscope/deepseek-v4.1-flash` | `dev_src04_081` | `staged_clustered` | 1/3 | `scoped_patch_ready` | 1 | **PASS** | `compiled_valid` |
| `moonshot/kimi-k3.1-pro` | `dev_src04_010` | `staged_clustered` | 3/1 | `scoped_patch_ready` | 1 | **FAIL** | `budget_exhausted` |
| `moonshot/kimi-k3.1-pro` | `dev_src04_030` | `staged_clustered` | 2/2 | `fallback_unscoped` | 2 | **PASS** | `compiled_valid` |
| `moonshot/kimi-k3.1-pro` | `dev_src04_037` | `staged_clustered` | 1/3 | `scoped_patch_ready` | 1 | **PASS** | `compiled_valid` |
| `moonshot/kimi-k3.1-pro` | `dev_src04_060` | `staged_clustered` | 1/3 | `scoped_patch_ready` | 1 | **PASS** | `compiled_valid` |
| `moonshot/kimi-k3.1-pro` | `dev_src04_081` | `staged_clustered` | 1/3 | `scoped_patch_ready` | 3 | **FAIL** | `budget_exhausted` |
| `moonshot/kimi-k3.1-pro` | `dev_src05_092` | `staged_clustered` | 1/3 | `scoped_patch_ready` | 1 | **PASS** | `compiled_valid` |
| `qwen4-max` | `dev_src04_015` | `staged_clustered` | 1/3 | `scoped_compatible_only` | 3 | **FAIL** | `budget_exhausted` |
| `qwen4-max` | `dev_src04_017` | `staged_clustered` | 1/3 | `scoped_compatible_only` | 3 | **FAIL** | `budget_exhausted` |
| `qwen4-max` | `dev_src04_024` | `staged_clustered` | 2/2 | `scoped_compatible_only` | 2 | **PASS** | `compiled_valid` |
| `qwen4-max` | `dev_src04_026` | `staged_clustered` | 1/3 | `scoped_compatible_only` | 3 | **FAIL** | `budget_exhausted` |
| `qwen4-max` | `dev_src04_030` | `staged_clustered` | 3/1 | `scoped_patch_ready` | 1 | **PASS** | `compiled_valid` |
| `qwen4-max` | `dev_src04_037` | `staged_clustered` | 2/2 | `scoped_patch_ready` | 1 | **PASS** | `compiled_valid` |
| `qwen4-max` | `dev_src04_047` | `staged_clustered` | 1/3 | `scoped_patch_ready` | 1 | **PASS** | `compiled_valid` |
| `qwen4-max` | `dev_src04_060` | `staged_clustered` | 1/3 | `scoped_patch_ready` | 1 | **PASS** | `compiled_valid` |
| `qwen4-max` | `dev_src04_062` | `staged_clustered` | 1/3 | `scoped_compatible_only` | 3 | **FAIL** | `budget_exhausted` |
| `qwen4-max` | `dev_src04_081` | `staged_clustered` | 1/3 | `scoped_patch_ready` | 2 | **PASS** | `compiled_valid` |
| `zhipu/glm-5.4` | `dev_src04_005` | `raw_flat` | 2/2 | `scoped_patch_ready` | 2 | **FAIL** | `budget_exhausted` |
| `zhipu/glm-5.4` | `dev_src04_037` | `staged_unclustered` | 2/2 | `scoped_patch_ready` | 2 | **FAIL** | `budget_exhausted` |
| `zhipu/glm-5.4` | `dev_src04_060` | `staged_clustered` | 1/3 | `scoped_patch_ready` | 1 | **PASS** | `compiled_valid` |
| `zhipu/glm-5.4` | `dev_src04_063` | `staged_clustered` | 1/3 | `scoped_patch_ready` | 1 | **PASS** | `compiled_valid` |
