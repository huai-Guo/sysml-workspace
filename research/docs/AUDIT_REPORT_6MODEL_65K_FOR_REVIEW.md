# 六模型开发集基线：保留未截断的 32K 历史结果，并用 65K 补跑 — 研究方向、方法论与代码实审报告

- **日期**：2026-12-03（外审修订版）
- **代码仓状态**：6 模型基线数据与分析产物已提交至 `research/thesis-agent`（`6bd5ca9`）并合并至 `main`（`07b4940`）；本次针对外审指出的三处核心问题与 `ThesisAgent` 正式入口阻断点完成了代码修复与测试补强。带隔离守卫全量 `pytest -p research.analysis.rq1_pytest_guard backend/tests research/tests` 结果为 **71 passed, 4 skipped, 0 failed**；`ruff check` 在所有本次修改/新增文件上 `0` 警告通过（全量 `research/{analysis,eval,thesis_agent,tests}` 目录下仍存有 `29` 项既有非修改文件 lint 提醒，另行列出，不混称为全仓零警告）。
- **数据边界**：本报告全部定量结论严格来自开发诊断集 `split1_dev_diag`（75 条独立需求，0 外部泄漏）；`split1_dev_val`（19 条）、`Split 2A`（118 条）与 `Split 2B`（30 条）持续严格封存。
- **验证器版本**：固定 OMG SysML v2 Pilot `0.63.1`（`2026-09.1`）。

---

## 一、六模型开发集基线全景（1,800 条轨迹，0 API 错误）

全部 6 家模型在开发诊断集 `split1_dev_diag`（$N=75$）完成四基线评测（`temperature = 0.0`、`seed = 42`、默认开启思考模式、每题 `vanilla_gcr` 总预算 $\le 4$ 次调用含首轮），24 个 JSONL 文件均为 **75/75**、**0 次 API 错误**、**单一固定返回快照**。

> **请求上限与超时参数真实口径披露（不篡改原始记录）**：按 24 个 JSONL 中每一轮的 `request_params.max_tokens` 重算，1,800 条轨迹实际分为三组：
>
> | 实际请求上限组别 | 轨迹数 | 模型构成与轮次明细 |
> | :--- | :---: | :--- |
> | **全部轮次均为 `65,536`** | **1,018** | 新增三模型全部 `900` 条（`kimi-k3.1-pro`、`doubao-seed-2.1-pro`、`MiniMax-M3.1-Flash`）+ 原三模型 `118` 条（Qwen `31`、GLM `87`、DeepSeek `0`） |
> | **全部轮次均为 `32,768`** | **755** | 原三模型（DeepSeek `294`、Qwen `261`、GLM `200`），共 `1,008` 轮，**全部以 `finish_reason = "stop"` 自然停机且未触及上限** |
> | **同一轨迹混用 `32,768` 与 `65,536`** | **27** | 原三模型（DeepSeek `6`、Qwen `8`、GLM `13`），均因 `vanilla_gcr` 复用未截断的 32K `zero_shot` 首轮，并在第 2–4 轮以 `65,536` 修复所致 |
>
> - 原三模型补跑的 `145` 条受影响轨迹实际由 **`118` 条全程 65K + `27` 条混合轨迹**组成，合计包含 **`267` 个 65K 轮次与 `27` 个 32K 轮次**。
> - `755` 条纯 32K 轨迹的 `1,008` 轮全部自然 `stop` 且未触顶，这支持**“历史输出未被上限截断”**，但不能证明在更换上限和传输方式重跑后必然产生逐字相同的输出。`14 / 1,350 (1.0%)` 应严格表述为**这套混合策略（保留未截断 32K 历史结果 + 65K 补跑）下的观察截断率**。
> - **超时参数口径差异说明**：历史 755 条 32K 轨迹运行于早期 `timeout = 600s`（无流式）配置，此前汇总文件 `SUMMARY.md` 记录的 `600.0` 系当时 CLI 默认参数；新增三模型 `900` 条及原三模型 `145` 条 65K 补跑均以 `max_tokens = 65536`、`timeout = 900s`、`stream = true` 运行（现已按 `timeout = 900s` 刷新汇总头，并保留历史日志原始字段不变）。
> - **正式公平比较口径**：后续正式 `ThesisAgent` vs `vanilla_gcr` 主对照（以及 `split1_dev_val`、`Split 2A / 2B` 全部实验）将让参与对比的方法**全部走原生 `max_tokens = 65536, stream = true, timeout = 900s`**，不混用历史 32K 日志。

