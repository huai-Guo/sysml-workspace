# 第七章：SysML Workbench 共享建模服务接口规范与集成验收

**日期**：2026-12-16 ｜ **对应计划**：[RESEARCH_PLAN.md](../../RESEARCH_PLAN.md) 任务 D ｜ **实现路径**：[shared_service.py](../../backend/src/sysml_workspace/agent/shared_service.py)

> **工程落地与科研评测边界**：软件端通过统一共享服务 `SharedModelingService` 执行验证后的 `ThesisAgent` 策略（`controlled_v2_unclustered`），同时保留原有 `build_sysml_graph` 作为 `legacy_graph` 对照路径。**全部评测参考模型（`reference.sysml_source`）与外部语义裁判严格隔离在科研侧，绝不进入软件运行时接口。**

---

## 一、系统总体架构图

```mermaid
flowchart TD
    CLI["CLI 入口 (__main__.py)"] --> SVC["SharedModelingService.execute()"]
    LOCAL["本地执行器 (LocalExecutor)"] --> SVC
    WORKER["队列 Worker (Worker + MeteredGateway)"] --> SVC

    SVC --> GUARD["前置守卫: 乐观版本冲突 / 取消 / 超时"]
    GUARD -->|strategy = legacy_graph| LEG["原流程对照: build_sysml_graph"]
    GUARD -->|strategy = thesis_agent_v2| ADAPTER["Gateway -> EvalClient 桥接器"]

    ADAPTER --> AGENT["ThesisAgent (controlled_v2_unclustered, ref_model=None)"]
    AGENT --> PILOT["OMG SysML v2 Pilot 0.63.1 (--daemon)"]
    LEG --> PILOT

    AGENT --> OUT["ModelingServiceOutput (保留稿/首通稿/诊断/决策/语义证据/停止原因)"]
    LEG --> OUT
    OUT -->|valid 且 render_diagram=True| SVG["SimpleHierarchicalLayout + render_svg()"]
```

---

## 二、统一执行与回滚时序图

```mermaid
sequenceDiagram
    participant Caller as CLI / LocalExecutor / Worker
    participant Svc as SharedModelingService
    participant Agent as ThesisAgent (ref_model=None)
    participant GW as ModelGateway
    participant Pilot as OMG Pilot 0.63.1
    participant SVG as render_svg

    Caller->>Svc: ModelingServiceInput (task, requirement, base_sysml, expected_sha256, max_requests=4)
    Svc->>Svc: 检查版本哈希 & cancel_event
    alt 版本冲突或已取消
        Svc-->>Caller: run_status=version_conflict/cancelled (request_count=0)
    else 正常执行 (timeout 保护内)
        Svc->>Agent: run_thesis_agent_sample(ref_model=None)
        loop Round 1..max_requests (<=4 实际请求)
            Agent->>GW: ModelRequest (预算扣减 + 取消复查)
            GW-->>Agent: ModelResponse
            Agent->>Pilot: validate(candidate_source)
            Pilot-->>Agent: SysMLValidationResult (diagnostics + semantic_model)
            Agent->>Agent: M5 验收或回滚 (保留首次通过稿与最优保留稿)
        end
        Agent-->>Svc: 保留稿 + 首次通过稿 + 决策序列 + 义务审计证据 + 停止原因
        opt valid 且 render_diagram=True
            Svc->>SVG: render_svg(semantic_model)
            SVG-->>Svc: SVG 图形刷新结果
        end
        Svc-->>Caller: ModelingServiceOutput
    end
```

---

## 三、统一输入 / 输出接口说明

### 3.1 `ModelingServiceInput`（零参考模型）

| 字段 | 类型 | 含义 |
|---|---|---|
| `task_type` | `generate \| revise \| repair \| validate` | 任务类型；`revise`/`repair` 必传 `base_sysml` |
| `requirement` | `str` | 自然语言书面需求 |
| `base_sysml` | `str` | 可选已有底模源码（修改/校验场景） |
| `strategy` | `legacy_graph \| thesis_agent_v2` | 执行策略；默认保留 `legacy_graph` 作对照 |
| `config_preset` | `str` | 策略预设，默认 `controlled_v2_unclustered` |
| `max_requests` | `int` | 实际出站模型请求硬上限（默认 `4`） |
| `timeout_seconds` | `float` | 端到端任务超时上限（秒） |
| `expected_base_version_sha256` | `str \| None` | 乐观并发版本指纹；不匹配则零调用返回 `version_conflict` |
| `render_diagram` | `bool` | 编译通过后是否触发 `SimpleHierarchicalLayout` + SVG 刷新 |

