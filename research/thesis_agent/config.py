"""
Configuration and ablation controls for the <=4-request SysML v2 ThesisAgent (v2).

Frozen contract (`PHASE3_DESIGN_SPEC.md` C1-C5 & `THESIS_AGENT_V2_DESIGN.md`) defaults:
  - `max_llm_calls = 4` (strict cap on actual outbound LLM API requests, including retries)
  - `pinned_pilot_version = "0.63.1"`
  - `max_pool0_cards = 3` (Round 1 parity with `few_shot` baseline; Path B/C cap = 2)
Ablatable flags & independent mechanism controls:
  - `enable_dynamic_pool0` (D1 / M1)
  - `enable_truncation_recovery` (D2 / Path A)
  - `enable_deterministic_pre_repair` (M2 / P3)
  - `diagnostic_mode` ("staged_clustered" | "staged_unclustered" | "raw_flat", M3 / H1)
  - `patch_protocol` ("block_patch" | "whole_file", M4 / H2a)
  - `enable_scoped_repair_and_rollback` (M4+M5 combined ablation `no_scope_guard`)
  - `enable_semantic_polish` (D4 / M6 / H3)
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Any

C2_BASE_PRESET = "controlled_v2_unclustered"

LEGACY_NON_PAIRED_PRESETS: tuple[str, ...] = (
    "full",
    "no_dynamic_pool0",
    "no_trunc_recovery",
    "no_pre_repair",
    "no_scope_guard",
    "no_content_guard",
    "no_semantic_polish",
    "raw_flat_diag",
    "staged_unclustered_diag",
    "whole_file_patch",
)

C2_DERIVED_OVERRIDES: dict[str, dict[str, Any]] = {
    "c2_candidate": {},
    "c2_raw_flat": {"diagnostic_mode": "raw_flat"},
    "c2_clustered": {"diagnostic_mode": "staged_clustered"},
    "c2_d4_off": {"enable_semantic_polish": False},
    "c2_whole_file": {"patch_protocol": "whole_file"},
    "c2_whole_file_basic": {"patch_protocol": "whole_file", "show_target_snippets": False},
    "c2_no_pool0": {"enable_dynamic_pool0": False},
    "c2_no_pre_repair": {"enable_deterministic_pre_repair": False},
    "c2_no_content_guard": {"enable_content_guard": False},
}


def config_field_diff(base: ThesisAgentConfig, other: ThesisAgentConfig) -> dict[str, tuple[Any, Any]]:
    """Return {field: (base_value, other_value)} for every differing field."""
    d_base = asdict(base)
    d_other = asdict(other)
    return {k: (d_base[k], d_other[k]) for k in d_base if d_base[k] != d_other[k]}


@dataclass(frozen=True, slots=True)
class ThesisAgentConfig:
    max_llm_calls: int = 4
    enable_dynamic_pool0: bool = True
    enable_truncation_recovery: bool = True
    enable_deterministic_pre_repair: bool = True
    enable_scoped_repair_and_rollback: bool = True
    enable_content_guard: bool = True
    enable_semantic_polish: bool = True
    diagnostic_mode: str = "staged_clustered"
    patch_protocol: str = "block_patch"
    max_pool0_cards: int = 3
    max_path_a_cards: int = 2
    max_path_bc_cards: int = 2
    max_syntax_diagnostics_in_prompt: int = 12
    max_semantic_diagnostics_in_prompt: int = 15
    max_pre_repair_pilot_probes: int = 6
    max_scope_block_ratio: float = 0.70
    max_statement_drop_ratio: float = 0.25
    min_modeling_statements_for_drop_guard: int = 5
    extreme_statement_drop_ratio: float = 0.40
    min_modeling_statements_for_extreme_drop: int = 8
    critical_family_wipeout_drop_ratio: float = 0.15
    pinned_pilot_version: str = "0.63.1"
    # Legacy behavior stays available for replay of the December 10 snapshot.
    controlled_v2: bool = False
    # Hide only the repeated target snippets in the basic whole-file control.
    show_target_snippets: bool = True
    enable_binding_repair: bool = False
    enable_cross_decl_repair: bool = False
    enable_semantic_conflict_rollback: bool = False
    align_scope_guidance: bool = False

    def to_dict(self) -> dict[str, Any]:
        # Existing protocol manifests compare serialized settings exactly.
        data = asdict(self)
        for opt_flag in (
            "enable_binding_repair",
            "enable_cross_decl_repair",
            "enable_semantic_conflict_rollback",
            "align_scope_guidance",
        ):
            if not data[opt_flag]:
                del data[opt_flag]
        return data

    @classmethod
    def from_ablation(cls, preset: str) -> ThesisAgentConfig:
        """Return a named configuration for controlled Phase 3/4 ablation and mechanism studies."""
        key = preset.strip().lower()
        if key == "binding_repair_v1":
            return replace(cls.from_ablation(C2_BASE_PRESET), enable_binding_repair=True)
        if key == "cross_decl_v1":
            return replace(
                cls.from_ablation(C2_BASE_PRESET),
                enable_binding_repair=True,
                enable_cross_decl_repair=True,
            )
        if key == "cross_decl_v1_aligned":
            return replace(cls.from_ablation("cross_decl_v1"), align_scope_guidance=True)
        if key == "cross_decl_v1_semantic":
            return replace(
                cls.from_ablation(C2_BASE_PRESET),
                enable_binding_repair=True,
                enable_cross_decl_repair=True,
                enable_semantic_conflict_rollback=True,
            )
        if key == "controlled_v2":
            return cls(controlled_v2=True)
        if key == "controlled_v2_unclustered":
            return cls(controlled_v2=True, diagnostic_mode="staged_unclustered")
        if key in C2_DERIVED_OVERRIDES:
            base = cls(controlled_v2=True, diagnostic_mode="staged_unclustered")
            return replace(base, **C2_DERIVED_OVERRIDES[key])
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
        if key == "no_content_guard":
            return cls(enable_content_guard=False)
        if key == "no_semantic_polish":
            return cls(enable_semantic_polish=False)
        if key == "raw_flat_diag":
            return cls(diagnostic_mode="raw_flat")
        if key == "staged_unclustered_diag":
            return cls(diagnostic_mode="staged_unclustered")
        if key == "whole_file_patch":
            return cls(patch_protocol="whole_file")
        raise ValueError(f"Unknown ablation preset: {preset!r}")
