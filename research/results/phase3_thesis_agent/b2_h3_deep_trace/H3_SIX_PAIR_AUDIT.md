# B2 预查：H3 六个关键案例深度追溯（`004`、`008`、`009`、`019`、`021`、`002`）

**日期**：2026-12-16 ｜ **证据基准**：`70a3f0b` ｜ **声明**：保留全部 21 对原始双评结果与同项敏感性复算，仅标注所涉 `B1 obligations_v2.csv` 新 ID，**不回填历史分数**。

## 1. 总览对比

| Pair ID | 需求 | 模型 | 关注类型 | `composite` | `strict` | `mixed_or_worse` | 共同增益旧 ID | 共同损失旧 ID | ChatGPT 四维 (解盲) | Gemini 四维 (解盲) |
|---|---|---|---|---|---|---|---|---|---|---|
| `H3V2_004` | `dev_src05_092` | `qwen4-max` | `composite_vs_strict_gain_gap` | `True` | `False` | `False` | `NONE` | `NONE` | e:equal, r:equal, c:AFTER_BETTER, b:equal | e:equal, r:equal, c:AFTER_BETTER, b:equal |
| `H3V2_008` | `dev_src04_018` | `dashscope/deepseek-v4.1-flash` | `composite_vs_strict_gain_gap` | `True` | `False` | `False` | `NONE` | `NONE` | e:equal, r:equal, c:AFTER_BETTER, b:NA | e:equal, r:equal, c:AFTER_BETTER, b:NA |
| `H3V2_009` | `dev_src04_007` | `hy4` | `consensus_regression_or_mixed` | `False` | `False` | `True` | `NONE` | `NONE` | e:BEFORE_BETTER, r:BEFORE_BETTER, c:NA, b:NA | e:BEFORE_BETTER, r:BEFORE_BETTER, c:NA, b:NA |
| `H3V2_019` | `dev_src04_083` | `dashscope/deepseek-v4.1-flash` | `consensus_regression_or_mixed` | `False` | `False` | `True` | `OB_06` | `OB_04` | e:equal, r:equal, c:equal, b:mixed | e:mixed, r:equal, c:equal, b:mixed |
| `H3V2_021` | `dev_src04_083` | `hy4` | `consensus_regression_or_mixed` | `False` | `False` | `True` | `OB_01` | `NONE` | e:equal, r:equal, c:NA, b:mixed | e:mixed, r:equal, c:NA, b:mixed |
| `H3V2_002` | `dev_src04_018` | `hy4` | `inter_rater_disagreement` | `False` | `False` | `False` | `NONE` | `NONE` | e:equal, r:equal, c:mixed, b:NA | e:equal, r:equal, c:AFTER_BETTER, b:NA |

## 2. 分组逐案溯源与 B1 新义务映射

### H3V2_004（`dev_src05_092` · `qwen4-max` · `composite_vs_strict_gain_gap`）

- **解盲方向**：`before=A` → `after=B` ｜ `accepted=True` ｜ `composite=True` / `strict=False` / `mixed_or_worse=False`
- **ChatGPT 四维**：`{'elements': 'equal', 'relations': 'equal', 'constraints': 'AFTER_BETTER', 'behavior': 'equal'}`
- **Gemini 四维**：`{'elements': 'equal', 'relations': 'equal', 'constraints': 'AFTER_BETTER', 'behavior': 'equal'}`
- **ChatGPT 总体证据**：The candidates differ at exactly two lines. At L267, B changes 'constraint forceLoopClosed' to 'assert constraint forceLoopClosed', formally requiring the bound force-equality predicate to hold. At L472, B changes 'constraint assemblyMass' to 'assert constraint assemblyMass', formally requiring the assembly mass equation to hold. An ordinary constraint usage does not by itself assert that its Boolean result is true. 
- **Gemini 总体证据**：Candidates A and B are identical across all 682 lines except for two constraint assertions: B uses assert constraint forceLoopClosed : ClosedForceLoop in Engine (L267) and assert constraint assemblyMass in LawnMower (L472), whereas A declares both as unasserted constraint usages (L267, L472). Under OMG SysML v2.0 semantics, an unasserted ConstraintUsage does not require instances of the owning definition to satisfy t

