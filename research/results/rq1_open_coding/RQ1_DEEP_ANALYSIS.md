# RQ1 阶段 2C 深度实证统计、机理拆解与设计启示审计报告

- 数据边界：`split1_dev_diag`（$N=75$ 条不同需求，3 个固定单快照模型：`dashscope/deepseek-v4.1-flash`、`qwen4-max`、`zhipu/glm-5.4`）
- 性质声明：全部统计检验均属**事后探索性配对分析（post-hoc exploratory paired analysis）**，以**全族 Holm-12（$\alpha=0.05$）**为主校正准则（组内 Holm-4 仅作并列参考）；外部 LLM API 调用为 0，严格隔离 `Split 2A/2B` 与 `split1_dev_val`。

## 一、配对统计检验与基线行为拆解（Section 1）

### 1.1 声明的 12 组配对 McNemar 精确检验族（3 模型 × 4 对比，CSR@final）

| 模型 | 对比基线 | 均过 | 仅新过 | 仅旧过 | 均败 | ΔCSR | 需求聚类 Bootstrap 95% CI | Exact p | 组内 Holm(4) | 全族 Holm(12) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `dashscope/deepseek-v4.1-flash` | `few_shot vs zero_shot` | 10 | 21 | 2 | 42 | +25.3% | [+14.7%, +37.3%] | 6.60e-05 | 0.0002 | 0.0005 |
| `dashscope/deepseek-v4.1-flash` | `cot vs zero_shot` | 8 | 3 | 4 | 60 | -1.3% | [-8.0%, +5.3%] | 1.0000 | 1.0000 | 1.0000 |
| `dashscope/deepseek-v4.1-flash` | `vanilla_gcr vs zero_shot` | 12 | 38 | 0 | 25 | +50.7% | [+40.0%, +61.3%] | 7.28e-12 | 2.91e-11 | 8.00e-11 |
| `dashscope/deepseek-v4.1-flash` | `vanilla_gcr vs few_shot` | 25 | 25 | 6 | 19 | +25.3% | [+12.0%, +38.7%] | 0.0009 | 0.0018 | 0.0053 |
| `qwen4-max` | `few_shot vs zero_shot` | 12 | 16 | 4 | 43 | +16.0% | [+5.3%, +26.7%] | 0.0118 | 0.0236 | 0.0586 |
| `qwen4-max` | `cot vs zero_shot` | 11 | 6 | 5 | 53 | +1.3% | [-6.7%, +9.3%] | 1.0000 | 1.0000 | 1.0000 |
| `qwen4-max` | `vanilla_gcr vs zero_shot` | 16 | 44 | 0 | 15 | +58.7% | [+48.0%, +69.3%] | 1.14e-13 | 4.55e-13 | 1.36e-12 |
| `qwen4-max` | `vanilla_gcr vs few_shot` | 27 | 33 | 1 | 14 | +42.7% | [+30.7%, +54.7%] | 4.07e-09 | 1.22e-08 | 3.67e-08 |
| `zhipu/glm-5.4` | `few_shot vs zero_shot` | 4 | 10 | 1 | 60 | +12.0% | [+4.0%, +20.0%] | 0.0117 | 0.0234 | 0.0586 |
| `zhipu/glm-5.4` | `cot vs zero_shot` | 3 | 4 | 2 | 66 | +2.7% | [-4.0%, +9.3%] | 0.6875 | 0.6875 | 1.0000 |
| `zhipu/glm-5.4` | `vanilla_gcr vs zero_shot` | 5 | 34 | 0 | 36 | +45.3% | [+34.7%, +56.0%] | 1.16e-10 | 4.66e-10 | 1.16e-09 |
| `zhipu/glm-5.4` | `vanilla_gcr vs few_shot` | 14 | 25 | 0 | 36 | +33.3% | [+22.7%, +44.0%] | 5.96e-08 | 1.79e-07 | 4.77e-07 |

### 1.2 `vanilla_gcr` 互斥拆解（首轮即通过 vs 经修复通过）

