# 修复过程中的需求保真检查

2026-12-17 · 开发阶段 · shadow_v2

**目前可以定位同名声明下的变化，并在受限片段内跨声明追踪断言阈值与符号比较的延续性，尚不能据此自动回滚。** 一次编译修复可能合法地把阈值从约束定义移到使用处，也可能删掉唯一的阈值绑定。两者都会减少原声明的结构事实；`shadow_v2` 通过逐断言实例的显式重定义与局部 `bind` 追踪验证前一种情形是否维持同一见证，但对隐式位置参数、复杂谓词与关系重构仍保持弃权。判定仍需结合整条需求、所有相关绑定和改后证据。

## 证据与决定

新增检查在 controlled_v2 及其派生配置的 M5 决定之后运行。只读取书面需求、明确提供的底模、候选源码和当前 Pilot 输出。没有新增模型请求、编译调用、提示内容或接受条件。原有 M5、M6 及 clause_change_audit 保持各自口径。新代码会改变运行协议指纹，下一轮实验应使用新输出目录。

| 问题 | 记录方式 | 证据边界 |
|---|---|---|
| 哪项需求发生变化 | 按需求片段位置、原文和提取目标确定身份，保留原句、检查项和定位。分列满足转缺失、缺失转满足、满足转未知、见证名称变化及未知 | 只能说明受支持的局部检查。未知转满足不算修复。正负项不相抵。无法提取的句子仍保留 |
| 同一范围内发生了什么 | 在单稿内用 Pilot ID 组织对象和关系，跨稿用限定名、所属作用域、种类与事实值匹配。重复事实按次数相消，行号只作证据 | `anchored` 表示所属范围仍在，具名对象还须同名同类。匿名关系只能对齐到组。新增和移除都保留 |
| 模型未编译通过怎么办 | 部分图只记录可观察结构。无法取图时图差分为 null。恢复阶段另列去掉注释、字符串和引号名称后的关键字减少及行号 | 解析恢复可能遗漏或添加关系。标记减少不能证明原来存在有效关系。无图不算空图 |
| 哪一稿是比较起点 | 同时对比上一保留稿、最早可用保留稿、首个有完整图的编译通过保留稿。相同源码按 SHA-256 共用差分 | 拒绝稿只记录提议。空稿或截断稿不提供证据。底模单列摘要和标记，撤销意图尚未解析，不能推定旧要求仍有效 |
| 重构后约束阈值是否仍生效 | 在 [dependencies.py](../thesis_agent/dependencies.py) 中按每个 `assert constraint` / `require constraint` 实例隔离形式参数，沿显式 Pilot `Redefinition` 边、同作用域 `bind` 连接与局部 `=` 赋值追溯主体、运算符、带单位字面量或局部符号上限，保留主体/上限签名与支持行号；跨稿按多重集比对 `same_witness` / `no_longer_observed` / `newly_observed` 并标记 `both_valid` | 仅采信显式绑定与唯一作用域。`default`、`:=`、多值冲突、环或未绑定、隐式位置参数（`unmapped_argument`）、继承值、`assert not constraint` 及复合布尔/算术谓词一律记 `unknown` 弃权。`both_valid: false` 仅作复核线索，不构成已证实损失 |

检查覆盖声明、显式类型、重定义、特化与子集、方向、显式多重性、赋值与默认值、约束正文和 require/assume 角色、连接、绑定、流、迁移与顺序。多端连接按同一个 semantic_id 聚合，保留特征路径及顺序。对称绑定两端换位、[*] 与 [0..*]、简单不等式左右翻转及对称等式可归一化。连接端序有时可交换，此处保留差异以供复核。对限定作用域的书面不等式（`In <owner>, ...`），`match_demands` 仅在存在唯一、已施加（`assert`）且单位与作用域精确匹配的断言见证时升级为 `covered`（`scoped_assertion_witness`），未限定作用域的数值阈值保守降为 `unverifiable`。复杂逻辑、隐式位置参数、继承的有效值、改名、关系重构、单位换算和跨声明通用等价性仍需复核。

## 开发回放

各组独立统计。每次改动都核对候选和保留源码哈希，被拒后仍原样保留的轮次不计入变化。相同需求和前后两份源码哈希相同的记录在去重列只计一次。统计单位是改动，多个改动可来自同一道需求。

| 归档 | 轨迹 | 保留稿改动 | 同一范围内旧事实减少或替换 | 去重后触发 / 去重后改动 | 改后通过编译，其中有上述变化 | 改后通过但无一项需求检查可下结论 |
|---|---:|---:|---:|---:|---:|---:|
| 最新 H1 v3 部分归档 | 273 | 232 | 77 | 68 / 202 | 48 / 137 | 71 / 137 |
| controlled_v2 开发对照 | 870 | 893 | 306 | 215 / 644 | 208 / 552 | 290 / 552 |
| H3 补全 | 21 | 18 | 1 | 1 / 18 | 1 / 18 | 12 / 18 |

H1 v3 有 76 条轨迹带传输错误，保留错误发生前的可用步骤。该组仅用于检查机制，不能估计完整实验效果。232 次中 137 次从部分图到通过，92 次两端均为部分图，3 次仅有源码。与首稿比较，46 次还能看到相邻比较未显示的旧事实类别。controlled_v2 中相应为 106 次。这包括早前发生且一直保留的变化，不代表新发现了同等数量的错误。

