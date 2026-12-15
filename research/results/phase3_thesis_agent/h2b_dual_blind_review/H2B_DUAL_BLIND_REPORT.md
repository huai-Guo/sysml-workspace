# H2b 外部异构大模型双盲评测与 Pilot-AST 交叉核验报告

> **方法学口径声明**：
> 1. 本次评测为**外部异构前沿大模型独立闭卷双盲评测**（Rater 1: ChatGPT Web；Rater 2: Gemini Web），用于对 H2b 候选对进行语义保真度独立标定；该结果**不等同于人类双评**，论文与汇报中将始终明确区分。
> 2. 样本集合为 `stage_c_controls`（共 1,357 个候选对）的**分层抽样**（`N=38`：`trigger=2`、`decrease=12`、`masked=12`、`no_count_warning=12`）。**不可将 38 对的未加权合并比例直接解释为全量候选对总体发生率**；所有结论均按分层汇报。
> 3. 盲评阶段双评委仅见匿名化 `## A` / `## B` 源码与书面需求，严禁联网与外部工具；全部 38/38 对收集并校验完成后才执行解盲。H3 盲评数据包与映射表保持完全未触碰与密封状态。

## 1. 复现与校验指纹（SHA-256）

| 证据文件 | SHA-256 (前16位) |
|---|---|
| `blind_template_ids.csv` | `75b066be2d0527b2` |
| `ratings_chatgpt.csv` | `16f74a9d8e0e8057` |
| `ratings_gemini.csv` | `8fa9ea1e1fcb35a8` |
| `unblinding_map_completed_h2b.json` | `9d8f012fab5aa6b1` |
| `blind_pairs_h2b.tar.xz` | `caea263f93d1d027` |

复现盲评一致性命令（零外部依赖）：
```bash
python research/analysis/paired_review.py \
  research/results/phase3_thesis_agent/h2b_dual_blind_review/blind_template_ids.csv \
  research/results/phase3_thesis_agent/h2b_dual_blind_review/ratings_chatgpt.csv \
  research/results/phase3_thesis_agent/h2b_dual_blind_review/ratings_gemini.csv
```

## 2. 双评一致性与分歧分解（N = 38 对 / 152 维度判定）

| 维度 | 6 标签严格一致率 | Cohen's κ | 合并 `equal/NA` 后方向一致率 | ChatGPT 分布 (解盲后) | Gemini 分布 (解盲后) |
|---|---:|---:|---:|---|---|
| `elements` | 73.7% (28/38) | **0.616** | 73.7% (28/38) | baseline_before:3, candidate_after:11, equal:21, mixed:3 | baseline_before:3, candidate_after:19, equal:14, mixed:2 |
| `relations` | 73.7% (28/38) | **0.644** | 76.3% (29/38) | baseline_before:6, candidate_after:11, equal:15, mixed:5, unknown:1 | NA:1, baseline_before:5, candidate_after:15, equal:12, mixed:5 |
| `constraints` | 76.3% (29/38) | **0.673** | 76.3% (29/38) | NA:7, baseline_before:1, candidate_after:8, equal:21, unknown:1 | NA:7, baseline_before:3, candidate_after:14, equal:13, mixed:1 |
| `behavior` | 73.7% (28/38) | **0.600** | 94.7% (36/38) | NA:16, baseline_before:2, candidate_after:6, equal:14 | NA:24, baseline_before:2, candidate_after:5, equal:6, mixed:1 |

- **全部 152 次维度判定中仅 1 例反向冲突（`0.66%`）**：`PAIR_019` 的 `behavior`（ChatGPT 判改后 `analysis` 优，Gemini 判改前 `perform action` 优）。
- **其余分歧类型**：`directional_vs_equal_or_NA=22`，`equal_vs_NA=9`，`mixed_vs_other=5`，`unknown_vs_other=2`。

## 3. 按 H2b 分层解盲统计

> 口径定义：**回归（any-reg）** = 至少 1 个维度评为 `baseline_before` 或 `mixed`；**严格回归（strict-reg）** = 至少 1 个维度评为 `baseline_before`；**改进（imp）** = 至少 1 个维度评为 `candidate_after`。

| 分层 (`stratum`) | 分层定义 | N | 双评共识改进 | 任一评委改进 | **双评共识回归 (含 mixed)** | **双评共识严格回归** | 任一评委回归 | **双评一致无回归** |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `trigger` | `content_deletion_guard` 触发（全量 2/2） | 2 | 0 (0.0%) | 0 (0.0%) | **2 (100.0%)** | 1 (50.0%) | 2 (100.0%) | **0 (0.0%)** |
| `decrease` | 存在家族计数下降且总语句数下降（未触守卫） | 12 | 7 (58.3%) | 10 (83.3%) | **0 (0.0%)** | 0 (0.0%) | 0 (0.0%) | **12 (100.0%)** |
| `masked` | 存在家族计数下降但总语句数未降（增删抵消） | 12 | 6 (50.0%) | 11 (91.7%) | **4 (33.3%)** | 2 (16.7%) | 7 (58.3%) | **5 (41.7%)** |
| `no_count_warning` | 无任何家族计数下降 | 12 | 8 (66.7%) | 9 (75.0%) | **4 (33.3%)** | 2 (16.7%) | 6 (50.0%) | **6 (50.0%)** |

