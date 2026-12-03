# Gemini 网页版（Neon）外部 `SysMEval` 客观稳定评测操作手册

本手册对应工具脚本 [gemini_web_sysmeval.py](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/eval/gemini_web_sysmeval.py) 与选择器配置 [gemini_web_selectors.json](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/eval/gemini_web_selectors.json)，用于在论文主实验冻结后，以完全异源的第 7/8 家外部模型 **Gemini 网页版（Neon）** 客观、可复现、可审计地完成公开标准 `SysMEval-P / R / F1` 语义评测。

---

## 一、如何保证网页版评测的客观性与统计稳定性

1. **100% 沿用官方原文模板**：直接复用仓库内经 SHA-256 字节校验的官方 [sysm-eval-p.txt](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/eval/templates/sysm-eval-p.txt) 与 [sysm-eval-r.txt](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/eval/templates/sysm-eval-r.txt)，通过关键字参数绑定 `(reference_model, generated_model)`，彻底避免上游位置参数颠倒 Bug。
2. **严格盲化与零上下文污染**：
   - `pack` 阶段为每条任务生成加盐不可逆盲测 ID（`task_uid`），剥离全部模型名、方法名（`ThesisAgent` / `vanilla_gcr`）与轮次信息，并全局打散顺序（尽量避免同一题目的不同任务相邻）；
   - 执行阶段**每条任务强制新建空白/临时对话**，且建议在独立 Chrome Profile 中关闭 Gemini 个性化记忆与历史引用。
3. **只送编译有效模型 + 双分母确定性重算**：
   - 仅将 `valid == True` 的冻结输出送入网页队列（节省 ~40% 交互次数）；`valid == False` 自动写入 `invalid_zero_records.jsonl`，在 `score` 阶段于全集分母确定性计 `0.0`，同时披露 **Valid-Only** 与 **Full-Split** 两套分母及 `cmu_nonzero_f1_mean`。
   - **绝不信任网页模型自算的总分/F1**，全部由本地脚本校验 `Score: <num>/<denom>` 后精确重算。
4. **量化网页端非零温度波动（Test-Retest）+ 外部双锚定**：
   - `pack` 自动混入 `--retest-count 30` 组盲测重复对（`rep=1` vs `rep=2`），`score` 自动计算 `MAD`、`Exact Match`、`Pearson r`、`Spearman rho` 与 `ICC(A,1)`；
   - 建议同一 split 在 **24–48 小时连续时间窗**内完成，并配合固定参数 API 裁判（`hy4-flash` @ `max_tokens=32768, temp=0, stream=true`）抽样交叉复核以及双人人工 SEQUAL 盲审锚定；
   - 最终自动生成 `MANIFEST.sha256` 锁定全部队列、原始回复与汇总报告。
5. **合规与安全红线**：
   - 仅附着你本人已手动登录的可见 Chrome 窗口；一旦检测到登录跳转、人类验证/验证码或频率限制，脚本**立即暂停响铃并交由人工处理，绝不绕过任何验证**。

---

## 二、标准执行流程（Windows PowerShell）

所有命令均在仓库根目录 `C:\Users\gjy\Documents\ChatGPT\sysml\sysml-workspace` 执行，先设置一次环境变量：

```powershell
$env:PYTHONPATH = "backend/src"
```

### 第 1 步：`pack` 盲化打包

将待评的冻结结果 JSONL 一起打包（可同时传多个模型与方法，自动打散盲化）：

```powershell
.\backend\.venv\Scripts\python.exe -m research.eval.gemini_web_sysmeval pack `
  --split research/data/processed/split1_dev_diag.jsonl `
  --inputs `
    research/results/phase2_split1_diag/qwen4-max/vanilla_gcr.jsonl `
    research/results/phase3_thesis_agent/split1_dev_diag/full/qwen4-max/thesis_agent.jsonl `
  --out-dir research/results/sysmeval_neon_work `
  --retest-count 30 --seed 42
```

产出目录 `research/results/sysmeval_neon_work/` 内包含：
- `tasks_queue.jsonl`：纯盲测 Prompt 队列（供执行器消费）；
- `blind_manifest.json`：解盲映射表（评分结束前勿人工查看）；
- `invalid_zero_records.jsonl`：编译失败样本零分记录；
- `pack_meta.json`：打包统计与 SHA-256 摘要。

> **注意**：对封存的 `split1_dev_val`、`Split 2A`、`Split 2B` 打包时，必须在全部方法冻结后显式加 `--allow-blind-split`。

---

### 第 2 步：执行网页端评测（两条路任选其一，均支持断点续跑与分批人工点击继续）

#### 方案 A（推荐）：`run-cdp` 附着本机可见 Chrome（每批 25 条自动暂停）

