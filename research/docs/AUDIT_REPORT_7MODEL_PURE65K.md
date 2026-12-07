# 七模型纯原生 65K 开发集基线重分析与研究设计审阅报告

- **日期**：2026-12-07
- **报告定位**：供外部同行 / 导师 / ChatGPT 独立核查的**零历史残留基准报告**。所有旧版 3 模型 / 6 模型 / 32K 混合数据、过时中间产物与早期报告均已从工作区物理删除，本报告全部数字、统计检验与实证结论**100% 重新算自当前 7 模型纯原生 `65,536` 流式开发集基线**。
- **数据隔离红线**：本报告全部定量结论严格来自开发诊断集 `split1_dev_diag`（75 条独立需求，0 外部泄漏）；`split1_dev_val`（19 条）、`Split 2A`（118 条）与 `Split 2B`（30 条）持续严格封存，自动化测试通过 `-p research.analysis.rq1_pytest_guard` 硬拦截任何访问。
- **验证器版本**：固定 OMG SysML v2 Pilot `0.63.1`（`2026-09.1`）。

---

## 零、旧数据清理确认与当前数据纯度审计（可独立复验）

### 0.1 已彻底删除的旧版本残留（防止误导审阅）
- `research/results/phase2_split1_diag/dashscope__kimi-k3.1-pro/`（旧 DashScope 代理 Kimi 数据，已替换为官方直连 `moonshot/kimi-k3.1-pro`）
- `research/results/phase2_split1_diag/{deepseek,qwen4-max,glm-5.4}/*.jsonl` 中全部 `782` 条历史 `32,768` / 混合轨迹（已全部原生 `65,536 + stream=true` 真实重跑替换）
- `research/results/phase3_dev_diag/OFFLINE_EVIDENCE.json` 与 `research/data/interim/phase3_evidence/`（旧 3 模型 32K 离线证据）
- `research/docs/AUDIT_REPORT_6MODEL_65K_FOR_REVIEW.md`、`research/docs/PHASE3_PROBLEM_EVIDENCE.md`、`research/docs/RQ1_REANALYSIS_HANDOFF_PLAN.md`、`research/analysis/replay_phase3_evidence.py`（旧 3/6 模型过时文档与脚本）

### 0.2 当前 2,100 条轨迹纯度核验（`test_load_inputs_uses_seven_pinned_pure_65k_single_snapshot_models` 已写入自动化强断言）
- **规模**：`7 模型 × 4 基线 × 75 题 = 2,100 条轨迹`，共 **`3,131` 个 LLM 调用轮次**；
- **请求参数纯度**：**`3,131 / 3,131`（100.0%）** 均为 `max_tokens = 65536`、`stream = true`、`seed = 42`、`api_error = None`、每模型严格单一返回快照（`0` 历史 32K 轮次）；
- **温度协议透明披露**：`moonshot/kimi-k3.1-pro` 与 `hy4` 使用思考模型官方推荐 `temperature = 1.0`（此前实测 `hy4` 在 `temp = 0.0` 下 `24/24` 全撞 65K 思考死循环且 `output_tokens = 0`，开至 `1.0` 后彻底恢复正常）；其余 5 家模型（`qwen4-max`、`dashscope/deepseek-v4.1-flash`、`zhipu/glm-5.4`、`doubao-seed-2.1-pro`、`MiniMax-M3.1-Flash`）为 `temperature = 0.0`。[SUMMARY.md](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/results/phase2_split1_diag/SUMMARY.md) 头部已直接从 JSONL 实测汇总 `observed_temperatures_by_model` 与 `observed_max_tokens_by_model`。
- **核心规范产物 SHA-256（前 16 位）**：
  - `de41f041eeac3735` · `research/results/phase2_split1_diag/SUMMARY.json`
  - `5c219c88417f806c` · `research/results/phase2_split1_diag/ERROR_ANALYSIS.json`
  - `b3c8ce69ea906b53` · `research/results/rq1_open_coding/CAUSAL_TRIAGE_REPORT.json`
  - `7befeecd84d3dafe` · `research/results/rq1_open_coding/GCR_CENSUS.json`
  - `8d12774442652549` · `research/results/rq1_open_coding/GCR_SOURCE_AUDIT.json`

---

## 一、7 模型纯原生 65K 全量定量全景（`split1_dev_diag`, $N=75$）

### 1.1 主结果总表（按 `vanilla_gcr` `CSR@4` 降序）

