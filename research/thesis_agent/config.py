"""
Configuration and ablation controls for the 4-round SysML v2 ThesisAgent.

Frozen contract (`PHASE3_DESIGN_SPEC.md` C1-C5) defaults:
  - `max_llm_calls = 4` (strictly includes Round 1 generation)
  - `pinned_pilot_version = "0.63.1"`
  - `max_pool0_cards = 3` (parity with `few_shot` baseline card count)
Ablatable flags (`D1`-`D4`):
  - `enable_dynamic_pool0` (D1)
  - `enable_truncation_recovery` (D2)
  - `enable_scoped_repair_and_rollback` (C4/C5/D3)
  - `enable_semantic_polish` (D4)
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class ThesisAgentConfig:
    max_llm_calls: int = 4
    enable_dynamic_pool0: bool = True
    enable_truncation_recovery: bool = True
    enable_deterministic_pre_repair: bool = True
    enable_scoped_repair_and_rollback: bool = True
    enable_semantic_polish: bool = True
    max_pool0_cards: int = 3
    max_syntax_diagnostics_in_prompt: int = 12
    max_semantic_diagnostics_in_prompt: int = 15
    max_scope_block_ratio: float = 0.70
    max_statement_drop_ratio: float = 0.25
    min_modeling_statements_for_drop_guard: int = 5
    pinned_pilot_version: str = "0.63.1"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_ablation(cls, preset: str) -> ThesisAgentConfig:
        """Return a named configuration for controlled Phase 3/4 ablation studies."""
        key = preset.strip().lower()
        if key == "full":
            return cls()
        if key == "no_dynamic_pool0":
            return cls(enable_dynamic_pool0=False)
        if key == "no_trunc_recovery":
            return cls(enable_truncation_recovery=False)
        if key == "no_pre_repair":
            return cls(enable_deterministic_pre_repair=False)
        if key == "no_scope_guard":
            return cls(enable_scoped_repair_and_rollback=False)
        if key == "no_semantic_polish":
            return cls(enable_semantic_polish=False)
        raise ValueError(f"Unknown ablation preset: {preset!r}")
