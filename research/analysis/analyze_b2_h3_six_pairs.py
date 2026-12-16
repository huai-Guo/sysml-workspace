"""
B2 H3 Six-Pair Deep Audit Trace (H3V2_002, 004, 008, 009, 019, 021).

Offline, zero-API audit strictly following RESEARCH_PLAN.md B2 (H3):
  - Explains composite vs strict gain criteria on H3V2_004 and H3V2_008
  - Traces consensus regression/mixed mechanisms on H3V2_009, H3V2_019, and H3V2_021
  - Traces inter-rater disagreement on H3V2_002
  - Cross-references the newly decomposed B1 obligations_v2.csv IDs WITHOUT backfilling historical scores.

Outputs (default: research/results/phase3_thesis_agent/b2_h3_deep_trace/):
  - h3_six_pair_trace.json
  - H3_SIX_PAIR_AUDIT.md
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
H3_DIR = REPO_ROOT / "research/results/phase3_thesis_agent/h3_dual_blind_review"
H3_PAIRS_CSV = REPO_ROOT / "research/results/phase3_thesis_agent/two_track_review/evidence/h3_pairs.csv"
B1_CSV = REPO_ROOT / "research/results/phase3_thesis_agent/b1_obligations_v2/obligations_v2.csv"
B1_MAP_CSV = REPO_ROOT / "research/results/phase3_thesis_agent/b1_obligations_v2/obligations_v2_id_mapping.csv"
DEFAULT_OUT = REPO_ROOT / "research/results/phase3_thesis_agent/b2_h3_deep_trace"

TARGET_PAIRS = ("H3V2_004", "H3V2_008", "H3V2_009", "H3V2_019", "H3V2_021", "H3V2_002")
PAIR_FOCUS_GROUP = {
    "H3V2_004": "composite_vs_strict_gain_gap",
    "H3V2_008": "composite_vs_strict_gain_gap",
    "H3V2_009": "consensus_regression_or_mixed",
    "H3V2_019": "consensus_regression_or_mixed",
    "H3V2_021": "consensus_regression_or_mixed",
    "H3V2_002": "inter_rater_disagreement",
}


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def unblind_dim(val: str, before_letter: str, after_letter: str) -> str:
    if val == after_letter:
        return "AFTER_BETTER"
    if val == before_letter:
        return "BEFORE_BETTER"
    return val


def run_trace(out_dir: Path) -> None:
    unblind = load_json(H3_DIR / "unblinding_map_completed_h3.json")
    r_cg = {x["id"]: x for x in load_json(H3_DIR / "ratings_chatgpt.json")}
    r_gm = {x["id"]: x for x in load_json(H3_DIR / "ratings_gemini.json")}
    bank = load_json(H3_DIR / "ATOMIC_OBLIGATION_BANK_12REQS.json")

    with H3_PAIRS_CSV.open(encoding="utf-8") as f:
        h3_recheck = {row["pair"]: row for row in csv.DictReader(f)}

    b1_map: dict[tuple[str, str], dict[str, str]] = {}
    with B1_MAP_CSV.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            b1_map[(row["requirement"], row["original_id"])] = row

    traces: list[dict[str, Any]] = []
    for pid in TARGET_PAIRS:
        u = unblind[pid]
        req_id = u["sample_id"]
        after_l = u["candidate_letter"].upper()
        before_l = "B" if after_l == "A" else "A"
        bef_k = before_l.lower() + "_status"
        aft_k = after_l.lower() + "_status"
        cg = r_cg[pid]
        gm = r_gm[pid]
        rec = h3_recheck[pid]

        cg_obs = {o["obligation_id"]: o for o in cg["obligations"]}
        gm_obs = {o["obligation_id"]: o for o in gm["obligations"]}
        ob_details = []
        for ob_item in bank[req_id]:
            oid = ob_item["obligation_id"]
            co = cg_obs[oid]
            go = gm_obs[oid]
            cg_tr = f"{co[bef_k]}->{co[aft_k]}"
            gm_tr = f"{go[bef_k]}->{go[aft_k]}"
            m_info = b1_map.get((req_id, oid), {})
            ob_details.append(
                {
                    "original_id": oid,
                    "b1_mapping_status": m_info.get("mapping_status", ""),
                    "b1_new_ids": m_info.get("new_ids", "") or m_info.get("covered_by_note", ""),
                    "chatgpt_transition": cg_tr,
                    "gemini_transition": gm_tr,
                    "chatgpt_lines_before": co.get(before_l.lower() + "_lines", ""),
                    "chatgpt_lines_after": co.get(after_l.lower() + "_lines", ""),
                    "chatgpt_note": co.get("note", ""),
                    "gemini_lines_before": go.get(before_l.lower() + "_lines", ""),
                    "gemini_lines_after": go.get(after_l.lower() + "_lines", ""),
                    "gemini_note": go.get("note", ""),
                    "same_transition": cg_tr == gm_tr,
                }
            )

        dims_cg = {d: unblind_dim(cg[d], before_l, after_l) for d in ("elements", "relations", "constraints", "behavior")}
        dims_gm = {d: unblind_dim(gm[d], before_l, after_l) for d in ("elements", "relations", "constraints", "behavior")}

        traces.append(
            {
                "pair_id": pid,
                "focus_group": PAIR_FOCUS_GROUP[pid],
                "requirement": req_id,
                "model": u.get("model", ""),
                "accepted": bool(u["accepted"]),
                "before_letter": before_l,
                "after_letter": after_l,
                "recheck_flags": {
                    "composite": rec["composite"],
                    "strict": rec["strict"],
                    "mixed_or_worse": rec["mixed_or_worse"],
                    "common_gains": rec["common_gains"],
                    "common_losses": rec["common_losses"],
                },
                "dims_unblinded_chatgpt": dims_cg,
                "dims_unblinded_gemini": dims_gm,
                "chatgpt_evidence_excerpt": str(cg.get("evidence", "")).replace("\n", " ").strip()[:420],
                "gemini_evidence_excerpt": str(gm.get("evidence", "")).replace("\n", " ").strip()[:420],
                "obligations": ob_details,
            }
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "h3_six_pair_trace.json").write_text(
        json.dumps(traces, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    md = [
        "# B2 预查：H3 六个关键案例深度追溯（`004`、`008`、`009`、`019`、`021`、`002`）",
        "",
        "**日期**：2026-12-16 ｜ **证据基准**：`70a3f0b` ｜ **声明**：保留全部 21 对原始双评结果与同项敏感性复算，仅标注所涉 `B1 obligations_v2.csv` 新 ID，**不回填历史分数**。",
        "",
        "## 1. 总览对比",
        "",
        "| Pair ID | 需求 | 模型 | 关注类型 | `composite` | `strict` | `mixed_or_worse` | 共同增益旧 ID | 共同损失旧 ID | ChatGPT 四维 (解盲) | Gemini 四维 (解盲) |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for t in traces:
        dc = ", ".join(f"{k[0]}:{v}" for k, v in t["dims_unblinded_chatgpt"].items())
        dg = ", ".join(f"{k[0]}:{v}" for k, v in t["dims_unblinded_gemini"].items())
        rf = t["recheck_flags"]
        md.append(
            f"| `{t['pair_id']}` | `{t['requirement']}` | `{t['model']}` | `{t['focus_group']}` | "
            f"`{rf['composite']}` | `{rf['strict']}` | `{rf['mixed_or_worse']}` | "
            f"`{rf['common_gains'] or 'NONE'}` | `{rf['common_losses'] or 'NONE'}` | {dc} | {dg} |"
        )

    md += ["", "## 2. 分组逐案溯源与 B1 新义务映射", ""]
    for t in traces:
        md.append(f"### {t['pair_id']}（`{t['requirement']}` · `{t['model']}` · `{t['focus_group']}`）")
        md.append("")
        md.append(
            f"- **解盲方向**：`before={t['before_letter']}` → `after={t['after_letter']}` ｜ `accepted={t['accepted']}` ｜ "
            f"`composite={t['recheck_flags']['composite']}` / `strict={t['recheck_flags']['strict']}` / `mixed_or_worse={t['recheck_flags']['mixed_or_worse']}`"
        )
        md.append(f"- **ChatGPT 四维**：`{t['dims_unblinded_chatgpt']}`")
        md.append(f"- **Gemini 四维**：`{t['dims_unblinded_gemini']}`")
        md.append(f"- **ChatGPT 总体证据**：{t['chatgpt_evidence_excerpt']}")
        md.append(f"- **Gemini 总体证据**：{t['gemini_evidence_excerpt']}")
        md.append("")
        non_trivial = [
            o for o in t["obligations"]
            if not (o["chatgpt_transition"] == "covered->covered" and o["gemini_transition"] == "covered->covered")
        ]
        if non_trivial:
            md.append("| 旧 ID | B1 v2 映射 | ChatGPT 转移 | Gemini 转移 | 分歧/变化要点（双评摘要） |")
            md.append("|---|---|---|---|---|")
            for o in non_trivial:
                cg_n = o["chatgpt_note"].replace("\n", " ")[:120]
                gm_n = o["gemini_note"].replace("\n", " ")[:120]
                md.append(
                    f"| `{o['original_id']}` | `{o['b1_mapping_status']}` (`{o['b1_new_ids']}`) | "
                    f"`{o['chatgpt_transition']}` | `{o['gemini_transition']}` | "
                    f"**CG**: {cg_n}；**GM**: {gm_n} |"
                )
        else:
            md.append(f"*全部 {len(t['obligations'])} 条旧义务在双方评委处均为 `covered->covered`；本对差异仅体现在四维评分（`constraints: AFTER_BETTER`）。*")
        md.append("")

    md += [
        "## 3. 六案核心结论与对 B1/B2 的直接印证",
        "",
        "1. **为何 `H3V2_004` 与 `H3V2_008` 出现 `composite=True` 但 `strict=False`（13/21 vs 11/21 差异来源）**：",
        "   - **`H3V2_004`（`dev_src05_092`）**：全部 7 条旧义务在双评处原本均已 `covered->covered`，D4 补全仅将 L267 `forceLoopClosed` 与 L472 `assemblyMass` 由非断言 `constraint` 升级为 `assert constraint`；双方据此一致给出 `constraints: AFTER_BETTER`，但因旧义务表无 `missing->covered` 跃迁而被 `strict` 排除（且 `assemblyMass` 属未在书面需求中显式要求的附加约束，说明严格同项口径能过滤此类“附加规范化”增益）。",
        "   - **`H3V2_008`（`dev_src04_018`）**：双方同样将同一处 `assert constraint` 补全评为 `constraints: AFTER_BETTER` 且零损失，但 ChatGPT 将该 `missing->covered` 记在总述 `OB_01`、Gemini 记在细项 `OB_03`，导致同项交集为空！这**直接印证了 B1 剔除 `OB_01` 纯总述项、拆分为单行单判定原子义务的必要性**。",
        "2. **三例共识退化/混杂（`009`、`019`、`021`）**：",
        "   - `H3V2_009`（`dev_src04_007`）：纯退化（`elements` 与 `relations` 双评一致 `BEFORE_BETTER`）。D4 补全破坏了 BinaryConnection 连接端多重性合规性（对应 B1 新拆分 `OB_03b..OB_05k`）。",
        "   - `H3V2_019` 与 `H3V2_021`（`dev_src04_083`）：混杂变化（双评 `behavior: mixed`）。D4 补全补上了外层 `terminate` 动作（`OB_06` 增益），却同时清空/破坏了分支 1 的 `InternalTerminationStep` 或缺乏 `merge` 节点（`OB_04` 损失），直接印证“新增与损失必须分开统计、不可用净增益抵消”。",
        "3. **评审分歧（`H3V2_002`）**：",
        "   - `dev_src04_018`（`hy4`）揭示了机械将 `constraint` 转为 `assert constraint` 的隐藏风险：ChatGPT 发现 L595 断言 `wheelXAxisRotation == 1.5707963267948966` 与 L013 绑定值 `1.570796326794896550` 在实数精确算术下存在 `5e-17` 偏差从而导致 `OB_04` 不可满足（`covered->missing`、`constraints: mixed`）；而 Gemini 将其视为浮点精度冗余校验并将 `OB_01`/`OB_03` 判为增益（`constraints: AFTER_BETTER`）。在 B1 `v2.0-draft` 中 `OB_03`/`OB_04` 已按单个几何约束拆分为 `OB_03a..03d` 与 `OB_04a..04h`，且数值精度偏差可独立标为 `unknown` 交专家裁决。",
    ]
    (out_dir / "H3_SIX_PAIR_AUDIT.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(f"B2 H3 6-pair trace complete -> {out_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    run_trace(parser.parse_args().out)
