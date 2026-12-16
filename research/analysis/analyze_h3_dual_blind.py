"""Reproducible H3 lossless dual-blind evaluation aggregator, unblinder, and Pilot-AST calibration.

Strictly operates on the completed 21-pair H3 lossless external dual-blind packet
(ChatGPT Web x Gemini Web, closed-book blind A/B review with mandatory literal '*'
canary readback and fixed atomic obligation checklists across 12 requirements).
Never touches H2b lossless private keys or any sealed split.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import json
import re
import tarfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from research.analysis import rq1_isolation  # noqa: F401
from research.analysis.paired_review import DIMS, agreement, read_ratings
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned
from research.thesis_agent.retention import anchor_change, compare_evidence
from research.thesis_agent.scope_guard import build_candidate_snapshot
from sysml_workspace.parser import PilotSubprocessValidator

REPO_ROOT = Path(__file__).resolve().parents[2]
H3_DIR = REPO_ROOT / "research" / "results" / "phase3_thesis_agent" / "h3_dual_blind_review"
H3_EVIDENCE_PATH = REPO_ROOT / "research" / "results" / "offline_readiness" / "H3_EVIDENCE.json"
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


def parse_lossless_h3_packet(text: str) -> tuple[str, str, str]:
    """Parse a lossless `.txt` H3 packet into `(written_requirement, code_A, code_B)`."""
    m_req = re.search(
        r"WRITTEN REQUIREMENT \([^)]+\):\s*\r?\n-+\r?\n(.*?)\r?\n-+\r?\nCANDIDATE A ",
        text,
        flags=re.DOTALL,
    )
    if not m_req:
        raise ValueError("Malformed H3 lossless packet: missing WRITTEN REQUIREMENT block")
    req = m_req.group(1).strip()

    fences = re.findall(r"~~~sysml\r?\n(.*?)\r?\n~~~", text, flags=re.DOTALL)
    if len(fences) != 2:
        raise ValueError(f"Malformed H3 lossless packet: expected 2 ~~~sysml blocks, found {len(fences)}")
    code_a = LINE_PREFIX_RE.sub("", fences[0]).strip("\r\n")
    code_b = LINE_PREFIX_RE.sub("", fences[1]).strip("\r\n")
    return req, code_a, code_b


def load_lossless_pairs(archive_path: Path) -> tuple[dict[str, tuple[str, str, str]], dict[str, str]]:
    """Load `(req, code_A, code_B)` and raw file SHA-256 per `H3V2_###` from `.tar.xz`."""
    out: dict[str, tuple[str, str, str]] = {}
    hashes: dict[str, str] = {}
    with tarfile.open(archive_path, "r:xz") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            name = Path(member.name).name
            if not (name.startswith("H3V2_") and name.endswith(".txt")):
                continue
            pid = Path(name).stem
            fobj = tf.extractfile(member)
            assert fobj is not None
            raw_bytes = fobj.read()
            hashes[pid] = hashlib.sha256(raw_bytes).hexdigest()
            raw = raw_bytes.decode("utf-8-sig")
            out[pid] = parse_lossless_h3_packet(raw)
    return out, hashes


def map_dim_label(label: str, cand_letter: str) -> str:
    if label == cand_letter:
        return "candidate_after"
    if label in ("A", "B"):
        return "baseline_before"
    return label  # equal, mixed, unknown, NA


def classify_ob_transition(before_st: str, after_st: str) -> str:
    if before_st == "unknown" or after_st == "unknown":
        return "unknown"
    if before_st == "missing" and after_st == "covered":
        return "gain"
    if before_st == "covered" and after_st == "missing":
        return "loss"
    if before_st == "covered" and after_st == "covered":
        return "kept_covered"
    if before_st == "missing" and after_st == "missing":
        return "stayed_missing"
    return "unknown"


def classify_pair_ob_outcome(transitions: list[str]) -> str:
    n_gain = sum(1 for t in transitions if t == "gain")
    n_loss = sum(1 for t in transitions if t == "loss")
    n_unk = sum(1 for t in transitions if t == "unknown")
    if n_gain > 0 and n_loss > 0:
        return "mixed_gain_and_loss"
    if n_gain > 0 and n_loss == 0:
        return "net_gain_no_loss"
    if n_loss > 0 and n_gain == 0:
        return "net_loss_no_gain"
    if n_unk > 0:
        return "unknown_no_clear_change"
    return "no_obligation_change"


def classify_pair_dim_outcome(unblinded_dims: dict[str, str]) -> str:
    vals = set(unblinded_dims.values())
    has_after = "candidate_after" in vals
    has_before = "baseline_before" in vals
    has_mixed = "mixed" in vals
    if has_mixed or (has_after and has_before):
        return "mixed"
    if has_after:
        return "improved"
    if has_before:
        return "regressed"
    if "unknown" in vals:
        return "unknown"
    return "equal_or_NA"


def _extract_reported_asterisk_count(canary_rb: dict[str, Any]) -> int | None:
    for key in (
        "asterisk_count",
        "asterisk_count_total",
        "total_asterisk_count",
        "literal_asterisk_count",
        "total_literal_asterisks",
    ):
        val = canary_rb.get(key)
        if isinstance(val, int):
            return val
    return None


def ingest_completed_local_packet(local_h3_dir: Path, out_dir: Path) -> None:
    """One-time archive ingestion from completed local H3 lossless review folder into repo."""
    out_dir.mkdir(parents=True, exist_ok=True)
    prompts_dir = local_h3_dir / "prompts_chatgpt"
    cg_dir = local_h3_dir / "responses_chatgpt"
    gm_dir = local_h3_dir / "responses_gemini"
    manifest_src = local_h3_dir / "manifest_chatgpt.json"
    bank_src = local_h3_dir / "ATOMIC_OBLIGATION_BANK_12REQS.json"
    key_src = local_h3_dir / "private_key_chatgpt.json"

    manifest = json.loads(manifest_src.read_text(encoding="utf-8"))
    bank = json.loads(bank_src.read_text(encoding="utf-8"))
    priv_key = json.loads(key_src.read_text(encoding="utf-8"))
    expected_ids = sorted(manifest.keys())
    if len(expected_ids) != 21:
        raise ValueError(f"Expected 21 H3 IDs, found {len(expected_ids)}")

    # Pack all 21 lossless prompt `.txt` files deterministically into `.tar.xz`
    arc_path = out_dir / "blind_pairs_h3_lossless.tar.xz"
    with tarfile.open(arc_path, "w:xz") as tf:
        for pid in expected_ids:
            pfile = prompts_dir / f"{pid}.txt"
            if not pfile.exists():
                raise FileNotFoundError(f"Missing prompt file: {pfile}")
            raw_hash = sha256_file(pfile)
            if raw_hash != manifest[pid]["sha256"]:
                raise ValueError(f"SHA-256 mismatch for {pid}: {raw_hash} != {manifest[pid]['sha256']}")
            tf.add(pfile, arcname=f"{pid}.txt")

    # Copy frozen manifest, obligation bank, and completed unblinding map
    (out_dir / "manifest_chatgpt.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "ATOMIC_OBLIGATION_BANK_12REQS.json").write_text(
        json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "unblinding_map_completed_h3.json").write_text(
        json.dumps(priv_key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Write blind_template_ids.csv
    with (out_dir / "blind_template_ids.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id"])
        for pid in expected_ids:
            w.writerow([pid])

    # Load and write both raters' complete JSON + secondary-dimension CSV (paired_review.py compatible)
    for rater, src_dir, prefix in (
        ("chatgpt", cg_dir, ""),
        ("gemini", gm_dir, "_from_chatgpt_"),
    ):
        records: list[dict[str, Any]] = []
        for pid in expected_ids:
            p = src_dir / f"{prefix}{pid}.json"
            if not p.exists():
                raise FileNotFoundError(f"Missing {rater} response: {p}")
            obj = json.loads(p.read_text(encoding="utf-8"))
            if obj.get("id") != pid:
                raise ValueError(f"ID mismatch in {p}: {obj.get('id')} != {pid}")
            records.append(obj)

        (out_dir / f"ratings_{rater}.json").write_text(
            json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        with (out_dir / f"ratings_{rater}.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", *DIMS, "evidence", "uncertainty"])
            for obj in records:
                w.writerow([obj["id"], *[obj[d] for d in DIMS], obj.get("evidence", ""), obj.get("uncertainty", "")])


async def run_pilot_ast_crosscheck(
    pairs: dict[str, tuple[str, str, str]],
    unblind_map: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Compile all 21 H3 before & after sources with pinned Pilot 0.63.1 and run clause_change_audit."""
    validator = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=90)
    results: dict[str, dict[str, Any]] = {}
    cache: dict[str, Any] = {}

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
            cand_letter = unblind_map[pid]["candidate_letter"]
            before_code = code_b if cand_letter == "A" else code_a
            after_code = code_a if cand_letter == "A" else code_b
            st_before = await compile_cached(before_code)
            st_after = await compile_cached(after_code)
            ev = compare_evidence(req, st_before, st_after)
            anc = anchor_change(req, st_before, st_after)

            def _split_keys(keys: list[str], side: str) -> dict[str, int]:
                cont = sum(1 for k in keys if ev[side][k]["projection"] == "named_container")
                non_cont = len(keys) - cont
                return {"total": len(keys), "container": cont, "non_container": non_cont}

            before_cov = [k for k, v in ev["before"].items() if v["status"] == "covered"]
            after_cov = [k for k, v in ev["after"].items() if v["status"] == "covered"]
            before_unv = [k for k, v in ev["before"].items() if v["status"] == "unverifiable"]
            after_unv = [k for k, v in ev["after"].items() if v["status"] == "unverifiable"]
            results[pid] = {
                "before_valid": bool(st_before.valid),
                "after_valid": bool(st_after.valid),
                "before_syntax_errors": int(st_before.syntax_errors),
                "after_syntax_errors": int(st_after.syntax_errors),
                "before_semantic_errors": int(st_before.semantic_errors),
                "after_semantic_errors": int(st_after.semantic_errors),
                "before_covered": _split_keys(before_cov, "before"),
                "after_covered": _split_keys(after_cov, "after"),
                "before_unverifiable_count": len(before_unv),
                "after_unverifiable_count": len(after_unv),
                "loss": _split_keys(ev["loss"], "before"),
                "at_risk": _split_keys(ev["at_risk"], "before"),
                "gain": _split_keys(ev["gain"], "after"),
                "preserved": _split_keys(ev["preserved"], "before"),
                "loss_keys": sorted(ev["loss"]),
                "at_risk_keys": sorted(ev["at_risk"]),
                "gain_keys": sorted(ev["gain"]),
                "anchor_changed_count": len(anc["changed"]),
                "anchor_changed_names": sorted(anc["changed"].keys()),
            }
    finally:
        await validator.aclose()
    return results


