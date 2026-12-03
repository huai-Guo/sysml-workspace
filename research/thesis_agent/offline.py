"""Inspect a generated model and optional next revision, without contacting an LLM."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis import rq1_isolation  # noqa: F401 -- offline and split isolation
from research.thesis_agent.diagnostics import (
    compare_counts,
    compile_record,
    import_probe,
)
from research.thesis_agent.requirements import check_requirement, order_probe

TOOLING = Path(__file__).resolve().parents[2] / "backend/tooling/sysml-validator"


async def compile_pinned(pilot, source):
    result = await pilot.validate(source)
    if result.validator_version != "0.63.1":
        raise RuntimeError(
            f"Expected Pilot 0.63.1, received {result.validator_version!r}"
        )
    return result


async def inspect_model(
    pilot,
    requirement: str,
    source: str,
    truncated: bool = False,
    comparison_source: str | None = None,
) -> dict:
    if (
        not isinstance(requirement, str)
        or not isinstance(source, str)
        or type(truncated) is not bool
    ):
        raise ValueError(
            "requirement/source must be strings and truncated must be boolean"
        )
    if comparison_source is not None and not isinstance(comparison_source, str):
        raise ValueError("comparison_source must be a string")
    if truncated or not source.strip():
        return {
            "stop_reason": "truncated" if truncated else "empty_source",
            "pilot_calls": 0,
        }
    first = await compile_pinned(pilot, source)
    before = compile_record(source, first)
    before["requirements"] = check_requirement(requirement, source, first)
    log = {"before": before, "pilot_calls": 1, "stop_reason": "no_applicable_probe"}
    if comparison_source is None:
        candidate, positions = import_probe(source, first)
        if positions:
            log["intervention"] = {
                "operation": "insert_private_visibility",
                "insert_at_python_offsets": positions,
                "insert": "private ",
            }
        elif edit := order_probe(source, first, before["requirements"]):
            candidate, log["intervention"] = edit
        else:
            return log
    else:
        candidate = comparison_source
        log["intervention"] = {"operation": "inspect_supplied_revision"}
    if not candidate.strip():
        return {**log, "stop_reason": "empty_candidate"}
    second = await compile_pinned(pilot, candidate)
    after = compile_record(candidate, second)
    after["requirements"] = check_requirement(requirement, candidate, second)
    delta = compare_counts(
        before["error_count"],
        after["error_count"],
        before["block_errors"],
        after["block_errors"],
    )
    delta["newly_reporting_block_text_changed"] = {
        name: before["block_sha256"][name] != after["block_sha256"][name]
        for name in delta["newly_reporting_blocks"]
    }
    return {
        **log,
        "pilot_calls": 2,
        "after": after,
        "candidate_source": candidate,
        "comparison": delta,
        "stop_reason": "comparison_recorded",
    }


async def _main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=(
            "Read one JSON object from stdin with requirement, source, optional truncated "
            "and comparison_source. Print a JSON evidence record to stdout."
        ),
    )
    parser.parse_args()
    inputs = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    pilot = PilotSubprocessValidator(TOOLING)
    try:
        report = await inspect_model(pilot, **inputs)
    finally:
        await pilot.aclose()
    print(json.dumps(report, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    asyncio.run(_main())
