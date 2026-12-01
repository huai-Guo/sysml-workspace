# RQ1 frozen codebook

Three prospective batch seals; definitions are prespecified; observed coverage is reported separately.

Coder 1 is an agent source reviewer, not an independent human panel. C1 > C2 > C3 > C4 is a study priority convention, not a compiler-stage theorem.

## C1.1 输出截断或空输出

Empty extraction or explicit output-budget truncation; never invent continuation.

## C1.2 具体语法与关键字错误

Concrete syntax, missing import visibility, keyword or malformed expression blocking parse.

## C2.1 缺失标准库导入

A symbol empirically present in pinned 0.63.1 resolves after a valid targeted import.

## C2.2 作用域与访问路径错误

An existing model element is inaccessible due to namespace, visibility or general feature path.

## C2.3 符号名称或库版本不匹配

Unavailable pinned library symbol, misspelling or incompatible dialect name; not missing import.

## C3.1 元类或定义/使用错配

Incompatible metaclass in type position or usage substituted for definition, including missing new.

## C3.2 固定绑定值与可覆盖默认值冲突

A fixed parent binding is overridden without an overridable default.

## C3.3 特化、重定义或成员约束冲突

Specialization/redefinition direction, constantness or member constraints violated.

## C3.4 个体定义基数约束

An individual usage lacks exactly one individual definition; retained separately from C3.1.

## C4.1 连接或接口端点元数与共轭错误

Connector/interface end arity or conjugation contract violated.

## C4.2 流端点特征路径未具体化

Flow endpoints must designate concrete transferred features; separate from general scope paths.

## C4.3 行为、分析与需求契约违规

Behavior/case/requirement statement operands or subject roles violate a contract.

## S1.1 接口或数据流遗漏

A written interface or data-flow obligation is missing or weakened.

## S1.2 行为顺序或状态迁移遗漏

A written sequencing or state-transition obligation is missing; empirical only if observed.

## S1.3 约束、目标或追溯遗漏

A written constraint, objective, temporal coupling or traceability obligation is missing.

## S1.4 结构主体或共享引用缺失

A required structure or shared identity reference is absent.

## S0.1 书面需求已有源码覆盖

Written obligations have auditable source anchors; not formal equivalence.

## S1.5 待裁定筛查状态

Pending review only; low topology scores alone cannot establish omission.

## S2 RPA-Del 删减通过筛查信号

Invalid first round, valid last round, fewer final compiler entities; screening only.

## S3 RPA-Reg 跨块诊断回归信号

Previously zero-error named nonpackage block gains errors; parser recovery may confound.
