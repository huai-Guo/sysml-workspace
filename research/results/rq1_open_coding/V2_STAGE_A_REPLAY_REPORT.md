# ThesisAgent v2 Stage A 离线回放与 BM25 排位验收报告（修订版）

- **数据快照**：`split1_dev_diag`（`6ff3d4d`，29 份输入文件已哈希校验，0 外网/API 调用）
- **BM25 索引版本**：`okapi_bm25_v1`（`k1=1.5, b=0.75`）

## 1. 1,024 个历史 GCR 前态回放核验（M3 / M4）

- 总回放前态数：**`1024`**
- 路由分布：`{'path_b_syntax_unblock': 759, 'path_c_scoped_semantic': 214, 'path_a_truncation_recovery': 51}`
- Path C 授权计划分布：`{'fallback_ambiguous_scope': 110, 'scoped_compatible_only': 32, 'scoped_patch_ready': 55, 'fallback_unscoped': 17}`（注：`fallback_ambiguous_scope = 110` 在启用守卫时严格保留上一状态，不再接受改写健康块的全文候选；仅 `scoped_compatible_only = 32` 在可靠授权前提下走经候选边界与保护字节校验的兼容全文路径）
- Path C 降级/兼容原因：`{'unscoped_diagnostics_present': 105, 'parent_with_locked_descendants': 32, 'insufficient_unique_blocks': 10, 'scope_ratio_exceeded_or_no_locked_blocks': 7, 'error_in_duplicate_block': 5}`
- **原文区间划分不变量失败数**：**`0`**；**矛盾锁定失败数**：**`0`**（注：候选边界与未授权同级声明拦截另由 `test_v2_gate_counterexamples_ambiguous_scope_and_injected_unrequested_sibling` 等离线单测门禁验证）
- 父子嵌套解耦统计：子块可写+父壳互补锁定（`scoped_patch_ready`）= **`9`**；父块可写含锁定后代（`scoped_compatible_only`）= **`32`**
- 诊断聚类压缩比：Path B 语法错 `7197 -> 3700`（**1.945×**）；Path C 语义错 `2613 -> 893`（**2.926×**）

## 2. 238 个转正轮次的分层到达与拒绝计数（M5）

| 统计口径 | 总数 | Layer 1（提取/截断）拒绝 | 到达 Layer 3 内容守卫 | Layer 3 内容守卫拒绝 | 最终接受 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **完整序贯验收流水线** | `238` | `1` | `237` | `0` | `237` |
| **单独测 Layer 3（绕过 Layer 1 截断标记）** | `238` | `—` | `238` | `1` | `237` |

- 说明：完整流水线中被拒的 `1` 例（如 `stmt: 291 -> 0`）先被 Layer 1 截断检查拒绝而未进入 Layer 3；单独测 Layer 3 时触发分布为 `{'extreme_statement_drop': 1}`。

## 3. M1 Okapi BM25 排位核验（严格区分原始基线实测诊断 vs 构造探针）

- **原始基线逐字出现诊断（N=9）**：Top-1 对齐 **`5/9`**，Top-2 对齐 **`6/9`**；
- **构造探针（N=3，基线未逐字出现，单独标出）**：Top-1 对齐 **`3/3`**，Top-2 对齐 **`3/3`**；
- **75 条开发需求单独查询**：零命中 **`0/75`**，Top-3 覆盖 **`18/18`** 张 Pool 0 卡。

| 来源 | 诊断类别 | 基线出现次数 | 诊断消息 | Top-3 排序结果（BM25） | Top-2 对齐 |
| :--- | :--- | :---: | :--- | :--- | :---: |
| 基线逐字 | `attribute_typing` | `10247` | `An attribute must be typed by attribute definitions.` | `pool0_card_04` (3.63), `pool0_card_08` (2.04), `pool0_card_15` (1.53) | PASS |
| 基线逐字 | `usage_typing_generic` | `5218` | `A usage must be typed by definitions.` | `pool0_card_08` (3.07), `pool0_card_04` (2.11), `pool0_card_02` (1.99) | MISS |
| 基线逐字 | `occurrence_part_typing` | `1597` | `An occurrence, item or part must be typed by occurrence definitions.` | `pool0_card_08` (10.74), `pool0_card_05` (8.29), `pool0_card_09` (6.52) | PASS |
| 基线逐字 | `flow_end_dot_notation` | `979` | `Cannot identify flow end (use dot notation)` | `pool0_card_09` (3.79), `pool0_card_08` (3.62), `pool0_card_17` (1.86) | PASS |
| 基线逐字 | `flow_usage_typing` | `633` | `A flow usage must be typed by flow definitions.` | `pool0_card_08` (10.31), `pool0_card_09` (7.65), `pool0_card_04` (2.11) | PASS |
| 基线逐字 | `connection_two_related_elements` | `1942` | `Must have at least two related elements` | `pool0_card_01` (0.00), `pool0_card_02` (0.00), `pool0_card_03` (0.00) | MISS |
| 基线逐字 | `invoke_behavior_feature` | `660` | `Must invoke a behavior or a behavioral feature` | `pool0_card_03` (2.60), `pool0_card_01` (0.00), `pool0_card_02` (0.00) | MISS |
| 基线逐字 | `binding_feature_override` | `3556` | `Cannot override a binding feature value` | `pool0_card_07` (3.40), `pool0_card_11` (2.88), `pool0_card_15` (2.65) | PASS |
| 基线逐字 | `redefining_feature_constant` | `339` | `Subsetting/redefining feature must be constant if subsetted/redefined feature is constant` | `pool0_card_03` (5.21), `pool0_card_10` (1.89), `pool0_card_13` (1.81) | PASS |
| **构造探针** | `port_conjugated_interface` | `0` | `Port conjugation mismatch on interface connection end.` | `pool0_card_06` (11.65), `pool0_card_07` (4.97), `pool0_card_17` (3.72) | PASS |
| **构造探针** | `state_transition_trigger` | `0` | `Invalid state transition accept trigger or guard expression.` | `pool0_card_13` (11.13), `pool0_card_12` (8.47), `pool0_card_10` (1.89) | PASS |
| **构造探针** | `constraint_requirement_assertion` | `0` | `Constraint expression inside requirement must evaluate to Boolean.` | `pool0_card_16` (6.69), `pool0_card_14` (5.95), `pool0_card_18` (5.34) | PASS |

### 3.1 对 3 例未对齐基线诊断的“需求 + 诊断联合查询”实测检验

| 诊断类别 | 失败轮次出现数 | 涉及独立需求数 | 联合查询 Top-2 命中 | 联合查询 Top-3 命中 |
| :--- | :---: | :---: | :---: | :---: |
| `usage_typing_generic` | `622` | `67` | `12/67` (17.9%) | `18/67` (26.9%) |
| `connection_two_related_elements` | `614` | `52` | `24/52` (46.2%) | `28/52` (53.8%) |
| `invoke_behavior_feature` | `142` | `21` | `5/21` (23.8%) | `8/21` (38.1%) |
