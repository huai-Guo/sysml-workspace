# H2b 外部异构大模型平行盲评与 Pilot-AST 交叉核验报告（首轮原始留痕）

> **方法学口径与已知交付异常声明**：
> 1. 本次评测为**两个异构 Web 大模型对匿名 A/B 材料的平行评审**（Rater 1: ChatGPT Web；Rater 2: Gemini Web，按闭卷规程执行，但过程独立性无外部服务端签名留痕），**明确区别于人类双评**。
> 2. 样本集合为 `stage_c_controls`（原报告 1,357 候选；当前可回放 1,356、符合抽样条件 1,351、含 1,002 个独特文本三元组）的**分层抽样**（`N=38`：`trigger=2`、`decrease=12`、`masked=12`、`no_count_warning=12`）。**不可将 38 对的未加权比例外推为总体发生率、总漏检率或误拒率**。
> 3. **已知星号证据矛盾（首轮保留、不静默改写）**：仓库内自动筛查（`ASTERISK_CONSISTENCY_CHECK.json`）命中 Gemini 评分证据 **20/38 对**，经逐行复核存在字符证据差异（声称缺少星号或引用了缺星号的 `::;`、`[0..]`、`[1..]`、`doc / ... /`，而归档盲包源码中对应星号实际完整存在；其中 6 对落在 10 对宽口径共识提示内；ChatGPT 为自动筛查 0/38 零命中，不能单独保证其证据无误）。该字符级矛盾疑与评审材料交付或网页端渲染有关，仓库内未保存外部网页端实际收件快照，故尚不能唯一归因。本报告**完整保留首轮原始评分不删改**；首轮结果仅作案例发现，不用于门禁校准，后续须在带字符回读金丝雀的纯文本 `.txt` 无损交付链下重新验证。
> 4. H3 盲评数据包与映射表保持完全未触碰与密封状态。

## 1. 复现与校验指纹（原始字节 & 规范化 LF SHA-256）

| 证据文件 | 原始字节 SHA-256 (前16位) | 规范化 LF SHA-256 (前16位) |
|---|---|---|
| `blind_template_ids.csv` | `75b066be2d0527b2` | `c7f7e4d6bbc9bbcf` |
| `ratings_chatgpt.csv` | `16f74a9d8e0e8057` | `0342007205b4511d` |
| `ratings_gemini.csv` | `8fa9ea1e1fcb35a8` | `dc0d7fa6505cde30` |
| `unblinding_map_completed_h2b.json` | `9d8f012fab5aa6b1` | `ebd63297eb7a5d26` |
| `blind_pairs_h2b.tar.xz` | `caea263f93d1d027` | `caea263f93d1d027` |

复现盲评一致性命令（零外部依赖）：
```bash
python research/analysis/paired_review.py \
  research/results/phase3_thesis_agent/h2b_dual_blind_review/blind_template_ids.csv \
  research/results/phase3_thesis_agent/h2b_dual_blind_review/ratings_chatgpt.csv \
  research/results/phase3_thesis_agent/h2b_dual_blind_review/ratings_gemini.csv
```

## 2. 双评一致性与分歧分解（N = 38 对 / 152 维度判定）

| 维度 | 6 标签严格一致率 | 盲态 A/B κ | 解盲前/后 κ | 合并 `equal/NA` 后相同率 | ChatGPT 分布 (解盲后) | Gemini 分布 (解盲后) |
|---|---:|---:|---:|---:|---|---|
| `elements` | 73.7% (28/38) | **0.616** | **0.590** | 73.7% (28/38) | baseline_before:3, candidate_after:11, equal:21, mixed:3 | baseline_before:3, candidate_after:19, equal:14, mixed:2 |
| `relations` | 73.7% (28/38) | **0.644** | **0.636** | 76.3% (29/38) | baseline_before:6, candidate_after:11, equal:15, mixed:5, unknown:1 | NA:1, baseline_before:5, candidate_after:15, equal:12, mixed:5 |
| `constraints` | 76.3% (29/38) | **0.673** | **0.660** | 76.3% (29/38) | NA:7, baseline_before:1, candidate_after:8, equal:21, unknown:1 | NA:7, baseline_before:3, candidate_after:14, equal:13, mixed:1 |
| `behavior` | 73.7% (28/38) | **0.600** | **0.597** | 94.7% (36/38) | NA:16, baseline_before:2, candidate_after:6, equal:14 | NA:24, baseline_before:2, candidate_after:5, equal:6, mixed:1 |

