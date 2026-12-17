"""Stage 4 four-arm ablation harness, requirement-clustered 95% CI, and blind-review export.

Supports the four planned arms:
1. `controlled_v2_unclustered` (original C2 baseline)
2. `binding_repair_v1` (M2 binding repair baseline)
3. `cross_decl_v1` (Stage 1+2 diagnostic grouping, minimal cross-decl scope & unblock)
4. `cross_decl_v1_semantic` (Stage 1+2 + Stage 3 high-confidence semantic rollback)

Strict replay invariant: historical LLM replies are NEVER reused once route,
retained `best_sha256`, or prompt content diverges from the archived trajectory.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import random
import tarfile
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
from typing import Any

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.replay_fidelity import verify
from research.analysis.review_joint_bank import requirements
from research.analysis.review_joint_candidates import (
    ARCHIVE as CONTROL_ARCHIVE,
)
from research.analysis.review_joint_candidates import (
    EXPECTED as CONTROL_HASH,
)
from research.thesis_agent.agent import run_thesis_agent_sample
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.pilot_runtime import TOOLING

STAGE4_ARMS: tuple[str, ...] = (
    "controlled_v2_unclustered",
    "binding_repair_v1",
    "cross_decl_v1",
    "cross_decl_v1_semantic",
)


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _percentile(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    pos = (len(sorted_vals) - 1) * q
    lo = int(pos)
    hi = min(len(sorted_vals) - 1, lo + 1)
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def cluster_paired_pass_rate_ci(
    pairs: list[dict[str, Any]],
    *,
    n_boot: int = 2000,
    seed: int = 20261217,
) -> dict[str, Any]:
    """Compute paired pass-rate delta (percentage points) and requirement-clustered 95% CI.

    Each item in `pairs` must have:
      `sample` (cluster key), `model`, `base_valid` (bool), `new_valid` (bool),
      and optional `base_http`, `new_http`, `base_pilot`, `new_pilot`,
      `semantic_alert` (bool), `semantic_loss` (bool).
    """
    if not pairs:
        return {
            "n_trajectories": 0,
            "n_requirements": 0,
            "base_pass_rate": 0.0,
            "new_pass_rate": 0.0,
            "delta_pp": 0.0,
            "ci95_low_pp": 0.0,
            "ci95_high_pp": 0.0,
            "newly_passed": 0,
            "passed_to_failed": 0,
            "both_passed": 0,
            "both_failed": 0,
            "by_model": {},
        }

    def _summarize_slice(rows: list[dict[str, Any]], boot_seed: int) -> dict[str, Any]:
        n = len(rows)
        base_pass = sum(bool(r["base_valid"]) for r in rows)
        new_pass = sum(bool(r["new_valid"]) for r in rows)
        delta_pp = 100.0 * (new_pass - base_pass) / n

        by_cluster: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in rows:
            by_cluster[str(r["sample"])].append(r)
        clusters = sorted(by_cluster.values(), key=lambda grp: str(grp[0]["sample"]))
        k = len(clusters)

        rng = random.Random(boot_seed)
        boot_deltas: list[float] = []
        for _ in range(n_boot):
            tot_n = 0
            tot_diff = 0
            for _ in range(k):
                grp = clusters[rng.randrange(k)]
                tot_n += len(grp)
                tot_diff += sum(
                    int(bool(x["new_valid"])) - int(bool(x["base_valid"])) for x in grp
                )
            boot_deltas.append(100.0 * tot_diff / tot_n if tot_n else 0.0)
        boot_deltas.sort()

        return {
            "n_trajectories": n,
            "n_requirements": k,
            "base_pass_count": base_pass,
            "new_pass_count": new_pass,
            "base_pass_rate": round(100.0 * base_pass / n, 3),
            "new_pass_rate": round(100.0 * new_pass / n, 3),
            "delta_pp": round(delta_pp, 3),
            "ci95_low_pp": round(_percentile(boot_deltas, 0.025), 3),
            "ci95_high_pp": round(_percentile(boot_deltas, 0.975), 3),
            "newly_passed": sum(
                (not r["base_valid"]) and bool(r["new_valid"]) for r in rows
            ),
            "passed_to_failed": sum(
                bool(r["base_valid"]) and (not r["new_valid"]) for r in rows
            ),
            "both_passed": sum(
                bool(r["base_valid"]) and bool(r["new_valid"]) for r in rows
            ),
            "both_failed": sum(
                (not r["base_valid"]) and (not r["new_valid"]) for r in rows
            ),
            "mean_base_http": round(
                sum(float(r.get("base_http", 0)) for r in rows) / n, 3
            ),
            "mean_new_http": round(
                sum(float(r.get("new_http", 0)) for r in rows) / n, 3
            ),
            "mean_base_pilot": round(
                sum(float(r.get("base_pilot", 0)) for r in rows) / n, 3
            ),
            "mean_new_pilot": round(
                sum(float(r.get("new_pilot", 0)) for r in rows) / n, 3
            ),
            "semantic_alerts": sum(bool(r.get("semantic_alert")) for r in rows),
            "semantic_losses": sum(bool(r.get("semantic_loss")) for r in rows),
        }

    overall = _summarize_slice(pairs, seed)
    by_model: dict[str, Any] = {}
    model_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in pairs:
        model_groups[str(r["model"])].append(r)
    for idx, (model, grp) in enumerate(sorted(model_groups.items()), 1):
        by_model[model] = _summarize_slice(grp, seed + idx * 97)
    overall["by_model"] = by_model
    return overall


def classify_blind_stratum(pair: dict[str, Any]) -> str:
    """Assign each paired trajectory to one of the four Section 3.3 review strata."""
    base_v = bool(pair["base_valid"])
    new_v = bool(pair["new_valid"])
    if (not base_v) and new_v:
        return "newly_passed"
    if base_v and (not new_v):
        return "passed_to_failed"
    if pair.get("semantic_alert") or pair.get("semantic_loss"):
        return "semantic_alert"
    return "no_alert"


def build_stratified_blind_packet(
    pairs: list[dict[str, Any]],
    *,
    seed: int = 20261217,
    max_per_stratum: int | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Build randomized A/B blind-review packets and separate sealed unblinding keys.

    Reviewer packets contain ONLY `pair_id`, `stratum`, `requirement_prompt`,
    `candidate_A`, and `candidate_B` (no model names, arm names, or sample IDs).
    """
    rng = random.Random(seed)
    by_stratum: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for p in pairs:
        if p.get("base_source") == p.get("new_source"):
            continue
        by_stratum[classify_blind_stratum(p)].append(p)

    packet: list[dict[str, Any]] = []
    sealed_key: list[dict[str, Any]] = []
    counter = 0

    for stratum in ("newly_passed", "passed_to_failed", "semantic_alert", "no_alert"):
        items = list(by_stratum.get(stratum, []))
        rng.shuffle(items)
        if max_per_stratum is not None:
            items = items[:max_per_stratum]
        for item in items:
            counter += 1
            pid = f"STAGE4_BLIND_{counter:03d}"
            swap = rng.random() < 0.5
            a_src = item["new_source"] if swap else item["base_source"]
            b_src = item["base_source"] if swap else item["new_source"]
            packet.append(
                {
                    "pair_id": pid,
                    "stratum": stratum,
                    "requirement_prompt": item["requirement_prompt"],
                    "candidate_A": a_src,
                    "candidate_B": b_src,
                }
            )
            sealed_key.append(
                {
                    "pair_id": pid,
                    "stratum": stratum,
                    "sample": item["sample"],
                    "model": item["model"],
                    "base_arm": item.get("base_arm", "base"),
                    "new_arm": item.get("new_arm", "new"),
                    "A_is": "new" if swap else "base",
                    "B_is": "base" if swap else "new",
                    "base_valid": bool(item["base_valid"]),
                    "new_valid": bool(item["new_valid"]),
                    "semantic_alert": bool(item.get("semantic_alert")),
                    "semantic_loss": bool(item.get("semantic_loss")),
                    "base_sha256": _sha256(item["base_source"]),
                    "new_sha256": _sha256(item["new_source"]),
                }
            )

    return packet, sealed_key


