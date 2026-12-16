# H3 无损双盲原子义务评审与 Pilot-AST 标定报告（21/21 完整归档）

> **方法学口径与交付链完整性声明**：
> 1. 本次评测为**两个异构 Web 大模型对匿名 A/B 纯文本 `.txt` 材料的闭卷平行评审**（Rater 1: ChatGPT Web；Rater 2: Gemini Web），**明确区别于人类双评**。两评委共享同一套已随机化题序与 A/B 朝向的无损 `.txt` 文件（`prompts_chatgpt/H3V2_001.txt`–`H3V2_021.txt`，代码严格包裹于 `~~~sysml` 围栏），每份提交均附带原始 `prompt_sha256` 与字符回读金丝雀。
> 2. **字符无损金丝雀 100% 通过**：ChatGPT **21/21**（累计回读 `948/948` 个 `*`）、Gemini **21/21**（累计回读 `948/948` 个 `*`），全部含 `::*` 通配符导入的题目均正确回读 `saw_wildcard_import_intact = true`，**输入侧 0 字符丢失**（注：Gemini 在 3 条输出文本的网页复制中存在成对 `*` 渲染剥离，但同条回复的精确 `asterisk_count` 与 `saw_wildcard_import_intact` 证明其输入侧完整读取）。
> 3. 所有 21 个 H3 真实候选（来自 12 条唯一需求：18 条双端有效已接受 + 3 条无效已回滚）严格按 **三口径分母** 分别汇报，不混用、不丢弃任何回滚样本；`H2b` 38 对无损盲包密钥保持完全未触碰与密封状态。

## 1. 复现与校验指纹（原始字节 & 规范化 LF SHA-256）

| 证据文件 | 原始字节 SHA-256 (前16位) | 规范化 LF SHA-256 (前16位) |
|---|---|---|
| `blind_template_ids.csv` | `3c72c3ea70ed48be` | `9e7f68b946404861` |
| `manifest_chatgpt.json` | `0600b7a17c562453` | `976de0228c08dc3e` |
| `ATOMIC_OBLIGATION_BANK_12REQS.json` | `d01854301a75ec4a` | `3e1b9085c8fe6ee1` |
| `ratings_chatgpt.json` | `ae973e181fe95e19` | `ac931c1a8316afc7` |
| `ratings_gemini.json` | `73b92cec0c2eea92` | `b8bba3cfec6231dc` |
| `ratings_chatgpt.csv` | `64af93bea4550205` | `109c6127968ce488` |
| `ratings_gemini.csv` | `9f74f318d41a5156` | `91911b26d75ad5d2` |
| `unblinding_map_completed_h3.json` | `9a0a6c6a85799da0` | `8a648b3a65f53d9e` |
| `blind_pairs_h3_lossless.tar.xz` | `7b23820f696dcd97` | `7b23820f696dcd97` |

## 2. 双评一致性（原子义务主终点 + 四维度次终点）

### 2.1 固定原子义务一致性（主终点，N = 118 条义务 / 236 个单侧状态格）

- **单侧状态严格一致率（`covered/missing/unknown`，N=236）**：**86.0%** (203/236)，盲态/解盲 κ = **0.706**。
- **改前→改后转移严格一致率（`gain/loss/kept_covered/stayed_missing/unknown`，N=118）**：**79.7%** (94/118)，κ = **0.683**。
- **反向转移冲突（一方判 `gain`、另一方判 `loss`）**：**0/118**。
- **转移分布**：ChatGPT `{'gain': 24, 'kept_covered': 54, 'loss': 2, 'stayed_missing': 37, 'unknown': 1}`；Gemini `{'gain': 32, 'kept_covered': 65, 'loss': 2, 'stayed_missing': 19}`。

### 2.2 四维度偏好一致性（次终点，N = 21 对 / 84 格）

| 维度 | 6 标签严格一致率 | 盲态 A/B κ | 解盲前/后 κ | ChatGPT (解盲后) | Gemini (解盲后) |
|---|---:|---:|---:|---|---|
| `elements` | 90.5% (19/21) | **0.794** | **0.790** | baseline_before:1, candidate_after:4, equal:16 | baseline_before:1, candidate_after:4, equal:14, mixed:2 |
| `relations` | 85.7% (18/21) | **0.611** | **0.618** | baseline_before:1, candidate_after:4, equal:15, mixed:1 | baseline_before:1, candidate_after:1, equal:18, mixed:1 |
| `constraints` | 90.5% (19/21) | **0.872** | **0.851** | NA:7, candidate_after:9, equal:4, mixed:1 | NA:7, candidate_after:11, equal:3 |
| `behavior` | 100.0% (21/21) | **1.000** | **1.000** | NA:9, candidate_after:6, equal:4, mixed:2 | NA:9, candidate_after:6, equal:4, mixed:2 |

- **明确方向反向冲突（A vs B 相反）**：**0/22** 明确方向格（占全部 84 格 `0/84`）。

