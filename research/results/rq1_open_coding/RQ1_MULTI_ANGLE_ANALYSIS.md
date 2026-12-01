# RQ1 阶段 2C-Ext：多维度深度实证分析报告（Angles A–F）

- 数据范围：`split1_dev_diag`（$N=75$ 条不同需求 × 3 固定单快照模型 × 4 基线 = 900 条轨迹）；外部 LLM API 调用为 0，严格隔离盲测集与留出验证集。

## Angle A：语法构造（`grammar_tags`）与模型规模悬崖画像

### A1. 按 SysML v2 `grammar_tags` 汇总三模型通过率

| 构造标签 | 需求数 | Pooled zero_shot | Pooled few_shot | Pooled cot | Pooled vanilla_gcr | Δ(few-zero) | Δ(gcr-zero) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `general_structure` | 2 | 0.0% | 16.7% | 0.0% | 16.7% | +16.7% | +16.7% |
| `state_machine` | 9 | 0.0% | 14.8% | 0.0% | 29.6% | +14.8% | +29.6% |
| `constraint` | 8 | 4.2% | 12.5% | 4.2% | 45.8% | +8.3% | +41.7% |
| `action` | 23 | 5.8% | 24.6% | 5.8% | 49.3% | +18.8% | +43.5% |
| `connection` | 20 | 6.7% | 15.0% | 5.0% | 50.0% | +8.3% | +43.3% |
| `conjugated_port` | 12 | 8.3% | 22.2% | 11.1% | 50.0% | +13.9% | +41.7% |
| `flow` | 14 | 7.1% | 26.2% | 7.1% | 52.4% | +19.1% | +45.2% |
| `requirement` | 10 | 10.0% | 13.3% | 6.7% | 56.7% | +3.3% | +46.7% |
| `port` | 18 | 13.0% | 33.3% | 14.8% | 61.1% | +20.4% | +48.1% |
| `attribute` | 38 | 6.1% | 26.3% | 7.0% | 61.4% | +20.2% | +55.3% |
| `part_usage` | 51 | 15.7% | 31.4% | 15.7% | 66.0% | +15.7% | +50.3% |
| `part_def` | 48 | 17.4% | 35.4% | 17.4% | 71.5% | +18.1% | +54.2% |

### A2. 按参考模型实体规模分桶（三模型汇总，仅用于离线分析，严禁作运行时路由输入）

| 规模分桶 | 需求数 | `zero_shot` CSR (AnyTrunc%) | `few_shot` CSR (AnyTrunc%) | `vanilla_gcr` CSR@4 (AnyTrunc% / FinalTrunc%) |
| :--- | :---: | :---: | :---: | :---: |
| small (<40 entities) | 20 | 36.7% (6.7%) | 48.3% (3.3%) | 86.7% (15.0% / 6.7%) |
| medium (40-99 entities) | 32 | 10.4% (7.3%) | 34.4% (4.2%) | 62.5% (20.8% / 8.3%) |
| large (100-199 entities) | 11 | 0.0% (15.2%) | 15.2% (12.1%) | 57.6% (24.2% / 15.2%) |
| xlarge (>=200 entities) | 12 | 2.8% (36.1%) | 16.7% (13.9%) | 50.0% (52.8% / 19.4%) |

- **75 条需求通过次数分布（0–12 次配置）**：`{'0': 7, '1': 13, '2': 7, '3': 11, '4': 12, '5': 8, '6': 3, '7': 5, '8': 2, '9': 2, '10': 2, '11': 1, '12': 2}`；`0/12` 全军覆没共 **7** 条（中位行数 30.0、中位实体数 84.0）vs `>=9/12` 易解共 **7** 条（中位行数 13.0、中位实体数 14.0）。

## Angle B：推理 Token 经济学、截断解剖与 `vanilla_gcr` 成本占比

### B1. 唯一截断 API 调用解剖（按模型去重 `vanilla_gcr` 首轮复用）

