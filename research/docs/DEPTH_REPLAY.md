# 十次修复分支复现说明

在仓库根目录，使用已配置研究依赖与 Pilot 0.63.1 的 Python 环境。将配套复现包解压至一个新目录，下面用 `$BUNDLE` 表示该目录。前两条命令按原来提示逐条核对回答和程序决策。第三条重新编译 062 的反例及诊断变体。第四条从仓库内的记录和开发集归档复算汇总。

```bash
export PYTHONPATH="backend/src:.:research"
python -m research.analysis.depth_proxy verify "$BUNDLE/batch1" --panel "$BUNDLE/panel"
python -m research.analysis.depth_proxy verify "$BUNDLE/batch2" --extension
python -m research.analysis.depth_scope_probe "$BUNDLE/batch1"
python -m research.analysis.depth_summary
python -m research.analysis.depth_exchange "$BUNDLE" /tmp/fresh-packets
```

程序的请求计数是模拟的轮次预算。第一批复用首次回答共 16 份。首稿独立计一次，后续最多 10 次，遇到已接受且编译有效的候选即停。通过后不尝试补全。两批共 16 道不同需求，其中有 8 道是在看到首批结果后追加的。每次复算保留同样的提示和回复，无法复现模型内部采样。

## 换模型执行

每份 X 或 Y 压缩包包含 16 道首轮任务。解压后一次只发一个文件，文件内已包含执行提示。同一模型独立完成 X 和 Y，使用相同版本和工具设置，尽可能每题新开会话。不向作答方发送研究报告、其他回答、原始日志或映射表。完整保留原文，包括不符合格式的回复。没有回答的任务记缺失，保留错误原因，不把系统故障算作编译失败。

如需连续十次的试验，在两个新目录上分别执行以下命令，不传入旧版首答。X 对应 north，Y 对应 south，01–08 属于第一批，09–16 属于第二批。同号两边为同一需求，分组已交叉。程序会等待本地文件，不会调用模型网关。

```bash
python -m research.analysis.depth_proxy live /tmp/new-first
python -m research.analysis.depth_proxy live /tmp/new-second --extension
```

读取各子目录新出现的 `题号-次数.txt`，前置相同的 [EXECUTOR_ONLY.txt](EXECUTOR_ONLY.txt) 后交给执行模型。将完整输出先写到临时文件，再原子改名为同名的 `.reply` 文件。首轮也可直接使用 X、Y 中对应的完整任务。每轮只回答一次。以 DONE 标志为准，禁止把其他轨迹的第二轮及以后反馈喂给新模型。归档每个批次、模型、版本、会话、采样参数与工具设置。新的试验属于独立批次，原来的子 Agent 使用了任务间共享上下文和机械复制权限，不能直接宣称只改变了模型能力。

## 使用边界

062 的 5 项外部来源义务是事后根据原句与源码标注的开发诊断。别名生成器只探查无歧义的顶层包、简单通配符导入和同名部件。发现候选后另外调用编译和类型引用检查，当前授权规则不允许自动应用。原试验的运行预设、冻结数据和论文判断均不改变。