## 3. H3 三口径分母结果汇总

| 口径分母 | N (需求数) | 双评一致纯原子增益(0损失) | 任一评委原子增益 | 双评一致原子损失/混杂 | 任一原子损失/混杂 | 双评一致4维纯改进 | 双评一致任一维退化/混杂 | 双评一致综合纯改进(0损失) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 口径1：全部生成候选（语义风险） | 21 (12) | **13/21** (61.9%) | 16/21 | **1/21** | 3/21 | **15/21** (71.4%) | **4/21** | **15/21** (71.4%) |
| 口径2a：双端有效已接受（valid→valid） | 18 (9) | **13/18** (72.2%) | 14/18 | **1/18** | 2/18 | **13/18** (72.2%) | **3/18** | **13/18** (72.2%) |
| 口径2b：无效被回滚候选（回滚拦截） | 3 (3) | **0/3** (0.0%) | 2/3 | **0/3** | 1/3 | **2/3** (66.7%) | **1/3** | **2/3** (66.7%) |
| 口径3：回滚后最终输出（净策略效应） | 21 (12) | **13/21** (61.9%) | 14/21 | **1/21** | 2/21 | **13/21** (61.9%) | **3/21** | **13/21** (61.9%) |

- **历史规则声称与独立双评对比**：历史 `H3_EVIDENCE.json` 在 18 条已接受候选上记录 `rule_only = 33` 项规则增益；独立双评在 18 条已接受候选上检出 ChatGPT `22` 项原子增益 / `2` 项原子损失，Gemini `27` 项原子增益 / `1` 项原子损失；**13/18（72.2%）**（口径 3 净效应 **13/21 = 61.9%**）获得双评一致的纯语义改进且零退化，另有 **3/18** 存在双评一致的退化或得失混杂（`H3V2_009` `dev_src04_007` 纯退化；`H3V2_019`、`H3V2_021` `dev_src04_083` 终止作用域混杂）及 `H3V2_002`（`dev_src04_018` ChatGPT 发现浮点精确等式断言冲突、Gemini 判纯改进）。

## 4. Pilot 0.63.1 `clause_change_audit` 在 `valid -> valid`（N = 18）上的标定

- **Pilot 0.63.1 编译复验**：21 对中改前有效 `21/21`，改后有效 `18/21`（18 条已接受全部双端有效，3 条被回滚候选全部改后编译失败 `after_valid = False`，确认编译门禁 3/3 有效拦截）。
- **18 对 `valid -> valid` 观测覆盖**：改前可判定投影 `11`（容器 `2` / 非容器 `9`），不可判定 `91`；改后可判定投影 `11`（容器 `2` / 非容器 `9`），不可判定 `91`。
- **`clause_change_audit` 检出事件（18 对 `valid -> valid`）**：`gain` 命中 `0/18` 对（总 `0` 项，非容器 `0` 项）、`loss` 命中 `0/18` 对、`at_risk` 命中 `0/18` 对、`anchor_change` 命中 `1/18` 对。

| 标定任务（N = 18 双端有效） | 真值定义 | TP | FP | FN | TN | Precision | Recall |
|---|---|---:|---:|---:|---:|---:|---:|
| AST gain vs 双评一致原子纯增益 | both raters net_gain_no_loss | 0 | 0 | 13 | 5 | `undefined (denominator=0)` | `0.0` |
| AST gain vs 双评一致综合纯改进 | both raters ob/4dim improved & 0 reg | 0 | 0 | 13 | 5 | `undefined (denominator=0)` | `0.0` |
| AST loss vs 双评一致退化/混杂 | both raters 4dim regressed/mixed | 0 | 0 | 3 | 15 | `undefined (denominator=0)` | `0.0` |
| AST loss|at_risk vs 任一退化/混杂 | any rater 4dim regressed/mixed | 0 | 0 | 4 | 14 | `undefined (denominator=0)` | `0.0` |

## 5. 逐需求剔除敏感性（Leave-One-Requirement-Out，12 条唯一需求）

- **口径 3（N=21 最终输出）双评一致综合纯改进率**：全集 `61.9%` （LORO 范围：`55.6%`–`66.7%`）。
- **口径 2a（N=18 双端有效）双评一致退化/混杂率**：全集 `16.7%` （LORO 范围：`6.7%`–`20.0%`；退化/混杂集中于 `dev_src04_007` 1 例与 `dev_src04_083` 2 例）。

## 6. 逐对完整解盲台账（21 / 21）

