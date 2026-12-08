# 七模型纯原生 65K 开发集基线重分析与研究设计审阅报告

- **日期**：2026-12-07（外审复核修正版 v2，已对齐新版抽取器重跑后的 `MiniMax-M3.1-Flash` 四基线与全部 5 项外审决策）
- **报告定位**：供外部同行 / 导师 / ChatGPT 独立核查的**零历史残留基准报告**。所有旧版 3 模型 / 6 模型 / 32K 混合数据、过时中间产物与早期报告均已从工作区物理删除，本报告全部数字、统计检验与实证结论**100% 重新算自当前 7 模型纯原生 `65,536` 流式开发集基线**。
- **数据隔离红线**：本报告全部定量结论严格来自开发诊断集 `split1_dev_diag`（75 条独立需求，0 外部泄漏）；`split1_dev_val`（19 条）、`Split 2A`（118 条）与 `Split 2B`（30 条）持续严格封存，自动化测试通过 `-p research.analysis.rq1_pytest_guard` 硬拦截任何访问。
- **验证器版本**：固定 OMG SysML v2 Pilot `0.63.1`（`2026-09.1`）。

---

## 零、旧数据清理确认、外审修正与当前数据纯度审计（可独立复验）

### 0.1 已彻底删除的旧版本残留与外审闭环更新
- 已删除：`research/results/phase2_split1_diag/dashscope__kimi-k3.1-pro/`（旧 DashScope 代理 Kimi 数据，替换为官方直连 `moonshot/kimi-k3.1-pro`）、历史 `782` 条 `32,768` / 混合轨迹、旧 3 模型 `phase3_dev_diag/` 与 `interim/phase3_evidence/` 及过时旧报告/脚本；
- **外审决策闭环（MiniMax 抽取器对齐）**：已使用与 `ThesisAgent` 完全一致的加固抽取器（[prompts.py:180](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/eval/prompts.py#L180)，剥离 `<think>` + 行首锚定围栏状态机）完整重跑 `MiniMax-M3.1-Flash` 全部 4 个基线（`zero_shot`、`few_shot`、`cot`、`vanilla_gcr`，共 `300/300` 轨迹，`0` API 错误；`vanilla_gcr` 从同次运行的新 `zero_shot` 首轮起步，彻底消除新旧抽取器口径差异）。同步在 [llm_client.py](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/eval/llm_client.py) 补入 `HTTP 529 overloaded_error` 瞬时重试。

### 0.2 当前 2,100 条轨迹纯度核验（`test_load_inputs_uses_seven_pinned_pure_65k_single_snapshot_models` 自动化强断言）
- **规模与轮次复用透明披露**：`7 模型 × 4 基线 × 75 题 = 2,100 条轨迹`，共 **`3,124` 条轮次记录**。其中 **`525`** 条 `vanilla_gcr` 首轮记录直接复用对应 `zero_shot` 的输出与验证结果，扣除复用后包含 **`2,599` 条独立调用结果记录**。同理，全部 `2,504` 条失败轮次记录中包含 **`440`** 条复用的失败首轮，对应 **`2,064` 条独立失败调用记录**；
- **客户端请求上限与模型标签纯度**：全部 **`3,124 / 3,124`（100.0%）** 轮次记录均满足客户端请求上限统一为 `max_tokens = 65536`、`stream = true`、`seed = 42`、`api_error = None`（`0` 历史 32K 轮次）；模型身份按日志中的返回标签（`response_model`）披露，每个配置严格对应单一返回标签；
- **温度协议透明披露**：`moonshot/kimi-k3.1-pro` 与 `hy4` 使用思考模型官方推荐 `temperature = 1.0`（此前实测 `hy4` 在 `temp = 0.0` 下 `24/24` 全撞 65K 思考死循环且 `output_tokens = 0`，开至 `1.0` 后恢复正常）；其余 5 家模型（`qwen4-max`、`dashscope/deepseek-v4.1-flash`、`zhipu/glm-5.4`、`doubao-seed-2.1-pro`、`MiniMax-M3.1-Flash`）为 `temperature = 0.0`。同模型内 `ThesisAgent` 与基线严格同题、同推理配置配对；跨模型排名按各自配置下的结果解释。[SUMMARY.md](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/results/phase2_split1_diag/SUMMARY.md) 头部已直接从 JSONL 实测汇总 `observed_temperatures_by_model` 与 `observed_max_tokens_by_model`。
- **核心规范产物 SHA-256（前 16 位）**：
  - `1ab589ba36a4f9d6` · `research/results/phase2_split1_diag/SUMMARY.json`
  - `f4edc5f38ef40542` · `research/results/phase2_split1_diag/ERROR_ANALYSIS.json`
  - `7681dde7284c2e3d` · `research/results/rq1_open_coding/CAUSAL_TRIAGE_REPORT.json`
  - `377c9d8337086704` · `research/results/rq1_open_coding/GCR_CENSUS.json`
  - `714f640ce60ee989` · `research/results/rq1_open_coding/GCR_SOURCE_AUDIT.json`

---

## 一、7 模型纯原生 65K 全量定量全景（`split1_dev_diag`, $N=75$）

### 1.1 主结果总表（按 `vanilla_gcr` `CSR@4` 降序）

| 排名 | 模型（日志返回标签） | 温度 | `zero_shot` (`CSR@1`) | `few_shot` (`CSR@1`) | `cot` (`CSR@1`) | `vanilla_gcr` (`CSR@4`) | `AnyTrunc%` (`vanilla_gcr`) | `Regress%` | `Del2Pass%` | `Ent-F1` (`vanilla_gcr`) | `Rel-F1` (`vanilla_gcr`) | `Val-Ent-F1` | 均值耗时 (`vanilla_gcr`) |
| :-: | :--- | :-: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | **`moonshot/kimi-k3.1-pro`** (`kimi-k3.1-pro`) | `1.0` | 28.0% (21) | 40.0% (30) | 20.0% (15) | **85.3% (64)** | **0.0%** | 14.7% | **5.3%** | **0.619** | **0.484** | 0.726 | 551s |
| 2 | **`qwen4-max`** (`qwen4-max`) | `0.0` | **33.3% (25)** | 33.3% (25) | **21.3% (16)** | **82.7% (62)** | 2.7% | **4.0%** | 14.7% | 0.507 | 0.411 | 0.613 | 404s |
| 3 | **`dashscope/deepseek-v4.1-flash`** (`deepseek-v4.1-flash-1017`) | `0.0` | 12.0% (9) | **42.7% (32)** | 10.7% (8) | **72.0% (54)** | **0.0%** | 18.7% | 10.7% | 0.478 | 0.354 | 0.664 | **251s** |
| 4 | **`hy4`** (`hy4`) | `1.0` | 13.3% (10) | 18.7% (14) | 5.3% (4) | **65.3% (49)** | **22.7%** | 25.3% | 8.0% | 0.413 | 0.332 | 0.632 | 2,442s |
| 5 | **`zhipu/glm-5.4`** (`glm-5.4`) | `0.0` | 13.3% (10) | 24.0% (18) | 18.7% (14) | **57.3% (43)** | 14.7% | 26.7% | 13.3% | 0.378 | 0.287 | 0.660 | 1,172s |
| 6 | **`MiniMax-M3.1-Flash`** (`MiniMax-M3.1-Flash`) | `0.0` | 6.7% (5) | 14.7% (11) | 9.3% (7) | **36.0% (27)** | 5.3% | 36.0% | 8.0% | 0.218 | 0.160 | 0.605 | 894s |
| 7 | **`doubao-seed-2.1-pro`** (`doubao-seed-2-1-pro-260915`) | `0.0` | 6.7% (5) | 16.0% (12) | 8.0% (6) | **32.0% (24)** | **0.0%** | **38.7%** | 8.0% | 0.235 | 0.187 | **0.736** | 1,923s |

> 注：对齐新版抽取器重跑后，`MiniMax-M3.1-Flash` 的 `zero_shot` 从 `1/75 (1.3%)` 升至 `5/75 (6.7%)`，`vanilla_gcr` 从 `21/75 (28.0%)` 升至 **`27/75 (36.0%)`**（`+8.0 pp`，超越豆包 `32.0%`）；其 `vanilla_gcr` 第 2–4 轮及全部末轮均含 `0` 条反引号污染（仅首轮复用自 `zero_shot` 的 6 条因模型自身输出未闭合思考/围栏残留反引号），且现已与 `ThesisAgent` 共享完全相同的抽取代码版本。

### 1.2 逐轮收敛轨迹与 7 模型并集上限

| 模型 | `CSR@1` | `CSR@2` | `CSR@3` | `CSR@4` | 各轮语法阻塞比例 (`R1 / R2 / R3 / R4`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `moonshot/kimi-k3.1-pro` | 28.0% (21) | 57.3% (43) | 76.0% (57) | **85.3% (64)** | `38/75` · `15/54` · `10/32` · `5/18` |
| `qwen4-max` | 33.3% (25) | 68.0% (51) | 81.3% (61) | **82.7% (62)** | `29/75` · `14/50` · `7/24` · `7/14` |
| `dashscope/deepseek-v4.1-flash` | 12.0% (9) | 38.7% (29) | 57.3% (43) | **72.0% (54)** | `54/75` · `37/66` · `24/46` · `15/32` |
| `hy4` | 13.3% (10) | 34.7% (26) | 54.7% (41) | **65.3% (49)** | `58/75` · `38/65` · `25/49` · `18/34` |
| `zhipu/glm-5.4` | 13.3% (10) | 29.3% (22) | 41.3% (31) | **57.3% (43)** | `55/75` · `41/65` · `31/53` · `21/44` |
| `MiniMax-M3.1-Flash` | 6.7% (5) | 14.7% (11) | 25.3% (19) | **36.0% (27)** | `59/75` · `57/70` · `48/64` · `41/56` |
| `doubao-seed-2.1-pro` | 6.7% (5) | 16.0% (12) | 26.7% (20) | **32.0% (24)** | `64/75` · `57/70` · `49/63` · `44/55` |

- **7 模型事后并集通过率**：**`73 / 75`（97.3%）**；7 家共同通过 `12 / 75`；全员未解仅剩 **2 题**：`dev_src04_008`（`Association Examples/ProductSelection_UnownedEnds.sysml`, complex）与 `dev_src04_061`（`Simple Tests/PartTest.sysml`, complex）。

### 1.3 难度与子集分层（`simple=7 / medium=36 / complex=32`；`engineering_system=47 / grammar_stress_test=28`）

| 模型 | `simple` (`N=7`) `ZS / FS / GCR` | `medium` (`N=36`) `ZS / FS / GCR` | `complex` (`N=32`) `ZS / FS / GCR` | `engineering` (`N=47`) `ZS / FS / GCR` | `grammar_stress` (`N=28`) `ZS / FS / GCR` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `moonshot/kimi-k3.1-pro` | `7 / 7 / 7 (100%)` | `10 / 15 / 30 (83%)` | `4 / 8 / 27 (84%)` | `12 / 19 / 40 (85%)` | `9 / 11 / 24 (86%)` |
| `qwen4-max` | `5 / 6 / 7 (100%)` | `13 / 13 / 33 (92%)` | `7 / 6 / 22 (69%)` | `14 / 16 / 39 (83%)` | `11 / 9 / 23 (82%)` |
| `dashscope/deepseek-v4.1-flash` | `5 / 7 / 6 (86%)` | `2 / 13 / 27 (75%)` | `2 / 12 / 21 (66%)` | `6 / 21 / 35 (74%)` | `3 / 11 / 19 (68%)` |
| `hy4` | `4 / 4 / 7 (100%)` | `4 / 7 / 26 (72%)` | `2 / 3 / 16 (50%)` | `5 / 9 / 31 (66%)` | `5 / 5 / 18 (64%)` |
| `zhipu/glm-5.4` | `4 / 4 / 6 (86%)` | `4 / 11 / 22 (61%)` | `2 / 3 / 15 (47%)` | `5 / 11 / 29 (62%)` | `5 / 7 / 14 (50%)` |
| `MiniMax-M3.1-Flash` | `1 / 3 / 5 (71%)` | `4 / 8 / 14 (39%)` | `0 / 0 / 8 (25%)` | `2 / 5 / 16 (34%)` | `3 / 6 / 11 (39%)` |
| `doubao-seed-2.1-pro` | `3 / 5 / 5 (71%)` | `2 / 6 / 11 (31%)` | `0 / 1 / 8 (25%)` | `2 / 7 / 14 (30%)` | `3 / 5 / 10 (36%)` |

### 1.4 配对精确 McNemar + 全族 Holm-21 校正（`7 模型 × 3 基线 vs zero_shot`）

- **`vanilla_gcr vs zero_shot`**：**7/7 模型全部极显著新增通过**（在同一初稿上追加最多 3 轮编译反馈带来 `+25.3 pp` 至 `+60.0 pp` 增量通过，`b = 19..45`，在 `zero_shot` 的 `85/525` 基础上累计新增 **`238`** 条通过至 **`323/525`（61.5%）**，Holm-21 $p \le 5.34 \times 10^{-5}$）。注：全部 525 条 `vanilla_gcr` 复用对应 `zero_shot` 首轮并在合法时停机，$c = 0$ 是停机规则的结构性结果，论文主报追加修复增量 `b`。
- **`cot vs zero_shot`**：**0/7 模型达到显著**（点估计 `-12.0 pp` 至 `+5.3 pp`，Holm-21 $p \in [0.375, 1.000]$），且在 `qwen4-max`（`-12.0 pp`, `b=6, c=15`）、`moonshot/kimi-k3.1-pro`（`-8.0 pp`, `b=5, c=11`）、`hy4`（`-8.0 pp`, `b=0, c=6`, 原始 $p=0.0313$, Holm `0.375`）与 `deepseek`（`-1.3 pp`）4 家模型上呈负向变化；平均推理 Token 在 **6 家模型上上升**，仅在 `hy4` 上略有下降（`38,664 -> 36,429`，但均值耗时仍从 `557s` 升至 `655s`）。
- **`few_shot vs zero_shot`**：**仅 `dashscope/deepseek-v4.1-flash` 经全族 Holm-21 校正后达显著**（`+30.7 pp`, `b=23, c=0`, Holm-21 $3.82 \times 10^{-6}$）；其余 5 家虽呈正向点估计（`+5.3 pp` 至 `+12.0 pp`，其中 Kimi 原始 $p=0.0117$ / Holm `0.152`、Doubao 原始 $p=0.0391$ / Holm `0.430`、GLM 原始 $p=0.0574$、MiniMax 原始 $p=0.146$、hy4 原始 $p=0.388$），但均未通过 Holm-21 校正。`qwen4-max` 总体持平（`33.3% vs 33.3%`，配对拆解为 `b = 8, c = 8`），该双向翻转现象支持开展动态选卡消融实验，但当前单对比本身尚无法定位变化原因。

---

## 二、基于纯新 7 模型数据的 6 项核心实证梳理

### 发现 1：语法阻塞仍是跨 7 大家族的首要编译硬瓶颈
- 单轮独立池（`1,575` 条）：失败 **`1,278 / 1,575`（81.1%）**，其中截断仅 **`28 / 1,575`（1.8%）**，**语法阻塞高达 `1,045 / 1,278`（81.8%）**（纯非截断语法阻塞 `1,018 / 1,278 = 79.7%`）。
- 全部 `2,504` 条失败轮次记录（含 `440` 条复用的失败首轮，对应 `2,064` 条独立失败调用）共产生 **`71,871`** 条 Pilot `0.63.1` 报错（`113` 类归一化模式），首位即语法错 `no viable alternative at input '<ID>'`（`14,586` 次），其次为类型/属性/特征/元素引用解析与定义-用法契约错（`Couldn't resolve reference to Type` `11,212` 次、`An attribute must be typed by attribute definitions` `10,247` 次、`Couldn't resolve reference to Feature` `5,541` 次、`Couldn't resolve reference to Element` `5,292` 次、`A usage must be typed by definitions` `5,218` 次）。
- 即便经过 4 轮 `vanilla_gcr`，最终未通过的 `202` 条轨迹中仍有 **`151 / 202`（74.8%）** 末轮卡死于语法报错。

### 发现 2（新实证）：定向标准库补全不能盲注，门控分支须严格验证
- 在 **`1,575` 条单轮输出中有 `1,278` 条失败，其中 `131` 条触发** Pinned `0.63.1` 定向标准库导入反事实探针，净消错 **`1,067 / 4,640`（23.0%）**，直接编译通过仅 **`12 / 131`（9.2%）**（全部 `2,504` 条失败轮次记录中 `290` 条触发、直通 `24 / 290 = 8.3%`），历史回放不一致数为 **`0`**。
- **反例观测**：在单轮探针中观测到 **`3 / 131`**（全失败轮次 **`6 / 290`**）导入探针引入了新报错——典型如 `zhipu/glm-5.4 / few_shot / dev_src04_064`，源码中用户自定义特征恰巧名为单字母 `A`、`s`，补入 `private import SI::*;` 后触发命名冲突并引入 `Cannot override a binding feature value`。
- **与当前代码分支的精确对齐**：[agent.py:104](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/thesis_agent/agent.py#L104) 中的 `_should_accept_pre_repair(before, after)` 实际按三条分支接受候选：（1）`after.valid` 且 `not before.valid`；（2）`before.syntax_errors > 0` 且 `after.syntax_errors == 0`（即使总报错未下降也接受）；（3）`not before.valid`、`after.syntax_errors <= before.syntax_errors` 且 `after.error_count < before.error_count`（允许在净减报错的同时引入新诊断）。因此，单字母 SI 单位冲突（`A`, `s`, `m`, `g`, `V`）仍是现有门控需要重点验证（并在需要时进一步收紧“不增新错误”）的案例。

### 发现 3：静态 `few_shot` 跨模型效应分化，支持开展动态选卡 `D1` 消融
- 静态 3 卡仅在 DeepSeek 上经 Holm-21 校正后显著（`+30.7 pp`），而在 `qwen4-max` 上表现为整体持平但 `8` 题转好、`8` 题转差（`b = 8, c = 8`）。该现象为检验 **`D1`（仅依据书面需求与实时报错动态检索相关 `Pool 0` 卡片 vs 静态 3 卡）**提供了直接的消融动机，真实归因由 Phase 3 受控消融实验检验。

### 发现 4：重度思考模型在纯 65K 下依然存在显著多轮截断
- 单轮截断仅 `1.8%`（`28/1,575`），但多轮 `vanilla_gcr` 中 **`hy4` 任一轮截断达 `22.7%`（`17/75`，仅 `6/17` 最终恢复）**、**`zhipu/glm-5.4` 达 `14.7%`（`11/75`，仅 `4/11` 最终恢复）**（均值推理 Token 分别达 `122,743` 与 `88,725`），`MiniMax` 为 `5.3%`（`4/75`）。
- **结论校准**：`D2`（Path A 截断紧凑恢复分支）定位为工程兜底而非主贡献，但在重度思考模型（`hy4`、`glm-5.4`）上具有明确可观测的实测检验场景，且对零截断模型（Kimi、DeepSeek、Doubao）零开销休眠。

### 发现 5：多轮修复退化的严谨统计口径（轨迹主报 + 离群披露 + 严谨三分）
1. **`RPA-Reg` 跨块诊断回归**：
   - 全 7 家合计 **`123 / 525`（23.4%）**，本地 Pilot `0.63.1` 块级回放 **`123 / 123`（100%）** 复现，共 **`805`** 个块级事件，**每轨迹中位数 `median = 2.0`**（均值 `6.54`）。
   - 分模型轨迹占比与事件分布：`qwen4-max` `3/75 (4.0%, 292 事件)`、`moonshot/kimi-k3.1-pro` `11/75 (14.7%, 45 事件)`、`deepseek` `14/75 (18.7%, 35 事件)`、`hy4` `19/75 (25.3%, 149 事件)`、`glm-5.4` `20/75 (26.7%, 74 事件)`、`MiniMax` `27/75 (36.0%, 135 事件)`、`doubao` `29/75 (38.7%, 75 事件)`。
   - **离群披露**：超大模型 `dev_src04_086` 在 `qwen4-max`（`289` 事件，占全部无语法阻塞且源码变动事件的 `267/275`）与 `hy4`（`103` 事件）两条轨迹上合计贡献 `392 / 805`（48.7%）个事件；剔除 `qwen4-max/dev_src04_086` 后，其余 `122` 条轨迹中 **`98.3%`（`507/516`）** 的事件发生时前轮存在语法阻塞（描述的是前轮存在语法阻塞，不据此直接判定物理改坏块数）。
2. **`RPA-Del` 删减通过筛查信号**：
   - 合计 **`51 / 525`（9.7%）**，与 `RPA-Reg` 重叠 `7` 条，退化筛查并集 **`167 / 525`（31.8%）**。
   - 严格按仓库分类条件（[deep_rq1_analysis.py:870](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/analysis/deep_rq1_analysis.py#L870)）重算三类：**`36 / 51`** 总数及全部 8 个关注语句族均未下降、**`7 / 51`** 源码语句清晰净减（含 `zhipu/glm-5.4 / dev_src04_004` `stmt_delta = -290`, `Ent-F1 = 0.003`；`qwen4-max / dev_src04_018` `stmt_delta = -644`, `Ent-F1 = 0.415`；`hy4 / dev_src04_015` `stmt_delta = -48`, `Ent-F1 = 0.132`）、**`8 / 51`** 混合或待定。单用实体数下降会混入 AST 粒度变化、语句族重构与极端删减，真实需求删减须对照原始需求或由独立语义评测裁定。

### 发现 6：编译通过的输出仍可与参考模型存在较大结构差异（论文第二主线）
- 在 `323` 条编译通过的 `vanilla_gcr` 输出中，**`124 / 323`（38.4%）** 与参考模型的 `Entity-F1 < 0.60`（各模型介于 Kimi `23.4%` 至 `hy4` `44.9%`；`qwen4-max` `CSR@4 = 82.7%` 排第二，但 `Val-Ent-F1 = 0.613`、`27/62 = 43.5%` 低于 `0.60`；`MiniMax` `Val-Ent-F1 = 0.605`、`11/27 = 40.7%` 低于 `0.60`）。低 AST-F1 反映的是结构差异，需求中的元素、关系与约束是否被保留，仍须结合原始需求由独立外部语义评测与人工盲审裁定。
- 规则式 `D4` 静态审阅器（`static_auditor.py`）在 `323` 条编译通过输出上的**触发率**仅为 **`9 / 323`（2.8%）**（`requirement_unformalized: 8`、`port_missing_direction: 1`；精确率与召回率无独立人工标签支撑），因此保持为显式可消融开关。

---

## 三、外审五项决策落盘与工程就绪状态

所有外审提出的前置修复项已全部落盘并通过隔离回归测试（`pytest -p research.analysis.rq1_pytest_guard`）：

| 外审决策项 | 已落盘决议与代码/数据验证 |
| :--- | :--- |
| **1. MiniMax 抽取器对齐** | 已完成 4 基线全量重跑（`300/300`，`0` API 错误，`vanilla_gcr` 从同次新 `zero_shot` 首轮起步，`CSR@4` 升至 `36.0%`），与 `ThesisAgent` 共享完全同一版本抽取器。 |
| **2. 温度协议** | 锁定 Kimi / `hy4` 使用 `1.0`、其余 5 家使用 `0.0`；同模型、同题、同推理配置配对比较，跨模型排名按各自配置解释；温度敏感性留作附录。 |
| **3. 主对比与预注册消融子集** | 主对比（`ThesisAgent` vs `vanilla_gcr`）覆盖全部 7 模型；预注册 4 模型消融子集正式锁定为 **`moonshot/kimi-k3.1-pro`、`qwen4-max`、`dashscope/deepseek-v4.1-flash`、`zhipu/glm-5.4`**（其中 GLM 提供 `14.7%` 较高截断率的观测场景）。主报每模型 `CSR@4` 配对差值与区间；跨模型汇总时因 7 模型共享 75 题，严格**按需求重采样**（$N=75$）。 |
| **4. Gemini 裁判协议修复** | 已修复 [gemini_web_sysmeval.py](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/eval/gemini_web_sysmeval.py) 与 [sysm_eval.py](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/eval/sysm_eval.py) 中外审复现的两个真实缺陷：（a）跨裁判对齐键改为 **`(model, method, sample_id)`**（多组输入缺键时直接报错，杜绝同题跨模型/方法串分）；（b）将未返回的裁判响应 **`missing_judge_n`** 与编译失败零分 **`invalid_zero_n`** 严格分离，存在缺评时标记 `run_complete = False` 且 `full_split.mean_f1 = None`。重测用于估计稳定性，需求忠实度由能看到原始需求的双人 SEQUAL 人工盲审锚定。 |
| **5. 冻结门禁与候选源码回放** | 已升级 [agent.py](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/thesis_agent/agent.py)：（a）`round_audits` 完整留存被拒/接受候选的 `candidate_extracted_ok`、`candidate_source` 与 `candidate_diagnostics`，确保“生成了多少跨块缺陷 vs 最终接受了多少”可做块级复盘；（b）续跑前校验 `model` 与 `config` 一致性，防混跑；（c）每次运行自动写出 `RUN_MANIFEST.json`，冻结配置、抽取器 SHA-256、输入分片 SHA-256、每模型温度与 Pilot 版本。 |
