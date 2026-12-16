"""Reproducible H2b dual-blind evaluation aggregator, unblinder, and Pilot-AST cross-check.

Strictly operates on the completed 38-pair H2b external dual-blind packet
(ChatGPT + Gemini, closed-book blind A/B review). Never touches H3 or any sealed split.
"""
from __future__ import annotations

import asyncio
import csv
import hashlib
import json
import re
import tarfile
from collections import Counter, defaultdict
from pathlib import Path

from research.analysis import rq1_isolation  # noqa: F401
from research.analysis.paired_review import DIMS, agreement, read_ratings
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned
from research.thesis_agent.retention import anchor_change, compare_evidence
from research.thesis_agent.scope_guard import build_candidate_snapshot
from sysml_workspace.parser import PilotSubprocessValidator

REPO_ROOT = Path(__file__).resolve().parents[2]
H2B_DIR = REPO_ROOT / "research" / "results" / "phase3_thesis_agent" / "h2b_dual_blind_review"
LINE_PREFIX_RE = re.compile(r"^L\d+\s?", flags=re.MULTILINE)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_lf_normalized(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def _cohen_kappa_from_pairs(pairs: list[tuple[str, str]]) -> tuple[float, float | None]:
    n = len(pairs)
    if n == 0:
        return 0.0, None
    a = Counter(x for x, _ in pairs)
    b = Counter(y for _, y in pairs)
    po = sum(1 for x, y in pairs if x == y) / n
    pe = sum(a[k] * b[k] for k in a) / (n * n)
    kappa = (po - pe) / (1.0 - pe) if pe < 1.0 else None
    return po, kappa


def parse_blind_pair_text(text: str) -> tuple[str, str, str]:
    """Split a blind reviewer packet into (requirement, code_A, code_B)."""
    m_a = re.search(r"(?m)^## A\s*$", text)
    m_b = re.search(r"(?m)^## B\s*$", text)
    if not m_a or not m_b or m_b.start() <= m_a.end():
        raise ValueError("Malformed blind pair packet: missing ## A / ## B sections")
    req = text[: m_a.start()].strip()
    raw_a = text[m_a.end() : m_b.start()].strip("\r\n")
    raw_b = text[m_b.end() :].strip("\r\n")
    code_a = LINE_PREFIX_RE.sub("", raw_a).strip("\r\n")
    code_b = LINE_PREFIX_RE.sub("", raw_b).strip("\r\n")
    return req, code_a, code_b


def load_blind_pairs(archive_path: Path) -> dict[str, tuple[str, str, str]]:
    out: dict[str, tuple[str, str, str]] = {}
    with tarfile.open(archive_path, "r:xz") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            name = Path(member.name).name
            if not (name.startswith("PAIR_") and name.endswith(".txt")):
                continue
            pid = Path(name).stem
            fobj = tf.extractfile(member)
            assert fobj is not None
            raw = fobj.read().decode("utf-8-sig")
            out[pid] = parse_blind_pair_text(raw)
    return out


def map_label(label: str, cand_letter: str) -> str:
    if label == cand_letter:
        return "candidate_after"
    if label in ("A", "B"):
        return "baseline_before"
    return label  # equal, mixed, unknown, NA


async def run_pilot_ast_crosscheck(
    pairs: dict[str, tuple[str, str, str]],
    unblind_map: dict[str, dict],
) -> dict[str, dict]:
    """Compile before & after with pinned Pilot 0.63.1 and run Step-3 clause_change_audit."""
    validator = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=90)
    results: dict[str, dict] = {}
    cache: dict[str, object] = {}

    async def compile_cached(code: str):
        digest = hashlib.sha256(code.encode("utf-8")).hexdigest()
        if digest not in cache:
            val = await compile_pinned(validator, code)
            cache[digest] = build_candidate_snapshot(
                round_idx=1, source=code, extracted_ok=True, truncated=False, val_result=val
            )
        return cache[digest]

    try:
        await validator.warmup()
        for pid in sorted(unblind_map.keys()):
            req, code_a, code_b = pairs[pid]
            cand_letter = unblind_map[pid]["candidate"]
            before_code = code_b if cand_letter == "A" else code_a
            after_code = code_a if cand_letter == "A" else code_b
            st_before = await compile_cached(before_code)
            st_after = await compile_cached(after_code)
            ev = compare_evidence(req, st_before, st_after)
            anc = anchor_change(req, st_before, st_after)

            # Split container vs non-container losses/at_risk/gains
            def _split_keys(keys: list[str], side: str) -> dict[str, int]:
                cont = sum(1 for k in keys if ev[side][k]["projection"] == "named_container")
                non_cont = len(keys) - cont
                return {"total": len(keys), "container": cont, "non_container": non_cont}

            before_covered = [k for k, v in ev["before"].items() if v["status"] == "covered"]
            after_covered = [k for k, v in ev["after"].items() if v["status"] == "covered"]
            before_unver = [k for k, v in ev["before"].items() if v["status"] == "unverifiable"]
            after_unver = [k for k, v in ev["after"].items() if v["status"] == "unverifiable"]
            results[pid] = {
                "before_valid": bool(st_before.valid),
                "after_valid": bool(st_after.valid),
                "before_syntax_errors": int(st_before.syntax_errors),
                "after_syntax_errors": int(st_after.syntax_errors),
                "before_semantic_errors": int(st_before.semantic_errors),
                "after_semantic_errors": int(st_after.semantic_errors),
                "before_covered": _split_keys(before_covered, "before"),
                "after_covered": _split_keys(after_covered, "after"),
                "before_unverifiable_count": len(before_unver),
                "after_unverifiable_count": len(after_unver),
                "loss": _split_keys(ev["loss"], "before"),
                "at_risk": _split_keys(ev["at_risk"], "before"),
                "gain": _split_keys(ev["gain"], "after"),
                "preserved": _split_keys(ev["preserved"], "before"),
                "anchor_changed_count": len(anc["changed"]),
                "anchor_changed_names": sorted(anc["changed"].keys()),
            }
    finally:
        await validator.aclose()
    return results


