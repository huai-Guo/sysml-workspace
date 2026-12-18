# SysML ThesisAgent 阶段 2 跨声明修复与阶段 4 消融框架报告（P0–P2 审查校正版）

> **后续复核**　以下为历史版本。[新决策](SEMANTIC_GATE_REVIEW.md)暂缓 P3 四组扩量。原文三例阳性涉及两条需求，未经独立核验，不能据此推断总体零误报。首次发现冲突也不能证明修复引入了损失。留出集 3/19 的提取统计须登记既往访问用途。

2026-12-17 · 候选预设 `cross_decl_v1` / `cross_decl_v1_semantic` · Pilot 0.63.1 · C2 默认配置完全冻结。

**核心结论：针对 [ddc21bb](https://github.com/huai-Guo/sysml-workspace/commit/ddc21bbc50fd719419480643232df0ad1dbe84db) 独立复验发现的 4 项实现与测量问题，已完成全部 P0–P2 修复与双入口全量 Pilot 0.63.1 复验：**

1. **P0-1 双入口修复流程完全统一（`19a35c7`）**：在全部 174 份原失败终稿上，“共享首稿（`initial_state`）”与“正常首轮生成”达到 **174/174 有效态一致、174/174 输出源码一致、174/174 报错数一致（0 差异）**，此前仅通过 11/14 的正常生成入口现已完整复现全部 **14/14**（含 `dev_src04_006`、`dev_src04_058`、`dev_src04_064`）；阶段 4 共享首稿的 7 份首轮转通过样本在正常生成入口亦由 5/7 校正为 **7/7（19/19 首轮改动轨迹 0 差异）**。
2. **P0-2 消融框架逐字前缀比对与语义指标分离（`ea6b88b`）**：前缀分叉审计升级为对基线与候选完整 `system + user` 提示词做 SHA-256 逐字比对，并在 `compare_run_directories` 中严格区分“拦截成功回滚（`semantic_rollbacks_intercepted`）”与“最终留存稿件语义退化/告警（`retained_semantic_losses` / `retained_semantic_alerts`）”。
3. **P1-1 跨声明依赖→授权→补丁→验收闭环打通（`4770b3d`）**：依赖图分析结果直接驱动 M4 `build_authorization_plan`（`authorization_mode = "graph_cross_decl"`）与 `apply_block_patch_plan` 的多块补丁及定向 `<<<IMPORTS Pkg>>>` 槽位放权，在 125 份语法无错的 Path C 失败稿上，为 **27 稿（16 需求）新增 82 个图依赖授权块**，并为 **13 稿（8 需求）开放 14 个定向包导入槽位**（且未增加任何 `fallback_unscoped` 或 `fallback_ambiguous_scope`）。
4. **P1-2 自然语言语义规格自动提取生效（`2d25be4`）**：`extract_semantic_specs(requirement_prompt)` 覆盖 **20/75 条开发需求（42 条规格，涵盖全部 6 类语义家族）** 及 **3/19 条独立验证集需求（4 条规格）**，无需人工提供 `semantic_specs` 即可在运行期自动生效。在 354 份历史通过稿实测中覆盖 **103/354 稿（17 需求）**，产出 **163 `satisfied` / 50 `unknown` / 3 `conflict`**，**3 条冲突全部命中真实模型语义缺陷、0 误报**；在 14 份离线转通过稿中亦自动识别出 2 份 `dev_src04_041` 原始草稿自带的 `allocation_replaces_binding` 既有语义缺陷（而 `cross_decl_v1` 新增 6 份转通稿零冲突）。

> **诚实边界说明**：离线零新增模型调用阶段（P2）验证的是“确定性前置解阻 + 双入口一致性 + 图授权放权可达性 + NL 语义检查精度”。当前离线转通 14 份中，新增 6 份仍主要来自批量/标准库导入与语法锚点解阻；**图驱动跨声明多块/导入补丁与自动语义回滚在真实模型多轮修复上的净贡献，仍须在下一步 P3 真模型同预算配对消融（上限 ≤525 次请求）中实证检验。** 本次未发起任何真模型 API 请求。

---

## 一、针对复验 4 项问题的修复与验证摘要

| 优先级 | 问题 | 根因与修复提交 | 复验结果 |
|---|---|---|---|
| **P0-1** | 离线共享首稿与正常生成路径不一致（11/14 与 5/7） | [scope_guard.py](../thesis_agent/scope_guard.py) 第 759 行语法报错提前返回导致正常生成跳过语法前置探针。拆分 Phase A 语法探针至提前返回之前，并将 [agent.py](../thesis_agent/agent.py) 共享首稿入口统一接入 `run_deterministic_pre_repair`（`19a35c7`）。 | 174 失败稿双入口 **174/174 完全一致**（14/14 转通一致）；183 轨迹首轮改动 **19/19 一致**（7/7 首轮转通一致）。 |
| **P0-2** | 前缀分叉用子串判断且语义回滚与终稿退化混计 | [stage4_ablation.py](../analysis/stage4_ablation.py) 改为 `_PromptCaptureClient` 捕获完整 `messages` 并与 `controlled_v2_unclustered` 逐字比对 SHA-256；统计与盲审分层严格拆分 `semantic_rollbacks_intercepted` 与 `retained_semantic_losses`（`ea6b88b`）。 | `test_stage4_ablation.py` 4/4 通过；183 轨迹逐字分叉审计已重跑落盘。 |
| **P1-1** | 依赖图仅写进提示词，未真正驱动 M4 补丁与导入授权 | 打通 [stage1_diagnostics.py](../thesis_agent/stage1_diagnostics.py) → [patch_engine.py](../thesis_agent/patch_engine.py) → [prompts.py](../thesis_agent/prompts.py) → [agent.py](../thesis_agent/agent.py)：图相关块直接并入 `target_spans`（标记 `graph_dependency`），定向 `<<<IMPORTS Pkg>>>` 仅放行有图导入假设的包且全部受保护字节仍严格校验（`4770b3d`）。 | 端到端 Pilot 单元测试验证多块补丁+定向导入放行及越权拦截；125 份 Path C 失败稿实测 27 稿（+82 块）获图块授权、13 稿（+14 槽位）获定向导入授权。 |
| **P1-2** | 75 条真实开发需求中 `semantic_specs` 输入为 0/75 | 在 [semantic_checks.py](../thesis_agent/semantic_checks.py) 实现纯自然语言规则提取器 `extract_semantic_specs`（修复 `SuccessionFlowUsage <: FlowUsage` 兼容与混合流端点匹配），在 [cross_decl_repair.py](../thesis_agent/cross_decl_repair.py) 默认自动调用，并在 [prompts.py](../thesis_agent/prompts.py) 回传冲突规格详情（`2d25be4`）。 | 覆盖 `20/75` 开发需求（42 规格）+ `3/19` 验证需求（4 规格）；354 通过稿实测 **163 满足 / 50 未知 / 3 真实缺陷（0 误报）**；端到端 `cross_decl_v1_semantic` 无手动规格自动拦截 `allocation_replaces_binding` 测试通过。 |

---

## 二、P2 全量 528 稿双入口离线 Pilot 0.63.1 实测

完整机器可读结果见 [cross_decl_v1_eval_v2.json](../results/phase3_thesis_agent/next_stage_m2/cross_decl_v1_eval_v2.json)（[evaluate_cross_decl_v1.py](../analysis/evaluate_cross_decl_v1.py)）。所有改动稿均经 `compile_pinned` 独立复编译，且全部 174 份失败稿同时通过共享首稿与正常生成双入口核验。

### 1. 174 份失败终稿（46 需求）三臂对照与双入口一致性

| 指标 | `C2`（Pilot 复编译） | `binding_repair_v1` | `cross_decl_v1`（共享首稿） | `cross_decl_v1`（正常首轮生成） |
|---|---:|---:|---:|---:|
| 转通过稿件 / 覆盖需求 | 0 / 0 | 8 / 3 | **14 / 8** | **14 / 8** |
| 原 `binding_repair_v1` 8 份保留 | — | 8 / 8 | **8 / 8（0 丢失）** | **8 / 8（0 丢失）** |
| 相对 `binding_repair_v1` 净增 | — | — | **+6 稿 / +5 新需求** | **+6 稿 / +5 新需求** |
| 报错总数（降幅） | 2762（—） | 2675（-3.15%） | **2528（-8.47%）** | **2528（-8.47%）** |
| 分层：`0` / `1` / `2–5` / `≥6` 错 | 0 / 32 / 70 / 72 | 8 / 27 / 68 / 71 | **14 / 29 / 65 / 66** | **14 / 29 / 65 / 66** |
| 改动稿 / 严格降错稿 / 增错稿 | 0 / 0 / 0 | 17 / 17 / 0 | **37 / 37 / 0** | **37 / 37 / 0** |
| 双入口全集一致性（有效 / 源码 / 报错数） | — | — | **174 / 174（0 差异）** | **174 / 174（0 差异）** |
| 总 Pilot 调用（174 稿） | 174 | 193 | 249（均增 +0.43 次/稿） | — |
| `fidelity_audit_error` | 0 | 0 | **0** | **0** |

- **8 条转通过需求**：`dev_src04_005`（8→0，批量同胞包导入）、`dev_src04_006`（2→0，`assoc def`）、`dev_src04_011`（2→0，连接端补全）、`dev_src04_036`（3→0，`RequirementDerivation::derivation`）、`dev_src04_037`（3 份：2 份连接端补全 + 1 份 `RequirementDerivation::derive`）、`dev_src04_041`（5 份，连接端补全）、`dev_src04_058`（2→0，`datatype def`）、`dev_src04_064`（8→0，`parallel state`）。
- **14 份转通稿自动 NL 语义核验**：`17 satisfied / 2 unknown / 2 conflict`。全部 6 份 `cross_decl_v1` 新增转通稿均为 **0 冲突**；2 条冲突出现在原 `binding_repair_v1` 已转通的 `dev_src04_041`（`kimi-k3.1-pro` 原始草稿 `9ba51fd7270f` 与 `eca970d303d9`），经 diff 核对，`normalize_explicit_bindings` 仅补全第 28–29 行 `end ::>`，而原草稿 `part p` 内早已将所需 `bind` 误写为 `allocation`（既有语义缺陷，非修复引入）。

### 2. 354 份历史通过对照稿（62 需求）零退化与自动 NL 语义审计

| 指标 | `cross_decl_v1` 实测结果 |
|---|---|
| 复验稿件 / 通过保持 / 源码改动 / 退化 | **354 / 354 / 0 / 0** |
| 总 Pilot 调用 / `fidelity_audit_error` | **354（严格 1 次/稿，0 探针） / 0** |
| 自动 NL 语义规格覆盖稿件 / 需求 | **103 / 354 稿（17 / 62 需求）** |
| 自动 NL 语义核验结果（216 次判定） | **163 `satisfied` / 50 `unknown` / 3 `conflict`（0 误报）** |

自动 NL 语义检查在 354 份历史编译通过稿中精准捕获 **3 例真实模型语义缺陷**（人工逐行核对 3/3 确认为真阳性，0 例误报）：

1. `dev_src04_041`（`bd8106c977cc`，`moonshot/kimi-k3.1-pro`，第 22 行）：`allocation allocate l.component to assembly.element;` → 触发 `rel:bind:p:l.component=assembly.element` 的 `allocation_replaces_binding`。
2. `dev_src04_043`（`b54c01b83a38`，`qwen4-max`，第 28 行）：`return result : Integer = counter.count + 1;` → 触发 `inv:Increment:incr` 的 `inline_replaces_invocation`。
3. `dev_src04_043`（`cddd6265125c`，`qwen4-max`，第 27 行）：`return result : Integer = counter.count + 1;` → 触发 `inv:Increment:incr` 的 `inline_replaces_invocation`。

### 3. P1-1 图驱动跨声明授权实测覆盖（174 份失败稿）

在 174 份失败稿中，49 份为语法阻塞（Path B），125 份进入语法无错的 Path C 语义作用域规划：

- **图驱动授权启用**：`115 / 125` 份 Path C 稿件进入 `authorization_mode = "graph_cross_decl"`（其余 `1` 份 `fallback_ambiguous_scope` 与 `9` 份 `fallback_unscoped` 与基线 C2 完全持平，零额外回退）。
- **新增图依赖编辑块**：**27 稿（16 条需求）** 获得基线词法 1-hop M4 未授权的 **82 个跨声明依赖块**（`expansion_reasons: "graph_dependency"`）。
- **新增定向导入槽位**：**13 稿（8 条需求）** 获得 **14 个定向 `<<<IMPORTS Pkg>>>` 槽位**（基线 C2 全关），仅允许向存在图导入假设的包插入 `import`，受保护字节继续全量校验。

---

## 三、阶段 4 逐字前缀分叉审计（v2）

完整结果见 [stage4_prefix_audit_v2.json](../results/phase3_thesis_agent/next_stage_m2/stage4_prefix_audit_v2.json)（`controlled_v2 / staged_unclustered` 全部 **183 条共享失败首稿轨迹、66 需求、4 模型**）。逐条将候选预设完整 R2 `messages` SHA-256 与基线 `controlled_v2_unclustered` 逐字比对，并对全部 R1 改动与首轮转通轨迹复验正常生成入口：

| 预设 | 轨迹数（需求） | R1 改动 | R1 转通（共享 / 正常生成） | R1 双入口差异 | 原终稿失败 → R1 转通 | 原多轮通过 → R1 提前通 | 作用域不足早停 | R2 逐字一致可复用 | 需真模型续跑（请求上限） |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `binding_repair_v1` | 183（66） | 11 | **3 / 3** | **0 / 11** | 1 | 2 | 1 | 172 | 7（≤21 次） |
| `cross_decl_v1` | 183（66） | 19 | **7 / 7** | **0 / 19** | **4** | **3** | 1 | 0（164 条逐字提示分叉 + 11 条 R1 状态分叉） | 175（≤525 次） |

---

## 四、P3 真模型配对消融就绪状态与复现命令

目前设计（图驱动跨声明授权 + 自动 NL 语义检查）、实际执行（共享首稿与正常生成 100% 统一）与实验测量（完整提示词逐字分叉审计 + 回滚/留存语义指标分离）三者已达成一致，**已具备开展 P3 真模型同预算配对消融（4 臂：`controlled_v2_unclustered` / `binding_repair_v1` / `cross_decl_v1` / `cross_decl_v1_semantic`）的工程与方法学前提**。本次遵循暂不消耗真模型 API 额度的要求，待您确认后再行启动 P3 实测。

全部离线复现命令（无需模型密钥；当前全仓已实测通过：`ruff check` 全通过、`verify_offline` **7/7 PASS**、全量 `pytest` **`190 passed, 4 skipped`**）：

```powershell
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "$PWD;$PWD/backend/src;$PWD/research"
$py = "backend/.venv/Scripts/python.exe"
& $py -B -m research.analysis.evaluate_cross_decl_v1 --output ../cross-decl-recheck-v2.json
& $py -B -m research.analysis.stage4_ablation replay-audit --arm staged_unclustered --presets binding_repair_v1 cross_decl_v1 --output ../stage4-prefix-recheck-v2.json
& $py -B -m pytest -p research.analysis.rq1_pytest_guard -p no:cacheprovider -q research/tests
& $py -B -m research.analysis.verify_offline
```
