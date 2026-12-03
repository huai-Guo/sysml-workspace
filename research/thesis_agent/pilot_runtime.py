"""Neutral pinned OMG SysML v2 Pilot 0.63.1 runtime helpers (no offline audit hook)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

TOOLING = Path(__file__).resolve().parents[2] / "backend/tooling/sysml-validator"


async def compile_pinned(pilot: Any, source: str) -> Any:
    """Validate `source` using the pinned OMG SysML v2 Pilot 0.63.1 runtime."""
    result = await pilot.validate(source)
    if result.validator_version != "0.63.1":
        raise RuntimeError(
            f"Expected Pilot 0.63.1, received {result.validator_version!r}"
        )
    return result