def build_markdown(report: dict) -> str:
    lines: list[str] = []
    lines.append("# H2b 外部异构大模型平行盲评与 Pilot-AST 交叉核验报告（首轮原始留痕）")
    lines.append("")
    lines.append("> **方法学口径与已知交付异常声明**：")
    lines.append("> 1. 本次评测为**两个异构 Web 大模型对匿名 A/B 材料的平行评审**（Rater 1: ChatGPT Web；Rater 2: Gemini Web，按闭卷规程执行，但过程独立性无外部服务端签名留痕），**明确区别于人类双评**。")
    lines.append("> 2. 样本集合为 `stage_c_controls`（原报告 1,357 候选；当前可回放 1,356、符合抽样条件 1,351、含 1,002 个独特文本三元组）的**分层抽样**（`N=38`：`trigger=2`、`decrease=12`、`masked=12`、`no_count_warning=12`）。**不可将 38 对的未加权比例外推为总体发生率、总漏检率或误拒率**。")
    n_gm_ast = report["asterisk_consistency_summary"]["gemini_contradiction_count"]
    n_cg_ast = report["asterisk_consistency_summary"]["chatgpt_contradiction_count"]
    n_cons_ast = report["asterisk_consistency_summary"]["overlap_with_10_broad_consensus_reg"]
    lines.append(
        f"> 3. **已知星号证据矛盾（首轮保留、不静默改写）**：仓库内自动筛查（`ASTERISK_CONSISTENCY_CHECK.json`）命中 Gemini 评分证据 **{n_gm_ast}/38 对**，经逐行复核存在字符证据差异（声称缺少星号或引用了缺星号的 `::;`、`[0..]`、`[1..]`、`doc / ... /`，而归档盲包源码中对应星号实际完整存在；其中 {n_cons_ast} 对落在 10 对宽口径共识提示内；ChatGPT 为自动筛查 {n_cg_ast}/38 零命中，不能单独保证其证据无误）。该字符级矛盾疑与评审材料交付或网页端渲染有关，仓库内未保存外部网页端实际收件快照，故尚不能唯一归因。本报告**完整保留首轮原始评分不删改**；首轮结果仅作案例发现，不用于门禁校准，后续须在带字符回读金丝雀的纯文本 `.txt` 无损交付链下重新验证。"
    )
    lines.append("> 4. H3 盲评数据包与映射表保持完全未触碰与密封状态。")
    lines.append("")
    lines.append("## 1. 复现与校验指纹（原始字节 & 规范化 LF SHA-256）")
    lines.append("")
    lines.append("| 证据文件 | 原始字节 SHA-256 (前16位) | 规范化 LF SHA-256 (前16位) |")
    lines.append("|---|---|---|")
    for name, digests in report["artifact_sha256"].items():
        lines.append(f"| `{name}` | `{digests['raw'][:16]}` | `{digests['lf'][:16]}` |")
    lines.append("")
    lines.append("复现盲评一致性命令（零外部依赖）：")
    lines.append("```bash")
    lines.append("python research/analysis/paired_review.py \\")
    lines.append("  research/results/phase3_thesis_agent/h2b_dual_blind_review/blind_template_ids.csv \\")
    lines.append("  research/results/phase3_thesis_agent/h2b_dual_blind_review/ratings_chatgpt.csv \\")
    lines.append("  research/results/phase3_thesis_agent/h2b_dual_blind_review/ratings_gemini.csv")
    lines.append("```")
    lines.append("")
    lines.append("## 2. 双评一致性与分歧分解（N = 38 对 / 152 维度判定）")
    lines.append("")
    lines.append("| 维度 | 6 标签严格一致率 | 盲态 A/B κ | 解盲前/后 κ | 合并 `equal/NA` 后相同率 | ChatGPT 分布 (解盲后) | Gemini 分布 (解盲后) |")
    lines.append("|---|---:|---:|---:|---:|---|---|")
    for d in DIMS:
        v = report["per_dimension_unblinded"][d]
        nc = report["neutral_collapsed_agreement"][d]
        cg_s = ", ".join(f"{k}:{val}" for k, val in sorted(v["chatgpt"].items()))
        gm_s = ", ".join(f"{k}:{val}" for k, val in sorted(v["gemini"].items()))
        lines.append(
            f"| `{d}` | {v['agreement']*100:.1f}% ({round(v['agreement']*38)}/38) | "
            f"**{v['blind_ab_kappa']:.3f}** | **{v['unblinded_before_after_kappa']:.3f}** | "
            f"{nc['rate']*100:.1f}% ({nc['n_match']}/38) | {cg_s} | {gm_s} |"
        )
    lines.append("")
    dt = report["disagreement_taxonomy"]
    lines.append(
        f"- **明确方向对决的反向冲突**：全部 152 格中双方均明确选择 A 或 B 的共 `{report['both_directional_cells']}` 格，其中反向冲突 **1 格（`PAIR_019` `behavior`，占明确方向格 `1/{report['both_directional_cells']}`、占全部 `1/152 = 0.66%`）**。"
    )
    lines.append(
        f"- **其余分歧类型**：`directional_vs_equal_or_NA={dt.get('directional_vs_equal_or_NA', 0)}`，"
        f"`equal_vs_NA={dt.get('equal_vs_NA', 0)}`，"
        f"`mixed_vs_other={dt.get('mixed_vs_other', 0)}`，"
        f"`unknown_vs_other={dt.get('unknown_vs_other', 0)}`。"
    )
    lines.append("")
    lines.append("## 3. 按 H2b 分层解盲统计")
    lines.append("")
    lines.append("> 口径定义：**宽口径潜在损失（any-reg）** = 至少 1 维评为 `baseline_before` 或 `mixed`；**严格方向退化（strict-reg）** = 至少 1 维评为 `baseline_before`；**双评明确无退化（clean-no-reg）** = 双方四维均无 `baseline_before`、`mixed` 且无 `unknown`（含 `unknown` 的对如 `PAIR_020` 单列）。注：`trigger` 层 2 例均来自同一需求 `dev_src04_010`，且仅 `PAIR_008`（宽口径 `mixed`）实际翻转了验收决定。")
    lines.append("")
    lines.append("| 分层 (`stratum`) | 分层定义 | N | 双方报改进 | 双方宽口径退化 (含 mixed) | 双方严格退化 | 任一报退化 | 双方无退化 (不含 unknown) | 含 unknown 未报退化 |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    defs = {
        "trigger": "`content_deletion_guard` 触发（均来自 `dev_src04_010`，仅 1 例翻转决定）",
        "decrease": "存在家族计数下降且总语句数下降（未触守卫）",
        "masked": "存在家族计数下降但总语句数未降（增删抵消）",
        "no_count_warning": "无指定家族计数下降（不含 `package`/`import_alias`/`other_stmt`）",
    }
    for st in ("trigger", "decrease", "masked", "no_count_warning"):
        v = report["by_stratum"][st]
        n = v["n"]
        lines.append(
            f"| `{st}` | {defs[st]} | {n} | "
            f"{v['both_raters_improvement_pairs']} ({v['both_raters_improvement_pairs']/n*100:.1f}%) | "
            f"**{v['both_raters_regression_pairs']} ({v['both_raters_regression_pairs']/n*100:.1f}%)** | "
            f"{v['both_raters_strict_regression_pairs']} ({v['both_raters_strict_regression_pairs']/n*100:.1f}%) | "
            f"{v['any_rater_regression_pairs']} ({v['any_rater_regression_pairs']/n*100:.1f}%) | "
            f"**{v['both_raters_clean_no_regression_pairs']} ({v['both_raters_clean_no_regression_pairs']/n*100:.1f}%)** | "
            f"{v['unknown_without_regression_pairs']} |"
        )
    lines.append("")
    lines.append("## 4. Step 3 确定性 Pilot-AST 语义条款审计（`clause_change_audit`）在 38 对上的交叉核验")
    lines.append("")
    ast_sum = report["pilot_ast_crosscheck_summary"]
    lines.append(f"- Pilot 固定版本：`{ast_sum['pilot_version']}`")
    lines.append(
        f"- 38 对中，修改前/后 Pilot 编译通过数：改前 `{ast_sum['before_valid_pairs']}/38`，改后 `{ast_sum['after_valid_pairs']}/38`；"
        f"改前可判定义务 `{ast_sum['before_covered_obligations']}` / 不可判定 `{ast_sum['before_unverifiable_obligations']}`，"
        f"改后可判定义务 `{ast_sum['after_covered_obligations']}`（分布于 `{ast_sum['after_pairs_with_covered']}` 对）/ 不可判定 `{ast_sum['after_unverifiable_obligations']}`。"
    )
    lines.append(
        f"- `clause_change_audit` 检出确定性 `loss / at_risk / gain`：`{ast_sum['pairs_with_loss']} / {ast_sum['pairs_with_at_risk']} / {ast_sum['pairs_with_gain']}`；"
        f"`anchor_change` 名称线索变动对数：`{ast_sum['pairs_with_anchor_change']}/38`（宽口径双评退化组 `{ast_sum['consensus_reg_with_anchor_change']}/10` vs 其余 `{ast_sum['pairs_with_anchor_change'] - ast_sum['consensus_reg_with_anchor_change']}/28`）。"
    )
    lines.append("")
    lines.append("### 机制解释（不可评价边界，非精度/召回率证据）")
    lines.append("")
    lines.append(
        "1. **不可评价原因**：在本批编译前修复候选中，由于前稿全部未通过编译（`before_valid = 0/38`，前稿全部 218 项义务记录为 `unverifiable`），缺少可判定的改前语义义务状态，确定性条款变化（`loss`/`gain`/`at_risk`）在本批**不可评价**；这里的零检出**不能**解释为精度、召回率或误报率证据。"
    )
    lines.append(
        "2. **适用阶段分工**：`clause_change_audit` 需双端有效且同义务/同投影可判定，因此其主适用场景是 **`valid -> valid` 阶段（如 H3/D4 编译后语义精修）**；而在编译前修复阶段（H2b），分层样本提示旧计数守卫存在结构性语义盲区，需要与无损交付链复验及人工/独立真值结合分析。"
    )
    lines.append(
        "3. **转绿样本残余风险**：在 17 对由非法转绿（`after_valid = True`）的候选对中，首轮评审有 2 对（`PAIR_010`、`PAIR_015`）双方提示潜在损失、1 对（`PAIR_013`）单方提示；基于局部 AST 的 `anchor_change` 可作人工复核线索，但不足以充当自动拒绝门槛。"
    )
    lines.append("")
    lines.append("## 5. 逐对完整解盲台账（38/38）")
    lines.append("")
    lines.append("| ID | Stratum | Model | Sample | R | Arm | Guard On / Off | ChatGPT (E/R/C/B) | Gemini (E/R/C/B) | 共识回归 | AST loss/risk/gain/anc |")
    lines.append("|---|---|---|---|---:|---|---|---|---|---|---|")
    short = {
        "candidate_after": "After",
        "baseline_before": "Before",
        "equal": "=",
        "mixed": "Mix",
        "unknown": "Unk",
        "NA": "NA",
    }
    for row in report["pair_level"]:
        cg_s = "/".join(short[row["chatgpt"][d]] for d in DIMS)
        gm_s = "/".join(short[row["gemini"][d]] for d in DIMS)
        ast = row["pilot_ast"]
        ast_s = f"{ast['loss']['total']}/{ast['at_risk']['total']}/{ast['gain']['total']}/{ast['anchor_changed_count']}"
        reg_tag = "BOTH" if (row["cg_has_reg"] and row["gm_has_reg"]) else ("ONE" if (row["cg_has_reg"] or row["gm_has_reg"]) else "NO")
        lines.append(
            f"| {row['id']} | `{row['stratum']}` | `{row['model']}` | `{row['sample']}` | {row['round']} | "
            f"`{row['arm']}` | `{row['on']}` / `{row['off']}` | `{cg_s}` | `{gm_s}` | {reg_tag} | `{ast_s}` |"
        )
    lines.append("")
    return "\n".join(lines) + "\n"


