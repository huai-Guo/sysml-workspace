# C2 七模型主实验无调用预检报告（Offline Zero-API）

**日期**：2026-12-16 ｜ **开发主候选基座**：`controlled_v2_unclustered`（别名 `c2_candidate`） ｜ **总体状态**：`PASS`

## 1. 派生消融字段差异核对（均源自 `controlled_v2_unclustered`）

| C2 预设名 | 相对 `controlled_v2_unclustered` 唯一变更字段 | 允许配对 |
|---|---|---|
| `c2_candidate` | *(无差异，即主候选)* | 是（单因子受控） |
| `c2_clustered` | `diagnostic_mode: staged_unclustered -> staged_clustered` | 是（单因子受控） |
| `c2_d4_off` | `enable_semantic_polish: True -> False` | 是（单因子受控） |
| `c2_no_content_guard` | `enable_content_guard: True -> False` | 是（单因子受控） |
| `c2_no_pool0` | `enable_dynamic_pool0: True -> False` | 是（单因子受控） |
| `c2_no_pre_repair` | `enable_deterministic_pre_repair: True -> False` | 是（单因子受控） |
| `c2_raw_flat` | `diagnostic_mode: staged_unclustered -> raw_flat` | 是（单因子受控） |
| `c2_whole_file` | `patch_protocol: block_patch -> whole_file` | 是（单因子受控） |
| `c2_whole_file_basic` | `patch_protocol: block_patch -> whole_file`, `show_target_snippets: True -> False` | 是（与 `c2_whole_file` 配对单因子隔离定位提示，相对主候选差 2 字段） |

> **禁用旧预设直接配对警示**：`full`、`raw_flat_diag`、`no_semantic_polish` 等旧预设默认 `controlled_v2=False` 且 `diagnostic_mode='staged_clustered'`，与 `controlled_v2_unclustered` 存在多字段混杂差异，**不得直接充当新版 C2 配对组**（详细字段差见 `C2_PREFLIGHT_AUDIT.json`）。

## 2. `config.py` / `agent.py` / `run_baselines.py` 参数一致性核验

| 核验项 | `agent.py` | `run_baselines.py` | 一致性 |
|---|---|---|---|
| 7 模型温度协议（`hy4`/`kimi`=1.0，其余 0.0） | 逐模型解析 | 逐模型解析（已修复原统一 0.0 缺陷） | PASS |
| `seed` | `42` | `42` | PASS |
| `max_tokens` | `65536` | `65536` | PASS |
| `stream` | `True` | `True` | PASS |
| 验证器版本 | `Pilot 0.63.1` | `Pilot 0.63.1` | PASS |
| 预算上限 | `max_llm_calls = 4` | `max_repair_rounds + 1 = 4` | PASS |
| 旧缓存/断点复用拦截 | 独立 `<split>/<ablation>/<model>` 目录 + manifest 校验 | `is_reusable_zero_shot_record` + `is_reusable_checkpoint_record` 拒绝缺 `http_attempts` 或模型不符记录 | PASS |

## 3. 模拟客户端 + 真实 Pilot `0.63.1` 端到端预演（7 场景）

| 场景 | 结果 | 关键观测 |
|---|---|---|
| `s1_first_draft_valid_d4_off` | **PASS** | `{"passed": true, "valid": true, "http_attempts_total": 1, "stop_reason": "compiled_valid"}` |
| `s2_retry_counted_in_budget` | **PASS** | `{"passed": true, "valid": true, "http_attempts_total": 3, "stop_reason": "compiled_valid"}` |
| `s3_rejection_and_feedback` | **PASS** | `{"passed": true, "valid": true, "r2_rejected": true, "r2_reason": "no_compile_progress", "r3_saw_rejection_hint": true, "http_attempts_total": 3}` |
| `s4a_d4_polish_rollback_preserves_valid` | **PASS** | `{"passed": true, "valid": true, "d4_triggered": true, "d4_rolled_back": true, "r2_reason": "broke_valid_compilation", "http_attempts_total": 2, "stop_reason": "compiled_valid_after_polish_attempt"}` |
| `s4b_d4_polish_verified_gain_accepted` | **PASS** | `{"passed": true, "valid": true, "d4_triggered": true, "d4_accepted": true, "r2_reason": "semantic_polish_verified_coverage_gain", "http_attempts_total": 2, "stop_reason": "compiled_valid_and_audit_clean"}` |
| `s5_hard_4_request_ceiling` | **PASS** | `{"passed": true, "valid": false, "http_attempts_total": 4, "stop_reason": "transport_error_after_candidate"}` |
| `s6_legacy_zero_shot_cache_guard` | **PASS** | `{"passed": true, "rejects_missing_http_attempts": true, "rejects_full_resume_missing_http_attempts": true, "rejects_full_resume_model_mismatch": true, "accepts_explicit_http_attempts": true}` |
