"""
Consolidate the 4 completed `stage_c_controlled_v2` model runs
(DeepSeek, Qwen, GLM, Kimi; 0 transport errors) into a unified report with:
  - Exact per-model McNemar + Holm-Bonferroni family-wise correction (`paired_review.py`),
  - 5,000-draw requirement-cluster bootstrap 95% CIs + leave-one-requirement-out range,
  - H1 (R2 retained syntax clear & Final CSR@4), H2a (3-arm fixed-boundary control),
    H2b (4-way offline retention screen + live arm),
  - Lossless tar.xz archive of all 4 models' raw JSONLs + `CONTROL_PROTOCOL.json`.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tarfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend" / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))

from research.analysis.compare_retention_rules import screen as external_reject
from research.analysis.paired_review import holm, paired
from research.analysis.run_stage_c_controls import (
    _load_dev_diag_samples,
    _load_jsonl_map,
    _model_slug,
)
from research.thesis_agent.retention import inspect_clauses

BASE_PHASE3 = REPO_ROOT / "research" / "results" / "phase3_thesis_agent"
MODEL_DIRS: dict[str, Path] = {
    "dashscope/deepseek-v4.1-flash": BASE_PHASE3 / "stage_c_controlled_v2",
    "qwen4-max": BASE_PHASE3 / "stage_c_controlled_v2_qwen",
    "zhipu/glm-5.4": BASE_PHASE3 / "stage_c_controlled_v2_glm_v2",
    "moonshot/kimi-k3.1-pro": BASE_PHASE3 / "stage_c_controlled_v2_kimi",
}
OUT_DIR = BASE_PHASE3 / "stage_c_controlled_v2"


def _r2_retained_syntax_clear(rec: dict[str, Any]) -> bool:
    audits = (rec.get("agent_audit") or {}).get("round_audits") or []
    if len(audits) < 2:
        return False
    step = audits[1]
    return bool(
        step.get("accepted")
        and step.get("candidate_extracted_ok")
        and step.get("candidate_syntax_errors") == 0
    )


def _archive_all_four(out_archive: Path) -> dict[str, Any]:
    members: list[tuple[Path, str]] = []
    raw_bytes = 0
    for model, mdir in MODEL_DIRS.items():
        slug = _model_slug(model)
        proto = mdir / "CONTROL_PROTOCOL.json"
        if proto.is_file():
            members.append((proto, f"stage_c_controlled_v2/{slug}/CONTROL_PROTOCOL.json"))
            raw_bytes += proto.stat().st_size
        for f in sorted(mdir.rglob("*.jsonl")):
            if slug not in str(f):
                continue
            rel = f.relative_to(mdir).as_posix()
            members.append((f, f"stage_c_controlled_v2/{rel}"))
            raw_bytes += f.stat().st_size

    out_archive.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(out_archive, "w:xz", preset=6) as tf:
        for src_path, arcname in members:
            tf.add(src_path, arcname=arcname)

    sha = hashlib.sha256(out_archive.read_bytes()).hexdigest()
    comp_bytes = out_archive.stat().st_size
    manifest_path = out_archive.parent / "ARCHIVE_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest[out_archive.name] = {
        "file_count": len(members),
        "raw_mb": round(raw_bytes / 1024 / 1024, 2),
        "compressed_mb": round(comp_bytes / 1024 / 1024, 2),
        "sha256": sha,
        "members": [arc for _, arc in members],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest[out_archive.name]


def main() -> None:
    models = list(MODEL_DIRS.keys())
    per_model_reports: dict[str, dict[str, Any]] = {}

    # Paired rows for statistical tests: (sample_id, model, control_bool, treat_bool)
    h1_r2_cl_vs_raw: list[tuple[str, str, bool, bool]] = []
    h1_r2_un_vs_raw: list[tuple[str, str, bool, bool]] = []
    h1_r2_cl_vs_un: list[tuple[str, str, bool, bool]] = []
    h1_fin_cl_vs_raw: list[tuple[str, str, bool, bool]] = []
    h1_fin_un_vs_raw: list[tuple[str, str, bool, bool]] = []
    h1_fin_cl_vs_un: list[tuple[str, str, bool, bool]] = []
    h1_full300_cl_vs_raw: list[tuple[str, str, bool, bool]] = []
    h1_full300_un_vs_raw: list[tuple[str, str, bool, bool]] = []
    h1_full300_cl_vs_un: list[tuple[str, str, bool, bool]] = []
    samples_prompt = {s["sample_id"]: s["input"]["requirement_prompt"] for s in _load_dev_diag_samples()}
    cov_counts: Counter[str] = Counter()
    cov_reqs_all: set[str] = set()
    cov_reqs_any: set[str] = set()
    cov_reqs_non_cont: set[str] = set()

    h2a_bp_vs_wf: list[tuple[str, str, bool, bool]] = []
    h2a_bp_vs_wfb: list[tuple[str, str, bool, bool]] = []
    h2a_wf_vs_wfb: list[tuple[str, str, bool, bool]] = []
    h2a_next_bp_vs_wf: list[tuple[str, str, bool, bool]] = []
    h2b_live_on_vs_off: list[tuple[str, str, bool, bool]] = []

    h1_agg_r2 = Counter()
    h1_agg_fin = Counter()
    h1_agg_syn_n = 0
    h1_agg_fail_n = 0
    h1_agg_r1_valid = 0

    h2a_agg: dict[str, Counter[str]] = {
        "whole_file_basic": Counter(),
        "whole_file": Counter(),
        "block_patch": Counter(),
    }
    h2a_tok_sums: dict[str, list[float]] = {k: [] for k in h2a_agg}
    h2a_n_total = 0

    # H2b 4-way offline retention screen across all 4 models
    h2b_4way = Counter()
    clause_audit_events = Counter()
    h2b_off_agg_pairs = 0
    h2b_off_agg_rej = 0
    h2b_off_agg_flips = 0
    transport_err_total = 0

    for model, mdir in MODEL_DIRS.items():
        slug = _model_slug(model)
        sub_rep = json.loads((mdir / "STAGE_C_CONTROLS_REPORT.json").read_text(encoding="utf-8"))
        per_model_reports[model] = sub_rep

        c0 = _load_jsonl_map(mdir / "c0_r1_states" / slug / "r1_states.jsonl")
        failed_r1 = _load_jsonl_map(mdir / "c0_r1_states" / slug / "shared_failed_r1_states.jsonl")
        h1_cl = _load_jsonl_map(mdir / "h1_staged_diagnostics" / "staged_clustered" / slug / "thesis_agent.jsonl")
        h1_un = _load_jsonl_map(mdir / "h1_staged_diagnostics" / "staged_unclustered" / slug / "thesis_agent.jsonl")
        h1_rf = _load_jsonl_map(mdir / "h1_staged_diagnostics" / "raw_flat" / slug / "thesis_agent.jsonl")
        h2b_off_arm = _load_jsonl_map(mdir / "h2b_content_guard" / "no_content_guard" / slug / "thesis_agent.jsonl")

        pc_init = _load_jsonl_map(mdir / "h2a_patch_protocol" / slug / "shared_path_c_states.jsonl")
        h2a_wfb = _load_jsonl_map(mdir / "h2a_patch_protocol" / "whole_file_basic" / slug / "thesis_agent.jsonl")
        h2a_wf = _load_jsonl_map(mdir / "h2a_patch_protocol" / "whole_file" / slug / "thesis_agent.jsonl")
        h2a_bp = _load_jsonl_map(mdir / "h2a_patch_protocol" / "block_patch" / slug / "thesis_agent.jsonl")

        for arm_map in (c0, h1_cl, h1_un, h1_rf, h2b_off_arm, h2a_wfb, h2a_wf, h2a_bp):
            transport_err_total += sum(1 for r in arm_map.values() if r.get("transport_error") is not None)

        h1_agg_r1_valid += sum(1 for r in c0.values() if r.get("valid"))
        h1_agg_fail_n += len(failed_r1)

        # Full N=300 trajectory denominator (R1 valid counts as True for all arms) + R1 semantic coverage cross-check
        for sid, r1_rec in sorted(c0.items()):
            if r1_rec.get("valid"):
                h1_full300_cl_vs_raw.append((sid, model, True, True))
                h1_full300_un_vs_raw.append((sid, model, True, True))
                h1_full300_cl_vs_un.append((sid, model, True, True))
                init = r1_rec["rounds"][0]
                st_r1 = SimpleNamespace(valid=True, source=init["source"], semantic_model=init.get("semantic_model"))
                cov_reqs_all.add(sid)
                cov_counts["compiled_outputs"] += 1
                cl_map = inspect_clauses(samples_prompt[sid], st_r1)
                any_ev = False
                non_cont_ev = False
                for x in cl_map.values():
                    if x["status"] == "unverifiable":
                        cov_counts["unverifiable_obligations"] += 1
                    else:
                        any_ev = True
                        if x["projection"] == "named_container":
                            cov_counts["container_obligations"] += 1
                        else:
                            non_cont_ev = True
                            cov_counts["non_container_obligations"] += 1
                if any_ev:
                    cov_reqs_any.add(sid)
                    cov_counts["outputs_with_any_evidence"] += 1
                    if non_cont_ev:
                        cov_reqs_non_cont.add(sid)
                        cov_counts["outputs_with_non_container_evidence"] += 1
                    else:
                        cov_counts["outputs_with_container_only_evidence"] += 1
            else:
                cl_v0 = bool(h1_cl[sid]["valid"])
                un_v0 = bool(h1_un[sid]["valid"])
                rf_v0 = bool(h1_rf[sid]["valid"])
                h1_full300_cl_vs_raw.append((sid, model, rf_v0, cl_v0))
                h1_full300_un_vs_raw.append((sid, model, rf_v0, un_v0))
                h1_full300_cl_vs_un.append((sid, model, un_v0, cl_v0))

        for sid, st in sorted(failed_r1.items()):
            cl_v = bool(h1_cl[sid]["valid"])
            un_v = bool(h1_un[sid]["valid"])
            rf_v = bool(h1_rf[sid]["valid"])
            off_v = bool(h2b_off_arm[sid]["valid"])
            h1_agg_fin["staged_clustered"] += int(cl_v)
            h1_agg_fin["staged_unclustered"] += int(un_v)
            h1_agg_fin["raw_flat"] += int(rf_v)
            h1_agg_fin["no_content_guard"] += int(off_v)

            h1_fin_cl_vs_raw.append((sid, model, rf_v, cl_v))
            h1_fin_un_vs_raw.append((sid, model, rf_v, un_v))
            h1_fin_cl_vs_un.append((sid, model, un_v, cl_v))
            h2b_live_on_vs_off.append((sid, model, off_v, cl_v))

            if st.get("r1_stratum") == "syntax_blocked":
                h1_agg_syn_n += 1
                cl_r2 = _r2_retained_syntax_clear(h1_cl[sid])
                un_r2 = _r2_retained_syntax_clear(h1_un[sid])
                rf_r2 = _r2_retained_syntax_clear(h1_rf[sid])
                h1_agg_r2["staged_clustered"] += int(cl_r2)
                h1_agg_r2["staged_unclustered"] += int(un_r2)
                h1_agg_r2["raw_flat"] += int(rf_r2)
                h1_r2_cl_vs_raw.append((sid, model, rf_r2, cl_r2))
                h1_r2_un_vs_raw.append((sid, model, rf_r2, un_r2))
                h1_r2_cl_vs_un.append((sid, model, un_r2, cl_r2))

        h2a_n_total += len(pc_init)
        for sid in sorted(pc_init):
            wfb_r, wf_r, bp_r = h2a_wfb[sid], h2a_wf[sid], h2a_bp[sid]
            h2a_bp_vs_wf.append((sid, model, bool(wf_r["valid"]), bool(bp_r["valid"])))
            h2a_bp_vs_wfb.append((sid, model, bool(wfb_r["valid"]), bool(bp_r["valid"])))
            h2a_wf_vs_wfb.append((sid, model, bool(wfb_r["valid"]), bool(wf_r["valid"])))

            bp_ns = bool((bp_r["agent_audit"]["round_audits"][1]).get("candidate_valid") and (bp_r["agent_audit"]["round_audits"][1]).get("accepted"))
            wf_ns = bool((wf_r["agent_audit"]["round_audits"][1]).get("candidate_valid") and (wf_r["agent_audit"]["round_audits"][1]).get("accepted"))
            h2a_next_bp_vs_wf.append((sid, model, wf_ns, bp_ns))

            for name, rec in (("whole_file_basic", wfb_r), ("whole_file", wf_r), ("block_patch", bp_r)):
                st1 = rec["agent_audit"]["round_audits"][1]
                h2a_agg[name]["n"] += 1
                h2a_agg[name]["next_accepted"] += int(bool(st1.get("accepted")))
                h2a_agg[name]["next_valid"] += int(bool(st1.get("candidate_valid") and st1.get("accepted")))
                h2a_agg[name]["final_valid"] += int(bool(rec["valid"]))
                reason = str(st1.get("decision_reason") or "")
                if any(k in reason for k in ("out_of_scope", "protocol", "protected_bytes", "boundary")):
                    h2a_agg[name]["narrow_proto_or_scope_reject"] += 1
                if any(
                    k in reason
                    for k in (
                        "out_of_scope",
                        "protocol",
                        "protected_bytes",
                        "boundary",
                        "unbalanced_braces",
                        "mismatched_block_name",
                        "unauthorized_sibling",
                        "unauthorized_import",
                        "unauthorized_statement",
                        "malformed_patch",
                    )
                ):
                    h2a_agg[name]["proto_or_scope_reject"] += 1
                tok = rec.get("total_output_tokens")
                if isinstance(tok, (int, float)):
                    h2a_tok_sums[name].append(float(tok))

        # H2b offline 4-way screen on this model's trajectories
        h2b_off = sub_rep.get("h2b_offline") or {}
        h2b_off_agg_pairs += int(h2b_off.get("total_stage_c_candidate_pairs") or 0)
        h2b_off_agg_rej += int(h2b_off.get("content_guard_rejected_count") or 0)
        h2b_off_agg_flips += int(h2b_off.get("decision_flip_count") or 0)
        rej_keys = {
            (str(x.get("arm")), str(x.get("sample")), int(x.get("round") or 0))
            for x in (h2b_off.get("rejections_for_review") or [])
        }

        # Scan clause_change_audit and 70% external screen on all rounds
        named_arms = (
            ("staged_clustered", h1_cl),
            ("staged_unclustered", h1_un),
            ("raw_flat", h1_rf),
            ("no_content_guard", h2b_off_arm),
            ("whole_file_basic", h2a_wfb),
            ("whole_file", h2a_wf),
            ("block_patch", h2a_bp),
        )
        for arm_name, arm_map in named_arms:
            for sid, rec in arm_map.items():
                turns = rec.get("rounds") or []
                audits = (rec.get("agent_audit") or {}).get("round_audits") or []
                for idx in range(1, len(audits)):
                    st = audits[idx]
                    if idx >= len(turns) or not st.get("candidate_extracted_ok"):
                        continue
                    llm_info = turns[idx].get("llm") or {}
                    if llm_info.get("truncated"):
                        continue
                    b_src = str(turns[idx - 1].get("source") or "")
                    c_src = str(st.get("candidate_source") or "")
                    if not b_src or not c_src:
                        continue
                    h2b_4way["evaluated_pairs"] += 1
                    ext_flag = bool(external_reject(b_src, c_src))
                    old_flag = (
                        st.get("decision_reason") == "content_deletion_guard"
                        or (arm_name, sid, idx + 1) in rej_keys
                    )
                    cca = st.get("clause_change_audit")
                    cca_loss = bool(isinstance(cca, dict) and (cca.get("loss") or []))
                    cca_risk = bool(isinstance(cca, dict) and (cca.get("at_risk") or []))
                    if ext_flag:
                        h2b_4way["external_70pct_or_pkg"] += 1
                    if old_flag:
                        h2b_4way["old_3threshold_guard"] += 1
                    if ext_flag and old_flag:
                        h2b_4way["overlap_ext_and_old"] += 1
                    if isinstance(cca, dict):
                        clause_audit_events["both_valid_audited"] += 1
                        if cca_loss:
                            clause_audit_events["with_loss"] += 1
                        if cca_risk:
                            clause_audit_events["with_at_risk"] += 1
                        if cca.get("gain"):
                            clause_audit_events["with_gain"] += 1
                        if cca.get("preserved"):
                            clause_audit_events["with_preserved"] += 1

    def _per_model_stats(rows: list[tuple[str, str, bool, bool]]) -> dict[str, Any]:
        by_m = {}
        pvals = {}
        for m in models:
            sub = [r for r in rows if r[1] == m]
            if not sub:
                continue
            st = paired(sub)
            by_m[m] = st
            pvals[m] = st["p_exact"]
        adj = holm(pvals) if pvals else {}
        for m, p in adj.items():
            by_m[m]["p_holm_within_contrast"] = round(p, 4)
        return {"overall_cluster_bootstrap": paired(rows), "by_model": by_m}

    # Family-wise Holm for H1 (2 adjacent comparisons x 4 models = 8 tests per OFFLINE_HANDOFF.md)
    h1_r2_adj_p: dict[str, float] = {}
    h1_fin_adj_p: dict[str, float] = {}
    for m in models:
        h1_r2_adj_p[f"{m}::un_vs_raw"] = paired([r for r in h1_r2_un_vs_raw if r[1] == m])["p_exact"]
        h1_r2_adj_p[f"{m}::cl_vs_un"] = paired([r for r in h1_r2_cl_vs_un if r[1] == m])["p_exact"]
        h1_fin_adj_p[f"{m}::un_vs_raw"] = paired([r for r in h1_fin_un_vs_raw if r[1] == m])["p_exact"]
        h1_fin_adj_p[f"{m}::cl_vs_un"] = paired([r for r in h1_fin_cl_vs_un if r[1] == m])["p_exact"]

    stats = {
        "h1_r2_syntax_clear": {
            "staged_clustered_vs_raw_flat": _per_model_stats(h1_r2_cl_vs_raw),
            "staged_unclustered_vs_raw_flat": _per_model_stats(h1_r2_un_vs_raw),
            "staged_clustered_vs_staged_unclustered": _per_model_stats(h1_r2_cl_vs_un),
            "adjacent_family_holm_8tests": {k: round(v, 4) for k, v in holm(h1_r2_adj_p).items()},
        },
        "h1_final_csr4_failed_r1": {
            "staged_clustered_vs_raw_flat": _per_model_stats(h1_fin_cl_vs_raw),
            "staged_unclustered_vs_raw_flat": _per_model_stats(h1_fin_un_vs_raw),
            "staged_clustered_vs_staged_unclustered": _per_model_stats(h1_fin_cl_vs_un),
            "adjacent_family_holm_8tests": {k: round(v, 4) for k, v in holm(h1_fin_adj_p).items()},
        },
        "h1_final_csr4_full300": {
            "staged_clustered_vs_raw_flat": _per_model_stats(h1_full300_cl_vs_raw),
            "staged_unclustered_vs_raw_flat": _per_model_stats(h1_full300_un_vs_raw),
            "staged_clustered_vs_staged_unclustered": _per_model_stats(h1_full300_cl_vs_un),
        },
        "h2a_final_valid": {
            "block_patch_vs_whole_file": _per_model_stats(h2a_bp_vs_wf),
            "block_patch_vs_whole_file_basic": _per_model_stats(h2a_bp_vs_wfb),
            "whole_file_vs_whole_file_basic": _per_model_stats(h2a_wf_vs_wfb),
        },
        "h2a_next_step_valid": {
            "block_patch_vs_whole_file": _per_model_stats(h2a_next_bp_vs_wf),
        },
        "h2b_live_final_valid": {
            "guard_on_vs_guard_off": _per_model_stats(h2b_live_on_vs_off),
        },
    }

    arch_path = REPO_ROOT / "research" / "results" / "archives" / "stage_c_controlled_v2_raw.tar.xz"
    manifest_path = arch_path.parent / "ARCHIVE_MANIFEST.json"
    if "--reuse-archive" in sys.argv and arch_path.is_file() and manifest_path.is_file():
        arch_meta = json.loads(manifest_path.read_text(encoding="utf-8"))[arch_path.name]
    else:
        arch_meta = _archive_all_four(arch_path)

    combined = {
        "protocol": "stage_c_controlled_v2",
        "models": models,
        "samples_per_model": 75,
        "transport_errors_total": transport_err_total,
        "c0_r1_valid_total": h1_agg_r1_valid,
        "failed_r1_total": h1_agg_fail_n,
        "syntax_blocked_total": h1_agg_syn_n,
        "h1_r2_retained_syntax_clear": dict(h1_agg_r2),
        "h1_final_repaired_on_failed_r1": dict(h1_agg_fin),
        "h2a_shared_path_c_total": h2a_n_total,
        "h2a_summary": {
            k: {
                **dict(v),
                "avg_output_tokens": round(sum(h2a_tok_sums[k]) / len(h2a_tok_sums[k]), 1)
                if h2a_tok_sums[k]
                else 0.0,
            }
            for k, v in h2a_agg.items()
        },
        "h2b_offline": {
            "counterfactual_pairs": h2b_off_agg_pairs,
            "old_guard_rejected": h2b_off_agg_rej,
            "old_guard_decision_flips": h2b_off_agg_flips,
            "four_way_screen": dict(h2b_4way),
            "clause_change_audit": dict(clause_audit_events),
        },
        "r1_semantic_evidence_coverage": {
            **dict(cov_counts),
            "unique_compiled_requirements": len(cov_reqs_all),
            "requirements_with_any_evidence": len(cov_reqs_any),
            "requirements_with_non_container_evidence": len(cov_reqs_non_cont),
        },
        "paired_statistics": stats,
        "archive": arch_meta,
    }

    (OUT_DIR / "STAGE_C_CONTROLLED_V2_COMBINED_REPORT.json").write_text(
        json.dumps(combined, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # Render crisp Markdown
    def _ci_str(st: dict[str, Any]) -> str:
        iv = st.get("interval")
        if not iv:
            return f"{st['delta']:+.4f}"
        return f"{st['delta']:+.4f} (95% CI [{iv[0]:+.4f}, {iv[1]:+.4f}])"

    md: list[str] = [
        "# Stage C `controlled_v2` 4-Model Combined Report (`split1_dev_diag`, D4 Fixed OFF)",
        "",
        f"- **Models (4)**: `{', '.join(models)}` (`75` samples each, `RequestBudget(4)`, Pilot `0.63.1`, **0 transport errors**)",
        f"- **Shared Failed R1 Pool**: **{h1_agg_fail_n}** (`117/300` R1 valid; **{h1_agg_syn_n}** syntax-blocked, `{h1_agg_fail_n - h1_agg_syn_n}` syntax-clear semantic)",
        f"- **Archive**: `research/results/archives/stage_c_controlled_v2_raw.tar.xz` (`{arch_meta['raw_mb']} MB -> {arch_meta['compressed_mb']} MB`, `{arch_meta['file_count']}` files, `sha256={arch_meta['sha256'][:12]}`)",
        "",
        "## 1. H1 — Staged & Clustered Diagnostics (Identical Retrieval/Cards/Windows/Cap Across Arms)",
        "",
        f"- **Primary Endpoint — R2 Retained Syntax Clear (`N={h1_agg_syn_n}` syntax-blocked starts)**:",
        f"  - `staged_unclustered`: **{h1_agg_r2['staged_unclustered']}/{h1_agg_syn_n} ({h1_agg_r2['staged_unclustered']/h1_agg_syn_n*100:.1f}%)** | vs `raw_flat`: {_ci_str(stats['h1_r2_syntax_clear']['staged_unclustered_vs_raw_flat']['overall_cluster_bootstrap'])}",
        f"  - `staged_clustered`: **{h1_agg_r2['staged_clustered']}/{h1_agg_syn_n} ({h1_agg_r2['staged_clustered']/h1_agg_syn_n*100:.1f}%)** | vs `raw_flat`: {_ci_str(stats['h1_r2_syntax_clear']['staged_clustered_vs_raw_flat']['overall_cluster_bootstrap'])}",
        f"  - `raw_flat`: **{h1_agg_r2['raw_flat']}/{h1_agg_syn_n} ({h1_agg_r2['raw_flat']/h1_agg_syn_n*100:.1f}%)**",
        f"- **Secondary Endpoint — Final CSR@4 (`N=300` full trajectories; `{h1_agg_fail_n}` failed-R1 pool reported separately)**:",
        f"  - `raw_flat`: **{h1_agg_r1_valid + h1_agg_fin['raw_flat']}/300 ({(h1_agg_r1_valid + h1_agg_fin['raw_flat'])/3:.1f}%)** (`{h1_agg_fin['raw_flat']}/{h1_agg_fail_n}` repaired)",
        f"  - `staged_unclustered`: **{h1_agg_r1_valid + h1_agg_fin['staged_unclustered']}/300 ({(h1_agg_r1_valid + h1_agg_fin['staged_unclustered'])/3:.1f}%)** (`{h1_agg_fin['staged_unclustered']}/{h1_agg_fail_n}` repaired) | Full N=300 vs `raw_flat`: {_ci_str(stats['h1_final_csr4_full300']['staged_unclustered_vs_raw_flat']['overall_cluster_bootstrap'])} | Failed-R1 N={h1_agg_fail_n}: {_ci_str(stats['h1_final_csr4_failed_r1']['staged_unclustered_vs_raw_flat']['overall_cluster_bootstrap'])}",
        f"  - `staged_clustered`: **{h1_agg_r1_valid + h1_agg_fin['staged_clustered']}/300 ({(h1_agg_r1_valid + h1_agg_fin['staged_clustered'])/3:.1f}%)** (`{h1_agg_fin['staged_clustered']}/{h1_agg_fail_n}` repaired) | Full N=300 vs `raw_flat`: {_ci_str(stats['h1_final_csr4_full300']['staged_clustered_vs_raw_flat']['overall_cluster_bootstrap'])} | Failed-R1 N={h1_agg_fail_n}: {_ci_str(stats['h1_final_csr4_failed_r1']['staged_clustered_vs_raw_flat']['overall_cluster_bootstrap'])}",
        "",
        "| Model | R1 Valid | Syn-Blk | `staged_unclustered` R2 / CSR@4 | `staged_clustered` R2 / CSR@4 | `raw_flat` R2 / CSR@4 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for m in models:
        c0_m = per_model_reports[m]["c0_r1_strata"][m]
        h1_m = per_model_reports[m]["h1_results"][m]
        md.append(
            f"| `{m}` | {c0_m['valid_at_r1']}/75 | {c0_m['syntax_blocked']} | "
            f"{h1_m['staged_unclustered']['r2_syntax_clear_on_syn_blocked']} / **{h1_m['staged_unclustered']['full_csr_at_4']*100:.1f}%** | "
            f"{h1_m['staged_clustered']['r2_syntax_clear_on_syn_blocked']} / **{h1_m['staged_clustered']['full_csr_at_4']*100:.1f}%** | "
            f"{h1_m['raw_flat']['r2_syntax_clear_on_syn_blocked']} / **{h1_m['raw_flat']['full_csr_at_4']*100:.1f}%** |"
        )

    md.extend(
        [
            "",
            f"## 2. H2a — 3-Arm Fixed-Boundary Patch Protocol (`N={h2a_n_total}` Shared Path C Starts)",
            "",
            "| Protocol | Next-Step Accepted | Next-Step Valid | Final Valid | Proto/Scope Reject | Avg Out Tokens |",
            "| :--- | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for proto in ("whole_file_basic", "whole_file", "block_patch"):
        st = combined["h2a_summary"][proto]
        n_p = st.get("n", 0) or 1
        na = st.get("next_accepted", 0)
        nv = st.get("next_valid", 0)
        fv = st.get("final_valid", 0)
        md.append(
            f"| `{proto}` | {na}/{n_p} ({na/n_p*100:.1f}%) | "
            f"{nv}/{n_p} ({nv/n_p*100:.1f}%) | "
            f"**{fv}/{n_p} ({fv/n_p*100:.1f}%)** | "
            f"{st.get('proto_or_scope_reject', 0)} | **{st.get('avg_output_tokens', 0.0):.1f}** |"
        )
    md.extend(
        [
            "",
            f"- `block_patch` vs `whole_file` (Final Valid): {_ci_str(stats['h2a_final_valid']['block_patch_vs_whole_file']['overall_cluster_bootstrap'])}",
            f"- `block_patch` vs `whole_file_basic` (Final Valid): {_ci_str(stats['h2a_final_valid']['block_patch_vs_whole_file_basic']['overall_cluster_bootstrap'])}",
            "",
            "## 3. H2b — Content-Retention Guard & Semantic Observer",
            "",
            f"- **Offline Fixed-Candidate Counterfactual**: `{h2b_off_agg_pairs}` pairs, `{h2b_off_agg_rej}` old Layer-3 rejects, `{h2b_off_agg_flips}` decision flips",
            f"- **4-Way Offline Retention Screen (`{h2b_4way['evaluated_pairs']}` non-truncated pairs)**:",
            f"  - `old_3threshold_guard`: `{h2b_4way['old_3threshold_guard']}` | `external_70pct_or_pkg`: `{h2b_4way['external_70pct_or_pkg']}` | `overlap`: `{h2b_4way['overlap_ext_and_old']}`",
            f"  - `clause_change_audit` (both-valid pairs): `{dict(clause_audit_events)}`",
            (
                f"- **Live Shared-Start Control (`guard_on` vs `guard_off`, `N={h1_agg_fail_n}`)**: "
                f"`guard_on` = `{h1_agg_fin['staged_clustered']}/{h1_agg_fail_n}` vs `guard_off` = `{h1_agg_fin['no_content_guard']}/{h1_agg_fail_n}` "
                f"| {_ci_str(stats['h2b_live_final_valid']['guard_on_vs_guard_off']['overall_cluster_bootstrap'])}"
            ),
            "  *(Note: with only 1 offline Layer-3 trigger across 1,444 pairs, live arm differences should NOT be attributed to the count guard.)*",
            "",
            "## 4. R1 Deterministic Semantic Evidence Coverage Cross-Check (`controlled_v2` Valid R1 Drafts)",
            "",
            f"- **Compiled R1 outputs**: `{cov_counts['compiled_outputs']}` across `{len(cov_reqs_all)}` unique requirements",
            f"- **Outputs with any deterministic evidence**: `{cov_counts['outputs_with_any_evidence']}/{cov_counts['compiled_outputs']}` (`{cov_counts['outputs_with_any_evidence']/max(1, cov_counts['compiled_outputs'])*100:.1f}%`) — container-only: `{cov_counts['outputs_with_container_only_evidence']}` (`{cov_counts['outputs_with_container_only_evidence']/max(1, cov_counts['compiled_outputs'])*100:.1f}%`), **non-container substantive**: `{cov_counts['outputs_with_non_container_evidence']}` (`{cov_counts['outputs_with_non_container_evidence']/max(1, cov_counts['compiled_outputs'])*100:.1f}%`)",
            f"- **Obligation records**: `{cov_counts['container_obligations']}` container-level, **`{cov_counts['non_container_obligations']}` non-container substantive**, `{cov_counts['unverifiable_obligations']}` unverifiable",
            f"- **Requirement-level coverage**: any `{len(cov_reqs_any)}/{len(cov_reqs_all)}` (`{len(cov_reqs_any)/max(1, len(cov_reqs_all))*100:.1f}%`), **non-container** `{len(cov_reqs_non_cont)}/{len(cov_reqs_all)}` (`{len(cov_reqs_non_cont)/max(1, len(cov_reqs_all))*100:.1f}%`)",
            "  *(Precision and recall on real distributions still require independent human dual-blind calibration; zero `missing` outputs on valid drafts does not establish accuracy.)*",
        ]
    )

    (OUT_DIR / "STAGE_C_CONTROLLED_V2_COMBINED_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
