# SysML ThesisAgent 下一阶段里程碑 1 报告与失败复盘

2026-12-17 · 基线提交 `fb3fa48` · Pilot 0.63.1 · 零模型调用离线复验 · C2 默认配置未改动。

**结论：支持进入阶段 2（最小跨声明修复），但不建议把阶段 2 退化为继续堆叠零散确定性规则。** 阶段 0 已完成 174 份失败终稿与 354 份历史通过稿的全量 Pilot 0.63.1 复编译对账（100% 精确一致、0 退化）。在零新增模型调用条件下，阶段 1 仅靠通用、唯一指向的语法/引用探针即在 `binding_repair_v1`（8 份 / 3 需求）之外额外转通过 **5 份稿件（覆盖 4 条新需求：`dev_src04_006`、`dev_src04_036`、`dev_src04_058`、`dev_src04_064`，另增 1 份 `dev_src04_037`）**，合计达到 **13 / 174 份、7 条不同需求**；同时图驱动最小授权把 41 份无语法引用稿的平均可编辑块数由 M4 基线的 **6.49 块压降至 4.66 块（-28.2%）**。但数据也清楚表明：剩余瓶颈的主体（作用域/接收者错配 21 稿 85 组、未声明符号 16 稿 48 组、控制流/命令式语法 12 稿、流端点子集 24 稿、连接参与特征 41 稿）属于**多解或跨声明语义重构问题**，必须由阶段 2 的“最小跨声明集合 + 局部保护 + 模型定向修复 + 阶段 3 语义复核”推进。

## 一、交付物清单

| 阶段 | 交付物 | 说明 |
|---|---|---|
| 阶段 0 | [stage0_benchmark.py](../analysis/stage0_benchmark.py)、[stage0_benchmark.json](../results/phase3_thesis_agent/next_stage_m1/stage0_benchmark.json) | 174 份失败终稿 + 354 份历史通过对照稿全量 Pilot 0.63.1 复编译、来源追溯与逐稿对账表 |
| 阶段 3 | [semantic_checks.py](../thesis_agent/semantic_checks.py)、[test_semantic_counterexamples.py](../tests/test_semantic_counterexamples.py) | 旁路只读三值语义检查器（`satisfied` / `conflict` / `unknown`）及固定正反例测试集（4 组 Pilot 实测全过） |
| 阶段 1 | [stage1_diagnostics.py](../thesis_agent/stage1_diagnostics.py)、[evaluate_stage1_prototype.py](../analysis/evaluate_stage1_prototype.py)、[test_stage1_diagnostics.py](../tests/test_stage1_diagnostics.py)、[stage1_evaluation.json](../results/phase3_thesis_agent/next_stage_m1/stage1_evaluation.json) | 语法首锚点定位、动态 Pilot 0.63.1 标准库索引、依赖图与根因分组、最小跨声明局部授权原型及 49+41+354 稿 Pilot 复验数据 |

## 二、阶段 0：全量 Pilot 0.63.1 对账与通过稿退化对照

归档校验：`stage_c_controlled_v2_raw.tar.xz`（SHA-256 与仓库固定值一致），按 `(sample_id, source_sha256)` 去重后固定为 **174 份失败终稿（46 条需求）** 与 **354 份历史通过终稿（62 条需求）**，每份均按 `model / arm / accepted_round / final_round / source_sha256` 完整追溯。

### 1. 历史诊断 vs Pilot 0.63.1 全量复编译对账

| 集合 | 稿件 / 需求 | `exact_match` | 有效性翻转 | 报错数/签名漂移 | 截断或提取失败 | 校验器异常 | 历史同稿冲突 | 缺失/标记元数据 | `fidelity_audit_error` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 失败终稿 | 174 / 46 | 174 | 0 | 0 | 0 | 0 | 0 | 56 | 0 |
| 历史通过对照 | 354 / 62 | 354 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

