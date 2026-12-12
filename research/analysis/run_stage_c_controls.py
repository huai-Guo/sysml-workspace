"""
Stage C four-model mechanism control runner (`H1`, `H2a`, `H2b`) on `split1_dev_diag`
with D4 (`enable_semantic_polish`) FIXED OFF (`False`).

Pre-registered 4 models (`THESIS_AGENT_V2_DESIGN.md` Section 4-5):
  1. dashscope/deepseek-v4.1-flash (temp=0.0)
  2. qwen4-max                     (temp=0.0)
  3. zhipu/glm-5.4                 (temp=0.0)
  4. moonshot/kimi-k3.1-pro        (temp=1.0)  [ordered last to avoid contention with Kimi prescreen]

Pipeline stages (all atomic-checkpointed & resumable with config + start-state SHA-256 verification):
  - `c0`: Freeze verifiable Round-1 start states (`max_llm_calls=1`, `enable_semantic_polish=False`),
          recording exact `http_attempts`, `source_sha256`, Pilot `0.63.1` diagnostics, and syntax stratum.
  - `h1`: From identical frozen failed Round-1 states & exact remaining `RequestBudget(4)`, compare:
          `staged_clustered` vs `staged_unclustered` vs `raw_flat` (all `D4=False`, `block_patch`).
  - `h2a`: From identical frozen verifiable Path C (`scoped_patch_ready`, `remaining_budget >= 1`) states
          collected from C0 and H1/`staged_clustered`, compare `whole_file_basic`, `whole_file` and `block_patch` (`D4=False`).
  - `h2b_offline`: Fixed-candidate paired counterfactual toggling ONLY `enable_content_guard` (`True` vs `False`)
          across all Stage C candidate transitions (historical GCR is a separate cohort).
  - `h2b_live`: Multi-round shared-start-state control from identical frozen failed Round-1 states comparing
          `h1/staged_clustered` (`enable_content_guard=True`) vs `no_content_guard` (`enable_content_guard=False`,
          same scope guard, `D4=False`).
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend" / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))

from sysml_workspace.parser import PilotSubprocessValidator

from research.eval.llm_client import AsyncEvalLLMClient, load_api_config
from research.eval.run_baselines import summarize_records
from research.thesis_agent.agent import (
    resolve_model_temperature,
    run_thesis_agent_sample,
)
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned
from research.thesis_agent.scope_guard import (
    CandidateSnapshot,
    build_candidate_snapshot,
    compute_repair_route_and_scope,
    evaluate_candidate_acceptance,
    content_evidence,
    target_progress,
)

DEV_DIAG_PATH = REPO_ROOT / "research" / "data" / "processed" / "split1_dev_diag.jsonl"
DEFAULT_OUT_DIR = REPO_ROOT / "research" / "results" / "phase3_thesis_agent" / "stage_c_controlled_v2"

STAGE_C_MODELS: tuple[str, ...] = (
    "dashscope/deepseek-v4.1-flash",
    "qwen4-max",
    "zhipu/glm-5.4",
    "moonshot/kimi-k3.1-pro",
)


def h2a_conditions() -> dict[str, ThesisAgentConfig]:
    base = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False)
    return {
        "whole_file_basic": replace(base, patch_protocol="whole_file", show_target_snippets=False),
        "whole_file": replace(base, patch_protocol="whole_file"),
        "block_patch": base,
    }


def verify_h2a_pairs(starts, arms):
    """Check the first intervention only. Later states may legitimately diverge."""
    conditions = h2a_conditions()
    if set(arms) != set(conditions):
        raise ValueError("Missing or unexpected H2a arm")
    for name, cfg in conditions.items():
        if name not in arms or set(arms[name]) != set(starts):
            raise ValueError(f"Incomplete H2a arm {name}")
        for sid, state in starts.items():
            row = arms[name][sid]
            audit = row["agent_audit"]
            steps = audit["round_audits"]
            if (len(steps) < 2 or row["model"] != state["model"] or row["sample_id"] != sid
                    or not 0 < state["requests_used"] < cfg.max_llm_calls
                    or audit["llm_budget_cap"] != cfg.max_llm_calls
                    or audit["llm_http_attempts_total"] != sum(s["http_attempts"] for s in steps)
                    or any(s["http_attempts"] < 0 for s in steps)
                    or audit["config"] != cfg.to_dict()
                    or audit["initial_state_sha256"] != state["source_sha256"]
                    or steps[0]["http_attempts"] != state["requests_used"]
                    or audit["llm_http_attempts_total"] > cfg.max_llm_calls):
                raise ValueError(f"Inconsistent H2a start {name} {sid}")
            route = steps[1]["route"]
            reference = arms["whole_file_basic"][sid]["agent_audit"]["round_audits"][1]["route"]
            if (route.get("plan_status") != "scoped_patch_ready"
                    or route.get("assigned_patch_protocol") != cfg.patch_protocol
                    or not route.get("scope_enforced")
                    or route.get("llm_import_slots") != []
                    or not route.get("context_sha256")
                    or any(k not in route or route[k] != reference.get(k) for k in
                           ("selected_cards", "prompt_diagnostics", "authorization_plan"))):
                raise ValueError(f"Inconsistent H2a inputs {name} {sid}")
    for sid in starts:
        digest = {name: arm[sid]["agent_audit"]["round_audits"][1]["route"]["context_sha256"]
                  for name, arm in arms.items()}
        if digest["block_patch"] != digest["whole_file"] or digest["whole_file_basic"] == digest["whole_file"]:
            raise ValueError(f"Invalid H2a location contrast {sid}")


def _model_slug(model: str) -> str:
    return model.replace("/", "__").replace(":", "_")


def _cfg_sha256(cfg: ThesisAgentConfig) -> str:
    return hashlib.sha256(json.dumps(cfg.to_dict(), sort_keys=True).encode("utf-8")).hexdigest()


def _load_dev_diag_samples(limit: int | None = None) -> list[dict[str, Any]]:
    rows = [json.loads(ln) for ln in DEV_DIAG_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
    return rows[:limit] if limit is not None else rows


def _load_jsonl_map(path: Path, key_field: str = "sample_id") -> dict[str, dict[str, Any]]:
    if not path.is_file():
        return {}
    out: dict[str, dict[str, Any]] = {}
    for ln in path.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        obj = json.loads(ln)
        k = obj.get(key_field)
        if k is not None:
            out[str(k)] = obj
    return out


def _save_jsonl_ordered(path: Path, mapping: dict[str, dict[str, Any]], ordered_keys: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(mapping[k], ensure_ascii=False) for k in ordered_keys if k in mapping]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


async def _build_ref_models(
    samples: list[dict[str, Any]],
    validator: PilotSubprocessValidator,
    val_lock: asyncio.Lock,
    pinned_version: str = "0.63.1",
) -> dict[str, dict[str, Any]]:
    ref_models: dict[str, dict[str, Any]] = {}
    for s in samples:
        sid = str(s["sample_id"])
        ref_obj = s.get("reference") or {}
        if isinstance(ref_obj.get("semantic_model"), dict):
            ref_models[sid] = ref_obj["semantic_model"]
            continue
        ref_src = str(ref_obj.get("sysml_source") or "")
        async with val_lock:
            res = await compile_pinned(validator, ref_src)
        if res.validator_version != pinned_version or not res.valid or res.semantic_model is None:
            raise RuntimeError(f"Reference compile failed for {sid}")
        ref_models[sid] = res.semantic_model
    return ref_models


def _classify_r1_stratum(rec: dict[str, Any], cfg: ThesisAgentConfig) -> tuple[str, str | None]:
    if rec.get("valid"):
        return "valid_at_r1", None
    r0 = (rec.get("rounds") or [{}])[0]
    aud0 = ((rec.get("agent_audit") or {}).get("round_audits") or [{}])[0]
    src = str(r0.get("source") or "")
    ext_ok = bool(r0.get("extraction_success"))
    trunc = bool(rec.get("truncated"))
    if (not ext_ok) or trunc or not src.strip():
        return "truncation_or_extract_fail", None
    syn_errs = int(aud0.get("candidate_syntax_errors") or 0)
    if syn_errs > 0:
        return "syntax_blocked", None
    # Reconstruct route to check exact Path C plan_status
    from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult

    diags = tuple(
        SysMLDiagnostic(
            severity=str(d.get("severity") or "error"),
            kind=str(d.get("kind") or "semantic"),
            message=str(d.get("message") or ""),
            line=d.get("line"),
            column=d.get("column"),
            offset=d.get("offset"),
            length=d.get("length"),
            code=d.get("code"),
        )
        for d in (r0.get("diagnostics") or [])
    )
    vr = SysMLValidationResult(
        valid=False,
        diagnostics=diags,
        semantic_model=r0.get("semantic_model"),
        partial_model=r0.get("partial_model"),
        source_sha256=str((rec.get("agent_audit") or {}).get("final_source_sha256") or ""),
    )
    route = compute_repair_route_and_scope(source=src, extracted_ok=True, truncated=False, val_result=vr, config=cfg)
    return "syntax_clear_semantic", str(route.get("plan_status") or "")


def _is_valid_checkpoint(
    obj: dict[str, Any] | None,
    *,
    model: str,
    cfg: ThesisAgentConfig,
    expected_init_sha: str | None = None,
) -> bool:
    if not isinstance(obj, dict):
        return False
    if obj.get("model") != model:
        return False
    if obj.get("api_error") is not None or obj.get("transport_error") is not None:
        return False
    aud = obj.get("agent_audit") or {}
    if aud.get("config") != cfg.to_dict():
        return False
    return not (expected_init_sha is not None and aud.get("initial_state_sha256") != expected_init_sha)


async def _run_batch_arm(
    *,
    arm_name: str,
    model: str,
    samples: list[dict[str, Any]],
    ref_models: dict[str, dict[str, Any]],
    cfg: ThesisAgentConfig,
    out_jsonl: Path,
    client: AsyncEvalLLMClient,
    validator: PilotSubprocessValidator,
    val_lock: asyncio.Lock,
    sem: asyncio.Semaphore,
    initial_states_by_sid: dict[str, dict[str, Any]] | None = None,
    max_tokens: int = 65536,
) -> dict[str, dict[str, Any]]:
    ordered_ids = [str(s["sample_id"]) for s in samples]
    existing = _load_jsonl_map(out_jsonl, key_field="sample_id")
    valid_map: dict[str, dict[str, Any]] = {}
    for sid, obj in existing.items():
        exp_sha = None
        if initial_states_by_sid is not None:
            st = initial_states_by_sid.get(sid)
            if st is None:
                continue
            exp_sha = st.get("source_sha256")
            if (obj["agent_audit"]["round_audits"][0]["http_attempts"] != st["requests_used"]):
                continue
        if _is_valid_checkpoint(obj, model=model, cfg=cfg, expected_init_sha=exp_sha):
            valid_map[sid] = obj

    pending = [s for s in samples if str(s["sample_id"]) not in valid_map]
    print(
        f"[{arm_name}] {model}: total={len(samples)} cached={len(valid_map)} pending={len(pending)}",
        flush=True,
    )
    if not pending:
        return valid_map

    ckpt_lock = asyncio.Lock()
    done_now = 0
    eff_temp = resolve_model_temperature(model, None)

    async def _one(sample_obj: dict[str, Any]) -> None:
        nonlocal done_now
        sid = str(sample_obj["sample_id"])
        init_st = (initial_states_by_sid or {}).get(sid)
        async with sem:
            rec = await run_thesis_agent_sample(
                sample=sample_obj,
                ref_model=ref_models[sid],
                model=model,
                client=client,
                validator=validator,
                val_lock=val_lock,
                config=cfg,
                temperature=eff_temp,
                max_tokens=max_tokens,
                initial_state=init_st,
            )
        async with ckpt_lock:
            valid_map[sid] = rec
            done_now += 1
            _save_jsonl_ordered(out_jsonl, valid_map, ordered_ids)
            if done_now % 10 == 0 or done_now == len(pending):
                v_cnt = sum(1 for r in valid_map.values() if r.get("valid"))
                err_cnt = sum(1 for r in valid_map.values() if r.get("transport_error") is not None)
                print(
                    f"  [{arm_name}] {model}: {done_now}/{len(pending)} new "
                    f"(done={len(valid_map)}/{len(samples)}, valid={v_cnt}, transport_err={err_cnt})",
                    flush=True,
                )

    await asyncio.gather(*(_one(s) for s in pending))
    return valid_map


def _extract_path_c_states_from_runs(
    *,
    model: str,
    c0_map: dict[str, dict[str, Any]],
    h1_clustered_map: dict[str, dict[str, Any]],
    cfg_eval: ThesisAgentConfig,
) -> tuple[dict[str, dict[str, Any]], Counter[str]]:
    """
    Collect verifiable Path C (`scoped_patch_ready`, `remaining_budget >= 1`) start states
    plus full Path C `plan_status` distribution across C0 + H1/`staged_clustered`.
    """
    path_c_states: dict[str, dict[str, Any]] = {}
    plan_status_counts: Counter[str] = Counter()

    for sid, h1_rec in sorted(h1_clustered_map.items()):
        c0_rec = c0_map.get(sid)
        if not c0_rec or c0_rec.get("valid"):
            continue
        aud = h1_rec.get("agent_audit") or {}
        round_audits = aud.get("round_audits") or []
        rounds = h1_rec.get("rounds") or []
        cum_http = 0
        for idx, ra in enumerate(round_audits):
            cum_http += int(ra.get("http_attempts") or 0)
            route = ra.get("route") or {}
            if route.get("route") == "path_c_scoped_semantic":
                pstatus = str(route.get("plan_status") or "unknown")
                plan_status_counts[pstatus] += 1
                # Predecessor state entering this Path C round is `rounds[idx - 1]`
                if idx >= 1 and idx - 1 < len(rounds):
                    prev_r = rounds[idx - 1]
                    prev_http = cum_http - int(ra.get("http_attempts") or 0)
                    if pstatus == "scoped_patch_ready" and prev_http < 4 and sid not in path_c_states:
                        src = str(prev_r.get("source") or "")
                        if src.strip():
                            path_c_states[sid] = {
                                "model": model,
                                "sample_id": sid,
                                "source": src,
                                "source_sha256": hashlib.sha256(src.encode("utf-8")).hexdigest(),
                                "extracted_ok": True,
                                "truncated": False,
                                "requests_used": max(1, prev_http),
                                "origin_round": idx,
                                "plan_status": pstatus,
                                "allowed_blocks": list(route.get("allowed_blocks") or []),
                                "locked_blocks": list(route.get("locked_blocks") or []),
                                "llm_summary": {"shared_path_c_requests_used": max(1, prev_http)},
                            }

    # Also check direct C0 syntax-clear states in case H1 didn't log a Path C round (e.g. already valid or stopped)
    for sid, c0_rec in sorted(c0_map.items()):
        if c0_rec.get("valid") or sid in path_c_states:
            continue
        stratum, pstatus = _classify_r1_stratum(c0_rec, cfg_eval)
        if stratum == "syntax_clear_semantic" and pstatus == "scoped_patch_ready":
            r0 = (c0_rec.get("rounds") or [{}])[0]
            src = str(r0.get("source") or "")
            reqs = max(1, int((c0_rec.get("agent_audit") or {}).get("llm_http_attempts_total") or 1))
            if src.strip() and reqs < 4:
                path_c_states[sid] = {
                    "model": model,
                    "sample_id": sid,
                    "source": src,
                    "source_sha256": hashlib.sha256(src.encode("utf-8")).hexdigest(),
                    "extracted_ok": True,
                    "truncated": False,
                    "requests_used": reqs,
                    "origin_round": 1,
                    "plan_status": pstatus,
                    "llm_summary": {"shared_path_c_requests_used": reqs},
                }

    return path_c_states, plan_status_counts


def _run_h2b_offline_counterfactual(out_dir: Path, review_pool: list | None = None) -> dict[str, Any]:
    """
    H2b Part 1: Fixed-candidate paired counterfactual toggling ONLY `enable_content_guard`
    (`True` vs `False`) on every candidate transition recorded across Stage C JSONLs.
    """
    by_arm = defaultdict(Counter)
    exclusions = Counter()
    reviews = []
    observed = set()
    seen = set()

    total_pairs = 0
    guard_rejected = 0
    flips: list[dict[str, Any]] = []
    triggers: Counter[str] = Counter()

    for jsonl in sorted(out_dir.glob("*/*/*/thesis_agent.jsonl")):
        arm = jsonl.parent.parent.name
        counts = by_arm[arm]
        for ln in jsonl.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            rec = json.loads(ln)
            key = (arm, rec["model"], rec["sample_id"])
            if key in seen:
                raise ValueError(f"Duplicate trajectory {key}")
            seen.add(key)
            cfg = ThesisAgentConfig(**rec["agent_audit"]["config"])
            observed.add(cfg.controlled_v2)
            if len(observed) > 1 or cfg.enable_semantic_polish or not cfg.enable_scoped_repair_and_rollback:
                raise ValueError("Mixed protocol or incompatible Stage C settings")
            cfg_on = replace(cfg, enable_content_guard=True)
            cfg_off = replace(cfg, enable_content_guard=False)
            rounds = rec.get("rounds") or []
            audits = (rec.get("agent_audit") or {}).get("round_audits") or []
            for idx, ra in enumerate(audits[1:], start=1):
                if idx >= len(rounds) or "candidate_source" not in ra:
                    exclusions[ra["decision_reason"]] += 1
                    continue
                prev_r = rounds[idx - 1]
                cand_src = ra.get("candidate_source")
                best_src = prev_r.get("source")
                if not ra.get("candidate_extracted_ok"):
                    exclusions[ra["decision_reason"]] += 1
                    continue
                if hashlib.sha256(cand_src.encode()).hexdigest() != ra["candidate_sha256"] or (
                    hashlib.sha256(best_src.encode()).hexdigest() != audits[idx - 1]["best_sha256"]
                ):
                    raise ValueError(f"Source hash mismatch {key} at {idx}")
                if ra.get("candidate_truncated", rounds[idx]["llm"]["truncated"]):
                    exclusions["truncated"] += 1
                    continue
                # Reconstruct minimal snapshots from logged Pilot outputs
                from sysml_workspace.parser.contracts import (
                    SysMLDiagnostic,
                    SysMLValidationResult,
                )

                def _vr(valid_flag: bool, diags_raw: list[dict[str, Any]], sm: Any, pm: Any, sha: str) -> SysMLValidationResult:
                    return SysMLValidationResult(
                        valid=bool(valid_flag),
                        diagnostics=tuple(
                            SysMLDiagnostic(
                                severity=str(d.get("severity") or "error"),
                                kind=str(d.get("kind") or "semantic"),
                                message=str(d.get("message") or ""),
                                line=d.get("line"),
                                column=d.get("column"),
                                offset=d.get("offset"),
                                length=d.get("length"),
                                code=d.get("code"),
                            )
                            for d in (diags_raw or [])
                        ),
                        semantic_model=sm,
                        partial_model=pm,
                        source_sha256=sha,
                    )

                best_snap: CandidateSnapshot = build_candidate_snapshot(
                    round_idx=idx,
                    source=best_src,
                    extracted_ok=bool(prev_r.get("extraction_success", True)),
                    truncated=False,
                    val_result=_vr(
                        bool(prev_r.get("valid")),
                        prev_r.get("diagnostics") or [],
                        prev_r.get("semantic_model"),
                        prev_r.get("partial_model"),
                        hashlib.sha256(best_src.encode("utf-8")).hexdigest(),
                    ) if prev_r.get("extraction_success") else None,
                )
                cand_snap: CandidateSnapshot = build_candidate_snapshot(
                    round_idx=idx + 1,
                    source=cand_src,
                    extracted_ok=True,
                    truncated=False,
                    val_result=_vr(
                        bool(ra.get("candidate_valid")),
                        ra.get("candidate_diagnostics") or [],
                        None,
                        None,
                        str(ra.get("candidate_sha256") or ""),
                    ),
                )
                if ra.get("candidate_entity_count") is not None:
                    cand_snap.entity_count = int(ra["candidate_entity_count"])

                route_info = dict(ra.get("route") or {})
                patch_meta = ra.get("patch_meta")
                dec_on = evaluate_candidate_acceptance(
                    best=best_snap, cand=cand_snap, route_info=route_info, config=cfg_on, patch_meta=patch_meta
                )
                dec_off = evaluate_candidate_acceptance(
                    best=best_snap, cand=cand_snap, route_info=route_info, config=cfg_off, patch_meta=patch_meta
                )
                logged = dec_on if cfg.enable_content_guard else dec_off
                if (logged["accepted"], logged["reason"]) != (ra["accepted"], ra["decision_reason"]):
                    raise ValueError(f"Decision mismatch {key} R{idx+1}: {logged['reason']} vs {ra['decision_reason']}")
                total_pairs += 1
                counts["replayed"] += 1
                flags = content_evidence(best_snap, cand_snap)
                if review_pool is not None and best_src.strip() and best_src != cand_src:
                    if dec_on["reason"] == "content_deletion_guard":
                        stratum = "trigger"
                    elif flags["lost_counts"]:
                        stratum = "masked" if flags["statement_delta"] >= 0 else "decrease"
                    else:
                        stratum = "no_count_warning"
                    review_pool.append((stratum, key[2], best_src, cand_src,
                                        dict(arm=arm, model=key[1], round=idx+1,
                                             on=dec_on["reason"], off=dec_off["reason"])))
                if flags["lost_counts"]:
                    counts["family_decrease"] += 1
                    if flags["statement_delta"] >= 0:
                        counts["masked_decrease"] += 1
                    if dec_on["accepted"] and cand_snap.valid:
                        counts["accepted_valid_with_family_decrease"] += 1
                if not flags["entities_observable"]:
                    counts["unobservable_joint"] += 1
                if idx == 1 and best_snap.extracted_ok and not best_snap.syntax_errors:
                    progress = target_progress(best_snap, cand_snap)
                    if progress["targets"]:
                        counts["locatable_static_starts_with_candidate"] += 1
                        if progress["resolved"] and ra["accepted"]:
                            counts["accepted_with_static_target_cleared"] += 1
                if dec_on["reason"] == "content_deletion_guard":
                    counts["rejected"] += 1
                    reviews.append({"arm": arm, "model": key[1], "sample": key[2], "round": idx+1,
                                    "trigger": dec_on["details"]["trigger"], "off_reason": dec_off["reason"]})
                    guard_rejected += 1
                    triggers[str((dec_on.get("details") or {}).get("trigger") or "unknown")] += 1
                if dec_on["accepted"] != dec_off["accepted"]:
                    counts["flips"] += 1
                    flips.append(
                        {
                            "file": str(jsonl.relative_to(out_dir)),
                            "model": rec.get("model"),
                            "sample_id": rec.get("sample_id"),
                            "round": idx + 1,
                            "route": route_info.get("route"),
                            "on_accepted": dec_on["accepted"],
                            "on_reason": dec_on["reason"],
                            "on_details": dec_on["details"],
                            "off_accepted": dec_off["accepted"],
                            "off_reason": dec_off["reason"],
                            "cand_valid": cand_snap.valid,
                            "best_modeling_total": best_snap.modeling_total,
                            "cand_modeling_total": cand_snap.modeling_total,
                        }
                    )

    res = {
        "by_arm": dict(by_arm),
        "excluded": dict(exclusions),
        "rejections_for_review": reviews,
        "total_stage_c_candidate_pairs": total_pairs,
        "content_guard_rejected_count": guard_rejected,
        "decision_flip_count": len(flips),
        "triggers": dict(triggers),
        "flips": flips,
    }
    (out_dir / "h2b_content_guard").mkdir(parents=True, exist_ok=True)
    (out_dir / "h2b_content_guard" / "H2B_OFFLINE_COUNTERFACTUAL.json").write_text(
        json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return res


def _summarize_stage_c_report(
    *,
    out_dir: Path,
    models: list[str],
    samples: list[dict[str, Any]],
    c0_by_model: dict[str, dict[str, dict[str, Any]]],
    h1_by_model: dict[str, dict[str, dict[str, dict[str, Any]]]],
    h2a_by_model: dict[str, dict[str, dict[str, dict[str, Any]]]],
    h2a_plan_counts: dict[str, Counter[str]],
    h2b_live_by_model: dict[str, dict[str, dict[str, Any]]],
    h2b_offline: dict[str, Any],
) -> dict[str, Any]:
    cfg_eval = ThesisAgentConfig(enable_semantic_polish=False)
    report: dict[str, Any] = {
        "split": "split1_dev_diag",
        "num_samples": len(samples),
        "models": models,
        "d4_enabled": False,
        "protocol": "controlled_v2",
        "c0_r1_strata": {},
        "h1_results": {},
        "h2a_results": {},
        "h2b_offline": h2b_offline,
        "h2b_live_results": {},
    }

    md: list[str] = [
        "# Stage C controlled_v2 Mechanism Controls Report (`split1_dev_diag`, D4 Fixed OFF)",
        "",
        f"- **Models**: {', '.join(f'`{m}`' for m in models)}",
        f"- **Samples**: `{len(samples)}` (`split1_dev_diag`, `RequestBudget(4)`, Pilot `0.63.1`, `enable_semantic_polish=False`)",
        "",
        "## 1. Stage C0 — Verifiable Shared Round-1 Strata",
        "",
        "| Model | Valid@R1 | Syntax-Blocked | Syntax-Clear Semantic | Trunc/Extract Fail | Failed R1 Pool (H1 Start) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]

    for m in models:
        c0 = c0_by_model.get(m) or {}
        strata = Counter()
        for rec in c0.values():
            st, _ = _classify_r1_stratum(rec, cfg_eval)
            strata[st] += 1
        failed_n = len(c0) - strata["valid_at_r1"]
        report["c0_r1_strata"][m] = dict(strata)
        md.append(
            f"| `{m}` | {strata['valid_at_r1']}/{len(c0)} | {strata['syntax_blocked']} | "
            f"{strata['syntax_clear_semantic']} | {strata['truncation_or_extract_fail']} | {failed_n} |"
        )

    # H1 table
    md.extend(
        [
            "",
            "## 2. H1 — Staged & Clustered Diagnostics (Shared Failed R1 Start States)",
            "",
            "| Model | Arm | Full CSR@4 | Repaired/FailedR1 | R2 Retained Syntax Clear (on syn-blocked) | Regress | Del2Pass | Avg Reqs | LLM seconds (audit only) |",
            "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for m in models:
        c0 = c0_by_model.get(m) or {}
        r1_strata = {sid: _classify_r1_stratum(rec, cfg_eval)[0] for sid, rec in c0.items()}
        report["h1_results"][m] = {}
        for arm in ("staged_clustered", "staged_unclustered", "raw_flat"):
            arm_map = (h1_by_model.get(m) or {}).get(arm) or {}
            if not arm_map:
                continue
            # Combine valid_at_r1 from c0 + arm trajectories for full 75-sample CSR@4
            combined = [c0[sid] if r1_strata.get(sid) == "valid_at_r1" else arm_map[sid] for sid in c0 if (r1_strata.get(sid) == "valid_at_r1" or sid in arm_map)]
            if len(combined) != len(c0):
                raise ValueError(f"Incomplete paired arm for {m}")
            summ = summarize_records(combined, max_repair_rounds=3)
            repaired_n = sum(1 for sid, r in arm_map.items() if r.get("valid"))
            syn_ids = [sid for sid, st in r1_strata.items() if st == "syntax_blocked" and sid in arm_map]
            r2_syn_clear = 0
            candidate_clear = 0
            for sid in syn_ids:
                auds = (arm_map[sid].get("agent_audit") or {}).get("round_audits") or []
                if len(auds) >= 2 and auds[1].get("candidate_syntax_errors") == 0 and auds[1].get("candidate_extracted_ok"):
                    candidate_clear += 1
                    r2_syn_clear += int(auds[1]["accepted"])
            avg_reqs = sum((r.get("agent_audit") or {}).get("llm_http_attempts_total", 1) for r in combined) / max(1, len(combined))
            # Shared-start trajectories store continuation calls only.
            avg_lat_s = sum(c0[r["sample_id"]]["total_latency_ms"] +
                            (r["total_latency_ms"] if r["sample_id"] in arm_map else 0)
                            for r in combined) / max(1, len(combined)) / 1000.0
            arm_summary = {
                "full_csr_at_4": summ["csr_at_4"],
                "repaired_from_failed_r1": f"{repaired_n}/{len(arm_map)}",
                "r2_candidate_clear": f"{candidate_clear}/{len(syn_ids)}",
                "r2_syntax_clear_on_syn_blocked": f"{r2_syn_clear}/{len(syn_ids)}",
                "regression_rate": summ.get("cross_block_regression_rate"),
                "delete_to_pass_rate": summ.get("delete_to_pass_rate"),
                "valid_only_entity_f1": summ.get("valid_only_entity_f1"),
                "avg_http_requests": round(avg_reqs, 3),
                "avg_latency_s": round(avg_lat_s, 1),
            }
            report["h1_results"][m][arm] = arm_summary
            md.append(
                f"| `{m}` | `{arm}` | {summ['csr_at_4']*100:.1f}% | {repaired_n}/{len(arm_map)} | "
                f"{r2_syn_clear}/{len(syn_ids)} | {(summ.get('cross_block_regression_rate') or 0)*100:.1f}% | "
                f"{(summ.get('delete_to_pass_rate') or 0)*100:.1f}% | {avg_reqs:.2f} | {avg_lat_s:.1f} |"
            )

    # H2a table
    md.extend(
        [
            "",
            "## 3. H2a — Local Block Patch vs Whole-File (Shared Verifiable Path C States)",
            "",
            "| Model | Protocol | Shared Path C N | Next-Step Accepted | Next-Step Valid | Final Valid | Out-of-Scope/Proto Reject | Trunc | Avg Out Tokens |",
            "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for m in models:
        report["h2a_results"][m] = {"observed_path_c_plan_statuses": dict(h2a_plan_counts.get(m) or {})}
        for proto in h2a_conditions():
            pmap = (h2a_by_model.get(m) or {}).get(proto) or {}
            if not pmap:
                continue
            n = len(pmap)
            next_acc = 0
            next_val = 0
            final_val = sum(1 for r in pmap.values() if r.get("valid"))
            proto_rej = 0
            trunc_n = 0
            out_toks: list[int] = []
            for r in pmap.values():
                auds = (r.get("agent_audit") or {}).get("round_audits") or []
                if len(auds) >= 2:
                    a1 = auds[1]
                    if a1.get("accepted"):
                        next_acc += 1
                    if a1.get("candidate_valid"):
                        next_val += 1
                    if a1.get("decision_reason") in {
                        "wrong_output_protocol",
                        "unbalanced_braces",
                        "protected_region_verification_failed",
                        "malformed_patch",
                        "patch_target_out_of_scope",
                        "unauthorized_sibling_declaration",
                        "unauthorized_import_patch",
                        "out_of_scope_modification",
                    }:
                        proto_rej += 1
                if r.get("truncated"):
                    trunc_n += 1
                out_toks.append(int(r.get("total_output_tokens") or 0))
            avg_ot = round(sum(out_toks) / max(1, len(out_toks)), 1)
            report["h2a_results"][m][proto] = {
                "n": n,
                "next_step_accepted": next_acc,
                "next_step_valid": next_val,
                "final_valid": final_val,
                "protocol_or_scope_reject": proto_rej,
                "truncated": trunc_n,
                "avg_output_tokens": avg_ot,
            }
            md.append(
                f"| `{m}` | `{proto}` | {n} | {next_acc}/{n} | {next_val}/{n} | {final_val}/{n} | "
                f"{proto_rej} | {trunc_n} | {avg_ot} |"
            )

    # H2b table
    md.extend(
        [
            "",
            "## 4. H2b — Content-Retention Guard (Offline Counterfactual + Live Shared-Start Control)",
            "",
            (
                f"- **Offline fixed-candidate counterfactual**: `{h2b_offline['total_stage_c_candidate_pairs']}` pairs evaluated, "
                f"`{h2b_offline['content_guard_rejected_count']}` rejected by Layer 3 content guard, "
                f"`{h2b_offline['decision_flip_count']}` decision flips (triggers: `{h2b_offline['triggers']}`)."
            ),
            "",
            "| Model | Arm | Repaired/FailedR1 | Full CSR@4 | Del2Pass | Mean Ent-F1 (valid) |",
            "| :--- | :--- | ---: | ---: | ---: | ---: |",
        ]
    )
    for m in models:
        c0 = c0_by_model.get(m) or {}
        r1_valid = {sid for sid, rec in c0.items() if rec.get("valid")}
        report["h2b_live_results"][m] = {}
        for label, arm_map in (
            ("guard_on (h1_clustered)", (h1_by_model.get(m) or {}).get("staged_clustered") or {}),
            ("guard_off (no_content_guard)", h2b_live_by_model.get(m) or {}),
        ):
            if not arm_map:
                continue
            combined = [c0[sid] if sid in r1_valid else arm_map[sid] for sid in c0 if (sid in r1_valid or sid in arm_map)]
            if len(combined) != len(c0):
                raise ValueError(f"Incomplete paired arm for {m}")
            summ = summarize_records(combined, max_repair_rounds=3)
            rep_n = sum(1 for r in arm_map.values() if r.get("valid"))
            ent_f1 = float(summ.get("valid_only_entity_f1") or 0.0)
            report["h2b_live_results"][m][label] = {
                "repaired": f"{rep_n}/{len(arm_map)}",
                "full_csr_at_4": summ["csr_at_4"],
                "delete_to_pass_rate": summ.get("delete_to_pass_rate"),
                "valid_only_entity_f1": ent_f1,
            }
            md.append(
                f"| `{m}` | `{label}` | {rep_n}/{len(arm_map)} | {summ['csr_at_4']*100:.1f}% | "
                f"{(summ.get('delete_to_pass_rate') or 0)*100:.1f}% | {ent_f1:.4f} |"
            )

    (out_dir / "STAGE_C_CONTROLS_REPORT.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "STAGE_C_CONTROLS_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return report


async def run_stage_c(args: argparse.Namespace) -> None:
    stages = {s.strip().lower() for s in args.stages.split(",") if s.strip()}
    models = list(args.models)
    samples = _load_dev_diag_samples(limit=args.limit)
    sample_by_id = {str(s["sample_id"]): s for s in samples}
    out_dir: Path = args.output_dir
    if out_dir.resolve() == DEFAULT_OUT_DIR.with_name("stage_c_controls").resolve():
        raise ValueError("Preserve historical Stage C. Use a new directory.")
    out_dir.mkdir(parents=True, exist_ok=True)
    if stages == {"h2b_offline"}:
        if not any(out_dir.glob("*/*/*/thesis_agent.jsonl")):
            raise FileNotFoundError("No Stage C trajectories to replay")
        _run_h2b_offline_counterfactual(out_dir)
        return
    # Refuse stale split, arm or code reuse across protocol changes.
    signature = {"models": models, "samples": list(sample_by_id), "max_tokens": args.max_tokens,
                 "sources": {str(f.relative_to(REPO_ROOT)): hashlib.sha256(f.read_bytes()).hexdigest()
                             for f in [Path(__file__).resolve(), DEV_DIAG_PATH, DEV_DIAG_PATH.with_name("pool0_syntax_cards.jsonl"),
                                       *sorted((REPO_ROOT/"research/eval").glob("*.py")),
                                       *sorted((REPO_ROOT/"research/thesis_agent").glob("*.py"))]}}
    manifest = out_dir / "CONTROL_PROTOCOL.json"
    if manifest.exists():
        if json.loads(manifest.read_text(encoding="utf-8")) != signature:
            raise ValueError("Stage C protocol mismatch. Choose a fresh directory.")
    elif any(out_dir.rglob("*.jsonl")):
        raise ValueError("Unversioned Stage C data. Choose a fresh directory.")
    else:
        manifest.write_text(json.dumps(signature, indent=2), encoding="utf-8")

    base_url, api_key = load_api_config()
    client = AsyncEvalLLMClient(
        base_url=base_url,
        api_key=api_key,
        timeout_seconds=args.timeout,
        tpm_limit=args.tpm_limit,
        stream=True,
    )
    validator = PilotSubprocessValidator(tooling_dir=TOOLING, use_daemon=True, timeout_seconds=90)
    await validator.warmup()
    val_lock = asyncio.Lock()
    sem = asyncio.Semaphore(max(1, args.concurrency))

    c0_by_model: dict[str, dict[str, dict[str, Any]]] = {}
    h1_by_model: dict[str, dict[str, dict[str, dict[str, Any]]]] = defaultdict(dict)
    h2a_by_model: dict[str, dict[str, dict[str, dict[str, Any]]]] = defaultdict(dict)
    h2a_plan_counts: dict[str, Counter[str]] = {}
    h2b_live_by_model: dict[str, dict[str, dict[str, Any]]] = {}

    base = ThesisAgentConfig(controlled_v2=True)
    cfg_c0 = replace(base, max_llm_calls=1, enable_semantic_polish=False)
    h1_configs = {
        "staged_clustered": replace(base, diagnostic_mode="staged_clustered", enable_semantic_polish=False),
        "staged_unclustered": replace(base, diagnostic_mode="staged_unclustered", enable_semantic_polish=False),
        "raw_flat": replace(base, diagnostic_mode="raw_flat", enable_semantic_polish=False),
    }
    h2a_configs = h2a_conditions()
    cfg_h2b_off = replace(base, enable_content_guard=False, enable_semantic_polish=False)

    try:
        ref_models = await _build_ref_models(samples, validator, val_lock)

        for model in models:
            slug = _model_slug(model)
            # Stage C0: Round-1 verifiable shared start states
            c0_path = out_dir / "c0_r1_states" / slug / "r1_states.jsonl"
            if "c0" in stages:
                c0_map = await _run_batch_arm(
                    arm_name="C0-R1",
                    model=model,
                    samples=samples,
                    ref_models=ref_models,
                    cfg=cfg_c0,
                    out_jsonl=c0_path,
                    client=client,
                    validator=validator,
                    val_lock=val_lock,
                    sem=sem,
                    max_tokens=args.max_tokens,
                )
            else:
                c0_map = _load_jsonl_map(c0_path)
            if set(c0_map) != set(sample_by_id):
                raise ValueError(f"Incomplete C0 for {model}")
            c0_by_model[model] = c0_map

            # Freeze failed Round-1 states with exact consumed HTTP attempts
            failed_r1_init: dict[str, dict[str, Any]] = {}
            failed_r1_samples: list[dict[str, Any]] = []
            for s in samples:
                sid = str(s["sample_id"])
                rec = c0_map.get(sid)
                if not rec or rec.get("valid") or rec.get("transport_error") is not None:
                    continue
                r0 = (rec.get("rounds") or [{}])[0]
                reqs = max(1, int((rec.get("agent_audit") or {}).get("llm_http_attempts_total") or 1))
                if reqs >= 4:
                    continue
                src = str(r0.get("source") or "")
                stratum, pstatus = _classify_r1_stratum(rec, cfg_c0)
                failed_r1_init[sid] = {
                    "sample_id": sid,
                    "model": model,
                    "source": src,
                    "source_sha256": hashlib.sha256(src.encode("utf-8")).hexdigest(),
                    "extracted_ok": bool(r0.get("extraction_success")),
                    "truncated": bool(rec.get("truncated")),
                    "requests_used": reqs,
                    "r1_stratum": stratum,
                    "r1_path_c_plan_status": pstatus,
                    "llm_summary": dict(r0.get("llm") or {"shared_start_requests_used": reqs}),
                }
                failed_r1_samples.append(s)

            frozen_r1_path = out_dir / "c0_r1_states" / slug / "shared_failed_r1_states.jsonl"
            _save_jsonl_ordered(frozen_r1_path, failed_r1_init, [str(s["sample_id"]) for s in failed_r1_samples])

            # H1: Staged/Clustered Diagnostics Control (D4=False)
            for arm_name, arm_cfg in h1_configs.items():
                arm_path = out_dir / "h1_staged_diagnostics" / arm_name / slug / "thesis_agent.jsonl"
                if "h1" in stages:
                    h1_map = await _run_batch_arm(
                        arm_name=f"H1-{arm_name}",
                        model=model,
                        samples=failed_r1_samples,
                        ref_models=ref_models,
                        cfg=arm_cfg,
                        out_jsonl=arm_path,
                        client=client,
                        validator=validator,
                        val_lock=val_lock,
                        sem=sem,
                        initial_states_by_sid=failed_r1_init,
                        max_tokens=args.max_tokens,
                    )
                else:
                    h1_map = _load_jsonl_map(arm_path)
                h1_by_model[model][arm_name] = h1_map

            if "h2a" in stages and set(h1_by_model[model]["staged_clustered"]) != set(failed_r1_init):
                raise ValueError("Run H1 before selecting shared H2a states")
            # H2a: Local Block Patch vs Whole-File on Verifiable Path C States (D4=False)
            path_c_init, pcounts = _extract_path_c_states_from_runs(
                model=model,
                c0_map=c0_map,
                h1_clustered_map=h1_by_model[model].get("staged_clustered") or {},
                cfg_eval=h1_configs["staged_clustered"],
            )
            h2a_plan_counts[model] = pcounts
            path_c_samples = [sample_by_id[sid] for sid in path_c_init if sid in sample_by_id]
            frozen_pc_path = out_dir / "h2a_patch_protocol" / slug / "shared_path_c_states.jsonl"
            _save_jsonl_ordered(frozen_pc_path, path_c_init, [str(s["sample_id"]) for s in path_c_samples])

            for proto_name, proto_cfg in h2a_configs.items():
                proto_path = out_dir / "h2a_patch_protocol" / proto_name / slug / "thesis_agent.jsonl"
                if "h2a" in stages and path_c_samples:
                    h2a_map = await _run_batch_arm(
                        arm_name=f"H2a-{proto_name}",
                        model=model,
                        samples=path_c_samples,
                        ref_models=ref_models,
                        cfg=proto_cfg,
                        out_jsonl=proto_path,
                        client=client,
                        validator=validator,
                        val_lock=val_lock,
                        sem=sem,
                        initial_states_by_sid=path_c_init,
                        max_tokens=args.max_tokens,
                    )
                else:
                    h2a_map = _load_jsonl_map(proto_path)
                h2a_by_model[model][proto_name] = h2a_map

            if "h2a" in stages or any(h2a_by_model[model].values()):
                verify_h2a_pairs(path_c_init, h2a_by_model[model])

            # H2b Live: Shared-Start-State Content Guard OFF control (D4=False)
            h2b_path = out_dir / "h2b_content_guard" / "no_content_guard" / slug / "thesis_agent.jsonl"
            if "h2b_live" in stages:
                h2b_map = await _run_batch_arm(
                    arm_name="H2b-no_content_guard",
                    model=model,
                    samples=failed_r1_samples,
                    ref_models=ref_models,
                    cfg=cfg_h2b_off,
                    out_jsonl=h2b_path,
                    client=client,
                    validator=validator,
                    val_lock=val_lock,
                    sem=sem,
                    initial_states_by_sid=failed_r1_init,
                    max_tokens=args.max_tokens,
                )
            else:
                h2b_map = _load_jsonl_map(h2b_path)
            h2b_live_by_model[model] = h2b_map

            # A subset run must not label pending models as completed.
            h2b_offline_inc = _run_h2b_offline_counterfactual(out_dir)
            _summarize_stage_c_report(
                out_dir=out_dir,
                models=list(c0_by_model),
                samples=samples,
                c0_by_model=c0_by_model,
                h1_by_model=h1_by_model,
                h2a_by_model=h2a_by_model,
                h2a_plan_counts=h2a_plan_counts,
                h2b_live_by_model=h2b_live_by_model,
                h2b_offline=h2b_offline_inc,
            )
            print(f"=== Completed Stage C controls for {model}; incremental report saved ===", flush=True)
    finally:
        await client.aclose()
        await validator.aclose()


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run Stage C 4-model H1/H2a/H2b mechanism controls (D4 fixed OFF).")
    p.add_argument("--models", nargs="+", default=list(STAGE_C_MODELS))
    p.add_argument("--stages", type=str, default="c0,h1,h2a,h2b_offline,h2b_live")
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUT_DIR)
    p.add_argument("--concurrency", type=int, default=6)
    p.add_argument("--tpm-limit", type=int, default=450000)
    p.add_argument("--max-tokens", type=int, default=65536)
    p.add_argument("--timeout", type=float, default=900.0)
    p.add_argument("--limit", type=int, default=None)
    return p.parse_args()


if __name__ == "__main__":
    asyncio.run(run_stage_c(parse_args()))
