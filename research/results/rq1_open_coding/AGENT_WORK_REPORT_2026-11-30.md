# RQ1 Phase 2B 工作报告与 Agent 交接

- 日期：2026-11-30
- 工作区：`C:\Users\gjy\Documents\ChatGPT\sysml\sysml-workspace`
- 分支：`research/thesis-agent`
- 实现与数据产物提交：`db4ddbe`（本地提交，未推送、未合并）
- 前序工具链与初步编码提交：`e0f7fba`；基线实验数据检查点：`130d434`。

本文供其他 Agent 汇总、核查和接续使用。下列文件路径除工作区外均相对于上述仓库根目录。

## 1. 结果摘要

已完成本轮 Coder 1 的源码审阅、固定编译反事实干预、静默样本的逐项需求裁定、统计与盲标说明更新，并提交到研究分支。
这不是 Phase 3 通用修复 Agent 的实现或效果评估，也不代表原交接计划的全部科研验收条件均已满足。

| 项目 | 当前可核验结果 |
| --- | --- |
| 显性失败抽样 | 120 条，批次为 60 + 30 + 30 |
| 完整源码的局部修复 | 108 条非空、未截断源码全部在固定干预后通过 Pilot 编译 |
| 空输出 | 9 条，不能补造源码后计为修复成功 |
| 非空截断输出 | 3 条：ann_075、ann_094、ann_095 |
| 编译反事实总通过数 | 109，其中包含 ann_095 的截断前缀通过 |
| 完整原始输出修复数 | 108；不把上述前缀通过计入完整修复 |
| 有干预回放的显性样本 | 111 条非空源码 |
| 静默样本裁定 | 30 条全部审阅并复验编译；9 条确认遗漏，21 条书面需求已有源码覆盖 |
| GCR 审计 | 66 条轨迹；38 个跨块退化筛查标记、33 个删减通过筛查标记，重叠 5 条 |
| 全部 Coder 1 标注 | 209 条轨迹；静默池与 GCR 池重叠 7 条 |
| 第二标注者盲标包 | 30 条，评分栏保持空白 |
| 验证 | 46 passed、4 skipped；ruff 通过 |

全程没有调用外部 LLM API，没有读取 Split 2A / 2B，没有生成第二标注者答案或经验 κ。
当前 Git remote 为 `git@github-huai:huai-Guo/sysml-workspace.git`；本轮本地提交无需 SSH 网络操作。所有 merge 仍需用户明确同意。

## 2. 前序资产与本轮续作的区别

前序检查点已经提供本地分析框架：定向补库探针、分层抽样、初步 Coder 1 判定、GCR 源码审计、报告导出、盲标包和 κ 计算工具。
这些探针总体数字是继承并保留的结果，不是本轮新增运行规模。

本轮主要工作如下：

1. 扩展逐案例固定干预，处理约束表达式、元数据、状态转换、连接端点、参数方向、作用域及较长模型中的剩余错误。
2. 为每一步保存替换操作、替换次数、前后源码 SHA256、完整编译诊断和编译状态，保留失败的中间尝试。
3. 完成并纳入 30 条静默样本的书面需求逐项裁定，将已有源码覆盖的案例从待裁定状态分离为 S0.1。
4. 人工修订候选根因集合；没有直接把所有干预操作的编码取并集。部分操作修复的是中间尝试引入的问题，不能因此计为原始源码的独立根因。
5. 区分完整源码修复、截断前缀编译通过、空输出，以及无法宣称的全局最小性和穷尽性。
6. 更新编码本、209 条标注、统计报告、盲标说明及交接记录，新增确定性回放和语义证据一致性测试。

这些干预由当前 Agent 作为 Coder 1 阅读源码后选择；固定后的回放可复现。
因此，108 条通过不能宣传为某个自动修复算法的成功率，也不能外推为整个失败总体的修复能力。

## 3. 数据范围、抽样单位与固定探针数字

输入仅为 `split1_dev_diag` 及三模型、四基线的既有结果。
显性失败主池只使用 zero_shot、few_shot、cot，排除 vanilla_gcr 的复用与后续依赖轮次。
分层依据为 model × baseline × subset × difficulty，随机种子为 42。

