# Coder 2 independent annotation instructions

Use only the three files in this packet. Do not view the parent directory or Coder 1 outputs.
This is an independent human rating; no second LLM should fill it. Preserve all 30 IDs.
Read the requirement, exact reference, all generated rounds and neutral compiler probes.
Write one primary code and a semicolon-separated all-code set with primary first.
Order competing roots by C1.1 > C1.2 > C2.1 > C2.2 > C2.3 > C3.1 > C3.2 > C3.3 > C3.4 > C4.1 > C4.2 > C4.3.
Use three observation groups: C1-C4 compilation, S1.1-S1.4 requirement omissions, and separate RPA-Del/RPA-Reg process screens (internal S2/S3).
S0.1 (source-covered) and S1.5 (pending) are independent audit statuses, not defect categories. S1.3 includes missing constraints, objectives, temporal coupling and traceability.
Do not label unresolved downstream errors as independent roots without source/counterfactual evidence.
Low topology F1 alone does not prove omission: use S1.5 when a concrete missing requirement is unconfirmed.
S2/S3 are metric/source-screen labels. Explain whether genuine semantic degradation is established.
Use notes for uncertainty. Local Pilot 0.63.1 may be used for minimal counterfactuals; do not call external LLM APIs.
Save a completed copy as CODER2_FILLED.csv. Never overwrite IDs or de-anonymize model/baseline.
The coordinator joins ratings with a private key outside this packet and computes agreement; no answers are imputed.
This packet is 24 compilation cases plus 6 semantic/repair cases: 20% of the 150 sampled cases, excluding the extra GCR census.

## Frozen codebook (no Coder 1 case assignments)

### C1.1 — 输出截断或空输出

Definition: Empty extraction or explicit output-budget truncation; never invent continuation.
Include: Empty extraction or explicit output-budget truncation; never invent continuation.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: Empty extraction or explicit output-budget truncation; never invent continuation.

### C1.2 — 具体语法与关键字错误

Definition: Concrete syntax, missing import visibility, keyword or malformed expression blocking parse.
Include: Concrete syntax, missing import visibility, keyword or malformed expression blocking parse.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: Concrete syntax, missing import visibility, keyword or malformed expression blocking parse.

### C2.1 — 缺失标准库导入

Definition: A symbol empirically present in pinned 0.63.1 resolves after a valid targeted import.
Include: A symbol empirically present in pinned 0.63.1 resolves after a valid targeted import.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: A symbol empirically present in pinned 0.63.1 resolves after a valid targeted import.

### C2.2 — 作用域与访问路径错误

Definition: An existing model element is inaccessible due to namespace, visibility or general feature path.
Include: An existing model element is inaccessible due to namespace, visibility or general feature path.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: An existing model element is inaccessible due to namespace, visibility or general feature path.

### C2.3 — 符号名称或库版本不匹配

Definition: Unavailable pinned library symbol, misspelling or incompatible dialect name; not missing import.
Include: Unavailable pinned library symbol, misspelling or incompatible dialect name; not missing import.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: Unavailable pinned library symbol, misspelling or incompatible dialect name; not missing import.

### C3.1 — 元类或定义/使用错配

Definition: Incompatible metaclass in type position or usage substituted for definition, including missing new.
Include: Incompatible metaclass in type position or usage substituted for definition, including missing new.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: Incompatible metaclass in type position or usage substituted for definition, including missing new.

### C3.2 — 固定绑定值与可覆盖默认值冲突

Definition: A fixed parent binding is overridden without an overridable default.
Include: A fixed parent binding is overridden without an overridable default.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: A fixed parent binding is overridden without an overridable default.

### C3.3 — 特化、重定义或成员约束冲突

Definition: Specialization/redefinition direction, constantness or member constraints violated.
Include: Specialization/redefinition direction, constantness or member constraints violated.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: Specialization/redefinition direction, constantness or member constraints violated.

### C3.4 — 个体定义基数约束

Definition: An individual usage lacks exactly one individual definition; retained separately from C3.1.
Include: An individual usage lacks exactly one individual definition; retained separately from C3.1.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: An individual usage lacks exactly one individual definition; retained separately from C3.1.

### C4.1 — 连接或接口端点元数与共轭错误

Definition: Connector/interface end arity or conjugation contract violated.
Include: Connector/interface end arity or conjugation contract violated.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: Connector/interface end arity or conjugation contract violated.

### C4.2 — 流端点特征路径未具体化

Definition: Flow endpoints must designate concrete transferred features; separate from general scope paths.
Include: Flow endpoints must designate concrete transferred features; separate from general scope paths.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: Flow endpoints must designate concrete transferred features; separate from general scope paths.

### C4.3 — 行为、分析与需求契约违规

Definition: Behavior/case/requirement statement operands or subject roles violate a contract.
Include: Behavior/case/requirement statement operands or subject roles violate a contract.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: Behavior/case/requirement statement operands or subject roles violate a contract.

### S1.1 — 接口或数据流遗漏

Definition: A written interface or data-flow obligation is missing or weakened.
Include: A written interface or data-flow obligation is missing or weakened.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: A written interface or data-flow obligation is missing or weakened.

### S1.2 — 行为顺序或状态迁移遗漏

Definition: A written sequencing or state-transition obligation is missing; empirical only if observed.
Include: A written sequencing or state-transition obligation is missing; empirical only if observed.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: A written sequencing or state-transition obligation is missing; empirical only if observed.

### S1.3 — 约束、目标或追溯遗漏

Definition: A written constraint, objective, temporal coupling or traceability obligation is missing.
Include: A written constraint, objective, temporal coupling or traceability obligation is missing.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: A written constraint, objective, temporal coupling or traceability obligation is missing.

### S1.4 — 结构主体或共享引用缺失

Definition: A required structure or shared identity reference is absent.
Include: A required structure or shared identity reference is absent.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: A required structure or shared identity reference is absent.

### S0.1 — 书面需求已有源码覆盖

Definition: Written obligations have auditable source anchors; not formal equivalence.
Include: Written obligations have auditable source anchors; not formal equivalence.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: Written obligations have auditable source anchors; not formal equivalence.

### S1.5 — 待裁定筛查状态

Definition: Pending review only; low topology scores alone cannot establish omission.
Include: Pending review only; low topology scores alone cannot establish omission.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: Pending review only; low topology scores alone cannot establish omission.

### S2 — RPA-Del 删减通过筛查信号

Definition: Invalid first round, valid last round, fewer final compiler entities; screening only.
Include: Invalid first round, valid last round, fewer final compiler entities; screening only.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: Invalid first round, valid last round, fewer final compiler entities; screening only.

### S3 — RPA-Reg 跨块诊断回归信号

Definition: Previously zero-error named nonpackage block gains errors; parser recovery may confound.
Include: Previously zero-error named nonpackage block gains errors; parser recovery may confound.
Exclude: Respect the four frozen boundary rules and independent surviving evidence after syntax repair.
Signals: Diagnostics are evidence leads, not standalone root labels.
Generic example: Previously zero-error named nonpackage block gains errors; parser recovery may confound.