| 模型 | 首轮即通过 (=zero_shot) N / Ent-F1 / Rel-F1 | 经修复新通过 N / Ent-F1 / Rel-F1 / 平均轮次 | 仍失败 N |
| :--- | :---: | :---: | :---: |
| `dashscope/deepseek-v4.1-flash` | 12 / 0.7874 / 0.6476 | 38 / 0.6428 / 0.4936 / 2.53 | 25 |
| `qwen4-max` | 16 / 0.7666 / 0.6689 | 44 / 0.5844 / 0.4341 / 2.5 | 15 |
| `zhipu/glm-5.4` | 5 / 0.8596 / 0.7405 | 34 / 0.6759 / 0.5386 / 2.85 | 36 |

### 1.3 探索性条件交集配对对比（以 $N \ge 10$ 为保守检验阈值；已排除同义交集 `zero_shot∩vanilla_gcr`）

> 口径提醒：下表仅反映“双方均通过编译”这一条件子集上的结构匹配度差异，**不能外推为两种方法的总体语义质量优劣**。

| 模型 | 有效交集配对 | 交集 N | Ent-F1 (A vs B) | Rel-F1 (A vs B) | Wilcoxon p (Ent / Rel) 或描述性差值 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `dashscope/deepseek-v4.1-flash` | `vanilla_gcr vs few_shot` | 25 | 0.7451 vs 0.7283 | 0.6272 vs 0.6181 | Wilcoxon p=0.7841 / 0.7012 |
| `dashscope/deepseek-v4.1-flash` | `few_shot vs zero_shot` | 10 | 0.836 vs 0.8356 | 0.7437 vs 0.735 | Wilcoxon p=1.0000 / 0.9375 |
| `dashscope/deepseek-v4.1-flash` | `cot vs zero_shot` | 8 | 0.8637 vs 0.8674 | 0.7101 vs 0.7293 | N<10 描述差: ΔEnt=-0.0037, ΔRel=-0.0192 |
| `qwen4-max` | `vanilla_gcr vs few_shot` | 27 | 0.6432 vs 0.6566 | 0.5225 vs 0.5153 | Wilcoxon p=0.4637 / 0.4490 |
| `qwen4-max` | `few_shot vs zero_shot` | 12 | 0.7512 vs 0.7914 | 0.6148 vs 0.6885 | Wilcoxon p=0.1294 / 0.0742 |
| `qwen4-max` | `cot vs zero_shot` | 11 | 0.8183 vs 0.816 | 0.6982 vs 0.7244 | Wilcoxon p=1.0000 / 0.8203 |
| `zhipu/glm-5.4` | `vanilla_gcr vs few_shot` | 14 | 0.7705 vs 0.8023 | 0.6435 vs 0.6501 | Wilcoxon p=0.2402 / 0.8311 |
| `zhipu/glm-5.4` | `few_shot vs zero_shot` | 4 | 0.9821 vs 0.8822 | 0.9616 vs 0.8631 | N<10 描述差: ΔEnt=0.0999, ΔRel=0.0984 |
| `zhipu/glm-5.4` | `cot vs zero_shot` | 3 | 0.8788 vs 0.9171 | 0.8365 vs 0.9155 | N<10 描述差: ΔEnt=-0.0383, ΔRel=-0.079 |

## 二、显性失效（`C1`–`C4`）跨需求广度、具体语法子模式与干预边界（Section 2）

- 120 条抽样显性失败共覆盖 **64** 条不同需求（分属 **26** 个来源主题目录）。
- 谨慎声明：27 of the 49 unresolved cases remain syntax-blocked and candidate assignments may include misclassifications; therefore downstream C2-C4 categories carry risk of under-detection (observed co-occurrence may be underestimated).

