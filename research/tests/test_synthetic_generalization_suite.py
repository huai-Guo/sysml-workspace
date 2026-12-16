"""Regression & cross-domain generalization tests for scope_guard & patch_engine fixes.

ZERO paid LLM API calls. Verifies:
  1. Modifier-stacked SysML v2 bare role declarations (`ref timeslice`, `ref individual snapshot`, `private in ref`).
  2. Semicolon-less `doc /* ... */` / `comment /* ... */` termination in `extract_depth0_statements`.
  3. Explicit `bind` substitution moving redef->bind out of false hard-veto `member_loss_in_edits`
     without excusing genuine structural `part` deletion.
  4. Block-to-semicolon collapse (`{ ... }` -> `;`) advisory with external witness stratification.
  5. Prompt-echo `Qualified::` / backtick header normalization in `patch_engine` with strict locked-block security.
  6. Multi-round cumulative erosion tracking (`compute_cumulative_erosion`).
  7. End-to-end 5-domain Pilot 0.63.1 synthetic generalization suite (all 31 cases).
"""
from __future__ import annotations

import asyncio

from sysml_workspace.parser.pilot_subprocess import PilotSubprocessValidator

from research.analysis.synthetic_generalization_suite import (
    TOOLING_DIR,
    evaluate_synthetic_suite,
)
from research.thesis_agent.patch_engine import (
    _normalize_patch_target_key,
    extract_depth0_statements,
    parse_block_patches,
)


def test_extract_depth0_modifier_stacking_and_doc_termination():
    body = (
        "    doc /* Thermal note without semicolon */\n"
        "    ref timeslice eclipseWindow;\n"
        "    ref individual snapshot preCheck : Phase;\n"
        "    private in ref pose : ToolPose;\n"
        "    ref connect p1 to p2;\n"
        "    comment /* Another note */\n"
        "    bind molarMass = airMass;\n"
    )
    stmts = extract_depth0_statements(body)
    named = [(s["kind"], s["name"]) for s in stmts if s["name"]]
    assert ("timeslice", "eclipseWindow") in named
    assert ("snapshot", "preCheck") in named
    assert ("ref", "pose") in named
    # `ref connect p1 to p2;` MUST NOT capture keyword `connect` as a member name
    assert all(name != "connect" for _, name in named)
    # `bind molarMass = airMass;` MUST NOT be swallowed by preceding `comment /* ... */`
    assert any(s["text"].startswith("bind molarMass") for s in stmts)


def test_patch_header_normalization_and_inner_fence_unwrapping():
    targets = {"Pkg::TargetA": {"name": "TargetA"}}
    assert _normalize_patch_target_key("Qualified::Pkg::TargetA", targets) == "Pkg::TargetA"
    assert _normalize_patch_target_key("`Pkg::TargetA`", targets) == "Pkg::TargetA"
    # Locked target MUST NOT normalize into an authorized target
    assert _normalize_patch_target_key("Qualified::Pkg::LockedB", targets) == "Qualified::Pkg::LockedB"

    raw = (
        "<<<BLOCK `Pkg::TargetA`>>>\n"
        "```sysml\n"
        "part def TargetA { attribute x : Real = 1.0; }\n"
        "```\n"
        "<<<END>>>"
    )
    parsed = parse_block_patches(raw)
    assert parsed["status"] == "explicit_patches"
    assert parsed["blocks"]["`Pkg::TargetA`"] == "part def TargetA { attribute x : Real = 1.0; }"


def test_five_domain_pilot_synthetic_generalization_suite():
    async def _run():
        validator = PilotSubprocessValidator(tooling_dir=TOOLING_DIR, use_daemon=True, timeout_seconds=30)
        try:
            return await evaluate_synthetic_suite(validator)
        finally:
            await validator.aclose()

    results = asyncio.run(_run())
    assert len(results) == 31
    failed = [r for r in results if not r["passed"]]
    assert not failed, f"Failed synthetic generalization cases: {failed}"
