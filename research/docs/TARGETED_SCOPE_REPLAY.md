# 授权试验复现说明

从实验结果提交 `13a3ca8e01c2a6cc315e0e385350e53a449da3e7` 派生。所有新增逻辑仅供离线开发分析。未改变主程序配置、已有分数或原始回答。

## 数据和比较

- [筛查记录](../results/phase3_thesis_agent/scope_trial/screen.json)使用开发归档中的 staged_unclustered 失败首稿。先用历史诊断与自然语言流端点匹配，或检查同名包遮蔽，再用 Pilot 重编符合初筛的源码。计数表示这两条规则的触发范围，不能估计全部授权错误的发生率。
- [候选对照](../results/phase3_thesis_agent/scope_trial/controls.json)保存 12 个变体及约束对照。X、Y 为此前的首次修复回答。061 的 X、Y 分别为跨声明与绑定修复。079 也是同一分配。079 的起始断言数由去掉注释和字符串后的词法匹配得到，修复后的 12 个具名约束由编译图读取。两轮哈希比较的是提取后的源码。
- [新执行记录](../results/phase3_thesis_agent/scope_trial/trace.json)和[补充反馈](../results/phase3_thesis_agent/scope_trial/feedback.json)对应 L、R 目录。两名新子 Agent 不继承父会话，按指令只使用各自目录，以文件读写提交 JSON。共享文件系统，实际模型与推理档位未单独核实。两者按 12、06 的顺序处理，即开发题 061、062。L 在 061 获得扩展权限，R 在 062 获得扩展权限。执行者 R 在第二次作答前另请求确认流的所属范围，已单列。两组均禁止额外插入导入语句，按原始首稿提交整套字面替换，程序逐次回放。通过、主动报告受阻或预算耗尽时停止。共 4 个候选、2 次受阻报告。与仓库旧实验的多轮反馈流程不同，不能直接合并。
- 提示文本为本次两题的固定材料，包含针对案例的改法。提议器按源码、需求与诊断提取符号，未按题号选择授权。061 只在唯一锁定动作只有一条简单接收语句、类型定义唯一、完整流与缺失诊断吻合时提议插入一条声明。反向撤销后仍需原验证器通过。062 复用包遮蔽探针，只接受包外别名和对应导入替换组成的精确补丁，反向操作必须逐字恢复。5 处期望来源沿用早先人工列出的检查项，未自动推导。
- 通过要求同时满足授权、编译及指定目标。缺少证据时记未知，不能等同语义错误。061 仅核验一个明确的顺序流和相应目标类型，062 仅核验给定来源。此处的语义检查未覆盖全部需求。不同表示方式仍可能需要人工复核。

## 离线复核

在仓库根目录，使用已配置后端依赖、开发归档和 SysML Pilot 0.63.1 的 Python 环境。命令不会调用外部生成模型。

```bash
export PYTHONPATH="backend/src:.:research"
D=research/results/phase3_thesis_agent/scope_trial
python -m research.analysis.scope_screen
python -m research.analysis.scope_trial "$D"
python -m research.analysis.scope_controls
python -m pytest -q research/tests/test_targeted_scope.py research/tests/test_depth_proxy.py research/tests/test_paired_proxy.py research/tests/test_package_scoped_authorization.py
```

测试自动比对已保存的三份结果，另检查标识符改名、同名类型误绑定、模糊或缺失证据、未授权改动和提交完整性。

[研究结论](TARGETED_SCOPE_TRIAL.md) · [原十轮研究](DEPTH_PROXY_STUDY.md)