| 模型 | 唯一截断调用数 | 提取失败数 | 输出<=50 Token 数 | 中位推理 Token | 中位输出 Token | 推理占总完成 Token 中位占比 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `dashscope/deepseek-v4.1-flash` | 7 | 7 | 7 | 32768.0 | 0.0 | 100.0% |
| `qwen4-max` | 46 | 22 | 22 | 31647.0 | 958.0 | 97.1% |
| `zhipu/glm-5.4` | 136 | 125 | 126 | 32767.0 | 1.0 | 100.0% |

### B2. `vanilla_gcr` 总计算成本归属分布（首轮即过 vs 修复通过 vs 最终仍失败轨迹成本占比）

| 模型 | 结果归属 | 样本数 | LLM 调用占比 | 总 Token 占比 | 推理 Token 占比 | 总耗时占比 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `dashscope/deepseek-v4.1-flash` | `r1_pass` | 12 | 5.8% | 2.7% | 2.9% | 2.6% |
| `dashscope/deepseek-v4.1-flash` | `repaired_to_pass` | 38 | 46.2% | 41.2% | 40.4% | 39.9% |
| `dashscope/deepseek-v4.1-flash` | `final_fail` | 25 | 48.1% | 56.0% | 56.7% | 57.5% |
| `qwen4-max` | `r1_pass` | 16 | 8.6% | 3.1% | 3.4% | 3.5% |
| `qwen4-max` | `repaired_to_pass` | 44 | 59.1% | 52.2% | 52.6% | 52.6% |
| `qwen4-max` | `final_fail` | 15 | 32.3% | 44.7% | 44.0% | 43.9% |
| `zhipu/glm-5.4` | `r1_pass` | 5 | 2.0% | 0.5% | 0.5% | 0.5% |
| `zhipu/glm-5.4` | `repaired_to_pass` | 34 | 39.4% | 30.2% | 29.1% | 30.3% |
| `zhipu/glm-5.4` | `final_fail` | 36 | 58.5% | 69.2% | 70.4% | 69.1% |

## Angle C：`vanilla_gcr` 错误黏滞度排行与局部改写差异度

- 全部相邻失败轮次转移数：**415**

### C1. 黏滞度最高的 Top 12 归一化诊断模板（按跨轮持续率排序）

| 类型 | 归一化诊断 | $t$ 轮出现 | $t+1$ 消除(率) | $t+1$ 持续(黏滞率) | $t+1$ 跨轮新引入次数 |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `syntax` | `Empty extracted SysML source.` | 89 | 41 (46.1%) | 48 (53.9%) | 41 |
| `syntax` | `no viable alternative at input '<ID>'` | 214 | 124 (57.9%) | 90 (42.1%) | 48 |
| `syntax` | `missing EOF at '<ID>'` | 96 | 57 (59.4%) | 39 (40.6%) | 25 |
| `syntax` | `missing '<ID>' at '<ID>'` | 39 | 28 (71.8%) | 11 (28.2%) | 10 |
| `syntax` | `mismatched input '<ID>' expecting '<ID>'` | 129 | 94 (72.9%) | 35 (27.1%) | 44 |
| `semantic` | `Must have at least two related elements` | 85 | 62 (72.9%) | 23 (27.1%) | 33 |
| `semantic` | `Cannot identify flow end (use dot notation)` | 31 | 23 (74.2%) | 8 (25.8%) | 12 |
| `semantic` | `Couldn't resolve reference to Type '<ID>'.` | 137 | 103 (75.2%) | 34 (24.8%) | 31 |
| `semantic` | `Couldn't resolve reference to Element '<ID>'.` | 67 | 52 (77.6%) | 15 (22.4%) | 17 |
| `semantic` | `An attribute must be typed by attribute definitions.` | 100 | 80 (80.0%) | 20 (20.0%) | 22 |
| `semantic` | `Couldn't resolve reference to Classifier '<ID>'.` | 21 | 17 (81.0%) | 4 (19.1%) | 8 |
| `semantic` | `A usage must be typed by definitions.` | 56 | 46 (82.1%) | 10 (17.9%) | 17 |

