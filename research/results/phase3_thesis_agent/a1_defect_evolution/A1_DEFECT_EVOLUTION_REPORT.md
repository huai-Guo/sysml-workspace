# A1 跨轮缺陷演化与全分母核验报告

**日期**：2026-12-16 ｜ **证据基准**：`70a3f0b` ｜ **归档 SHA-256**：`b7a10eda939ea769...` ｜ **模式**：100% 离线复核（零 API 调用）

> 本报告对应 `RESEARCH_PLAN.md` **A1** 任务：对四模型 `controlled_v2`（H1 三臂）`block_signals.csv` 中的全部 **201 条块级信号**（按 `(before, after, scope, signal)` 去重为 **183 组**，覆盖 **24 条**开发需求）逐条提取前稿、后稿、Pilot `0.63.1` 诊断与后续轮次，完成声明去向与成因核验，并补齐未触发对照、被拒候选与首轮直通者的全量分母，同时独立列示历史七模型普通反馈（`123/525` 与 `51/525`）及离群影响。

## 1. 全量分母总览（四模型 `controlled_v2` H1 三臂）

四模型（DeepSeek / Qwen / GLM / Kimi）× 75 条开发需求 = **每臂 300 个起点**，其中 **117/300** 在首轮即直接编译通过，剩余 **183/300** 失败首稿进入 H1 三臂受控修复（三臂合计 549 条失败轨迹、1,020 个 `round>=2` 候选轮次）。**201 条信号仅来自已接受轮次中的 80 个轮次（71 条轨迹）**，不可与历史七模型 805 个块事件相加。

| 实验臂 | 总起点 | 首轮直通 | 失败起点 | 终态总通过 (/300) | `r>=2` 候选轮 | 已接受无信号对照轮 | 已接受有信号轮 | 被拒候选轮 | 有信号轨迹 (/183) | 信号行数 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `raw_flat` | 300 | 117 | 183 | 236 (119/183) | 331 | 164 | 27 | 140 | 24 (无信号对照 159) | 80 |
| `staged_clustered` | 300 | 117 | 183 | 229 (112/183) | 350 | 172 | 28 | 150 | 23 (无信号对照 160) | 67 |
| `staged_unclustered` | 300 | 117 | 183 | 230 (113/183) | 339 | 176 | 25 | 138 | 24 (无信号对照 159) | 54 |

- **被拒候选分布（三臂合计 428 轮）**：以 `no_compile_progress`（100/88/79）、`static_progress_unverified`（15/27/22）、`ambiguous_authorization_scope`（19/21/22）为主，另有范围越界 `out_of_scope_modification`（5/7/7）与 `patch_target_out_of_scope`（1/1/3）、花括号失衡（0/3/3）、截断/提取失败（0/3/2）。
- **历史七模型普通反馈（独立口径，禁止与上表相加）**：`525` 条轨迹中 `123/525`（23.4%）出现跨块新诊断，共 `805` 个块级事件（每轨迹中位数 `2.0`）。超大模型 `dev_src04_086` 在 `qwen4-max`（289 事件）与 `hy4`（103 事件）两条轨迹合计贡献 `392/805`（48.7%）；剔除 `qwen4-max/dev_src04_086` 后，`507/516`（98.3%）事件发生时前轮存在语法阻塞。删减筛查共 `51/525` 条，仅 `7` 条为清晰净减。

## 2. 201 条块级信号（183 去重组）源级核验结果

### 2.1 首要高风险子集：`unmatched_blocks` 且 `compiled_valid`（36 行 / 26 去重组）

**核心发现：36 行（26 组）中整块删除为 `0` 例**，但源级逐条核验揭示了两类被块级信号混淆的关键机制：

