"""
C1 Joint Outcomes Analysis on H2a 46 Shared Static Starts (Offline, Zero-API).

Aligns all 3 arms x 46 shared static starts = 138 trajectories (and all post-fork rounds)
from stage_c_controlled_v2_raw.tar.xz:
  - Arm A: whole_file_basic  (authorized target names, whole-file)
  - Arm B: whole_file        (localization snippets + line numbers, whole-file) -> B vs A isolates localization
  - Arm C: block_patch       (same localization, SEARCH/REPLACE local patch)    -> C vs B isolates return protocol

Links each start to A1/M5 compile evolution, hardened member-loss/kind-change diagnostics,
and B1 written obligation bank coverage, preserving original N=46 denominators and never
equating visible output compression with fidelity improvement.

Outputs (default: research/results/phase3_thesis_agent/c1_joint_outcomes/):
  - joint_outcomes.csv               (per-round aligned table: requirement, model, start_sha256, arm, round)
  - joint_outcomes_trajectory_138.csv (per-trajectory summary aligned across 46 shared starts x 3 arms)
  - c1_summary.json
  - C1_JOINT_OUTCOMES_REPORT.md
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import tarfile
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean
from typing import Any

from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult
from research.thesis_agent.scope_guard import (
    _compute_member_loss_in_edits,
    _package_sha256_map,
    build_candidate_snapshot,
    target_progress,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
ARCHIVE_PATH = REPO_ROOT / "research/results/archives/stage_c_controlled_v2_raw.tar.xz"
EXPECTED_ARCHIVE_SHA256 = "b7a10eda939ea7690fc4802532f140a92db6d5d1dabf8a9acbc2694156ed4592"
B1_OBLIGATIONS_CSV = REPO_ROOT / "research/results/phase3_thesis_agent/b1_obligations_v2/obligations_v2.csv"
DEFAULT_OUT = REPO_ROOT / "research/results/phase3_thesis_agent/c1_joint_outcomes"

ARMS_ORDER = ("whole_file_basic", "whole_file", "block_patch")
ARM_LABELS = {
    "whole_file_basic": "A_whole_file_basic",
    "whole_file": "B_whole_file_localized",
    "block_patch": "C_block_patch",
}
PROTOCOL_FAIL_REASONS = {
    "wrong_output_protocol",
    "unbalanced_braces",
    "extraction_failed",
    "truncated_output",
    "mismatched_block_name",
}
OOS_REASONS = {
    "out_of_scope_modification",
    "patch_target_out_of_scope",
}
UNVALIDATED_ERROR_SENTINEL = 999999


def is_header_parse_rejection(dec: str, ra: dict[str, Any], route: dict[str, Any]) -> bool:
    """Distinguish prompt-echo `Qualified::` header-parse rejections (target exists in authorization plan
    after stripping literal `Qualified::`) from confirmed out-of-scope edits."""
    if dec != "patch_target_out_of_scope":
        return False
    details = ra.get("decision_details") or (ra.get("patch_meta") or {}).get("details") or {}
    violated = details.get("violated_blocks") or []
    targets = set(((route.get("authorization_plan") or {}).get("target_spans") or {}).keys())
    if not violated or not targets:
        return False
    return all(
        isinstance(v, str) and v.startswith("Qualified::") and v[len("Qualified::") :] in targets
        for v in violated
    )


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_val(valid: bool, diags: list[dict[str, Any]], partial_model=None, semantic_model=None) -> SysMLValidationResult:
    d_objs = [
        SysMLDiagnostic(
            severity=str(d.get("severity") or "error"),
            kind=str(d.get("kind") or d.get("category") or "semantic"),
            message=str(d.get("message") or ""),
            line=d.get("line"),
            column=d.get("column"),
            offset=d.get("offset"),
            length=d.get("length"),
            code=d.get("code"),
        )
        for d in (diags or [])
    ]
    return SysMLValidationResult(
        valid=bool(valid),
        diagnostics=d_objs,
        semantic_model=semantic_model,
        partial_model=partial_model,
    )


def load_b1_counts() -> dict[str, int]:
    counts: Counter[str] = Counter()
    if B1_OBLIGATIONS_CSV.exists():
        with B1_OBLIGATIONS_CSV.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                counts[row["requirement"]] += 1
    return dict(counts)


def has_patch_plan(route: dict[str, Any]) -> bool:
    """Read the v2 archive's pre-generation plan, even if the candidate fails."""
    plan = route.get("authorization_plan") or {}
    return (
        route.get("plan_status", plan.get("plan_status")) == "scoped_patch_ready"
        and bool(route.get("scope_enforced", plan.get("scope_enforced")))
        and bool(route.get("block_patch_compatible", plan.get("block_patch_compatible")))
        and bool(route.get("allowed_blocks", plan.get("allowed_blocks")))
    )