| 口径 | 轨迹/轮次数 | 原始错误数 | 定向补库探针数 | 净减少错误 | 仅补库即通过 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 单轮基线总体 | 675 条轨迹，其中 566 条失败 | 12,895 | 42 | 199 | 3 |
| 全部失败轮次，含依赖 GCR 轮次 | 1,126 个失败轮次 | 23,498 | 99 | 615 | 8 |

全轮次探针中有 2 次引入新错误；未掩盖这一结果。
诊断聚类压缩比为 1.9324（单轮）和 1.9483（全轮次），仅是诊断压缩代理，不能写成已证明的因果放大倍数。

单轮探针的直接通过比例是 3/42，被探针覆盖的失败案例比例与整个失败池不同；不能把 3/42 写成全部 566 条失败的通过率。
官方库核验排除了 `SI::ms`、`SI::deg`、`NumericalFunctions::prod`、`NumericalFunctions::sqrt` 四个不可解析的交接符号。
歧义符号 `min` 不凭猜测注库；裸 import 的语法错误与实际缺少标准库分别编码。

唯一轨迹按 `(sample_id, model, baseline)` 判定。209 条轨迹唯一不等于 209 份源码文本互不相同，更不代表同一需求跨模型/基线的观测彼此满足统计独立性。

## 4. 显性失败编码与编译干预

以下为 120 条抽样案例的当前 Coder 1 编码。首要根因采用优先级单标签；多标签列表示某类出现在多少条候选集合中，合计 261 次赋码，可以重叠。
这些是第一标注者的候选根因判断，不是已经穷尽验证的因果频率。

| 编码 | 类别简述 | 首要根因案例数 | 多标签出现案例数 |
| --- | --- | ---: | ---: |
| C1.1 | 空输出或预算截断 | 12 | 12 |
| C1.2 | 具体语法和关键字漂移 | 93 | 95 |
| C2.1 | 缺少真实存在的标准库导入 | 2 | 14 |
| C2.2 | 作用域、可见性与特征路径 | 5 | 23 |
| C2.3 | 符号缺失、误命名或库方言漂移 | 2 | 14 |
| C3.1 | 元类、定义与使用之间的类型不匹配 | 2 | 25 |
| C3.2 | 固定绑定值与可覆盖默认值冲突 | 1 | 16 |
| C3.3 | 特化、重定义和成员约束 | 1 | 17 |
| C3.4 | individual 定义基数约束 | 1 | 2 |
| C4.1 | 连接/接口端点与元数 | 0 | 11 |
| C4.2 | 流端点的特征路径 | 0 | 16 |
| C4.3 | 行为、case 与需求契约 | 1 | 16 |

首要编码优先级为 C1.1 > C1.2 > C2.1 > C2.2 > C2.3 > C3.1 > C3.2 > C3.3 > C3.4 > C4.1 > C4.2 > C4.3。
因此，C4.1/C4.2 的首要计数为零不代表这些问题不存在；上游语法问题可能占据首要标签。

空输出 ID：ann_011、ann_028、ann_052、ann_060、ann_062、ann_072、ann_077、ann_092、ann_118。
非空截断 ID：ann_075、ann_094、ann_095。只有 ann_095 的已有前缀在局部修改后编译通过；没有生成缺失的后续功能或模型内容。

关键字段的准确含义：

- `compilation_counterfactual_verified`：固定干预后的源码是否通过编译，共 109 条。
- `minimal_fix_verified`：保留的历史字段，在当前实现中只表示非截断源码的局部编译干预成功，共 108 条；不能解释为已经证明全局最小编辑。
- `original_output_truncated`：读取原轮次的实际截断记录；空输出也可能带有截断记录，应结合 evidence_status 区分 9 条空输出与 3 条非空截断。
- `root_set_exhaustively_verified`：全部保持 false；编译通过不自动证明根因集合唯一或穷尽。
- `repair_minimality_proven`：全部保持 false。

## 5. 静默语义样本与 GCR 的结论

30 条低分样本均完成 Coder 1 书面需求核对，并有源码锚点、行号、缺失模式检查和 Pilot 0.63.1 编译复验证据。

| 裁定 | 数量 | 解释 |
| --- | ---: | --- |
| S0.1 | 21 | 书面要求已有源码覆盖，低拓扑分数本身不构成遗漏证据 |
| S1.1 | 2 | 缺少或弱化所需接口/流关系 |
| S1.3 | 4 | 缺少所需约束或需求追溯 |
| S1.4 | 3 | 缺少结构身份或仅保留部分表示 |