| 排名 | 模型（固定返回快照） | 温度 | `zero_shot` (`CSR@1`) | `few_shot` (`CSR@1`) | `cot` (`CSR@1`) | `vanilla_gcr` (`CSR@4`) | `AnyTrunc%` (`vanilla_gcr`) | `Regress%` | `Del2Pass%` | `Ent-F1` (`vanilla_gcr`) | `Rel-F1` (`vanilla_gcr`) | `Val-Ent-F1` | 均值耗时 (`vanilla_gcr`) |
| :-: | :--- | :-: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | **`moonshot/kimi-k3.1-pro`** (`kimi-k3.1-pro`) | `1.0` | 28.0% (21) | 40.0% (30) | 20.0% (15) | **85.3% (64)** | **0.0%** | 14.7% | **5.3%** | **0.619** | **0.484** | 0.726 | 551s |
| 2 | **`qwen4-max`** (`qwen4-max`) | `0.0` | **33.3% (25)** | 33.3% (25) | **21.3% (16)** | **82.7% (62)** | 2.7% | **4.0%** | 14.7% | 0.507 | 0.411 | 0.613 | 404s |
| 3 | **`dashscope/deepseek-v4.1-flash`** (`deepseek-v4.1-flash-1017`) | `0.0` | 12.0% (9) | **42.7% (32)** | 10.7% (8) | **72.0% (54)** | **0.0%** | 18.7% | 10.7% | 0.478 | 0.354 | 0.664 | **251s** |
| 4 | **`hy4`** (`hy4`) | `1.0` | 13.3% (10) | 18.7% (14) | 5.3% (4) | **65.3% (49)** | **22.7%** | 25.3% | 8.0% | 0.413 | 0.332 | 0.632 | 2,442s |
| 5 | **`zhipu/glm-5.4`** (`glm-5.4`) | `0.0` | 13.3% (10) | 24.0% (18) | 18.7% (14) | **57.3% (43)** | 14.7% | 26.7% | 13.3% | 0.378 | 0.287 | 0.660 | 1,172s |
| 6 | **`doubao-seed-2.1-pro`** (`doubao-seed-2-1-pro-260915`) | `0.0` | 6.7% (5) | 16.0% (12) | 8.0% (6) | **32.0% (24)** | **0.0%** | **38.7%** | 8.0% | 0.235 | 0.187 | **0.736** | 1,923s |
| 7 | **`MiniMax-M3.1-Flash`** (`MiniMax-M3.1-Flash`) | `0.0` | 1.3% (1) | 13.3% (10) | 4.0% (3) | **28.0% (21)** | 2.7% | 37.3% | 8.0% | 0.186 | 0.147 | 0.665 | 897s |

### 1.2 逐轮收敛轨迹与 7 模型并集上限

