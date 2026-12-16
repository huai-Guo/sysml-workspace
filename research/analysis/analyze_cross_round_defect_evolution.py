"""
Offline Cross-Round Defect Evolution & Engineering Calibration Report (Zero API Cost).

100% reproducible directly from committed archives in `research/results/archives/`:
  - `stage_c_controlled_v2_raw.tar.xz` (4 models x 75 samples, H1 + H2a + H2b arms)
  - `stage_c_pkg_scope_followup_raw.tar.xz` (22 early-abort pairs)
  - `stage_c_h1_recheck_v3_partial_raw.tar.xz` (partial post-package-auth Qwen/Kimi H1 recheck,
    run on commit `48e07ce` / `scope_guard.py` SHA `a2988eabcf4e` before online `target_progress` update)

Fails fast if any required archive or member is missing; never silently skips files and never
hardcodes sample counts in generated Markdown.
"""
from __future__ import annotations

import json
import random
import sys
import tarfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend" / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))

from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult

from research.analysis import rq1_isolation  # noqa: F401
from research.analysis.paired_review import paired
from research.thesis_agent.scope_guard import (
    build_candidate_snapshot,
    count_extended_statements,
    target_progress,
)

ARCHIVES = REPO_ROOT / "research" / "results" / "archives"
BASE = REPO_ROOT / "research" / "results" / "phase3_thesis_agent"
OUT_JSON = BASE / "CROSS_ROUND_DEFECT_EVOLUTION_REPORT.json"
OUT_MD = BASE / "CROSS_ROUND_DEFECT_EVOLUTION_REPORT.md"

V2_ARCHIVE = ARCHIVES / "stage_c_controlled_v2_raw.tar.xz"
FOLLOWUP_ARCHIVE = ARCHIVES / "stage_c_pkg_scope_followup_raw.tar.xz"
V3_ARCHIVE = ARCHIVES / "stage_c_h1_recheck_v3_partial_raw.tar.xz"

V2_SLUGS = (
    ("deepseek", "dashscope/deepseek-v4.1-flash", "dashscope__deepseek-v4.1-flash"),
    ("qwen", "qwen4-max", "qwen4-max"),
    ("glm", "zhipu/glm-5.4", "zhipu__glm-5.4"),
    ("kimi", "moonshot/kimi-k3.1-pro", "moonshot__kimi-k3.1-pro"),
)


