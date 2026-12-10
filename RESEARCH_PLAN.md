# SysML Workbench 硕士论文科研复现与分阶段实施计划 (`RESEARCH_PLAN.md`)

> **文档定位**：本文件是 `research/thesis-agent` 科研分支的根目录总控纲领（对标南京大学软件工程硕士学位论文盲审标准）。所有阶段状态与设计口径均已同步至当前 **OMG SysML v2 Pilot `0.63.1` + 7 模型纯原生 65K 流式基线**，已彻底清除早期 `Pilot 0.62.0` / `3 模型 32K` / `6 模型混合口径` 的旧版残留。
>
> **最新权威实证与冻结规范文档**：
> - 7 模型纯原生 65K 审阅基准报告：[AUDIT_REPORT_7MODEL_PURE65K.md](research/docs/AUDIT_REPORT_7MODEL_PURE65K.md)
> - Phase 3 冻结设计规范（v4.1）：[PHASE3_DESIGN_SPEC.md](research/docs/PHASE3_DESIGN_SPEC.md)
> - 语义一致性文献综述：[SEMANTIC_CONSISTENCY_LITERATURE_REVIEW.md](research/docs/SEMANTIC_CONSISTENCY_LITERATURE_REVIEW.md)
> - Gemini 网页版（Neon）外部 `SysMEval` 操作手册：[GEMINI_NEON_SYSMEVAL_RUNBOOK.md](research/docs/GEMINI_NEON_SYSMEVAL_RUNBOOK.md)

---

## 一、 分支治理与数据隔离铁律

1. **分支与 Git 规范**：
   - `research/thesis-agent` 为科研开发主轨；远端 SSH 优先使用 `git@github-huai:huai-Guo/sysml-workspace.git`；**未经明确同意严禁自动 `merge`**。
2. **三切分防泄漏铁律**：
   - **开发诊断集**：`research/data/processed/split1_dev_diag.jsonl`（75 条独立需求，可开放分析与开发）；
   - **封存留出验证集**：`research/data/processed/split1_dev_val.jsonl`（19 条，全部算法、提示词与超参冻结后方可一次性验证）；
   - **封存外部盲测集**：`Split 2A`（`split2a_blind_sysmbench.jsonl`, 118 条）与 `Split 2B`（`split2b_blind_revise.jsonl`, 30 条，全部验证通过后一次性解锁盲测）；
   - 全量测试必须挂载 `-p research.analysis.rq1_pytest_guard`，硬拦截任何非授权访问封存分片与离线期外网请求。
3. **验证器与语法参考池**：
   - 固定本地 OMG SysML v2 Pilot **`0.63.1`（`2026-09.1`）**（`backend/tooling/sysml-validator`，支持 `--daemon` 常驻校验与报错态 `partial_model` 导出）；
   - `research/data/processed/pool0_syntax_cards.jsonl`（18 张抽象语法卡，与评测集物理零重叠）。

---

## 二、 阶段推进现状与门禁清单

### Stage 0 – Stage 1：验证器加固与双基准三切分构建 — `[x] 已完成`
- [x] `ValidatorMain.java` 常驻 `--daemon` 与报错态局部 AST 导出；
- [x] `Pool 0`（18 卡）、`split1_dev_diag`（75 条）、`split1_dev_val`（19 条，封存）、`Split 2A`（118 条，封存）与 `Split 2B`（30 条，封存）全部核验并落盘；
- [x] 确定性拓扑评测器（[topo_metrics.py](research/eval/topo_metrics.py)）与官方原文 `SysMEval` 封装（[sysm_eval.py](research/eval/sysm_eval.py)）完成字节一致校验。

### Stage 2 – Stage 3：7 模型纯原生 65K 基线采集与 RQ1 因果实证 — `[x] 已完成`
- [x] **7 个独立模型家族全量纯原生 65K 流式基线**（`2,100` 条轨迹、`3,124` 条轮次记录 / `2,599` 条独立调用、`100% max_tokens=65536, stream=true`、`0` API 错误、单返回标签固定；已用新版抽取器完整重跑 MiniMax 四基线）：
  - `moonshot/kimi-k3.1-pro`（`temp=1.0`，`vanilla_gcr 85.3%`）
  - `qwen4-max`（`temp=0.0`，`82.7%`）
  - `dashscope/deepseek-v4.1-flash`（`temp=0.0`，`72.0%`）
  - `hy4`（`temp=1.0`，`65.3%`）
  - `zhipu/glm-5.4`（`temp=0.0`，`57.3%`）
  - `MiniMax-M3.1-Flash`（`temp=0.0`，`36.0%`）
  - `doubao-seed-2.1-pro`（`temp=0.0`，`32.0%`）
