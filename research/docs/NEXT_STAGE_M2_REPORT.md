# SysML ThesisAgent 阶段 2 跨声明修复与阶段 4 消融框架报告

2026-12-17 · 候选预设 `cross_decl_v1` / `cross_decl_v1_semantic` · Pilot 0.63.1 · C2 默认配置完全冻结。

**核心结果：在零新增模型调用的离线全量对照中，`cross_decl_v1` 在 174 份原失败终稿上达到 14 份转通过、覆盖 8 条不同需求（已达到 8 条不同需求的多样性筛选目标），较 `binding_repair_v1`（8 份 / 3 需求）净增 +6 份、+5 条全新需求，原有 8 份 100% 保留；全部 37 份改动稿均严格降错（0 增错），354 份历史通过对照稿 354/354 保持通过（0 改动、0 退化）。** 同时，阶段 4 四臂消融框架、需求聚类 95% 置信区间统计、四层随机盲审包导出器及 183 条共享首稿严格前缀分叉审计均已就绪，可直接承接真模型同预算配对消融。

## 一、阶段 2 实现与架构隔离

所有新能力以 opt-in 候选预设接入，原有 `controlled_v2` / `controlled_v2_unclustered` / `binding_repair_v1` 的序列化配置（`ThesisAgentConfig.to_dict()`）与运行时行为零改动：

1. **三段式回滚门控确定性前端**（[cross_decl_repair.py](../thesis_agent/cross_decl_repair.py)）：在原有预修探针预算内依次执行：（a）高置信唯一锚点语法解阻；（b）同胞包批量单符号导入 / 固定 Pilot 0.63.1 `sysml.library` 唯一导入 / 断导入重映射 / `:: → .` 链式修正（严格零新增错误多重集回滚）；（c）复接 `binding_repair_v1`。已通过稿严格零探针、零修改。
2. **多解情形下的最小跨声明提示上下文**：在 Path B / Path C 为模型提供结构化根因分组、依赖相关定义/使用点摘录、字节锁定保护块清单及待满足条件，严格沿用原 `max_llm_calls = 4` 请求预算。
3. **显式决策分类与可选高置信语义回滚**：在每轮 `round_audits[].cross_decl_decision` 中明确区分 `accepted`、`scope_insufficient`（权限不足）、`protected_block_violated`（修改保护块）、`content_or_member_loss`、`target_not_repaired`（修复失败）与 `semantic_evidence_loss`。`cross_decl_v1` 仅作只读语义观察；`cross_decl_v1_semantic` 仅在完整有效转换上出现确认需求损失、`both_valid` 约束见证丢失或 `newly_conflicted` 语义冲突时触发回滚。
4. **大文件性能修复**：在 [ast_blocks.py](../../backend/src/sysml_workspace/parser/ast_blocks.py)（`locate_diagnostic_scopes`）与 [stage1_diagnostics.py](../thesis_agent/stage1_diagnostics.py)（`_locate_enclosing_declaration`）中将源码块与包语句扫描从逐条诊断循环提到外层预计算一次，消除 115 KB 大文件（`dev_src04_086`）上的 $O(N \cdot L)$ 退化（零语义变化）。

## 二、阶段 2 全量 528 稿离线 Pilot 0.63.1 实测

完整数据见 [cross_decl_v1_eval.json](../results/phase3_thesis_agent/next_stage_m2/cross_decl_v1_eval.json)（[evaluate_cross_decl_v1.py](../analysis/evaluate_cross_decl_v1.py)），所有改动稿均另行经 `compile_pinned` 独立复编译核验。

### 1. 174 份失败终稿（46 需求）三臂对照

| 指标 | `C2`（Pilot 复编译） | `binding_repair_v1` | `cross_decl_v1`（零 LLM） |
|---|---:|---:|---:|
| 转通过稿件 / 覆盖需求 | 0 / 0 | 8 / 3 | **14 / 8** |
| 原 `binding_repair_v1` 8 份保留 | — | 8 / 8 | **8 / 8（0 丢失）** |
| 相对 `binding_repair_v1` 净增 | — | — | **+6 稿 / +5 新需求** |
| 报错总数（降幅） | 2762（—） | 2675（-3.15%） | **2528（-8.47%）** |
| 分层：`0` / `1` / `2–5` / `≥6` 错 | 0 / 32 / 70 / 72 | 8 / 27 / 68 / 71 | **14 / 29 / 65 / 66** |
| 发生改动稿 / 严格降错稿 / 增错稿 | 0 / 0 / 0 | 17 / 17 / 0 | **37 / 37 / 0** |
| 总 Pilot 调用（174 稿） | 174 | 193 | 249（均增 +0.43 次/稿） |
| `fidelity_audit_error` | 0 | 0 | **0** |