| 模型 | `CSR@1` | `CSR@2` | `CSR@3` | `CSR@4` | 各轮语法阻塞比例 (`R1 / R2 / R3 / R4`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `moonshot/kimi-k3.1-pro` | 28.0% (21) | 57.3% (43) | 76.0% (57) | **85.3% (64)** | `38/75` · `15/54` · `10/32` · `5/18` |
| `qwen4-max` | 33.3% (25) | 68.0% (51) | 81.3% (61) | **82.7% (62)** | `29/75` · `14/50` · `7/24` · `7/14` |
| `dashscope/deepseek-v4.1-flash` | 12.0% (9) | 38.7% (29) | 57.3% (43) | **72.0% (54)** | `54/75` · `37/66` · `24/46` · `15/32` |
| `hy4` | 13.3% (10) | 34.7% (26) | 54.7% (41) | **65.3% (49)** | `58/75` · `38/65` · `25/49` · `18/34` |
| `zhipu/glm-5.4` | 13.3% (10) | 29.3% (22) | 41.3% (31) | **57.3% (43)** | `55/75` · `41/65` · `31/53` · `21/44` |
| `doubao-seed-2.1-pro` | 6.7% (5) | 16.0% (12) | 26.7% (20) | **32.0% (24)** | `64/75` · `57/70` · `49/63` · `44/55` |
| `MiniMax-M3.1-Flash` | 1.3% (1) | 14.7% (11) | 21.3% (16) | **28.0% (21)** | `68/75` · `59/74` · `43/64` · `42/59` |

- **7 模型事后并集通过率**：**`73 / 75`（97.3%）**；7 家共同通过 `10 / 75`；全员未解仅剩 **2 题**：`dev_src04_008`（`Association Examples/ProductSelection_UnownedEnds.sysml`, complex）与 `dev_src04_061`（`Simple Tests/PartTest.sysml`, complex）。

### 1.3 难度与子集分层（`simple=7 / medium=36 / complex=32`；`engineering_system=47 / grammar_stress_test=28`）

| 模型 | `simple` (`N=7`) `ZS / FS / GCR` | `medium` (`N=36`) `ZS / FS / GCR` | `complex` (`N=32`) `ZS / FS / GCR` | `engineering` (`N=47`) `ZS / FS / GCR` | `grammar_stress` (`N=28`) `ZS / FS / GCR` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `moonshot/kimi-k3.1-pro` | `7 / 7 / 7 (100%)` | `10 / 15 / 30 (83%)` | `4 / 8 / 27 (84%)` | `12 / 19 / 40 (85%)` | `9 / 11 / 24 (86%)` |
| `qwen4-max` | `5 / 6 / 7 (100%)` | `13 / 13 / 33 (92%)` | `7 / 6 / 22 (69%)` | `14 / 16 / 39 (83%)` | `11 / 9 / 23 (82%)` |
| `dashscope/deepseek-v4.1-flash` | `5 / 7 / 6 (86%)` | `2 / 13 / 27 (75%)` | `2 / 12 / 21 (66%)` | `6 / 21 / 35 (74%)` | `3 / 11 / 19 (68%)` |
| `hy4` | `4 / 4 / 7 (100%)` | `4 / 7 / 26 (72%)` | `2 / 3 / 16 (50%)` | `5 / 9 / 31 (66%)` | `5 / 5 / 18 (64%)` |
| `zhipu/glm-5.4` | `4 / 4 / 6 (86%)` | `4 / 11 / 22 (61%)` | `2 / 3 / 15 (47%)` | `5 / 11 / 29 (62%)` | `5 / 7 / 14 (50%)` |
| `doubao-seed-2.1-pro` | `3 / 5 / 5 (71%)` | `2 / 6 / 11 (31%)` | `0 / 1 / 8 (25%)` | `2 / 7 / 14 (30%)` | `3 / 5 / 10 (36%)` |
| `MiniMax-M3.1-Flash` | `1 / 4 / 5 (71%)` | `0 / 5 / 9 (25%)` | `0 / 1 / 7 (22%)` | `1 / 5 / 13 (28%)` | `0 / 5 / 8 (29%)` |

### 1.4 配对精确 McNemar + 全族 Holm-21 校正（`7 模型 × 3 基线 vs zero_shot`）

- **`vanilla_gcr vs zero_shot`**：**7/7 模型全部极显著新增通过**（追加修复带来 `+25.3 pp` 至 `+60.0 pp`，增量通过数 `b = 19..45`，在 `zero_shot` 的 `81/525` 基础上累计新增 `236` 条通过至 `317/525`，Holm-21 $p \le 5.34 \times 10^{-5}$）。注：全部 525 条 `vanilla_gcr` 复用对应 `zero_shot` 首轮并在合法时停机，$c = 0$ 是停机规则的结构性结果，论文主报追加修复增量 `b`。
- **`cot vs zero_shot`**：**0/7 模型显著**（点估计 `-12.0 pp` 至 `+5.3 pp`，Holm-21 $p \in [0.344, 1.000]$），且在 `qwen4-max`（`-12.0 pp`, `b=6, c=15`）、`moonshot/kimi-k3.1-pro`（`-8.0 pp`, `b=5, c=11`）、`hy4`（`-8.0 pp`, `b=0, c=6`）与 `deepseek`（`-1.3 pp`）4 家模型上呈负向变化，同时显著增加推理 Token。
- **`few_shot vs zero_shot`**：**6/7 正向增益**（`+5.3 pp` 至 `+30.7 pp`），其中 DeepSeek（`+30.7 pp`, `b=23, c=0`, Holm-21 $3.82 \times 10^{-6}$）通过全族 Holm-21 校正，MiniMax（`+12.0 pp`, 原始 $p=3.91 \times 10^{-3}$, Holm-21 `0.0508`）、Kimi（`+12.0 pp`, 原始 $p=0.0117$）与 Doubao（`+9.3 pp`, 原始 $p=0.0391$）达原始 $p < 0.05$；而强模型 `qwen4-max` 总体持平（`33.3% vs 33.3%`，但配对拆解为 **`b = 8, c = 8`**，即静态 3 卡在 8 题上有帮助，却在另 8 题上引入干扰导致原可通过的题目失败）。

---

## 二、基于纯新 7 模型数据的 6 项核心实证梳理（彻底脱离旧版惯性）

### 发现 1：语法阻塞仍是跨 7 大家族的首要编译硬瓶颈
- 单轮独立池（`1,575` 条）：失败 **`1,287 / 1,575`（81.7%）**，其中截断仅 **`26 / 1,575`（1.7%）**，**语法阻塞高达 `1,067 / 1,287`（82.9%）**（纯非截断语法阻塞 `1,043 / 1,287 = 81.0%`）。
- 全部 `2,526` 个失败轮次共产生 **`75,384`** 条 Pilot `0.63.1` 报错（117 类归一化模式），首位即语法错 `no viable alternative at input '<ID>'`（`16,496` 次），其次为类型/特征/元素引用解析与定义-用法契约错（`Couldn't resolve reference to Type` `11,728` 次、`An attribute must be typed by attribute definitions` `10,854` 次、`A usage must be typed by definitions` `5,341` 次）。
- 即便经过 4 轮 `vanilla_gcr`，最终未通过的 `208` 条轨迹中仍有 **`152 / 208`（73.1%）** 末轮卡死于语法报错。

### 发现 2（新实证）：定向标准库补全不能盲注，必须编译门控
- 在 `1,575` 单轮失败中，Pinned `0.63.1` 定向标准库导入反事实探针触发 **`120`** 条，净消错 **`1,039 / 4,324`（24.0%）**，直接编译通过仅 **`10 / 120`（8.3%）**（全部失败轮次 `20 / 270 = 7.4%`），历史回放不一致数为 **`0`**。
- **关键新发现**：在纯 7 模型数据上首次观测到 **`1 / 120` 单轮（`2 / 270` 全失败轮次）导入探针引入了新报错**——具体案例如 `zhipu/glm-5.4 / few_shot / dev_src04_064`，源码中用户自定义特征恰巧名为单字母 `A`、`s`，探针按缺符号补入 `private import SI::*;` 后触发命名冲突并引入 `Cannot override a binding feature value`。
- **对 `ThesisAgent` 的直接支撑**：现有 `agent.py` 的 `_should_accept_pre_repair(...)` 已要求预修后严格降错且不恶化语法才接受，避免了盲注污染；同时提示对单字母 SI 单位符号（`A`, `s`, `m`, `g`, `V`）应保持编译验证门控。

### 发现 3（新分化）：静态 `few_shot` 在强模型上存在正负抵消，进一步支撑动态选卡 `D1`
- 纯原生 65K 下 `qwen4-max` `zero_shot` 升至 `33.3% (25)` 后，静态 3 卡表现为 **`25 vs 25`（`b = 8, c = 8`）**——说明对语法能力已较强的模型，固定 3 张与当前需求无关的静态示例卡会在部分复杂题上造成上下文干扰；而在弱/中模型（DeepSeek `+30.7 pp`、Kimi `+12.0 pp`、MiniMax `+12.0 pp`、Doubao `+9.3 pp`）上仍带来显著增益。
- 这为 **`D1`（仅依据书面需求与实时诊断动态检索相关 `Pool 0` 卡片）**提供了更扎实的消融检验动机。

### 发现 4（新修正）：重度思考模型在纯 65K 下依然存在显著多轮截断
- 加入 `hy4` 并全量原生重跑 `glm-5.4` 后发现：尽管单轮截断仅 `1.7%`（`26/1,575`），多轮 `vanilla_gcr` 中 **`hy4` 任一轮截断达 `22.7%`（`17/75`，仅 `6/17` 最终恢复）**、**`zhipu/glm-5.4` 达 `14.7%`（`11/75`，仅 `4/11` 最终恢复）**（均值推理 Token 分别高达 `122,743` 与 `88,725`）。
- **结论校准**：`D2`（Path A 截断紧凑恢复分支）仍定位为工程兜底而非主贡献，但在重度思考模型（`hy4`、`glm-5.4`）上具有明确可观测的实测检验场景，且对零截断模型（Kimi、DeepSeek、Doubao）零开销休眠。

### 发现 5：多轮修复退化的严谨统计口径（轨迹主报 + 离群披露 + 严谨三分）
1. **`RPA-Reg` 跨块诊断回归**：
   - 全 7 家合计 **`124 / 525`（23.6%）**，本地 Pilot `0.63.1` 块级回放 **`124 / 124`（100%）** 复现，共 **`796`** 个块级事件，**每轨迹中位数 `median = 1.0`**（均值 `6.42`）。
   - 分模型轨迹占比与事件分布：`qwen4-max` `3/75 (4.0%, 292 事件)`、`moonshot/kimi-k3.1-pro` `11/75 (14.7%, 45 事件)`、`deepseek` `14/75 (18.7%, 35 事件)`、`hy4` `19/75 (25.3%, 149 事件)`、`glm-5.4` `20/75 (26.7%, 74 事件)`、`MiniMax` `28/75 (37.3%, 126 事件)`、`doubao` `29/75 (38.7%, 75 事件)`。
   - **离群披露**：超大模型 `dev_src04_086` 在 `qwen4-max`（`289` 事件）与 `hy4`（`103` 事件）两条轨迹上合计贡献了 `392 / 796`（49.2%）个事件；剔除 `qwen4-max/dev_src04_086` 后，其余 `123` 条轨迹中 **`98.2%`（`498/507`）** 的事件发生时前轮存在语法阻塞（描述的是前轮存在语法阻塞，不据此直接判定物理改坏块数）。
2. **`RPA-Del` 删减通过筛查信号**：
   - 合计 **`51 / 525`（9.7%）**，与 `RPA-Reg` 重叠 `6` 条，退化筛查并集 **`169 / 525`（32.2%）**。
   - 严格按仓库分类条件（[deep_rq1_analysis.py:870](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/analysis/deep_rq1_analysis.py#L870)）重算三类：
     - **总数及全部 8 个关注语句族均未下降**：**`36 / 51`**；
     - **源码语句清晰净减**：**`7 / 51`**（含极端删空实例：`zhipu/glm-5.4 / dev_src04_004` `stmt_delta = -290`, `Ent-F1 = 0.003`；`qwen4-max / dev_src04_018` `stmt_delta = -644`, `Ent-F1 = 0.415`；`hy4 / dev_src04_015` `stmt_delta = -48`, `Ent-F1 = 0.132`）；
     - **混合或待定**：**`8 / 51`**（如 `doubao / dev_src04_080` `stmt_delta = 0` 但 `structure_usage -1 / flow +1`；`qwen4-max / dev_src04_072` `stmt_delta = 0` 但 `flow -8 / connection +10`）。
   - **保守结论**：单用 Pilot 实体数下降筛查需求删减会混入 AST 粒度变化、语句族重构与极端删减三种截然不同的现象，真实删减率须逐条对照需求或由独立语义评测裁定。

### 发现 6：“能编译”与“需求忠实度”显著分离（论文第二主线）
- 在 `317` 条编译通过的 `vanilla_gcr` 输出中，**`123 / 317`（38.8%）** 存在 `Entity-F1 < 0.60`（各模型介于 Kimi `23.4%` 至 MiniMax `47.6%`；`qwen4-max` `CSR@4 = 82.7%` 排第二，但 `Val-Ent-F1 = 0.613` 全场最低，`27/62 = 43.5%` 低于 `0.60`）。
- 规则式 `D4` 静态审阅器（`static_auditor.py`）在 `317` 条编译通过输出上的**触发率**仅为 **`9 / 317`（2.8%）**（`requirement_unformalized: 8`、`port_missing_direction: 1`；精确率与召回率目前无独立人工标签支撑）。因此 `D4` 保持为显式可消融开关，模型中的元素、关系与约束是否忠实表达需求，由冻结后的独立外部语义评测回答。

---

## 三、当前方法学边界、工程就绪状态与主动披露局限

1. **已全部修复并验证的工程模块（`pytest -p research.analysis.rq1_pytest_guard`: `76 passed, 4 skipped, 0 failed`）**：
   - **`ThesisAgent` 正式入口**：已解耦 [pilot_runtime.py](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/thesis_agent/pilot_runtime.py)（不安装离线 socket 守卫）、将参考语义图构建移至评测侧、支持 `<output_dir>/<split>/<ablation>/<model_slug>/` 目录隔离、固化 `MODEL_DEFAULT_TEMPERATURES = {"hy4": 1.0, "moonshot/kimi-k3.1-pro": 1.0}`、注入 `last_rejection` 拒绝反馈、保留冻结 Path C 范围外逐字节守卫，并用真实 `split1_dev_diag` 样本 + `MockTransport` + 本地 Pilot `0.63.1` 跑通端到端测试。
   - **独立第 8 家族外部语义评测流水线**：7 家国产模型全部进入被测池后，已搭建 [gemini_web_sysmeval.py](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/eval/gemini_web_sysmeval.py) 与 [GEMINI_NEON_SYSMEVAL_RUNBOOK.md](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/docs/GEMINI_NEON_SYSMEVAL_RUNBOOK.md)，采用第 8 独立家族 **Gemini 网页版（Neon）** 作为主 `SysMEval` 裁判（100% 官方原文模板、严格盲化、每题新对话防记忆污染、`--batch-size 25` 人工确认暂停、遇验证立即暂停、内置 30 题盲测 Test-Retest 输出 `ICC(A,1)` / `Spearman ρ` / `MAD`、`MANIFEST.sha256` 审计），并支持非混元子集用 `hy4-flash`（32K `temp=0`）交叉复核 + 双人人工 SEQUAL 盲审锚定。
2. **主动披露的两项现存口径细节（供审阅确认）**：
   - **MiniMax 历史抽取器残差**：现有 `MiniMax-M3.1-Flash` 基线 JSONL 生成于抽取器加固之前，仍含 `zero_shot: 11 / cot: 15 / vanilla_gcr: 12` 条提取源码混入反引号（原始 `message.content` 未落盘无法离线重抽）；现已加固 [prompts.py:180](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/eval/prompts.py#L180)（剥离 `<think>` + 行首锚定围栏状态机）。在进入正式 `ThesisAgent` vs `vanilla_gcr` 对比前，须决定是否也用新抽取器重跑 MiniMax 的 `vanilla_gcr`（仅 75 题），避免新旧抽取器口径差异给 `ThesisAgent` 带来非算法红利。
   - **温度双口径**：`moonshot/kimi-k3.1-pro` 与 `hy4` 为 `temperature = 1.0`，其余 5 家为 `temperature = 0.0`。同模型内 `ThesisAgent` 与 `vanilla_gcr` 严格同温度配对；跨模型比较时须在正文显式注明温度差异。

---

## 四、提请外部审阅拍板的 5 个关键决策

1. **MiniMax `vanilla_gcr` 抽取器对齐**：为避免新旧 `extract_sysml_source` 口径差异在 MiniMax 上人为放大 `ThesisAgent` 相对 `vanilla_gcr` 的增益，是否应在启动 `ThesisAgent` 主实验前，用加固后的抽取器重跑一次 `MiniMax-M3.1-Flash` 的 `vanilla_gcr`（甚至四基线）？
2. **温度协议是否定稿**：保持当前“官方思考模型按 `1.0`（Kimi / `hy4`）、其余按 `0.0`，且同模型内 Agent 与基线严格同温度配对”的方案，是否足以通过盲审？还是建议某类模型做温度敏感性附表？
3. **7 模型全量主对比 + 消融子集固定规则**：`ThesisAgent (full)` vs `vanilla_gcr` 在全部 7 家模型上跑满；若算力/时间有限（`hy4` 单题多轮均值 40 分钟、豆包 32 分钟），消融实验（`no_dynamic_pool0`、`no_pre_repair`、`no_scope_guard`、`no_semantic_polish`、`no_trunc_recovery`）提前锁定 **4 家代表性子集**（如强模型 `kimi` + `qwen4-max`、中速主力 `deepseek` + 弱修复对照 `doubao` 或重截断对照 `glm-5.4`），该预先固定规则是否严谨？
4. **外部第 8 家族 Gemini 网页版（Neon）裁判协议**：上述“100% 原文模板 + 严格盲化 + 每题独立新对话 + 30 题 Test-Retest `ICC(A,1)` + 人工 SEQUAL 双人盲审相关性 + 非混元样本 `hy4-flash` 32K API 交叉复核 + `MANIFEST.sha256`”组合，在盲审视角下是否已完全补齐网页版无 `temperature=0` 的可信度短板？
5. **从开发集到冻结与盲测的最后门禁**：目前 7 模型纯原生 65K 开发集基线、`ThesisAgent` 正式入口与 Gemini Neon 评测工具均已就绪。在启动 `split1_dev_diag` 上 7 模型 `ThesisAgent` 实测之前，本报告及代码仓是否还有任何统计口径、数据泄漏或实验设计上的盲区？
