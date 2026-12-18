"""Choose an outcome-blind small feasibility cohort and capture prompts. No gateway."""

import asyncio
import hashlib
import json
from dataclasses import replace

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis import rq1_isolation  # noqa: F401
from research.analysis.review_joint_bank import P, requirements
from research.analysis.semantic_opportunity import ARCHIVE, EXPECTED, cohort
from research.analysis.stage4_ablation import _PromptCaptureClient
from research.thesis_agent.agent import (
    resolve_model_temperature,
    run_thesis_agent_sample,
)
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.pilot_runtime import TOOLING

PRESETS = ("binding_repair_v1", "cross_decl_v1")
STRATA = ("path_b_syntax_unblock", "path_c_scoped_semantic")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def select(rows):
    """Use only shared-start and routing fields. Distinct requirements across all pairs."""
    candidates = {}
    for row in rows:
        group = row["model"], row["cand_r2_route"]
        if (
            group[1] in STRATA
            and row["base_r2_route"] == group[1]
            and row["outcome"] == "diverged_r2_prompt_verbatim_needs_live"
            and row["remaining_budget"] == 3
            and not row["r1_state_changed"]
        ):
            key = digest("|".join(["pilot-1", *group, row["sample"], row["init_sha256"]]))
            candidates.setdefault(group, []).append((key, row))
    used, chosen = set(), []
    for group in sorted(candidates, key=lambda g: (len(candidates[g]), g)):
        for _, row in sorted(candidates[group], key=lambda x: x[0]):
            if row["sample"] not in used:
                chosen.append(row)
                used.add(row["sample"])
                break
    if len(chosen) != 8 or len({r["model"] for r in chosen}) != 4:
        raise ValueError("Need both routes per model and eight different requirements")
    return chosen


async def main():
    data = json.loads((P / "next_stage_m2/stage4_prefix_audit_v2.json").read_text(encoding="utf-8"))
    if data["archive"] != EXPECTED or data["arm_filter"] != "staged_unclustered":
        raise ValueError("Historical cohort drift")
    rows = select(data["rows"][PRESETS[1]])
    keys = {(r["model"], r["sample"]) for r in rows}
    starts = {}
    for arm, record in cohort(ARCHIVE):
        k = record["model"], record["sample_id"]
        if k in keys and arm == data["arm_filter"]:
            if k in starts:
                raise ValueError("Repeated start")
            starts[k] = (
                record["rounds"][0]["source"],
                record["agent_audit"]["round_audits"][0]["http_attempts"],
            )
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    prompts = requirements()
    plans = []
    try:
        for row in rows:
            model, sid = row["model"], row["sample"]
            src, used = starts[model, sid]
            if not digest(src).startswith(row["init_sha256"]) or used != 1:
                raise ValueError("Unverified start")
            sha, cards = {}, []
            for preset in PRESETS:
                cfg = replace(
                    ThesisAgentConfig.from_ablation(preset),
                    enable_semantic_polish=False,
                )
                capture = _PromptCaptureClient()
                rec = await run_thesis_agent_sample(
                    sample={
                        "sample_id": sid,
                        "input": {"requirement_prompt": prompts[sid]},
                    },
                    model=model,
                    ref_model=None,
                    validator=pilot,
                    val_lock=asyncio.Lock(),
                    client=capture,
                    temperature=resolve_model_temperature(model),
                    config=cfg,
                    initial_state={"source": src, "requests_used": used},
                )
                if rec["rounds"][0]["source"] != src or not capture.messages_sha256:
                    raise ValueError("R1 changed or R2 unavailable")
                route = rec["agent_audit"]["round_audits"][1]["route"]
                if route["route"] != row["cand_r2_route"]:
                    raise ValueError("Route mismatch")
                if not route.get("selected_cards") or len(capture.calls) != 1:
                    raise ValueError("Missing cards or ambiguous R2 capture")
                field = "base_prompt_sha256" if preset == PRESETS[0] else "cand_prompt_sha256"
                if not capture.messages_sha256.startswith(row[field]):
                    raise ValueError("Prompt differs from pinned preflight")
                cards.append(route["selected_cards"])
                sha[preset] = capture.messages_sha256
            if cards[0] != cards[1] or len(set(sha.values())) != 2:
                raise ValueError("Unequal cards or no prompt intervention")
            plans.append(
                {
                    "model": model,
                    "sample": sid,
                    "route": row["cand_r2_route"],
                    "start_sha256": digest(src),
                    "prompt_sha256": sha,
                    "cards": cards[0],
                    "temperature": resolve_model_temperature(model),
                }
            )
    finally:
        await pilot.aclose()
    return {
        "archive": EXPECTED,
        "starts": plans,
        "actual_model_calls": 0,
        "per_arm_future_http_cap": 1,
        "future_http_cap_total": 2 * len(plans),
        "purpose": "R2 feasibility only. Shared first draft already consumed one request.",
    }


if __name__ == "__main__":
    print(json.dumps(asyncio.run(main()), sort_keys=True, indent=2))
