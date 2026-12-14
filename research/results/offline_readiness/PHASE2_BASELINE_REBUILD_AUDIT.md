# Phase 2 Historical Baseline Rebuild & Request Budget Audit (`split1_dev_diag`)

## 1. Exact Intake & Aggregate Reconstruction

- **SHA-256 Intake**: `dev=exact`, baseline files `28/28 exact`, `0` mismatch
- **Trajectories**: **2100** (`7 models x 4 baselines x 75 unique IDs`)
- **Total Rounds**: **3124**
- **Round-1 Reuse (`vanilla_gcr` <- `zero_shot`)**: `525` exact source/latency matches (`0` explicit flags)
- **Deduplicated Unique Calls**: **2599** (historical report: `2,599`)
- **Discrepancies vs Historical `SUMMARY.json`**: **0**

## 2. Per-Model `vanilla_gcr` Verification

| Model | R1 Valid | Final Valid (CSR@4) | Rounds | Reused R1 | Explicit `http_attempts` | Retries (>1) | Max Traj HTTP | API Errs | Response Models |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `dashscope/deepseek-v4.1-flash` | 9/75 (12.0%) | **54/75 (72.0%)** | 219 | 75/75 | 0/219 | 0 | 4 | 0 | `deepseek-v4.1-flash-1017` |
| `qwen4-max` | 25/75 (33.3%) | **62/75 (82.7%)** | 163 | 75/75 | 0/163 | 0 | 4 | 0 | `qwen4-max` |
| `zhipu/glm-5.4` | 10/75 (13.3%) | **43/75 (57.3%)** | 237 | 75/75 | 0/237 | 0 | 4 | 0 | `glm-5.4` |
| `moonshot/kimi-k3.1-pro` | 21/75 (28.0%) | **64/75 (85.3%)** | 179 | 75/75 | 0/179 | 0 | 4 | 0 | `kimi-k3.1-pro` |
| `doubao-seed-2.1-pro` | 5/75 (6.7%) | **24/75 (32.0%)** | 263 | 75/75 | 0/263 | 0 | 4 | 0 | `doubao-seed-2-1-pro-260915` |
| `MiniMax-M3.1-Flash` | 5/75 (6.7%) | **27/75 (36.0%)** | 265 | 75/75 | 0/265 | 0 | 4 | 0 | `MiniMax-M3.1-Flash` |
| `hy4` | 10/75 (13.3%) | **49/75 (65.3%)** | 223 | 75/75 | 0/223 | 0 | 4 | 0 | `hy4` |

## 3. Historical H3 (21 Cases) Prior Request Budget Verification

- **All 21 prior HTTP attempts explicitly logged in raw JSONL**: `False`
- **All 21 within 4-request budget (`prior + polish <= 4`)**: `True`

> **Honest Audit Note**: Phase 2 `vanilla_gcr` JSONL records were collected before `http_attempts` was added to `llm` metadata (`0` explicit `http_attempts` fields logged per round; `0` API errors). Therefore, prior actual HTTP retry counts cannot be cryptographically proven from Phase 2 logs—they are inferred as `1` request per round, matching `OFFLINE_HANDOFF.md` Section 02 ('实际预算无证据时只进入描述表').