*全部 7 条旧义务在双方评委处均为 `covered->covered`；本对差异仅体现在四维评分（`constraints: AFTER_BETTER`）。*

### H3V2_008（`dev_src04_018` · `dashscope/deepseek-v4.1-flash` · `composite_vs_strict_gain_gap`）

- **解盲方向**：`before=A` → `after=B` ｜ `accepted=True` ｜ `composite=True` / `strict=False` / `mixed_or_worse=False`
- **ChatGPT 四维**：`{'elements': 'equal', 'relations': 'equal', 'constraints': 'AFTER_BETTER', 'behavior': 'NA'}`
- **Gemini 四维**：`{'elements': 'equal', 'relations': 'equal', 'constraints': 'AFTER_BETTER', 'behavior': 'NA'}`
- **ChatGPT 总体证据**：The substantive difference is at L075 and L080: A declares ordinary constraint usages, whereas B declares asserted constraint usages. Ordinary constraint usages define Boolean evaluations but do not independently require those evaluations to be true. B therefore provides stronger formal enforcement of the bolt-count and bolt-pattern conditions. Structural elements, multiplicities, parent references, feature bindings,
- **Gemini 总体证据**：Candidates A and B are verbatim identical across L001-L326 except for L075 and L080 in part def Wheel: Candidate A declares unasserted constraint boltCountRange (L075) and constraint boltPattern : BoltPatternConstraint (L080), which in OMG SysML v2.0 only define Boolean-valued constraint features without asserting they hold, whereas Candidate B uses assert constraint at L075 and L080 to formally enforce both invarian

