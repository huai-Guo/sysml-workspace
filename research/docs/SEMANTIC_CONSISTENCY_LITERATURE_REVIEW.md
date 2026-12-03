# 自然语言需求与系统模型语义一致性文献调研及论文评测标准

本文档对应 [RESEARCH_PLAN.md](../../RESEARCH_PLAN.md#L129-L132) 第 4.2 节文献调研任务，旨在回答**“除编译通过之外，如何科学评判一条生成的 SysML v2 模型在语义上做得好不好、做到什么程度”**，并为后续 [PHASE3_DESIGN_SPEC.md](PHASE3_DESIGN_SPEC.md) 的 Agent 验证与 `Split 2` 盲测确立可复现的评测标尺。

---

## 一、核心结论：全部采用公开已有方法与评价标准

> **方法论原则**：本论文的**全部定量指标与语义评价标准均严格采用学界公开已有方法，不自造新指标**。同时严格区分“**外部公开评测标准（裁判）**”与“**Agent 内部静态分析机制（待测技术方法）**”，杜绝“既当运动员又当裁判”。

1. **主线一（模型能否编译、修复是否取得进展）——`CSR@1` / `CSR@4` 与跨轮收敛标准**
   - 直接依托固定版本 OMG SysML v2 Pilot `0.63.1`，采用可与文献严格区分的定义：
     - **`CSR@1` / `CSR@4`**：明确定义为“**同一条顺序修复轨迹在前 1 / 4 次调用内至少一次编译通过**”，从而与独立采样的 `pass@k` 区分（现行计算见 [run_baselines.py](../eval/run_baselines.py#L408)）；
     - **跨轮错误数收敛与错误持续性**：统计每轮 `severity=error` 数量变化与调用/Token/截断成本（对齐 CMU `Generate-Compile-Repair-SysMLv2` 思路）；
     - **`Regress%`、`Del2Pass%`**：明确保留为 **RQ1 诊断指标**，辅助解释修复稳健性；
     - **标准配对统计检验**：二元 `CSR` 采用精确 **McNemar** + **Holm-Bonferroni** 多重校正；多轮或连续指标按需求配对并报告 **配对 Bootstrap 95% 置信区间**，配对检验可用 **Wilcoxon Signed-Rank**，效应量优先报告 **配对差（paired difference）** 或 **配对秩二列相关（paired rank-biserial correlation）**。
2. **主线二（生成模型是否符合原始需求）——三类公开标准方法互补**
   - 已有证据与文献一致表明：传统文本指标（`BLEU`/`CodeBLEU`）对声明式系统模型严重失真（`SysMBench` 中传统 BLEU 最高仅约 4%，本论文已排除）；纯词法规则在 30 条诊断样本上仅覆盖 `5/183` 段（[PHASE3_PROBLEM_EVIDENCE.md](PHASE3_PROBLEM_EVIDENCE.md#L32)）。因此，主线二**不自造指标**，直接采用以下 **3 类已公开发表的互补标准方法**：
     1. **自动语义对齐：`SysMEval-P / R / F1`**（Jin et al., 2025, [arXiv:2508.03215](https://arxiv.org/abs/2508.03215)）——衡量生成模型与参考模型的语义一致性（官方提示词只接收这两个模型，不直接读取原始需求；原样复用两份上游镜像逐字节一致的 [sysm-eval-p.txt](../data/raw/src01_02_cmu_gcr_sysmbench/evaluation_scripts/Evaluation_Prompts/sysm-eval-p.txt) 与 [sysm-eval-r.txt](../data/raw/src01_02_cmu_gcr_sysmbench/evaluation_scripts/Evaluation_Prompts/sysm-eval-r.txt)）；
     2. **可复算结构匹配：实体与关系 `P / R / F1`**（Chen et al., *MODELS 2023*, [DOI](https://doi.org/10.1109/MODELS58315.2023.00037)）——基于 Pilot 语义模型按类别、名称与词元相似度阈值计算确定性结构匹配（本地实现见 [topo_metrics.py](../eval/topo_metrics.py#L117)）；
     3. **人工需求直连核查：基于 SEQUAL 的人工盲审**（Lindland, Sindre & Sølvberg, *IEEE Software 1994*）——三者中唯一直接对照**书面需求与生成模型**的评价项，分别按 Semantic Validity 与 Semantic Completeness 审定错建/矛盾与遗漏内容。

---

## 二、入选文献与带出处的方法对照表

> **说明**：下表严格保留可核验的原文出处、判定单位、输入前提与指标边界；对于仅依据文献综述确认存在但未获取精确页码/分项数字的条目，不做臆测补充。

| 文献与原文出处 | 研究脉络 | 判定单位 | 所需输入 | 正确性依据与核心指标 | 如何处理“命名不同但语义等价” | 书面需求 vs 领域规则边界 & 证据不足处理 |
| --- | --- | --- | --- | --- | --- | --- |
| **Lindland, Sindre & Sølvberg (1994)**, *Understanding Quality in Conceptual Modeling*, *IEEE Software*; **Krogstie** (SEQUAL 框架) | 概念模型质量半序/符号学顶层理论 | 模型声明集 vs 领域/需求声明集 | 建模语言规范、待评模型、领域/需求语句、受众解释 | **语义质量 = Validity（有效性：无错误/矛盾声明）+ Completeness（完备性：无遗漏声明）**，与 Syntactic（语法）和 Pragmatic（可理解性）正交 | 在概念层允许相同领域声明采用不同语法表达，强调“意图与声明集合等价”而非字符一致 | 区分语言规则、领域陈述与受众理解；将评测目标明确分解为 Validity 与 Completeness 两正交轴 |
| **Keim, Corallo, Fuchß & Koziolek (2023)**, *Detecting Inconsistencies in Software Architecture Documentation Using Traceability Link Recovery* (**ArDoCo / SWATTR**), *ICSA 2023* | 需求/架构文档 ↔ 架构模型双向追踪与不一致检测 | 文档句子中的文本实体 ↔ 架构模型组件/接口 | 自然语言文档 + 形式化架构模型（**无需参考模型**） | 借助 TLR 建链识别 **TEAM**（*Text Entity Absent from Model*，漏建）与 **MEAT**（*Model Entity Absent from Text*，未文档化元素），指标为 P / R / F1 | 通过词形归一化、文本相似度与上下文启发式匹配缓解别名与缩写 | 仅聚焦实体存在与显式提及，不推导隐含领域约束；未建链元素标记为潜在不一致交人工核查 |
| **Fuchß, Hey, Keim, Liu, Ewald, Thirolf & Koziolek (2025)**, *LiSSA: Toward Generic Traceability Link Recovery through Retrieval-Augmented Generation*, *ICSE 2025* | 跨制品通用追踪链接恢复（需求 ↔ 模型/代码） | 跨制品元素对（需求句 ↔ 模型/代码片段） | 源制品文本 + 目标制品（**无需参考模型**） | RAG 检索候选 + LLM 语义判定链路是否成立，汇报 Precision / Recall / F1 | 借助向量语义检索与 LLM 上下文推理跨过同义词及抽象层级差异 | 聚焦源—目标显式语义关联，不自带领域物理定律推导；对低置信度链路仍存在漏判/误判风险，缺乏形式化反例 |
| **Maoz, Ringert & Rumpe (2010–2011)**, *A Manifesto for Semantic Model Differencing* (*MoDELS 2010 Workshops*); *CDDiff* (*ECOOP 2011*); *ADDiff* (*ASE 2011*) | MDE 形式化语义差分与语义等价判定 | 模型的语义外延（合法对象图集 / 合法执行轨迹集） | 两个形式化模型（类图+约束 / 活动图） | **Diff Witness（反例见证）**：若存在实例/轨迹满足 $M_1$ 但不满足 $M_2$ 则不等价；双向无见证即语义等价（基于 Alloy / SMV 求解） | **天然免疫**纯重构、辅助层级调整与非实质性命名差异（只要可映射并保留外延集） | 要求需求已先形式化为基准模型/公式；不涵盖未形式化的自然语言常识，超求解器可表达子集则无法判定 |
| **Bian, Alam & Kienzle (2019, 2020)**, *Automated Grading of Class Diagrams*, *MODELS-C 2019* & *MODELS 2020*; **Boubekeur, Mussbacher & McIntosh (2020)**, *Automatic assessment of students' software models using a simple heuristic and machine learning*, *MODELS 2020* | 多解场景下 UML 领域模型自动评判 | 类、属性、关联、多重性与继承关系 | 待评模型 + 教师参考模型/可接受变体评分元模型 | **词法/同义词匹配 + 语义匹配 + 图结构匹配**（以及启发式规则/ML 评分），按模型要素汇总得分 | 显式针对“同一需求存在多种合法设计”，通过同义词库与等价模式规则认可合法变体 | 依赖人工预先维护“常见等价写法”和领域常识评分规则；未预见的合法新建模方案容易被低估 |
| **Cámara, Troya, Burgueño & Vallecillo (2023)**, *On the Assessment of Generative AI in Modeling Tasks: An Experience Report with ChatGPT and UML*, *SoSyM* 22:781–793 | LLM 驱动 UML 建模早期经验实证 | 完整 UML 模型及关键结构/行为概念 | 自然语言需求 + 生成 UML 模型 | 专家定性审查：语法正确性、语义正确性、可扩展性与提示词敏感度 | 由人类建模专家直接判断语义是否等价 | 依赖专家结合建模规范与领域背景手工裁定，揭示了高语法通过与深层语义/多视图弱项并存的剪刀差，但难大规模自动复现 |
| **Chen, Yang, Chen, López, Mussbacher & Varró (2023)**, *Automated Domain Modeling with Large Language Models: A Comparative Study*, *MODELS 2023* | LLM 自动领域建模定量基准评测 | 类、属性、关系三类核心要素 | 待评领域模型 + 专家参考模型 | 按要素类别分别统计 Precision / Recall / F1（发现 LLM 普遍呈现 **高 Precision、低 Recall**，且关系明显弱于类） | 通过参考模型语义对齐认可部分同义命名，但仍受限于单个专家模型口径 | 需领域专家制作参考模型来锚定隐含建模规范；遇到与参考模型结构差异较大的方案时易出现偏差 |
| **Min et al. (2023)**, *FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation*, *EMNLP 2023* | 长生成内容细粒度原子事实核验范式 | 不可再分的原子事实（Atomic Facts） | 待评长输出 + 可信知识源 | “**分解（Decompose）→ 检索与逐条核验（Verify）**”，以支持原子事实占比衡量 factual precision | 在自然语言语义等价层面判定事实是否被知识源支持，不要求字面匹配 | 仅支持知识源中可检索陈述；在无明确依据或受限于单向精度时，不能单独反映漏建率，需与召回配套 |
| **Jin, Jin, Li, Fang, Li, Chen & Luo (2025)**, *A System Model Generation Benchmark from Natural Language Requirements* (**SysMBench & SysMEval**), *arXiv:2508.03215* | SysML v2 端到端生成基准（151 场景）与语义指标 | 原子建模声明（Atomic Modeling Claims） | 待评生成模型 $S_p$ + 参考模型 $S_t$ + 异源 LLM 裁判（CoT） | 将 $S_p$ 与 $S_t$ 各自拆解为原子声明后双向语义对齐，计算 **SysM-P / SysM-R / SysMEval-F1**（主流 LLM 最高约 62%，同期 BLEU 仅约 4%） | 利用 LLM 裁判的 CoT 语义对齐绕过命名与文本顺序差异 | **两处关键局限**：① 以单一参考模型 $S_t$ 为真值，结构合法偏离可能压低 Precision/Recall；② 缺少显式 `unverifiable` 弃权态，且未说明先剥离注释以防止“注释正确、代码错误”干扰 |
| **Olivert-Iserte, Cibrián, Mendieta & Álvarez-Rodríguez (2027 online)**, *A multi-agent framework for standards-aligned semantic validation of SysML v2 models*, *Computer Standards & Interfaces*; **Bouamra et al. (2025)**, *SysTemp*, *arXiv:2506.21608*; **SysML v2 形式化验证脉络**（SysMD/Z3、Alloy、BIP/NuSMV/Imandra） | 无参考模型标准对齐验证与形式化反例检查 | ISO/IEC/IEEE 29148 规范化需求条款 / KerML 约束公式 / 状态机安全性质 | 书面自然语言需求 + 待检 SysML v2 模型 | 多智能体分步抽象、需求规范化与保守语义裁决；形式化引擎对可转译子集用 SMT / 模型检测输出确定性反例与可满足性见证 | 通过模型语义抽象与形式化语义映射吸收表层命名差异 | 明确区分书面需求与标准/领域前提；多智能体文献明确强调保守裁决以防误报，形式化方法对超可判定子集保持弃权 |

---

## 三、两类易误判情形的方法论边界

### 情形 A：命名不同但语义等价（Alternative / Equivalent Modeling）

SysML v2 具有高度表达灵活性。结合本论文诊断集人工裁定经验与 MDE 文献（Bian et al., 2019/2020; Maoz et al., 2011），评测标准必须明确放行以下 **4 类等价表达**，避免纯字符或严格 AST 名称匹配带来高误报：

1. **命名规范与同义表达**：例如 `startEngine` 与 `engineStart`、`boltLength` 与 `Bolt::length`、`VehicleOffSignal` 与 `OffSignal`；
2. **SysML v2 合法语法变体**：
   - 多重性简写 vs 显式展开（如 `part wheels : Wheel[4]` vs `part wheel1 : Wheel[1]; ... wheel4 : Wheel[1]`，见 `ann_122`）；
   - 重定义属性 vs 本位声明（`attribute :>> mass = 5.0;` vs `attribute mass : MassValue = 5.0;`）；
   - `interface def` 内嵌 `flow` vs `port` 配对 `connection` + 独立 `flow`；
   - `state def ... transition first ... accept ... then ...` vs `action def` 中 `accept` + 控制流 `succession`（需注意**前提是两者导出的有向迁移语义图必须确实保留全部应有分支**，不能借“另一种写法”掩盖路径丢失）；
3. **合理的辅助抽象与包组织**：如 `ann_122` 在需求未明写的情况下引入 `abstract part def MechanicalComponent` 和 `LawmowerValueDefinitions` 统一承载 `mass` 与值类型，只要未引入与需求矛盾的限制，属于合法工程抽象而非幻觉错误；
4. **约束/需求的等价挂接位置**：约束写在部件内部 `assert constraint` 或写入外部 `requirement def` 再 `satisfy`，只要语义主体一致，均应视为满足。

### 情形 B：证据来源分级与证据不足弃权（Written vs Derived vs Domain Rules）

为防止将模型没有义务满足的隐含常识混入错误率（或反之把明显遗漏放过），严格延续 [PHASE3_DESIGN_SPEC.md](PHASE3_DESIGN_SPEC.md) 的 **C5 三态保留协议**，并将裁决依据分为三级：

| 依据级别 | 定义 | 适用例子 | 评测处理规则 |
| --- | --- | --- | --- |
| **L1 书面直证（Written-Explicit）** | 需求文本明文陈述的对象、属性、数量、端口方向、状态/动作转移分支与逻辑约束 | “connecting rod offers two length-2 bolt variants”、“from paused ... resume to running or advance to stopped” | **直接作为强制核验义务**，缺失或违背直接计入 `violated_or_missing` |
| **L2 确定性结构/逻辑派生（Logically Derived）** | 仅需 L1 书面义务 + SysML v2 语言静态规则（Pilot AST、控制流/迁移有向边、约束引用闭包）即可逻辑推出，无需外部物理假设 | `vehicle.engine.cylinderCount == 4 implies usesFourCylinderActions` 存在但 `providePower4` 从未出现在约束表达式中 → 标志与动作发生性无约束绑定 | **计入语义缺口**，必须同时给出 L1 源句与 L2 结构/图见证 |
| **L3 领域规则/物理常识（Domain-Grounded）** | 依赖外部物理定律、单位换算体系（如 `1 SI::m == 1000 SI::mm`）或领域默认工程约定（如“共享测量基准下车高高于座椅高度”） | 单位制折算、未写明的默认安全边界或物理互斥公理 | **必须显式标注规则出处与假设前提**；除非评测前已在基准中冻结前提（见 [PHASE3_PROBLEM_EVIDENCE.md](PHASE3_PROBLEM_EVIDENCE.md#L20)），否则**不混入书面违背扣分** |

**三态输出硬性规定**：任一条义务或模型声明均须严格判定为以下三态之一，禁止在证据不足时强行二值化：
- `supported`（有明确源码锚点 + AST/结构语义一致支持）；
- `violated_or_missing`（明确违背书面约束、实体错建或必要结构/分支/绑定缺失）；
- `unverifiable`（跨多级间接引用、复杂物理公式、开放动力学行为等超出当前静态核查或上下文可见范围，**必须在最终报告中单独汇总 `Unverifiable%`**）。

---

## 四、用诊断集 3 个真实错例检验各类方法

本节从 [SILENT_SEMANTIC_ADJUDICATIONS.json](../results/rq1_open_coding/SILENT_SEMANTIC_ADJUDICATIONS.json) 抽取已确认语义缺口的 3 个典型案例（含 1 个同需求覆盖对照案例），实测各类方法在真实 SysML v2 输出上的适用性与盲区：

### 案例 1：割草机连杆螺栓错建 + 力端口缺方向（`ann_142` vs 对照 `ann_122`，样本 `dev_src05_092`）
- **书面需求**：`The connecting rod offers two length-2 bolt variants: 2.5-mass steel and 2.0-mass aluminum.` 且要求 `mating output and input force ports`（参见 [SILENT_SEMANTIC_ADJUDICATIONS.json](../results/rq1_open_coding/SILENT_SEMANTIC_ADJUDICATIONS.json#L138)）。
- **错例特征（`ann_142`, DeepSeek `vanilla_gcr`, `S1.4 + S1.1`）**：
  - 将变体直接建为 `part def SteelConnectingRod :> ConnectingRod` 与 `AluminumConnectingRod :> ConnectingRod`，源码中**没有任何 `Bolt` 定义或 `bolt` 用法**（[源码锚点](../results/rq1_open_coding/SILENT_SEMANTIC_ADJUDICATIONS.json#L4556-L4580)）；
  - `OutputForcePort`/`InputForcePort` 仅继承空标签 `port def ForcePort { attribute force : ISQ::ForceValue; }`，**缺失 `in`/`out` 方向修饰符**（[源码锚点](../results/rq1_open_coding/SILENT_SEMANTIC_ADJUDICATIONS.json#L4583-L4607)）。
- **对照组（`ann_122`, Qwen `vanilla_gcr`, `source_covered`）**：
  - 正确在 `ConnectingRod` 内建模 `variation part bolt : Bolt[1]` 与 `SteelBolt`/`AluminumBolt`，且端口使用 `out item force` / `in item force`；但同时引入了需求未明言的 `MechanicalComponent` 抽象与 `wheel1..wheel4` 展开写法（[源码](../results/rq1_open_coding/SILENT_SEMANTIC_ADJUDICATIONS.json#L140)）。
- **方法检验结论**：
  - *纯关键词/正则匹配*：**漏报**（`ann_142` 中同样出现 `steel`、`aluminum`、`length = 2`、`2.5`、`2.0` 与 `OutputForcePort`）；
  - *纯 ArDoCo（TEAM/MEAT）*：可借 `TEAM` 检出文本实体 `bolt` 缺失，但对 `port def` 内部缺 `in/out` 流向修饰符**不敏感**，且 `MEAT` 容易把 `ann_122` 中合法的 `MechanicalComponent` 误报为多余元素；
  - *原版 SysMEval（`arXiv:2508.03215`）*：官方提示词明确要求 `"IGNORE formatting or identifier NAMING differences if the structure and semantics match"`，因此比严格 AST 匹配更能包容 `ann_122` 的命名/数组展开等价表达，同时能检出 `ann_142` 缺失 `Bolt` 原子声明；但在极细粒度端口方向修饰符（`S1.1`）上仍可能出现模糊判断；
  - *SEQUAL 人工评估（Lindland et al., 1994）*：按 **Semantic Validity / Completeness** 逐项审阅，可精确捕捉 `S1.4` 错建与 `S1.1` 缺 `in`/`out` 方向，同时确认 `ann_122` 为合法辅助抽象。

### 案例 2：秒表状态机分支退化为单条线性序列（`ann_139`，样本 `dev_src05_094`）
- **书面需求**：`From the paused mode, receiving a vehicle off signal can either resume operation by transitioning back to running or advance to the stopped state.`（[SILENT_SEMANTIC_ADJUDICATIONS.json](../results/rq1_open_coding/SILENT_SEMANTIC_ADJUDICATIONS.json#L3852)）。
- **错例特征（`ann_139`, GLM `vanilla_gcr`, `S1.2`）**：
  - `ready`、`running`、`paused`、`stopped` 四个状态占位节点及 `pausedToRunning`、`pausedToStopped` 六个信号接收动作**全部存在**；
  - 更具欺骗性的是，**文件头部注释（第 7–15 行）完整写出了正确的状态转移表**；但主体 `StopwatchControllerBehavior` 却用一条裸顺序链 `first ready; then running; ... then paused; then pausedToRunning; then running; then pausedToStopped; then stopped; ...` 串死，按源码实际控制流有向边，从 `paused` 只能沿链走向 `running`，缺乏从 `paused` 直接分叉至 `stopped` 的分支边（[源码](../results/rq1_open_coding/SILENT_SEMANTIC_ADJUDICATIONS.json#L3854) 与 [PHASE3_PROBLEM_EVIDENCE.md](PHASE3_PROBLEM_EVIDENCE.md#L35)）。
- **方法检验结论**：
  - *ArDoCo / 元素存在性匹配 / Chen et al. MODELS 2023 节点级匹配*：**漏报或严重低估**（所有具名实体 100% 存在）；
  - *ADDiff / 行为轨迹语义差分（Maoz et al., *ASE 2011*）*：基于活动图执行轨迹与可达边抽取，可确定性检出 `paused -> stopped` 分支边缺失；
  - *原版 SysMEval（`arXiv:2508.03215`）*：若受文件头部注释（第 7–15 行）与动作命名 `pausedToStopped` 诱导，存在漏判风险——这属于公开 LLM 裁判方法固有的 **Threats to Validity**，必须在论文中如实披露并用 **SEQUAL 人工抽样审查**交叉校验；而静态控制流检查则归属本论文 **Agent 内部技术方案**，不单独包装为评测指标。

### 案例 3：车辆产品线配置标志与可选动作脱节（`ann_128`，样本 `dev_src04_079`）
- **书面需求**：`The superset model introduces compatibility constraints across structural and behavioral variation points. A four-cylinder engine pairs exclusively with a manual transmission and corresponding torque actions...`（[SILENT_SEMANTIC_ADJUDICATIONS.json](../results/rq1_open_coding/SILENT_SEMANTIC_ADJUDICATIONS.json#L2045)）。
- **错例特征（`ann_128`, Qwen `vanilla_gcr`, `S1.3`）**：
  - `VehicleSuperset` 同时声明了布尔属性 `usesFourCylinderActions : Boolean`、`usesSixCylinderActions : Boolean` 与可选动作 `action providePower4 : ProvidePower4[0..1]`、`action providePower6 : ProvidePower6[0..1]`；
  - 但模型中所有 `assert constraint` 仅把 `engine.cylinderCount` 约束到上述布尔属性，**没有任何约束将布尔属性或 `cylinderCount` 与 `providePower4` / `providePower6` 的实际发生或重数绑定**（[源码锚点](../results/rq1_open_coding/SILENT_SEMANTIC_ADJUDICATIONS.json#L2273-L2321)）。
- **方法检验结论**：
  - *实体存在性 / 词法规则匹配*：**完全漏报**（属性、动作和约束关键词全部齐全）；
  - *CDDiff / 形式化约束见证（Maoz et al., *ECOOP 2011*）*：对可编码进 Alloy/SMT 的约束子集，可直接构造反例赋值 `(cylinderCount = 4, usesFourCylinderActions = true, providePower4.size = 0)`，确定性极强；但在自然语言自动转译上覆盖范围受限；
  - *原版 SysMEval + SEQUAL 人工审查*：两者无需局限求解器可编码子集即可覆盖开放需求，其中 `SysMEval` 偏重高层原子声明对齐（对细微“悬空布尔标志”仍可能漏报），而 **SEQUAL** 人工评估可明确依据 `Semantic Validity/Completeness` 确认该类约束脱节。

### 检验汇总矩阵（均为文献公开方法）

| 公开方法类别（出处） | 案例 1 (`ann_142` 螺栓错建+缺端口方向) | 案例 2 (`ann_139` 秒表分支线性化) | 案例 3 (`ann_128` 配置标志—动作脱节) | 误杀 `ann_122` 等价写法风险 |
| --- | --- | --- | --- | --- |
| 词法/关键词正则规则 | 漏报（仅部分匹配材料与端口名） | 完全漏报 | 完全漏报 | 低 |
| ArDoCo `TEAM/MEAT` (Keim et al., *ICSA 2023*) | 检出缺 `Bolt`，漏报端口方向 | 完全漏报 | 完全漏报 | 中高（易误杀辅助抽象 `MEAT`） |
| 要素/图结构 P/R/F1 (Chen et al., *MODELS 2023*) | 检出实体缺失，难判别深层约束 | 实体全在，仅边缘拓扑能反映部分差异 | 完全漏报 | 中（受图粒度与 `wheel[4]` 写法影响） |
| **原版 `SysMEval` (Jin et al., *arXiv:2508.03215*)** | 可识别缺 `Bolt`，放行等价命名；端口方向稳定性待校准 | 易被头部注释误导而漏报（需列为效度威胁） | 易漏报细微“悬空标志”脱节 | 中低（Prompt 明确要求忽略命名/格式差异） |
| 形式化差分 `CDDiff`/`ADDiff`/SMT (Maoz et al., 2011) | 对可转译性质准确，但覆盖窄 | 迁移图/追踪轨迹可精确证伪 | 可构造反例赋值，前提是可编码 | **极低**（严格语义等价免疫重构） |
| **SEQUAL 人工专家评审 (Lindland et al., *IEEE SW 1994*)** | **精准裁定 `S1.4 + S1.1`** | **精准裁定 `S1.2`** | **精准裁定 `S1.3`** | **极低**（明确放行合理抽象与等价写法） |

---

## 五、本论文最终采用的公开评价标准与实验口径

结合文献调研与上述三案例检验证据，本论文**严格使用公开已发表的指标与评价框架，不自创指标**。

### 5.1 公开评价指标与三种语义评价各自能证明什么

1. **主线一（回答“模型能否编译、修复是否取得进展”）**
   - **`CSR@1` / `CSR@4`**：明确定义为“**同一条顺序修复轨迹在前 1 / 4 次调用内至少一次编译通过**”，从而与独立采样的 `pass@k` 区分（现行计算见 [run_baselines.py](../eval/run_baselines.py#L408)）；输入为 OMG Pilot `0.63.1` 每轮诊断，分母为该分片全部有效样本 $N$；
   - **跨轮错误数收敛与推理/截断成本**：统计每轮 `severity=error` 收敛轨迹、调用与 Token 开销及截断率；
   - **RQ1 诊断指标**：`Regress%`、`Del2Pass%` 保留为 RQ1 机制诊断指标，不替代主指标；
   - **标准统计检验**：二元通过结果采用精确 **McNemar + Holm-Bonferroni**；多轮或连续指标按需求配对并报告置信区间（配对 Bootstrap 95% CI），可配对使用 **Wilcoxon Signed-Rank**，效应量优先报告 **配对差（paired difference）** 或 **配对秩二列相关（paired rank-biserial correlation）**。

2. **主线二（回答“生成模型是否符合原始需求”）——三种语义评价的角色分工**

| 评价方法 | 在论文中承担的角色与能证明什么 | 输入、匹配/解析口径与分母聚合 | 适用边界与审慎声明 |
| --- | --- | --- | --- |
| **`SysMEval-P / R / F1`**（[arXiv:2508.03215](https://arxiv.org/abs/2508.03215)） | **衡量生成模型与参考模型的语义一致性。** 说明在忽略表层命名与格式差异后，生成模型在多大比例上覆盖了参考模型的原子建模声明且无无据偏差。 | 官方提示词 [sysm-eval-p.txt](../eval/templates/sysm-eval-p.txt) / [sysm-eval-r.txt](../eval/templates/sysm-eval-r.txt) **只接收生成模型与参考模型（不直接读取原始需求）**；关键字绑定修复上游 [get_sysm_eval.py](../data/raw/src01_02_cmu_gcr_sysmbench/sysmbench_original_upstream/src/metrics/get_sysm_eval.py#L96) 第 96/98 行传反 bug。汇总同时并列报告：**全有效样本均值（双零 `P=R=0` 按 `F1=0` 计入）**、**宏平均调和 F1** 与 **CMU 复现口径**（[summarize_gpt41_scores.py](../data/raw/src01_02_cmu_gcr_sysmbench/evaluation_scripts/summarize_gpt41_scores.py#L160) 跳过 `P=R=0` 后退出分母）。 | 原论文确实报告了 17 个模型中最高约 62% F1；30 条定向开发样本适合检查裁判行为，若要与该数字直接排名，需保持相同样本、裁判及汇总口径；外部裁判只在输出冻结后评分，绝不回流给 Agent。 |
| **实体与关系 `P / R / F1`**（[Chen et al., MODELS 2023](https://doi.org/10.1109/MODELS58315.2023.00037) · [topo_metrics.py](../eval/topo_metrics.py#L117)） | **衡量可复算的结构匹配程度。** 在零 LLM 裁判随机性的前提下，量化实体与结构关系的召回与精确匹配程度。 | 输入：Pilot 解析出的生成语义模型与参考语义模型。公开本地匹配规则（[topo_metrics.py](../eval/topo_metrics.py#L117)）：实体要求粗粒度家族（`fam`）相同，且归一化名称精确一致或词元 Jaccard $\ge 0.50$ 做 1 对 1 贪心匹配；关系要求 `kind` 相同且两端点满足同等条件。聚合报告全样本口径（未编译记 0）与编译通过交集口径。 | 受限于规则匹配的颗粒度与参考模型单解写法，不能直接替代语义一致性与行为/约束验证。 |
| **基于 SEQUAL 的人工盲审**（Lindland, Sindre & Sølvberg, *IEEE Software 1994*） | **三者中唯一直接对照书面需求与生成模型的评价项。** 分别判断模型表达了哪些错误或矛盾的内容（Semantic Validity）、遗漏了哪些应表达的内容（Semantic Completeness）。 | 输入：原始书面需求 + 生成模型源码。现有 30 条（覆盖 20 条不同需求，见 [AGENT_WORK_REPORT.md](../results/rq1_open_coding/AGENT_WORK_REPORT.md#L40)）为 Agent Coder 1 的定向裁定，可用于检验/校准；`ann_139` 可用于检验注释诱导，但是否真的被误导仍待真实裁判实测。 | **人类一致性 $\kappa$ 须等两名人员独立评分后再报告**，严禁用单一 Agent 裁定充当人类双盲一致性。 |

- *(注：文本表面指标 `BLEU` / `CodeBLEU` 已按前期决议排除；`BERTScore` 仅按需作附录参考。)*

### 5.2 评测公平性与 Threats to Validity 披露

1. **严格隔离“Agent 内部机制”与“论文外部评测指标”**：
   - 控制流分支、端口方向、约束符号绑定等静态检查归入 **Agent 内部找错与修复机制**，绝不包装为自创评测指标；外部裁判只在模型输出冻结后评分，评分绝不回流给 Agent 参与循环。
2. **如实披露公开指标的固有边界（Threats to Validity）**：
   - 如实说明 `SysMEval` 的两项公开边界：① 仅对照单个参考模型（不读书面需求）；② 作为 LLM 裁判可能受源码注释影响（待后续在 30 条样本含 `ann_139` 上实测检验）。同时显式披露 CMU 汇总脚本跳过 `P=R=0` 分母效应，并用并列全样本口径消除歧义。

### 5.3 衡量“做到什么程度”的公开参照基准

在严格同预算（总调用次数 $\le 4$、开启默认 Thinking、相同 API 参数）对比下，论文通过两重公开参照来评判工作做到什么程度：

| 评价层级 | 公开参照基准 | 主线一（能否编译、修复是否进步）达标标准 | 主线二（是否符合原始需求）达标标准 |
| --- | --- | --- | --- |
| **内部强基线对比** | 同 3 个锁定基座模型下的 `Zero-Shot`、`Few-Shot`、`CoT` 与 `Vanilla GCR` | 同预算 `CSR@4` 相对 `Vanilla GCR` 呈 **统计显著提升**（McNemar + Holm $p < 0.05$），且错误收敛更快 | `SysMEval-F1` 与实体/关系 `P/R/F1` 按需求配对显著超越同模型 `Vanilla GCR`（Wilcoxon + 配对差/秩二列相关 + Holm），且 **SEQUAL 人工盲审** 确认 Validity / Completeness 同步改善 |
| **外部公开论文对比** | `SysMBench` ([arXiv:2508.03215](https://arxiv.org/abs/2508.03215)) 公开结果（17 模型最高约 62% F1，同类样本/裁判/汇总条件下比对） | 报告在同源 `Split 2A` 上的 `CSR@1` / `CSR@4` 提升幅度 | 在可比样本与公开汇总口径下汇报 `SysMEval-P/R/F1` 并定位绝对水平 |
| **消融闭环验证** | 逐模块消融对比 | 去掉局部切片修复 / 防退化回滚后 `CSR@4` 或错误稳定性显著恶化 | 去掉契约约束 / 控制流·端口·约束静态审查后 `SysMEval-F1` 与结构 F1 显著回落 |

---

## 六、参考文献索引

1. Lindland, O. I., Sindre, G., & Sølvberg, A. (1994). Understanding Quality in Conceptual Modeling. *IEEE Software*. (及 Krogstie 后续扩展的 SEQUAL 框架).
2. Keim, J., Corallo, S., Fuchß, D., & Koziolek, A. (2023). Detecting Inconsistencies in Software Architecture Documentation Using Traceability Link Recovery. *ICSA 2023* (ArDoCo / TEAM / MEAT).
3. Fuchß, D., Hey, T., Keim, J., Liu, H., Ewald, N., Thirolf, T., & Koziolek, A. (2025). LiSSA: Toward Generic Traceability Link Recovery through Retrieval-Augmented Generation. *ICSE 2025*.
4. Maoz, S., Ringert, J. O., & Rumpe, B. (2010–2011). A Manifesto for Semantic Model Differencing (*MoDELS 2010 Workshops*); CDDiff: Semantic Differencing for Class Diagrams (*ECOOP 2011*); ADDiff: Semantic Differencing for Activity Diagrams (*ASE 2011*).
5. Bian, W., Alam, O., & Kienzle, J. (2019, 2020). Automated Grading of Class Diagrams (*MODELS-C 2019* / *MODELS 2020*); Boubekeur, Y., Mussbacher, G., & McIntosh, S. (2020). Automatic assessment of students' software models using a simple heuristic and machine learning (*MODELS 2020*).
6. Cámara, J., Troya, J., Burgueño, L., & Vallecillo, A. (2023). On the Assessment of Generative AI in Modeling Tasks: An Experience Report with ChatGPT and UML. *Software and Systems Modeling (SoSyM)*, 22, 781–793.
7. Chen, K., Yang, Y., Chen, B., López, J. A. H., Mussbacher, G., & Varró, D. (2023). Automated Domain Modeling with Large Language Models: A Comparative Study. *MODELS 2023*.
8. Min, S., Krishna, K., Lyu, X., Lewis, M., Yih, W.-t., Koh, P. W., Iyyer, M., Zettlemoyer, L., & Hajishirzi, H. (2023). FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation. *EMNLP 2023*.
9. Jin, D., Jin, Z., Li, L., Fang, Z., Li, J., Chen, X., & Luo, Y. (2025). A System Model Generation Benchmark from Natural Language Requirements (SysMBench / SysMEval). *arXiv:2508.03215*.
10. Olivert-Iserte, J. F., Cibrián, E., Mendieta, R., & Álvarez-Rodríguez, J. M. (2027 online). A multi-agent framework for standards-aligned semantic validation of SysML v2 models. *Computer Standards & Interfaces*; Bouamra, Y., Yun, B., Poisson, A., & Armetta, F. (2025). SysTemp: A Multi-Agent System for Template-Based Generation of SysML v2. *arXiv:2506.21608*.
