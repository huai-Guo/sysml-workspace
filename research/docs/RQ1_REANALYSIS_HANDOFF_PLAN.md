# RQ1 清洁重分析执行指南（面向固定三快照模型的交接方案）

- 适用对象：ChatGPT / 自主编程 Agent
- 目的：在**彻底删除旧版混合快照（`deepseek-v4-flash`）及其早期 RQ1 产物**之后，完全基于当前干净、固定单快照的三模型基线数据，从零开展一次**真正前瞻性逐批封存、可确定性复验、证据边界严谨**的 RQ1 实证分析与局部编译反事实验证，并将最终结果回填至 [PHASE3_DESIGN_SPEC.md](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/docs/PHASE3_DESIGN_SPEC.md)。

---

## 一、工作区、环境与唯一合法输入清单

- **仓库根目录**：`C:\Users\gjy\Documents\ChatGPT\sysml\sysml-workspace`
- **当前分支**：`research/thesis-agent`
- **Python 解释器**：`.\backend\.venv\Scripts\python.exe`（运行测试或涉及后端模块时设置 `$env:PYTHONPATH = 'backend/src'`）
- **本地编译器**：OMG SysML v2 Pilot `0.63.1`（`2026-09.1`），工具路径 `backend/tooling/sysml-validator`

### 仅允许读取的输入数据

1. 需求与参考模型：
   - `research/data/processed/split1_dev_diag.jsonl`（共 75 条需求及对应验证通过的参考模型）
   - `research/data/processed/pool0_syntax_cards.jsonl`（18 张抽象语法卡片）
2. Phase 2A 固定单快照基线运行结果（全部已完成、`0` API 报错）：
   - `research/results/phase2_split1_diag/dashscope__deepseek-v4.1-flash/{zero_shot,few_shot,cot,vanilla_gcr}.jsonl`（返回快照严格为 `deepseek-v4.1-flash-1017`）
   - `research/results/phase2_split1_diag/qwen4-max/{zero_shot,few_shot,cot,vanilla_gcr}.jsonl`（返回快照严格为 `qwen4-max`）
   - `research/results/phase2_split1_diag/zhipu__glm-5.4/{zero_shot,few_shot,cot,vanilla_gcr}.jsonl`（返回快照严格为 `glm-5.4`）
   - 汇总文件：`research/results/phase2_split1_diag/{SUMMARY.json,SUMMARY.md,ERROR_ANALYSIS.json,ERROR_ANALYSIS.md}`

> **清理确认**：旧混合池目录 `deepseek-v4-flash/`、`research/data/interim/rq1_coding_batches/`、旧 `research/results/rq1_open_coding/` 以及 4 个旧硬编码案例脚本均已永久删除，**禁止任何基于旧混合池或旧 `ann_001..120` 编号的假设或复用**。

---

## 二、五条不可逾越的红线

1. **零外部 LLM API 调用**：全过程仅允许纯本地 Python 脚本 + 本地 OMG Pilot `0.63.1` 编译器。不得联网调用任何外部大模型接口。
2. **严禁读取盲测与留出验证集**：严禁读取、扫描、打开或引入 `split2a_blind_sysmbench.jsonl`、`split2b_blind_revise.jsonl` 与 `split1_dev_val.jsonl`。所有测试运行必须挂载防泄漏守卫 `-p research.analysis.rq1_pytest_guard`。
3. **严禁代填人类盲标**：可以导出匿名盲标包，但**绝不允许用任何 LLM 或 Agent 代填 `CODER2_FILLED.csv` 或输出伪造的经验 $\kappa$**。
4. **严禁 `git merge` 或 `git push`**：只允许在 `research/thesis-agent` 分支执行 `git add` 与本地 `git commit`。
5. **严守论文科研措辞边界**：全过程与最终报告中**禁止**使用“分类准确率 XX/XX”“因果归因验证率”“已证明全部失效机理”“根因已穷尽”“保证语义保持”“达到理论饱和”“人类双盲 $\kappa$”等越界表述。

---

## 三、可直接复用的现有脚本骨架（勿重复造轮子）

`research/analysis/` 下已保留并对齐至 3 个固定单快照模型的通用基础设施如下：