| 旧 ID | B1 v2 映射 | ChatGPT 转移 | Gemini 转移 | 分歧/变化要点（双评摘要） |
|---|---|---|---|---|
| `OB_01` | `subsumed_overview_no_double_count` (`OB_02a..OB_04h`) | `missing->covered` | `covered->covered` | **CG**: Both candidates formally represent hierarchical coordinate frames through parent references and translation/rotation att；**GM**: Both model a 3D vehicle assembly (Box, Cylinder, Chassis, LugBolt, Wheel, Vehicle), nested CoordinateFrame hierarchies v |
| `OB_02` | `decomposed_atomic` (`dev_src04_018:OB_02a|dev_src04_018:OB_02b|dev_src04_018:OB_02c|dev_src04_018:OB_02d`) | `missing->missing` | `covered->covered` | **CG**: Both candidates correctly declare the box and cylindrical geometry, all requested numerical dimensions, and the wheel-ra；**GM**: Both formally define Chassis with a 4800x1840x1350 Box (L029-L035), LugBolt with a radius=14, height=40 Cylinder (L037-L |
| `OB_03` | `decomposed_atomic` (`dev_src04_018:OB_03a|dev_src04_018:OB_03b|dev_src04_018:OB_03c|dev_src04_018:OB_03d`) | `missing->missing` | `missing->covered` | **CG**: Both candidates declare LugBolt[1..5], a configured count of five, 72-degree spacing, a 60 mm placement-circle diameter ；**GM**: Both declare lugBolts : LugBolt[1..5] (L073) and bolt-pattern parameters (5 bolts, 72 deg, 60 placement circle, -8 axial |
| `OB_04` | `decomposed_atomic` (`dev_src04_018:OB_04a|dev_src04_018:OB_04b|dev_src04_018:OB_04c|dev_src04_018:OB_04d|dev_src04_018:OB_04e|dev_src04_018:OB_04f|dev_src04_018:OB_04g|dev_src04_018:OB_04h`) | `missing->missing` | `missing->missing` | **CG**: Both candidates correctly encode the zero-origin datum, chassis translations of -2400 and -920, all four requested wheel；**GM**: Both declare only part def Vehicle (L090-L183) with no part usage instantiating a vehicle, and leave the millimeter datu |

### H3V2_009（`dev_src04_007` · `hy4` · `consensus_regression_or_mixed`）

- **解盲方向**：`before=B` → `after=A` ｜ `accepted=True` ｜ `composite=False` / `strict=False` / `mixed_or_worse=True`
- **ChatGPT 四维**：`{'elements': 'BEFORE_BETTER', 'relations': 'BEFORE_BETTER', 'constraints': 'NA', 'behavior': 'NA'}`
- **Gemini 四维**：`{'elements': 'BEFORE_BETTER', 'relations': 'BEFORE_BETTER', 'constraints': 'NA', 'behavior': 'NA'}`
- **ChatGPT 总体证据**：The substantive differences are at L007-L008 and L015-L016. B replaces A's nonsingleton end-feature multiplicities with singleton multiplicities, preserving the required structural semantics of connection end features. Neither candidate supplies the required cross-multiplicity declarations. Both introduce independent auxiliary item usages at L010-L011 and L018-L019, whose multiplicities do not constrain the associati
- **Gemini 总体证据**：Candidates A and B are identical except on L007-L008 and L015-L016. Both fail to encode SysML v2.0 cross-multiplicities (end [0..1] / end [0..]) on connection ends and instead add non-end item features (L010-L011, L018-L019, L025, L031). However, B conforms to the OMG SysML v2.0 1..1 own-multiplicity requirement on binary connection definition ends (L007-L008, L015-L016) and stays consistent with the [1] end redefini

| 旧 ID | B1 v2 映射 | ChatGPT 转移 | Gemini 转移 | 分歧/变化要点（双评摘要） |
|---|---|---|---|---|
| `OB_01` | `subsumed_overview_no_double_count` (`OB_02a..OB_05k`) | `missing->missing` | `covered->covered` | **CG**: Both candidates provide the architectural structure, owned connection ends, specialization declarations, and customer bi；**GM**: Both model package OnlineProductSelection with connection definitions featuring owned ends, specialized single-product v |
| `OB_03` | `decomposed_atomic` (`dev_src04_007:OB_03a|dev_src04_007:OB_03b|dev_src04_007:OB_03c|dev_src04_007:OB_03d|dev_src04_007:OB_03e`) | `missing->missing` | `missing->missing` | **CG**: Both define the general and named-end connections with owned selection-information attributes. A incorrectly places the ；**GM**: Both declare ProductSelection and ProductSelectionWithNamedEnds with attribute selectionInfo[1] (L009, L017), but neithe |
| `OB_04` | `decomposed_atomic` (`dev_src04_007:OB_04a|dev_src04_007:OB_04b`) | `missing->missing` | `missing->missing` | **CG**: Both declare two specialized connection definitions. However, their selected-product end redefinitions specify singleton；**GM**: Identical in A and B: SingleProductSelection :> ProductSelection (L022-L026) and SingleProductSelectionWithNamedEnds :>  |
| `OB_05` | `decomposed_atomic` (`dev_src04_007:OB_05a|dev_src04_007:OB_05b|dev_src04_007:OB_05c|dev_src04_007:OB_05d|dev_src04_007:OB_05e|dev_src04_007:OB_05f|dev_src04_007:OB_05g|dev_src04_007:OB_05h|dev_src04_007:OB_05i|dev_src04_007:OB_05j|dev_src04_007:OB_05k`) | `missing->missing` | `covered->covered` | **CG**: Both define the customer-owned features, two connection usages, endpoint references, and selection-information bindings.；**GM**: Identical in A and B: part def OnlineCustomer owns customerSelectionInfo[1] (L035), customerCart[1] (L036), and customer |

### H3V2_019（`dev_src04_083` · `dashscope/deepseek-v4.1-flash` · `consensus_regression_or_mixed`）

- **解盲方向**：`before=B` → `after=A` ｜ `accepted=True` ｜ `composite=False` / `strict=False` / `mixed_or_worse=True`
- **ChatGPT 四维**：`{'elements': 'equal', 'relations': 'equal', 'constraints': 'equal', 'behavior': 'mixed'}`
- **Gemini 四维**：`{'elements': 'mixed', 'relations': 'equal', 'constraints': 'equal', 'behavior': 'mixed'}`
- **ChatGPT 总体证据**：Both candidates preserve the three reusable operation definitions, principal workflow roles, fork, explicit succession topology, requirement usage, and satisfaction relationship. A has superior enclosing-activity termination semantics through its specialized terminate action usage at L038. B has superior internal termination semantics through its nested terminate statement at L026, whereas A's corresponding definitio
- **Gemini 总体证据**：Candidates A and B are identical except in two places: (1) InternalTerminationStep is an empty action def in A (L025-L026) but formally owns a TerminateActionUsage (terminate;) in B (L025-L027), so B covers OB_04 while A misses it; (2) stopStep in A is a TerminateActionUsage (action stopStep terminate;, L038) defaulting its target to the enclosing MonitoredActivity, whereas B uses a plain ActionUsage typed by Actions

| 旧 ID | B1 v2 映射 | ChatGPT 转移 | Gemini 转移 | 分歧/变化要点（双评摘要） |
|---|---|---|---|---|
| `OB_01` | `subsumed_overview_no_double_count` (`OB_02a..OB_07a`) | `missing->covered` | `covered->covered` | **CG**: A formally models concurrent execution and enclosing-action termination through its fork and terminate action usage. B m；**GM**: Both model MonitoredActivityWorkflow containing MonitoredActivity with concurrent forking (startFork) and termination co |
| `OB_04` | `decomposed_atomic` (`dev_src04_083:OB_04a|dev_src04_083:OB_04b`) | `covered->missing` | `covered->missing` | **CG**: Both candidates establish the required monitoring, execution, and internalTermination sequence. However, A's InternalTer；**GM**: Both sequence monitor -> execute -> internalTermination on branch 1, but A leaves InternalTerminationStep completely emp |
| `OB_06` | `decomposed_atomic` (`dev_src04_083:OB_06a|dev_src04_083:OB_06b`) | `missing->covered` | `missing->covered` | **CG**: Both candidates connect the branch endpoints directly to stopStep. A uses the terminate action usage notation, whose imp；**GM**: Both connect internalTermination and waitTimeout directly to stopStep. A uses valid SysML v2 TerminateActionUsage syntax |
| `OB_07` | `kept_atomic_1to1` (`dev_src04_083:OB_07a`) | `missing->unknown` | `missing->missing` | **CG**: A establishes enclosing-action termination but whether the two incoming ordinary successions enable stopStep independent；**GM**: In OMG SysML v2.0, two unconditional direct incoming successions to stopStep (A L045-L046; B L046-L047) without a merge  |

### H3V2_021（`dev_src04_083` · `hy4` · `consensus_regression_or_mixed`）

- **解盲方向**：`before=A` → `after=B` ｜ `accepted=True` ｜ `composite=False` / `strict=False` / `mixed_or_worse=True`
- **ChatGPT 四维**：`{'elements': 'equal', 'relations': 'equal', 'constraints': 'NA', 'behavior': 'mixed'}`
- **Gemini 四维**：`{'elements': 'mixed', 'relations': 'equal', 'constraints': 'NA', 'behavior': 'mixed'}`
- **ChatGPT 总体证据**：Both candidates preserve the three reusable operations (A L003-L005, B L003-L005), equivalent operational roles, and the same explicit succession topology (A L028-L037, B L023-L032). A better preserves the local scope of the internal termination step through its nested action definition (A L007-L009, L022), but incorrectly scopes the shared stop termination locally (A L011-L013, L026). B correctly places the shared t
- **Gemini 总体证据**：All 8 successions and the 3 reusable operations are identical across A and B. Key differences: (1) Enclosing termination scope (B wins): B declares action stop terminate; directly in MonitoredActivity (L021), properly defaulting terminatedOccurrence to MonitoredActivity, whereas A wraps terminate; inside action def TerminateEnclosingMonitoredActivity (L011-L013, L026), which only terminates stop itself and fails OB_0

| 旧 ID | B1 v2 映射 | ChatGPT 转移 | Gemini 转移 | 分歧/变化要点（双评摘要） |
|---|---|---|---|---|
| `OB_01` | `subsumed_overview_no_double_count` (`OB_02a..OB_07a`) | `missing->covered` | `missing->covered` | **CG**: Both candidates model concurrent execution through an explicit fork. A's nested terminate actions target their respectiv；**GM**: Both model MonitoredActivity with concurrent fork execution, but A wraps untargeted terminate; inside helper action defs |
| `OB_03` | `kept_atomic_1to1` (`dev_src04_083:OB_03a`) | `missing->missing` | `covered->covered` | **CG**: Both candidates formally fork into two concurrent branches. However, both introduce a separate initialStart action usage；**GM**: Both transition from start through an empty initialStart step to fork initialFork, branching concurrently to monitorCrit |
| `OB_06` | `decomposed_atomic` (`dev_src04_083:OB_06a|dev_src04_083:OB_06b`) | `missing->missing` | `missing->covered` | **CG**: A declares both incoming successions to the shared stop, but the terminate action inside TerminateEnclosingMonitoredActi；**GM**: Both connect both branches directly via successions to stop, but in A stop : TerminateEnclosingMonitoredActivity (L026)  |
| `OB_07` | `kept_atomic_1to1` (`dev_src04_083:OB_07a`) | `missing->missing` | `missing->missing` | **CG**: A does not establish cancellation of all remaining execution within MonitoredActivity. B provides enclosing-activity ter；**GM**: In A, neither internalTermination nor stop terminates MonitoredActivity, and stop lacks a merge node. In B, although L01 |

### H3V2_002（`dev_src04_018` · `hy4` · `inter_rater_disagreement`）

- **解盲方向**：`before=B` → `after=A` ｜ `accepted=True` ｜ `composite=False` / `strict=False` / `mixed_or_worse=False`
- **ChatGPT 四维**：`{'elements': 'equal', 'relations': 'equal', 'constraints': 'mixed', 'behavior': 'NA'}`
- **Gemini 四维**：`{'elements': 'equal', 'relations': 'equal', 'constraints': 'AFTER_BETTER', 'behavior': 'NA'}`
- **ChatGPT 总体证据**：The candidates differ exclusively in the removal of 173 assert keywords from A's constraint usages to produce B's corresponding declarations. Structural definitions, ownership, multiplicities, feature-value bindings, transformation attributes, and constraint expressions remain identical. A provides explicit assertion semantics absent from B, particularly at L354-L395 and L639-L698. However, A introduces unsatisfiable
- **Gemini 总体证据**：Candidate A and Candidate B are structurally identical across all 939 lines (same package, part definitions, part usages, multiplicities, attribute bindings, redefinitions, and vehicle instantiation) except for one systematic semantic difference: every constraint in Candidate A (L050-L076, L094-L096, L112-L120, L135-L146, L197-L283, L345-L431, L549-L698, L792-L935) is an asserted constraint (assert constraint), where

| 旧 ID | B1 v2 映射 | ChatGPT 转移 | Gemini 转移 | 分歧/变化要点（双评摘要） |
|---|---|---|---|---|
| `OB_01` | `subsumed_overview_no_double_count` (`OB_02a..OB_04h`) | `covered->covered` | `missing->covered` | **CG**: Both formally declare three-dimensional geometry, coordinate frames, relative transformations, nested vehicle-wheel-bolt；**GM**: Both A and B model the 3D vehicle assembly and nested CoordinateFrame/FrameTransform hierarchy (datum -> chassis/wheel - |
| `OB_03` | `decomposed_atomic` (`dev_src04_018:OB_03a|dev_src04_018:OB_03b|dev_src04_018:OB_03c|dev_src04_018:OB_03d`) | `missing->missing` | `missing->covered` | **CG**: Both implement one mandatory and four optional lug-bolt slots, a nominal 72-degree angular increment, a 60 mm placement ；**GM**: Both A and B equip Wheel with 1..5 lug bolts via multiplicities lugBoltAt0deg[1] and lugBoltAt72deg..288deg[0..1] (L484- |
| `OB_04` | `decomposed_atomic` (`dev_src04_018:OB_04a|dev_src04_018:OB_04b|dev_src04_018:OB_04c|dev_src04_018:OB_04d|dev_src04_018:OB_04e|dev_src04_018:OB_04f|dev_src04_018:OB_04g|dev_src04_018:OB_04h`) | `covered->missing` | `covered->covered` | **CG**: Both instantiate the vehicle, specify the millimeter datum and axis directions, center the chassis by negative half-dime；**GM**: Both A and B instantiate part vehicle : Vehicle; (L938) with a millimeter datum at chassis bottom center (+X forward, +Z |

## 3. 六案核心结论与对 B1/B2 的直接印证

1. **为何 `H3V2_004` 与 `H3V2_008` 出现 `composite=True` 但 `strict=False`（13/21 vs 11/21 差异来源）**：
   - **`H3V2_004`（`dev_src05_092`）**：全部 7 条旧义务在双评处原本均已 `covered->covered`，D4 补全仅将 L267 `forceLoopClosed` 与 L472 `assemblyMass` 由非断言 `constraint` 升级为 `assert constraint`；双方据此一致给出 `constraints: AFTER_BETTER`，但因旧义务表无 `missing->covered` 跃迁而被 `strict` 排除（且 `assemblyMass` 属未在书面需求中显式要求的附加约束，说明严格同项口径能过滤此类“附加规范化”增益）。
   - **`H3V2_008`（`dev_src04_018`）**：双方同样将同一处 `assert constraint` 补全评为 `constraints: AFTER_BETTER` 且零损失，但 ChatGPT 将该 `missing->covered` 记在总述 `OB_01`、Gemini 记在细项 `OB_03`，导致同项交集为空！这**直接印证了 B1 剔除 `OB_01` 纯总述项、拆分为单行单判定原子义务的必要性**。
2. **三例共识退化/混杂（`009`、`019`、`021`）**：
   - `H3V2_009`（`dev_src04_007`）：纯退化（`elements` 与 `relations` 双评一致 `BEFORE_BETTER`）。D4 补全破坏了 BinaryConnection 连接端多重性合规性（对应 B1 新拆分 `OB_03b..OB_05k`）。
   - `H3V2_019` 与 `H3V2_021`（`dev_src04_083`）：混杂变化（双评 `behavior: mixed`）。D4 补全补上了外层 `terminate` 动作（`OB_06` 增益），却同时清空/破坏了分支 1 的 `InternalTerminationStep` 或缺乏 `merge` 节点（`OB_04` 损失），直接印证“新增与损失必须分开统计、不可用净增益抵消”。
3. **评审分歧（`H3V2_002`）**：
   - `dev_src04_018`（`hy4`）揭示了机械将 `constraint` 转为 `assert constraint` 的隐藏风险：ChatGPT 发现 L595 断言 `wheelXAxisRotation == 1.5707963267948966` 与 L013 绑定值 `1.570796326794896550` 在实数精确算术下存在 `5e-17` 偏差从而导致 `OB_04` 不可满足（`covered->missing`、`constraints: mixed`）；而 Gemini 将其视为浮点精度冗余校验并将 `OB_01`/`OB_03` 判为增益（`constraints: AFTER_BETTER`）。在 B1 `v2.0-draft` 中 `OB_03`/`OB_04` 已按单个几何约束拆分为 `OB_03a..03d` 与 `OB_04a..04h`，且数值精度偏差可独立标为 `unknown` 交专家裁决。