### 3.2 `ModelingServiceOutput`

| 字段 | 类型 | 含义 |
|---|---|---|
| `retained_source` / `retained_sha256` | `str` | 最终保留稿及其 SHA-256 |
| `first_valid_source` / `first_valid_sha256` | `str \| None` | 首次编译通过稿及其 SHA-256（与 D4 补全后保留稿并列审计） |
| `valid` / `run_status` | `bool` / `str` | 最终编译态及状态（`succeeded`/`invalid`/`timeout`/`cancelled`/`version_conflict`） |
| `diagnostics` | `list[dict]` | 保留稿的 Pilot `0.63.1` 诊断明细 |
| `decision_sequence` | `list[dict]` | 逐轮路由、接受/拒绝与决定原因（完整审计回放） |
| `semantic_evidence` | `dict` | `obligations`、`audit_findings` 与 `semantic_model` |
| `stop_reason` / `request_count` | `str` / `int` | 停止原因与实际消耗请求次数（严格 $\le$ 预算） |
| `diagram` | `dict \| None` | 编译有效且启用渲染时返回的最新 SVG 图形数据 |

---

## 四、集成一致性与异常韧性测试记录

自动化验收测试见 [test_d_shared_service_parity.py](../tests/test_d_shared_service_parity.py)（固定响应脚本 + 真实 Pilot `0.63.1`）：

| 验证项 | 测试用例 | 核验断言 |
|---|---|---|
| **三入口一致性** | `test_shared_service_cli_local_worker_replay_parity_and_diagram_refresh` | CLI / `LocalExecutor` / `Worker` 回放相同输入后，`retained_sha256`、`first_valid_sha256`、`decision_sequence`、`request_count`、`stop_reason` **100% 逐字段一致** |
| **图形刷新** | 同上（`render_diagram=True`） | 编译通过后成功渲染含 `<svg` 的视图输出 |
| **原流程对照保留** | `test_shared_service_legacy_control_and_resilience_guards` | `strategy="legacy_graph"` 完整走通 `build_sysml_graph` |
| **版本冲突保护** | 同上 | `expected_base_version_sha256` 失配时返回 `version_conflict` 且 `request_count=0` |
| **取消保护** | 同上 | `cancel_event` 置位后立即返回 `cancelled` 且零出站请求 |
| **超时保护** | 同上 | 超出 `timeout_seconds` 返回 `timeout` 且保留原底模 |
| **错误回滚** | 同上 | D4 补全产出语法错误候选时拒绝并回滚，`retained_sha256 == first_valid_sha256` 且维持 `valid=True` |

---

## 五、界面展示用的两个可回放开发案例

1. **案例 A（编译通过但存在隐蔽绑定剥离告警——支撑源码差异 + 诊断 + 成员告警展示）**：`dev_src04_024`（`JohnIndividualExample`，`qwen4-max`，`3b48b3ba -> 90551c9f`）。
   - **展示要点**：源码差异面板高亮 `requirement usExactlyOnePresident { subject us = unitedStates; }` 折叠为分号语句；诊断面板显示 Pilot 错误由 `6 -> 0`；需求证据面板同步标出 `member_loss` / 绑定剥离线索，提示工程师复核主体绑定而不可盲信“0 错误”。
2. **案例 B（编译通过后 D4 语义补全与回滚保护——支撑首次通过稿 vs 保留稿配对展示）**：`dev_src04_059`（时间快照与时间片 `snapshot s` / `timeslice t`，见回放测试 `DemoTemporal`）。
   - **展示要点**：第 1 轮已编译通过（`first_valid_sha256`），语义证据面板检出 `temporal_portion_degraded_to_occurrence` 缺失；第 2 轮 D4 补全若成功升级为 `snapshot s; timeslice t;` 则保留新稿并刷新 SVG 视图，若破坏语法则自动回滚至 `first_valid_source` 并在决策序列中标明拒绝原因。