| 文件 | 作用与注意事项 |
| :--- | :--- |
| `research/analysis/rq1_common.py` | 已切换为 `MODELS = ("dashscope__deepseek-v4.1-flash", "qwen4-max", "zhipu__glm-5.4")`；提供确定性 I/O、哈希与 `load_inputs()`（强制校验 75 条需求 × 12 文件 = 900 条配置-样本轨迹）。 |
| `research/analysis/rq1_pytest_guard.py` | 测试期审计钩子：硬拦截任何读写 Split 2 路径和外部非 localhost Socket 请求。 |
| `research/analysis/audit_library_symbol_map.py` | 校验 `ScalarValues`/`ISQ`/`SI`/`Time`/`NumericalFunctions`/`TradeStudies` 常见符号在本地 Pilot `0.63.1` 是否真实存在。 |
| `research/analysis/causal_triage.py` | 确定性执行 Tier-0（空输出/预算截断/括号严重失衡）、Tier-1（语法阻塞判定）、Tier-2（仅基于实测可用符号表执行定向补库反事实探针，对歧义 `min` 弃权）以及报错聚簇代理统计。 |
| `research/analysis/sample_open_coding_pool.py` | 按 `(model, baseline, subset, difficulty)` 分层、`seed=42` 抽取：显性单轮失败 120 条（拆成 `Batch 1: 60` / `Batch 2: 30` / `Batch 3: 30`）、低拓扑有效样本 30 条，以及全量 `vanilla_gcr` 退化筛查轨迹。 |
| `research/analysis/audit_gcr_degradation.py` | 在本地作用域回放全量 `vanilla_gcr` 跨块回归与删减通过筛查样本，输出块级报错前后对比与词法消失声明列表。 |
| `research/analysis/compute_kappa.py` | 真实人类评阅者返还 `CODER2_FILLED.csv` 后的 $\kappa$ / Bootstrap CI / 多标签 Jaccard 计算器（本轮仅保留工具，不用于生成真实 $\kappa$）。 |
| `research/analysis/export_rq1_reports_and_blind_packet.py` | 汇总报告、覆盖曲线与匿名盲标包导出骨架（**注意检查并修复原第 413 行硬编码的 `38`/`33` 字符串**，改为从 `GCR_SOURCE_AUDIT.json` 动态统计实际筛查数与复现数！）。 |

---

## 四、已定稿的分类体系与边界判定标准（必须严格遵照）

在后续开放编码与报告生成中，分类架构统一采用**三组观察视角 + 独立审核状态表**（不宣称三组之间严格正交互斥或统计独立）：

### 4.1 三组观察视角

1. **第一组：输出与编译失效（Output and Compilation Failures, `C1`–`C4`）**
   - `C1.1` **输出截断或空输出**（Output Truncation or Empty Extraction）
   - `C1.2` **具体语法与关键字错误**（Concrete Syntax and Keyword Drift）
   - `C2.1` **缺失标准库导入**（Missing Valid Standard-Library Import）
   - `C2.2` **作用域与访问路径错误**（Scope, Visibility, and Feature-Path Violation）
   - `C2.3` **符号名称或库版本不匹配**（Symbol Name or Library Dialect Mismatch —— 不得命名为“标准库符号幻觉”）
   - `C3.1` **元类或定义/使用错配**（Metaclass or Definition/Usage Mismatch）
   - `C3.2` **固定绑定值与可覆盖默认值冲突**（Fixed Binding Value vs. Overridable Default Conflict）
   - `C3.3` **特化、重定义或成员约束冲突**（Specialization, Redefinition, or Member Invariant Violation）
   - `C3.4` **个体定义基数约束**（Individual-Definition Cardinality —— **独立保留，不得合并进 `C3.1`**）
   - `C4.1` **连接或接口端点元数与共轭错误**（Connector/Interface Ends and Arity）
   - `C4.2` **流端点特征路径未具体化**（Flow Endpoint Feature Path）
   - `C4.3` **行为、分析与需求契约违规**（Behavioral, Case, and Requirement Contract）
   *(注：若在新三固定快照样本中确实发现超出上述 12 类且边界清晰的典型机制，允许按前瞻批次新增并详细定义写入编码本；但不得合并既有 `C3.4`。)*