| 类别 | 主根因 | 候选共现 | 不同需求数(全标签) | 来源目录数 | 主因原始报错(中位/P90/最大) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `C1.1` | 18 | 18 | 15 | 12 | 1 / 161 / 610 |
| `C1.2` | 84 | 84 | 51 | 23 | 13 / 57 / 146 |
| `C2.1` | 6 | 9 | 6 | 3 | 12 / 23 / 23 |
| `C2.2` | 4 | 6 | 6 | 5 | 3 / 8 / 8 |
| `C2.3` | 1 | 8 | 8 | 6 | 225 / 225 / 225 |
| `C3.1` | 2 | 11 | 10 | 6 | 9 / 9 / 9 |
| `C3.2` | 0 | 4 | 4 | 3 | - |
| `C3.3` | 2 | 8 | 6 | 5 | 3 / 3 / 3 |
| `C3.4` | 1 | 1 | 1 | 1 | 1 / 1 / 1 |
| `C4.1` | 1 | 8 | 7 | 3 | 2 / 2 / 2 |
| `C4.2` | 1 | 6 | 6 | 4 | 16 / 16 / 16 |
| `C4.3` | 0 | 4 | 4 | 3 | - |

### 2.1 `C1.2` 高频具体语法子模式（同时对照 84 条编码案例与全池 424 条单轮语法阻塞失败）

| 语法子模式 | 84 条 `C1.2` 命中(占比) | 84 中不同需求数 | 全池 424 条语法阻塞命中(占比) |
| :--- | :---: | :---: | :---: |
| `unqualified_or_bare_import` (Bare/malformed import or missing visibility modifier) | 27 (32.1%) | 25 | 114 (26.9%) |
| `legacy_v1_or_unsupported_keyword` (Legacy v1 / unsupported keywords (signal/profile/stereotype/association/block/connects/stakeholder)) | 7 (8.3%) | 4 | 27 (6.4%) |
| `alias_equals_drift` (Alias written with '=' instead of 'for') | 1 (1.2%) | 1 | 1 (0.2%) |
| `flow_or_succession_syntax_order` (Malformed flow/succession/transition ordering or syntax) | 24 (28.6%) | 17 | 114 (26.9%) |
| `expression_or_constraint_body_syntax` (Malformed constraint/expression/equality/invocation body) | 27 (32.1%) | 23 | 124 (29.2%) |
| `comment_or_lexical_syntax` (Lexical / regular comment / identifier quoting error) | 7 (8.3%) | 4 | 14 (3.3%) |
| `structural_delimiter_or_eof` (Delimiter / brace / EOF recovery syntax error) | 57 (67.9%) | 41 | 258 (60.9%) |
| `other_unclassified_syntax` (Other syntax failure) | 10 (11.9%) | 9 | 110 (25.9%) |

- **非统一预算局部干预边界对比**：编译通过 53 条（原始报错中位数=6，源码中位行数=53，干预中位步数=2） vs 仍未修复 49 条（原始报错中位数=16，源码中位行数=93，干预中位步数=1，最大步数=3）。不将此对比解释为自动修复上限。

## 三、`vanilla_gcr` 逐轮动力学、回归 $2 \times 2$ 拆解与 `RPA-Del` 声明审计（Section 3）

### 3.1 总体逐轮转化漏斗（Round 1 $\rightarrow$ Round 4，225 条轨迹）

| 轮次 | 进入修复/评估数 | 通过(含新增) | 新增通过 | 仍失败 | 存在语法阻塞 | 报错数下降 / 上升 / 不变 | 本轮截断 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `round_1` | 225 | 33 | 33 | 192 | 146 | 0 / 0 / 0 | 29 |
| `round_2` | 192 | 64 | 64 | 128 | 102 | 140 / 27 / 25 | 47 |
| `round_3` | 128 | 33 | 33 | 95 | 72 | 64 / 33 / 31 | 29 |
| `round_4` | 95 | 19 | 19 | 76 | 63 | 46 / 28 / 21 | 24 |

### 3.2 99 个块级诊断回归事件的观测性 $2 \times 2$ 交叉表

| 块文本状态 | 前轮存在语法阻塞 | 前轮无语法阻塞 |
| :--- | :---: | :---: |
| 块文本改变 | **60** | **5** |
| 块文本未改变 | **33** | **1** |