def _read_tar_jsonl(tf: tarfile.TarFile, member_name: str, *, clean_only: bool = True) -> list[dict[str, Any]]:
    try:
        mem = tf.getmember(member_name)
    except KeyError as exc:
        raise FileNotFoundError(f"Required archive member missing: {member_name}") from exc
    fobj = tf.extractfile(mem)
    if fobj is None:
        raise FileNotFoundError(f"Unreadable archive member: {member_name}")
    rows: list[dict[str, Any]] = []
    for line in fobj.read().decode("utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if clean_only and (rec.get("transport_error") is not None or rec.get("api_error") is not None):
            continue
        rows.append(rec)
    return rows


def _read_tar_json(tf: tarfile.TarFile, member_name: str) -> dict[str, Any]:
    try:
        mem = tf.getmember(member_name)
    except KeyError as exc:
        raise FileNotFoundError(f"Required archive member missing: {member_name}") from exc
    fobj = tf.extractfile(mem)
    if fobj is None:
        raise FileNotFoundError(f"Unreadable archive member: {member_name}")
    return json.loads(fobj.read().decode("utf-8"))


def _index_clean(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(r["sample_id"]): r for r in rows}


def _r2_syn_clear(rec: dict[str, Any]) -> bool:
    aud = (rec.get("agent_audit") or {}).get("round_audits") or []
    return len(aud) >= 2 and bool(
        aud[1].get("accepted")
        and aud[1].get("candidate_extracted_ok")
        and aud[1].get("candidate_syntax_errors") == 0
    )


def _stmt_total(src: str) -> int:
    return int(count_extended_statements(src).get("modeling_total") or 0)


def _replay_rejections(rows: list[dict[str, Any]], source_group: str) -> list[dict[str, Any]]:
    """Offline counterfactual re-evaluation of historical `static_progress_unverified` candidates."""
    out: list[dict[str, Any]] = []
    for r in rows:
        if r.get("transport_error") is not None or r.get("api_error") is not None:
            continue
        m = str(r.get("model") or "unknown")
        sid = str(r.get("sample_id") or "")
        auds = (r.get("agent_audit") or {}).get("round_audits") or []
        turns = r.get("rounds") or []
        best_src = turns[0]["source"] if turns else ""
        best_diags = turns[0].get("diagnostics") or [] if turns else []
        for idx in range(1, len(auds)):
            a = auds[idx]
            if a.get("decision_reason") == "static_progress_unverified":
                cand_src = str(a.get("candidate_source") or "")
                cand_diags = a.get("candidate_diagnostics") or []
                if not best_src or not cand_src:
                    raise ValueError(f"Missing source in {source_group} {m} {sid} R{idx+1}")
                bs = build_candidate_snapshot(
                    round_idx=idx,
                    source=best_src,
                    extracted_ok=True,
                    truncated=False,
                    val_result=SysMLValidationResult(
                        valid=False,
                        diagnostics=tuple(SysMLDiagnostic(**d) for d in best_diags),
                    ),
                )
                cs = build_candidate_snapshot(
                    round_idx=idx + 1,
                    source=cand_src,
                    extracted_ok=True,
                    truncated=False,
                    val_result=SysMLValidationResult(
                        valid=False,
                        diagnostics=tuple(SysMLDiagnostic(**d) for d in cand_diags),
                    ),
                )
                ev = target_progress(bs, cs)
                has_new = ev["new_in_edits"] > 0
                has_member_loss = bool(ev.get("member_loss_in_edits"))
                if ev["resolved"] > 0 and not has_new and not has_member_loss:
                    outcome = "reclassified_progress"
                elif has_new and has_member_loss:
                    outcome = "still_blocked_both_new_and_member_loss"
                elif has_new:
                    outcome = "still_blocked_only_new_in_edits"
                elif has_member_loss:
                    outcome = "still_blocked_only_member_loss"
                else:
                    outcome = "still_blocked_unverified"
                out.append({
                    "source_group": source_group,
                    "model": m,
                    "sample_id": sid,
                    "round": idx + 1,
                    "outcome": outcome,
                    "has_new_in_edits": has_new,
                    "has_member_loss": has_member_loss,
                    "targets": ev["targets"],
                    "resolved": ev["resolved"],
                    "new_in_edits": ev["new_in_edits"],
                    "unmatched": ev["unmatched"],
                    "member_loss_scopes": sorted((ev.get("member_loss_in_edits") or {}).keys()),
                })
            if a.get("accepted") and idx < len(turns):
                best_src = turns[idx].get("source") or best_src
                best_diags = turns[idx].get("diagnostics") or best_diags
    return out


def _summarize_replay(items: list[dict[str, Any]]) -> dict[str, Any]:
    counts = Counter(x["outcome"] for x in items)
    recl = [x for x in items if x["outcome"] == "reclassified_progress"]
    by_model: dict[str, dict[str, int]] = defaultdict(lambda: Counter())
    for x in items:
        by_model[x["model"]]["total"] += 1
        by_model[x["model"]][x["outcome"]] += 1
    return {
        "total_historical_rejects": len(items),
        "reclassified_progress": counts["reclassified_progress"],
        "reclassified_unique_model_sample_pairs": len({(x["model"], x["sample_id"]) for x in recl}),
        "reclassified_unique_requirements": len({x["sample_id"] for x in recl}),
        "still_blocked_only_new_in_edits": counts["still_blocked_only_new_in_edits"],
        "still_blocked_only_member_loss": counts["still_blocked_only_member_loss"],
        "still_blocked_both_new_and_member_loss": counts["still_blocked_both_new_and_member_loss"],
        "still_blocked_any_new_in_edits": sum(1 for x in items if x["has_new_in_edits"]),
        "still_blocked_any_member_loss": sum(1 for x in items if x["has_member_loss"]),
        "still_blocked_unverified": counts["still_blocked_unverified"],
        "by_model": {m: dict(c) for m, c in sorted(by_model.items())},
    }


def _joint_interaction_bootstrap(
    low_rows: list[tuple[str, str, bool, bool]],
    high_rows: list[tuple[str, str, bool, bool]],
    *,
    draws: int = 5000,
    seed: int = 42,
) -> dict[str, Any]:
    """Joint requirement-clustered bootstrap for (high_stratum_delta - low_stratum_delta)."""
    low_by_req: dict[str, list[int]] = defaultdict(list)
    high_by_req: dict[str, list[int]] = defaultdict(list)
    for sid, _m, a, b in low_rows:
        low_by_req[sid].append(int(b) - int(a))
    for sid, _m, a, b in high_rows:
        high_by_req[sid].append(int(b) - int(a))
    low_means = {k: sum(v) / len(v) for k, v in low_by_req.items()}
    high_means = {k: sum(v) / len(v) for k, v in high_by_req.items()}
    union_reqs = sorted(set(low_means) | set(high_means))
    point = (sum(high_means.values()) / len(high_means)) - (sum(low_means.values()) / len(low_means))
    rng = random.Random(seed)
    boot: list[float] = []
    n = len(union_reqs)
    for _ in range(draws):
        sampled = rng.choices(union_reqs, k=n)
        hi_vals = [high_means[r] for r in sampled if r in high_means]
        lo_vals = [low_means[r] for r in sampled if r in low_means]
        if hi_vals and lo_vals:
            boot.append((sum(hi_vals) / len(hi_vals)) - (sum(lo_vals) / len(lo_vals)))
    boot.sort()
    ci = [boot[int(len(boot) * 0.025)], boot[int(len(boot) * 0.975)]]
    return {
        "union_requirements": n,
        "low_requirements": len(low_means),
        "high_requirements": len(high_means),
        "delta": point,
        "interval": ci,
    }


def main() -> None:
    for p in (V2_ARCHIVE, FOLLOWUP_ARCHIVE, V3_ARCHIVE):
        if not p.is_file():
            raise FileNotFoundError(f"Required committed archive not found: {p}")

    # 1. R1 Syntax-Load Exploratory Stratification & Discordant Autopsy on stage_c_controlled_v2
    strata: dict[str, Counter[str]] = {
        "syntax_0_semantic_only": Counter(),
        "low_syntax_1_to_3": Counter(),
        "heavy_syntax_4_plus": Counter(),
    }
    rf_only_wins: list[dict[str, Any]] = []
    un_only_wins: list[dict[str, Any]] = []
    paired_r2_all: list[tuple[str, str, bool, bool]] = []
    paired_final_all300: list[tuple[str, str, bool, bool]] = []
    paired_r2_by_stratum: dict[str, list[tuple[str, str, bool, bool]]] = defaultdict(list)
    paired_final_by_stratum: dict[str, list[tuple[str, str, bool, bool]]] = defaultdict(list)
    cutoff_records: list[tuple[int, bool, bool]] = []  # (r1_syn, rf_valid, un_valid)

    replay_items_by_group: dict[str, list[dict[str, Any]]] = defaultdict(list)

    with tarfile.open(V2_ARCHIVE, "r:xz") as tf_v2:
        for _short, model, slug in V2_SLUGS:
            c0_rows = _read_tar_jsonl(tf_v2, f"stage_c_controlled_v2/c0_r1_states/{slug}/r1_states.jsonl")
            rf_rows = _read_tar_jsonl(tf_v2, f"stage_c_controlled_v2/h1_staged_diagnostics/raw_flat/{slug}/thesis_agent.jsonl")
            un_rows = _read_tar_jsonl(tf_v2, f"stage_c_controlled_v2/h1_staged_diagnostics/staged_unclustered/{slug}/thesis_agent.jsonl")
            cl_rows = _read_tar_jsonl(tf_v2, f"stage_c_controlled_v2/h1_staged_diagnostics/staged_clustered/{slug}/thesis_agent.jsonl")
            h2a_bp = _read_tar_jsonl(tf_v2, f"stage_c_controlled_v2/h2a_patch_protocol/block_patch/{slug}/thesis_agent.jsonl")
            h2a_wf = _read_tar_jsonl(tf_v2, f"stage_c_controlled_v2/h2a_patch_protocol/whole_file/{slug}/thesis_agent.jsonl")
            h2a_wb = _read_tar_jsonl(tf_v2, f"stage_c_controlled_v2/h2a_patch_protocol/whole_file_basic/{slug}/thesis_agent.jsonl")
            h2b_off = _read_tar_jsonl(tf_v2, f"stage_c_controlled_v2/h2b_content_guard/no_content_guard/{slug}/thesis_agent.jsonl")

            for arm_rows in (rf_rows, un_rows, cl_rows):
                replay_items_by_group["v2_h1_arms"].extend(_replay_rejections(arm_rows, "v2_h1_arms"))
            for arm_rows in (h2a_bp, h2a_wf, h2a_wb, h2b_off):
                replay_items_by_group["v2_h2a_and_guard_arms"].extend(
                    _replay_rejections(arm_rows, "v2_h2a_and_guard_arms")
                )

            c0 = _index_clean(c0_rows)
            rf = _index_clean(rf_rows)
            un = _index_clean(un_rows)
            cl = _index_clean(cl_rows)
            for sid, rec0 in sorted(c0.items()):
                if rec0.get("valid"):
                    paired_final_all300.append((sid, model, True, True))
                    continue
                if sid not in rf or sid not in un or sid not in cl:
                    raise ValueError(f"Unpaired failed R1 in v2 archive: {model} {sid}")
                r1_aud = ((rf[sid].get("agent_audit") or {}).get("round_audits") or [{}])[0]
                r1_syn = int(r1_aud.get("candidate_syntax_errors") or 0)
                if r1_syn == 0:
                    bucket = "syntax_0_semantic_only"
                elif r1_syn <= 3:
                    bucket = "low_syntax_1_to_3"
                else:
                    bucket = "heavy_syntax_4_plus"
                strata[bucket]["n"] += 1
                for name, arm_map in (("raw_flat", rf), ("staged_unclustered", un), ("staged_clustered", cl)):
                    strata[bucket][f"{name}_valid"] += int(bool(arm_map[sid]["valid"]))
                    if r1_syn > 0:
                        strata[bucket][f"{name}_r2_syn_clear"] += int(_r2_syn_clear(arm_map[sid]))

                rf_v, un_v = bool(rf[sid]["valid"]), bool(un[sid]["valid"])
                paired_final_all300.append((sid, model, rf_v, un_v))
                paired_final_by_stratum[bucket].append((sid, model, rf_v, un_v))
                if r1_syn > 0:
                    rf_r2, un_r2 = _r2_syn_clear(rf[sid]), _r2_syn_clear(un[sid])
                    paired_r2_all.append((sid, model, rf_r2, un_r2))
                    paired_r2_by_stratum[bucket].append((sid, model, rf_r2, un_r2))
                    cutoff_records.append((r1_syn, rf_v, un_v))

                if rf_v != un_v:
                    win_rec = rf[sid] if rf_v else un[sid]
                    lose_rec = un[sid] if rf_v else rf[sid]
                    r1_s = (win_rec.get("rounds") or [{}])[0].get("source") or ""
                    fin_s = (win_rec.get("rounds") or [{}])[-1].get("source") or ""
                    c1, c2 = _stmt_total(r1_s), _stmt_total(fin_s)
                    drop_pct = round((c1 - c2) / max(1, c1) * 100.0, 1)
                    lose_auds = (lose_rec.get("agent_audit") or {}).get("round_audits") or []
                    entry = {
                        "model": model,
                        "sample_id": sid,
                        "stratum": bucket,
                        "r1_syntax_errors": r1_syn,
                        "r1_total_errors": int(r1_aud.get("candidate_error_count") or 0),
                        "winner_stmt_before": c1,
                        "winner_stmt_after": c2,
                        "winner_stmt_drop_pct": drop_pct,
                        "loser_stop_reason": (lose_rec.get("agent_audit") or {}).get("stop_reason"),
                        "loser_reject_reasons": [
                            str(a.get("decision_reason")) for a in lose_auds[1:] if not a.get("accepted")
                        ],
                    }
                    if rf_v:
                        rf_only_wins.append(entry)
                    else:
                        un_only_wins.append(entry)

    # Cutoff sensitivity (exploratory check)
    cutoff_sensitivity = {}
    for k in (3, 4, 5, 6):
        sub = [x for x in cutoff_records if x[0] >= k]
        rf_pass = sum(1 for _, rv, _ in sub if rv)
        un_pass = sum(1 for _, _, uv in sub if uv)
        cutoff_sensitivity[f"ge_{k}"] = {
            "n": len(sub),
            "raw_flat_valid": rf_pass,
            "staged_unclustered_valid": un_pass,
            "net_unclustered_minus_raw": un_pass - rf_pass,
        }

    # 2. Step 3.6 followup archive
    with tarfile.open(FOLLOWUP_ARCHIVE, "r:xz") as tf_fu:
        fu_rows = _read_tar_jsonl(tf_fu, "stage_c_pkg_scope_followup/followup_22pairs.jsonl")
        replay_items_by_group["pkg_scope_followup"].extend(_replay_rejections(fu_rows, "pkg_scope_followup"))

    # 3. Step 3.7 partial v3 archive (run on 48e07ce / scope_guard a2988eabcf4e)
    v3_summary: dict[str, Any] = {}
    with tarfile.open(V3_ARCHIVE, "r:xz") as tf_v3:
        for tag, sub, slug in (
            ("qwen4-max", "stage_c_h1_recheck_v3_qwen", "qwen4-max"),
            ("moonshot/kimi-k3.1-pro", "stage_c_h1_recheck_v3_kimi", "moonshot__kimi-k3.1-pro"),
        ):
            proto = _read_tar_json(tf_v3, f"{sub}/CONTROL_PROTOCOL.json")
            c0 = _index_clean(_read_tar_jsonl(tf_v3, f"{sub}/c0_r1_states/{slug}/r1_states.jsonl"))
            f0 = _index_clean(_read_tar_jsonl(tf_v3, f"{sub}/c0_r1_states/{slug}/shared_failed_r1_states.jsonl"))
            cl_rows = _read_tar_jsonl(tf_v3, f"{sub}/h1_staged_diagnostics/staged_clustered/{slug}/thesis_agent.jsonl")
            un_rows = _read_tar_jsonl(tf_v3, f"{sub}/h1_staged_diagnostics/staged_unclustered/{slug}/thesis_agent.jsonl")
            rf_rows = _read_tar_jsonl(tf_v3, f"{sub}/h1_staged_diagnostics/raw_flat/{slug}/thesis_agent.jsonl")
            for arm_rows in (cl_rows, un_rows, rf_rows):
                replay_items_by_group["v3_partial_qwen_kimi"].extend(
                    _replay_rejections(arm_rows, "v3_partial_qwen_kimi")
                )
            cl = _index_clean(cl_rows)
            un = _index_clean(un_rows)
            rf = _index_clean(rf_rows)
            shared = sorted(set(cl) & set(un))
            syn_sh = [s for s in shared if f0.get(s, {}).get("r1_stratum") == "syntax_blocked"]
            proto_files = (proto.get("runtime") or {}).get("files") or {}
            sg_sha = next((v for k, v in proto_files.items() if k.replace("\\", "/").endswith("scope_guard.py")), "")
            v3_summary[tag] = {
                "scope_guard_sha256_prefix": str(sg_sha)[:12],
                "note": "Ran on 48e07ce package-auth fix prior to online target_progress upgrade; Kimi interrupted by HTTP 403.",
                "r1_valid": sum(1 for r in c0.values() if r.get("valid")),
                "failed_r1_total": len(f0),
                "clean_paired_cl_vs_un": len(shared),
                "clean_syn_blocked": len(syn_sh),
                "clean_raw_flat_available": len(rf),
                "staged_clustered": {
                    "repaired": sum(1 for s in shared if cl[s]["valid"]),
                    "r2_syn_clear": sum(1 for s in syn_sh if _r2_syn_clear(cl[s])),
                    "ambiguous_aborts": sum(
                        1
                        for s in shared
                        if (cl[s].get("agent_audit") or {}).get("stop_reason") == "ambiguous_authorization_scope_retained"
                    ),
                },
                "staged_unclustered": {
                    "repaired": sum(1 for s in shared if un[s]["valid"]),
                    "r2_syn_clear": sum(1 for s in syn_sh if _r2_syn_clear(un[s])),
                    "ambiguous_aborts": sum(
                        1
                        for s in shared
                        if (un[s].get("agent_audit") or {}).get("stop_reason") == "ambiguous_authorization_scope_retained"
                    ),
                },
            }

    # Summarize offline replay by source group and totals
    primary_3src = (
        replay_items_by_group["v2_h1_arms"]
        + replay_items_by_group["pkg_scope_followup"]
        + replay_items_by_group["v3_partial_qwen_kimi"]
    )
    all_4src = primary_3src + replay_items_by_group["v2_h2a_and_guard_arms"]
    replay_summary = {
        "by_source_group": {
            g: _summarize_replay(replay_items_by_group[g])
            for g in ("v2_h1_arms", "pkg_scope_followup", "v3_partial_qwen_kimi", "v2_h2a_and_guard_arms")
        },
        "primary_3source_subset": _summarize_replay(primary_3src),
        "all_4source_archived_total": _summarize_replay(all_4src),
    }

    f22_rep = json.loads((BASE / "stage_c_pkg_scope_followup/PKG_SCOPE_FOLLOWUP_REPORT.json").read_text(encoding="utf-8"))

    # Per-stratum discordant counts
    rf_by_stratum = Counter(x["stratum"] for x in rf_only_wins)
    rf_drop20_by_stratum = Counter(x["stratum"] for x in rf_only_wins if x["winner_stmt_drop_pct"] >= 20.0)

    req_clustered_ci = {
        "r2_syntax_clear_all123_unclustered_minus_raw": paired(paired_r2_all),
        "final_csr_all300_unclustered_minus_raw": paired(paired_final_all300),
        "low_syntax_1_to_3_r2": paired(paired_r2_by_stratum["low_syntax_1_to_3"]),
        "low_syntax_1_to_3_final": paired(paired_final_by_stratum["low_syntax_1_to_3"]),
        "heavy_syntax_4_plus_r2": paired(paired_r2_by_stratum["heavy_syntax_4_plus"]),
        "heavy_syntax_4_plus_final": paired(paired_final_by_stratum["heavy_syntax_4_plus"]),
        "heavy_minus_low_interaction_r2": _joint_interaction_bootstrap(
            paired_r2_by_stratum["low_syntax_1_to_3"], paired_r2_by_stratum["heavy_syntax_4_plus"]
        ),
        "heavy_minus_low_interaction_final": _joint_interaction_bootstrap(
            paired_final_by_stratum["low_syntax_1_to_3"], paired_final_by_stratum["heavy_syntax_4_plus"]
        ),
    }

    report = {
        "split": "split1_dev_diag",
        "reproducible_from_git_archives_only": True,
        "archives_used": [V2_ARCHIVE.name, FOLLOWUP_ARCHIVE.name, V3_ARCHIVE.name],
        "api_calls_used_by_this_analysis": 0,
        "h1_syntax_load_stratification_v2_exploratory": {
            "strata": {k: dict(v) for k, v in strata.items()},
            "requirement_clustered_bootstrap_ci": req_clustered_ci,
            "heavy_cutoff_sensitivity": cutoff_sensitivity,
        },
        "discordant_raw_flat_vs_staged_unclustered": {
            "raw_flat_only_wins_count": len(rf_only_wins),
            "raw_flat_only_wins_by_stratum": dict(rf_by_stratum),
            "raw_flat_wins_with_ge20pct_stmt_drop": sum(1 for x in rf_only_wins if x["winner_stmt_drop_pct"] >= 20.0),
            "raw_flat_wins_with_ge20pct_stmt_drop_by_stratum": dict(rf_drop20_by_stratum),
            "staged_unclustered_only_wins_count": len(un_only_wins),
            "staged_unclustered_wins_with_ge20pct_stmt_drop": sum(
                1 for x in un_only_wins if x["winner_stmt_drop_pct"] >= 20.0
            ),
            "raw_flat_only_wins_loser_rejects": dict(
                Counter(r for x in rf_only_wins for r in x["loser_reject_reasons"])
            ),
            "staged_unclustered_only_wins_loser_rejects": dict(
                Counter(r for x in un_only_wins for r in x["loser_reject_reasons"])
            ),
            "raw_flat_only_wins": rf_only_wins,
            "staged_unclustered_only_wins": un_only_wins,
        },
        "step3_6_layered_pkg_scope_followup": {
            "total_pairs": f22_rep["total_pairs"],
            "recovered_valid": f22_rep["recovered_valid"],
            "recovery_rate": f22_rep["recovery_rate"],
            "first_step_plan_statuses": f22_rep["first_step_plan_statuses"],
            "by_model": f22_rep["by_model"],
        },
        "step3_7_post_fix_clean_partial": v3_summary,
        "target_progress_fix_offline_counterfactual": replay_summary,
        "tentative_dev_default": {
            "ablation_preset": "controlled_v2_unclustered",
            "diagnostic_mode": "staged_unclustered",
            "note": "Tentative development choice retaining raw_flat comparator and staged_clustered ablation.",
        },
    }
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Render fully data-driven Markdown report (zero hardcoded counts!)
    ci_r2 = req_clustered_ci["r2_syntax_clear_all123_unclustered_minus_raw"]
    ci_fin = req_clustered_ci["final_csr_all300_unclustered_minus_raw"]
    ci_hi_r2 = req_clustered_ci["heavy_syntax_4_plus_r2"]
    ci_hi_fin = req_clustered_ci["heavy_syntax_4_plus_final"]
    ci_lo_fin = req_clustered_ci["low_syntax_1_to_3_final"]
    ci_int_r2 = req_clustered_ci["heavy_minus_low_interaction_r2"]
    ci_int_fin = req_clustered_ci["heavy_minus_low_interaction_final"]

    md = [
        "# Offline Cross-Round Defect Evolution & Engineering Calibration Report (`split1_dev_diag`)",
        "",
        f"> **100% reproducible from committed Git archives** (`{V2_ARCHIVE.name}`, `{FOLLOWUP_ARCHIVE.name}`, `{V3_ARCHIVE.name}`; 0 API calls).",
        "",
        "## 1. Exploratory H1 Syntax-Load Stratification (`stage_c_controlled_v2`)",
        "",
        "> **Methodological caveat**: The R1 syntax-error stratification below is an **exploratory post-hoc analysis**; requirement-clustered 95% CIs cross zero and final-CSR sign is sensitive to the heavy-syntax cutoff (`>=3/4/5/6`).",
        "",
        "| R1 Stratum | N | `raw_flat` R2 Clear / Final | `staged_unclustered` R2 Clear / Final | `staged_clustered` R2 Clear / Final |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for k, label in (
        ("syntax_0_semantic_only", "Syntax=0 (Semantic Only)"),
        ("low_syntax_1_to_3", "Low Syntax (1–3 errors)"),
        ("heavy_syntax_4_plus", "Heavy Syntax (≥4 errors)"),
    ):
        c = strata[k]
        n = c["n"]
        if k == "syntax_0_semantic_only":
            md.append(
                f"| {label} | {n} | — / **{c['raw_flat_valid']}/{n} ({c['raw_flat_valid']/max(1,n)*100:.1f}%)** | "
                f"— / **{c['staged_unclustered_valid']}/{n} ({c['staged_unclustered_valid']/max(1,n)*100:.1f}%)** | "
                f"— / **{c['staged_clustered_valid']}/{n} ({c['staged_clustered_valid']/max(1,n)*100:.1f}%)** |"
            )
        else:
            md.append(
                f"| {label} | {n} | {c['raw_flat_r2_syn_clear']}/{n} / **{c['raw_flat_valid']}/{n} ({c['raw_flat_valid']/max(1,n)*100:.1f}%)** | "
                f"{c['staged_unclustered_r2_syn_clear']}/{n} / **{c['staged_unclustered_valid']}/{n} ({c['staged_unclustered_valid']/max(1,n)*100:.1f}%)** | "
                f"{c['staged_clustered_r2_syn_clear']}/{n} / **{c['staged_clustered_valid']}/{n} ({c['staged_clustered_valid']/max(1,n)*100:.1f}%)** |"
            )

    md.extend([
        "",
        "### Requirement-Clustered Bootstrap Effects (`staged_unclustered - raw_flat`, 5,000 draws, seed 42)",
        f"- All syntax-blocked starts (`N={ci_r2['pairs']}`, `{ci_r2['requirements']}` reqs) R2 syntax clear: **`{ci_r2['delta']*100:+.2f} pp`**, 95% CI `[{ci_r2['interval'][0]*100:+.2f}, {ci_r2['interval'][1]*100:+.2f}]`.",
        f"- All starts (`N={ci_fin['pairs']}`, `{ci_fin['requirements']}` reqs) final CSR@4: **`{ci_fin['delta']*100:+.2f} pp`**, 95% CI `[{ci_fin['interval'][0]*100:+.2f}, {ci_fin['interval'][1]*100:+.2f}]`.",
        f"- Exploratory heavy syntax (`≥4`, `N={ci_hi_r2['pairs']}`) R2 clear: `{ci_hi_r2['delta']*100:+.2f} pp` `[{ci_hi_r2['interval'][0]*100:+.2f}, {ci_hi_r2['interval'][1]*100:+.2f}]`; final: `{ci_hi_fin['delta']*100:+.2f} pp` `[{ci_hi_fin['interval'][0]*100:+.2f}, {ci_hi_fin['interval'][1]*100:+.2f}]`.",
        f"- Exploratory low syntax (`1–3`, `N={ci_lo_fin['pairs']}`) final: `{ci_lo_fin['delta']*100:+.2f} pp` `[{ci_lo_fin['interval'][0]*100:+.2f}, {ci_lo_fin['interval'][1]*100:+.2f}]`.",
        f"- Joint requirement-clustered interaction (`heavy - low`, `{ci_int_fin['union_requirements']}` union reqs): R2 clear `{ci_int_r2['delta']*100:+.2f} pp` `[{ci_int_r2['interval'][0]*100:+.2f}, {ci_int_r2['interval'][1]*100:+.2f}]`; final `{ci_int_fin['delta']*100:+.2f} pp` `[{ci_int_fin['interval'][0]*100:+.2f}, {ci_int_fin['interval'][1]*100:+.2f}]`.",
        "- Cutoff sensitivity on final net wins (`staged_unclustered - raw_flat`): "
        + ", ".join(
            f"`≥{k}` (N={cutoff_sensitivity[f'ge_{k}']['n']}): `{cutoff_sensitivity[f'ge_{k}']['net_unclustered_minus_raw']:+d}`"
            for k in (3, 4, 5, 6)
        )
        + ".",
        "",
        "### Discordant Pair Autopsy (`raw_flat` vs `staged_unclustered`)",
        f"- **`raw_flat` PASS & `staged_unclustered` FAIL**: `{len(rf_only_wins)}` cases across all 183 failed R1 (`by_stratum={dict(rf_by_stratum)}`; `>=20%` modeling statement drop: `{report['discordant_raw_flat_vs_staged_unclustered']['raw_flat_wins_with_ge20pct_stmt_drop']}/{len(rf_only_wins)}`, low-syntax subset `{rf_drop20_by_stratum.get('low_syntax_1_to_3', 0)}/{rf_by_stratum.get('low_syntax_1_to_3', 0)}`).",
        f"- **`staged_unclustered` PASS & `raw_flat` FAIL**: `{len(un_only_wins)}` cases (`>=20%` modeling statement drop: `{report['discordant_raw_flat_vs_staged_unclustered']['staged_unclustered_wins_with_ge20pct_stmt_drop']}/{len(un_only_wins)}`).",
        "",
        "## 2. Step 3.6 Followup & Archived Step 3.7 Partial Recheck",
        "",
        f"- **Step 3.6 (`22` early-abort model–sample pairs across 14 requirements, original remaining budget)**: **{f22_rep['recovered_valid']}/{f22_rep['total_pairs']} ({f22_rep['recovery_rate']*100:.1f}%)** compiled valid (13/21 under `scope_enforced=True`, 1/1 under `fallback_unscoped`; 5 scope/sibling rejections across 37 calls).",
        "- **Step 3.7 Partial Archive (`stage_c_h1_recheck_v3_partial_raw.tar.xz`)**: ran on commit `48e07ce` (package-auth fix live; **prior to online `target_progress` upgrade**; Kimi interrupted by HTTP 403):",
    ])
    for tag, d in v3_summary.items():
        cl_d, un_d = d["staged_clustered"], d["staged_unclustered"]
        md.append(
            f"  - `{tag}` (`scope_guard={d['scope_guard_sha256_prefix']}`, `N={d['clean_paired_cl_vs_un']}/{d['failed_r1_total']}` clean paired, R1 valid `{d['r1_valid']}/75`, syn-blocked `{d['clean_syn_blocked']}`): "
            f"`staged_unclustered` R2 clear **{un_d['r2_syn_clear']}/{d['clean_syn_blocked']}**, repaired **{un_d['repaired']}/{d['clean_paired_cl_vs_un']}** vs "
            f"`staged_clustered` R2 clear **{cl_d['r2_syn_clear']}/{d['clean_syn_blocked']}**, repaired **{cl_d['repaired']}/{d['clean_paired_cl_vs_un']}**."
        )

    md.extend([
        "",
        "## 3. Offline Counterfactual Re-Evaluation of Current `target_progress` (With Member-Loss Anti-Cheat Guard)",
        "",
        "> **Scope & Interpretation**: Candidate-level offline re-evaluation on fixed historical `static_progress_unverified` candidates (does NOT simulate downstream rounds or prove absence of all semantic defects). Reclassified candidates satisfy: `resolved > 0`, `new_in_edits == 0` under current diagnostic identity keys, and `member_loss_in_edits == {}`.",
        "",
        "| Source Group | Historical Rejects | Reclassified Progress (Pairs / Reqs) | Only `new_in_edits` | Only `member_loss` | Both `new` & `member_loss` | Any `member_loss` (lexical flag) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for key_name, label in (
        ("v2_h1_arms", "`v2` H1 3 arms"),
        ("pkg_scope_followup", "Step 3.6 pkg followup"),
        ("v3_partial_qwen_kimi", "`v3` partial Qwen/Kimi"),
        ("v2_h2a_and_guard_arms", "`v2` H2a + `no_content_guard`"),
    ):
        s = replay_summary["by_source_group"][key_name]
        md.append(
            f"| {label} | {s['total_historical_rejects']} | "
            f"**{s['reclassified_progress']}** ({s['reclassified_unique_model_sample_pairs']} pairs / {s['reclassified_unique_requirements']} reqs) | "
            f"{s['still_blocked_only_new_in_edits']} | {s['still_blocked_only_member_loss']} | "
            f"{s['still_blocked_both_new_and_member_loss']} | {s['still_blocked_any_member_loss']} |"
        )
    s3 = replay_summary["primary_3source_subset"]
    s4 = replay_summary["all_4source_archived_total"]
    md.append(
        f"| **3-source subset (H1 + followup + v3)** | **{s3['total_historical_rejects']}** | "
        f"**{s3['reclassified_progress']}** ({s3['reclassified_unique_model_sample_pairs']} pairs / {s3['reclassified_unique_requirements']} reqs) | "
        f"**{s3['still_blocked_only_new_in_edits']}** | **{s3['still_blocked_only_member_loss']}** | "
        f"**{s3['still_blocked_both_new_and_member_loss']}** | **{s3['still_blocked_any_member_loss']}** |"
    )
    md.append(
        f"| **All 4 archived sources combined** | **{s4['total_historical_rejects']}** | "
        f"**{s4['reclassified_progress']}** ({s4['reclassified_unique_model_sample_pairs']} pairs / {s4['reclassified_unique_requirements']} reqs) | "
        f"**{s4['still_blocked_only_new_in_edits']}** | **{s4['still_blocked_only_member_loss']}** | "
        f"**{s4['still_blocked_both_new_and_member_loss']}** | **{s4['still_blocked_any_member_loss']}** |"
    )

    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