### 1.1 6 模型四基线核心指标总表（按 `vanilla_gcr` `CSR@4` 降序）

| 模型（固定返回快照） | `zero_shot` (`CSR@1`) | `few_shot` (`CSR@1`) | `cot` (`CSR@1`) | `vanilla_gcr` (`CSR@4`) | `AnyTrunc%` (`vanilla_gcr`) | `Regress%` | `Del2Pass%` | `Ent-F1` (`vanilla_gcr`) | `Rel-F1` (`vanilla_gcr`) | `Val-Ent-F1` | 均值耗时 (`vanilla_gcr`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`qwen4-max`** (`qwen4-max`) | 21.3% (16) | 37.3% (28) | 22.7% (17) | **80.0% (60)** | 4.0% | 12.0% | 13.3% | 0.487 | 0.391 | 0.609 | 392s |
| **`dashscope/kimi-k3.1-pro`** (`kimi-k3.1-pro`) | 16.0% (12) | 34.7% (26) | **26.7% (20)** | **70.7% (53)** | **0.0%** | 17.3% | 12.0% | **0.540** | **0.433** | **0.765** | 755s |
| **`dashscope/deepseek-v4.1-flash`** (`deepseek-v4.1-flash-1017`) | 16.0% (12) | **41.3% (31)** | 14.7% (11) | **69.3% (52)** | **0.0%** | 25.3% | **4.0%** | 0.468 | 0.364 | 0.675 | **230s** |
| **`zhipu/glm-5.4`** (`glm-5.4`) | 6.7% (5) | 18.7% (14) | 10.7% (8) | **64.0% (48)** | 6.7% | 25.3% | 14.7% | 0.413 | 0.325 | 0.645 | 897s |
| **`doubao-seed-2.1-pro`** (`doubao-seed-2-1-pro-260915`) | 6.7% (5) | 16.0% (12) | 8.0% (6) | **32.0% (24)** | **0.0%** | **38.7%** | 8.0% | 0.235 | 0.187 | 0.736 | 1,923s |
| **`MiniMax-M3.1-Flash`** (`MiniMax-M3.1-Flash`) | 1.3% (1) | 13.3% (10) | 4.0% (3) | **28.0% (21)** | 2.7% | 37.3% | 8.0% | 0.186 | 0.147 | 0.665 | 897s |

### 1.2 `vanilla_gcr` 逐轮收敛轨迹与 6 模型并集上限

| 模型 | `CSR@1` | `CSR@2` | `CSR@3` | `CSR@4` | 各轮语法阻塞比例 (`R1 / R2 / R3 / R4`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `qwen4-max` | 21.3% (16) | 62.7% (47) | 73.3% (55) | 80.0% (60) | `36/75` · `17/59` · `11/28` · `6/20` |
| `dashscope/kimi-k3.1-pro` | 16.0% (12) | 49.3% (37) | 68.0% (51) | 70.7% (53) | `47/75` · `22/63` · `14/38` · `13/24` |
| `dashscope/deepseek-v4.1-flash` | 16.0% (12) | 45.3% (34) | 64.0% (48) | 69.3% (52) | `48/75` · `27/63` · `19/41` · `19/27` |
| `zhipu/glm-5.4` | 6.7% (5) | 30.7% (23) | 44.0% (33) | 64.0% (48) | `57/75` · `41/70` · `30/52` · `16/42` |
| `doubao-seed-2.1-pro` | 6.7% (5) | 16.0% (12) | 26.7% (20) | 32.0% (24) | `64/75` · `57/70` · `49/63` · `44/55` |
| `MiniMax-M3.1-Flash` | 1.3% (1) | 14.7% (11) | 21.3% (16) | 28.0% (21) | `68/75` · `59/74` · `43/64` · `42/59` |

- **6 模型事后并集通过率**：**`72 / 75`（96.0%）**；全部 6 家共同通过 `10 / 75`；全部 6 家均失败的极端难题仅剩 **3 题**：`dev_src04_008`（Association Examples, complex）、`dev_src04_050`（Simple Tests, medium）、`dev_src04_065`（Simple Tests, complex）。

### 1.3 配对精确 McNemar + 全族 Holm-18 校正（`6 模型 × 3 基线 vs zero_shot`）

- **`vanilla_gcr vs zero_shot`**：**6/6 模型均获得极显著新增通过**（追加修复带来 `+19` 至 `+44` 题新增编译通过，对应 `+25.3 pp` 至 `+58.7 pp`，合计在 `zero_shot` 的 `51/450` 基础上新增 `207` 条通过至 `258/450`，Holm-18 校正 $p \le 4.96 \times 10^{-5}$）。注：由于全部 450 条 `vanilla_gcr` 复用了对应 `zero_shot` 首轮并在首轮合法时立即停机（[run_baselines.py:299](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/eval/run_baselines.py#L299)），反向退化数 $c = 0$ 是停机规则的结构性结果，论文汇报应聚焦追加修复带来的新增通过数 `b`。
- **`cot vs zero_shot`**：**0/6 模型显著**（点估计 `-1.3 pp` 至 `+10.7 pp`，Holm-18 $p \in [0.344, 1.000]$），对已开思考的模型再叠加 CoT 提示仅增耗推理 Token 而无显著编译收益。
- **`few_shot vs zero_shot`**：**6/6 模型全为正向增益**（`+9.3 pp` 至 `+25.3 pp`，原始精确 $p < 0.05$），其中 DeepSeek（`+25.3 pp`, Holm-18 $7.93 \times 10^{-4}$）、Kimi（`+18.7 pp`, Holm-18 $1.44 \times 10^{-2}$）与 MiniMax（`+12.0 pp`, Holm-18 $3.91 \times 10^{-2}$）通过全族 Holm-18 校正。

---

## 二、原有研究假设的实证重检：哪些被强化，哪些必须修正？

### 2.1 得到显著强化的核心立论（方向完全成立）

1. **语法阻塞是跨 6 家模型的首要硬瓶颈**：
   - 单轮独立池（`1,350` 条）失败 **`1,113 / 1,350`（82.4%）**，其中在该混合补跑策略下截断 + 空输出合计占 **`18 / 1,350`（1.3%；14 截断 + 4 空）**，而语法阻塞占全部单轮失败的 **`915 / 1,113`（82.2%）**（纯非截断语法阻塞 `899 / 1,113 = 80.8%`，各模型介于 `69.5%` 至 `92.6%`）。
   - 定向 Pinned `0.63.1` 标准库导入反事实探针触发 `112` 条，净消错 `816 / 3,182`（25.6%）、`0` 次引入新错，但直接编译通过仅 **`5 / 112`（4.5%）**——表明单靠补库无法越过语法阻塞。
   - 即便经过 4 轮 `vanilla_gcr`，最终未通过的 `192` 条轨迹中仍有 **`140 / 192`（72.9%）** 卡死于语法错误（DeepSeek `19/23`、Doubao `44/51`、MiniMax `42/54`）。
2. **多轮修复的跨块诊断回归跨全 6 家普遍存在**：
   - `450` 条 `vanilla_gcr` 轨迹中，`RPA-Reg` 达 **`117 / 450`（26.0%）**，在本地 Pilot `0.63.1` 块级回放中 **`117 / 117`（100%）** 精确复现。
3. **“能编译”与“需求忠实度 / 结构保真”明显分离（论文第二主线）**：
   - `258` 条编译通过的 `vanilla_gcr` 模型中，**`95 / 258`（36.8%）** 存在 `Entity-F1 < 0.60`（例如 `qwen4-max` `CSR@4 = 80.0%` 最高，但 `Val-Ent-F1 = 0.609` 最低，`28/60` 低于 `0.60`；而 `kimi-k3.1-pro` `CSR@4 = 70.7%`，但 `Val-Ent-F1 = 0.765` 全场第一）。模型中的元素、关系和约束是否忠实表达原始需求，仍须由独立语义评测（外部 `SysMEval` + 实体/关系 F1 + SEQUAL 盲审）回答。

---

### 2.2 必须修正的 5 处重大发现（已按外审意见精确校准）

#### 【修正 1 — 统计离群值陷阱】`RPA-Reg` 2×2 事件交叉表被单条轨迹严重拉偏
- 表面汇总看，`117` 条回归轨迹共产生 `716` 个块级回归事件，其中 `chg_noSyn`（块文本被改且前轮无语法阻塞）高达 `274`（38.3%）。
- **但按轨迹拆解后发现**：**仅 `qwen4-max` 在 `dev_src04_086` 一条超大模型轨迹上，就产生了 `289 / 716`（40.4%）个总事件和 `267 / 274`（97.4%）个 `chg_noSyn` 事件**。
- 剔除该单条极端离群轨迹后，其余 `116` 条回归轨迹的事件数中位数仅为 **`2` 事件/条**（均值 `3.68`），且其中 **`97.9%` 的事件发生在“前轮存在语法阻塞”的轮次转移中**（注：这描述的是事件发生时前轮存在语法阻塞，不能据此直接判定有多少原本健康的块被物理修坏）。
- **口径锁定**：论文与 `PHASE3_DESIGN_SPEC.md` 必须以**轨迹级比例（`117/450 = 26.0%`）与每轨迹中位数（`median = 2`）**为主口径，显式披露 `qwen4-max/dev_src04_086` 单条离群点，**严禁把 `274/716` 写成跨模型普遍现象**。

#### 【修正 2 — 指标筛选局限（撤回“77.8% AST 假阳性”表述）】`Del2Pass%`（`45/450`）混入多种原因
- 此前草稿按 `stmt_delta >= 0` 粗分出 `35/45` 并误称为“77.8% AST 粒度假阳性”，**现已正式撤回该表述**。
- 严格采用仓库已有分类条件（[deep_rq1_analysis.py:870](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/analysis/deep_rq1_analysis.py#L870)）对全部 `45` 条 `RPA-Del` 轨迹重算，结果分为三类：
  - **末轮建模语句总数及全部 8 个关注语句族均未下降（`ast_count_drop_without_source_statement_drop`）**：**`32 / 45`**（MiniMax `6`、DeepSeek `3`、Kimi `9`、Doubao `5`、Qwen `5`、GLM `4`）；
  - **源码语句清晰净减（`source_statements_decreased_clearly`：`stmt_delta < 0`、关键语句族减少且无新增语句族）**：**`6 / 45`**（Qwen `4`、GLM `2`）；
  - **混合或待定（`mixed_or_undetermined`）**：**`7 / 45`**（GLM `5`、Doubao `1`、Qwen `1`）——其中包括 3 条虽然总语句数未下降、但特定语句族出现减少的样本（例如 `doubao-seed-2.1-pro/dev_src04_080` 总数不变但 `structure_usage` 减少 `1` 条；`qwen4-max/dev_src04_078` 总数不变但 `connection_interface` 减少 `8` 条；`zhipu/glm-5.4/dev_src04_082` 总数 `+1` 但 `structure_usage` 减少 `1` 条）。
- **准确结论**：**单用 Pilot 实体数下降筛查需求删减，会混入语法修复前后 AST 粒度变化、局部语句族重构与真实内容删减等多种原因；其真实假阳性率仍须逐条对照原始需求裁定。** 论文中应下调“删减通过”在动机中的占比，并将其真实语义流失判断交由独立语义评测完成。

#### 【修正 3 — 贡献重心调整】降低 `D2`（截断恢复）优先级
- 在当前混合 65K 策略下，观察到的单轮截断率为 `14 / 1,350 (1.0%)`，`vanilla_gcr` 任一轮截断率为 `0.0%–6.7%`。
- **口径调整**：将 `D2`（Path A 截断紧凑恢复）降级为**工程鲁棒性兜底分支**，论文核心贡献聚焦于 **`D1`（动态语法卡检索）+ `C4/C5`（语法破障与作用域守卫）** 及第二主线（需求忠实度与独立语义评测）。

#### 【修正 4 — 抽取器真实 Bug 与历史日志说明】`extract_sysml_source` 已修复，不溯及旧 JSONL
- 在 `MiniMax-M3.1-Flash` 中，`zero_shot` 有 **11/75**、`cot` 有 **15/75** 提取出的源码里混入了反引号（`` ` ``）和英文思考散文（根因在于原正则未要求行首锚定，当 `content` 中出现行内反引号或奇数个围栏时发生配对错位）。
- **已落实修复**（[prompts.py:180](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/eval/prompts.py#L180)）：现已改为先剥离闭合 `<think>...</think>` 块，再使用严格行首锚定围栏状态机提取最末合法 SysML 代码块，并新增单测验证（`test_extract_sysml_source_handles_think_tags_and_inline_backticks`）。
- **历史数据说明**：现有 24 份开发集基线 JSONL 仅落盘了提取后的 `source` 与 `content_chars`，未另存原始 `message.content`，因此无法对历史 MiniMax 基线做离线重提取；本次抽取器修复将统一冻结并应用于后续原生 65K 正式对比实验。

#### 【修正 5 — 外部裁判独立性冲突】扩池至 6 模型后，优先固定第 7 家异源外部裁判
- `dashscope/kimi-k3.1-pro` 纳入 6 个被测模型后，不再适合作为全量唯一外部裁判。
- **落实方案**：按外审意见，优先固定 **1 个不属于 6 个被测家族的外部非思考裁判** 作为主 `SysMEval` 裁判，另可选配第 2 个异源裁判进行抽样一致性复核；裁判严格在全部输出冻结后运行，绝不回流 Agent。

---

## 三、`ThesisAgent` 正式入口阻断点与工程修复进展（已全部修复并验证）

外审指出了比拒绝反馈更优先的 **2 个正式入口阻断点**，结合此前代码实审，以下 4 项修复已在当前工作区完成并通过单元测试与真实开发样本端到端测试：

1. **【阻断点 1 — 已修复】正式入口 `KeyError: 'semantic_model'` 与评测侧参考图解耦**（[agent.py:495](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/thesis_agent/agent.py#L495)）：
   - 原 `agent.py` 直接读取 `sample["reference"]["semantic_model"]`，但 `split1_dev_diag.jsonl` 中 `0 / 75` 条包含该字段，正式运行会在首个模型请求前崩溃。
   - **修复**：提取独立 `run_live_evaluation(...)`，在**评测侧**通过固定 Pilot `0.63.1` 预编译 `sample["reference"]["sysml_source"]` 构建参考语义图（严格不暴露给 Agent 提示词或路由），并把结果输出目录改为含 split 与消融层的路径 `output_dir / <split> / <ablation> / <model_slug> / thesis_agent.jsonl` 与 `SUMMARY.json`，避免验证集覆盖开发集结果。
2. **【阻断点 2 — 已修复】正式入口导入 `offline.py` 安装进程级离线守卫拦截非回环网关**（[pilot_runtime.py](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/thesis_agent/pilot_runtime.py) · [offline.py:11](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/thesis_agent/offline.py#L11)）：
   - 原 `agent.py` 导入 `offline.py`，触发 `rq1_isolation` 安装 `sys.addaudithook`，拦截所有非回环外部 API 连接。
   - **修复**：抽出中性运行时模块 `research/thesis_agent/pilot_runtime.py`（仅提供 `TOOLING` 与 `compile_pinned`），让 `agent.py` 仅导入 `pilot_runtime.py`，把离线审计守卫保留在 `offline.py` 中；已新增独立子进程测试 `test_agent_module_does_not_install_offline_socket_guard` 验证导入 `agent.py` 不会触发非回环 socket 拦截。
3. **【工程修复 3 — 已修复】拒绝反馈注入，避免有限 4 轮预算内重复同 Prompt**（[agent.py:289](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/thesis_agent/agent.py#L289) · [prompts.py:55](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/thesis_agent/prompts.py#L55)）：
   - 四轮上限本身排除了无限死循环，但此前未传递拒绝原因会在 `temperature = 0.0` 下重复相同 Prompt 浪费有限预算。
   - **修复**：维护 `last_rejection`（含拒绝码、违规锁定块、报错计数），在下一轮 Path A/B/C 修复提示词中显式注入纠偏指令；已新增 `test_rejection_feedback_changes_next_round_prompt` 验证第 2 轮触发 `out_of_scope_modification` 后第 3 轮 Prompt 显式携带拒绝原因并成功修复。
   - **保留冻结范围外字节守卫**：按外审建议，不削弱冻结的 Path C 范围外逐字节零变动守卫（后续如遇格式噪声优先通过局部补丁规避）。
4. **【端到端验证 — 已通过】真实 `split1_dev_diag` 样本 + `MockTransport` 跑通正式入口**：
   - 新增 `test_formal_live_evaluation_on_real_dev_diag_sample`：直接读取 `split1_dev_diag.jsonl` 真实首条样本（断言不含 `reference.semantic_model`），通过 `MockTransport` 与本地真实 Pilot `0.63.1` 跑通 `run_live_evaluation`，确认正确生成 `<split>/<ablation>/<model>/thesis_agent.jsonl`、`SUMMARY.json` 与拓扑指标。
5. **`static_auditor.py`（`D4`）口径校准**：
   - 在 6 模型 `vanilla_gcr` 的 `258` 条编译通过输出上，`audit_valid_model(...)` 的**触发率**为 **`13 / 258`（5.0%）**（`requirement_unformalized: 11`、`port_missing_direction: 1`、`behavior_linearized_branch: 1`）。其精确率、召回率与误报率目前尚无独立人工标注支撑，因此作为显式可消融开关（`enable_semantic_polish`）保留，真实语义质量交由外部独立评测回答。

---

## 四、已对齐的 6 项后续执行决策

| 决策项 | 外审对齐口径 |
| :--- | :--- |
| **1. 模型阵容** | **全部 6 模型均做 `ThesisAgent` 对 `vanilla_gcr` 的主对比**（统一原生 `65,536, stream=true, timeout=900s`）；若算力紧张则缩减消融模型子集，提前固定选择规则并保留弱模型对照。 |
| **2. 外部裁判** | 优先固定 **1 个不属于 6 个被测家族的外部非思考裁判**，另可选配第 2 裁判抽样复核一致性；严禁自评且仅在输出冻结后介入。 |
| **3. 人工盲审** | 开发期先用少量样本校准 SEQUAL 评分说明；正式双人盲审在冻结后的配对输出上执行并分别报告两批用途。 |
| **4. 工程修复** | 已完成正式入口 2 个阻断点修复、拒绝反馈注入、抽取器修复与端到端测试；保留 Path C 范围外字节守卫。 |
| **5. RQ1 叙事** | 保留语法阻塞、追加修复收益（重点报 `b`）、跨块诊断变化（轨迹级/中位数 + 离群披露），降低截断恢复优先级，撤回 `RPA-Del` 假阳性率断言并保留“需求忠实度由独立语义评测回答”的第二主线。 |
| **6. 封存顺序** | 严格执行 `split1_dev_diag` 开发 → 冻结（同步记录提取器版本、调用预算、裁判模型、统计检验族与输出目录）→ `split1_dev_val` 一次性验证 → `Split 2A / 2B` 一次性盲测；全部统计检验按需求配对，绝不将 1,800 条轨迹当作独立样本。 |