两个编译修复归档的前态都没有完整有效图，因此需求检查没有可证实的满足转缺失或缺失转满足。H3 有 18 次有效到有效，当前检查也未检出这两类转换。不能从零检出推断零退化，也不能据此否认其他检查观察到的补全。

### 跨声明断言依赖追踪回放（shadow_v2）

各组仍独立统计。下表按相邻保留稿变动计次（同一次变动可含多条断言见证或弃权条目）。

| 归档 | 维持同一见证（`limit_same_witness`） | 新增可见见证（`limit_newly_observed`） | 原见证不再可见（`limit_no_longer_observed`） | 含弃权断言（`limit_unresolved`） |
|---|---:|---:|---:|---:|
| 最新 H1 v3 部分归档（232 次改动） | 14 | 0 | 0 | 64 |
| controlled_v2 开发对照（893 次改动） | 30 | 9 | 2 | 230 |
| H3 补全（18 次改动） | 2 | 1 | 0 | 8 |

- `controlled_v2` 的 2 次 `no_longer_observed` 均来自 `zhipu/glm-5.4` 的 `dev_src04_086` 第 3 轮（`raw_flat` 与 `no_content_guard`）：第 2 轮为部分图，限定名仅解析到 `SystemsOfUnits::...`，第 3 轮通过编译后补全外层包前缀 `MeasurementUnitsAndScalesFramework::SystemsOfUnits::...`，同时记有对应 `newly_observed` 且 `both_valid: false`。
- `H3` 的 1 次 `newly_observed` 来自 `hy4` 的 `dev_src04_018`（`valid -> valid`），补全轮新增 10 条可解析的带单位或符号比较断言。
- 38 对历史挑战样本（`--challenge`）全部可观测、零 `audit_error`，其中 `PAIR_003` 与 `PAIR_017`（均为 `partial -> partial`，`both_valid: false`）各新增 2 条 `require` 约束见证。
- 弃权主因集中在复合算术/逻辑谓词（`unsupported_predicate` / `compound_expression`）与未使用显式 `:>>` 的隐式位置参数绑定（`unmapped_argument`），体现了受限片段的保守边界。

### 为什么仍须复核

- H1 v3，qwen4-max，raw_flat，dev_src04_027 第 2 轮。MassLimit 定义第 109 行原有的 2500 kg 赋值被去掉，但 Vehicle5 新稿第 123 行仍给出 2500 kg，第 126 行把它传入约束。仅看 `fidelity_graph` 的旧赋值删除会误报阈值丢失；`shadow_v2` 在全部三条 `dev_src04_027` 轨迹（`raw_flat`、`staged_clustered`、`staged_unclustered`）中均通过 `Vehicle5::massLimit` 的显式重定义链路追溯出前后一致的 `Vehicle5::m <= 2500[kg]` 见证（`same_witness`，且主体签名保留 `eng.m + trans.m` 与 `ISQBase::MassValue`；因首轮为部分图记 `both_valid: false`）。
- 同一组 dev_src04_037 第 2 轮。多个显式重定义改为按位置连接，原需求、底盘需求和发动机需求仍出现在同一连接。需要核对端角色，不能按重定义次数裁决。
- H3 的 hy4 / dev_src04_007 将原 [1] 的两个端点改为 [0..1] 与 [0..*]，符合需求中的可选购物车和可重复选购商品。此处旧事实减少恰好伴随修正。
- 另以已完成的 H2b 开发材料 38 对作历史挑战，不读取评分，不并入上表。PAIR_008 有连接路径和重定义变化。PAIR_022 仅能从原稿第 79、80 行等标记发现顺序表达消失，部分图未提供原有效顺序边。PAIR_033 在第 40 行给同名动作增加了指向所属定义的类型关系。只找删除会漏掉这种新增。三处都需要结合需求判读。

## 复现与使用

在仓库根目录使用带后端依赖的 Python，设置 PYTHONPATH 包含仓库根、backend/src 与 research。运行以下命令。输出文件必须是新路径。

```powershell
$env:PYTHONPATH = "$PWD;$PWD/backend/src;$PWD/research"
& backend/.venv/Scripts/python.exe -B -m research.analysis.replay_fidelity --challenge --output ../review-new.json
& backend/.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider research/tests/test_fidelity.py research/tests/test_dependencies.py
```

默认回放已校验的三个开发归档。可选参数 --challenge 用本地 Pilot 0.63.1 重编译 38 对历史开发样本。新运行查 agent_audit.round_audits[].fidelity（`mode: "shadow_v2"`）。先核对 retained 和 retained_sha256，再按 anchors 查看 comparisons 下同一份前稿的差分（含 `graph_changes`、`projections` 与 `limit_changes`）及候选的 `limits`。回放文件的 cases[].adjacent.anchored_edits 包含行号和前后值，cases[].candidate_limits 与 cases[].adjacent.limit_changes 包含断言见证、支持行号与弃权原因。若出现 audit_error，应排查导出结构，不能当作无变化。

**进入验收逻辑前**，应按需求来源分组，从有告警、无告警和未知三类中独立抽样，先固定判据，再分别核算可判定率、误拒与漏放。优先检查使用位置仍有绑定、继承替代、关系重构、明确撤销及新增冲突。独立复核前不以结构变化次数设置拒绝阈值。