### 3.3 28 条 `RPA-Del` 轨迹的扩展 SysML v2 语句扫描拆解

- 观测分类分布：`{'ast_count_drop_without_source_statement_drop': 11, 'source_statements_decreased_clearly': 9, 'mixed_or_undetermined': 8}`
- 各模型观测分类：`{'dashscope/deepseek-v4.1-flash': {'ast_count_drop_without_source_statement_drop': 3}, 'qwen4-max': {'source_statements_decreased_clearly': 7, 'ast_count_drop_without_source_statement_drop': 6, 'mixed_or_undetermined': 4}, 'zhipu/glm-5.4': {'source_statements_decreased_clearly': 2, 'mixed_or_undetermined': 4, 'ast_count_drop_without_source_statement_drop': 2}}`
- 与 30 条静默裁定交集情况：`{'not_in_30_silent_screen': 22, 'confirmed_requirement_gap': 3, 'source_requirement_coverage_confirmed': 3}`
- 声明族减少出现轨迹数：`{'structure_def': 8, 'structure_usage': 11, 'port': 4, 'connection_interface': 6, 'flow': 6, 'behavior_def_usage': 7, 'transition_succession': 6, 'constraint_requirement': 10}`；净增减合计：`{'structure_def': -59, 'structure_usage': -442, 'port': -16, 'connection_interface': -120, 'flow': -80, 'behavior_def_usage': -88, 'transition_succession': -55, 'constraint_requirement': -151}`

## 四、30 条低拓扑有效样本语义校准（Section 4）

- Conditioned on final valid==True AND (Entity-R < 0.60 or Rel-F1 < 0.40): 30 trajectories spanning 20 distinct requirements. Cannot be extrapolated as overall semantic omission prevalence across all valid models.
- 共核对 **101** 项书面义务：`{'source_covered': 89, 'missing_or_weakened': 12}`；确认缺口赋码分布：`{'S1.2': 3, 'S1.3': 7, 'S1.4': 1, 'S1.1': 1}`
- `S0.1` (N=20): Ent-F1 mean=0.5566, Rel-F1 mean=0.2706
- 确认缺口 `S1` (N=10): Ent-F1 mean=0.4242, Rel-F1 mean=0.2205

## 五、五组典型端到端案例索引（Section 5）

1. **高倍级联 `C1.2` 语法阻塞**：`ann_029` (`dev_src04_005`, `dashscope/deepseek-v4.1-flash`, 原始报错 57 条 $\rightarrow$ 1 步局部干预后通过)
2. **跨块/多类型并发 (`C2+C3/C4`)**：`ann_016` (`dev_src04_041`, 赋码 `['C1.2', 'C2.3', 'C4.1']`)
3. **GCR 块回归 $2 \times 2$ 对照**：改变块 `dev_src04_038` (`RoomModel::Room_Configuration::roomContext`) vs 未改块 `dev_src04_018` (`VehicleGeometricAssembly::CoordinateFrame`)
4. **`RPA-Del` 语句拆解对照**：清晰源码声明净减 `dev_src04_081` vs AST 计数差/混合 `dev_src04_029`
5. **低分有效语义对照**：源码覆盖 `S0.1` `dev_src04_012` vs 确认缺口 `dev_src04_070` (`['S1.3']`)

## 六、实证证据 $\rightarrow$ `PHASE3_DESIGN_SPEC.md` 逐条审计与修订建议（Section 6）