def post_fork_visible_tokens(rec: dict[str, Any]) -> tuple[int, int]:
    """Return (r1_visible_output_tokens, post_fork_r2plus_visible_output_tokens)."""
    r1_tok = 0
    post_tok = 0
    for rd in rec.get("rounds") or []:
        llm = rd.get("llm") or {}
        ot = int(llm.get("output_tokens") or 0)
        if rd.get("round") == 1:
            r1_tok += ot
        else:
            post_tok += ot
    # Fallback when rejected rounds only live in total_output_tokens
    total_ot = int(rec.get("total_output_tokens") or 0)
    if post_tok == 0 and total_ot >= r1_tok:
        post_tok = total_ot - r1_tok
    return r1_tok, post_tok


def run_c1(out_dir: Path) -> None:
    archive_sha = sha256_file(ARCHIVE_PATH)
    if archive_sha != EXPECTED_ARCHIVE_SHA256:
        raise ValueError(f"Archive SHA-256 mismatch: {archive_sha}")

    b1_counts = load_b1_counts()
    arms_data: dict[str, dict[tuple[str, str], dict[str, Any]]] = defaultdict(dict)

    with tarfile.open(ARCHIVE_PATH, "r|xz") as tar:
        for m in tar:
            if not m.name.endswith("/thesis_agent.jsonl") or "/h2a_patch_protocol/" not in m.name:
                continue
            _, _study, arm, _mdir, _ = m.name.split("/")
            for line in tar.extractfile(m):
                rec = json.loads(line)
                arms_data[arm][(rec["model"], rec["sample_id"])] = rec

    keys = sorted(arms_data["block_patch"].keys(), key=lambda k: (k[1], k[0]))
    if len(keys) != 46:
        raise ValueError(f"Expected 46 H2a shared static starts, got {len(keys)}")
    for arm in ARMS_ORDER:
        if set(arms_data[arm].keys()) != set(keys):
            raise ValueError(f"Arm {arm} key mismatch")

    round_rows: list[dict[str, Any]] = []
    traj_rows: list[dict[str, Any]] = []
    arm_summary: dict[str, dict[str, Any]] = {}

    for arm in ARMS_ORDER:
        arm_summary[arm] = {
            "arm_label": ARM_LABELS[arm],
            "n_shared_starts": len(keys),
            "n_starts_in_b1_12req_bank": 0,
            "r2_plannable_starts": 0,
            "final_valid": 0,
            "final_invalid": 0,
            "joint_valid_and_retained_human_verified": 0,
            "joint_valid_with_suspected_structural_loss": 0,
            "joint_valid_unverified_needs_human_review": 0,
            "joint_invalid_failed": 0,
            "trajs_with_protocol_failure": 0,
            "trajs_with_header_parse_rejection": 0,
            "trajs_with_actual_out_of_scope": 0,
            "trajs_with_ambiguous_scope": 0,
            "trajs_with_hardened_s1_overturn_false_rej": 0,
            "post_fork_round_count": 0,
            "protocol_failure_rounds": 0,
            "header_parse_rejection_rounds": 0,
            "actual_oos_rounds": 0,
            "unvalidated_sentinel_rounds": 0,
            "hardened_s1_overturn_rounds": 0,
            "mean_total_visible_output_tokens": 0.0,
            "mean_post_fork_visible_output_tokens": 0.0,
            "r2_decision_counts": Counter(),
            "stop_reason_counts": Counter(),
        }

    total_toks_by_arm: dict[str, list[int]] = defaultdict(list)
    post_toks_by_arm: dict[str, list[int]] = defaultdict(list)

    for start_idx, k in enumerate(keys, 1):
        model, req_id = k
        start_id = f"H2A_{start_idx:02d}"
        start_sha = arms_data["block_patch"][k]["agent_audit"]["round_audits"][0]["candidate_sha256"]
        in_b1 = req_id in b1_counts
        n_b1_obs = b1_counts.get(req_id, 0)

        for arm in ARMS_ORDER:
            rec = arms_data[arm][k]
            ras = rec["agent_audit"]["round_audits"]
            assert ras[0]["candidate_sha256"] == start_sha
            if ras[1]["route"]["authorization_plan"] != arms_data["block_patch"][k]["agent_audit"]["round_audits"][1]["route"]["authorization_plan"]:
                raise ValueError(f"R2 plan mismatch: {k} / {arm}")
            rd_by_r = {rd["round"]: rd for rd in rec["rounds"]}

            r1_src = rd_by_r[1].get("source", "")
            r1_diags = rd_by_r[1].get("diagnostics", [])
            r1_pm = rd_by_r[1].get("partial_model")
            r1_sm = rd_by_r[1].get("semantic_model")
            r1_err = int(ras[0]["candidate_error_count"] or 0)

            best_src = r1_src
            best_diags = r1_diags
            best_pm = r1_pm
            best_sm = r1_sm
            best_err = r1_err
            best_syn = int(ras[0]["candidate_syntax_errors"] or 0)
            best_sha = start_sha

            st = arm_summary[arm]
            if in_b1:
                st["n_starts_in_b1_12req_bank"] += 1

            traj_proto_fail = False
            traj_header_parse = False
            traj_oos = False
            traj_ambig = False
            traj_overturn = False
            r2_plannable = False

            for idx in range(1, len(ras)):
                ra = ras[idx]
                rnd = int(ra["round"])
                route = ra.get("route") or {}
                dec = str(ra.get("decision_reason") or "")
                accepted = bool(ra.get("accepted"))
                cand_src = ra.get("candidate_source") or ""
                cand_diags = ra.get("candidate_diagnostics") or []
                cand_valid = bool(ra.get("candidate_valid"))
                raw_cand_err = ra.get("candidate_error_count")
                is_sentinel_err = isinstance(raw_cand_err, int) and raw_cand_err >= UNVALIDATED_ERROR_SENTINEL
                cand_err_val: int | None = None if (raw_cand_err is None or is_sentinel_err) else int(raw_cand_err)
                cand_err = int(raw_cand_err or 0)
                cand_syn = int(ra.get("candidate_syntax_errors") or 0)
                cand_sha = str(ra.get("candidate_sha256") or "")

                # Planning precedes extraction and candidate validation.
                plannable = has_patch_plan(route)
                if rnd == 2 and plannable:
                    r2_plannable = True
                    st["r2_plannable_starts"] += 1
                if rnd == 2:
                    st["r2_decision_counts"][dec] += 1

                is_proto = dec in PROTOCOL_FAIL_REASONS
                is_hdr_parse = is_header_parse_rejection(dec, ra, route)
                is_oos = (dec in OOS_REASONS) and (not is_hdr_parse)
                is_ambig = dec == "ambiguous_authorization_scope"
                st["post_fork_round_count"] += 1
                if is_sentinel_err:
                    st["unvalidated_sentinel_rounds"] += 1
                if is_proto:
                    traj_proto_fail = True
                    st["protocol_failure_rounds"] += 1
                if is_hdr_parse:
                    traj_header_parse = True
                    st["header_parse_rejection_rounds"] += 1
                if is_oos:
                    traj_oos = True
                    st["actual_oos_rounds"] += 1
                if is_ambig:
                    traj_ambig = True

                # Check member loss / kind change / hardened S1 overturn
                mloss: dict[str, Any] = {}
                kadv: dict[str, Any] = {}
                hardened_overturn = False
                if cand_src and ra.get("candidate_extracted_ok"):
                    b_snap = build_candidate_snapshot(
                        round_idx=1, source=best_src, extracted_ok=True, truncated=False,
                        val_result=make_val(False, best_diags, best_pm, best_sm),
                    )
                    c_snap = build_candidate_snapshot(
                        round_idx=rnd, source=cand_src, extracted_ok=True, truncated=False,
                        val_result=make_val(cand_valid, cand_diags),
                    )
                    b_scopes = {**b_snap.block_sha256, **_package_sha256_map(best_src)}
                    c_scopes = {**c_snap.block_sha256, **_package_sha256_map(cand_src)}
                    mloss, kadv = _compute_member_loss_in_edits(best_src, b_scopes, cand_src, c_scopes)
                    if dec == "static_progress_unverified" and best_syn == 0 and cand_syn == 0 and cand_err < best_err:
                        ev = target_progress(b_snap, c_snap)
                        if ev["resolved"] > 0 and not ev["new_in_edits"] and not ev.get("member_loss_in_edits"):
                            hardened_overturn = True
                            traj_overturn = True
                            st["hardened_s1_overturn_rounds"] += 1

                round_outcome = (
                    "valid_with_suspected_loss"
                    if (accepted and cand_valid and mloss)
                    else "valid_unverified_needs_human_review"
                    if (accepted and cand_valid)
                    else "accepted_intermediate_static"
                    if accepted
                    else "rejected_candidate"
                )

                round_rows.append(
                    {
                        "start_id": start_id,
                        "requirement": req_id,
                        "model": model,
                        "start_sha256": start_sha[:12],
                        "arm": arm,
                        "arm_label": ARM_LABELS[arm],
                        "round": rnd,
                        "in_b1_12req_bank": in_b1,
                        "n_b1_atomic_obligations": n_b1_obs,
                        "route": route.get("route", ""),
                        "plannable": plannable,
                        "before_errors": best_err,
                        "candidate_errors": "" if cand_err_val is None else cand_err_val,
                        "candidate_syntax_errors": "" if is_sentinel_err else cand_syn,
                        "candidate_valid": cand_valid,
                        "accepted": accepted,
                        "decision_reason": dec,
                        "is_protocol_failure": is_proto,
                        "is_header_parse_rejection": is_hdr_parse,
                        "is_actual_out_of_scope": is_oos,
                        "hardened_s1_overturn_false_rej": hardened_overturn,
                        "has_member_loss_in_edits": bool(mloss),
                        "has_kind_change_advisory": bool(kadv),
                        "member_loss_in_edits": json.dumps(mloss, ensure_ascii=False),
                        "kind_change_advisory": json.dumps(kadv, ensure_ascii=False),
                        "round_joint_outcome": round_outcome,
                        "candidate_sha256": cand_sha[:12],
                    }
                )

                if accepted:
                    if rnd in rd_by_r:
                        best_src = rd_by_r[rnd].get("source", "")
                        best_diags = rd_by_r[rnd].get("diagnostics", [])
                        best_pm = rd_by_r[rnd].get("partial_model")
                        best_sm = rd_by_r[rnd].get("semantic_model")
                    best_err = cand_err
                    best_syn = cand_syn
                    best_sha = str(ra["best_sha256"])

            # End-to-end cumulative comparison: R1 start -> final retained state
            final_valid = bool(rec.get("valid"))
            cum_mloss: dict[str, Any] = {}
            cum_kadv: dict[str, Any] = {}
            if final_valid and best_sha != start_sha:
                r1_snap = build_candidate_snapshot(
                    round_idx=1, source=r1_src, extracted_ok=True, truncated=False,
                    val_result=make_val(False, r1_diags, r1_pm, r1_sm),
                )
                fin_snap = build_candidate_snapshot(
                    round_idx=rec["rounds"][-1]["round"], source=best_src, extracted_ok=True, truncated=False,
                    val_result=make_val(True, best_diags, best_pm, best_sm),
                )
                r1_scopes = {**r1_snap.block_sha256, **_package_sha256_map(r1_src)}
                fin_scopes = {**fin_snap.block_sha256, **_package_sha256_map(best_src)}
                cum_mloss, cum_kadv = _compute_member_loss_in_edits(r1_src, r1_scopes, best_src, fin_scopes)

            if not final_valid:
                joint_cat = "invalid_failed"
                st["final_invalid"] += 1
                st["joint_invalid_failed"] += 1
            elif cum_mloss:
                joint_cat = "valid_with_suspected_structural_loss"
                st["final_valid"] += 1
                st["joint_valid_with_suspected_structural_loss"] += 1
            else:
                # Zero automated structural/member loss detected, but human written-obligation review not yet performed
                joint_cat = "valid_unverified_needs_human_review"
                st["final_valid"] += 1
                st["joint_valid_unverified_needs_human_review"] += 1

            if traj_proto_fail:
                st["trajs_with_protocol_failure"] += 1
            if traj_header_parse:
                st["trajs_with_header_parse_rejection"] += 1
            if traj_oos:
                st["trajs_with_actual_out_of_scope"] += 1
            if traj_ambig:
                st["trajs_with_ambiguous_scope"] += 1
            if traj_overturn:
                st["trajs_with_hardened_s1_overturn_false_rej"] += 1

            r1_tok, post_tok = post_fork_visible_tokens(rec)
            tot_tok = int(rec.get("total_output_tokens") or 0)
            total_toks_by_arm[arm].append(tot_tok)
            post_toks_by_arm[arm].append(post_tok)
            st["stop_reason_counts"][rec["agent_audit"]["stop_reason"]] += 1

            traj_rows.append(
                {
                    "start_id": start_id,
                    "requirement": req_id,
                    "model": model,
                    "start_sha256": start_sha[:12],
                    "arm": arm,
                    "arm_label": ARM_LABELS[arm],
                    "in_b1_12req_bank": in_b1,
                    "n_b1_atomic_obligations": n_b1_obs,
                    "r1_static_errors": r1_err,
                    "r2_plannable": r2_plannable,
                    "r2_decision": ras[1].get("decision_reason") if len(ras) > 1 else "none",
                    "requests_used": rec["agent_audit"]["llm_http_attempts_total"],
                    "final_valid": final_valid,
                    "stop_reason": rec["agent_audit"]["stop_reason"],
                    "had_protocol_failure": traj_proto_fail,
                    "had_header_parse_rejection": traj_header_parse,
                    "had_actual_out_of_scope": traj_oos,
                    "had_ambiguous_scope": traj_ambig,
                    "had_hardened_s1_overturn_false_rej": traj_overturn,
                    "cumulative_member_loss_flag": bool(cum_mloss),
                    "cumulative_kind_change_flag": bool(cum_kadv),
                    "cumulative_member_loss": json.dumps(cum_mloss, ensure_ascii=False),
                    "cumulative_kind_change": json.dumps(cum_kadv, ensure_ascii=False),
                    "joint_outcome": joint_cat,
                    "total_visible_output_tokens": tot_tok,
                    "r1_visible_output_tokens": r1_tok,
                    "post_fork_visible_output_tokens": post_tok,
                    "final_retained_sha256": best_sha[:12],
                }
            )

    for arm in ARMS_ORDER:
        arm_summary[arm]["mean_total_visible_output_tokens"] = round(fmean(total_toks_by_arm[arm]), 1)
        arm_summary[arm]["mean_post_fork_visible_output_tokens"] = round(fmean(post_toks_by_arm[arm]), 1)
        arm_summary[arm]["r2_decision_counts"] = dict(sorted(arm_summary[arm]["r2_decision_counts"].items()))
        arm_summary[arm]["stop_reason_counts"] = dict(sorted(arm_summary[arm]["stop_reason_counts"].items()))

    # Paired contrasts: B vs A (localization) and C vs B (return protocol)
    def paired_contrast(arm_x: str, arm_y: str) -> dict[str, Any]:
        tx = {(r["model"], r["requirement"]): r for r in traj_rows if r["arm"] == arm_x}
        ty = {(r["model"], r["requirement"]): r for r in traj_rows if r["arm"] == arm_y}
        valid_pairs = Counter(f"{int(tx[k]['final_valid'])}->{int(ty[k]['final_valid'])}" for k in keys)
        loss_pairs = Counter(
            f"{int(tx[k]['cumulative_member_loss_flag'])}->{int(ty[k]['cumulative_member_loss_flag'])}"
            for k in keys
            if tx[k]["final_valid"] and ty[k]["final_valid"]
        )
        return {
            "contrast": f"{ARM_LABELS[arm_y]} vs {ARM_LABELS[arm_x]}",
            "n_starts": len(keys),
            "final_valid_x": sum(tx[k]["final_valid"] for k in keys),
            "final_valid_y": sum(ty[k]["final_valid"] for k in keys),
            "final_valid_paired_counts": dict(sorted(valid_pairs.items())),
            "both_valid_n": sum(1 for k in keys if tx[k]["final_valid"] and ty[k]["final_valid"]),
            "both_valid_member_loss_paired": dict(sorted(loss_pairs.items())),
            "mean_post_fork_tokens_x": round(fmean(tx[k]["post_fork_visible_output_tokens"] for k in keys), 1),
            "mean_post_fork_tokens_y": round(fmean(ty[k]["post_fork_visible_output_tokens"] for k in keys), 1),
        }

    contrasts = {
        "B_vs_A_localization_hints": paired_contrast("whole_file_basic", "whole_file"),
        "C_vs_B_return_protocol": paired_contrast("whole_file", "block_patch"),
    }

    out_dir.mkdir(parents=True, exist_ok=True)

    def write_csv(name: str, rows: list[dict[str, Any]]) -> None:
        with (out_dir / name).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    write_csv("joint_outcomes.csv", round_rows)
    write_csv("joint_outcomes_trajectory_138.csv", traj_rows)

    summary = {
        "evidence_baseline": "70a3f0b",
        "stage_c_archive_sha256": archive_sha,
        "n_shared_static_starts": len(keys),
        "n_unique_requirements": len({k[1] for k in keys}),
        "n_starts_in_b1_12req_bank": sum(1 for k in keys if k[1] in b1_counts),
        "n_round_rows": len(round_rows),
        "arms": arm_summary,
        "paired_contrasts": contrasts,
        "human_obligation_audit_status": (
            "Zero trajectories in H2a have completed dual-human written-obligation scoring yet; therefore all "
            "compiled-valid outputs without detected structural member loss are strictly reported under "
            "`valid_unverified_needs_human_review`, NOT as verified fidelity preservation."
        ),
    }
    (out_dir / "c1_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    b_vs_a = contrasts["B_vs_A_localization_hints"]
    c_vs_b = contrasts["C_vs_B_return_protocol"]

    md = [
        "# C1 联合结果分析报告：H2a 46 个共享静态起点的定位提示与返回协议对照",
        "",
        f"**日期**：2026-12-16 ｜ **证据基准**：`70a3f0b` ｜ **分母**：`46` 个共享静态起点（覆盖 `{summary['n_unique_requirements']}` 条需求；其中 `{summary['n_starts_in_b1_12req_bank']}` 个起点落在 B1 12 题校准库中） ｜ **模式**：100% 离线复算",
        "",
        "> 对应 `RESEARCH_PLAN.md` **C1**：在 46 个共享静态起点上，以 **B 对 A** 检验定位提示（授权片段+行号），以 **C 对 B** 检验返回协议（`SEARCH/REPLACE` 局部补丁 vs 全文）；保留原始 `N=46` 分母，严格区分“编译通过且人工核验保留 / 通过但疑似有损 / 通过但未完成人工义务核验 / 编译未通过”，**严禁将可见输出量压缩外推为工程保真提升**。",
        "",
        "## 1. 三臂总表（保留原始分母 `N=46`）",
        "",
        "共享起点在选样时已要求可规划。逐起点核对三臂第 2 轮授权计划一致。下表仅反映入组后的条件结果。",
        "共享首稿取自缓存，归档未计其可见输出，首轮计数 0 仅为复用占位。两列输出均为分叉后每条轨迹的平均可见 token。",
        "",
        "| 实验臂 | 终态通过 (/46) | 通过且人工核验保留 | 通过但检出结构成员缺失 (疑似有损) | 通过且无结构缺失 (待人工核验) | 编译未通过 | 协议失败轨迹 | 目标头解析拒绝 (`Qualified::`) | 已确认越界轨迹 | 范围歧义轨迹 | 加固版 S1 翻案(规则变化) | 本次记录可见输出 (tokens) | 分叉后可见输出 (tokens) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for arm in ARMS_ORDER:
        v = arm_summary[arm]
        md.append(
            f"| `{v['arm_label']}` | **{v['final_valid']}/46** | {v['joint_valid_and_retained_human_verified']} | "
            f"{v['joint_valid_with_suspected_structural_loss']} | {v['joint_valid_unverified_needs_human_review']} | "
            f"{v['joint_invalid_failed']} | {v['trajs_with_protocol_failure']} ({v['protocol_failure_rounds']}轮) | "
            f"{v['trajs_with_header_parse_rejection']} ({v['header_parse_rejection_rounds']}轮) | "
            f"{v['trajs_with_actual_out_of_scope']} ({v['actual_oos_rounds']}轮) | {v['trajs_with_ambiguous_scope']} | "
            f"{v['trajs_with_hardened_s1_overturn_false_rej']} ({v['hardened_s1_overturn_rounds']}轮) | "
            f"{v['mean_total_visible_output_tokens']} | **{v['mean_post_fork_visible_output_tokens']}** |"
        )

    md += [
        "",
        "## 2. 两项受控配对对照（`N=46` 共享静态起点）",
        "",
        "### 2.1 B 对 A（`whole_file` vs `whole_file_basic`）：检验定位提示",
        f"- **终态通过率**：A=`{b_vs_a['final_valid_x']}/46` vs B=`{b_vs_a['final_valid_y']}/46`（配对转移 `{b_vs_a['final_valid_paired_counts']}`，B 少通过 4 个起点，说明在全文输出下仅增加片段/行号定位提示未带来净通过率收益）。",
        f"- **共同通过子集（`N={b_vs_a['both_valid_n']}`）的结构成员缺失配对**：`{b_vs_a['both_valid_member_loss_paired']}`。",
        f"- **分叉后可见输出量**：A=`{b_vs_a['mean_post_fork_tokens_x']}` vs B=`{b_vs_a['mean_post_fork_tokens_y']}` tokens。",
        "",
        "### 2.2 C 对 B（`block_patch` vs `whole_file`）：检验返回协议",
        f"- **终态通过率**：B=`{c_vs_b['final_valid_x']}/46` vs C=`{c_vs_b['final_valid_y']}/46`（配对转移 `{c_vs_b['final_valid_paired_counts']}`，局部补丁多通过 3 个起点，但仍略低于基础全文 A 的 32/46）。",
        f"- **协议失败、目标头解析拒绝与已确认越界分列**：`block_patch` 触发协议失败（`wrong_output_protocol` / `unbalanced_braces`）共 **{arm_summary['block_patch']['trajs_with_protocol_failure']} 条轨迹**（{arm_summary['block_patch']['protocol_failure_rounds']} 轮），另有 **{arm_summary['block_patch']['trajs_with_header_parse_rejection']} 条轨迹**（{arm_summary['block_patch']['header_parse_rejection_rounds']} 轮，均为 `dev_src04_041` 的 `Qualified::AllocationTest::allocation2` 前缀解析拒绝——去前缀后命中授权表，因仅有拒绝日志既不计作已确认越界亦不推断补丁合规），已确认越界轨迹为 **{arm_summary['block_patch']['trajs_with_actual_out_of_scope']} 条**（B 为 {arm_summary['whole_file']['trajs_with_actual_out_of_scope']} 条，A 为 {arm_summary['whole_file_basic']['trajs_with_actual_out_of_scope']} 条）。注：`joint_outcomes.csv` 已将 `{sum(arm_summary[a]['unvalidated_sentinel_rounds'] for a in ARMS_ORDER)}` 条未验证占位值（原 `1000000`）置空以免污染错数统计。",
        f"- **分叉后可见输出量**：C=`{c_vs_b['mean_post_fork_tokens_y']}` tokens 均值低于 B=`{c_vs_b['mean_post_fork_tokens_x']}` tokens（约压缩 `{100*(1 - c_vs_b['mean_post_fork_tokens_y']/max(1, c_vs_b['mean_post_fork_tokens_x'])):.1f}%`），但这仅反映**可见输出 token 节省**，**不可据此推断工程语义保真更高**。",
        "",
        "## 3. 审慎边界声明",
        "",
        "- 目前 H2a 三臂的终态输出尚未完成双人人工需求义务盲评，因此上表将全部“编译通过且未检出结构成员缺失”的样本如实记入**通过但未完成人工核验**（`valid_unverified_needs_human_review`），并将检出命名成员缺失的编译通过样本单列为**疑似有损**（`valid_with_suspected_structural_loss`）移交 B2 逐项核验。",
        f"- 完整逐轮对齐明细见 [`joint_outcomes.csv`](joint_outcomes.csv)（{len(round_rows)} 轮），轨迹级总表见 [`joint_outcomes_trajectory_138.csv`](joint_outcomes_trajectory_138.csv)（138 条轨迹）。",
    ]
    (out_dir / "C1_JOINT_OUTCOMES_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(f"C1 complete: {len(keys)} starts x 3 arms = {len(traj_rows)} trajs, {len(round_rows)} post-fork rounds -> {out_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    run_c1(parser.parse_args().out)
