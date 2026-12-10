# ThesisAgent v2 Stage B 12 题开发试跑审计报告

- **日期**：2026-12-08
- **代码快照**：`research/thesis-agent` @ `d4b7804`（`ablation=full`，`max_tokens=65536`，`stream=true`，`RequestBudget(4)`）
- **试跑目录**：`research/results/phase3_thesis_agent/stage_b_smoke/split1_dev_diag/full/`
- **传输错误 / 截断**：DeepSeek `0 / 0`，GLM `0 / 0`（全部 24 条轨迹 100% 完整返回，`0` 截断）

---

## 一、同 12 题配对汇总（`ThesisAgent v2` vs `vanilla_gcr`）

| 模型 | 方法 | `CSR@1` | `CSR@4` | `AnyTrunc%` | `Regress%` | `Del2Pass%` | `Ent-F1` | 均值耗时 | 平均请求数 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`dashscope/deepseek-v4.1-flash`** | `vanilla_gcr`（旧 12 题） | 2/12 (16.7%) | 7/12 (58.3%) | 0.0% | 3/12 (25.0%) | 1/12 (8.3%) | 0.3429 | 271.0s | — |
| **`dashscope/deepseek-v4.1-flash`** | **`ThesisAgent v2 (full)`** | **8/12 (66.7%)** | **10/12 (83.3%)** | **0.0%** | **0/12 (0.0%)** | **0/12 (0.0%)** | **0.4674** | **159.5s** | `1.42` (`17/12`) |
| **`zhipu/glm-5.4`** | `vanilla_gcr`（旧 12 题） | 1/12 (8.3%) | 7/12 (58.3%) | 4/12 (33.3%) | 4/12 (33.3%) | 5/12 (41.7%) | 0.3132 | 1,551.2s | — |
| **`zhipu/glm-5.4`** | **`ThesisAgent v2 (full)`** | **3/12 (25.0%)** | **6/12 (50.0%)** | **0.0%** | **2/12 (16.7%)** | **2/12 (16.7%)** | 0.2801 | **635.7s** | `2.42` (`29/12`) |

> 注：GLM 在 `dev_src04_004`（旧基线极端删减 `stmt_delta=-290`）上转为第 2 轮干净通过（`del=False`, `Ent-F1=0.460`）；GLM 仍标 `del=True` 的 2 题仅微幅实体变动（`dev_src04_053`: `entity_delta=-3`, `Ent-F1=0.804`；`dev_src04_084`: `entity_delta=-1`）。

---

## 二、协议遵循率、回退/拒绝与预算审计

1. **M4 局部补丁协议遵循率（`<<<BLOCK Qualified::Name>>> ... <<<END>>>`）**：
   - 全 24 轨迹共 4 次实际发起 `scoped_patch_ready` 的 Path C 调用（均在 GLM 上：`dev_src04_017` 3 次、`dev_src04_053` 1 次）：
     - **`explicit_block_patch` 遵循率 = `4 / 4`（100.0%）**；
     - `full_file_auto_spliced` 回退 = **`0`**；`malformed_patch` / `patch_target_out_of_scope` / `unauthorized_sibling_declaration` = **`0`**；
     - `dev_src04_053` 经 1 次显式局部块补丁直接编译通过（`R2 -> compiled_valid`，`Ent-F1 = 0.804`）；`dev_src04_017` R2 降错、R3/R4 因无进展被守卫干净拒收并保留 R2 态（`block_audit.newly_reporting_blocks = []`）。
2. **预算与早停审计**：
   - 全部 24 条轨迹严格满足 `llm_http_attempts_total <= 4`（DeepSeek 均值 `1.42` 次、GLM 均值 `2.42` 次）；
   - DeepSeek 在旧 `vanilla_gcr` 失败的 5 道题（`017`、`030`、`043`、`046`、`094`）上全部通过；双模型旧基线均失败的 `dev_src05_094` 在 DeepSeek（`4.9s`）与 GLM（`39.2s`）上均**首轮直通**。

---

## 三、Stage B 发现的 1 项核心实现短板（需先修再进 Stage C）

**全部 3 例早停（`ambiguous_authorization_scope_retained`，均还有 2–3 次未用预算）指向同一根因**：
- **`DeepSeek / dev_src04_007`**（仅用 1/4 次请求早停）：4 条语义报错全部位于 **`connection def`** 块内；
- **`GLM / dev_src04_007`**（R2 清语法后用 2/4 次请求早停）：5 条语义报错全部位于 **`connection def`** 块内；
- **`GLM / dev_src04_030`**（R2 清语法后用 2/4 次请求早停）：7 条语义报错全部位于 **`metadata def`** 与 **`enum def`** 块内。

**代码定位**：[backend/src/sysml_workspace/parser/ast_blocks.py](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/backend/src/sysml_workspace/parser/ast_blocks.py#L36-L61) 的 `_REJECT_PREFIX_RE` 误拒了 `connection def` / `flow def`，且 `_HEADER_PATTERNS` 缺少 `connection def`、`interface def`、`allocation def`、`flow def`、`enum def`、`metadata def`、`calc def`、`analysis def`、`case def`、`use case def`、`occurrence def`、`concern def`、`view def`、`viewpoint def`、`rendering def` 等 OMG SysML v2 标准声明块——不仅导致 Stage B 这 3 例白白放弃 2–3 次修复机会，也是 Stage A 1,024 回放中 `105/214` 个 Path C 前态被标成 `unscoped_diagnostics_present` 的主要原因。

**建议校准动作（Stage B 修订 -> 冻结进 Stage C）**：
1. 补全 [ast_blocks.py](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/backend/src/sysml_workspace/parser/ast_blocks.py) 的标准 SysML v2 声明块头表，并收窄 `_REJECT_PREFIX_RE`（绝不误拒 `connection def` / `flow def` / `interface def`）；
2. 重跑 1,024 历史前态回放确认 `fallback_ambiguous_scope` 比例大幅下降、不变量仍 `0` 失败；
3. 仅重跑受影响的 2 题（`dev_src04_007`、`dev_src04_030`）核验修复效果并归档修订记录，随后正式锁定进入 **Stage C（4 模型共享首稿机制对照 H1–H3）**。