- **元数据透明说明**：56 份失败终稿的来源中包含 H2a 共享首轮臂（`block_patch` / `whole_file` / `whole_file_basic` 第 1 轮），其 `round_audits[0]` 缺少 `candidate_truncated` 字段，已单列为 `missing_candidate_truncated` 并按 `rounds[0].llm.truncated`（均为 `false`）核验，无实际截断稿件。
- **通过稿退化对照**：在全部 354 份历史通过稿上运行 `binding_repair_v1`（零模型调用），结果 **354/354 保持通过、0 修改、0 退化**。

### 2. 174 份失败终稿基线 vs `binding_repair_v1`（全量 Pilot 0.63.1 实测）

实测结果与讨论稿中的离线合并估计完全一致：总错误由 **2762 降至 2675（-3.15%）**，**8 份转通过（覆盖 3 条需求：`dev_src04_011`、`dev_src04_037`、`dev_src04_041`）**；按错误数分层：

- 原始 Pilot 0.63.1：`1` 错 32 份、`2–5` 错 70 份、`≥6` 错 72 份。
- 经 `binding_repair_v1` 后：`0` 错（转通过）8 份、`1` 错 27 份、`2–5` 错 68 份、`≥6` 错 71 份。

| 剩余错误类别（`binding_repair_v1` 后） | 涉及稿件 | 涉及需求 | 报错数 | 仅含该类错误的稿件 |
|---|---:|---:|---:|---:|
| 引用解析（`resolve reference`） | 66 | 28 | 668 | 12 |
| 语法（`kind == syntax`） | 49 | 25 | 183 | 11 |
| 连接参与特征（`validateConnectorRelatedFeatures`） | 41 | 12 | 174 | 6 |
| 流端点子集关系（`validateFlowEndSubsetting`） | 24 | 7 | 150 | 0 |
| 固定值覆盖（`validateFeatureValueOverriding`） | 21 | 15 | 845 | 7 |
| 其他静态语义规则（类型/元数据/子集特征等） | 116 | 33 | 655 | 39 |

分流子集核对：49 份语法阻塞稿中 **38 份同时带次生诊断**；无语法错误仍有引用问题的 **41 份覆盖 22 条需求**；其余无语法且无引用错误的失败稿为 **84 份（31 条需求，其中 8 份已被 `binding_repair_v1` 转为通过，剩余 76 份）**。

## 三、阶段 3：固定语义正反例集与三值检查器

在动阶段 1 之前固定了独立语义检查器 [semantic_checks.py](../thesis_agent/semantic_checks.py) 与 Pilot 0.63.1 正反例套件 [test_semantic_counterexamples.py](../tests/test_semantic_counterexamples.py)，直接复用 `fidelity_graph.project` 与 `dependencies.trace_limits`，严格输出 `satisfied` / `conflict` / `unknown`（任何部分图或无效图一律输出 `unknown`），并通过 `compare_semantic_reports` 将**原有冲突（`preexisting_conflict`）**与**修复引入冲突（`newly_conflicted`）**分离：

1. **关系种类、参与者与方向**：验证对称 `bind` 换位等价；检出相同端点下 `allocate` 替代 `bind`（`allocation_replaces_binding`）、`bind` 替代 `allocate`、`connect` 替代 `flow`（`connection_replaces_flow`）及有向流/分配反向（`reversed_direction`），并兼容 Pilot `FlowEnd` 的端口级与项级路径。
2. **约束主体、运算符、值、单位与多重性**：支持阈值从约束定义迁至使用处与不等式翻转等价（`dev_src04_027` 模式）及 `[*]` ≡ `[0..*]`；检出单位变化（`threshold_unit_mismatch`，如 `kg → g`）、阈值移位（`threshold_value_mismatch`）、取反断言（`negated_constraint`）及显式多重性冲突。
3. **动作调用、顺序与状态触发**：检出用内联算术替代指定 `perform` / 动作调用（`inline_replaces_invocation`，对应 `dev_src04_043` 模式）、动作先后顺序颠倒（`reversed_order`）及状态机触发信号/目标状态错误（`wrong_transition_target` / `wrong_transition_trigger`）。
4. **抗干扰不变性**：覆盖嵌套限定作用域、同胞同名遮蔽（短名保守弃权 `unknown`）、改名（不误报冲突）、声明顺序变动及未编译通过图（全部弃权）。

