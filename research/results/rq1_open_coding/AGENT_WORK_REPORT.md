# RQ1 Phase 2B 离线重分析工作报告

- 日期：2026-12-01（Asia/Shanghai）
- 工作区：`C:\Users\gjy\Documents\ChatGPT\sysml\sysml-workspace`
- 分支：`research/thesis-agent`；本地提交包含本报告，具体提交号见本次 `git log -1`。
- 分析前 HEAD：`d66b990aaf4b84779935aaacdc8f4b449dc31a9b`。按仓库 RQ1_REANALYSIS_HANDOFF_PLAN.md 及 PHASE3_DESIGN_SPEC.md 第一部分执行；未实现 Phase 3 在线 Agent。

## 执行边界与输入

只读取允许的 75 条 split1_dev_diag 需求及三固定快照 × 四基线的 900 条配置—样本轨迹；load_inputs 校验所有轮次返回快照和 0 API 错误。DeepSeek 返回 deepseek-v4.1-flash-1017、Qwen 返回 qwen4-max、GLM 返回 glm-5.4。输入字节 SHA256 见 CAUSAL_TRIAGE_REPORT.json 与 EVIDENCE_MANIFEST.json。

全过程外部 LLM API 调用 0；未读取 Split 2A、Split 2B 或 split1_dev_val；未代填 CODER2_FILLED.csv；未执行 merge/push。分析入口安装本地审计钩子拦截封存路径及外部连接，所有 pytest 运行均加载 rq1_pytest_guard。Git 远程地址和认证未改动，也未访问 GitHub。

## 真正前瞻逐批封存

| 批次 | 条数 | 打开时间（北京时间） | 封存时间（北京时间） | 编码本文件字节 SHA256 |
| --- | ---: | --- | --- | --- |
| Batch 1 | 60 | 2026-12-01T09:14:32.911813+08:00 | 2026-12-01T09:21:10.855537+08:00 | `bb9bdb595d8f6293ccb92b4214900e0ed0f51503c08d2febf4e412dbe0f4dd53` |
| Batch 2 | 30 | 2026-12-01T09:21:11.135306+08:00 | 2026-12-01T09:23:19.080257+08:00 | `74ec1b340f216471fa66c9440bf39936cb41ca7161d089c8ce795fda9fbd0ad3` |
| Batch 3 | 30 | 2026-12-01T09:23:19.302013+08:00 | 2026-12-01T09:25:45.783936+08:00 | `239c003f1e94392f7ae9549311044c6cc31d557a5c660a70e175dcc3762f7233` |

只有前一批封存并校验文件哈希后才能通过入口打开下一批；封存后的计划与证据禁止覆盖。抽样阶段程序构造并写出三批，但编码审阅未提前打开后续批次或 all_samples。前 60/90/120 条候选类别集合均为 12；该覆盖情况不构成未观察机制的完备性结论。

审计说明：Batch 1 的原始 OPEN 记录使用解码文本、统一换行后的 SHA256；其后改为文件字节 SHA256。原 OPEN 及所有封存文件保留原样，补充字节/文本哈希对照见 BATCH_1_INPUT_HASH_CLARIFICATION.json。三个编码本及封存清单采用文件字节哈希，Git 换行转换由 .gitattributes 禁止。

## 120 条显性编码与干预

共 102 条非空未截断源码有局部干预；主分支 193 步，补充符号核验分支 3 步。每步保存确定性操作、替换次数、前后 SHA256、完整可用 Pilot 诊断与失败尝试。

完整源码编译通过 53 条，仍未修复 49 条；另有空输出 14 条、非空截断 4 条，截断前缀通过 0 条。没有补造截断续文。一次样本在原始及导入可见性干预后均出现 Pilot 退出码 2，保留为执行失败，未冒充成功。

49 条未修复是本次实际局部方案的边界，不以扩大改写或参考模型替换制造通过数。所有候选根因集合均标记 root_set_exhaustively_verified=false、repair_minimality_proven=false；通过编译也不构成行为等价证明。

封存后的边界复核发现 size/forAll 实际存在于 SequenceFunctions/ControlFunctions。POSTSEAL_SYMBOL_REVIEW.json 追加 3 条 C2.3→C2.1 更正和相应编译分支；原封存材料未改，最终表使用更正标签，类别定义及批次观察集合不变。未解析回调变量保留为未裁尽的残余错误，不凭试错新增原始标签。