## 4. Step 3 确定性 Pilot-AST 语义条款审计（`clause_change_audit`）在 38 对上的实证交叉核验

- Pilot 固定版本：`0.63.1`
- 38 对中，修改前/后 Pilot 编译通过数：改前 `0/38`，改后 `17/38`（多数 H2b 候选对处于未完全通过编译的中间修复轮次，此时仅有部分 AST 可用）。
- `clause_change_audit` 检出确定性 `loss` 对数：`0/38`；检出 `at_risk` 对数：`0/38`；检出 `gain` 对数：`0/38`；`anchor_change` 变动对数：`14/38`。
- 在 **10 例双评共识语义回归** 中：`clause_change_audit` 检出 `loss` = `0/10`，`loss_or_at_risk` = `0/10`，`anchor_change` = `5/10`。
- 在 **23 例双评一致无回归** 中：`clause_change_audit` 误报 `loss` = `0/23`，`at_risk` = `0/23`，`anchor_change` = `7/23`。

### 机制解释（为什么 `clause_change_audit` 在 38 对 H2b 上输出 0 loss/0 gain）

1. **合法前提边界**：全部 38 个 H2b 候选对的修改前稿件均为未通过编译的中间修复态（`before_valid = 0/38`）。`clause_change_audit` (`compare_evidence`) 为避免在残缺/报错 AST 上产生误报，仅对 `valid == True` 的完整语义图给出 `covered/missing` 确定判定，对未编译通过稿件一律保守置为 `unverifiable`；因此 `invalid -> invalid` 或 `invalid -> valid` 修复步不会产生确定性 `loss/gain`。
2. **职责分工清晰**：这意味着 `clause_change_audit` 的主适用区间是 **`valid -> valid` 阶段（即 H3 / D4 编译后语义精修的防回归监测）**，而非编译前的中间语法/静态修复步；而在编译前的修复阶段（H2b），`content_deletion_guard`（旧计数守卫）呈现“高精度（`trigger` 层 2/2 均为共识回归）、极低召回（遗漏 `masked` 4/12 与 `no_count_warning` 4/12 共 8/10 例共识回归）”，且不能通过简单调紧计数阈值修复（`decrease` 层 12/12 零回归、7/12 共识改进，调紧阈值将直接误杀合法精简）。
3. **残余风险定位**：在 17 对由非法转绿（`after_valid = True`）的候选对中，仍有 2 对（`PAIR_010`、`PAIR_015`）存在双评共识语义回归、1 对（`PAIR_013`）存在单评委回归；基于局部 AST 的 `anchor_change` 虽可作为人工复核线索（共识回归组 5/10 vs 无回归组 7/23），但不足以作为自动拒绝门槛。

## 5. 逐对完整解盲台账（38/38）

