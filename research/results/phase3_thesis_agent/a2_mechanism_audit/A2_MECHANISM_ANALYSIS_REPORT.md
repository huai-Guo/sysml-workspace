# A2 机制离线核验报告：H1 反馈呈现与 M5 静态进展判据对照

**日期**：2026-12-16 ｜ **证据基准**：`70a3f0b`（并对照当前加固版 `scope_guard.py`） ｜ **模式**：100% 离线复算（零 API 调用）

> 对应 `RESEARCH_PLAN.md` **A2**：分开验证（1）H1 诊断呈现（123 对语法阻塞起点的全预算追踪）与（2）M5 静态进展判据（固定提取、授权、计数保护与编译通过分支，仅切换 `S0` 总错减少 vs `S1` 严格目标消解+无改动域新增+无成员缺失），并单列“编译直接通过但触发成员/类型告警”的候选。

## 1. H1 反馈呈现机制：123 对语法阻塞起点的全预算追踪

在 123 对语法阻塞起点中，**94 对**实际改变了提示词诊断（`suppressed_downstream_errors > 0`），另有 **29 对**仅 `diagnostic_mode` 记录字段不同（提示词诊断文本相同，保留在原总体中作为随机波动基线）。

### 1.1 关键分歧解释：诊断实际变化的 94 对中，为何第 2 轮平铺独过 18 对而分阶段仅独过 2 对？

- **平铺独过 18 对的核心机制（`13/18 = 72.2%` 为延迟进入 `static` 态）**：
  - 当 `suppressed_downstream_errors` 为中小规模（1–30 条可操作静态错误）时，`staged_unclustered` 隐藏了这些静态错误，使模型在第 2 轮仅修复语法阻塞（成功清语法 `syn=0`，进入 `static` 态），却错失与语法一并修复静态错误的机会；其中 **9 对**在后续多花 1–2 轮后仍通过，但 **4 对**因消耗额外轮次最终撞上 `budget_exhausted`（`dev_src04_041` DeepSeek、`dev_src04_011` Kimi、`dev_src04_042` Qwen）或 `ambiguous_authorization_scope_retained`（`dev_src04_024` Qwen）而终态失败！
  - 其余 **5/18 对**在 `staged` 第 2 轮仍处于 `blocked` 态（其中 2 对后续轮挽回，3 对终态失败）。
- **分阶段独过 2 对的反向收益场景**：
  - `dev_src04_086` GLM（`r1=611` 错，仅 `6` 语法错，**抑制 `605` 条下游级联错**）：屏蔽 605 条级联噪声后，`staged` 在第 2 轮一次直通，而 `raw_flat` 第 2 轮报错膨胀至 `782`；
  - `dev_src04_047` Kimi（`r1=8` 错、`4` 语法、`4` 抑制）：`staged` 第 2 轮直接通过，而 `raw_flat` 终态仍预算耗尽失败。
- **方法启示**：抑制下游诊断存在双向权衡——对超大级联噪声（百错级）显著降噪，但对中小规模可并修静态错误（1–30 条）会牺牲单轮联合修复效率并消耗有限的 4 次请求预算。**注意**：本结论为开发集事后机制解释，严格按计划不以开发集事后阈值切换策略，后续需以交错同提示重复实验验证。

## 2. M5 静态进展判据受控对照（四格表，固定其余门禁）

在归档的全部 Path C（前态 `syntax_errors == 0`）候选中，固定提取、授权范围、计数保护与 `compiled_valid` 分支，对抵达静态进展判据的 **308 行（去重 222 对唯一 `(before, candidate)`）** 对比：
- **`S0`（静态总错数减少）**：`candidate_syntax_errors == 0 and candidate_error_count < before_error_count`
- **`S1`（加固版目标进展+无局部新增+成员检查）**：`S0` 且 `resolved > 0 and new_in_edits == 0 and member_loss_in_edits == 0`

| 判据组合 | 全量行数 (`N=308`) | 去重唯一对 (`N=222`) | 占比（去重） | 说明 |
|---|---:|---:|---:|---|
| **双方接受** (`S0=1, S1=1`) | 23 | 18 | 8.1% | 其中 17 行由加固版 `target_progress` 从旧 `70a3f0b` 误拒（`targets=0`）中恢复 |
| **双方拒绝** (`S0=0, S1=0`) | 224 | 154 | 69.4% | 静态总错数未下降或引入语法错 |
| **仅 S0 接受 / S1 拒绝** (`S0=1, S1=0`) | 61 | 50 | 22.5% | 唯一分歧集，见下方逐项分诊 |
| **仅 S1 接受 / S0 拒绝** (`S0=0, S1=1`) | 0 | 0 | 0.0% | `S1` 严格强于 `S0` |

### 2.1 50 对唯一分歧 (`S0=1, S1=0`) 独立分诊

| 分诊类别 | 唯一对数 (/50) | 占比 | 判定解释 |
|---|---:|---:|---|
| `tradeoff_progress_with_local_new_error` | 28 | 56.0% | 详见 `acceptance_disagreements.csv` 逐条见证 |
| `true_catch_member_loss_guard` | 22 | 44.0% | 详见 `acceptance_disagreements.csv` 逐条见证 |

- **关键权衡**：在 50 对分歧中，**22 对（44.0%）** 触发了 `member_loss_in_edits`（靠删减命名成员换取静态错下降，属于**有效拦截 / 真拦**）；而 **28 对（56.0%）** 已真实消解目标错、总错严格下降且**零成员缺失**，仅因改动块内出现新的替换性静态错（`new_in_edits > 0`）被 `S1` 拒绝（属于**保守权衡 / 潜在误拒**，静态单轮回放仅能证明决定变化，端到端终态收益须在同前态同预算分叉运行中验证）。

## 3. 单列：`compiled_valid` 直通但触发成员/类型告警的候选

在全部 **263 行（去重 175 对）** 从静态态直接转为 `compiled_valid` 的候选中，加固版 `_compute_member_loss_in_edits` 旁路共检出 **41 对唯一候选**带告警：
- **含命名成员缺失 (`member_loss_in_edits_advisory`)**：**34 对**（如 `dev_src04_001` 剥离热力学属性、`dev_src04_027` 剥离 `maxMass`、`dev_src05_087` 剥离 `competencyType` 与 `operatingMonth/periodStart/End`、`dev_src05_089` 剥离 `parsedFlow/thoughtFlow/agreementFlow/lawFlow`、`dev_src05_090` 剥离 `enterpriseName`）——已全部登记在 [`compiled_valid_member_advisories.csv`](compiled_valid_member_advisories.csv) 供 B2 核验。
- **仅声明类别变化 (`kind_change_advisory`)**：**7 对**（如 `item def -> attribute def`、`attribute -> item`、`attribute -> ref` 等合法纠错或待核重构）。

## 4. 交付产物

- `feedback_transitions.csv`：H1 全部 123 对语法阻塞起点逐轮追踪与分歧归因。
- `acceptance_disagreements.csv`：M5 静态进展判据 50 对唯一分歧（覆盖 61 行）与逐条分诊。
- `compiled_valid_member_advisories.csv`：41 对直接编译通过但触发成员/类型告警的候选清单。
- `a2_summary.json`：机器可读统计汇总。
