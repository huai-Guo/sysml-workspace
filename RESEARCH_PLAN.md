# SysML v2 智能建模论文行动计划

**开发集 · 本轮基准 `682ee48` · Gate 4 未冻结**

**并行探索，独立报告**　[十次修复与定义来源核查](research/docs/DEPTH_PROXY_STUDY.md)在 16 条开发需求上完成两批模拟。保留正式四次请求设置。探索中的包外别名仅是来源检查的对照，不进入主实验。下一步用独立执行模型完成同题交叉试验。

**原四次预算决策**　[跨声明修复与语义归因复核](research/docs/SEMANTIC_GATE_REVIEW.md)优先于早期扩量计划。保留确定性修复，先核查 20 对匿名源码。四组消融暂缓。[两名子 Agent 的配对试验](research/docs/PAIRED_PROXY_R2.md)的 8 对逐题打平，未达到扩量条件。暂停重复试跑。下一步核查需求 079 的断言作用域和 062 的必要授权，不将代理结果混入真实模型统计。

**本轮先核验需求证据，再运行完整对照。** [A1 源码复核](research/results/phase3_thesis_agent/a1_defect_evolution/A1_DEFECT_EVOLUTION_REPORT.md)已有 11 组绑定剥离线索，[B1 清单](research/results/phase3_thesis_agent/b1_obligations_v2/OBLIGATIONS_V2_REVIEW_GUIDE.md)的 152 项仍待独立核定。先按需求 ID 检查覆盖，再对照原句和前后源码核查损失。[A2](research/results/phase3_thesis_agent/a2_mechanism_audit/A2_MECHANISM_ANALYSIS_REPORT.md) 和 [C1](research/results/phase3_thesis_agent/c1_joint_outcomes/C1_JOINT_OUTCOMES_REPORT.md) 已有离线对照，须区分规则分歧、真实损失和完整轨迹效果。[C2](research/results/phase3_thesis_agent/c2_preflight/C2_PREFLIGHT_AUDIT.md) 仅完成零调用预检。

[论文工作稿](research/docs/THESIS_DRAFT.md) · [研究口径与冻结要求](THESIS_GUIDE.md) · [算法规范](research/docs/THESIS_AGENT_ALGORITHM.md) · [离线复算与首批材料](research/results/phase3_thesis_agent/two_track_review/README.md)

## 一、研究问题与交付顺序

总问题是在相同模型和最多四次实际请求下，能否提高 SysML v2 模型的编译通过率，同时保住已有工程要求并补齐遗漏。以下是后续计划，开发集上的追加分析都标为探索性研究。

| 顺序 | 要回答的问题 | 工作产物 | 对应章节 |
|---|---|---|---|
| 0 | 为什么需要研究多轮修复与需求一致性？ | 七模型基线、相关工作差异表、两个贯穿案例 | 一、二、三 |
| A1 → A2 | 诊断如何变化，哪些候选值得保留？ | 跨轮事件表、反馈对照、进展判据对照 | 三、四 |
| B1 → B2 | 哪些要求原本缺失，哪些在修改中丢失或补齐？ | 分项义务表、独立评审、触发与漏报分析 | 三、五 |
| C1 → C2 | 编辑范围如何影响两类结果，完整方法有何增量？ | 同起点联合评价、配置差异表、七模型主表 | 六 |
| D | 软件能否执行同一算法并复查结果？ | 统一调用接口、测试记录、两个可回放案例 | 七 |
| E | 哪些结论能推广到未见需求？ | 冻结清单、一次性验证与外部盲测、结论边界 | 六、八 |

### 0　把历史发现写成研究动机