- [x] 全量本地 Pilot `0.63.1` 因果分流与多轮退化回放（[CAUSAL_TRIAGE_REPORT.md](research/results/rq1_open_coding/CAUSAL_TRIAGE_REPORT.md)、[GCR_SOURCE_AUDIT.json](research/results/rq1_open_coding/GCR_SOURCE_AUDIT.json)），所有旧 3/6 模型 32K 产物已彻底删除。
- [x] 输出零历史残留的新版审阅报告 [AUDIT_REPORT_7MODEL_PURE65K.md](research/docs/AUDIT_REPORT_7MODEL_PURE65K.md)（外审复核修正版 v2）与 [PHASE3_DESIGN_SPEC.md](research/docs/PHASE3_DESIGN_SPEC.md)（v4.1）。

### Stage 4：`ThesisAgent` 研发与开发集主实验 / 消融 — `[~] 外审前置修复已闭环，待拍板是否升级局部补丁后启动实测`
- [x] 实现严格 $\le 4$ 次调用、题目实例无关的 [research/thesis_agent/](research/thesis_agent/agent.py)：动态 `Pool 0` 检索（`D1`）、编译门控标准库预修、三路分流（`Path A` 截断紧凑恢复 `D2` / `Path B` 语法破障 / `Path C` 一跳依赖扩展与范围外逐字节守卫）、`last_rejection` 拒绝反馈、四层序贯接受、可选 `Path D` 静态审阅（`D4`）、候选源码/诊断逐轮落盘与 `RUN_MANIFEST.json` 冻结证明。
- [x] 修复正式入口全部阻断点（中性 `pilot_runtime.py` 脱离离线 socket 守卫、评测侧构建参考语义图、`<split>/<ablation>/<model>` 目录隔离、每模型默认温度对齐、续跑 `model`/`config` 校验），并通过真实 `split1_dev_diag` 样本端到端测试。
- [x] 实现并修复第 8 家族外部语义裁判流水线 [gemini_web_sysmeval.py](research/eval/gemini_web_sysmeval.py)（盲化 `pack`、CDP 分批暂停 `run-cdp`、剪贴板兜底 `run-clipboard`、按 `(model, method, sample_id)` 跨裁判对齐、分离 `missing_judge_n` 与 `invalid_zero_n` + Test-Retest `ICC(A,1)` + `MANIFEST.sha256`）。
- [ ] 审阅 [Phase 3 设计规范第四部分](research/docs/PHASE3_DESIGN_SPEC.md) 的 RQ1 证据链和 v2 模块设计。通过后实现、离线验收并做开发集小样本试跑，再冻结主实验与共享首稿的机制对照。
- [ ] **主线二开发集内部语义诊断备注（`split1_dev_diag` 22 题盲审校准）**：采用与 Kimi/Qwen 预筛逐字一致的 `SYSTEM_PROMPT`（`single_cases/CASE_001..022.md`），由异源裁判 `chatgpt/6.2sol` 与 `gemini/neon` 网页端逐题独立执行，仅用于开发集内部语义问题核实与 M6 规则设计（不作为正式发表测试指标）。日志结构与 Kimi/Qwen 保持一致（记录 `prescreen_model`、`prompt_version`、`case_id`、`parsed` 等标准字段，不另加 `channel` 字段）；名义归类到非零采样内部校准口径，若与 API 预筛结果差异过大再单独标注网页端采样差异。
- [ ] 在 `split1_dev_diag` 启动 7 模型 `ThesisAgent` 主对比与预注册 4 模型消融（`kimi`、`qwen4-max`、`deepseek`、`glm-5.4`），并完成代码/提示词/超参冻结（**Gate 4**）。

### Stage 5：冻结留出验证与盲测解锁 — `[ ] 严格封存待 Gate 4`
- [ ] 全部冻结后，在 `split1_dev_val`（19 条）一次性验证；
- [ ] 解封 `Split 2A`（118 条）与 `Split 2B`（30 条）一次性盲测，执行统一公开三套评价标准：
  1. **轨道一（编译与收敛）**：`CSR@1` / `CSR@4`、逐轮错误收敛、配对精确 **McNemar + Holm-Bonferroni**、配对 **Wilcoxon + 配对差 / 秩二列相关**（`Regress%` / `Del2Pass%` 仅作诊断指标）；
  2. **轨道二（公开语义评价，冻结后介入、绝不回流 Agent）**：
     - **`SysMEval-P / R / F1`**（[arXiv:2508.03215](https://arxiv.org/abs/2508.03215)，官方原文模板、双分母披露，由第 8 独立家族 Gemini 网页版 Neon + Test-Retest 执行，辅以非混元样本 `hy4-flash` 32K 交叉复核）；
     - **实体与关系 `P / R / F1`**（Chen et al., *MODELS 2023*，见 [topo_metrics.py](research/eval/topo_metrics.py#L117)）；
     - **基于 SEQUAL 的双人人工盲审**（直接对照书面需求与生成模型，独立双评后报告 Cohen's $\kappa$）。
  3. **系统扩展**：`Split 2B` 上的 `SimpleHierarchicalLayout` 布局稳定率。