### C2. 不同轨迹结果的局部改写差异度对比（观测共现，非因果归因）

| 转移类别 | 转移次数 | 行序列差异度 1-ratio (均值/中位) | 实改行占比(均值/中位) | 块变动率(均值/中位) |
| :--- | :---: | :---: | :---: | :---: |
| `clean_no_reg_no_del` | 217 | 0.1192 / 0.08 | 0.1441 / 0.1 | 0.2242 / 0.12 |
| `with_rpa_reg_event` | 37 | 0.168 / 0.12 | 0.2035 / 0.16 | 0.3196 / 0.2 |
| `with_rpa_reg_changed_block` | 29 | 0.2079 / 0.21 | 0.2513 / 0.23 | 0.3955 / 0.29 |
| `in_rpa_del_trajectory` | 35 | 0.0944 / 0.06 | 0.1197 / 0.08 | 0.2465 / 0.14 |

## Angle D：`Pool 0` 静态 3 卡覆盖范围与 `few_shot` 诊断消解机制

- 当前 `few_shot` 固定使用 `['pool0_card_06', 'pool0_card_13', 'pool0_card_16']`，已覆盖 `state_machine` 与 `constraint` 等标签（`['attribute', 'conjugated_port', 'connection', 'constraint', 'part_def', 'part_usage', 'port', 'requirement', 'state_machine']`）；标签层面未覆盖 `split1_dev_diag` 中的 **`['action', 'flow', 'general_structure']`**（其余 15 张未用卡片不等于 15 类未覆盖构造）。
- **全覆盖标签子集** (N=43): Pooled `zero_shot`=21.7% $\rightarrow$ `few_shot`=36.4% (+14.7%)
- **含未覆盖标签（`action`/`flow` 等）子集** (N=32): Pooled `zero_shot`=5.2% $\rightarrow$ `few_shot`=27.1% (+21.9%)
- `few_shot` 总失败轨迹 **152** 条中，有 **70** 条包含静态 3 卡未覆盖标签。

### D1. `few_shot` 相比 `zero_shot` 报错案例数降幅最大的 Top 10 诊断模板

| 类型 | 归一化诊断 | `zero_shot` 案例数 | `few_shot` 案例数 | 变化量 |
| :--- | :--- | :---: | :---: | :---: |
| `semantic` | `Couldn't resolve reference to Type '<ID>'.` | 86 | 28 | **-58** |
| `semantic` | `An attribute must be typed by attribute definitions.` | 64 | 24 | **-40** |
| `syntax` | `no viable alternative at input '<ID>'` | 117 | 82 | **-35** |
| `syntax` | `mismatched input '<ID>' expecting '<ID>'` | 67 | 35 | **-32** |
| `syntax` | `missing EOF at '<ID>'` | 50 | 25 | **-25** |
| `syntax` | `extraneous input '<ID>' expecting EOF` | 35 | 14 | **-21** |
| `semantic` | `A usage must be typed by definitions.` | 36 | 17 | **-19** |
| `syntax` | `missing '<ID>' at '<ID>'` | 28 | 11 | **-17** |
| `semantic` | `An occurrence, item or part must be typed by occurrence definitions.` | 29 | 18 | **-11** |
| `semantic` | `Must have at least two related elements` | 44 | 34 | **-10** |

## Angle E：三模型互补性（Venn）与异质失败画像矩阵