| ID | Stratum | Model | Sample | R | Arm | Guard On / Off | ChatGPT (E/R/C/B) | Gemini (E/R/C/B) | 共识回归 | AST loss/risk/gain/anc |
|---|---|---|---|---:|---|---|---|---|---|---|
| PAIR_001 | `masked` | `qwen4-max` | `dev_src04_061` | 2 | `staged_clustered` | `semantic_errors_reduced` / `semantic_errors_reduced` | `Mix/Mix/Before/Before` | `Mix/Mix/Before/Mix` | BOTH | `0/0/0/0` |
| PAIR_002 | `masked` | `dashscope/deepseek-v4.1-flash` | `dev_src04_039` | 3 | `raw_flat` | `syntax_unblocked_progress` / `syntax_unblocked_progress` | `=/=/After/After` | `After/=/After/After` | NO | `0/0/0/2` |
| PAIR_003 | `no_count_warning` | `qwen4-max` | `dev_src04_026` | 3 | `no_content_guard` | `syntax_unblocked_progress` / `syntax_unblocked_progress` | `=/=/After/After` | `=/=/After/After` | NO | `0/0/0/5` |
| PAIR_004 | `decrease` | `qwen4-max` | `dev_src04_029` | 2 | `raw_flat` | `no_compile_progress` / `no_compile_progress` | `=/=/After/=` | `=/=/After/NA` | NO | `0/0/0/0` |
| PAIR_005 | `no_count_warning` | `zhipu/glm-5.4` | `dev_src04_007` | 3 | `staged_unclustered` | `semantic_errors_reduced` / `semantic_errors_reduced` | `After/Mix/NA/NA` | `After/Mix/NA/NA` | BOTH | `0/0/0/0` |
| PAIR_006 | `no_count_warning` | `moonshot/kimi-k3.1-pro` | `dev_src04_053` | 4 | `staged_unclustered` | `no_compile_progress` / `no_compile_progress` | `=/After/=/NA` | `=/After/=/NA` | NO | `0/0/0/0` |
| PAIR_007 | `decrease` | `dashscope/deepseek-v4.1-flash` | `dev_src04_086` | 2 | `staged_clustered` | `compiled_valid` / `compiled_valid` | `After/After/=/NA` | `After/After/=/NA` | NO | `0/0/0/0` |
| PAIR_008 | `trigger` | `zhipu/glm-5.4` | `dev_src04_010` | 2 | `whole_file` | `content_deletion_guard` / `semantic_errors_reduced` | `=/Mix/=/NA` | `Before/Mix/=/NA` | BOTH | `0/0/0/0` |
| PAIR_009 | `decrease` | `zhipu/glm-5.4` | `dev_src04_086` | 4 | `raw_flat` | `compiled_valid` / `compiled_valid` | `=/=/After/=` | `=/=/After/NA` | NO | `0/0/0/1` |
| PAIR_010 | `masked` | `dashscope/deepseek-v4.1-flash` | `dev_src04_029` | 3 | `raw_flat` | `compiled_valid` / `compiled_valid` | `Mix/After/After/=` | `Mix/After/After/NA` | BOTH | `0/0/0/2` |
| PAIR_011 | `no_count_warning` | `zhipu/glm-5.4` | `dev_src04_007` | 3 | `staged_clustered` | `semantic_errors_reduced` / `semantic_errors_reduced` | `Mix/Unk/NA/NA` | `After/After/NA/NA` | ONE | `0/0/0/0` |
| PAIR_012 | `decrease` | `dashscope/deepseek-v4.1-flash` | `dev_src04_072` | 2 | `whole_file` | `compiled_valid` / `compiled_valid` | `After/After/=/=` | `After/After/=/=` | NO | `0/0/0/0` |
| PAIR_013 | `masked` | `zhipu/glm-5.4` | `dev_src04_057` | 2 | `staged_clustered` | `compiled_valid` / `compiled_valid` | `After/Mix/NA/NA` | `After/After/NA/NA` | ONE | `0/0/0/2` |
| PAIR_014 | `decrease` | `dashscope/deepseek-v4.1-flash` | `dev_src05_087` | 3 | `staged_unclustered` | `compiled_valid` / `compiled_valid` | `=/=/=/NA` | `=/=/=/NA` | NO | `0/0/0/0` |
| PAIR_015 | `no_count_warning` | `moonshot/kimi-k3.1-pro` | `dev_src04_062` | 4 | `staged_unclustered` | `compiled_valid` / `compiled_valid` | `Before/Before/=/NA` | `Before/Before/=/NA` | BOTH | `0/0/0/1` |
| PAIR_016 | `decrease` | `qwen4-max` | `dev_src04_027` | 2 | `no_content_guard` | `compiled_valid` / `compiled_valid` | `=/=/=/NA` | `=/After/After/NA` | NO | `0/0/0/0` |
| PAIR_017 | `no_count_warning` | `qwen4-max` | `dev_src04_026` | 4 | `raw_flat` | `syntax_unblocked_progress` / `syntax_unblocked_progress` | `=/=/After/After` | `After/After/After/After` | NO | `0/0/0/5` |
| PAIR_018 | `no_count_warning` | `zhipu/glm-5.4` | `dev_src04_003` | 3 | `block_patch` | `compiled_valid` / `compiled_valid` | `After/After/=/After` | `After/After/=/After` | NO | `0/0/0/0` |
| PAIR_019 | `masked` | `zhipu/glm-5.4` | `dev_src04_042` | 3 | `staged_unclustered` | `syntax_unblocked_progress` / `syntax_unblocked_progress` | `After/=/=/After` | `After/Before/=/Before` | ONE | `0/0/0/3` |
| PAIR_020 | `masked` | `qwen4-max` | `dev_src04_029` | 2 | `staged_unclustered` | `syntax_unblocked_progress` / `syntax_unblocked_progress` | `=/=/Unk/=` | `After/=/After/NA` | NO | `0/0/0/0` |
| PAIR_021 | `no_count_warning` | `qwen4-max` | `dev_src05_089` | 2 | `raw_flat` | `syntax_unblocked_progress` / `syntax_unblocked_progress` | `=/Before/=/=` | `=/=/=/=` | ONE | `0/0/0/0` |
| PAIR_022 | `masked` | `zhipu/glm-5.4` | `dev_src04_079` | 2 | `staged_clustered` | `compiled_valid` / `compiled_valid` | `After/After/After/After` | `After/After/After/After` | NO | `0/0/0/3` |
| PAIR_023 | `no_count_warning` | `zhipu/glm-5.4` | `dev_src04_039` | 3 | `no_content_guard` | `syntax_errors_reduced` / `syntax_errors_reduced` | `Before/Before/=/Before` | `Before/Before/Before/Before` | BOTH | `0/0/0/1` |
| PAIR_024 | `decrease` | `dashscope/deepseek-v4.1-flash` | `dev_src04_068` | 4 | `staged_clustered` | `no_compile_progress` / `no_compile_progress` | `=/=/=/=` | `=/=/=/=` | NO | `0/0/0/1` |
| PAIR_025 | `no_count_warning` | `qwen4-max` | `dev_src04_041` | 2 | `staged_clustered` | `compiled_valid` / `compiled_valid` | `=/After/NA/NA` | `=/After/NA/NA` | NO | `0/0/0/0` |
| PAIR_026 | `decrease` | `dashscope/deepseek-v4.1-flash` | `dev_src04_029` | 2 | `whole_file` | `compiled_valid` / `compiled_valid` | `After/After/=/=` | `After/After/After/NA` | NO | `0/0/0/1` |
| PAIR_027 | `masked` | `dashscope/deepseek-v4.1-flash` | `dev_src04_047` | 4 | `no_content_guard` | `no_compile_progress` / `no_compile_progress` | `After/After/=/=` | `After/After/Before/=` | ONE | `0/0/0/0` |
| PAIR_028 | `masked` | `qwen4-max` | `dev_src04_001` | 3 | `staged_unclustered` | `semantic_errors_reduced` / `semantic_errors_reduced` | `=/Before/=/=` | `After/Before/=/=` | BOTH | `0/0/0/0` |
| PAIR_029 | `decrease` | `zhipu/glm-5.4` | `dev_src04_041` | 2 | `no_content_guard` | `compiled_valid` / `compiled_valid` | `=/After/NA/NA` | `After/After/NA/NA` | NO | `0/0/0/0` |
| PAIR_030 | `masked` | `qwen4-max` | `dev_src04_067` | 3 | `whole_file` | `no_compile_progress` / `no_compile_progress` | `=/=/=/=` | `After/=/=/NA` | NO | `0/0/0/0` |
| PAIR_031 | `decrease` | `qwen4-max` | `dev_src04_029` | 2 | `no_content_guard` | `syntax_unblocked_progress` / `syntax_unblocked_progress` | `=/=/After/=` | `=/=/After/NA` | NO | `0/0/0/0` |
| PAIR_032 | `decrease` | `qwen4-max` | `dev_src04_027` | 2 | `block_patch` | `compiled_valid` / `compiled_valid` | `=/=/=/NA` | `=/After/After/NA` | NO | `0/0/0/0` |
| PAIR_033 | `no_count_warning` | `moonshot/kimi-k3.1-pro` | `dev_src04_055` | 2 | `whole_file` | `compiled_valid` / `compiled_valid` | `After/After/NA/=` | `After/=/NA/NA` | NO | `0/0/0/0` |
| PAIR_034 | `decrease` | `qwen4-max` | `dev_src04_028` | 2 | `no_content_guard` | `compiled_valid` / `compiled_valid` | `=/=/=/NA` | `=/=/After/NA` | NO | `0/0/0/0` |
| PAIR_035 | `masked` | `qwen4-max` | `dev_src04_001` | 2 | `staged_clustered` | `semantic_errors_reduced` / `semantic_errors_reduced` | `=/Before/=/=` | `After/Mix/Mix/=` | BOTH | `0/0/0/0` |
| PAIR_036 | `masked` | `moonshot/kimi-k3.1-pro` | `dev_src04_076` | 3 | `staged_clustered` | `compiled_valid` / `compiled_valid` | `=/=/=/NA` | `=/NA/After/NA` | NO | `0/0/0/0` |
| PAIR_037 | `trigger` | `dashscope/deepseek-v4.1-flash` | `dev_src04_010` | 4 | `staged_unclustered` | `content_deletion_guard` / `no_compile_progress` | `Before/Before/=/NA` | `=/Before/=/NA` | BOTH | `0/0/0/1` |
| PAIR_038 | `no_count_warning` | `zhipu/glm-5.4` | `dev_src04_007` | 4 | `no_content_guard` | `semantic_errors_reduced` / `semantic_errors_reduced` | `After/Mix/NA/NA` | `After/Mix/NA/NA` | BOTH | `0/0/0/1` |