当前严格保持旁路观察，未接入在线自动回滚。

## 四、阶段 1：诊断分组、局部授权原型与 Pilot 复验

[stage1_diagnostics.py](../thesis_agent/stage1_diagnostics.py) 动态扫描本地固定 Pilot 0.63.1 `sysml.library`（含短名 `<derivation>` / `<derive>` 与 `alias`），不含任何题号、模型名或参考模型逻辑。在 49 份语法稿、41 份无语法引用稿及 354 份通过对照稿上的 Pilot 0.63.1 实测如下：

### 1. 49 份语法失败稿（25 条需求）

- **定位与保护**：**49 / 49 份（100%）** 均将首个可靠语法错误锚定到受影响声明（块或包级语句），其中 **39 / 49 份（79.6%）** 提取出可字节锁定的健康同胞块。
- **首锚点根因假设分布**：`control_flow_or_imperative_syntax` 12、`construct_clause_or_keyword_form` 10、`unknown_syntax`（显式弃权）10、`kerml_keyword_mismatch` 3、`redefinition_or_modifier_placement` 3、`definition_value_assignment` 3、`binding_to_instead_of_equals` 3、`reserved_keyword_as_identifier` 2、`parallel_state_modifier_order` 2、`stray_semicolon_after_brace` 1。
- **回滚门控探针实测**（仅对高置信唯一锚点触发，12 次 Pilot 调用）：
  - 试修 **12 份**，接受 **9 份**，回滚 **3 次**。
  - **完全解除语法阻塞（`syntax > 0 → 0`）：6 份（5 条需求）**；语法错误总数 `183 → 156`（残留 156）；解除阻塞后新暴露语义错误仅 **1 条**（`dev_src04_008`）。
  - **直接转通过：3 份（3 条全新需求：`dev_src04_006`、`dev_src04_058`、`dev_src04_064`）**，分别是 `assoc def → connection def`、`datatype def → attribute def`、`parallel state s → state s parallel`。

### 2. 41 份无语法错引用失败稿（22 条需求）

- **依赖图分组与最小局部授权对比**：共聚类出 **187 个引用根因组**；最小跨声明授权将平均可编辑块数由现有 M4 词法 1-hop 的 **6.49 块降至 4.66 块（-28.2%）**，平均保持 **64.7%** 的唯一声明块字节锁定（41 份稿在 M4 基线下：`scoped_patch_ready` 22、`scoped_compatible_only` 16、`fallback_unscoped` 3）。
- **引用根因假设分布（按组 / 按稿）**：
  - `out_of_scope_or_receiver_mismatch`：85 组 / 21 稿（主瓶颈）
  - `unknown_reference`（显式弃权，文件与标准库均未声明）：48 组 / 16 稿
  - `missing_stdlib_import`：23 组 / 14 稿
  - `missing_sibling_package_import`：10 组 / 2 稿
  - `qualified_separator_instead_of_feature_chain`（含 `validateSubsettingFeaturingTypes` 提示 `use dot notation`）：10 组 / 4 稿
  - `definition_referenced_as_feature`：5 组 / 5 稿
  - `broken_import_namespace`：3 组 / 3 稿
  - `doubled_package_prefix`：2 组 / 2 稿
  - `broken_import_membership_remap`：1 组 / 1 稿
- **零新增错误回滚门控探针实测**（37 次 Pilot 调用）：
  - 试修 **20 份**，接受 **11 份**，回滚 **18 次**（其中 **15 次因引入新错误触发零新错回滚**，3 次无错误下降回滚）。
  - **引用错误清零：3 份（`dev_src04_029`、`dev_src04_036`、`dev_src04_037`）**；引用错误总数 `211 → 169`（残留 169），总错误 `567 → 487`。
  - **直接转通过：2 份（`dev_src04_036`、`dev_src04_037`，单符号精确导入 `RequirementDerivation::derivation` 与 `RequirementDerivation::derive`）**。