| 基线 | 全过 | 恰 2 过 | 独 DeepSeek | 独 Qwen | 独 GLM | 全败 | 3 模型联合并集 CSR |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `zero_shot` | 4 | 4 | 5 | 8 | 0 | 54 | 21/75 (28.0%) |
| `few_shot` | 8 | 12 | 14 | 10 | 1 | 30 | 45/75 (60.0%) |
| `cot` | 4 | 4 | 5 | 9 | 1 | 52 | 23/75 (30.7%) |
| `vanilla_gcr` | 31 | 20 | 4 | 11 | 1 | 8 | 67/75 (89.3%) |

## Angle F：有效模型结构完整度与 9 例 `RPA-Del` 净删减 / 10 例 `S1` 遗漏明细

- 清晰源码建模声明净减少 `RPA-Del` 轨迹共 **9** 条（其中 Qwen 占多数，单次最高净删 -306 条声明语句）；确认 `S1` 遗漏共 **10** 条（详细逐条表见 `RQ1_MULTI_ANGLE_ANALYSIS.json`）。

## 七、基于全部多维度数据的下一步行动研判

### I1. 静态 3 卡已覆盖 state_machine/constraint，仅标签级未覆盖 action/flow/general_structure；动态选卡作待验证假设
- **数据证据**：现有 3 张静态卡片（['pool0_card_06', 'pool0_card_13', 'pool0_card_16']）已覆盖 state_machine 与 constraint；标签层面仅未覆盖 ['action', 'flow', 'general_structure']（虽有 15 张卡片未启用，但并不意味着有 15 类构造未覆盖）。未覆盖标签子集（N=32）下 few_shot 相对 zero_shot 增益为 +21.9%，且 70/152 条 failed few_shot 含此类标签。
- **后续决策建议**：尚无消融证据证明补卡必定改善这些失败；Phase 3 将基于输入需求文本与诊断线索（严禁使用参考元数据）开展动态选卡对照验证。

### I2. 截断时推理预算接近耗尽，且最终失败轨迹占 vanilla_gcr 高额计算成本
- **数据证据**：GLM 共有 136 次唯一截断调用，Qwen 46 次，DeepSeek 7 次；截断调用中 reasoning_tokens 占据完成预算绝大部分。最终仍失败轨迹（final_fail）在 DeepSeek 与 GLM 的 vanilla_gcr 总 Token 成本中分别占 56.0% 和 69.2%。
- **后续决策建议**：保持所有模型默认开启思考模式，设置显式截断恢复路径作为待验证策略；尚不能先验确定压缩上下文必然能控制推理耗尽。

### I3. 高黏滞报错与大幅重写伴随现象共同支撑范围约束与精确语法/库提示的研究动机
- **数据证据**：在 vanilla_gcr 相邻失败转移中，`Empty extracted SysML source.` 持续率达 53.9%；同时伴有块改动回归的转移呈现更高的行序列差异度（均值 0.2079 vs clean 0.1192）。
- **后续决策建议**：上述仅反映共现关系而非因果证明（不能宣称重写幅度导致破坏）；足以支撑在 Phase 3 中研究范围约束与依赖扩展机制。

### I4. 三模型存在输出互补性，且 9 例声明净减少支撑增加内容丢失筛查
- **数据证据**：vanilla_gcr 三模型联合并集达 89.3%（说明存在跨模型输出互补）；同时存在 9 条清晰源码建模声明净减少的 RPA-Del 轨迹（尚不能直接宣称这 9 条均删掉了书面需求）。
- **后续决策建议**：联合并集不意味着单一公平预算 Agent 可达 89.3%；9 例净删减推动我们在 Phase 3 设计语句族+实体联合内容丢失筛查。

### I5. 大规模参考模型通过率偏低（仅用于离线剖析，严禁作运行时路由输入）
- **数据证据**：离线按参考模型实体数/行数分层可见：large/xlarge 分桶通过率偏低且全配置 0/12 未解共 7 条。尚不能确立存在通用的“100 实体临界点”。
- **后续决策建议**：在后续验证中专项跟踪高复杂度任务的预算、截断与修复表现；运行时一切路由与选卡严格禁止依赖参考模型元数据。