2. **第二组：编译有效模型中的需求内容遗漏（Requirement Omissions, `S1`）**
   - `S1.1` **接口或数据流遗漏**
   - `S1.3` **约束、目标或追溯遗漏**（保留宽定义：含约束、目标、时序耦合或追溯关系缺失，不仅限于“退化为注释”）
   - `S1.4` **结构主体或共享引用缺失**
   - *(关于 `S1.2` 行为顺序或状态迁移遗漏：若在新 30 条低分有效样本中**观察到真实案例**，则纳入本批实证表并给出锚点证据；若仍为 **0 例**，则**不放入本批实证分类树**，仅在预设编码说明中标注“本批未观察到”，不得宣称理论完备。)*

3. **第三组：多轮修复过程异常信号（Repair-process Anomalies，单独呈现）**
   - `RPA-Del` *(兼容内部编码 `S2`)*：**删减通过筛查信号**（第 1 轮无效、末轮有效且末轮实体数严格减少；仅作筛查信号，需排除 partial AST 差异与合法重构）
   - `RPA-Reg` *(兼容内部编码 `S3`)*：**跨块诊断回归信号**（原本 0 报错非包代码块重写后出现 >0 报错；需排除前端解析恢复新暴露错误）

4. **独立审核状态表（不混入错误分类树）**
   - `S0.1`：**书面需求已有源码覆盖**（低拓扑样本核对确认有可审计源码锚点支撑书面义务；不直接称“假阴性”或统一解释为“重命名”）
   - `S1.5`：**待裁定筛查状态**（核对完 30 条后应清零为 0）

### 4.2 易混淆边界与首要编码优先级规则

- **首要编码优先级声明**：采用 `C1 > C2 > C3 > C4`（`C1.1 > C1.2 > C2.1 > C2.2 > C2.3 > C3.1 > C3.2 > C3.3 > C3.4 > C4.1 > C4.2 > C4.3`），并明确写清这是**本研究采用的阻塞层级优先归因原则**，并非宣称 OMG Pilot 严格按四阶段离散运行。
- **四组必守边界**：
  1. `C2.1 vs C2.3`：pinned `0.63.1` 真实存在仅缺导入 $\rightarrow$ `C2.1`；符号名在目标库版本下不存在或跨方言错用 $\rightarrow$ `C2.3`。
  2. `C3.1 vs C4.3`：类型位置用了不匹配元类/Usage $\rightarrow$ `C3.1`；行为/分析/验证语义语句的操作数或对象角色不满足契约 $\rightarrow$ `C4.3`。
  3. `C2.2 vs C4.2`：一般命名空间/包可见性/嵌套路径错误 $\rightarrow$ `C2.2`；专属于 `flow` 未精确指明传递特征点路径的契约违规 $\rightarrow$ `C4.2`。
  4. `C1.2 vs 后续类别`：先修复局部语法阻塞后**依然独立存在**的下游名称/类型/契约错误，才赋后续类别标签；绝不能把因同一缺陷触发的多种衍生报错重复记作独立根因。

---

## 五、七步标准执行流程（含真正的前瞻性逐批封存）

### Step 1：标准库符号核验
```powershell
.\backend\.venv\Scripts\python.exe research/analysis/audit_library_symbol_map.py
```
产出 `research/results/rq1_open_coding/LIBRARY_SYMBOL_MAP_AUDIT.json`。核验哪些符号在 `0.63.1` 真实存在、哪些缺失（如 `SI::ms`、`SI::deg`、`NumericalFunctions::prod`、`NumericalFunctions::sqrt`）以及歧义符号弃权清单。

### Step 2：因果分流与定向补库反事实探针
```powershell
.\backend\.venv\Scripts\python.exe research/analysis/causal_triage.py
```
产出 `CAUSAL_TRIAGE_REPORT.{json,md}` 与 `research/data/interim/rq1_coding_batches/triage_details.json`。报告须严格分开**单轮独立基线池（675 轨迹）**与**全失败轮次（含依赖轮次）**，并将 `syntax_blocked` 与定向补库探针命中/直接通过数**并列报告**，不把 `instant_fixes / probed` 夸大成因果验证率。

