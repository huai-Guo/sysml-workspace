# Claude 闭卷独立盲评操作提示词（H2b 38 题 + H3 21 题）

请以严格闭卷（Closed-Book）专家评委身份，独立完成 SysML v2 盲评任务。

【严格隔离规则（务必遵守）】
1. 只能读取以下两个目录中的 `.txt` 文件，绝对禁止读取、搜索或访问任何其他目录、Git 仓库、报告、脚本、其他模型回复或密钥文件，也禁止联网搜索：
   - 任务 A（剩余 34 题，005~038）：`C:\Users\gjy\Documents\ChatGPT\sysml\review-local\claude_blind_sandbox\h2b_38\prompts_claude`
   - 任务 B（全部 21 题，001~021）：`C:\Users\gjy\Documents\ChatGPT\sysml\review-local\claude_blind_sandbox\h3_21\prompts_claude`
2. 逐题严格按每个 `.txt` 文件内的评判标准与 JSON schema 输出，直接将每题对应的合法 JSON 文件写入对应输出目录（UTF-8 无 BOM，文件名与题号一致，例如 `CLAUDE_H2B_005.json`、`CLAUDE_H3_001.json`）：
   - 任务 A 输出目录：`C:\Users\gjy\Documents\ChatGPT\sysml\review-local\claude_blind_sandbox\h2b_38\responses_claude`
   - 任务 B 输出目录：`C:\Users\gjy\Documents\ChatGPT\sysml\review-local\claude_blind_sandbox\h3_21\responses_claude`
3. 每题必须逐字核验候选 A 与候选 B 的 `~~~sysml` 代码块（注意保持 `*` 字符原样，完成 `canary_readback`），所有结论必须给出精确 `L###` 行号证据；注释/`doc` 不能替代正式 SysML v2 声明、关系、约束或行为；合法等价重构允许，禁止用一项收益抵消另一项损失（此优彼劣一律标 `mixed`）。
4. 切勿猜测前后顺序或以长度评判。为避免上下文过长影响质量，建议每次处理 5~8 题并及时写入对应 `.json` 文件，全部完成后汇报总题数与 JSON 校验状态（不要输出任何猜测性推断）。

请先从任务 A 的 `CLAUDE_H2B_005.txt` ~ `CLAUDE_H2B_038.txt` 开始（`001`~`004` 已完成无需重做），完成后继续任务 B 的 `CLAUDE_H3_001.txt` ~ `CLAUDE_H3_021.txt`。