- **明确方向对决的反向冲突**：全部 152 格中双方均明确选择 A 或 B 的共 `43` 格，其中反向冲突 **1 格（`PAIR_019` `behavior`，占明确方向格 `1/43`、占全部 `1/152 = 0.66%`）**。
- **其余分歧类型**：`directional_vs_equal_or_NA=22`，`equal_vs_NA=9`，`mixed_vs_other=5`，`unknown_vs_other=2`。

## 3. 按 H2b 分层解盲统计

> 口径定义：**宽口径潜在损失（any-reg）** = 至少 1 维评为 `baseline_before` 或 `mixed`；**严格方向退化（strict-reg）** = 至少 1 维评为 `baseline_before`；**双评明确无退化（clean-no-reg）** = 双方四维均无 `baseline_before`、`mixed` 且无 `unknown`（含 `unknown` 的对如 `PAIR_020` 单列）。注：`trigger` 层 2 例均来自同一需求 `dev_src04_010`，且仅 `PAIR_008`（宽口径 `mixed`）实际翻转了验收决定。

| 分层 (`stratum`) | 分层定义 | N | 双方报改进 | 双方宽口径退化 (含 mixed) | 双方严格退化 | 任一报退化 | 双方无退化 (不含 unknown) | 含 unknown 未报退化 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `trigger` | `content_deletion_guard` 触发（均来自 `dev_src04_010`，仅 1 例翻转决定） | 2 | 0 (0.0%) | **2 (100.0%)** | 1 (50.0%) | 2 (100.0%) | **0 (0.0%)** | 0 |
| `decrease` | 存在家族计数下降且总语句数下降（未触守卫） | 12 | 7 (58.3%) | **0 (0.0%)** | 0 (0.0%) | 0 (0.0%) | **12 (100.0%)** | 0 |
| `masked` | 存在家族计数下降但总语句数未降（增删抵消） | 12 | 6 (50.0%) | **4 (33.3%)** | 2 (16.7%) | 7 (58.3%) | **4 (33.3%)** | 1 |
| `no_count_warning` | 无指定家族计数下降（不含 `package`/`import_alias`/`other_stmt`） | 12 | 8 (66.7%) | **4 (33.3%)** | 2 (16.7%) | 6 (50.0%) | **6 (50.0%)** | 0 |

## 4. Step 3 确定性 Pilot-AST 语义条款审计（`clause_change_audit`）在 38 对上的交叉核验

- Pilot 固定版本：`0.63.1`
- 38 对中，修改前/后 Pilot 编译通过数：改前 `0/38`，改后 `17/38`；改前可判定义务 `0` / 不可判定 `218`，改后可判定义务 `18`（分布于 `10` 对）/ 不可判定 `200`。
- `clause_change_audit` 检出确定性 `loss / at_risk / gain`：`0 / 0 / 0`；`anchor_change` 名称线索变动对数：`14/38`（宽口径双评退化组 `5/10` vs 其余 `9/28`）。

### 机制解释（不可评价边界，非精度/召回率证据）

1. **不可评价原因**：在本批编译前修复候选中，由于前稿全部未通过编译（`before_valid = 0/38`，前稿全部 218 项义务记录为 `unverifiable`），缺少可判定的改前语义义务状态，确定性条款变化（`loss`/`gain`/`at_risk`）在本批**不可评价**；这里的零检出**不能**解释为精度、召回率或误报率证据。
2. **适用阶段分工**：`clause_change_audit` 需双端有效且同义务/同投影可判定，因此其主适用场景是 **`valid -> valid` 阶段（如 H3/D4 编译后语义精修）**；而在编译前修复阶段（H2b），分层样本提示旧计数守卫存在结构性语义盲区，需要与无损交付链复验及人工/独立真值结合分析。
3. **转绿样本残余风险**：在 17 对由非法转绿（`after_valid = True`）的候选对中，首轮评审有 2 对（`PAIR_010`、`PAIR_015`）双方提示潜在损失、1 对（`PAIR_013`）单方提示；基于局部 AST 的 `anchor_change` 可作人工复核线索，但不足以充当自动拒绝门槛。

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