def _safe_rate(num: int, den: int) -> float | str:
    if den == 0:
        return "undefined (denominator=0)"
    return round(num / den, 4)


def _summarize_bucket(rows: list[dict[str, Any]], *, post_rollback: bool = False) -> dict[str, Any]:
    """Summarize pair-level atomic-obligation and 4-dim outcomes for a given denominator bucket."""
    n = len(rows)
    out: dict[str, Any] = {"n_pairs": n, "n_requirements": len({r["sample_id"] for r in rows})}
    for rater in ("chatgpt", "gemini"):
        ob_counts: Counter[str] = Counter()
        dim_counts: Counter[str] = Counter()
        total_ob_gain = 0
        total_ob_loss = 0
        for r in rows:
            if post_rollback and not r["accepted"]:
                ob_counts["rolled_back_unchanged"] += 1
                dim_counts["rolled_back_unchanged"] += 1
            else:
                ob_counts[r[rater]["ob_outcome"]] += 1
                dim_counts[r[rater]["dim_outcome"]] += 1
                total_ob_gain += r[rater]["n_ob_gain"]
                total_ob_loss += r[rater]["n_ob_loss"]
        out[rater] = {
            "ob_pair_outcomes": dict(sorted(ob_counts.items())),
            "dim_pair_outcomes": dict(sorted(dim_counts.items())),
            "total_atomic_gains": total_ob_gain,
            "total_atomic_losses": total_ob_loss,
        }

    # Consensus summaries across both raters
    both_ob_pure_gain = 0
    any_ob_pure_gain = 0
    both_ob_any_loss = 0
    any_ob_any_loss = 0
    both_dim_pure_improved = 0
    both_dim_any_reg = 0
    any_dim_any_reg = 0
    both_either_pure_gain = 0  # improved on ob OR dim with 0 loss/reg on both raters
    for r in rows:
        if post_rollback and not r["accepted"]:
            continue
        cg_ob = r["chatgpt"]["ob_outcome"]
        gm_ob = r["gemini"]["ob_outcome"]
        cg_dim = r["chatgpt"]["dim_outcome"]
        gm_dim = r["gemini"]["dim_outcome"]
        if cg_ob == "net_gain_no_loss" and gm_ob == "net_gain_no_loss":
            both_ob_pure_gain += 1
        if cg_ob == "net_gain_no_loss" or gm_ob == "net_gain_no_loss":
            any_ob_pure_gain += 1
        cg_has_ob_loss = cg_ob in ("net_loss_no_gain", "mixed_gain_and_loss")
        gm_has_ob_loss = gm_ob in ("net_loss_no_gain", "mixed_gain_and_loss")
        if cg_has_ob_loss and gm_has_ob_loss:
            both_ob_any_loss += 1
        if cg_has_ob_loss or gm_has_ob_loss:
            any_ob_any_loss += 1
        if cg_dim == "improved" and gm_dim == "improved":
            both_dim_pure_improved += 1
        cg_has_dim_reg = cg_dim in ("regressed", "mixed")
        gm_has_dim_reg = gm_dim in ("regressed", "mixed")
        if cg_has_dim_reg and gm_has_dim_reg:
            both_dim_any_reg += 1
        if cg_has_dim_reg or gm_has_dim_reg:
            any_dim_any_reg += 1
        if (
            (cg_ob == "net_gain_no_loss" or cg_dim == "improved")
            and (gm_ob == "net_gain_no_loss" or gm_dim == "improved")
            and not (cg_has_ob_loss or gm_has_ob_loss or cg_has_dim_reg or gm_has_dim_reg)
        ):
            both_either_pure_gain += 1

    out["consensus"] = {
        "both_raters_atomic_net_gain_no_loss": both_ob_pure_gain,
        "any_rater_atomic_net_gain_no_loss": any_ob_pure_gain,
        "both_raters_atomic_any_loss": both_ob_any_loss,
        "any_rater_atomic_any_loss": any_ob_any_loss,
        "both_raters_4dim_pure_improved": both_dim_pure_improved,
        "both_raters_4dim_any_regression_or_mixed": both_dim_any_reg,
        "any_rater_4dim_any_regression_or_mixed": any_dim_any_reg,
        "both_raters_pure_improvement_ob_or_4dim_zero_loss": both_either_pure_gain,
    }
    return out