def main() -> None:
    tpl_path = H2B_DIR / "blind_template_ids.csv"
    cg_path = H2B_DIR / "ratings_chatgpt.csv"
    gm_path = H2B_DIR / "ratings_gemini.csv"
    key_path = H2B_DIR / "unblinding_map_completed_h2b.json"
    arc_path = H2B_DIR / "blind_pairs_h2b.tar.xz"

    with tpl_path.open(encoding="utf-8-sig", newline="") as f:
        expected_ids = [r["id"] for r in csv.DictReader(f)]
    unblind_map = json.loads(key_path.read_text(encoding="utf-8"))
    if set(expected_ids) != set(unblind_map.keys()):
        raise ValueError("Template IDs do not match unblinding map keys")

    cg = read_ratings(cg_path)
    gm = read_ratings(gm_path)
    agr = agreement(cg, gm, expected_ids)

    # Save exact paired_review.py agreement JSON
    agr_json = {
        dim: {
            "n": v["n"],
            "agreement": v["agreement"],
            "kappa": v["kappa"],
            "left": dict(v["left"]),
            "right": dict(v["right"]),
            "disagreements": v["disagreements"],
        }
        for dim, v in agr.items()
    }
    (H2B_DIR / "AGREEMENT_CHATGPT_VS_GEMINI.json").write_text(
        json.dumps(agr_json, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    pairs = load_blind_pairs(arc_path)
    # Deterministic in-repo asterisk-evidence consistency check (reproducible directly from Git)
    ast_claim_re = re.compile(
        r"(missing\s+(?:wildcard|unbounded|['\"]?\*['\"]?|asterisk)|"
        r"omit\s+(?:wildcard\s+)?['\"]?\*['\"]?|"
        r"\*\s*strip|stripped|::;|\[0\.\.\]|\[1\.\.\]|doc\s+/\s)",
        re.IGNORECASE,
    )
    asterisk_check_rows = []
    for pid in sorted(expected_ids):
        _req, code_a, code_b = pairs[pid]
        has_wild = ("::*" in code_a) or ("::*" in code_b)
        has_mult = bool(re.search(r"\[\d+\.\.\*\]", code_a + "\n" + code_b))
        has_doc = ("/*" in code_a) or ("/*" in code_b)
        gm_ev = str(gm[pid].get("evidence") or "")
        cg_ev = str(cg[pid].get("evidence") or "")
        gm_flag = bool(ast_claim_re.search(gm_ev)) and (has_wild or has_mult or has_doc)
        cg_flag = bool(ast_claim_re.search(cg_ev)) and (has_wild or has_mult or has_doc)
        if gm_flag or cg_flag:
            asterisk_check_rows.append({
                "id": pid,
                "gemini_mentions_missing_asterisk": gm_flag,
                "chatgpt_mentions_missing_asterisk": cg_flag,
                "archive_has_wildcard_import": has_wild,
                "archive_has_unbounded_mult": has_mult,
                "archive_has_block_comment": has_doc,
            })
    (H2B_DIR / "ASTERISK_CONSISTENCY_CHECK.json").write_text(
        json.dumps(
            {
                "n_pairs_checked": len(expected_ids),
                "gemini_contradiction_pairs": [r["id"] for r in asterisk_check_rows if r["gemini_mentions_missing_asterisk"]],
                "chatgpt_contradiction_pairs": [r["id"] for r in asterisk_check_rows if r["chatgpt_mentions_missing_asterisk"]],
                "rows": asterisk_check_rows,
            },
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )
    ast_by_pid = asyncio.run(run_pilot_ast_crosscheck(pairs, unblind_map))

    disagree_types: Counter = Counter()
    opposite_conflicts = []
    per_dim_unblind = {}
    dir_agree = {}

    both_directional_cells = 0
    for d in DIMS:
        cg_c, gm_c, both_c = Counter(), Counter(), Counter()
        unblind_pairs: list[tuple[str, str]] = []
        for pid in sorted(expected_ids):
            cl = unblind_map[pid]["candidate"]
            u_cg = map_label(cg[pid][d], cl)
            u_gm = map_label(gm[pid][d], cl)
            unblind_pairs.append((u_cg, u_gm))
            if u_cg in {"candidate_after", "baseline_before"} and u_gm in {"candidate_after", "baseline_before"}:
                both_directional_cells += 1
            cg_c[u_cg] += 1
            gm_c[u_gm] += 1
            if u_cg == u_gm:
                both_c[u_cg] += 1
            else:
                pset = {u_cg, u_gm}
                if pset == {"candidate_after", "baseline_before"}:
                    disagree_types["opposite_direction"] += 1
                    opposite_conflicts.append({
                        "id": pid,
                        "dim": d,
                        "stratum": unblind_map[pid]["stratum"],
                        "sample": unblind_map[pid]["sample"],
                        "model": unblind_map[pid]["model"],
                        "arm": unblind_map[pid]["arm"],
                        "round": unblind_map[pid]["round"],
                        "chatgpt": u_cg,
                        "gemini": u_gm,
                    })
                elif pset == {"equal", "NA"}:
                    disagree_types["equal_vs_NA"] += 1
                elif "unknown" in pset:
                    disagree_types["unknown_vs_other"] += 1
                elif "mixed" in pset:
                    disagree_types["mixed_vs_other"] += 1
                elif "equal" in pset or "NA" in pset:
                    disagree_types["directional_vs_equal_or_NA"] += 1
                else:
                    disagree_types["other"] += 1
        _u_po, u_kappa = _cohen_kappa_from_pairs(unblind_pairs)
        per_dim_unblind[d] = {
            "agreement": round(agr[d]["agreement"], 6),
            "blind_ab_kappa": round(agr[d]["kappa"], 6) if agr[d]["kappa"] is not None else None,
            "unblinded_before_after_kappa": round(u_kappa, 6) if u_kappa is not None else None,
            "chatgpt": dict(cg_c),
            "gemini": dict(gm_c),
            "exact_consensus": dict(both_c),
        }
        norm = lambda v: "neutral" if v in ("equal", "NA") else v
        n_match = sum(
            norm(map_label(cg[pid][d], unblind_map[pid]["candidate"]))
            == norm(map_label(gm[pid][d], unblind_map[pid]["candidate"]))
            for pid in expected_ids
        )
        dir_agree[d] = {"n_match": n_match, "rate": round(n_match / len(expected_ids), 6)}

    stratum_summary = defaultdict(lambda: {
        "n": 0,
        "both_raters_improvement_pairs": 0,
        "any_rater_improvement_pairs": 0,
        "both_raters_regression_pairs": 0,
        "both_raters_strict_regression_pairs": 0,
        "any_rater_regression_pairs": 0,
        "any_rater_strict_regression_pairs": 0,
        "both_raters_no_regression_pairs": 0,
        "both_raters_clean_no_regression_pairs": 0,
        "unknown_without_regression_pairs": 0,
        "chatgpt": {d: Counter() for d in DIMS},
        "gemini": {d: Counter() for d in DIMS},
        "both_agree": {d: Counter() for d in DIMS},
    })

    pair_rows = []
    for pid in sorted(expected_ids):
        meta = unblind_map[pid]
        st = meta["stratum"]
        cl = meta["candidate"]
        srec = stratum_summary[st]
        srec["n"] += 1
        cg_u = {d: map_label(cg[pid][d], cl) for d in DIMS}
        gm_u = {d: map_label(gm[pid][d], cl) for d in DIMS}
        for d in DIMS:
            srec["chatgpt"][d][cg_u[d]] += 1
            srec["gemini"][d][gm_u[d]] += 1
            if cg_u[d] == gm_u[d]:
                srec["both_agree"][d][cg_u[d]] += 1

        cg_reg = any(v in ("baseline_before", "mixed") for v in cg_u.values())
        gm_reg = any(v in ("baseline_before", "mixed") for v in gm_u.values())
        cg_sreg = any(v == "baseline_before" for v in cg_u.values())
        gm_sreg = any(v == "baseline_before" for v in gm_u.values())
        cg_imp = any(v == "candidate_after" for v in cg_u.values())
        gm_imp = any(v == "candidate_after" for v in gm_u.values())

        if cg_imp and gm_imp:
            srec["both_raters_improvement_pairs"] += 1
        if cg_imp or gm_imp:
            srec["any_rater_improvement_pairs"] += 1
        if cg_reg and gm_reg:
            srec["both_raters_regression_pairs"] += 1
        if cg_sreg and gm_sreg:
            srec["both_raters_strict_regression_pairs"] += 1
        if cg_reg or gm_reg:
            srec["any_rater_regression_pairs"] += 1
        if cg_sreg or gm_sreg:
            srec["any_rater_strict_regression_pairs"] += 1
        has_unknown = any(v == "unknown" for v in cg_u.values()) or any(v == "unknown" for v in gm_u.values())
        if (not cg_reg) and (not gm_reg):
            srec["both_raters_no_regression_pairs"] += 1
            if has_unknown:
                srec["unknown_without_regression_pairs"] += 1
            else:
                srec["both_raters_clean_no_regression_pairs"] += 1

        pair_rows.append({
            "id": pid,
            "stratum": st,
            "sample": meta["sample"],
            "model": meta["model"],
            "arm": meta["arm"],
            "round": meta["round"],
            "on": meta["on"],
            "off": meta["off"],
            "candidate_letter": cl,
            "chatgpt": cg_u,
            "gemini": gm_u,
            "cg_has_reg": cg_reg,
            "gm_has_reg": gm_reg,
            "cg_strict_reg": cg_sreg,
            "gm_strict_reg": gm_sreg,
            "cg_has_imp": cg_imp,
            "gm_has_imp": gm_imp,
            "pilot_ast": ast_by_pid[pid],
        })

    stratum_out = {}
    for st, rec in sorted(stratum_summary.items()):
        stratum_out[st] = {
            "n": rec["n"],
            "both_raters_improvement_pairs": rec["both_raters_improvement_pairs"],
            "any_rater_improvement_pairs": rec["any_rater_improvement_pairs"],
            "both_raters_regression_pairs": rec["both_raters_regression_pairs"],
            "both_raters_strict_regression_pairs": rec["both_raters_strict_regression_pairs"],
            "any_rater_regression_pairs": rec["any_rater_regression_pairs"],
            "any_rater_strict_regression_pairs": rec["any_rater_strict_regression_pairs"],
            "both_raters_no_regression_pairs": rec["both_raters_no_regression_pairs"],
            "both_raters_clean_no_regression_pairs": rec["both_raters_clean_no_regression_pairs"],
            "unknown_without_regression_pairs": rec["unknown_without_regression_pairs"],
            "chatgpt": {d: dict(rec["chatgpt"][d]) for d in DIMS},
            "gemini": {d: dict(rec["gemini"][d]) for d in DIMS},
            "both_agree": {d: dict(rec["both_agree"][d]) for d in DIMS},
        }

    cons_reg = [r for r in pair_rows if r["cg_has_reg"] and r["gm_has_reg"]]
    cons_noreg = [r for r in pair_rows if (not r["cg_has_reg"]) and (not r["gm_has_reg"])]
    ast_sum = {
        "pilot_version": "0.63.1",
        "before_valid_pairs": sum(1 for r in pair_rows if r["pilot_ast"]["before_valid"]),
        "after_valid_pairs": sum(1 for r in pair_rows if r["pilot_ast"]["after_valid"]),
        "before_covered_obligations": sum(r["pilot_ast"]["before_covered"]["total"] for r in pair_rows),
        "before_unverifiable_obligations": sum(r["pilot_ast"]["before_unverifiable_count"] for r in pair_rows),
        "after_covered_obligations": sum(r["pilot_ast"]["after_covered"]["total"] for r in pair_rows),
        "after_unverifiable_obligations": sum(r["pilot_ast"]["after_unverifiable_count"] for r in pair_rows),
        "after_pairs_with_covered": sum(1 for r in pair_rows if r["pilot_ast"]["after_covered"]["total"] > 0),
        "pairs_with_loss": sum(1 for r in pair_rows if r["pilot_ast"]["loss"]["total"] > 0),
        "pairs_with_at_risk": sum(1 for r in pair_rows if r["pilot_ast"]["at_risk"]["total"] > 0),
        "pairs_with_gain": sum(1 for r in pair_rows if r["pilot_ast"]["gain"]["total"] > 0),
        "pairs_with_anchor_change": sum(1 for r in pair_rows if r["pilot_ast"]["anchor_changed_count"] > 0),
        "consensus_reg_n": len(cons_reg),
        "consensus_reg_with_loss": sum(1 for r in cons_reg if r["pilot_ast"]["loss"]["total"] > 0),
        "consensus_reg_with_loss_or_at_risk": sum(
            1 for r in cons_reg if (r["pilot_ast"]["loss"]["total"] + r["pilot_ast"]["at_risk"]["total"]) > 0
        ),
        "consensus_reg_with_anchor_change": sum(
            1 for r in cons_reg if r["pilot_ast"]["anchor_changed_count"] > 0
        ),
        "consensus_noreg_n": len(cons_noreg),
        "consensus_noreg_with_loss": sum(1 for r in cons_noreg if r["pilot_ast"]["loss"]["total"] > 0),
        "consensus_noreg_with_at_risk": sum(1 for r in cons_noreg if r["pilot_ast"]["at_risk"]["total"] > 0),
        "consensus_noreg_with_anchor_change": sum(
            1 for r in cons_noreg if r["pilot_ast"]["anchor_changed_count"] > 0
        ),
    }

    gm_ast_ids = [r["id"] for r in asterisk_check_rows if r["gemini_mentions_missing_asterisk"]]
    cg_ast_ids = [r["id"] for r in asterisk_check_rows if r["chatgpt_mentions_missing_asterisk"]]
    cons_reg_ids = {r["id"] for r in cons_reg}
    report = {
        "evaluation_type": "external_heterogeneous_llm_dual_blind",
        "raters": ["chatgpt_web_closed_book", "gemini_web_closed_book"],
        "source_cohort": "stage_c_controls (1,357 candidate pairs; stratified sample N=38)",
        "stratified_sampling_warning": (
            "Strata are intentionally oversampled (trigger=2/2, decrease=12, masked=12, no_count_warning=12). "
            "Do not interpret unweighted pooled 38-pair percentages as population prevalence."
        ),
        "artifact_sha256": {
            "blind_template_ids.csv": {"raw": sha256_file(tpl_path), "lf": sha256_lf_normalized(tpl_path)},
            "ratings_chatgpt.csv": {"raw": sha256_file(cg_path), "lf": sha256_lf_normalized(cg_path)},
            "ratings_gemini.csv": {"raw": sha256_file(gm_path), "lf": sha256_lf_normalized(gm_path)},
            "unblinding_map_completed_h2b.json": {"raw": sha256_file(key_path), "lf": sha256_lf_normalized(key_path)},
            "blind_pairs_h2b.tar.xz": {"raw": sha256_file(arc_path), "lf": sha256_file(arc_path)},
        },
        "asterisk_consistency_summary": {
            "gemini_contradiction_count": len(gm_ast_ids),
            "chatgpt_contradiction_count": len(cg_ast_ids),
            "overlap_with_10_broad_consensus_reg": len(set(gm_ast_ids) & cons_reg_ids),
            "gemini_contradiction_pairs": gm_ast_ids,
        },
        "known_evidence_contradiction": (
            "In-repo consistency check (ASTERISK_CONSISTENCY_CHECK.json) identifies pairs where Gemini's evidence "
            "claims missing '*' tokens (::*, /* */, [0..*], [1..*]) while the archived source preserves them intact. "
            "Likely related to delivery or web rendering, though external web-UI receipt is not stored in Git and "
            "root cause is not proven solely from repository artifacts. First-round ratings are preserved verbatim "
            "for case discovery only and must not be used for gate calibration."
        ),
        "n_pairs": len(expected_ids),
        "n_dim_judgments": len(expected_ids) * len(DIMS),
        "both_directional_cells": both_directional_cells,
        "disagreement_taxonomy": dict(disagree_types),
        "opposite_direction_conflicts": opposite_conflicts,
        "per_dimension_unblinded": per_dim_unblind,
        "neutral_collapsed_agreement": dir_agree,
        "by_stratum": stratum_out,
        "pilot_ast_crosscheck_summary": ast_sum,
        "pair_level": pair_rows,
    }

    (H2B_DIR / "H2B_DUAL_BLIND_REPORT.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (H2B_DIR / "H2B_DUAL_BLIND_REPORT.md").write_text(
        build_markdown(report), encoding="utf-8"
    )
    print(json.dumps({"pilot_ast_crosscheck_summary": ast_sum, "disagreement_taxonomy": dict(disagree_types)}, indent=2))


if __name__ == "__main__":
    main()