| ID | Req | Model | Bucket | Cand | `*` | CG Ob (+/−) | GM Ob (+/−) | CG 4D (E/R/C/B) | GM 4D (E/R/C/B) | AST g/l/r/a |
|---|---|---|---|---|---:|---|---|---|---|---|
| H3V2_001 | `dev_src04_076` | `zhipu/glm-5.4` | `rollback3` | `B` | 4 | `+0/-0` | `+0/-0` | `After/=/=/NA` | `After/=/=/NA` | `0/0/0/0` |
| H3V2_002 | `dev_src04_018` | `hy4` | `valid18` | `A` | 190 | `+0/-1` | `+2/-0` | `=/=/Mix/NA` | `=/=/After/NA` | `0/0/0/0` |
| H3V2_003 | `dev_src04_059` | `zhipu/glm-5.4` | `valid18` | `B` | 0 | `+4/-0` | `+4/-0` | `After/After/NA/NA` | `After/=/NA/NA` | `0/0/0/0` |
| H3V2_004 | `dev_src05_092` | `qwen4-max` | `valid18` | `B` | 166 | `+0/-0` | `+0/-0` | `=/=/After/=` | `=/=/After/=` | `0/0/0/0` |
| H3V2_005 | `dev_src04_084` | `hy4` | `valid18` | `B` | 0 | `+1/-0` | `+3/-0` | `=/=/NA/After` | `=/=/NA/After` | `0/0/0/0` |
| H3V2_006 | `dev_src04_035` | `dashscope/deepseek-v4.1-flash` | `valid18` | `B` | 56 | `+1/-0` | `+1/-0` | `=/After/After/NA` | `=/=/After/NA` | `0/0/0/0` |
| H3V2_007 | `dev_src04_074` | `doubao-seed-2.1-pro` | `valid18` | `A` | 2 | `+1/-0` | `+1/-0` | `=/=/After/=` | `=/=/After/=` | `0/0/0/0` |
| H3V2_008 | `dev_src04_018` | `dashscope/deepseek-v4.1-flash` | `valid18` | `B` | 24 | `+1/-0` | `+1/-0` | `=/=/After/NA` | `=/=/After/NA` | `0/0/0/0` |
| H3V2_009 | `dev_src04_007` | `hy4` | `valid18` | `A` | 8 | `+0/-0` | `+0/-0` | `Before/Before/NA/NA` | `Before/Before/NA/NA` | `0/0/0/0` |
| H3V2_010 | `dev_src04_084` | `dashscope/deepseek-v4.1-flash` | `valid18` | `B` | 0 | `+3/-0` | `+3/-0` | `=/=/NA/After` | `=/=/NA/After` | `0/0/0/0` |
| H3V2_011 | `dev_src04_065` | `hy4` | `rollback3` | `B` | 19 | `+0/-0` | `+3/-0` | `=/After/After/After` | `=/After/After/After` | `0/0/0/2` |
| H3V2_012 | `dev_src04_083` | `qwen4-max` | `valid18` | `A` | 122 | `+1/-0` | `+2/-0` | `After/=/NA/After` | `After/=/NA/After` | `0/0/0/0` |
| H3V2_013 | `dev_src04_074` | `dashscope/deepseek-v4.1-flash` | `valid18` | `A` | 8 | `+1/-0` | `+1/-0` | `=/=/After/=` | `=/=/After/=` | `0/0/0/0` |
| H3V2_014 | `dev_src04_074` | `hy4` | `valid18` | `A` | 6 | `+0/-0` | `+0/-0` | `=/=/=/=` | `=/=/After/=` | `0/0/0/0` |
| H3V2_015 | `dev_src04_010` | `hy4` | `valid18` | `A` | 0 | `+1/-0` | `+1/-0` | `=/=/After/NA` | `=/=/After/NA` | `0/0/0/0` |
| H3V2_016 | `dev_src04_011` | `MiniMax-M3.1-Flash` | `rollback3` | `A` | 0 | `+2/-0` | `+2/-1` | `After/Mix/NA/After` | `After/Mix/NA/After` | `0/0/0/0` |
| H3V2_017 | `dev_src04_084` | `qwen4-max` | `valid18` | `A` | 130 | `+3/-0` | `+3/-0` | `=/=/=/After` | `=/=/=/After` | `0/0/0/0` |
| H3V2_018 | `dev_src04_035` | `qwen4-max` | `valid18` | `A` | 209 | `+1/-0` | `+1/-0` | `=/After/After/NA` | `=/=/After/NA` | `0/0/0/0` |
| H3V2_019 | `dev_src04_083` | `dashscope/deepseek-v4.1-flash` | `valid18` | `A` | 4 | `+2/-1` | `+1/-1` | `=/=/=/Mix` | `Mix/=/=/Mix` | `0/0/0/0` |
| H3V2_020 | `dev_src04_010` | `dashscope/deepseek-v4.1-flash` | `valid18` | `A` | 0 | `+1/-0` | `+1/-0` | `=/=/After/NA` | `=/=/After/NA` | `0/0/0/0` |
| H3V2_021 | `dev_src04_083` | `hy4` | `valid18` | `B` | 0 | `+1/-0` | `+2/-0` | `=/=/NA/Mix` | `Mix/=/NA/Mix` | `0/0/0/1` |

