# RQ1 Phase 2B 持续执行结果

2026-11-30，分支 research/thesis-agent。本次交付为本地提交，未推送、未合并。
沿用已有 github-huai SSH remote。没有调用外部 LLM API、读取 Split 2 或填写第二标注者答案。

## Coder 1 结果

- 120 条显性失败：108 条非空、未截断样本全部在固定局部干预后通过 Pilot 0.63.1。
- 另有 9 条空输出、3 条有记录的预算截断输出，首要根因为 C1.1；没有生成缺失的后续源码。
- ann_095 的已有截断前缀经语法闭合及局部修正后可编译。编译反事实总通过数为 109，完整原始输出修复数仍为 108。
- 111 条非空样本都有干预证据。每一步保留操作、替换次数、前后源码哈希及完整诊断，失败的中间尝试也保留。
- 30 条低拓扑分数样本全部完成书面需求逐项核对并复验编译：9 条确认遗漏（S1.1=2、S1.3=4、S1.4=3），21 条需求已有源码证据（S0.1）。
- GCR 审计为 66 条独立轨迹：38 个跨块退化标记与 33 个删减通过标记重叠 5 条。静默池与 GCR 重叠 7 条，总计 209 条独立标注。

## 固定探针结果与边界

675 条独立单轮轨迹中 566 条失败，共 12,895 条错误；全部 1,126 个失败轮次共 23,498 条错误。
独立池 42 次定向补库探针净减少 199 条错误、3 条直接通过；全轮次 99 次探针减少 615 条错误、8 条直接通过，2 次引入新错误。
诊断聚类压缩比 1.9324 / 1.9483 仅为压缩代理，不等于已证明的因果放大倍数。

编译通过不证明全局最小编辑、语义等价或根因集合唯一/穷尽。
root_set_exhaustively_verified 与 repair_minimality_proven 均未冒充为真。
保留的 minimal_fix_verified 字段表示非截断源码的局部编译干预成功。
S0.1 表示书面需求已有源码覆盖证据，不代表形式化行为等价。
S2/S3 是审计后的筛查信号，不直接等于语义损害发生率。

三批类别覆盖在 60/90/120 条时为 11/12/12，第三批未新增类别。
v1/v2 为回溯快照，不能补造事先封存的时间顺序，因此不宣称完成了前瞻性理论饱和检验。

## 验证与复现

隔离插件下 pytest 为 46 passed, 4 skipped；ruff 检查通过。
4 条旧数据完整性测试会读取盲测集，按禁止触碰 Split 2 的约束跳过，未记为通过。
隔离插件拒绝盲测文件读取和外部 Python 网络连接。
日志位于忽略目录 research/data/interim/rq1_coding_batches/pytest_continued.log。

```powershell
$env:PYTHONPATH = 'backend/src'
$rq1Python = '.\backend\.venv\Scripts\python.exe'
& $rq1Python research/analysis/audit_library_symbol_map.py
& $rq1Python research/analysis/causal_triage.py
& $rq1Python research/analysis/sample_open_coding_pool.py
& $rq1Python research/analysis/verify_coder1_repairs.py
& $rq1Python research/analysis/adjudicate_silent_semantics.py
& $rq1Python research/analysis/audit_gcr_degradation.py
& $rq1Python research/analysis/coder1_decisions.py
& $rq1Python research/analysis/export_rq1_reports_and_blind_packet.py
& $rq1Python -m pytest -p research.analysis.rq1_pytest_guard backend/tests research/tests -v
& $rq1Python -m ruff check research/analysis research/tests/test_rq1_analysis.py
```

## 人类第二标注者

只提供 blind_annotation_packet/ 中的三个文件。30 条为 24 条显性失败 + 6 条语义/退化案例；所有评分栏保持空白。
不要提供同级 BLIND_KEY_PRIVATE.json、Coder 1 标注、修复证据或汇总。
盲标包已更新 S0.1 边界，应使用当前版本开始正式盲标。

人类真实完成后运行：

```powershell
.\backend\.venv\Scripts\python.exe research/analysis/compute_kappa.py `
  --coder1 research/results/rq1_open_coding/CODER1_ANNOTATIONS.jsonl `
  --coder2 '<人类填写的 CODER2_FILLED.csv 路径>' `
  --blind-key research/results/rq1_open_coding/BLIND_KEY_PRIVATE.json `
  --output research/results/rq1_open_coding/AGREEMENT_REPORT.json
```

人类独立评分和仲裁仍待执行，当前不报告经验 κ。不得让另一个 LLM 代填。