S1.2 在这 30 条中未使用；完成逐项审阅后，不再把其中任何案例留作 S1.5 待裁定。
S0.1 仅表示此次书面需求核对有覆盖证据，不证明形式化行为等价、运行正确性或所有隐含工程意图均得到满足。

GCR 的分母为全部 225 条 vanilla_gcr 轨迹：38/225 跨块退化筛查、33/225 删减通过筛查，两者重叠 5 条，形成 66 条审计轨迹。
全部 38 个跨块退化标记可通过本地作用域回放复现。
这些信号可能受到 partial AST 数量、解析恢复和命名变化影响，因此仍不能直接称为“38 次真实语义回归”和“33 次真实语义删减”。

## 6. 编码本、覆盖曲线与盲标包

编码本输出为 CODEBOOK_v1、CODEBOOK_v2、CODEBOOK_FINAL；最终框架包含 C1–C4、S0.1、S1.1–S1.5、S2、S3，并提供定义、纳入/排除标准、Pilot 信号、示例及 Phase 3 机制映射。

显性样本在 60、90、120 条时累计覆盖 11、12、12 类，第三批没有新增类别。
v1/v2 是按批次回溯导出的快照，不能称为事先逐批封存，也不能据此宣称已完成前瞻性理论饱和检验。

盲标包包含 24 条显性案例和 6 条语义/退化案例。30 条的 20% 分母是 150 条抽样案例，不包含额外 GCR 全量审计；不能写成全部 209 条标注的 20%。

只向真正的人类第二标注者提供以下三个文件：

- `research/results/rq1_open_coding/blind_annotation_packet/BLIND_SAMPLES.md`
- `research/results/rq1_open_coding/blind_annotation_packet/CODER2_INSTRUCTIONS.md`
- `research/results/rq1_open_coding/blind_annotation_packet/CODER2_TEMPLATE.csv`

不得向第二标注者提供本报告、Coder 1 标注、修复证据、汇总表及包外的 BLIND_KEY_PRIVATE.json。
不要让当前 Agent 或其他 LLM 代填 CODER2_FILLED.csv。当前没有经验 κ；compute_kappa.py 的合成评分仅是数学单测夹具。

## 7. 代码和产物导航

| 文件/目录 | 用途 |
| --- | --- |
| `research/analysis/rq1_followup_edits.py` | 本轮主要扩展的逐案例固定干预与约束/元数据转换；不是通用修复策略 |
| `research/analysis/verify_coder1_repairs.py` | 使用本地 Pilot 回放干预并生成编译前后证据 |
| `research/analysis/adjudicate_silent_semantics.py` | 30 条静默样本的需求裁定、锚点校验及编译复验 |
| `research/analysis/coder1_decisions.py` | 人工选择的 Coder 1 标签、证据状态和编码本生成 |
| `research/analysis/export_rq1_reports_and_blind_packet.py` | 汇总表、覆盖曲线和匿名盲标说明导出 |
| `research/analysis/compute_kappa.py` | 真实人类评分返回后计算单标签 κ、置信区间、逐类二元 κ、Jaccard 和分歧 |
| `research/analysis/rq1_pytest_guard.py` | 测试期间禁止读取盲测文件及连接外部 Python 网络 |
| `research/tests/test_rq1_analysis.py` | 定向探针、抽样、匿名性、统计数学、干预哈希及语义证据等确定性测试 |
| `research/results/rq1_open_coding/CODER1_REPAIR_EVIDENCE.json` | 120 条显性案例的编译干预证据，约 18 MB |
| `research/results/rq1_open_coding/SILENT_SEMANTIC_ADJUDICATIONS.json` | 30 条静默样本的逐项需求审阅证据 |
| `research/results/rq1_open_coding/CODER1_ANNOTATIONS.jsonl` | 209 条轨迹级 Coder 1 标注 |
| `research/results/rq1_open_coding/RQ1_TAXONOMY_SUMMARY.json` / `.md` | 最终统计、分组矩阵、覆盖曲线及方法边界 |
| `research/results/rq1_open_coding/CAUSAL_TRIAGE_REPORT.json` / `.md` | 前序固定因果探针总体数字 |
| `research/results/rq1_open_coding/GCR_SOURCE_AUDIT.json` | GCR 筛查的源码/诊断回放审计 |
| `research/results/rq1_open_coding/HANDOFF_STATUS.md` / `verification.md` | 简版交接与验证说明 |
| `research/data/interim/rq1_coding_batches/` | 被 Git 忽略的样本、缓存、临时源码和运行日志 |

