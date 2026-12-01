"""Idempotently fill only the Phase 3 empirical section from audited artifacts."""

from __future__ import annotations

import json
import re

from rq1_common import OUT, ROOT


def main():
    s = json.loads((OUT / "RQ1_TAXONOMY_SUMMARY.json").read_text(encoding="utf-8"))
    t = json.loads((OUT / "CAUSAL_TRIAGE_REPORT.json").read_text(encoding="utf-8"))[
        "independent_single_round"
    ]
    v = s["verification"]
    g = s["axis2_gcr"]
    units = s["annotation_units"]
    sem = s["silent_semantic_adjudication"]
    path = ROOT / "research/docs/PHASE3_DESIGN_SPEC.md"
    front, rest = path.read_text(encoding="utf-8").split("## 第二部分：", 1)
    front = front.replace(
        "第一部分实证计数待新三固定快照 RQ1 重分析回填",
        "第一部分已回填三固定快照 RQ1 重分析实证计数",
    )
    front = front.replace(
        "旧混合模型数据与早期 RQ1 产物已清空 $\\rightarrow$ 基于 3 固定单快照模型重做干净 RQ1 分析",
        "基于 3 固定单快照模型完成 RQ1 离线重分析；120 条编码、30 条书面需求裁定与 225 条 GCR 全量筛查",
    )
    front = front.replace(
        "（待新池重算并前瞻封存回填）",
        "（60/30/30 真正前瞻逐批封存；详见 BATCH_n_OPEN/SEAL.json）",
    )
    lines = []
    for line in front.splitlines():
        code = re.search(r"\*\*(C[1-4]\.[1-4])\*\*", line)
        if code and line.startswith("|"):
            c = code[1]
            cells = line.split("|")
            cells[-3] = f" {s['axis1']['primary'].get(c, 0)} "
            cells[-2] = f" {s['axis1']['all_label_mentions'].get(c, 0)} "
            line = "|".join(cells)
        for c in ("S1.1", "S1.2", "S1.3", "S1.4", "S0.1", "S1.5"):
            if f"**{c}**" in line and line.startswith("|"):
                count = (
                    s["requirement_omission_counts"].get(c, 0)
                    if c.startswith("S1.") and c != "S1.5"
                    else s["independent_audit_status_counts"].get(c, 0)
                )
                cells = line.split("|")
                cells[-2] = f" {count} "
                line = "|".join(cells)
        if "**S1.2**" in line:
            line = line.replace(
                "*(预设编码说明保留；若本批抽样仍未观察到，则不纳入实证分类计数，亦不据此宣称理论完备)*",
                f"本批观察到 {s['requirement_omission_counts'].get('S1.2', 0)} 例；逐条书面义务与源码锚点见 SILENT_SEMANTIC_ADJUDICATIONS.json",
            )
        if "**RPA-Del**" in line:
            cells = line.split("|")
            cells[-2] = (
                f" {g['saved_delete_to_pass']} / {g['denominator']}；与 RPA-Reg 重叠 {g['overlap']} 条；{units['gcr_unique']} 条并集均已做相邻源码审计 "
            )
            line = "|".join(cells)
        if "**RPA-Reg**" in line:
            cells = line.split("|")
            cells[-2] = (
                f" {g['saved_cross_block_regression']} / {g['denominator']}；{g['regression_screens_reproduced_by_local_scope_replay']} / {g['saved_cross_block_regression']} 在本地块级诊断回放中复现；仍属信号 "
            )
            line = "|".join(cells)
        if line.startswith("| 本地编译器反事实回放"):
            cells = line.split("|")
            cells[1] = (
                f" 本地反事实回放：{v['counterfactual_replayed_cases']} 条干预、{v['full_local_repair_passes']} 条完整源码通过、{v['unresolved_complete_source_interventions']} 条仍未修复 "
            )
            line = "|".join(cells)
        if line.startswith("| 源码锚点与 Pilot 复验"):
            cells = line.split("|")
            cells[1] = (
                f" 源码锚点与 Pilot 复验（{sem['reviewed']}/30 有效；{sem['confirmed_requirement_gaps']} 条书面缺口、{sem['source_covered_screen_negatives']} 条源码覆盖；S1.5=0） "
            )
            line = "|".join(cells)
        lines.append(line)
    front = "\n".join(lines) + "\n"
    front = front.replace(
        "（待新池重算回填）", "（已逐项完成源码锚点核对与 Pilot 0.63.1 编译复验）"
    )
    comparison = next(r for r in s["raw_vs_label_comparison"] if r["code"] == "C1.2")
    total_raw = sum(
        r["raw_error_load_in_primary_coded_cases"] for r in s["raw_vs_label_comparison"]
    )
    stats = (
        f"候选根因总赋码 **{sum(s['axis1']['all_label_mentions'].values())} 次**，含 `C1.2` 标签 "
        f"**{s['axis1']['all_label_mentions']['C1.2']}/120（{s['axis1']['all_label_mentions']['C1.2'] / 120:.1%}）**；"
        f"首要编码为 `C1.2` 案例承载原始错误诊断 **{comparison['raw_error_load_in_primary_coded_cases']}/{total_raw}（{comparison['raw_error_load_share']:.1%}）**"
    )
    front = re.sub(
        r"候选根因总赋码(?:次数、含.*?重算后填入| \*\*.*?\*\*；首要编码.*?\*\*.*?\*\*)",
        lambda _: stats,
        front,
    )
    motivation = (
        f"单轮定向补库探针 **{t['probed_units']} 条**、直接通过 **{t['instant_fixes']}/{t['probed_units']}**，"
        f"与单轮语法阻塞 **{t['syntax_blocked']}/{t['failed_units']} 条失败轨迹**（单轮池共 {t['units']} 条）"
    )
    front = re.sub(
        r"单轮定向补库探针(?:命中数、.*?重算回填）| \*\*.*?（单轮池共 \d+ 条）)",
        lambda _: motivation,
        front,
    )
    note = (
        f"本次共有 **{units['all_unique']} 条去重标注轨迹**（120 显性、30 低拓扑、{units['gcr_unique']} GCR 筛查并集，低拓扑与 GCR 重叠 {units['silent_gcr_overlap']} 条）。"
        f"语义遗漏多标签计数为 {dict(s['requirement_omission_counts'])}，分布在 {sem['confirmed_requirement_gaps']} 条轨迹上；独立审核状态 S0.1={sem['source_covered_screen_negatives']}、S1.5=0。\n\n"
        "批次封存后的标准库质量复核另记录于 `POSTSEAL_SYMBOL_REVIEW.json`：`size` 和 `forAll` 在本地库真实存在，3 条初始候选赋码由 C2.3 更正为 C2.1。封存文件保持原样，最终统计使用更正后的标签；类别定义和前 60/90 条的已观测类别集合均未改变。\n\n"
        f"{v['full_local_repair_passes']} 条通过仅表明所记录局部干预的编译可行性；{v['unresolved_complete_source_interventions']} 条失败干预及一个样本的 Pilot 退出码 2 均保留。"
        f"另有 {v['empty_output_cases']} 条空输出、{v['truncated_nonempty_outputs']} 条非空截断输出、{v['truncated_prefix_compiler_passes']} 条截断前缀通过。"
        "120 条均标记 `root_set_exhaustively_verified=false`、`repair_minimality_proven=false`。前 60、90、120 条已观测类别数均为 12，仅为描述性覆盖。Coder 1 为 Agent 源码审阅；独立人类 Coder 2 尚未返回评分，经验 κ 未计算。\n\n"
    )
    front = re.sub(r"\n本次共有 \*\*.*?(?=### 1.2)", "\n", front, flags=re.DOTALL)
    front = front.replace(
        "### 1.2 易重叠边界与首要编码规则", note + "### 1.2 易重叠边界与首要编码规则"
    )
    assert "待新池重算" not in front and "待新三固定快照池重算" not in front
    path.write_text(front + "## 第二部分：" + rest, encoding="utf-8")


if __name__ == "__main__":
    main()