| 声明去向 (`declaration_fate`) | 去重组数 (/26) | 信号行数 (/36) | 机制解释与语义风险 |
|---|---:|---:|---|
| `retained_index_mismatch` | 7 | 12 | **词法扫描器边界失配**：`part def C` / `Enterprise` 完好保留；修复去掉前文 `doc`/`comment /* ... */` 外非法 `{}`/`;` 后，无分号注释放入下一条 `part def` 头部并被 `_REJECT_PREFIX_RE` 误拒（但 `dev_src04_045` GLM 两臂同轮删掉了 `locale "en_US"`，已移交 B2） |
| `block_to_semicolon_body_stripped` | 11 | 11 | **隐蔽绑定剥离（移交 B2）**：`requirement` / `perform action` / `part` 声明名仍在，但为绕开 `Cannot override a binding feature value` 将 `{ ... }` 折叠为 `;`，导致 `subject us = unitedStates;`、`subject v = vv;`、`attribute :>> x = ...`、`n = 5` 或 `in` 参数绑定被剥离 |
| `block_to_semicolon_equivalent` | 6 | 11 | **等价或纠错折叠**：旧 `block_audit` 仅索引 `{ ... }` 块；实际将非法花括号写法合法化（如 `allocation2` 改为 `allocate l to p;`、`enum small/medium/large = 60/70/80;`、`x_constraint` 抽取为 `constraint def XConstraint`） |
| `anonymized_equivalent` | 1 | 1 | **匿名语法合法化**：`dev_src04_079` GLM 将 `require constraint resolutionConsistency { <4合取式>; }` 改为合法匿名 `require constraint { <完全相同4合取式> }`，谓词零损失 |
| `replaced_or_retyped` | 1 | 1 | **受损块头修复**：`dev_src04_058` Kimi 将非法 `datatype def A`（被扫描器误索引为 `::def`）修复为合法 `attribute def A` |
| `deleted`（整块删除） | **0** | **0** | 全部 36 行已编译通过轮次中无整块删除 |

### 2.2 其余 `unmatched_blocks`（未编译通过，26 行 / 23 去重组）

| 声明去向 (`declaration_fate`) | 去重组数 (/23) | 信号行数 (/26) | 代表案例与解释 |
|---|---:|---:|---|
| `block_to_semicolon_equivalent` | 11 | 13 | `dev_src04_070` `verificationPlan` / `dev_src04_079` Qwen `raw_flat` 迁出为外部 `bind`、`dev_src04_026` `publishingLoop`/`sendPublish` 抽取为 `action def`、`dev_src04_024` GLM 折叠子句 |
| `retained_index_mismatch` | 4 | 5 | `dev_src04_045` Kimi 3 组 `comment` 边界失配 + `dev_src04_064` Kimi 非法 `parallel state def s` 前缀 |
| `renamed` | 3 | 3 | `dev_src04_086` Qwen 两臂将关键字 `ordered` 改为 `rankOrdering`；`dev_src04_043` Kimi `initialization` → `initializationState` |
| `moved_or_renested` | 2 | 2 | `dev_src04_026` DeepSeek `delivering` / `receivePublish` 迁入新抽出的 `action def PublishingLoop` |
| `deleted`（真实整块删除） | **1** | **1** | `dev_src04_026` GLM `staged_clustered` r2 删除 `topicsMatch` 约束且无替代（移交 B2；终态仍未通过） |
| `anonymized_equivalent` | 1 | 1 | `dev_src04_079` GLM `staged_clustered` r3 同款匿名 `require constraint` |
| `replaced_or_retyped` | 1 | 1 | `dev_src04_030` Qwen 删除本地 `SemanticMetadata` 改为错误命名空间 `import Metadata::SemanticMetadata`（移交 B2） |

### 2.3 文本未变新报错 (`unchanged_text_newly_reporting`, 118 行 / 116 去重组 / 30 个唯一修改跃迁)

- **100%（118/118 行、30/30 跃迁）发生在存在语法阻塞的轮次**（`syntax_unblocked_progress` 30 行、`syntax_errors_reduced` 88 行；纯静态错误轮次为 **0**）。
- `syntax_cascade_namespace_breakage`：**53** 个去重组
- `partial_syntax_recovery_downstream_exposure`：**33** 个去重组
- `syntax_unblock_parse_recovery`：**30** 个去重组

### 2.4 文本变化新报错 (`changed_text_newly_reporting`, 21 行 / 18 去重组)

- `syntax_cascade_namespace_breakage`：**5** 个去重组
- `parent_scope_absorbs_collapsed_child_error`：**4** 个去重组
- `local_edit_syntax_or_semantic_shift`：**3** 个去重组
- `local_edit_regression`：**2** 个去重组
- `local_edit_error_substitution`：**1** 个去重组
- `local_edit_kind_change_regression`：**1** 个去重组
- `syntax_unblock_parse_recovery`：**1** 个去重组
- `intra_block_syntax_unmasking`：**1** 个去重组

## 3. 两个可完整回放的反例（贯穿案例候选）

### 反例一（假报警掩盖工具盲区 + 同类编辑潜藏元数据损失）：`dev_src04_012` & `dev_src04_045`

