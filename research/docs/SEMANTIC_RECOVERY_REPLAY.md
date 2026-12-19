# 语义复核复现实验

[两批研究结论](SEMANTIC_RECOVERY.md) · [题目和主判据](../results/phase3_thesis_agent/semantic_recovery/protocol.md) · [交集补充比较](../results/phase3_thesis_agent/semantic_recovery/consensus.md) · [复验抽样规则](../results/phase3_thesis_agent/semantic_recovery/replication.md)

## 冻结顺序

| 提交 | 固定内容 |
|---|---|
| 3853989 | 两名作者各自先写的计划、正文、参考答案、评分与入组条件 |
| 30b42c3 | 执行提示、匿名题号和交叉分派规则 |
| 52a0325 | 生成期间、分析者读取新答卷前增加的两种合并比较 |
| 94345da | 看过 H3 开发结果后制定的第二批抽样方案及提示 |

以上为工作区先后提交，一次推送，未做外部预注册。H3 已有记录在本轮开始前可见。作者与执行者分别以不继承会话的子 Agent 工作，共享文件系统，靠任务指令隔离。具体模型与推理设置未独立核实。不能解释为不同模型之间的独立重复。

## 实验入口

- 代码在 `research/analysis/recovery_*.py`。结果目录为 `research/results/phase3_thesis_agent/semantic_recovery`。A、B 为独立构造集。只将编号任务发给执行者，任务没有题库答案、评分记录或来源编号。M、N 各有 45 题，01 至 20 与 21 至 45 分别交给不同执行者，共四名。按题源交替指定直接复核与差异提示。不得自行编译、重试或访问其他题组。第二批 P、Q 两名新执行者各有 24 题，奇偶交换。两批总计 138 份生成回答，未调用论文模型网关。
- `results.json` 保存每份补丁、编译和回退的哈希。第一批的 `compiler.json` 为 144 份不同源码的记录。两批的 `replies` 均保留原始提交。唯一匹配的字面替换按顺序执行。题目和评审包由脚本重建。两个方法得到相同的源码时，同一题只评一次。U、V 为批内评审编号，每批另用两位新模型评审。各自独立打乱编号和左右排列，允许逐行比较。评审材料只包括书面需求与两个通过编译的模型。评审要求保存在 `reviewer.txt`，对应关系为 `U.map` 与 `V.map`。
- 左右顺序隐藏了方法标签，编辑风格仍可能暗示改稿。第一批 31 对中 29 对、复验 27 对中 26 对均获两评审改进判断，其余均为持平与改进分歧。高度同向可能受同源模型偏好影响。人工复核时应混入已知退化、等价重写与对照，不能将评审一致率当成准确率。各方法共享输出造成相关性，不能将同题结果当新增样本。
- 单稿条件中的 `loss=false` 是格式要求，不能视作成功检出或未检出。11 份无告警增益仅用有历史条件的判断。告警与修改在同一次作答中生成，未测量一个单独运行的上游触发器。第二批的单稿提示与带历史提示还差一个退化判断任务，不能把两组差值完全归因于上下文长度。耗时未作为指标。
- `witness.json` 只为第一批中定向选取的四个案例记录 Pilot 图证据。两处理器示意只枚举显式等式，不是运行仿真。新题的严格词法匹配不能给语义等价的其他正确写法加分。既往开发数据、模拟题、独立复验按各自分母报告。

## 从原始回答复算

从本分支仓库根目录启动，需项目研究依赖和本地 Pilot 0.63.1。测试重编全部对照并对比保存的结果，无需外部模型。输出目录应取新路径。

```bash
export PYTHONPATH="backend/src:.:research"
D=research/results/phase3_thesis_agent/semantic_recovery
T=$(mktemp -d)
(cd "$D" && sha256sum -c SHA256SUMS)
python -m pytest -q research/tests/test_recovery_panel.py
python -m research.analysis.recovery_browser "$T/evidence.html"
```

以下命令可分别重建编号任务、候选与匿名评审包。正式给新执行者时只提供各自编号目录，不提供 `.map`、结果或其他目录。

```bash
python -m research.analysis.recovery_panel "$T/questions"
python -m research.analysis.recovery_score "$D/replies" "$T/pairs"
python -m research.analysis.recovery_replication prepare "$T/rep-questions"
python -m research.analysis.recovery_replication score "$D/replication/replies" "$T/rep-pairs"
python -m research.analysis.recovery_summary
python -m research.analysis.recovery_witness
```