主因分布：`{"C1.1": 18, "C1.2": 84, "C2.1": 6, "C2.2": 4, "C2.3": 1, "C3.1": 2, "C3.3": 2, "C3.4": 1, "C4.1": 1, "C4.2": 1}`。多标签赋码共 167 次；详细共现、原始诊断负载与分模型/基线/子集/难度矩阵见 RQ1_TAXONOMY_SUMMARY.json。C3.4 独立保留，S0.1/S1.5 归独立审核状态，RPA 信号分开报告。

因果分流：单轮池 675 条、失败 534 条，语法阻塞 424/534；定向补库探针 39 条，直接通过 2/39。全失败轮次 1025 轮、21406 条诊断，包含依赖的 GCR 轮次，未作为独立观测。

## 30 条书面需求裁定与全量 GCR 审计

30/30 在本地 Pilot 0.63.1 重新编译有效，共 101 项书面义务对照；源码锚点含精确行号和原文，缺失判定附无匹配模式及正向见证。20 条有源码覆盖，10 条存在明确缺口；多标签计数 `{"S1.1": 1, "S1.2": 3, "S1.3": 7, "S1.4": 1}`，S1.5=0。S1.2 有 3 条实证见证，因而纳入本批实证树。该审阅是 Agent 的 Coder 1 判定，独立人类仍可复核或修正。

GCR_CENSUS.json 覆盖全部 225 条轨迹。RPA-Del=28/225，RPA-Reg=30/225，重叠 4 条，筛查并集 54 条；全部相邻轮次已做本地源码回放。30/30 已保存回归信号能在同一作用域规则下复现。

共有 99 个块级回归事件，其中 65 个词法块文本改变，93 个事件前一轮存在语法阻塞。未改块也可能新暴露诊断；逐块哈希、错误计数、解析恢复提示及词法消失声明全部保存。删减筛查不能单独确证真实需求损害，未报告语义损害发生率。

## 导出、验证与本地交付

去重后 196 条标注轨迹（120+30+54−8）；匿名包 30 条，其中 24 条显性、6 条语义/修复，分母为抽样 150 条。模板评分列全部为空；公开包无原 ID、模型、基线、Coder 1 赋码或证据备注。只向独立评阅者提供 blind_annotation_packet/；BLIND_KEY_PRIVATE.json 留在协调侧。没有计算经验 κ。

PHASE3_DESIGN_SPEC.md 第一部分全部待重算数字已回填，后续设计正文保持不变。两项要求的门禁：

```powershell
$env:PYTHONPATH = 'backend/src'
.\backend\.venv\Scripts\python.exe -m pytest -p research.analysis.rq1_pytest_guard backend/tests research/tests -v
.\backend\.venv\Scripts\python.exe -m ruff check research/analysis research/tests/test_rq1_analysis.py
```

结果：45 passed、4 skipped、0 failed；4 项为守卫预先跳过的旧数据完整性用例（会访问留出/盲测数据）。Ruff: All checks passed。日志见 PYTEST.log、RUFF.log；验收映射见 VERIFICATION.json。确定性测试覆盖全部干预字节重放、完整/截断/空输出分离、30 条锚点及缺失模式、盲包零身份泄露及空模板、前瞻封存时间与前 60/90 条类别集合、GCR 分母与矩阵统计。

跟踪保留完整证据：CODER1_REPAIR_EVIDENCE.json 为 7,657,657 字节；含所有封存快照、逐批证据、语义裁定、GCR 回放、清单和日志的结果文件约 18.8 MiB。保留重复的封存/合并证据是为了验证原封存与最终导出之间的关系；无需 LFS。

中间缓存和900条允许基线 JSONL沿用仓库现有忽略规则，没有把全量基线纳入本次提交。全池重新运行需要保留这些已清洗本地输入及本地 Pilot 运行时；输入哈希已固定，抽中的 120 条原始源码也嵌入已跟踪证据。

本次只在 research/thesis-agent 做本地 git add/commit，不推送、不合并。人类 Coder 2 评分及 49 条局部修复未通过的案例均明确留待后续工作，未将其记为已修复或已取得独立一致性证据。