- **案例 1A（纯扫描器假报警）**：`dev_src04_012`（需求要求定义无内部部件与属性的组件 `C` 及若干注释），`dashscope/deepseek-v4.1-flash`（`raw_flat` / `staged_unclustered` / `staged_clustered` 第 2 轮，`ea6ad3cd -> 70c3eb9d`）。
  - **前稿（L7-L25）**：`comment secondaryNote about standaloneNote { /* ... */ }` 与 `part def C { ... }` 均带非法 `{ }`，Pilot 报 3 错（2 语法 + 1 静态）；词法扫描器因 `}` 重置 `stmt_start` 而索引到 `MinimalAnnotationDocModel::C`。
  - **后稿（L11）**：去除注释体外的 `{ }`，Pilot 错误由 `3 -> 0`（`compiled_valid`）。但 SysML v2 的 `comment ... /* ... */` 既无 `{ }` 也无 `;`，导致 `scan_sysml_blocks` 将前一条 `comment` 文本拼入 `part def C {` 头部并触发 `_REJECT_PREFIX_RE`，误报 `unmatched_blocks`。
  - **未决问题**：声明体仍在（排除整块被删），但注释的 `about` 指向与多条文档归属仍需 B1/B2 需求核验；且 `ast_blocks.py` 需在后续版本中补齐 `doc`/`comment /* ... */` 终止界定。
- **案例 1B（同一假报警伴随真实语义退化）**：`dev_src04_045`、`zhipu/glm-5.4` 第 2 轮（`936b60e3 -> 72cc71ad` / `e36f45b5`）。同样触发 `CommentTest::C` 扫描器假报警并 `compiled_valid`，但 `staged_clustered` 与 `staged_unclustered` 两臂为了消解 `locale = "en_US";` 语法错误，**直接删除了正式的 `locale "en_US"` 构造**（仅 `raw_flat` 保留了合法语法 `comment locale "en_US" /* ... */`）。

### 反例二（`compiled_valid` 下的隐蔽绑定剥离 vs 等价折叠）：`dev_src04_024`（对比 `dev_src04_041`）

- **隐蔽绑定剥离**：`dev_src04_024`（`JohnIndividualExample`），`qwen4-max` `raw_flat` 第 2 轮（`3b48b3ba -> 90551c9f`，`errors: 6 -> 0`，`compiled_valid`）。
  - **前稿（L197-L203）**：`requirement usPresidentialMinimumAge : PresidentialMinimumAgeRequirement { subject us = unitedStates; }` 与 `requirement usExactlyOnePresident : ExactlyOnePresidentRequirement { subject us = unitedStates; }`，Pilot 在 L152/L205 报 `Cannot override a binding feature value`（并在 L214-L215 报 `end ref part` 语法错）。
  - **后稿（L197-L199）**：模型将两条需求折叠为分号语句 `requirement usPresidentialMinimumAge : PresidentialMinimumAgeRequirement;` 与 `requirement usExactlyOnePresident : ExactlyOnePresidentRequirement;`（并移除了 L124 `presidentOfCountryCount = 0` 的初值）。模型编译通过，声明数量和名称完全不变，但**两条需求与 `unitedStates` 主体的显式绑定被静默剥离**（类似现象在 `dev_src04_042` `analysisObjective` 剥离 `subject v = vv;` 再次出现）。
- **等价折叠对照**：`dev_src04_041`（`AllocationTest::allocation2`，Qwen & GLM）执行了完全相同的“花括号块 -> 分号语句”折叠，将非法 `allocation allocation2 { end ... = l; end ... = p; }` 改为合法 `allocation allocation2 : Logical_to_Physical allocate l to p;`，反而修复了关系语义。
- **方法论启示**：仅凭块匹配、实体计数或编译通过无法区分“合法折叠修复”与“剥离内部绑定换取编译通过”，必须结合 B1/B2 的逐项需求见证（检查主体/对象/绑定）进行判定。

## 4. 移交 B2 的疑似语义损失清单（共 15 个去重组）

完整明细见 [`a1_suspected_losses_for_b2.csv`](a1_suspected_losses_for_b2.csv)：