上述实现与产物均在 db4ddbe 中；本文是之后追加的汇总文档。
没有修改应用后端行为、部署服务或实现 Phase 3 运行时。

## 8. 验证与复现

本次最终测试日志记录：50 项收集，46 passed、4 skipped，运行 16.24 秒。
4 项跳过是会读取 Split 2 的旧数据完整性测试；不能写成“50 项全通过”，也不能为满足测试门禁而打开盲测集。
Ruff 检查和提交前 Git whitespace 检查通过。

新增测试验证：每条干预从原始允许源码重建，逐步哈希和替换次数吻合；30 条语义裁定的锚点、行号、缺失模式与实际源码一致；截断前缀通过不会变成完整源码修复；约束表达式规范化保留参数与比较运算符。

快速核查命令：

```powershell
Set-Location 'C:\Users\gjy\Documents\ChatGPT\sysml\sysml-workspace'
$env:PYTHONPATH = 'backend/src'
$rq1Python = '.\backend\.venv\Scripts\python.exe'
& $rq1Python -m pytest -p research.analysis.rq1_pytest_guard backend/tests research/tests -v
& $rq1Python -m ruff check research/analysis research/tests/test_rq1_analysis.py
```

完整重放顺序：

```powershell
& $rq1Python research/analysis/audit_library_symbol_map.py
& $rq1Python research/analysis/causal_triage.py
& $rq1Python research/analysis/sample_open_coding_pool.py
& $rq1Python research/analysis/verify_coder1_repairs.py
& $rq1Python research/analysis/adjudicate_silent_semantics.py
& $rq1Python research/analysis/audit_gcr_degradation.py
& $rq1Python research/analysis/coder1_decisions.py
& $rq1Python research/analysis/export_rq1_reports_and_blind_packet.py
```

完整重放会更新派生产物和盲标包。人类正式开始评分后，应先固定版本，避免评分过程中重新导出。
另一台机器仅克隆 Git 仓库不足以重放：原始实验 JSONL、interim 数据/缓存和本地 Pilot 运行环境没有全部随此提交分发。
缺少这些资产时应先取得已有允许输入，不能重新调用外部 LLM API 生成替代实验，也不能读取 Split 2 来补足数据。

真实人类第二标注返回后：

```powershell
& $rq1Python research/analysis/compute_kappa.py `
  --coder1 research/results/rq1_open_coding/CODER1_ANNOTATIONS.jsonl `
  --coder2 '<真实人类填写的 CODER2_FILLED.csv 路径>' `
  --blind-key research/results/rq1_open_coding/BLIND_KEY_PRIVATE.json `
  --output research/results/rq1_open_coding/AGREEMENT_REPORT.json
```

## 9. 后续 Agent 应如何接续

1. 先读本报告、CODEBOOK_FINAL 和 verification.md，再按 annotation_id 查证据；不要继续使用旧进度数作为最终结果。
2. 汇总论文时，分别报告固定补库探针、人工选择的编译干预和书面需求裁定，避免把三种证据合并成一个自动修复效果数字。
3. 对扩展干预的语义保持性及独立根因集合继续审查；当前编译通过不是对此的完成证明。
4. 组织真实人类第二标注，返回后计算一致性和分歧；统计单测通过不能替代真实一致性测量。
5. 若论文要求严格的前瞻性开放编码/理论饱和，需要另行设计符合该时序的研究，或明确披露当前是回溯分析；不能改写已有研究历史。
6. Phase 3 可参考编码本的机制映射制定设计，但本轮逐案例固定补丁不得作为通用 Agent 的独立验证结果。未经另外授权，继续遵守零外部 LLM API、禁止 Split 2 和禁止代填第二标注的约束。

本轮已交付可复验的 Coder 1 分析与编译证据；人类独立评分、争议仲裁、严格穷尽因果主张及前瞻性理论饱和仍未完成。