- **8 条转通过需求清单**：`dev_src04_005`（8→0，同胞包批量导入）、`dev_src04_006`（2→0，`assoc def`）、`dev_src04_011`（2→0，连接端补全）、`dev_src04_036`（3→0，`RequirementDerivation::derivation`）、`dev_src04_037`（3 份：2 份连接端补全 + 1 份 `RequirementDerivation::derive`）、`dev_src04_041`（5 份，连接端补全）、`dev_src04_058`（2→0，`datatype def`）、`dev_src04_064`（8→0，`parallel state`）。
- **收益并未局限于 1 错简单稿**：`≥6` 错重度失败层由 `72 → 66`（其中 `dev_src04_005` 与 `dev_src04_064` 两份 8 错稿直接转通）。
- **剩余主要类别（160 份失败稿）**：引用解析 60 稿（618 错）、语法 43 稿（156 错）、连接参与特征 40 稿（167 错）、流端点子集 24 稿（150 错）、固定值覆盖 21 稿（845 错）。

### 2. 354 份历史通过对照稿（62 需求）零退化核验

| 指标 | `cross_decl_v1` |
|---|---:|
| 复验稿件 / 通过保持 | **354 / 354** |
| 源码被改动数 / 通过变失败退化数 | **0 / 0** |
| 总 Pilot 调用 | **354（严格 1 次/稿，0 探针）** |
| `fidelity_audit_error` | **0** |

## 三、阶段 4 四臂消融框架与严格前缀分叉审计

[stage4_ablation.py](../analysis/stage4_ablation.py) 实现了四个标准消融臂（`controlled_v2_unclustered`、`binding_repair_v1`、`cross_decl_v1`、`cross_decl_v1_semantic`）的严格前缀分叉审计、全样本按需求聚类 95% Bootstrap 置信区间统计、分模型拆分以及四层随机盲审包导出（`newly_passed` / `passed_to_failed` / `semantic_alert` / `no_alert`，密钥独立封存）。

在 `controlled_v2 / staged_unclustered` 全部 **183 条共享失败首稿轨迹（66 需求、4 模型）** 上执行严格前缀分叉审计（[stage4_prefix_audit.json](../results/phase3_thesis_agent/next_stage_m2/stage4_prefix_audit.json)，出现状态或提示分叉即停止复用历史回答）：

| 预设 | 轨迹数（需求） | R1 源码改动 | R1 即转通过（0 新增 LLM） | 原终稿失败 → R1 转通 | 原多轮通过 → R1 提前通 | 作用域不足早停 | R2 提示可复用 | 需真模型续跑轨迹（剩余请求上限） |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `binding_repair_v1` | 183（66） | 11 | 3 | 1 | 2 | 1 | 172 | 7（≤21 次） |
| `cross_decl_v1` | 183（66） | 19 | **7** | **4** | **3** | 1 | 0（新提示全分叉） | 175（≤525 次） |

- 仅凭共享 R1 确定性前端（未发任何新模型请求），`cross_decl_v1` 已将 **4 条原 C2 耗尽预算仍失败的轨迹直接拉通**，并让 **3 条原需多轮修复的轨迹在 R1 提前通过**。
- 下一步若接入模型 API，只需对 175 条分叉轨迹（上限 525 次请求，按各自模型原共享首稿与 ≤4 次总请求上限配对）完成真模型消融，再用 `stage4_ablation.py compare-runs` 产出最终全样本通过率差、按需求聚类 95% CI 及四层盲审包。

## 四、复现命令

以下命令均无需模型密钥，当前全仓库测试（`185 passed, 4 skipped`）、`ruff check` 与 `verify_offline`（7/7 PASS）均已实测通过：

```powershell
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "$PWD;$PWD/backend/src;$PWD/research"
$py = "backend/.venv/Scripts/python.exe"
& $py -B -m research.analysis.evaluate_cross_decl_v1 --output ../cross-decl-recheck.json
& $py -B -m research.analysis.stage4_ablation replay-audit --arm staged_unclustered --presets binding_repair_v1 cross_decl_v1 --output ../stage4-prefix-recheck.json
& $py -B -m pytest -p research.analysis.rq1_pytest_guard -p no:cacheprovider -q research/tests
& $py -B -m research.analysis.verify_offline
```