### Step 3：分层抽样与批次隔离准备
```powershell
.\backend\.venv\Scripts\python.exe research/analysis/sample_open_coding_pool.py
```
产出 `SAMPLING_MANIFEST.json` 及 `research/data/interim/rq1_coding_batches/{batch_1.jsonl,batch_2.jsonl,batch_3.jsonl,silent_omission_batch.jsonl,gcr_degradation_batch.jsonl,all_samples.jsonl}`。确认：
- `explicit_failure` 严格只取 `zero_shot / few_shot / cot`（120 条，按 60 / 30 / 30 分批）；
- `silent_omission` 为 30 条低拓扑有效样本（`Entity-R < 0.60` 或 `Rel-F1 < 0.40`）；
- `gcr_degradation` 覆盖新池全量 225 条 `vanilla_gcr` 中命中回归或删减通过筛查的轨迹。

### Step 4：真正的前瞻性逐批开放编码与本地编译反事实验证（核心重点）

**严格按“先编码封存前一批、再打开下一批”的时序执行，避免事后回溯导出**：

1. **阶段 A（仅读取 `batch_1.jsonl` 的 60 条，禁止提前读取 Batch 2/3）**：
   - 逐条阅读源码、原始诊断与 Step 2 探针结果；
   - 对非空、未截断源码编写局部定向编译干预（记录每一步正则/确定性变换、替换次数、前后源码 SHA256 与完整 Pilot `0.63.1` 前后诊断，包括失败的中间尝试）；对空输出与非空截断输出**严禁补造续写**；若有截断前缀可编译通过，必须单独标记并从完整修复数中剥离；
   - 人工审阅并确定每条的 `primary_root_cause` 与 `all_root_causes`（不得将中间试错引入的新错误计入原始根因），全部标记 `root_set_exhaustively_verified=false`、`repair_minimality_proven=false`；
   - **在读取 `batch_2.jsonl` 之前，冻结并导出 `CODEBOOK_v1.json`**，记录其文件内容 SHA256 与封存时间戳。
2. **阶段 B（读取 `batch_2.jsonl` 30 条，禁止提前读取 Batch 3）**：
   - 执行同样的源码审阅、局部干预回放与人工审阅编码；
   - **在读取 `batch_3.jsonl` 之前，冻结并导出 `CODEBOOK_v2.json`**（记录较 `v1` 的新增/修订类别与 SHA256）。
3. **阶段 C（读取 `batch_3.jsonl` 30 条）**：
   - 完成最后 30 条干预回放与编码，导出最终 `CODEBOOK_FINAL.{json,md}` 与 `CODER1_REPAIR_EVIDENCE.json`（完整保存 120 条样本的全部干预步骤、SHA256 与 Pilot 诊断）。

### Step 5：30 条低拓扑有效样本逐项需求裁定
编写新的本地分析脚本，逐条核对 `silent_omission_batch.jsonl` 中的 30 条样本：
- 列出每条样本对应 `split1_dev_diag.jsonl` 中书面需求的要点条目；
- 给出实际 SysML 源码锚点及精确行号（或显式 `absent_code_patterns` 检查）；
- 使用本地 Pilot `0.63.1` 复验源码保持编译通过；
- 区分 `S0.1`（书面需求已有源码覆盖，说明低拓扑分数非遗漏证据）与真实缺失 `S1.1`/`S1.2`（如有）/`S1.3`/`S1.4`，清零 `S1.5`，导出 `SILENT_SEMANTIC_ADJUDICATIONS.json`。

### Step 6：全量 `vanilla_gcr` 退化审计
运行并按需扩展 `research/analysis/audit_gcr_degradation.py`：
- 输出 `research/results/rq1_open_coding/GCR_SOURCE_AUDIT.json`，记录全部筛查出跨块回归与删减通过轨迹的相邻轮次块报错回放结果与词法消失条目，诚实保留“筛查信号 vs 真实语义损害”边界说明。