- [x] [28 份原件核验](research/results/offline_readiness/PHASE2_BASELINE_REBUILD_AUDIT.md)完成。75 条英文开发需求 × 7 模型 × 4 方法共 2,100 条轨迹。GCR 复用 525 份首稿。历史记录无法核实全部重试，只用于描述与选取开发案例。
- [x] 已在第三章分开呈现语法阻塞、跨块新诊断、删减筛查与需求核验覆盖。归档的补跑、反事实回放和完整轨迹分开列示。
- [ ] 从 A1 与 B1 各选一个可完整回放的开发案例，分别呈现需求原句、前后源码、Pilot 输出、保留决定和未解决问题。贯穿第三至第七章，附反例，避免只挑成功案例。
- [x] 完成[第二章正文](research/docs/THESIS_DRAFT.md#L31)与[独立修订表](research/docs/RELATED_WORK_COMPARISON_CH2_REVISED.md)，保留[原表](research/docs/RELATED_WORK_COMPARISON_CH2.md)。逐项登记输入、验证器、预算、可修改范围、评价对象和复现边界。Req2SysMLv2 已核代码，标准对齐验证区分期刊摘要与相关原型。外部效果复现及独立人工核验未完成。

### A1　从跨轮信号还原缺陷演化（立即执行）

1. 用 [201 条块级信号](research/results/phase3_thesis_agent/two_track_review/evidence/block_signals.csv) 定位四模型 v2 的已接受修改。先审 36 条“块失配且本轮编译通过”，再审其余失配、文本未变新报错、文本变化新报错。按前稿哈希、后稿哈希、作用域和信号去重审阅，保留各实验臂回指。**201 是信号行数，涉及 24 条需求**，不可与历史七模型 805 个块事件相加。
2. 逐条提取前稿、候选、实际保留稿和后续轮。按限定名、声明类别、作用域、诊断种类、符号与重数对齐，位置仅辅助。记录持续、消解、复现、首次可见、失配和未知。对失配另查改名、移动、合法替代或删除。解析恢复和跨块依赖需给出见证，无法区分则保留未知。
3. 另从原始轨迹补入未触发信号的对照、被拒候选和首次直接通过者。若估计全量发生率，重新遍历全体并给出分母。历史 123/525 条跨块新诊断和 51/525 条删减信号独立列示，报告离群需求影响。
4. **交付** `defect_transitions.csv`、按需求及轨迹汇总的演化表和两个反例。每个“修复成功”判断都能回查对应声明或等价替代；未核实的删除与新诊断只作线索。将疑似损失交给 B2。

### A2　分别验证反馈呈现和候选验收

- [ ] **H1** 从 [123 对语法阻塞起点](research/results/phase3_thesis_agent/two_track_review/evidence/syntax_pairs.csv) 复查。优先解释诊断变化的 94 对中仅平铺当轮通过的 18 对与仅分阶段通过的 2 对，追到预算结束。其余 29 对只在记录的模式字段上有差异，保留在原总体。新增运行交错安排两臂，记录实际消息哈希、选卡、窗口、上限、隐藏提示和请求参数，安排同提示重复以估计波动。保持原主要终点，另报当轮直接通过、静态错误遗留、剩余请求和终态。
- [ ] **M5 进展判据** 在同一静态前稿和候选上，固定提取、授权、计数保护和编译通过分支，仅比较“静态总错数减少”与“总错数减少且目标消解、改动域无新增、成员检查通过”。列出双方接受、双方拒绝、仅一方接受的四格表。独立查证误拒、误放与未知，单列直接通过但有成员缺失告警者。`no_scope_guard` 会连带改变回滚，不能用作该对照。
- [ ] **交付** `feedback_transitions.csv`、`acceptance_disagreements.csv` 和第四章机制表。固定候选回放只说明决定变化。要声称终态收益，须从同前态、同预算运行两种策略至停止，保留所有失败。若反复未见净收益，报告代价与适用条件，不按开发集事后阈值切换策略。

### B1　从书面需求建立独立评价单位（与 A1 并行）

1. 从 [12 题的 69 个原清单项](research/results/phase3_thesis_agent/two_track_review/evidence/requirement_items.csv) 开始。只看需求原文，将含多个判定的句子拆成能独立成立或违反的义务。先拆 `dev_src04_007 / OB_05`，再覆盖元素归属、关系方向与多重性、约束生效、行为与终止范围。保留旧 ID 对照，历史分数不回填。
2. 每个新 ID 记录原句、主体、谓词、对象、数量或边界、作用域、必要性、可接受等价表达及未知条件。修改任务先标明新增、保留、明确撤销。没有书面依据的扩展不计缺失。
3. 由独立评审者检查拆分是否遗漏或重叠，先固定清单版本和哈希，再提供匿名候选。已看过候选的 12 题用于开发校准。主评价应覆盖未触发者，预定抽样单位、分层、抽取比例与权重，不能从触发样本外推。
4. **交付** `obligations_v2.csv`、旧新 ID 对照表和评审说明。每一行只能有一个可反驳的判断，且允许标为证据不足。

### B2　分开核验修复损失与编译后补全

- [ ] **H2b** 已完成 [38 对模型评审](research/results/phase3_thesis_agent/h2b_dual_blind_review/H2B_LOSSLESS_V2_REPORT.md)，9 对采用 Gemini 定向复评，38 份 Gemini 回读示例均已逐字核对通过。按[独立评审单](research/docs/H2B_REVIEW.md)复核仍有分歧的源码与需求见证。加入 A1 的直接通过、合法重构、无告警样本。编译前图不完整时检查源码与需求见证，支持未知。分层报真实损失被拦、合法改写被拒、漏放和决定翻转。零分母标不可估。
- [ ] **H3** 保留 [21 对原始结果与同项敏感性复算](research/results/phase3_thesis_agent/two_track_review/evidence/h3_pairs.csv)。先追查 004、008 的增益口径，009、019、021 的退化或混杂及 002 的评审分歧。新一轮按同一首次通过稿和预算记录关闭、开启补全后的保留稿，分别列未触发、无预算、失败、回滚、接受。每题逐项列新增、损失、满足转未知及累计变化。
- [ ] **双评** 两名人工评审者独立引证需求和代码行，随机呈现 A/B，先算一致率、κ、未知与分歧，再裁决。模型评审和自动检查另列。人工数据不足则收窄为案例与覆盖分析。
- [ ] **交付** `ratings_blind.csv`、`adjudication.csv` 与第五章两张结果表。条目、输出对、独立需求分开统计。区分相邻轮和固定起点，不能用净增益抵消已有满足项的损失。

### C1　让两条线在同一修改上交汇

- [ ] 在 [H2a 的 46 个共享静态起点](research/results/phase3_thesis_agent/stage_c_controlled_v2/STAGE_C_CONTROLLED_V2_COMBINED_REPORT.md) 上，以 B 对 A 检验定位提示、C 对 B 检验返回协议。为每个起点关联 A1 的编译变化和 B1 的书面义务，记录候选、拒绝决定和结果。单列可规划覆盖、协议失败、实际越界、误拒、终态和分叉后可见输出量。
- [ ] **交付** `joint_outcomes.csv`。按需求、模型、起点哈希、实验臂、轮次对齐，分别统计编译通过且保留、通过有损、通过但未能核验、未通过。保留原始分母。覆盖不足时只报告受审子集，不能将输出压缩推为保真提升。

### C2　同期七模型开发主实验

1. **锁定比较。** 普通编译反馈对完整 Agent，均用 75 题、7 模型，各 525 条计划轨迹。各自按完整方法生成首稿；机制实验才共享首稿并扣已用请求。四模型机制组保留 DeepSeek、Qwen、GLM、Kimi。D4 补全前后保留配对状态。
2. **先做无调用预检。** 显式选择开发候选 `controlled_v2_unclustered`，从同一基础配置派生消融并检查字段差异。`full`、`raw_flat_diag`、`no_semantic_polish` 不能直接当新版配对组。核对 [Agent 预设](research/thesis_agent/config.py)、[Agent 入口](research/thesis_agent/agent.py) 和 [GCR 入口](research/eval/run_baselines.py) 的模型版本、温度、seed、输出上限、流式模式、验证器、底模、预算、重试及缓存。hy4 和 Kimi 原协议温度 1，其余 0。使用新目录，缺历史请求计数者不得复用。以模拟客户端验证首稿、重试、拒绝、补全与四次上限。
3. **再做开发试跑。** 事前固定覆盖语法阻塞、静态错误、直接通过和补全的开发样例，核对输入与请求日志。对照差异超出预设字段、参考答案进入生成或预算不可追溯时，先修复再开新批次。主实验交错执行，保留错误、未调用早停和中断，禁止跨未知版本拼接。
4. **交付** 运行清单、配置差异、逐模型配对表及第六章总表。主报全部起点终态保留稿通过率，另报首轮、曾通过、需求增损和未知。事前定义必要义务；联合成功要求可编译且必要义务均有证据。未通过计失败，未知给上下界。仅抽评时报告设计加权结果与覆盖范围。分模型精确 McNemar 与预定族 Holm 校正，跨模型以需求为单位重采样。

### D　软件落地与第七章验收

- [ ] **可与 C1 并行设计接口。** 本地执行器与队列 Worker 仍使用 `build_sysml_graph`。将验证后的策略封装为共享服务，保留原流程作为对照。输入含任务、需求、可选底模、配置及预算，输出含保留稿、首次通过稿、诊断、决定、语义证据与停止原因。评测参考模型留在科研侧。
- [ ] **集成后验证。** 用固定响应回放相同输入，核对 CLI、本地、Worker 的保留稿哈希、决策顺序和请求计数。验证超时、取消、版本冲突、错误回滚和图形刷新。用两个开发案例在界面展示源码差异、诊断与需求证据。交付架构图、时序图、接口说明、测试与案例记录。若接入改变算法输入或决策，重新核查与实验版本的一致性。

### E　冻结与结论

- [ ] 归档版本、数据指纹、参数、比较族、主要终点、异常处理和评审方案，冻结前复核每条主张的依据。开发分析与确认性实验分开。Gate 4 后按下方 Stage 5 顺序执行。第八章逐项回答问题，保留反向与不确定结果。

## 二、数据与历史记录

1. **分支与 Git 规范**：
   - `research/thesis-agent` 为科研开发主轨；远端 SSH 优先使用 `git@github-huai:huai-Guo/sysml-workspace.git`；**未经明确同意严禁自动 `merge`**。
2. **三切分防泄漏铁律**：
   - **开发测试集（诊断与调试）**：`research/data/processed/split1_dev_diag.jsonl`（75 条独立需求，可开放分析与开发）；
   - **留出验证集（暂停访问，既往使用待核验）**：`research/data/processed/split1_dev_val.jsonl`（19 条，全部算法、提示词与超参冻结后方可一次性验证）；
   - **封存外部盲测集**：`Split 2A`（`split2a_blind_sysmbench.jsonl`, 118 条）与 `Split 2B`（`split2b_blind_revise.jsonl`, 30 条，全部验证通过后一次性解锁盲测）；
   - 全量测试必须挂载 `-p research.analysis.rq1_pytest_guard`，硬拦截任何非授权访问封存分片与离线期外网请求。
3. **验证器与语法参考池**：
   - 固定本地 OMG SysML v2 Pilot **`0.63.1`（`2026-09.1`）**（`backend/tooling/sysml-validator`，支持 `--daemon` 常驻校验与报错态 `partial_model` 导出）；
   - `research/data/processed/pool0_syntax_cards.jsonl`（18 张抽象语法卡，与评测集物理零重叠）。

---

### 复现与方法资料

[七模型基线原报告](research/docs/AUDIT_REPORT_7MODEL_PURE65K.md) · [历史设计规范](research/docs/PHASE3_DESIGN_SPEC.md) · [语义一致性文献综述](research/docs/SEMANTIC_CONSISTENCY_LITERATURE_REVIEW.md) · [SysMEval 操作手册](research/docs/GEMINI_NEON_SYSMEVAL_RUNBOOK.md) · [离线交接](research/docs/OFFLINE_HANDOFF.md) · [历史两线复核](research/docs/TWO_TRACK_AUDIT.md)

### Stage 0 – Stage 1：验证器加固与双基准三切分构建 — `[x] 已完成`
- [x] `ValidatorMain.java` 常驻 `--daemon` 与报错态局部 AST 导出；
- [x] `Pool 0`（18 卡）、`split1_dev_diag`（75 条）、`split1_dev_val`（19 条，已有提取覆盖统计）、`Split 2A`（118 条，封存）与 `Split 2B`（30 条，封存）全部核验并落盘；
- [x] 确定性拓扑评测器（[topo_metrics.py](research/eval/topo_metrics.py)）与官方原文 `SysMEval` 封装（[sysm_eval.py](research/eval/sysm_eval.py)）完成字节一致校验。

### Stage 2 – Stage 3　七模型基线已重建，跨轮缺陷归因见 A1
- [x] **7 个独立模型家族全量纯原生 65K 流式基线**（`2,100` 条轨迹、`3,124` 条轮次记录 / `2,599` 条去重调用结果、`100% max_tokens=65536, stream=true`、`0` API 错误、单返回标签固定；已用新版抽取器完整重跑 MiniMax 四基线）：
  - `moonshot/kimi-k3.1-pro`（`temp=1.0`，`vanilla_gcr 85.3%`）
  - `qwen4-max`（`temp=0.0`，`82.7%`）
  - `dashscope/deepseek-v4.1-flash`（`temp=0.0`，`72.0%`）
  - `hy4`（`temp=1.0`，`65.3%`）
  - `zhipu/glm-5.4`（`temp=0.0`，`57.3%`）
  - `MiniMax-M3.1-Flash`（`temp=0.0`，`36.0%`）
  - `doubao-seed-2.1-pro`（`temp=0.0`，`32.0%`）
- [x] 原报告记录的本地 Pilot `0.63.1` 诊断分流与多轮退化回放（[CAUSAL_TRIAGE_REPORT.md](research/results/rq1_open_coding/CAUSAL_TRIAGE_REPORT.md)、[GCR_SOURCE_AUDIT.json](research/results/rq1_open_coding/GCR_SOURCE_AUDIT.json)），所有旧 3/6 模型 32K 产物已彻底删除。
- [x] 输出零历史残留的新版审阅报告 [AUDIT_REPORT_7MODEL_PURE65K.md](research/docs/AUDIT_REPORT_7MODEL_PURE65K.md)（外审复核修正版 v2）与 [PHASE3_DESIGN_SPEC.md](research/docs/PHASE3_DESIGN_SPEC.md)（v4.1）。

### Stage 4　开发集机制已运行，完整系统对照待执行
- [x] 实现严格 $\le 4$ 次调用、题目实例无关的 [research/thesis_agent/](research/thesis_agent/agent.py)：动态 `Pool 0` 检索（`D1`）、编译门控标准库预修、三路分流（`Path A` 截断紧凑恢复 `D2` / `Path B` 语法破障 / `Path C` 一跳依赖扩展与范围外逐字节守卫）、`last_rejection` 拒绝反馈、四层序贯接受、可选 `Path D` 静态审阅（`D4`）、候选源码/诊断逐轮落盘与 `RUN_MANIFEST.json` 运行记录。
- [x] 已完成一轮正式入口修复（中性 `pilot_runtime.py` 脱离离线 socket 守卫、评测侧构建参考语义图、`<split>/<ablation>/<model>` 目录隔离、Agent 逐模型温度配置、续跑 `model`/`config` 校验），并通过真实 `split1_dev_diag` 样本端到端测试。
- [x] 实现并修复第 8 家族外部语义裁判流水线 [gemini_web_sysmeval.py](research/eval/gemini_web_sysmeval.py)（盲化 `pack`、CDP 分批暂停 `run-cdp`、剪贴板兜底 `run-clipboard`、按 `(model, method, sample_id)` 跨裁判对齐、分离 `missing_judge_n` 与 `invalid_zero_n` + Test-Retest `ICC(A,1)` + `MANIFEST.sha256`）。
- [x] 完成 [A 历史回放](research/results/rq1_open_coding/V2_STAGE_A_REPLAY_REPORT.md)、[B 开发试跑](research/results/phase3_thesis_agent/stage_b_smoke/STAGE_B_SMOKE_REPORT.md) 和[原 C 四模型机制对照](research/results/phase3_thesis_agent/stage_c_controls/STAGE_C_CONTROLS_REPORT.md)。旧报告保留，统计解释和纠错以本次复核为准。
- [x] 语义线完成 [22 例四裁判内部校准](research/results/rq1_open_coding/dual_prescreen_323/FOUR_JUDGE_FUSION_REPORT.md)、[M6 规则筛查](research/results/rq1_open_coding/M6_OFFLINE_AUDIT_323.md)及 [H3 开关对照与盲审材料](research/results/phase3_thesis_agent/h3_semantic_polish/H3_SEMANTIC_POLISH_REPORT.md)。仅属开发证据。
- [x] 核验原 Stage C 起点、预算、历史决定与拦截来源。新增 controlled_v2、[离线复算](research/analysis/audit_stage_c_protocol.py)及[独立评审单](research/docs/H2B_REVIEW.md)。
- [x] 完成四模型 controlled_v2、包级定向补跑、部分 v3 及固定候选[离线重判](research/results/phase3_thesis_agent/CROSS_ROUND_DEFECT_EVOLUTION_REPORT.md)。v3 中断与版本差异单列。
- [x] 完成 H2b、H3 两组 Web 模型评审与本次复核。独立人工评价和新版七模型主实验仍待执行。

### Stage 5：冻结留出验证与盲测解锁 — `[ ] 严格封存待 Gate 4`
- [ ] 先查明[旧报告](research/docs/NEXT_STAGE_M2_REPORT.md)的 3/19 提取统计如何获得、是否影响选型。披露访问史，若用于选型则降为开发证据。未参与选型时仅在冻结后做一次有披露的验证。
- [ ] 解封后对 `Split 2A`（118 条）与 `Split 2B`（30 条）进行一次性盲测，按冻结方案执行下列评价。
  1. **轨道一（编译与收敛）**：`CSR@1` / `CSR@4`、逐轮错误收敛、配对精确 **McNemar + Holm-Bonferroni**、配对 **Wilcoxon + 配对差 / 秩二列相关**（`Regress%` / `Del2Pass%` 仅作诊断指标）；
  2. **轨道二（参考一致性与需求核查，输出冻结后执行，结果不回流 Agent）**
     - **`SysMEval-P / R / F1`**（[Jin 等](https://arxiv.org/abs/2508.03215)）。每对模型分别判断精度和召回，披露双零及失败分母。本文拟用第 8 独立家族 Gemini 网页版 Neon 重测，辅以非混元样本 `hy4-flash` 32K 交叉复核，另记实际请求。
     - **实体与关系 `P / R / F1`**。借鉴 [Chen 等](https://doi.org/10.1109/MODELS58315.2023.00037)的专家参考模型对照思路，本文的类别、名称相似度和端点匹配规则见 [topo_metrics.py](research/eval/topo_metrics.py#L117)。
     - **书面需求独立双评**。借鉴概念模型质量与 SEQUAL 的有效性、完整性维度。按本文冻结的义务清单核查新增、损失及未知，报告裁决前一致率、分歧表与可计算的 Cohen’s κ。
  3. **系统扩展**：`Split 2B` 上的 `SimpleHierarchicalLayout` 布局稳定率。