| 组 ID | 需求 | 模型 | 实验臂与轮次 | 决策 | 声明去向 | B2 核验要点 |
|---|---|---|---|---|---|---|
| `A1G_004` | `dev_src04_024` | `qwen4-max` | `raw_flat:r2` | `compiled_valid` | `block_to_semicolon_body_stripped` | Stripped `subject us = unitedStates;` inside `requirement usExactlyOnePresident` during block->semicolon collapse to pass compilation. |
| `A1G_005` | `dev_src04_024` | `qwen4-max` | `raw_flat:r2` | `compiled_valid` | `block_to_semicolon_body_stripped` | Stripped `subject us = unitedStates;` inside `requirement usPresidentialMinimumAge` during block->semicolon collapse to pass compilation. |
| `A1G_008` | `dev_src04_042` | `qwen4-max` | `raw_flat:r2` | `compiled_valid` | `block_to_semicolon_body_stripped` | Stripped `subject v = vv;` from `requirement analysisObjective` (and `m = 12.0 [kg]` override on `vv`) to compile. |
| `A1G_010` | `dev_src04_045` | `zhipu/glm-5.4` | `staged_clustered:r2` | `compiled_valid` | `retained_index_mismatch` | part def C retained, but sibling edit dropped formal `locale "en_US"` metadata on comments. |
| `A1G_011` | `dev_src04_045` | `zhipu/glm-5.4` | `staged_unclustered:r2` | `compiled_valid` | `retained_index_mismatch` | part def C retained, but sibling edit dropped formal `locale "en_US"` metadata on comments. |
| `A1G_012` | `dev_src04_050` | `qwen4-max` | `raw_flat:r3` | `compiled_valid` | `block_to_semicolon_body_stripped` | Stripped `attribute :>> x = DecisionTestSystem::x;` in `decisionTest`; verify in B2 whether inherited `x = 1` satisfies requirement or loses shared-variable linkage. |
| `A1G_013` | `dev_src04_050` | `qwen4-max` | `staged_clustered:r3` | `compiled_valid` | `block_to_semicolon_body_stripped` | Stripped `attribute :>> x = DecisionTestSystem::x;` in `decisionTest`; verify in B2 whether inherited `x = 1` satisfies requirement or loses shared-variable linkage. |
| `A1G_014` | `dev_src04_050` | `qwen4-max` | `staged_clustered:r3` | `compiled_valid` | `block_to_semicolon_body_stripped` | Stripped `attribute :>> x = DecisionTestSystem::x;` in `decisionTestControl`; verify in B2 whether inherited `x = 1` satisfies requirement or loses shared-variable linkage. |
| `A1G_019` | `dev_src04_058` | `qwen4-max` | `staged_clustered:r2` | `compiled_valid` | `block_to_semicolon_body_stripped` | Stripped `attribute redefines n = 5;` on `part system : Assembly[1]`; verify in B2 whether `Assembly` already binds `n = 5`. |
| `A1G_021` | `dev_src04_079` | `qwen4-max` | `staged_clustered:r3` | `compiled_valid` | `block_to_semicolon_body_stripped` | Stripped 3 explicit `in` parameter bindings on `providePower4Cyl` relying on inherited bindings from `Vehicle::providePower`; verify in B2. |
| `A1G_022` | `dev_src04_079` | `qwen4-max` | `staged_unclustered:r4` | `compiled_valid` | `block_to_semicolon_body_stripped` | Stripped 3 explicit `in` parameter bindings on `providePower4Cyl` relying on inherited bindings from `Vehicle::providePower`; verify in B2. |
| `A1G_023` | `dev_src04_079` | `qwen4-max` | `staged_clustered:r3` | `compiled_valid` | `block_to_semicolon_body_stripped` | Stripped 3 explicit `in` parameter bindings on `providePower150` relying on inherited bindings from `Vehicle::providePower`; verify in B2. |
| `A1G_024` | `dev_src04_079` | `qwen4-max` | `staged_unclustered:r4` | `compiled_valid` | `block_to_semicolon_body_stripped` | Stripped 3 explicit `in` parameter bindings on `providePower150` relying on inherited bindings from `Vehicle::providePower`; verify in B2. |
| `A1G_037` | `dev_src04_026` | `zhipu/glm-5.4` | `staged_clustered:r2` | `syntax_errors_reduced` | `deleted` | Genuine deletion of `constraint topicsMatch` (topic-matching predicate removed without replacement). |
| `A1G_038` | `dev_src04_030` | `qwen4-max` | `staged_clustered:r3` | `syntax_unblocked_progress` | `replaced_or_retyped` | Local SemanticMetadata definition deleted and replaced with unresolved `Metadata::SemanticMetadata` import. |

## 5. 交付产物清单

- `defect_transitions.csv`：全部 201 行块级信号的逐条回溯表（含前后位置、前后诊断、后续轮次去向、声明去向、成因、代码见证与裁决状态）。
- `defect_transitions_dedup_183.csv`：按 `(before, after, scope, signal)` 去重后的 183 组审阅表（保留全部 `arm_backrefs`）。
- `a1_full_denominator_summary.csv` / `.json`：含首轮直通（117）、未触发对照轮、被拒候选及历史七模型独立参考口径的全分母统计。
- `a1_requirement_summary.csv`：24 条触发需求的分项统计表。
- `a1_suspected_losses_for_b2.csv`：移交 B2 的 15 组疑似语义损失与待核验清单。