- **通过稿退化对照**：在全部 354 份历史通过稿上，阶段 1 探针 **0 触发、0 改动**。

## 五、失败复盘（Rollback & Ceiling Postmortem）

1. **为什么 3 次语法探针被回滚**：
   - `dev_src04_047`（`2198106a`）原句为 `bind ab = a to b;`，同时误用了 `=` 和 `to`，只改 `to → =` 会变成非法的 `bind ab = a = b;`；`dev_src04_039` 两份稿（`ad74dcff`、`ec2c4114`）的外层块或上下文语法已损坏，局部单 token 替换无法降低语法错误数。回滚门控成功拦截了全部 3 次无效修改。
2. **为什么 15 次引用探针因“引入新错误”被回滚**：
   - **遮蔽型下游错误暴露**（如 `dev_src04_036` 其余 3 份稿与 `dev_src04_062`）：补齐缺失的 `RequirementDerivation::derivation` 或同胞包导入后，原链接错误消失，但 Pilot 随即开始校验连接体/类型一致性并暴露出 1 条此前被遮蔽的静态语义错。这说明单步确定性补导入无法独自修复，需要阶段 2 把“补导入 + 目标声明修复”合在一次跨声明上下文中交由模型处理。
   - **作用域不可达的 `:: → .` 替换**（`dev_src04_053`、`dev_src04_061` 共 4 份稿）：虽然 Pilot 报错提示 `use dot notation`，但左侧对象在当前连接/端口上下文中并不具备可链式访问路径，机械改 `.` 会引入 2 条新错误，必须结合定义与使用点共同重写。
3. **探针预算上限与局部确定性收益边界**：
   - `dev_src04_005`（`e6a97d99`）的 8 条错误全部来自缺少同胞包 `GlobalPrototypes` 的导入；受 `max_probes=6` 限制只导入了 6 个（`8 → 2`），若按同胞包批量校验可一次清空，但这仍只是单题局部收益。
   - 算上 `binding_repair_v1`（8 份 / 3 需求）与阶段 1 探针（5 份 / 4 新需求 + 1 份 `dev_src04_037`），**纯零模型调用的确定性上限约为 13–15 份 / 7–8 条需求**，尚不足以单独跨过 `18 / 174（≥8 需求）` 门槛；同时 174 份失败稿的核心主体（`out_of_scope_or_receiver_mismatch` 21 稿、`control_flow_or_imperative_syntax` 12 稿、`construct_clause_or_keyword_form` 10 稿、`definition_referenced_as_feature` 5 稿、`flow_end_subsetting` 24 稿、`connector_related_features` 41 稿）天然多解，**阶段 2 的重点应直接放在：把阶段 1 的根因分组、相关定义/使用点上下文与最小局部保护区送入模型（沿用 4 次请求上限），并用阶段 3 的三值语义检查作旁路复核。**

## 六、复现与全套校验

所有校验无需模型密钥，均已在当前仓库实测通过（`pytest`：**178 passed, 4 skipped**；`verify_offline`：**7/7 PASS**；`ruff check`：0 错误）：

```powershell
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "$PWD;$PWD/backend/src;$PWD/research"
$py = "backend/.venv/Scripts/python.exe"
& $py -B -m research.analysis.stage0_benchmark --output ../stage0-recheck.json
& $py -B -m research.analysis.evaluate_stage1_prototype --output ../stage1-recheck.json
& $py -B -m pytest -q -p no:cacheprovider research/tests/test_semantic_counterexamples.py research/tests/test_stage1_diagnostics.py
& $py -B -m pytest -p research.analysis.rq1_pytest_guard -p no:cacheprovider -q research/tests
& $py -B -m research.analysis.verify_offline
```