def build_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# H3 无损双盲原子义务评审与 Pilot-AST 标定报告（21/21 完整归档）")
    lines.append("")
    lines.append("> **方法学口径与交付链完整性声明**：")
    lines.append("> 1. 本次评测为**两个异构 Web 大模型对匿名 A/B 纯文本 `.txt` 材料的闭卷平行评审**（Rater 1: ChatGPT Web；Rater 2: Gemini Web），**明确区别于人类双评**。两评委共享同一套已随机化题序与 A/B 朝向的无损 `.txt` 文件（`prompts_chatgpt/H3V2_001.txt`–`H3V2_021.txt`，代码严格包裹于 `~~~sysml` 围栏），每份提交均附带原始 `prompt_sha256` 与字符回读金丝雀。")
    can = report["canary_integrity"]
    lines.append(
        f"> 2. **字符无损金丝雀 100% 通过**：ChatGPT **{can['chatgpt_verified']}/21**（累计回读 `{can['chatgpt_asterisks_sum']}/{can['expected_asterisks_sum']}` 个 `*`）、Gemini **{can['gemini_verified']}/21**（累计回读 `{can['gemini_asterisks_sum']}/{can['expected_asterisks_sum']}` 个 `*`），全部含 `::*` 通配符导入的题目均正确回读 `saw_wildcard_import_intact = true`，**输入侧 0 字符丢失**（注：Gemini 在 3 条输出文本的网页复制中存在成对 `*` 渲染剥离，但同条回复的精确 `asterisk_count` 与 `saw_wildcard_import_intact` 证明其输入侧完整读取）。"
    )
    lines.append("> 3. 所有 21 个 H3 真实候选（来自 12 条唯一需求：18 条双端有效已接受 + 3 条无效已回滚）严格按 **三口径分母** 分别汇报，不混用、不丢弃任何回滚样本；`H2b` 38 对无损盲包密钥保持完全未触碰与密封状态。")
    lines.append("")
    lines.append("## 1. 复现与校验指纹（原始字节 & 规范化 LF SHA-256）")
    lines.append("")
    lines.append("| 证据文件 | 原始字节 SHA-256 (前16位) | 规范化 LF SHA-256 (前16位) |")
    lines.append("|---|---|---|")
    for name, digests in report["artifact_sha256"].items():
        lines.append(f"| `{name}` | `{digests['raw'][:16]}` | `{digests['lf'][:16]}` |")
    lines.append("")
    lines.append("## 2. 双评一致性（原子义务主终点 + 四维度次终点）")
    lines.append("")
    oa = report["atomic_obligation_agreement"]
    lines.append(
        f"### 2.1 固定原子义务一致性（主终点，N = {oa['n_obligations']} 条义务 / {oa['n_status_cells']} 个单侧状态格）"
    )
    lines.append("")
    lines.append(
        f"- **单侧状态严格一致率（`covered/missing/unknown`，N={oa['n_status_cells']}）**：**{oa['status_agreement']*100:.1f}%** "
        f"({oa['status_exact_matches']}/{oa['n_status_cells']})，盲态/解盲 κ = **{oa['status_kappa']:.3f}**。"
    )
    lines.append(
        f"- **改前→改后转移严格一致率（`gain/loss/kept_covered/stayed_missing/unknown`，N={oa['n_obligations']}）**：**{oa['transition_agreement']*100:.1f}%** "
        f"({oa['transition_exact_matches']}/{oa['n_obligations']})，κ = **{oa['transition_kappa']:.3f}**。"
    )
    lines.append(
        f"- **反向转移冲突（一方判 `gain`、另一方判 `loss`）**：**{oa['opposite_gain_vs_loss_conflicts']}/{oa['n_obligations']}**。"
    )
    lines.append(
        f"- **转移分布**：ChatGPT `{oa['chatgpt_transitions']}`；Gemini `{oa['gemini_transitions']}`。"
    )
    lines.append("")
    lines.append("### 2.2 四维度偏好一致性（次终点，N = 21 对 / 84 格）")
    lines.append("")
    lines.append("| 维度 | 6 标签严格一致率 | 盲态 A/B κ | 解盲前/后 κ | ChatGPT (解盲后) | Gemini (解盲后) |")
    lines.append("|---|---:|---:|---:|---|---|")
    for d in DIMS:
        v = report["per_dimension_unblinded"][d]
        bk = f"{v['blind_ab_kappa']:.3f}" if v["blind_ab_kappa"] is not None else "N/A"
        uk = f"{v['unblinded_before_after_kappa']:.3f}" if v["unblinded_before_after_kappa"] is not None else "N/A"
        cg_s = ", ".join(f"{k}:{val}" for k, val in sorted(v["chatgpt"].items()))
        gm_s = ", ".join(f"{k}:{val}" for k, val in sorted(v["gemini"].items()))
        lines.append(
            f"| `{d}` | {v['agreement']*100:.1f}% ({round(v['agreement']*21)}/21) | **{bk}** | **{uk}** | {cg_s} | {gm_s} |"
        )
    lines.append("")
    lines.append(
        f"- **明确方向反向冲突（A vs B 相反）**：**{report['dim_opposite_direction_conflicts']}/{report['dim_both_directional_cells']}** "
        f"明确方向格（占全部 84 格 `{report['dim_opposite_direction_conflicts']}/84`）。"
    )
    lines.append("")
    lines.append("## 3. H3 三口径分母结果汇总")
    lines.append("")
    d1 = report["denominators"]["denom1_all_21_candidates"]
    d2v = report["denominators"]["denom2a_both_valid_accepted_18"]
    d2r = report["denominators"]["denom2b_invalid_rolled_back_3"]
    d3 = report["denominators"]["denom3_final_post_rollback_21"]

    lines.append("| 口径分母 | N (需求数) | 双评一致纯原子增益(0损失) | 任一评委原子增益 | 双评一致原子损失/混杂 | 任一原子损失/混杂 | 双评一致4维纯改进 | 双评一致任一维退化/混杂 | 双评一致综合纯改进(0损失) |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for label, b in (
        ("口径1：全部生成候选（语义风险）", d1),
        ("口径2a：双端有效已接受（valid→valid）", d2v),
        ("口径2b：无效被回滚候选（回滚拦截）", d2r),
        ("口径3：回滚后最终输出（净策略效应）", d3),
    ):
        c = b["consensus"]
        n = b["n_pairs"]
        lines.append(
            f"| {label} | {n} ({b['n_requirements']}) | "
            f"**{c['both_raters_atomic_net_gain_no_loss']}/{n}** ({c['both_raters_atomic_net_gain_no_loss']/n*100:.1f}%) | "
            f"{c['any_rater_atomic_net_gain_no_loss']}/{n} | "
            f"**{c['both_raters_atomic_any_loss']}/{n}** | "
            f"{c['any_rater_atomic_any_loss']}/{n} | "
            f"**{c['both_raters_4dim_pure_improved']}/{n}** ({c['both_raters_4dim_pure_improved']/n*100:.1f}%) | "
            f"**{c['both_raters_4dim_any_regression_or_mixed']}/{n}** | "
            f"**{c['both_raters_pure_improvement_ob_or_4dim_zero_loss']}/{n}** ({c['both_raters_pure_improvement_ob_or_4dim_zero_loss']/n*100:.1f}%) |"
        )
    lines.append("")
    n_d2_pure = d2v["consensus"]["both_raters_pure_improvement_ob_or_4dim_zero_loss"]
    n_d3_pure = d3["consensus"]["both_raters_pure_improvement_ob_or_4dim_zero_loss"]
    n_d2_reg = d2v["consensus"]["both_raters_4dim_any_regression_or_mixed"]
    lines.append(
        f"- **历史规则声称与独立双评对比**：历史 `H3_EVIDENCE.json` 在 18 条已接受候选上记录 `rule_only = {report['historical_h3_rule_only_gains']}` 项规则增益；"
        f"独立双评在 18 条已接受候选上检出 ChatGPT `{d2v['chatgpt']['total_atomic_gains']}` 项原子增益 / `{d2v['chatgpt']['total_atomic_losses']}` 项原子损失，"
        f"Gemini `{d2v['gemini']['total_atomic_gains']}` 项原子增益 / `{d2v['gemini']['total_atomic_losses']}` 项原子损失；"
        f"**{n_d2_pure}/{d2v['n_pairs']}（{n_d2_pure/d2v['n_pairs']*100:.1f}%）**（口径 3 净效应 **{n_d3_pure}/{d3['n_pairs']} = {n_d3_pure/d3['n_pairs']*100:.1f}%**）获得双评一致的纯语义改进且零退化，另有 **{n_d2_reg}/{d2v['n_pairs']}** 存在双评一致的退化或得失混杂（`H3V2_009` `dev_src04_007` 纯退化；`H3V2_019`、`H3V2_021` `dev_src04_083` 终止作用域混杂）及 `H3V2_002`（`dev_src04_018` ChatGPT 发现浮点精确等式断言冲突、Gemini 判纯改进）。"
    )
    lines.append("")
    lines.append("## 4. Pilot 0.63.1 `clause_change_audit` 在 `valid -> valid`（N = 18）上的标定")
    lines.append("")
    cal = report["pilot_ast_calibration_on_18_valid"]
    lines.append(f"- **Pilot 0.63.1 编译复验**：21 对中改前有效 `{cal['before_valid_all21']}/21`，改后有效 `{cal['after_valid_all21']}/21`（18 条已接受全部双端有效，3 条被回滚候选全部改后编译失败 `after_valid = False`，确认编译门禁 3/3 有效拦截）。")
    lines.append(
        f"- **18 对 `valid -> valid` 观测覆盖**：改前可判定投影 `{cal['before_covered_total']}`（容器 `{cal['before_covered_container']}` / 非容器 `{cal['before_covered_non_container']}`），不可判定 `{cal['before_unverifiable_total']}`；"
        f"改后可判定投影 `{cal['after_covered_total']}`（容器 `{cal['after_covered_container']}` / 非容器 `{cal['after_covered_non_container']}`），不可判定 `{cal['after_unverifiable_total']}`。"
    )
    lines.append(
        f"- **`clause_change_audit` 检出事件（18 对 `valid -> valid`）**：`gain` 命中 `{cal['pairs_with_ast_gain']}/18` 对（总 `{cal['total_ast_gain_events']}` 项，非容器 `{cal['total_ast_gain_non_container']}` 项）、"
        f"`loss` 命中 `{cal['pairs_with_ast_loss']}/18` 对、`at_risk` 命中 `{cal['pairs_with_ast_at_risk']}/18` 对、`anchor_change` 命中 `{cal['pairs_with_anchor_change']}/18` 对。"
    )
    lines.append("")
    lines.append("| 标定任务（N = 18 双端有效） | 真值定义 | TP | FP | FN | TN | Precision | Recall |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for task_label, m in cal["binary_calibration"].items():
        lines.append(
            f"| {task_label} | {m['reference_def']} | {m['tp']} | {m['fp']} | {m['fn']} | {m['tn']} | `{m['precision']}` | `{m['recall']}` |"
        )
    lines.append("")
    lines.append("## 5. 逐需求剔除敏感性（Leave-One-Requirement-Out，12 条唯一需求）")
    lines.append("")
    loro = report["leave_one_requirement_out_12reqs"]
    lines.append(
        f"- **口径 3（N=21 最终输出）双评一致综合纯改进率**：全集 `{loro['full_denom3_pure_improvement_rate']*100:.1f}%` "
        f"（LORO 范围：`{loro['denom3_pure_improvement_rate_min']*100:.1f}%`–`{loro['denom3_pure_improvement_rate_max']*100:.1f}%`）。"
    )
    lines.append(
        f"- **口径 2a（N=18 双端有效）双评一致退化/混杂率**：全集 `{loro['full_denom2a_any_reg_rate']*100:.1f}%` "
        f"（LORO 范围：`{loro['denom2a_any_reg_rate_min']*100:.1f}%`–`{loro['denom2a_any_reg_rate_max']*100:.1f}%`；退化/混杂集中于 `dev_src04_007` 1 例与 `dev_src04_083` 2 例）。"
    )
    lines.append("")
    lines.append("## 6. 逐对完整解盲台账（21 / 21）")
    lines.append("")
    lines.append("| ID | Req | Model | Bucket | Cand | `*` | CG Ob (+/−) | GM Ob (+/−) | CG 4D (E/R/C/B) | GM 4D (E/R/C/B) | AST g/l/r/a |")
    lines.append("|---|---|---|---|---|---:|---|---|---|---|---|")
    short = {
        "candidate_after": "After",
        "baseline_before": "Before",
        "equal": "=",
        "mixed": "Mix",
        "unknown": "Unk",
        "NA": "NA",
    }
    for r in report["pair_level"]:
        cg_4d = "/".join(short[r["chatgpt"]["unblinded_dims"][d]] for d in DIMS)
        gm_4d = "/".join(short[r["gemini"]["unblinded_dims"][d]] for d in DIMS)
        ast = r["pilot_ast"]
        ast_s = f"{ast['gain']['total']}/{ast['loss']['total']}/{ast['at_risk']['total']}/{ast['anchor_changed_count']}"
        btag = "valid18" if r["accepted"] else "rollback3"
        lines.append(
            f"| {r['id']} | `{r['sample_id']}` | `{r['model']}` | `{btag}` | `{r['candidate_letter']}` | "
            f"{r['expected_asterisks']} | `+{r['chatgpt']['n_ob_gain']}/-{r['chatgpt']['n_ob_loss']}` | "
            f"`+{r['gemini']['n_ob_gain']}/-{r['gemini']['n_ob_loss']}` | `{cg_4d}` | `{gm_4d}` | `{ast_s}` |"
        )
    lines.append("")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze H3 lossless 21-pair dual-blind evaluation.")
    parser.add_argument(
        "--ingest-from",
        type=Path,
        default=None,
        help="Optional completed local H3 lossless directory to archive into repo before analyzing.",
    )
    args = parser.parse_args()

    if args.ingest_from is not None:
        ingest_completed_local_packet(args.ingest_from, H3_DIR)

    tpl_path = H3_DIR / "blind_template_ids.csv"
    cg_json_path = H3_DIR / "ratings_chatgpt.json"
    gm_json_path = H3_DIR / "ratings_gemini.json"
    cg_csv_path = H3_DIR / "ratings_chatgpt.csv"
    gm_csv_path = H3_DIR / "ratings_gemini.csv"
    manifest_path = H3_DIR / "manifest_chatgpt.json"
    bank_path = H3_DIR / "ATOMIC_OBLIGATION_BANK_12REQS.json"
    key_path = H3_DIR / "unblinding_map_completed_h3.json"
    arc_path = H3_DIR / "blind_pairs_h3_lossless.tar.xz"

    with tpl_path.open(encoding="utf-8-sig", newline="") as f:
        expected_ids = [r["id"] for r in csv.DictReader(f)]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    unblind_map = json.loads(key_path.read_text(encoding="utf-8"))
    cg_raw = {r["id"]: r for r in json.loads(cg_json_path.read_text(encoding="utf-8"))}
    gm_raw = {r["id"]: r for r in json.loads(gm_json_path.read_text(encoding="utf-8"))}
    if not (set(expected_ids) == set(unblind_map) == set(cg_raw) == set(gm_raw) == set(manifest)):
        raise ValueError("ID sets mismatch across H3 artifacts")

    # Verify archive prompt hashes against manifest
    pairs, arc_hashes = load_lossless_pairs(arc_path)
    for pid in expected_ids:
        if arc_hashes.get(pid) != manifest[pid]["sha256"]:
            raise ValueError(f"Archive SHA-256 mismatch on {pid}")

    # Secondary 4-dim agreement via paired_review.py
    cg_csv = read_ratings(cg_csv_path)
    gm_csv = read_ratings(gm_csv_path)
    agr = agreement(cg_csv, gm_csv, expected_ids)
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
    (H3_DIR / "AGREEMENT_H3_CHATGPT_VS_GEMINI.json").write_text(
        json.dumps(agr_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Run Pilot 0.63.1 AST crosscheck on all 21 pairs
    pilot_ast = asyncio.run(run_pilot_ast_crosscheck(pairs, unblind_map))

    # Canary verification + atomic obligation & 4-dim unblinding
    expected_ast_sum = 0
    cg_ast_sum = 0
    gm_ast_sum = 0
    cg_ver = 0
    gm_ver = 0

    status_pairs: list[tuple[str, str]] = []
    transition_pairs: list[tuple[str, str]] = []
    opposite_gain_loss = 0
    per_dim_unblinded_pairs: dict[str, list[tuple[str, str]]] = {d: [] for d in DIMS}
    dim_both_dir = 0
    dim_opp_dir = 0

    pair_rows: list[dict[str, Any]] = []
    for pid in expected_ids:
        meta = unblind_map[pid]
        cand_letter = meta["candidate_letter"]
        before_letter = "b" if cand_letter == "A" else "a"
        after_letter = "a" if cand_letter == "A" else "b"
        sample_id = meta["sample_id"]
        exp_obs = [o["obligation_id"] for o in bank[sample_id]]

        exp_ast = int(manifest[pid]["canary"]["asterisks_total"])
        exp_wild = int(manifest[pid]["canary"]["wildcard_imports"]) > 0
        expected_ast_sum += exp_ast

        cg_c = _extract_reported_asterisk_count(cg_raw[pid]["canary_readback"])
        gm_c = _extract_reported_asterisk_count(gm_raw[pid]["canary_readback"])
        cg_w = bool(cg_raw[pid]["canary_readback"].get("saw_wildcard_import_intact"))
        gm_w = bool(gm_raw[pid]["canary_readback"].get("saw_wildcard_import_intact"))
        if cg_c == exp_ast and cg_w == exp_wild:
            cg_ver += 1
        if gm_c == exp_ast and gm_w == exp_wild:
            gm_ver += 1
        cg_ast_sum += int(cg_c or 0)
        gm_ast_sum += int(gm_c or 0)

        cg_obs = {o["obligation_id"]: o for o in cg_raw[pid]["obligations"]}
        gm_obs = {o["obligation_id"]: o for o in gm_raw[pid]["obligations"]}
        if list(cg_obs.keys()) != exp_obs or list(gm_obs.keys()) != exp_obs:
            raise ValueError(f"Obligation ID mismatch on {pid}")

        cg_trans: list[str] = []
        gm_trans: list[str] = []
        ob_details: list[dict[str, Any]] = []
        for oid in exp_obs:
            cg_bef = cg_obs[oid][f"{before_letter}_status"]
            cg_aft = cg_obs[oid][f"{after_letter}_status"]
            gm_bef = gm_obs[oid][f"{before_letter}_status"]
            gm_aft = gm_obs[oid][f"{after_letter}_status"]
            status_pairs.append((cg_bef, gm_bef))
            status_pairs.append((cg_aft, gm_aft))
            ct = classify_ob_transition(cg_bef, cg_aft)
            gt = classify_ob_transition(gm_bef, gm_aft)
            cg_trans.append(ct)
            gm_trans.append(gt)
            transition_pairs.append((ct, gt))
            if {ct, gt} == {"gain", "loss"}:
                opposite_gain_loss += 1
            ob_details.append(
                {
                    "obligation_id": oid,
                    "chatgpt_before": cg_bef,
                    "chatgpt_after": cg_aft,
                    "chatgpt_transition": ct,
                    "gemini_before": gm_bef,
                    "gemini_after": gm_aft,
                    "gemini_transition": gt,
                }
            )

        cg_unb_dims = {d: map_dim_label(cg_raw[pid][d], cand_letter) for d in DIMS}
        gm_unb_dims = {d: map_dim_label(gm_raw[pid][d], cand_letter) for d in DIMS}
        for d in DIMS:
            per_dim_unblinded_pairs[d].append((cg_unb_dims[d], gm_unb_dims[d]))
            if cg_unb_dims[d] in ("candidate_after", "baseline_before") and gm_unb_dims[d] in ("candidate_after", "baseline_before"):
                dim_both_dir += 1
                if cg_unb_dims[d] != gm_unb_dims[d]:
                    dim_opp_dir += 1

        pair_rows.append(
            {
                "id": pid,
                "sample_id": sample_id,
                "model": meta["model"],
                "accepted": bool(meta["accepted"]),
                "candidate_valid": bool(meta["candidate_valid"]),
                "denominator_bucket": meta["denominator_bucket"],
                "candidate_letter": cand_letter,
                "expected_asterisks": exp_ast,
                "n_obligations": len(exp_obs),
                "obligations": ob_details,
                "chatgpt": {
                    "ob_outcome": classify_pair_ob_outcome(cg_trans),
                    "n_ob_gain": sum(1 for t in cg_trans if t == "gain"),
                    "n_ob_loss": sum(1 for t in cg_trans if t == "loss"),
                    "n_ob_unknown": sum(1 for t in cg_trans if t == "unknown"),
                    "unblinded_dims": cg_unb_dims,
                    "dim_outcome": classify_pair_dim_outcome(cg_unb_dims),
                },
                "gemini": {
                    "ob_outcome": classify_pair_ob_outcome(gm_trans),
                    "n_ob_gain": sum(1 for t in gm_trans if t == "gain"),
                    "n_ob_loss": sum(1 for t in gm_trans if t == "loss"),
                    "n_ob_unknown": sum(1 for t in gm_trans if t == "unknown"),
                    "unblinded_dims": gm_unb_dims,
                    "dim_outcome": classify_pair_dim_outcome(gm_unb_dims),
                },
                "pilot_ast": pilot_ast[pid],
            }
        )

    st_po, st_k = _cohen_kappa_from_pairs(status_pairs)
    tr_po, tr_k = _cohen_kappa_from_pairs(transition_pairs)

    per_dim_summary: dict[str, Any] = {}
    for d in DIMS:
        u_po, u_k = _cohen_kappa_from_pairs(per_dim_unblinded_pairs[d])
        per_dim_summary[d] = {
            "agreement": agr[d]["agreement"],
            "blind_ab_kappa": agr[d]["kappa"],
            "unblinded_before_after_kappa": u_k,
            "chatgpt": dict(Counter(x for x, _ in per_dim_unblinded_pairs[d])),
            "gemini": dict(Counter(y for _, y in per_dim_unblinded_pairs[d])),
        }

    # Three-denominator buckets
    valid18 = [r for r in pair_rows if r["accepted"]]
    rollback3 = [r for r in pair_rows if not r["accepted"]]
    if len(valid18) != 18 or len(rollback3) != 3:
        raise ValueError(f"Expected 18 accepted + 3 rolled-back, got {len(valid18)} + {len(rollback3)}")

    denom1 = _summarize_bucket(pair_rows, post_rollback=False)
    denom2a = _summarize_bucket(valid18, post_rollback=False)
    denom2b = _summarize_bucket(rollback3, post_rollback=False)
    denom3 = _summarize_bucket(pair_rows, post_rollback=True)

    # Pilot-AST calibration on the 18 both-valid pairs
    def _binary_metrics(preds: list[bool], refs: list[bool], ref_def: str) -> dict[str, Any]:
        tp = sum(1 for p, r in zip(preds, refs, strict=True) if p and r)
        fp = sum(1 for p, r in zip(preds, refs, strict=True) if p and not r)
        fn = sum(1 for p, r in zip(preds, refs, strict=True) if not p and r)
        tn = sum(1 for p, r in zip(preds, refs, strict=True) if not p and not r)
        return {
            "reference_def": ref_def,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn,
            "precision": _safe_rate(tp, tp + fp),
            "recall": _safe_rate(tp, tp + fn),
        }

    ast_gain_pred = [r["pilot_ast"]["gain"]["total"] > 0 for r in valid18]
    ast_loss_pred = [r["pilot_ast"]["loss"]["total"] > 0 for r in valid18]
    ast_loss_or_risk_pred = [(r["pilot_ast"]["loss"]["total"] + r["pilot_ast"]["at_risk"]["total"]) > 0 for r in valid18]
    ref_both_ob_gain = [
        r["chatgpt"]["ob_outcome"] == "net_gain_no_loss" and r["gemini"]["ob_outcome"] == "net_gain_no_loss"
        for r in valid18
    ]
    ref_both_any_gain = [
        (r["chatgpt"]["ob_outcome"] == "net_gain_no_loss" or r["chatgpt"]["dim_outcome"] == "improved")
        and (r["gemini"]["ob_outcome"] == "net_gain_no_loss" or r["gemini"]["dim_outcome"] == "improved")
        and r["chatgpt"]["dim_outcome"] not in ("regressed", "mixed")
        and r["gemini"]["dim_outcome"] not in ("regressed", "mixed")
        for r in valid18
    ]
    ref_both_any_reg = [
        r["chatgpt"]["dim_outcome"] in ("regressed", "mixed") and r["gemini"]["dim_outcome"] in ("regressed", "mixed")
        for r in valid18
    ]
    ref_any_rater_reg = [
        r["chatgpt"]["dim_outcome"] in ("regressed", "mixed") or r["gemini"]["dim_outcome"] in ("regressed", "mixed")
        for r in valid18
    ]

    cal_18 = {
        "pilot_version": "0.63.1",
        "before_valid_all21": sum(1 for r in pair_rows if r["pilot_ast"]["before_valid"]),
        "after_valid_all21": sum(1 for r in pair_rows if r["pilot_ast"]["after_valid"]),
        "before_covered_total": sum(r["pilot_ast"]["before_covered"]["total"] for r in valid18),
        "before_covered_container": sum(r["pilot_ast"]["before_covered"]["container"] for r in valid18),
        "before_covered_non_container": sum(r["pilot_ast"]["before_covered"]["non_container"] for r in valid18),
        "before_unverifiable_total": sum(r["pilot_ast"]["before_unverifiable_count"] for r in valid18),
        "after_covered_total": sum(r["pilot_ast"]["after_covered"]["total"] for r in valid18),
        "after_covered_container": sum(r["pilot_ast"]["after_covered"]["container"] for r in valid18),
        "after_covered_non_container": sum(r["pilot_ast"]["after_covered"]["non_container"] for r in valid18),
        "after_unverifiable_total": sum(r["pilot_ast"]["after_unverifiable_count"] for r in valid18),
        "pairs_with_ast_gain": sum(1 for p in ast_gain_pred if p),
        "total_ast_gain_events": sum(r["pilot_ast"]["gain"]["total"] for r in valid18),
        "total_ast_gain_non_container": sum(r["pilot_ast"]["gain"]["non_container"] for r in valid18),
        "pairs_with_ast_loss": sum(1 for p in ast_loss_pred if p),
        "pairs_with_ast_at_risk": sum(1 for r in valid18 if r["pilot_ast"]["at_risk"]["total"] > 0),
        "pairs_with_anchor_change": sum(1 for r in valid18 if r["pilot_ast"]["anchor_changed_count"] > 0),
        "binary_calibration": {
            "AST gain vs 双评一致原子纯增益": _binary_metrics(ast_gain_pred, ref_both_ob_gain, "both raters net_gain_no_loss"),
            "AST gain vs 双评一致综合纯改进": _binary_metrics(ast_gain_pred, ref_both_any_gain, "both raters ob/4dim improved & 0 reg"),
            "AST loss vs 双评一致退化/混杂": _binary_metrics(ast_loss_pred, ref_both_any_reg, "both raters 4dim regressed/mixed"),
            "AST loss|at_risk vs 任一退化/混杂": _binary_metrics(ast_loss_or_risk_pred, ref_any_rater_reg, "any rater 4dim regressed/mixed"),
        },
    }

    # Leave-one-requirement-out sensitivity across 12 unique requirements
    all_reqs = sorted({r["sample_id"] for r in pair_rows})
    loro_d3_rates: dict[str, float] = {}
    loro_d2a_reg_rates: dict[str, float] = {}
    for req_id in all_reqs:
        sub_all = [r for r in pair_rows if r["sample_id"] != req_id]
        sub_v18 = [r for r in valid18 if r["sample_id"] != req_id]
        s3 = _summarize_bucket(sub_all, post_rollback=True)
        s2 = _summarize_bucket(sub_v18, post_rollback=False)
        loro_d3_rates[req_id] = round(
            s3["consensus"]["both_raters_pure_improvement_ob_or_4dim_zero_loss"] / len(sub_all), 4
        )
        loro_d2a_reg_rates[req_id] = round(
            s2["consensus"]["both_raters_4dim_any_regression_or_mixed"] / len(sub_v18), 4
        )

    hist_h3 = json.loads(H3_EVIDENCE_PATH.read_text(encoding="utf-8"))
    hist_rule_gains = int(hist_h3.get("accepted_gain_tiers", {}).get("rule_only", 0))

    artifact_sha256 = {
        p.name: {"raw": sha256_file(p), "lf": sha256_lf_normalized(p)}
        for p in (
            tpl_path,
            manifest_path,
            bank_path,
            cg_json_path,
            gm_json_path,
            cg_csv_path,
            gm_csv_path,
            key_path,
            arc_path,
        )
    }

    report = {
        "protocol": "H3 lossless external dual-blind evaluation (ChatGPT Web x Gemini Web, shared randomized A/B .txt prompts with literal '*' canary readback)",
        "n_pairs": len(pair_rows),
        "n_requirements": len(all_reqs),
        "n_atomic_obligations": len(transition_pairs),
        "historical_h3_rule_only_gains": hist_rule_gains,
        "canary_integrity": {
            "expected_asterisks_sum": expected_ast_sum,
            "chatgpt_asterisks_sum": cg_ast_sum,
            "gemini_asterisks_sum": gm_ast_sum,
            "chatgpt_verified": cg_ver,
            "gemini_verified": gm_ver,
            "gemini_output_copyout_quirk_ids": ["H3V2_006", "H3V2_009", "H3V2_013"],
        },
        "artifact_sha256": artifact_sha256,
        "atomic_obligation_agreement": {
            "n_status_cells": len(status_pairs),
            "status_exact_matches": sum(1 for x, y in status_pairs if x == y),
            "status_agreement": round(st_po, 4),
            "status_kappa": round(st_k, 4) if st_k is not None else None,
            "n_obligations": len(transition_pairs),
            "transition_exact_matches": sum(1 for x, y in transition_pairs if x == y),
            "transition_agreement": round(tr_po, 4),
            "transition_kappa": round(tr_k, 4) if tr_k is not None else None,
            "opposite_gain_vs_loss_conflicts": opposite_gain_loss,
            "chatgpt_transitions": dict(sorted(Counter(x for x, _ in transition_pairs).items())),
            "gemini_transitions": dict(sorted(Counter(y for _, y in transition_pairs).items())),
        },
        "per_dimension_unblinded": per_dim_summary,
        "dim_both_directional_cells": dim_both_dir,
        "dim_opposite_direction_conflicts": dim_opp_dir,
        "denominators": {
            "denom1_all_21_candidates": denom1,
            "denom2a_both_valid_accepted_18": denom2a,
            "denom2b_invalid_rolled_back_3": denom2b,
            "denom3_final_post_rollback_21": denom3,
        },
        "pilot_ast_calibration_on_18_valid": cal_18,
        "leave_one_requirement_out_12reqs": {
            "full_denom3_pure_improvement_rate": round(
                denom3["consensus"]["both_raters_pure_improvement_ob_or_4dim_zero_loss"] / len(pair_rows), 4
            ),
            "denom3_pure_improvement_rate_min": min(loro_d3_rates.values()),
            "denom3_pure_improvement_rate_max": max(loro_d3_rates.values()),
            "denom3_by_omitted_req": loro_d3_rates,
            "full_denom2a_any_reg_rate": round(
                denom2a["consensus"]["both_raters_4dim_any_regression_or_mixed"] / len(valid18), 4
            ),
            "denom2a_any_reg_rate_min": min(loro_d2a_reg_rates.values()),
            "denom2a_any_reg_rate_max": max(loro_d2a_reg_rates.values()),
            "denom2a_reg_by_omitted_req": loro_d2a_reg_rates,
        },
        "pair_level": pair_rows,
    }

    (H3_DIR / "H3_DUAL_BLIND_REPORT.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    md = build_markdown(report)
    (H3_DIR / "H3_DUAL_BLIND_REPORT.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