class _DivergenceGuardClient:
    """Stop immediately before reusing any historical reply once prompt diverges."""

    def __init__(self, expected_first_source_sha: str):
        self.expected_first_source_sha = expected_first_source_sha
        self.diverged_prompt = False
        self.prompt_has_cross_decl_guidance = False
        self.calls: list[dict[str, Any]] = []

    async def chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.0,
        max_tokens: int = 4096,
        seed: int | None = None,
        budget: Any = None,
        **kwargs: Any,
    ) -> Any:
        from research.eval.llm_client import LLMCallResult

        self.calls.append({"model": model, "messages": messages})
        self.diverged_prompt = True
        user_msg = messages[-1]["content"] if messages else ""
        if "Cross-declaration diagnostic summary:" in user_msg:
            self.prompt_has_cross_decl_guidance = True
        return LLMCallResult(
            requested_model=model,
            response_model=model,
            content="",
            reasoning_content="",
            has_reasoning=False,
            finish_reason="error",
            truncated=False,
            prompt_tokens=0,
            reasoning_tokens=0,
            completion_tokens=0,
            output_tokens=0,
            total_tokens=0,
            latency_ms=0.0,
            error="replay_stopped_at_prompt_divergence",
            http_attempts=0,
            request_params={
                "temperature": temperature,
                "max_tokens": max_tokens,
                "seed": seed,
            },
        )


