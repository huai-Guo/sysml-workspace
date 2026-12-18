"""Check the archived prompt prefixes and shadow-render a corrected protection note."""

import asyncio
import json
from collections import Counter
from dataclasses import replace
from unittest.mock import patch

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.paired_pilot_plan import (
    ARCHIVE,
    EXPECTED,
    PRESETS,
    STRATA,
    TOOLING,
    P,
    ThesisAgentConfig,
    cohort,
    digest,
    requirements,
    run_thesis_agent_sample,
)
from research.analysis.stage4_ablation import _messages_sha256, _PromptCaptureClient
from research.thesis_agent.prompts import (
    align_protection_note,
    build_path_c_scoped_messages,
)


def contrast(**kwargs):
    """Render twice with the identical in-memory plan, changing only advisory text."""
    info = kwargs["route_info"]
    old = build_path_c_scoped_messages(**kwargs)
    aligned = build_path_c_scoped_messages(**{**kwargs, "align_scope_guidance": True})
    if not info["scope_enforced"] and old != aligned:
        raise ValueError("Unscoped prompt changed")
    actual = (
        (
            set(info["authorization_plan"]["target_spans"])
            if info["block_patch_compatible"]
            else set(info["allowed_blocks"])
        )
        if info["scope_enforced"]
        else set()
    )

    def overlap(adv):
        return sorted(actual.intersection(adv["protected_blocks"][:12]))

    if overlap(align_protection_note(info)):
        raise ValueError("Conflicting protection advice")
    return old, {
        "plan": info["plan_status"],
        "direct_overlap": overlap(info["cross_decl_guidance"]),
        "old_sha256": _messages_sha256(old),
        "new_sha256": _messages_sha256(aligned),
    }


async def check():
    data = json.loads((P / "next_stage_m2/stage4_prefix_audit_v2.json").read_text(encoding="utf-8"))
    if data["archive"] != EXPECTED or data["arm_filter"] != "staged_unclustered":
        raise ValueError("Cohort drift")
    eligible = {
        (r["model"], r["sample"]): r
        for r in data["rows"][PRESETS[1]]
        if r["cand_r2_route"] == STRATA[1]
        and not r["r1_state_changed"]
        and not r["early_valid_at_r1"]
    }
    req = requirements()
    cfg = replace(ThesisAgentConfig.from_ablation(PRESETS[1]), enable_semantic_polish=False)
    checks = []

    def record_prompt(**kwargs):
        old, audit = contrast(**kwargs)
        checks.append(audit)
        return old

    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    try:
        for arm, record in cohort(ARCHIVE):
            key = record["model"], record["sample_id"]
            if arm != data["arm_filter"] or key not in eligible:
                continue
            row = eligible.pop(key)
            src = record["rounds"][0]["source"]
            client = _PromptCaptureClient()
            idx = len(checks)
            with patch("research.thesis_agent.agent.build_path_c_scoped_messages", record_prompt):
                rec = await run_thesis_agent_sample(
                    sample={"sample_id": key[1], "input": {"requirement_prompt": req[key[1]]}},
                    model=key[0],
                    ref_model=None,
                    validator=pilot,
                    val_lock=asyncio.Lock(),
                    client=client,
                    config=cfg,
                    initial_state={"source": src, "requests_used": 1},
                )
            if len(checks) != idx + 1 or checks[idx]["old_sha256"] != client.messages_sha256:
                raise ValueError("Failed to capture unique prompt")
            if not digest(src).startswith(row["init_sha256"]) or rec["rounds"][0]["source"] != src:
                raise ValueError("Source drift")
            checks[idx].update(
                model=key[0],
                sample=key[1],
                prefix_verified=client.messages_sha256.startswith(row["cand_prompt_sha256"]),
            )
    finally:
        await pilot.aclose()
    if eligible or len(checks) != 47:
        raise ValueError("Incomplete panel")
    return {
        "checked": len(checks),
        "status": dict(Counter(x["plan"] for x in checks)),
        "prefix_mismatches": [x for x in checks if not x["prefix_verified"]],
        "changed": [x for x in checks if x["old_sha256"] != x["new_sha256"]],
        "direct_before": sum(bool(x["direct_overlap"]) for x in checks),
        "direct_after": 0,
    }


if __name__ == "__main__":
    print(json.dumps(asyncio.run(check()), sort_keys=True, indent=2))
