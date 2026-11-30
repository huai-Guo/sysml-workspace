# RQ1 Phase 2B 本次执行交接

**当前状态：工具链与第一轮编码草案已落盘，尚未满足原计划的全部科研验收条件。**

使用 `github-huai`，SSH 已确认 `huai-Guo`；本地分支 `research/thesis-agent`。
没有推送或合并。未调用外部 LLM API，未读取 Split 2 数据，未生成第二标注者答案。

已完成的可核验结果：

- 675 条独立单轮轨迹，其中 566 条失败，12,895 条错误。
- 全部 1,126 个失败轮次，共 23,498 条错误。
- 独立池 42 次定向补库探针：减少 199 条错误，3 条直接通过。
- 全轮次 99 次探针：减少 615 条错误，8 条直接通过；2 次出现新错误。
- 聚类压缩比为 1.9324 / 1.9483，仅代表诊断压缩，不能直接解释为真实因果放大倍数。
- 抽取 120 条显性失败、30 条低拓扑分数样本；另审计 66 条 GCR 轨迹。
  GCR 的 38 个跨块退化标记和 33 个删减通过标记有 5 例重叠。
  30 条静默样本与 GCR 有 7 例重叠，因此共 209 条独立标注。
- 82 条显性样本已执行局部反事实干预，其中 30 条修改后编译通过。
- 43 项测试通过；4 项旧测试因会读取盲测集而跳过；ruff 检查通过。

尚待完成：

- 90 条显性样本的根因集合尚未穷尽验证；其中含 9 条空输出样本，不能补造不存在的源码。
- 30 条低分样本中，24 条尚未证实存在具体需求遗漏，归为 S1.5 待语义等价性裁定。
- CODEBOOK_v1/v2 是按批次回溯导出的快照，不能冒充事先逐批封存的证据。
- 每 10 条的类别覆盖数据已导出，60/90/120 条时为 11/12/12 类；这不足以宣称理论饱和。
- 当前 CODEBOOK_FINAL 是冻结的首轮判定框架，最终论文分类和 Phase 3 靶点仍需上述裁定。

方法修正：本地官方库成员核验确认 `SI::ms`、`SI::deg`、`NumericalFunctions::prod`、
`NumericalFunctions::sqrt` 不可解析，已排除；`min` 在单位/函数之间歧义时不猜测。
裸 `import` 无效与真正缺少库导入分别编码，未把语法恢复噪声当成独立根因。

只向人类第二标注者提供 `blind_annotation_packet/` 三个文件。
不要向其提供同级的 `BLIND_KEY_PRIVATE.json`、Coder 1 标注或汇总表。
盲标包的 30 条是 150 条抽样案例的 20%，不把额外 GCR 全量审计也算入分母。
若后续修改类别边界，应先冻结新的编码本并重新导出包，再开始正式盲标。

第二标注者真实完成后，从仓库根目录运行：

```powershell
.\backend\.venv\Scripts\python.exe research/analysis/compute_kappa.py `
  --coder1 research/results/rq1_open_coding/CODER1_ANNOTATIONS.jsonl `
  --coder2 '<人类填写的 CODER2_FILLED.csv 路径>' `
  --blind-key research/results/rq1_open_coding/BLIND_KEY_PRIVATE.json `
  --output research/results/rq1_open_coding/AGREEMENT_REPORT.json
```

可复跑顺序（均为本地操作）：

```powershell
$env:PYTHONPATH = 'backend/src'
$rq1Python = '.\backend\.venv\Scripts\python.exe'
& $rq1Python research/analysis/audit_library_symbol_map.py
& $rq1Python research/analysis/causal_triage.py
& $rq1Python research/analysis/sample_open_coding_pool.py
& $rq1Python research/analysis/verify_coder1_repairs.py
& $rq1Python research/analysis/audit_gcr_degradation.py
& $rq1Python research/analysis/coder1_decisions.py
& $rq1Python research/analysis/export_rq1_reports_and_blind_packet.py
& $rq1Python -m pytest -p research.analysis.rq1_pytest_guard backend/tests research/tests -v
```

具体证据见 CAUSAL_TRIAGE_REPORT、LIBRARY_SYMBOL_MAP_AUDIT、CODER1_REPAIR_EVIDENCE、
GCR_SOURCE_AUDIT、RQ1_TAXONOMY_SUMMARY 与 verification.md。