| 设计草案条款 | 对应 2C 实证证据 | 审计结论 | 建议修订要点 |
| :--- | :--- | :--- | :--- |
| Part 2.2/2.4: 首次生成注入 Pool 0 卡片（不增设独立规划调用） | 采用全族 Holm-12（α=0.05）为主校正准则（组内 Holm-4 作参考）：few_shot 相比 zero_shot 仅在 DeepSeek 通过全族 Holm-12 显著提升（+25.3%, exact p=6.60e-05, Holm-12 p=4.62e-04）；Qwen（+16.0%, exact p=0.0118, 组内 Holm-4 p=0.0236, 全族 Holm-12 p=0.0586）与 GLM（+12.0%, exact p=0.0117, 组内 Holm-4 p=0.0234, 全族 Holm-12 p=0.0586）均未通过 α=0.05 全族 Holm-12 校正；CoT 相比 zero_shot 在三模型均未观察到统计显著的正向编译收益（点估计分别为 -1.3%、+1.3%、+2.7%）。 | **有实证动机支撑（严格以全族 Holm-12 为准，不将 Qwen/GLM 写为全族显著）** | 保持无独立规划调用的 <=4 次预算架构；默认优先采用题目实例无关的 Pool 0 条件化检索替代通用 CoT 模板。 |
| Part 2.4 路径 B: C1.2 解析阻塞先于下游语义修复 | C1.2 主因 84/120 (70.0%，覆盖 51/64 不同需求) 并占 61.0% 原始诊断负载；单轮失败 424/534 存在语法诊断，定向补库仅直通 2/39。 | **有实证动机支撑（注意补库直通与语法阻塞仅作并列动机）** | 规范明确禁止将任何题目名称或案例补丁写入 Agent，所有修复原则与语法卡片均须保持题目实例无关。 |
| Part 2.4 路径 C: 允许声明式依赖扩展的局部块修改范围 | 显性样本下游共现达 C3.1=11, C2.1=9, C2.3=8, C3.3=8, C4.1=8（且存在 27 条语法阻塞造成的漏检风险）；GCR 99 个块回归中 33 个属于块文本未变但前轮有语法阻塞的级联/依赖反应。 | **有实证动机支撑 + 待验证假设** | 在正式设计中补充明确依赖扩展预算阈值（如最多扩展一跳声明/端口/导入区，防止退化成全文件静默改写）。 |
| Part 3.2 第二层: 允许修通语法后总诊断数上升的阶段进展裁决 | GCR 2x2 观测显示：33/99 (33/99) 新增块级诊断发生在块文本未改变且前轮存在语法阻塞的转移中，单纯按总错误数单调下降会误杀有效语法解阻塞。 | **建议保留并细化判据（核心效果待 Phase 3/4 验证）** | 明确区分“语法阻塞消除 + 文本改动块无新破坏”与“未改块新增报错”，对前者按阶段进展接受，对文本改坏块零容忍。 |
| Part 3.1/3.2 第三层: 删减通过（RPA-Del）与内容保留守卫 | 扩展声明扫描拆解 28 条 RPA-Del 显示：9 条为纯源码建模声明净减少，11 条属 AST 计数口径下降但建模声明未减，8 条属混合/待定因子。 | **建议立即修订！单靠 Pilot 实体总数会误判口径波动** | 将第三层保留守卫从‘仅看 Pilot entity_count 下降’升级为‘Extended 声明族计数（flow/connection/transition/constraint/usage）+ Pilot 实体联合校验’。 |
| Part 3.1 需求覆盖三态检查（covered / missing / unverifiable） | 30 条低拓扑有效样本（20 条不同需求）核对中，20 条实已覆盖书面义务（S0.1）；10 条明确缺口高度集中于 S1.3 (7/10 约束/目标/追溯) 与 S1.2 (3/10 行为顺序/分支)，S1.1=1, S1.4=1。 | **建议重点聚焦 S1.3 与 S1.2，并严守 unverifiable 不自动放行** | 在覆盖检查协议中显式优先针对 S1.3（形式化 constraint/satisfy/verify vs doc 注释降级）与 S1.2（分支/终止），S1.4 共享实例难静态判定的默认归为 unverifiable。 |
| Part 3.2 第四层: 编译通过后若发现明确缺失 S1 则继续补全 1 轮 | RQ1 数据说明有效模型中存在可识别缺口（10/30 低分有效样本），但并未检验额外一轮补全能否在不破坏编译的前提下稳定提升语义质量。 | **纯待验证假设（RQ1 数据无法证明收益大于风险）** | 在最终规范与未来 Phase 4 评测中明确单列消融开关与停止点双口径对比（首次编译通过 vs 需求补全后）。 |