### Step 7：汇总报告导出、匿名盲标包、回填规范与确定性测试
1. **修复并运行导出脚本**：先修正 `export_rq1_reports_and_blind_packet.py` 中遗留的硬编码 GCR 分母文本（改为动态读取 `GCR_SOURCE_AUDIT.json`），随后运行导出：
   - `CODER1_ANNOTATIONS.jsonl`（209 条左右去重后独立 `(sample_id, model, baseline)` 轨迹）
   - `RQ1_TAXONOMY_SUMMARY.{json,md}`（显式包含主根因、多标签共现、原始诊断负载、分模型/分基线/分子集/分难度矩阵、真·前瞻覆盖曲线）
   - `BLIND_KEY_PRIVATE.json` 与 `blind_annotation_packet/{BLIND_SAMPLES.md,CODER2_INSTRUCTIONS.md,CODER2_TEMPLATE.csv}`（抽样 pool 的 20% = 30 条：24 条显性 + 6 条语义/退化，**绝不含任何 `ann_`、原样本 ID、模型名、基线名、Coder 1 标签或证据备注**）。
2. **回填设计冻结文档**：打开 [PHASE3_DESIGN_SPEC.md](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/docs/PHASE3_DESIGN_SPEC.md)，将第一部分中标为“待新池重算回填”的全部计数替换为本次新三固定快照池的实证数字（包括 120 条主因/多标签数、108 类数字、30 条静默核对数、`RPA-Del`/`RPA-Reg` 与 `3/XX` + `XXX/XXX` 并列动机数），同时检查全文措辞严格合规。
3. **补全单元测试并运行门禁验证**：
   - 在 `research/tests/test_rq1_analysis.py` 中补充确定性测试，验证：
     - 所有局部干预均可从原始允许源码逐字节复现且逐步 SHA256 吻合；
     - 完整源码修复、截断前缀通过与空输出/截断未修复严格分离；
     - 30 条语义裁定锚点行号与缺失模式同实际源码严格一致；
     - 盲标包零泄露验证 + `CODER2_TEMPLATE.csv` 保持未填状态；
     - `CODEBOOK_v1`/`v2` 前瞻覆盖严格匹配前 60 / 前 90 条观测类别。
   - 运行完整门禁检查（必须 100% 通过）：
     ```powershell
     $env:PYTHONPATH = 'backend/src'
     .\backend\.venv\Scripts\python.exe -m pytest -p research.analysis.rq1_pytest_guard backend/tests research/tests -v
     .\backend\.venv\Scripts\python.exe -m ruff check research/analysis research/tests/test_rq1_analysis.py
     ```
4. **产出新交接工作报告**：撰写 `research/results/rq1_open_coding/AGENT_WORK_REPORT.md`，并在 `research/thesis-agent` 分支本地提交（不合并、不推送；注意评估约 18 MB 证据 JSON 是否保留跟踪）。

---

## 六、最终交付验收清单（验收时逐项核对）

- [ ] 仅使用了 3 个固定单快照模型：`dashscope/deepseek-v4.1-flash` (`deepseek-v4.1-flash-1017`)、`qwen4-max`、`zhipu/glm-5.4`；
- [ ] 全程 `0` 外部 LLM API 调用、`0` Split 2 读取、`0` AI 代填 `CODER2_FILLED.csv`；
- [ ] `CODEBOOK_v1.json` 与 `CODEBOOK_v2.json` 为严格前瞻性逐批封存（附带封存记录），非回溯切片；
- [ ] `C3.4` 保留、`C2.3` 使用新命名、`S1.3` 保持宽定义、`S0.1/S1.5` 位于审核状态表、`RPA-Del/RPA-Reg` 独立呈现；
- [ ] 所有局部干预均有逐步 SHA256 + 前后诊断回放，且完整通过数与截断前缀通过严格分离；
- [ ] `PHASE3_DESIGN_SPEC.md` 第一部分全部“待新池重算回填”已更新为可核验实证数；
- [ ] `pytest -p research.analysis.rq1_pytest_guard backend/tests research/tests -v` 与 `ruff check` 零错误通过；
- [ ] 全文无禁止越界措辞，已在 `research/thesis-agent` 本地提交且无任何密钥或 Split 2 改动入库。