async def audit_prefix_divergence(
    archive: Path = CONTROL_ARCHIVE,
    expected_hash: str = CONTROL_HASH,
    *,
    arm_filter: str = "staged_unclustered",
    presets: tuple[str, ...] = ("binding_repair_v1", "cross_decl_v1"),
    max_trajectories: int | None = None,
) -> dict[str, Any]:
    """Replay round-1 shared starts under each candidate preset and stop at first divergence.

    Measures without ANY live API calls:
    - How many historically failed or multi-round trajectories already turn valid
      at shared round-1 start (zero extra LLM calls, strictly fewer HTTP calls!)
    - How many trajectories diverge at round 2 (`needs_live_model_continuation`)
      because deterministic pre-repair changed `best_sha256` or Stage 2 guidance
      changed the repair prompt — giving the exact live-model paired call budget!
    """
    verify(archive, expected_hash)
    prompts = requirements()
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    lock = asyncio.Lock()

    records_list: list[dict[str, Any]] = []
    with tarfile.open(archive, "r|xz") as tar:
        for member in tar:
            if not member.name.endswith(
                f"/{arm_filter}/" + member.name.split("/")[-2] + "/thesis_agent.jsonl"
            ):
                parts = member.name.split("/")
                if (
                    len(parts) < 5
                    or parts[2] != arm_filter
                    or parts[-1] != "thesis_agent.jsonl"
                ):
                    continue
            for line in tar.extractfile(member):
                records_list.append(json.loads(line))
    if max_trajectories is not None:
        records_list = records_list[:max_trajectories]

    per_preset: dict[str, list[dict[str, Any]]] = {p: [] for p in presets}

    try:
        for idx, rec in enumerate(records_list, 1):
            sid = rec["sample_id"]
            r1 = rec["rounds"][0]
            a1 = rec["agent_audit"]["round_audits"][0]
            init_src = r1["source"]
            init_reqs = int(a1.get("http_attempts") or 1)
            init_sha = _sha256(init_src)

            for preset in presets:
                cfg = replace(
                    ThesisAgentConfig.from_ablation(preset),
                    enable_semantic_polish=False,
                )
                guard_client = _DivergenceGuardClient(init_sha)
                out = await run_thesis_agent_sample(
                    sample={
                        "sample_id": sid,
                        "input": {"requirement_prompt": prompts[sid]},
                    },
                    ref_model=None,
                    model=rec["model"],
                    client=guard_client,
                    validator=pilot,
                    val_lock=lock,
                    initial_state={
                        "source": init_src,
                        "requests_used": init_reqs,
                    },
                    config=cfg,
                )
                o1 = out["rounds"][0]
                oa1 = out["agent_audit"]["round_audits"][0]
                early_valid = bool(o1["valid"])
                state_changed_r1 = _sha256(o1["source"]) != init_sha
                if early_valid:
                    outcome = "early_valid_at_r1"
                elif (
                    out["agent_audit"]["stop_reason"]
                    == "ambiguous_authorization_scope_retained"
                ):
                    outcome = "stopped_scope_insufficient"
                elif state_changed_r1:
                    outcome = "diverged_r1_state_needs_live"
                elif guard_client.prompt_has_cross_decl_guidance:
                    outcome = "diverged_r2_prompt_needs_live"
                elif guard_client.diverged_prompt:
                    outcome = "identical_r2_prompt_reusable"
                else:
                    outcome = "budget_exhausted_or_stopped"

                per_preset[preset].append(
                    {
                        "sample": sid,
                        "model": rec["model"],
                        "historical_final_valid": bool(rec["valid"]),
                        "historical_first_valid_round": rec.get("first_valid_round"),
                        "historical_http_total": rec["agent_audit"][
                            "llm_http_attempts_total"
                        ],
                        "init_sha256": init_sha[:12],
                        "r1_output_sha256": _sha256(o1["source"])[:12],
                        "r1_state_changed": state_changed_r1,
                        "early_valid_at_r1": early_valid,
                        "outcome": outcome,
                        "remaining_budget": max(0, cfg.max_llm_calls - init_reqs),
                        "pre_repair_ops_count": len(oa1.get("pre_repair_ops") or []),
                    }
                )
            if idx % 40 == 0 or idx == len(records_list):
                print(f"[stage4-prefix] {idx}/{len(records_list)}", flush=True)
    finally:
        await pilot.aclose()

    summary: dict[str, Any] = {}
    for preset, rows in per_preset.items():
        outcomes = Counter(r["outcome"] for r in rows)
        early_from_hist_fail = sum(
            r["early_valid_at_r1"] and not r["historical_final_valid"] for r in rows
        )
        early_from_hist_pass = sum(
            r["early_valid_at_r1"] and r["historical_final_valid"] for r in rows
        )
        live_rows = [r for r in rows if "needs_live" in r["outcome"]]
        summary[preset] = {
            "trajectories": len(rows),
            "requirements": len({r["sample"] for r in rows}),
            "outcomes": dict(outcomes),
            "early_valid_at_r1_total": sum(r["early_valid_at_r1"] for r in rows),
            "early_valid_turning_hist_fail_to_pass": early_from_hist_fail,
            "early_valid_accelerating_hist_pass": early_from_hist_pass,
            "r1_state_changed": sum(r["r1_state_changed"] for r in rows),
            "needs_live_trajectories": len(live_rows),
            "max_live_llm_calls_upper_bound": sum(
                r["remaining_budget"] for r in live_rows
            ),
        }

    return {
        "archive": expected_hash,
        "arm_filter": arm_filter,
        "presets": list(presets),
        "summary": summary,
        "rows": per_preset,
    }