1. **确认 Playwright 客户端已安装**（仅需 Python 客户端，无需下载 Chromium）：
   ```powershell
   uv pip install --python .\backend\.venv\Scripts\python.exe playwright
   ```
2. **用独立 Profile 启动你自己的 Chrome 并开启本地 CDP 端口**：
   ```powershell
   & "C:\Program Files\Google\Chrome\Application\chrome.exe" `
     --remote-debugging-port=9222 `
     --user-data-dir="$env:TEMP\chrome-neon-eval"
   ```
   在弹出的浏览器中手动登录 Google 账号、打开 `https://gemini.google.com/app`，**关闭个性化记忆/历史**并切换到 **Neon** 模型。
3. **先跑选择器校准（不发任何消息）**：
   ```powershell
   .\backend\.venv\Scripts\python.exe -m research.eval.gemini_web_sysmeval run-cdp `
     --work-dir research/results/sysmeval_neon_work --calibrate
   ```
   检查输出 JSON 中 `new_chat`、`prompt_input`、`send_button` 至少各有一条选择器计数 `> 0`。若 Google 网页改版导致选择器为 `0`，直接修改 [gemini_web_selectors.json](file:///C:/Users/gjy/Documents/ChatGPT/sysml/sysml-workspace/research/eval/gemini_web_selectors.json) 即可（无需改 Python 代码）。
4. **启动分批运行（每批 25 条自动暂停等你确认并按 Enter 继续）**：
   ```powershell
   .\backend\.venv\Scripts\python.exe -m research.eval.gemini_web_sysmeval run-cdp `
     --work-dir research/results/sysmeval_neon_work `
     --batch-size 25 --delay-min 8 --delay-max 15 `
     --ui-model-label "Gemini Web (Neon)"
   ```
   - 每完成 1 条立即校验 `Score: x/y` 并追加落盘到 `raw_responses.jsonl`（随时 `Ctrl+C` 或按 `q` 退出，下次运行自动跳过已完成任务）；
   - 每完成 `--batch-size`（默认 `25`）条响铃暂停，确认页面仍停留在 Neon 且状态正常后按 `Enter` 继续下一批；
   - 如遇验证/登录/限流立即暂停，你在浏览器手动处理完毕后按 `Enter` 重试当前题即可。

---

#### 方案 B（零风控备选）：`run-clipboard` 剪贴板助推器（同样每批 25 条暂停）

无需 Playwright、零 DOM 依赖，适合 30–100 条精准抽检或网页大改版时兜底：

```powershell
.\backend\.venv\Scripts\python.exe -m research.eval.gemini_web_sysmeval run-clipboard `
  --work-dir research/results/sysmeval_neon_work `
  --batch-size 25 --ui-model-label "Gemini Web (Neon)"
```
- 脚本自动将下一条 Prompt 写入剪贴板；
- 你在 Gemini 网页新建临时对话 → `Ctrl+V` 发送 → 等回答完毕后点击回答底部的 **Copy** 按钮；
- 脚本检测到剪贴板出现含合法 `Score: x/y` 的新回复后自动落盘并装填下一条（如需手工按 Enter 触发读取，追加 `--manual-confirm`）。

---

### 第 3 步：`score` 解盲聚合、Test-Retest 信度统计与跨裁判对齐

```powershell
.\backend\.venv\Scripts\python.exe -m research.eval.gemini_web_sysmeval score `
  --work-dir research/results/sysmeval_neon_work
```

若同时用固定参数 API 裁判（如 `hy4-flash` @ `max_tokens=32768, stream=true`）跑了同批抽样复核，可在命令末尾加上 `--cross-judge-json`：

```powershell
# 可选：用 hy4-flash 32K 跑同批抽样 API 交叉复核
.\backend\.venv\Scripts\python.exe -m research.eval.sysm_eval `
  --input-jsonl research/results/sysmeval_neon_work/cross_judge_pairs.jsonl `
  --output-json research/results/sysmeval_neon_work/hy4_flash_cross_judge.json `
  --judge-model hy4-flash --max-tokens 32768 --timeout 300 --stream --allow-api-calls

# 联合出最终报告与 MANIFEST.sha256
.\backend\.venv\Scripts\python.exe -m research.eval.gemini_web_sysmeval score `
  --work-dir research/results/sysmeval_neon_work `
  --cross-judge-json research/results/sysmeval_neon_work/hy4_flash_cross_judge.json
```

最终在 `work_dir` 下自动落盘：
- `SUMMARY_SYSMEVAL.json` / `SUMMARY_SYSMEVAL.md`（双分母主表 + Test-Retest 信度 + 跨裁判对齐）
- `MANIFEST.sha256`（全链路防篡改审计清单）
