# 自然语言需求与系统模型语义一致性文献调研及论文评测标准

本文对应[研究计划](../../RESEARCH_PLAN.md)中的需求一致性评价。2026-12-16 对照[第二章修订表](RELATED_WORK_COMPARISON_CH2_REVISED.md)更新方法归属、评分分母和验证边界。文献中的研究结果、本文的实现选择和待验证的判断分别列示。

---

## 一、评价依据与本文的实现选择

> 生成阶段使用的检查规则是待测方法。独立评价在输出冻结后进行，参考模型、评审清单和裁判分不进入生成与修复流程。

1. **主线一（模型能否编译、修复是否取得进展）——`CSR@1` / `CSR@4` 与跨轮收敛标准**
   - 直接依托固定版本 OMG SysML v2 Pilot `0.63.1`，采用可与文献严格区分的定义：
     - **`CSR@1` / `CSR@4`**：明确定义为“**同一条顺序修复轨迹在前 1 / 4 次调用内至少一次编译通过**”，从而与独立采样的 `pass@k` 区分（现行计算见 [run_baselines.py](../eval/run_baselines.py#L408)）；
     - **跨轮错误数收敛与错误持续性**：统计每轮 `severity=error` 数量变化与调用/Token/截断成本（对齐 CMU `Generate-Compile-Repair-SysMLv2` 思路）；
     - **`Regress%`、`Del2Pass%`**：明确保留为 **RQ1 诊断指标**，辅助解释修复稳健性；
     - **标准配对统计检验**：二元 `CSR` 采用精确 **McNemar** + **Holm-Bonferroni** 多重校正；多轮或连续指标按需求配对并报告 **配对 Bootstrap 95% 置信区间**，配对检验可用 **Wilcoxon Signed-Rank**，效应量优先报告 **配对差（paired difference）** 或 **配对秩二列相关（paired rank-biserial correlation）**。
2. **主线二（生成模型是否符合原始需求）**
   - 自动比较分别观察参考声明和结构对应，人工核查直接追溯书面要求。三者的输入与适用范围不同。内部规则的触发率不能用于估计真实缺陷率。
     1. **参考声明对齐**。采用 [Jin 等的 SysMEval](https://arxiv.org/abs/2508.03215)。[精度](../eval/templates/sysm-eval-p.txt)和[召回](../eval/templates/sysm-eval-r.txt)分别从生成稿和参考稿出发，两个方向都不直接读原需求。
     2. **结构匹配**。借鉴 [Chen 等的领域模型比较](https://doi.org/10.1109/MODELS58315.2023.00037)，在 [Pilot 解析结果上自行实现](../eval/topo_metrics.py#L117)类别、名称和端点匹配。
     3. **书面需求核查**。从[概念模型质量](https://doi.org/10.1109/52.268955)与 [SEQUAL](https://doi.org/10.1007/978-3-319-42512-2_3)借鉴有效性和完整性维度，从 FActScore 借鉴细粒度核验。本文另行设计需求端清单、双人判读、未知状态和跨版本迁移统计。

---

## 二、入选文献与带出处的方法对照表

> **说明**：下表严格保留可核验的原文出处、判定单位、输入前提与指标边界；对于仅依据文献综述确认存在但未获取精确页码/分项数字的条目，不做臆测补充。

| 文献与原文出处 | 研究脉络 | 判定单位 | 所需输入 | 正确性依据与核心指标 | 如何处理“命名不同但语义等价” | 书面需求 vs 领域规则边界 & 证据不足处理 |
| --- | --- | --- | --- | --- | --- | --- |
| Lindland、Sindre 与 Sølvberg（1994）及 Krogstie（2016） | 概念模型质量与 SEQUAL | 模型陈述与领域知识 | 模型、建模语言、领域与受众 | 区分语法、语义与理解等维度，分别考察错误陈述和遗漏 | 表达形式不同仍可承载相同含义 | 本文限定到书面要求，双评和弃权规则另行设计 |
| **Keim, Corallo, Fuchß & Koziolek (2023)**, *Detecting Inconsistencies in Software Architecture Documentation Using Traceability Link Recovery* (**ArDoCo / SWATTR**), *ICSA 2023* | 需求/架构文档 ↔ 架构模型双向追踪与不一致检测 | 文档句子中的文本实体 ↔ 架构模型组件/接口 | 自然语言文档 + 形式化架构模型（**无需参考模型**） | 借助 TLR 建链识别 **TEAM**（*Text Entity Absent from Model*，漏建）与 **MEAT**（*Model Entity Absent from Text*，未文档化元素），指标为 P / R / F1 | 通过词形归一化、文本相似度与上下文启发式匹配缓解别名与缩写 | 仅聚焦实体存在与显式提及，不推导隐含领域约束；未建链元素标记为潜在不一致交人工核查 |
| **Fuchß, Hey, Keim, Liu, Ewald, Thirolf & Koziolek (2025)**, *LiSSA: Toward Generic Traceability Link Recovery through Retrieval-Augmented Generation*, *ICSE 2025* | 跨制品通用追踪链接恢复（需求 ↔ 模型/代码） | 跨制品元素对（需求句 ↔ 模型/代码片段） | 源制品文本 + 目标制品（**无需参考模型**） | RAG 检索候选 + LLM 语义判定链路是否成立，汇报 Precision / Recall / F1 | 借助向量语义检索与 LLM 上下文推理跨过同义词及抽象层级差异 | 聚焦源—目标显式语义关联，不自带领域物理定律推导；对低置信度链路仍存在漏判/误判风险，缺乏形式化反例 |
| Maoz、Ringert 与 Rumpe（2011），CDDiff 与 ADDiff | 形式化模型语义差分 | 对象模型或执行轨迹 | 两个语义可比较的模型 | 寻找一个版本允许而另一个版本不允许的见证 | 允许在明确对应关系下比较不同表示 | 受编码、语义范围和求解边界限制。有限搜索无反例不能推出任意 SysML 模型等价 |
| **Bian, Alam & Kienzle (2019, 2020)**, *Automated Grading of Class Diagrams*, *MODELS-C 2019* & *MODELS 2020*; **Boubekeur, Mussbacher & McIntosh (2020)**, *Automatic assessment of students' software models using a simple heuristic and machine learning*, *MODELS 2020* | 多解场景下 UML 领域模型自动评判 | 类、属性、关联、多重性与继承关系 | 待评模型 + 教师参考模型/可接受变体评分元模型 | **词法/同义词匹配 + 语义匹配 + 图结构匹配**（以及启发式规则/ML 评分），按模型要素汇总得分 | 显式针对“同一需求存在多种合法设计”，通过同义词库与等价模式规则认可合法变体 | 依赖人工预先维护“常见等价写法”和领域常识评分规则；未预见的合法新建模方案容易被低估 |
| **Cámara, Troya, Burgueño & Vallecillo (2023)**, *On the Assessment of Generative AI in Modeling Tasks: An Experience Report with ChatGPT and UML*, *SoSyM* 22:781–793 | LLM 驱动 UML 建模早期经验实证 | 完整 UML 模型及关键结构/行为概念 | 自然语言需求 + 生成 UML 模型 | 专家定性审查：语法正确性、语义正确性、可扩展性与提示词敏感度 | 由人类建模专家直接判断语义是否等价 | 依赖专家结合建模规范与领域背景手工裁定，揭示了高语法通过与深层语义/多视图弱项并存的剪刀差，但难大规模自动复现 |
| Chen 等（2023），Automated Domain Modeling with Large Language Models | 领域建模比较 | 领域模型要素 | 生成模型、专家参考模型 | 在 10 个案例上评价建模结果 | 受参考解和对应规则影响 | 本文的 Pilot 类别、词元阈值与端点算法独立说明 |
| **Min et al. (2023)**, *FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation*, *EMNLP 2023* | 长生成内容细粒度原子事实核验范式 | 不可再分的原子事实（Atomic Facts） | 待评长输出 + 可信知识源 | “**分解（Decompose）→ 检索与逐条核验（Verify）**”，以支持原子事实占比衡量 factual precision | 在自然语言语义等价层面判定事实是否被知识源支持，不要求字面匹配 | 仅支持知识源中可检索陈述；在无明确依据或受限于单向精度时，不能单独反映漏建率，需与召回配套 |
| Jin 等（2025），SysMBench 与 SysMEval | 151 个场景、17 个模型 | 原子建模声明 | 生成稿、参考稿和模型裁判 | 两个方向分别求 P 与 R，再计算 F1 | 模板允许在结构和语义一致时忽略命名、格式差异 | 缺少书面需求输入。模板未单列证据不足，需另报评分失败 |
| [Olivert-Iserte 等](https://doi.org/10.1016/j.csi.2026.104191)，2027 年 1 月卷期 | 标准对齐语义验证 | 规范化需求 | 书面需求和 SysML v2 模型 | 摘要描述模型抽象、需求规范化、标准判断、覆盖与补丁建议 | 需检查摘要对作用域和绑定的保留 | [作者相关原型](https://github.com/pepe-olivert/SysMLv2_LLM-as-a-Judge/blob/525e01ba4d705959b4c926e2747c249a57eebc1c/main.py#L343-L364)含部分满足和不适用。不能从中推定期刊实验具有相同的未知或回滚规则 |

---

## 三、两类易误判情形的方法论边界

### 情形 A　如何核实不同表达是否等价

以下四类变化可能保留原意。判定依据是原要求在改写后的模型中是否仍然成立。若无法确认对象的对应关系或约束的实际作用范围，应单列证据不足。

1. **命名规范与同义表达**：例如 `startEngine` 与 `engineStart`、`boltLength` 与 `Bolt::length`、`VehicleOffSignal` 与 `OffSignal`；
2. **结构与行为的不同写法**。以下写法需逐项核对角色、数量、继承、绑定和可达路径。
   - 多重性简写 vs 显式展开（如 `part wheels : Wheel[4]` vs `part wheel1 : Wheel[1]; ... wheel4 : Wheel[1]`，见 `ann_122`）；
   - 重定义属性 vs 本位声明（`attribute :>> mass = 5.0;` vs `attribute mass : MassValue = 5.0;`）；
   - `interface def` 内嵌 `flow` vs `port` 配对 `connection` + 独立 `flow`；
   - `state def ... transition first ... accept ... then ...` vs `action def` 中 `accept` + 控制流 `succession`（需注意**前提是两者导出的有向迁移语义图必须确实保留全部应有分支**，不能借“另一种写法”掩盖路径丢失）；
3. **合理的辅助抽象与包组织**：如 `ann_122` 在需求未明写的情况下引入 `abstract part def MechanicalComponent` 和 `LawmowerValueDefinitions` 统一承载 `mass` 与值类型，只要未引入与需求矛盾的限制，属于合法工程抽象而非幻觉错误；
4. **约束的挂接位置**。部件内的 `assert constraint` 与外部 `requirement def` 及 `satisfy` 具有不同的建模作用。须检查主体、绑定、作用域及实际生效条件，不能凭同名主体认定等价。

### 情形 B：证据来源分级与证据不足弃权（Written vs Derived vs Domain Rules）

为防止将模型没有义务满足的隐含常识混入错误率（或反之把明显遗漏放过），严格延续 [PHASE3_DESIGN_SPEC.md](PHASE3_DESIGN_SPEC.md) 的 **C5 三态保留协议**，并将裁决依据分为三级：

| 依据级别 | 定义 | 适用例子 | 评测处理规则 |
| --- | --- | --- | --- |
| **L1 书面直证（Written-Explicit）** | 需求文本明文陈述的对象、属性、数量、端口方向、状态/动作转移分支与逻辑约束 | “connecting rod offers two length-2 bolt variants”、“from paused ... resume to running or advance to stopped” | **直接作为强制核验义务**，缺失或违背直接计入 `violated_or_missing` |
| **L2 确定性结构/逻辑派生（Logically Derived）** | 仅需 L1 书面义务 + SysML v2 语言静态规则（Pilot AST、控制流/迁移有向边、约束引用闭包）即可逻辑推出，无需外部物理假设 | `vehicle.engine.cylinderCount == 4 implies usesFourCylinderActions` 存在但 `providePower4` 从未出现在约束表达式中 → 标志与动作发生性无约束绑定 | **计入语义缺口**，必须同时给出 L1 源句与 L2 结构/图见证 |
| **L3 领域规则/物理常识（Domain-Grounded）** | 依赖外部物理定律、单位换算体系（如 `1 SI::m == 1000 SI::mm`）或领域默认工程约定（如“共享测量基准下车高高于座椅高度”） | 单位制折算、未写明的默认安全边界或物理互斥公理 | **必须显式标注规则出处与假设前提**；除非评测前已在基准中冻结前提，否则**不混入书面违背扣分** |

**三态输出硬性规定**：任一条义务或模型声明均须严格判定为以下三态之一，禁止在证据不足时强行二值化：
- `supported`（有明确源码锚点 + AST/结构语义一致支持）；
- `violated_or_missing`（明确违背书面约束、实体错建或必要结构/分支/绑定缺失）；
- `unverifiable`（跨多级间接引用、复杂物理公式、开放动力学行为等超出当前静态核查或上下文可见范围，**必须在最终报告中单独汇总 `Unverifiable%`**）。

---

## 四、用三个开发案例设计评价检查

> 以下为早期开发案例和待检验的判断，未在这些案例上逐一运行所列外部方法，也未完成独立人工双评。保留原始观察，不将预期检出能力作为实测结果。七模型定量材料另见[开发报告](AUDIT_REPORT_7MODEL_PURE65K.md)。

### 案例 1：割草机连杆螺栓错建 + 力端口缺方向（定性例 `dev_src05_092`）
- **书面需求**：`The connecting rod offers two length-2 bolt variants: 2.5-mass steel and 2.0-mass aluminum.` 且要求 `mating output and input force ports`。
- **错例特征（`S1.4 + S1.1`）**：
  - 将变体直接建为 `part def SteelConnectingRod :> ConnectingRod` 与 `AluminumConnectingRod :> ConnectingRod`，源码中**没有任何 `Bolt` 定义或 `bolt` 用法**；
  - `OutputForcePort`/`InputForcePort` 仅继承空标签 `port def ForcePort { attribute force : ISQ::ForceValue; }`，**缺失 `in`/`out` 方向修饰符**。
- **对照组（`source_covered`）**：
  - 正确在 `ConnectingRod` 内建模 `variation part bolt : Bolt[1]` 与 `SteelBolt`/`AluminumBolt`，且端口使用 `out item force` / `in item force`；但同时引入了需求未明言的 `MechanicalComponent` 抽象与 `wheel1..wheel4` 展开写法。
- **待核对的方法差异**
  - *关键词匹配* 可能漏报。错误稿中同样出现 `steel`、`aluminum`、`length = 2`、`2.5`、`2.0` 与 `OutputForcePort`。
  - *纯 ArDoCo（TEAM/MEAT）*：可借 `TEAM` 检出文本实体 `bolt` 缺失，但对 `port def` 内部缺 `in/out` 流向修饰符**不敏感**，且 `MEAT` 容易把对照组中合法的 `MechanicalComponent` 误报为多余元素；
  - *SysMEval* 的模板要求结构和语义等价时忽略命名与格式差异。需检查是否同时识别缺失的 `Bolt` 和端口方向。
  - *本文人工评审* 分开核查 `S1.4` 的错建、`S1.1` 的端口方向与辅助抽象的合理性。

### 案例 2：秒表状态机分支退化为单条线性序列（定性例 `dev_src05_094`）
- **书面需求**：`From the paused mode, receiving a vehicle off signal can either resume operation by transitioning back to running or advance to the stopped state.`。
- **错例特征（`S1.2`）**：
  - `ready`、`running`、`paused`、`stopped` 四个状态占位节点及 `pausedToRunning`、`pausedToStopped` 六个信号接收动作**全部存在**；
  - 更具欺骗性的是，**文件头部注释完整写出了正确的状态转移表**；但主体 `StopwatchControllerBehavior` 却用一条裸顺序链 `first ready; then running; ... then paused; then pausedToRunning; then running; then pausedToStopped; then stopped; ...` 串死，按源码实际控制流有向边，从 `paused` 只能沿链走向 `running`，缺乏从 `paused` 直接分叉至 `stopped` 的分支边。
- **待核对的方法差异**
  - *实体存在性匹配* 只能确认具名实体出现，需要另查分支边。
  - *轨迹差分* 可借鉴 ADDiff 的见证思路，先确认分支语义能否保真转译，再检查 `paused -> stopped`。
  - *SysMEval* 可能受到文件头注释与动作名 `pausedToStopped` 的影响。可对同一正文做保留与去除注释的敏感性检查，再由人员独立核对控制流。

### 案例 3：车辆产品线配置标志与可选动作脱节（定性例 `dev_src04_079`）
- **书面需求**：`The superset model introduces compatibility constraints across structural and behavioral variation points. A four-cylinder engine pairs exclusively with a manual transmission and corresponding torque actions...`。
- **错例特征（`S1.3`）**：
  - `VehicleSuperset` 同时声明了布尔属性 `usesFourCylinderActions : Boolean`、`usesSixCylinderActions : Boolean` 与可选动作 `action providePower4 : ProvidePower4[0..1]`、`action providePower6 : ProvidePower6[0..1]`；
  - 但模型中所有 `assert constraint` 仅把 `engine.cylinderCount` 约束到上述布尔属性，**没有任何约束将布尔属性或 `cylinderCount` 与 `providePower4` / `providePower6` 的实际发生或重数绑定**。
- **待核对的方法差异**
  - *实体存在性检查* 可确认属性、动作和约束关键词齐全，仍需分别核查其绑定关系。
  - *形式化约束见证* 可尝试赋值 `(cylinderCount = 4, usesFourCylinderActions = true, providePower4.size = 0)`。须确认其满足其他前提且准确表达原需求，尚未验证为实际可达反例。
  - *需求核查* 直接检查配置标志是否约束动作发生，并与 SysMEval 对参考声明的判断并列。

### 待检验的案例与证据

| 方法 | 案例 1（`ann_142`） | 案例 2（`ann_139`） | 案例 3（`ann_128`） | 等价对照（`ann_122`） |
| --- | --- | --- | --- | --- |
| 关键词 | 检查材料与部件的归属 | 区分动作名和分支边 | 查标志是否实际生效 | 核对同义改名 |
| 文本与模型追踪 | 查 `Bolt` 是否对应 | 查关系级覆盖 | 查条件与动作的关联 | 核对辅助抽象 |
| 本地实体与关系 F1 | 查实体和方向 | 查分支拓扑 | 查约束是否进入图 | 核对数组展开 |
| SysMEval | 比较缺件与方向判断 | 对照注释影响 | 记录对悬空标志的判断 | 复核命名与格式变化 |
| 形式化差分 | 明确可编码性质 | 查缺失轨迹 | 验证候选反例 | 写明搜索边界 |
| 本文独立人工核查 | 分判 S1.4 与 S1.1 | 定位 S1.2 分支 | 定位 S1.3 约束 | 记录等价理由及分歧 |

---

## 五、论文评价设计与实验口径

公开方法提供比较依据。本文的适配规则、评审流程和统计分母须随实验版本记录。

### 5.1 公开评价指标与三种语义评价各自能证明什么

1. **主线一（回答“模型能否编译、修复是否取得进展”）**
   - **`CSR@1` / `CSR@4`**：明确定义为“**同一条顺序修复轨迹在前 1 / 4 次调用内至少一次编译通过**”，从而与独立采样的 `pass@k` 区分（现行计算见 [run_baselines.py](../eval/run_baselines.py#L408)）；输入为 OMG Pilot `0.63.1` 每轮诊断，分母为该分片全部有效样本 $N$；
   - **跨轮错误数收敛与推理/截断成本**：统计每轮 `severity=error` 收敛轨迹、调用与 Token 开销及截断率；
   - **RQ1 诊断指标**：`Regress%`、`Del2Pass%` 保留为 RQ1 机制诊断指标，不替代主指标；
   - **标准统计检验**：二元通过结果采用精确 **McNemar + Holm-Bonferroni**；多轮或连续指标按需求配对并报告置信区间（配对 Bootstrap 95% CI），可配对使用 **Wilcoxon Signed-Rank**，效应量优先报告 **配对差（paired difference）** 或 **配对秩二列相关（paired rank-biserial correlation）**。

2. **主线二（回答“生成模型是否符合原始需求”）——三种语义评价的角色分工**

| 评价方法 | 在论文中承担的角色与能证明什么 | 输入、匹配/解析口径与分母聚合 | 适用边界与审慎声明 |
| --- | --- | --- | --- |
| **SysMEval-P / R / F1** | 生成稿和参考稿之间的声明对应 | [两项判定](../eval/sysm_eval.py#L110-L129)分别得到 P 和 R。[汇总](../eval/sysm_eval.py#L200-L245)列出全部提交、有效、失败和双零数。全有效样本 F1 均值纳入双零，另报非双零均值、平均 P 与 R 的调和均值和失败计零的全提交均值 | 实际请求数随批处理和重试变化。样本、裁判和分母未对齐时不能与原论文排名 |
| **实体与关系 `P / R / F1`**（本文适配，参考 [Chen et al., MODELS 2023](https://doi.org/10.1109/MODELS58315.2023.00037) · [topo_metrics.py](../eval/topo_metrics.py#L117)） | **衡量可复算的结构匹配程度。** 在零 LLM 裁判随机性的前提下，量化实体与结构关系的召回与精确匹配程度。 | 输入：Pilot 解析出的生成语义模型与参考语义模型。公开本地匹配规则（[topo_metrics.py](../eval/topo_metrics.py#L117)）：实体要求粗粒度家族（`fam`）相同，且归一化名称精确一致或词元 Jaccard $\ge 0.50$ 做 1 对 1 贪心匹配；关系要求 `kind` 相同且两端点满足同等条件。聚合报告全样本口径（未编译记 0）与编译通过交集口径。 | 受限于规则匹配的颗粒度与参考模型单解写法，不能直接替代语义一致性与行为/约束验证。 |
| **本文的书面需求独立双评** | 核查模型的错建、矛盾和遗漏，追踪前后版本的新增、损失与未知 | 只看原始需求和待审源码，按[义务清单草案](../results/phase3_thesis_agent/b1_obligations_v2/OBLIGATIONS_V2_REVIEW_GUIDE.md)独立复核后冻结。历史 30 条为 Agent Coder 1 的定向判读（Git `de0fc1a99:research/results/rq1_open_coding/AGENT_WORK_REPORT.md` 第 40–42 行） | 仅当两名人员独立评分后报告裁决前的一致率、分歧表及可计算的 κ。历史单方判读只用于校准 |

- *(注：文本表面指标 `BLEU` / `CodeBLEU` 已按前期决议排除；`BERTScore` 仅按需作附录参考。)*

### 5.2 评测公平性与 Threats to Validity 披露

1. **严格隔离“Agent 内部机制”与“论文外部评测指标”**：
   - 控制流分支、端口方向、约束符号绑定等静态检查归入 **Agent 内部找错与修复机制**，绝不包装为自创评测指标；外部裁判只在模型输出冻结后评分，评分绝不回流给 Agent 参与循环。
2. **如实披露公开指标的固有边界（Threats to Validity）**：
   - 如实说明 `SysMEval` 的两项公开边界：① 仅对照单个参考模型（不读书面需求）；② 作为 LLM 裁判可能受源码注释影响（待后续在 30 条样本含 `ann_139` 上实测检验）。同时显式披露 CMU 汇总脚本跳过 `P=R=0` 分母效应，并用并列全样本口径消除歧义。

### 5.3 如何解释对照结果

同期主比较将每条轨迹的实际请求上限设为四次，含首稿与重试。保留未通过、未触发和无预算样本。先报告效应大小和不确定性，再按冻结方案做统计检验。

| 评价层级 | 比较对象 | 主线一的观察 | 主线二的观察 |
| --- | --- | --- | --- |
| 同期完整方法 | 与 Vanilla GCR 在相同模型和需求上配对，单轮基线描述首稿 | 预算内曾通过与实际保留稿通过分别报告 | 独立核实满足、损失与未知，参考指标另列 |
| 外部工作 | SysMBench 原基准与本地子集分别说明 | 列明工具版本、任务和预算 | 裁判、分母和样本可比时才比较数值 |
| 机制对照 | 共享起点，固定其他处理 | 反馈、定位、返回协议和验收分别检验 | 分开报告损失拦截、误拒、补全增益与退化，保留无改善结果 |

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
10. Olivert-Iserte 等. [A multi-agent framework for standards-aligned semantic validation of SysML v2 models](https://doi.org/10.1016/j.csi.2026.104191). *Computer Standards & Interfaces*, 99, 104191, 2027 年 1 月卷期。
11. Krogstie J. [SEQUAL Specialized for Business Process Models](https://doi.org/10.1007/978-3-319-42512-2_3). Springer, 2016.
12. Bouamra 等. [SysTemp: A Multi-Agent System for Template-Based Generation of SysML v2](https://arxiv.org/abs/2506.21608). 2025.
