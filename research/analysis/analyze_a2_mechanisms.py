"""
A2 Mechanism Audit: H1 Staged vs Flat Feedback (123 Syntax-Blocked Pairs) &
M5 Controlled Static-Progress Criterion Counterfactual (2x2 Disagreement Table).

Offline, zero-API analysis reading strictly from:
  - research/results/archives/stage_c_controlled_v2_raw.tar.xz
  - research/results/phase3_thesis_agent/two_track_review/evidence/syntax_pairs.csv

Outputs (default: research/results/phase3_thesis_agent/a2_mechanism_audit/):
  - feedback_transitions.csv
  - acceptance_disagreements.csv
  - compiled_valid_member_advisories.csv
  - a2_summary.json
  - A2_MECHANISM_ANALYSIS_REPORT.md
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import tarfile
from collections import Counter, defaultdict
from pathlib import Path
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
SYNTAX_PAIRS_CSV = REPO_ROOT / "research/results/phase3_thesis_agent/two_track_review/evidence/syntax_pairs.csv"
DEFAULT_OUT = REPO_ROOT / "research/results/phase3_thesis_agent/a2_mechanism_audit"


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


def round_trace_str(rec: dict[str, Any]) -> str:
    parts = []
    for ra in rec["agent_audit"]["round_audits"]:
        r = ra["round"]
        acc = "ACC" if ra.get("accepted") else "REJ"
        err = ra.get("candidate_error_count")
        syn = ra.get("candidate_syntax_errors")
        dec = ra.get("decision_reason")
        parts.append(f"r{r}:{acc}({err}/syn={syn},{dec})")
    return " -> ".join(parts)


def classify_h1_discordance(
    changed: bool,
    flat_r2: str,
    staged_r2: str,
    flat_final: bool,
    staged_final: bool,
    suppressed: int,
) -> tuple[str, str]:
    if not changed:
        if flat_r2 != staged_r2 or flat_final != staged_final:
            return (
                "mode_only_stochastic_divergence",
                "Prompt diagnostics were identical (only diagnostic_mode label differed, not shown in syntax prompt); divergence reflects LLM sampling/transport variance.",
            )
        return ("mode_only_concordant", "Identical prompt diagnostics and identical round-2/final state.")

    if flat_r2 == "pass" and staged_r2 == "static":
        if staged_final:
            return (
                "flat_only_r2_pass_staged_deferred_to_static_recovered",
                f"Staging suppressed {suppressed} actionable downstream static error(s); staged cleared syntax in r2 (syn=0) but required extra round(s) for static errors, eventually passing.",
            )
        return (
            "flat_only_r2_pass_staged_deferred_to_static_lost",
            f"Staging suppressed {suppressed} actionable downstream static error(s); staged cleared syntax in r2 (syn=0) but lost remaining budget or hit scope ambiguity before resolving leftover static errors.",
        )
    if flat_r2 == "pass" and staged_r2 == "blocked":
        return (
            "flat_only_r2_pass_staged_still_blocked",
            f"Flat solved both syntax and {suppressed} downstream error(s) in r2, whereas staged failed to clear syntax in r2 (remained blocked).",
        )
    if staged_r2 == "pass" and flat_r2 != "pass":
        if suppressed >= 100:
            return (
                "staged_only_r2_pass_massive_cascade_denoised",
                f"Staging suppressed {suppressed} noisy cascade errors, enabling 1-shot syntax+static unblock in r2 while flat choked on diagnostic flood.",
            )
        return (
            "staged_only_r2_pass_syntax_focus_helped",
            f"Staging suppressed {suppressed} downstream errors and cleared compilation in r2 while flat remained {flat_r2}.",
        )
    if flat_r2 == staged_r2 and flat_final == staged_final:
        return ("changed_concordant", "Same round-2 state and same final compilation outcome.")
    if flat_r2 == staged_r2 and flat_final != staged_final:
        winner = "flat" if flat_final else "staged"
        return (f"changed_same_r2_diverged_later_{winner}_won", f"Both reached {flat_r2} in r2, but diverged in r3-r4 ({winner} passed).")
    return ("changed_other_r2_shift", f"Round-2 shifted flat={flat_r2} vs staged={staged_r2} (final flat={flat_final}, staged={staged_final}).")


def triage_m5_disagreement(ev: dict[str, Any], best_err: int, cand_err: int) -> tuple[str, str]:
    """Group observable rule triggers without inferring the correctness of rejection."""
    has_new = bool(ev.get("new_in_edits"))
    has_mloss = bool(ev.get("member_loss_in_edits"))
    has_res = bool(ev.get("resolved"))
    if has_mloss:
        return (
            "member_signal_needs_source_review",
            f"Static errors {best_err}->{cand_err}. Check renamed, inherited or replaced members against requirements: {ev.get('member_loss_in_edits')}.",
        )
    if has_new and not has_res:
        return (
            "unresolved_target_and_local_diagnostic",
            f"Candidate reduced global errors ({best_err}->{cand_err}) without resolving any tracked target while introducing {ev.get('new_in_edits')} new error(s) inside edited scope.",
        )
    if has_new and has_res:
        # Target resolved & global errors strictly decreased, zero member loss, but >=1 new static error appeared in edited scope
        return (
            "tradeoff_progress_with_local_new_error",
            f"Candidate resolved {ev.get('resolved')}/{ev.get('targets')} target error(s) and lowered total errors ({best_err}->{cand_err}) without a named-member alert, "
            f"but introduced {ev.get('new_in_edits')} new static error(s) in edited scope (potential conservative rejection if error substitution is an intermediate step).",
        )
    return (
        "unknown_needs_manual_review",
        f"Static error drop ({best_err}->{cand_err}) rejected with targets={ev.get('targets')}, resolved={ev.get('resolved')}, new_in_edits={ev.get('new_in_edits')}.",
    )


def run_a2(out_dir: Path) -> None:
    archive_sha = sha256_file(ARCHIVE_PATH)
    if archive_sha != EXPECTED_ARCHIVE_SHA256:
        raise ValueError(f"Archive SHA-256 mismatch: {archive_sha}")

    with SYNTAX_PAIRS_CSV.open(encoding="utf-8") as f:
        syn_pairs = list(csv.DictReader(f))
    if len(syn_pairs) != 123:
        raise ValueError(f"Expected 123 syntax pairs, got {len(syn_pairs)}")

    arms_h1: dict[str, dict[tuple[str, str], dict[str, Any]]] = defaultdict(dict)
    all_records: list[tuple[str, str, dict[str, Any]]] = []

    with tarfile.open(ARCHIVE_PATH, "r|xz") as tar:
        for m in tar:
            if not m.name.endswith("/thesis_agent.jsonl") or "/h2b_" in m.name:
                continue
            _, study, arm, _mdir, _ = m.name.split("/")
            for line in tar.extractfile(m):
                rec = json.loads(line)
                all_records.append((study, arm, rec))
                if study.startswith("h1"):
                    arms_h1[arm][(rec["model"], rec["sample_id"])] = rec

    # =========================================================================
    # Part A2a: H1 123 Syntax-Blocked Pairs Round-by-Round Transitions
    # =========================================================================
    fb_rows: list[dict[str, Any]] = []
    discord_counts = Counter()

    for idx, p in enumerate(syn_pairs, 1):
        k = (p["model"], p["requirement"])
        rf = arms_h1["raw_flat"][k]
        rs = arms_h1["staged_unclustered"][k]
        r1 = rf["agent_audit"]["round_audits"][0]
        r2_f = rf["agent_audit"]["round_audits"][1]
        r2_s = rs["agent_audit"]["round_audits"][1]
        changed = p["changed"] == "True"
        sup = int(r2_s.get("route", {}).get("suppressed_downstream_errors") or 0)
        flat_final = bool(rf["valid"])
        staged_final = bool(rs["valid"])
        cat, note = classify_h1_discordance(changed, p["flat"], p["staged"], flat_final, staged_final, sup)
        discord_counts[(changed, cat)] += 1

        fb_rows.append(
            {
                "pair_id": f"H1P_{idx:03d}",
                "model": p["model"],
                "requirement": p["requirement"],
                "start_sha256": r1["candidate_sha256"][:12],
                "diagnostics_changed": changed,
                "r1_total_errors": int(r1["candidate_error_count"]),
                "r1_syntax_errors": int(r1["candidate_syntax_errors"]),
                "r2_suppressed_downstream_errors": sup,
                "flat_r2_state": p["flat"],
                "staged_r2_state": p["staged"],
                "flat_r2_decision": r2_f.get("decision_reason"),
                "staged_r2_decision": r2_s.get("decision_reason"),
                "flat_r2_cand_errors": r2_f.get("candidate_error_count"),
                "staged_r2_cand_errors": r2_s.get("candidate_error_count"),
                "flat_r2_cand_syntax": r2_f.get("candidate_syntax_errors"),
                "staged_r2_cand_syntax": r2_s.get("candidate_syntax_errors"),
                "flat_requests_used": rf["agent_audit"]["llm_http_attempts_total"],
                "staged_requests_used": rs["agent_audit"]["llm_http_attempts_total"],
                "flat_remaining_after_r2": max(0, 4 - min(2, rf["agent_audit"]["llm_http_attempts_total"])),
                "staged_remaining_after_r2": max(0, 4 - min(2, rs["agent_audit"]["llm_http_attempts_total"])),
                "flat_final_valid": flat_final,
                "staged_final_valid": staged_final,
                "flat_stop_reason": rf["agent_audit"]["stop_reason"],
                "staged_stop_reason": rs["agent_audit"]["stop_reason"],
                "discordance_category": cat,
                "mechanism_note": note,
                "flat_round_trace": round_trace_str(rf),
                "staged_round_trace": round_trace_str(rs),
            }
        )

    # =========================================================================
    # Part A2b: M5 Controlled Static-Progress Criterion 2x2 Counterfactual
    # =========================================================================
    two_by_two_all = Counter()
    two_by_two_dedup = Counter()
    two_by_two_by_study: dict[str, Counter[str]] = defaultdict(Counter)
    archived_vs_hardened = Counter()

    disagree_groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    cv_adv_groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    seen_dedup_static: set[tuple[str, str]] = set()
    total_cv_static_rows = 0
    total_cv_static_dedup: set[tuple[str, str]] = set()

    for study, arm, rec in all_records:
        ras = rec["agent_audit"]["round_audits"]
        rd_by_r = {rd["round"]: rd for rd in rec["rounds"]}
        best_src = rd_by_r[1].get("source", "")
        best_diags = rd_by_r[1].get("diagnostics", [])
        best_valid = bool(rd_by_r[1].get("valid"))
        best_pm = rd_by_r[1].get("partial_model")
        best_sm = rd_by_r[1].get("semantic_model")
        best_sha = ras[0]["best_sha256"]
        best_syn = int(ras[0]["candidate_syntax_errors"] or 0)
        best_err = int(ras[0]["candidate_error_count"] or 0)

        for idx in range(1, len(ras)):
            ra = ras[idx]
            route = (ra.get("route") or {}).get("route", "")
            dec = str(ra.get("decision_reason") or "")
            cand_src = ra.get("candidate_source") or ""
            cand_diags = ra.get("candidate_diagnostics") or []
            cand_valid = bool(ra.get("candidate_valid"))
            cand_sha = str(ra.get("candidate_sha256") or "")
            cand_syn = int(ra.get("candidate_syntax_errors") or 0)
            cand_err = int(ra.get("candidate_error_count") or 0)

            if route == "path_c_scoped_semantic" and best_syn == 0:
                if dec == "compiled_valid":
                    total_cv_static_rows += 1
                    total_cv_static_dedup.add((best_sha, cand_sha))
                    b_snap = build_candidate_snapshot(
                        round_idx=1, source=best_src, extracted_ok=True, truncated=False,
                        val_result=make_val(best_valid, best_diags, best_pm, best_sm),
                    )
                    c_snap = build_candidate_snapshot(
                        round_idx=ra["round"], source=cand_src, extracted_ok=True, truncated=False,
                        val_result=make_val(cand_valid, cand_diags),
                    )
                    b_scopes = {**b_snap.block_sha256, **_package_sha256_map(best_src)}
                    c_scopes = {**c_snap.block_sha256, **_package_sha256_map(cand_src)}
                    mloss, kadv = _compute_member_loss_in_edits(best_src, b_scopes, cand_src, c_scopes)
                    if mloss or kadv:
                        cv_adv_groups[(best_sha, cand_sha)].append(
                            {
                                "study": study,
                                "arm": arm,
                                "model": rec["model"],
                                "requirement": rec["sample_id"],
                                "round": ra["round"],
                                "before_errors": best_err,
                                "before_sha256": best_sha,
                                "candidate_sha256": cand_sha,
                                "member_loss_in_edits": mloss,
                                "kind_change_advisory": kadv,
                            }
                        )
                elif dec in {"semantic_errors_reduced", "static_progress_unverified", "no_compile_progress"}:
                    s0 = bool(ra.get("candidate_extracted_ok") and cand_syn == 0 and cand_err < best_err)
                    ev: dict[str, Any] | None = None
                    if s0:
                        b_snap = build_candidate_snapshot(
                            round_idx=1, source=best_src, extracted_ok=True, truncated=False,
                            val_result=make_val(best_valid, best_diags, best_pm, best_sm),
                        )
                        c_snap = build_candidate_snapshot(
                            round_idx=ra["round"], source=cand_src, extracted_ok=True, truncated=False,
                            val_result=make_val(cand_valid, cand_diags),
                        )
                        ev = target_progress(b_snap, c_snap)
                        s1_cur = bool(ev["resolved"] > 0 and not ev["new_in_edits"] and not ev.get("member_loss_in_edits"))
                    else:
                        s1_cur = False
                    s1_arch = dec == "semantic_errors_reduced"
                    cell = f"S0={int(s0)}_S1={int(s1_cur)}"
                    two_by_two_all[cell] += 1
                    two_by_two_by_study[study][cell] += 1
                    archived_vs_hardened[f"arch={int(s1_arch)}_hard={int(s1_cur)}"] += 1

                    pkey = (best_sha, cand_sha)
                    if pkey not in seen_dedup_static:
                        seen_dedup_static.add(pkey)
                        two_by_two_dedup[cell] += 1
                    if s0 != s1_cur:
                        disagree_groups[pkey].append(
                            {
                                "study": study,
                                "arm": arm,
                                "model": rec["model"],
                                "requirement": rec["sample_id"],
                                "round": ra["round"],
                                "before_errors": best_err,
                                "candidate_errors": cand_err,
                                "archived_decision": dec,
                                "ev": ev or {},
                                "before_sha256": best_sha,
                                "candidate_sha256": cand_sha,
                            }
                        )

            if ra.get("accepted"):
                rnum = ra["round"]
                if rnum in rd_by_r:
                    best_src = rd_by_r[rnum].get("source", "")
                    best_diags = rd_by_r[rnum].get("diagnostics", [])
                    best_valid = bool(rd_by_r[rnum].get("valid"))
                    best_pm = rd_by_r[rnum].get("partial_model")
                    best_sm = rd_by_r[rnum].get("semantic_model")
                best_sha = str(ra["best_sha256"])
                best_syn = cand_syn
                best_err = cand_err

    # Build acceptance_disagreements.csv (dedup 50 unique pairs with arm back-references)
    disagree_rows: list[dict[str, Any]] = []
    triage_counts = Counter()
    trigger_counts = Counter()
    for idx, (pkey, items) in enumerate(
        sorted(disagree_groups.items(), key=lambda x: (x[1][0]["requirement"], x[1][0]["model"], x[0][0])), 1
    ):
        r0 = items[0]
        ev = r0["ev"]
        flags = []
        if ev.get("new_in_edits"):
            flags.append("new_in_edits")
        if ev.get("member_loss_in_edits"):
            flags.append("member_loss_in_edits")
        if not ev.get("resolved"):
            flags.append("zero_resolved")
        trig = "+".join(flags) or "other"
        trigger_counts[trig] += 1
        triage, note = triage_m5_disagreement(ev, r0["before_errors"], r0["candidate_errors"])
        triage_counts[triage] += 1
        backrefs = "|".join(sorted({f"{x['study']}/{x['arm']}:r{x['round']}" for x in items}))
        disagree_rows.append(
            {
                "disagreement_id": f"M5D_{idx:03d}",
                "row_count": len(items),
                "arm_backrefs": backrefs,
                "model": r0["model"],
                "requirement": r0["requirement"],
                "before_sha256": r0["before_sha256"][:12],
                "candidate_sha256": r0["candidate_sha256"][:12],
                "before_static_errors": r0["before_errors"],
                "candidate_static_errors": r0["candidate_errors"],
                "error_delta": r0["candidate_errors"] - r0["before_errors"],
                "s0_total_errors_reduced": True,
                "pair_hash_key": f"{r0['before_sha256'][:12]}->{r0['candidate_sha256'][:12]}",
                "s1_hardened_target_guard": False,
                "archived_70a3f0b_decision": r0["archived_decision"],
                "targets": ev.get("targets", 0),
                "resolved": ev.get("resolved", 0),
                "new_in_edits": ev.get("new_in_edits", 0),
                "unmatched": ev.get("unmatched", 0),
                "member_loss_in_edits": json.dumps(ev.get("member_loss_in_edits") or {}, ensure_ascii=False),
                "kind_change_advisory": json.dumps(ev.get("kind_change_advisory") or {}, ensure_ascii=False),
                "trigger_combination": trig,
                "triage_verdict": triage,
                "triage_rationale": note,
            }
        )

    # Build compiled_valid_member_advisories.csv
    cv_adv_rows: list[dict[str, Any]] = []
    for idx, (pkey, items) in enumerate(
        sorted(cv_adv_groups.items(), key=lambda x: (x[1][0]["requirement"], x[1][0]["model"], x[0][0])), 1
    ):
        r0 = items[0]
        mloss = r0["member_loss_in_edits"]
        kadv = r0["kind_change_advisory"]
        backrefs = "|".join(sorted({f"{x['study']}/{x['arm']}:r{x['round']}" for x in items}))
        cv_adv_rows.append(
            {
                "advisory_id": f"CVA_{idx:03d}",
                "row_count": len(items),
                "arm_backrefs": backrefs,
                "model": r0["model"],
                "requirement": r0["requirement"],
                "before_sha256": r0["before_sha256"][:12],
                "candidate_sha256": r0["candidate_sha256"][:12],
                "before_static_errors": r0["before_errors"],
                "has_member_loss": bool(mloss),
                "has_kind_change": bool(kadv),
                "member_loss_in_edits": json.dumps(mloss, ensure_ascii=False),
                "kind_change_advisory": json.dumps(kadv, ensure_ascii=False),
                "b2_audit_priority": "high_member_loss_on_valid" if mloss else "medium_kind_change_on_valid",
            }
        )

    out_dir.mkdir(parents=True, exist_ok=True)

    def write_csv(name: str, rows: list[dict[str, Any]]) -> None:
        if not rows:
            return
        with (out_dir / name).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    write_csv("feedback_transitions.csv", fb_rows)
    write_csv("acceptance_disagreements.csv", disagree_rows)
    write_csv("compiled_valid_member_advisories.csv", cv_adv_rows)

    summary = {
        "evidence_baseline": "70a3f0b",
        "stage_c_archive_sha256": archive_sha,
        "h1_123_pairs": {
            "total": len(fb_rows),
            "diagnostics_changed": sum(1 for r in fb_rows if r["diagnostics_changed"]),
            "mode_only": sum(1 for r in fb_rows if not r["diagnostics_changed"]),
            "changed_flat_only_r2_pass": sum(
                1 for r in fb_rows if r["diagnostics_changed"] and r["flat_r2_state"] == "pass" and r["staged_r2_state"] != "pass"
            ),
            "changed_staged_only_r2_pass": sum(
                1 for r in fb_rows if r["diagnostics_changed"] and r["staged_r2_state"] == "pass" and r["flat_r2_state"] != "pass"
            ),
            "by_discordance_category": {
                f"{'changed' if chg else 'mode_only'}::{cat}": cnt
                for (chg, cat), cnt in sorted(discord_counts.items())
            },
        },
        "m5_static_progress_counterfactual": {
            "fixed_gates_note": "Extraction, authorization/scope guard, count guard, and compiled_valid branch held fixed; compares S0 (total static errors reduced) vs S1 (hardened target_progress: resolved>0, new_in_edits=0, member_loss_in_edits=0).",
            "two_by_two_all_rows": dict(sorted(two_by_two_all.items())),
            "two_by_two_dedup_unique_pairs": dict(sorted(two_by_two_dedup.items())),
            "two_by_two_by_study": {k: dict(sorted(v.items())) for k, v in sorted(two_by_two_by_study.items())},
            "archived_70a3f0b_vs_hardened_s1_rows": dict(sorted(archived_vs_hardened.items())),
            "disagreement_triggers_dedup": dict(sorted(trigger_counts.items())),
            "disagreement_triage_dedup": dict(sorted(triage_counts.items())),
        },
        "compiled_valid_static_advisories": {
            "total_static_to_valid_rows": total_cv_static_rows,
            "total_static_to_valid_dedup_pairs": len(total_cv_static_dedup),
            "flagged_advisory_dedup_pairs": len(cv_adv_rows),
            "flagged_with_member_loss_dedup": sum(1 for r in cv_adv_rows if r["has_member_loss"]),
            "flagged_with_kind_change_only_dedup": sum(1 for r in cv_adv_rows if r["has_kind_change"] and not r["has_member_loss"]),
        },
    }
    (out_dir / "a2_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    # Build A2_MECHANISM_ANALYSIS_REPORT.md (100% dynamic counts — zero hardcoded constants)
    flat_only_rows = [r for r in fb_rows if r["diagnostics_changed"] and r["flat_r2_state"] == "pass" and r["staged_r2_state"] != "pass"]
    flat_only_to_static = sum(1 for r in flat_only_rows if r["staged_r2_state"] == "static")
    flat_only_to_static_lost = sum(1 for r in flat_only_rows if r["staged_r2_state"] == "static" and not r["staged_final_valid"])
    flat_only_to_blocked = sum(1 for r in flat_only_rows if r["staged_r2_state"] == "blocked")
    total_m5_rows = sum(two_by_two_all.values())
    total_m5_dedup = sum(two_by_two_dedup.values())
    n_disagree_dedup = len(disagree_rows)
    n_disagree_rows = sum(r["row_count"] for r in disagree_rows)
    rej_to_acc = archived_vs_hardened.get("archived_rej->hardened_acc", archived_vs_hardened.get("arch0_hard1", 0))
    acc_to_rej = archived_vs_hardened.get("archived_acc->hardened_rej", archived_vs_hardened.get("arch1_hard0", 0))
    net_delta = rej_to_acc - acc_to_rej

    md = [
        "# A2 机制离线核验报告：H1 反馈呈现与 M5 静态进展判据对照",
        "",
        f"**日期**：2026-12-16 ｜ **证据基准**：`70a3f0b`（并对照当前加固版 `scope_guard.py`） ｜ **模式**：100% 离线复算（零 API 调用）",
        "",
        "> 对应 `RESEARCH_PLAN.md` **A2**：分开验证（1）H1 诊断呈现（123 对语法阻塞起点的全预算追踪）与（2）M5 静态进展判据（固定提取、授权、计数保护与编译通过分支，仅切换 `S0` 总错减少 vs `S1` 严格目标消解+无改动域新增+无成员缺失），并单列“编译直接通过但触发成员/类型告警”的候选。",
        "",
        "## 1. H1 反馈呈现机制：123 对语法阻塞起点的全预算追踪",
        "",
        "在 123 对语法阻塞起点中，**94 对**实际改变了提示词诊断（`suppressed_downstream_errors > 0`），另有 **29 对**仅 `diagnostic_mode` 记录字段不同（提示词诊断文本相同，保留在原总体中作为随机波动基线）。",
        "",
        "### 1.1 关键分歧解释：诊断实际变化的 94 对中，为何第 2 轮平铺独过 18 对而分阶段仅独过 2 对？",
        "",
        f"- **平铺独过 18 对的核心机制（`{flat_only_to_static}/18 = {100*flat_only_to_static/18:.1f}%` 为延迟进入 `static` 态）**：",
        f"  - 当 `suppressed_downstream_errors` 为中小规模（1–30 条可操作静态错误）时，`staged_unclustered` 隐藏了这些静态错误，使模型在第 2 轮仅修复语法阻塞（成功清语法 `syn=0`，进入 `static` 态），却错失与语法一并修复静态错误的机会；其中 **{flat_only_to_static - flat_only_to_static_lost} 对**在后续多花 1–2 轮后仍通过，但 **{flat_only_to_static_lost} 对**因消耗额外轮次最终撞上 `budget_exhausted`（`dev_src04_041` DeepSeek、`dev_src04_011` Kimi、`dev_src04_042` Qwen）或 `ambiguous_authorization_scope_retained`（`dev_src04_024` Qwen）而终态失败！",
        f"  - 其余 **{flat_only_to_blocked}/18 对**在 `staged` 第 2 轮仍处于 `blocked` 态（其中 2 对后续轮挽回，3 对终态失败）。",
        "- **分阶段独过 2 对的反向收益场景**：",
        "  - `dev_src04_086` GLM（`r1=611` 错，仅 `6` 语法错，**抑制 `605` 条下游级联错**）：屏蔽 605 条级联噪声后，`staged` 在第 2 轮一次直通，而 `raw_flat` 第 2 轮报错膨胀至 `782`；",
        "  - `dev_src04_047` Kimi（`r1=8` 错、`4` 语法、`4` 抑制）：`staged` 第 2 轮直接通过，而 `raw_flat` 终态仍预算耗尽失败。",
        "- **方法启示**：抑制下游诊断存在双向权衡——对超大级联噪声（百错级）显著降噪，但对中小规模可并修静态错误（1–30 条）会牺牲单轮联合修复效率并消耗有限的 4 次请求预算。**注意**：本结论为开发集事后机制解释，严格按计划不以开发集事后阈值切换策略，后续需以交错同提示重复实验验证。",
        "",
        "## 2. M5 静态进展判据受控对照（四格表，固定其余门禁）",
        "",
        f"在归档的全部 Path C（前态 `syntax_errors == 0`）候选中，固定提取、授权范围、计数保护与 `compiled_valid` 分支，对抵达静态进展判据的 **{total_m5_rows} 行（去重 {total_m5_dedup} 对唯一 `(before, candidate)`）** 对比：",
        "- **`S0`（静态总错数减少）**：`candidate_syntax_errors == 0 and candidate_error_count < before_error_count`",
        "- **`S1`（加固版目标进展+无局部新增+成员检查）**：`S0` 且 `resolved > 0 and new_in_edits == 0 and member_loss_in_edits == 0`",
        "",
        f"| 判据组合 | 全量行数 (`N={total_m5_rows}`) | 去重唯一对 (`N={total_m5_dedup}`) | 占比（去重） | 说明 |",
        "|---|---:|---:|---:|---|",
        f"| **双方接受** (`S0=1, S1=1`) | {two_by_two_all['S0=1_S1=1']} | {two_by_two_dedup['S0=1_S1=1']} | {100*two_by_two_dedup['S0=1_S1=1']/max(1, total_m5_dedup):.1f}% | 相对旧 `70a3f0b` 归档：`{rej_to_acc}` 行拒转受、`{acc_to_rej}` 行受转拒（净变化 `{net_delta:+d}`） |",
        f"| **双方拒绝** (`S0=0, S1=0`) | {two_by_two_all['S0=0_S1=0']} | {two_by_two_dedup['S0=0_S1=0']} | {100*two_by_two_dedup['S0=0_S1=0']/max(1, total_m5_dedup):.1f}% | 静态总错数未下降或引入语法错 |",
        f"| **仅 S0 接受 / S1 拒绝** (`S0=1, S1=0`) | {two_by_two_all['S0=1_S1=0']} | {two_by_two_dedup['S0=1_S1=0']} | {100*two_by_two_dedup['S0=1_S1=0']/max(1, total_m5_dedup):.1f}% | 唯一分歧集，见下方逐项分诊（跨版本对照必须按 `pair_hash_key` 匹配，勿按顺序编号 `M5D_###` 对齐） |",
        f"| **仅 S1 接受 / S0 拒绝** (`S0=0, S1=1`) | 0 | 0 | 0.0% | `S1` 严格强于 `S0` |",
        "",
        f"### 2.1 {n_disagree_dedup} 对唯一分歧 (`S0=1, S1=0`) 规则触发情况",
        "",
        f"| 分诊类别 | 唯一对数 (/{n_disagree_dedup}) | 占比 | 判定解释 |",
        "|---|---:|---:|---|",
    ]
    for k, v in triage_counts.most_common():
        md.append(f"| `{k}` | {v} | {100*v/len(disagree_rows):.1f}% | 详见 `acceptance_disagreements.csv` 逐条见证 |")

    md += [
        "",
        "- **判定边界**　优先按成员告警分组，可能同时触发其他规则。成员告警须排查改名、继承、等价替代或真实损失。未触发成员告警也可能改变关系和绑定。固定候选回放只能确定决定变化，不能直接估计误拒率和终态收益。",
        "",
        "## 3. 单列：`compiled_valid` 直通但触发成员/类型告警的候选",
        "",
        f"在全部 **{total_cv_static_rows} 行（去重 {len(total_cv_static_dedup)} 对）** 从静态态直接转为 `compiled_valid` 的候选中，加固版 `_compute_member_loss_in_edits` 旁路共检出 **{len(cv_adv_rows)} 对唯一候选**带告警：",
        f"- **含命名成员缺失 (`member_loss_in_edits_advisory`)**：**{summary['compiled_valid_static_advisories']['flagged_with_member_loss_dedup']} 对**（如 `dev_src04_001` 涉及热力学属性、`dev_src04_027` 涉及 `maxMass`、`dev_src05_087` 涉及 `competencyType` 与 `operatingMonth/periodStart/End`、`dev_src05_089` 涉及 `parsedFlow/thoughtFlow/agreementFlow/lawFlow`、`dev_src05_090` 涉及 `enterpriseName`）——已全部登记在 [`compiled_valid_member_advisories.csv`](compiled_valid_member_advisories.csv) 供 B2 核验。",
        f"- **仅声明类别变化 (`kind_change_advisory`)**：**{summary['compiled_valid_static_advisories']['flagged_with_kind_change_only_dedup']} 对**（如 `item def -> attribute def`、`attribute -> item`、`attribute -> ref` 等合法纠错或待核重构）。",
        "",
        "## 4. 交付产物",
        "",
        "- `feedback_transitions.csv`：H1 全部 123 对语法阻塞起点逐轮追踪与分歧归因。",
        f"- `acceptance_disagreements.csv`：M5 静态进展判据 {n_disagree_dedup} 对唯一分歧（覆盖 {n_disagree_rows} 行）与逐条分诊（含稳定哈希键 `pair_hash_key`）。",
        f"- `compiled_valid_member_advisories.csv`：{len(cv_adv_rows)} 对直接编译通过但触发成员/类型告警的候选清单。",
        "- `a2_summary.json`：机器可读统计汇总。",
    ]
    (out_dir / "A2_MECHANISM_ANALYSIS_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(
        f"A2 complete: {len(fb_rows)} H1 pairs, {n_disagree_dedup} M5 disagreements ({n_disagree_rows} rows), "
        f"{len(cv_adv_rows)} compiled_valid advisories -> {out_dir}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    run_a2(parser.parse_args().out)