def load_jsonl_runs(folder: Path) -> dict[tuple[str, str], dict[str, Any]]:
    """Load `(model, sample_id) -> record` from a live paired-ablation output folder."""
    out: dict[tuple[str, str], dict[str, Any]] = {}
    for path in sorted(folder.rglob("thesis_agent.jsonl")):
        for raw in path.read_text(encoding="utf-8").splitlines():
            if not raw.strip():
                continue
            rec = json.loads(raw)
            key = (str(rec["model"]), str(rec["sample_id"]))
            if key in out:
                raise ValueError(f"Duplicate trajectory for {key} in {folder}")
            out[key] = rec
    return out


def compare_run_directories(
    base_dir: Path,
    new_dir: Path,
    *,
    base_arm: str = "base",
    new_arm: str = "new",
    blind_out: Path | None = None,
    key_out: Path | None = None,
) -> dict[str, Any]:
    """Compare two paired full-sample run directories with clustered 95% CI."""
    base_runs = load_jsonl_runs(base_dir)
    new_runs = load_jsonl_runs(new_dir)
    if base_runs.keys() != new_runs.keys():
        raise ValueError(
            f"Paired key mismatch: base={len(base_runs)} vs new={len(new_runs)}"
        )
    prompts = requirements()
    pairs: list[dict[str, Any]] = []
    for model, sid in sorted(base_runs):
        b, n = base_runs[(model, sid)], new_runs[(model, sid)]
        b_aud = b["agent_audit"]
        n_aud = n["agent_audit"]
        if b_aud.get("initial_state_sha256") != n_aud.get("initial_state_sha256"):
            raise ValueError(f"Shared start mismatch on {model}/{sid}")
        n_round_audits = n_aud.get("round_audits") or []
        sem_loss = any(
            (a.get("cross_decl_decision") or {}).get("rolled_back_for_semantics")
            or bool(
                (a.get("fidelity") or {})
                .get("comparisons", {})
                .get((a.get("fidelity") or {}).get("anchors", {}).get("latest", ""), {})
                .get("projections", {})
                .get("loss")
            )
            for a in n_round_audits
        )
        sem_alert = sem_loss or any(
            bool(
                (
                    (a.get("cross_decl_decision") or {}).get("semantic_advisory") or {}
                ).get("newly_conflicted_specs")
            )
            for a in n_round_audits
        )
        pairs.append(
            {
                "sample": sid,
                "model": model,
                "base_arm": base_arm,
                "new_arm": new_arm,
                "requirement_prompt": prompts.get(sid, ""),
                "base_valid": bool(b["valid"]),
                "new_valid": bool(n["valid"]),
                "base_http": int(b_aud.get("llm_http_attempts_total") or 0),
                "new_http": int(n_aud.get("llm_http_attempts_total") or 0),
                "base_pilot": int(b_aud.get("pilot_calls_used") or 0),
                "new_pilot": int(n_aud.get("pilot_calls_used") or 0),
                "base_source": b["rounds"][-1]["source"] if b.get("rounds") else "",
                "new_source": n["rounds"][-1]["source"] if n.get("rounds") else "",
                "semantic_alert": sem_alert,
                "semantic_loss": sem_loss,
            }
        )

    stats = cluster_paired_pass_rate_ci(pairs)
    result: dict[str, Any] = {
        "base_arm": base_arm,
        "new_arm": new_arm,
        "paired_stats": stats,
    }
    if blind_out is not None and key_out is not None:
        packet, sealed = build_stratified_blind_packet(pairs)
        blind_out.parent.mkdir(parents=True, exist_ok=True)
        key_out.parent.mkdir(parents=True, exist_ok=True)
        with blind_out.open("x", encoding="utf-8") as f:
            json.dump(packet, f, ensure_ascii=False, indent=2)
        with key_out.open("x", encoding="utf-8") as f:
            json.dump(sealed, f, ensure_ascii=False, indent=2)
        result["blind_packet_counts"] = dict(Counter(p["stratum"] for p in packet))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)

    p_rep = sub.add_parser("replay-audit", help="Strict prefix replay divergence audit")
    p_rep.add_argument("--arm", default="staged_unclustered")
    p_rep.add_argument(
        "--presets",
        nargs="+",
        default=["binding_repair_v1", "cross_decl_v1"],
    )
    p_rep.add_argument("--max-trajectories", type=int, default=None)
    p_rep.add_argument("--output", type=Path, required=True)

    p_cmp = sub.add_parser("compare-runs", help="Paired clustered-CI comparison")
    p_cmp.add_argument("base_dir", type=Path)
    p_cmp.add_argument("new_dir", type=Path)
    p_cmp.add_argument("--base-arm", default="controlled_v2_unclustered")
    p_cmp.add_argument("--new-arm", default="cross_decl_v1")
    p_cmp.add_argument("--blind-out", type=Path, default=None)
    p_cmp.add_argument("--key-out", type=Path, default=None)
    p_cmp.add_argument("--output", type=Path, required=True)

    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    args.output.parent.mkdir(parents=True, exist_ok=True)

    if args.mode == "replay-audit":
        out_data = asyncio.run(
            audit_prefix_divergence(
                arm_filter=args.arm,
                presets=tuple(args.presets),
                max_trajectories=args.max_trajectories,
            )
        )
    else:
        out_data = compare_run_directories(
            args.base_dir,
            args.new_dir,
            base_arm=args.base_arm,
            new_arm=args.new_arm,
            blind_out=args.blind_out,
            key_out=args.key_out,
        )

    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(out_data, handle, ensure_ascii=False, indent=2, sort_keys=True)
    print(json.dumps(out_data.get("summary") or out_data["paired_stats"], indent=2))
