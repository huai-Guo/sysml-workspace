"""Unified Phase 2+ evaluation scaffold for SysML v2 modeling agents."""
from __future__ import annotations

from .llm_client import AsyncEvalLLMClient, EVAL_MODELS, LLMCallResult
from .prompts import (
    BASE_SYSTEM_PROMPT,
    REPAIR_SYSTEM_PROMPT,
    build_cot_messages,
    build_few_shot_messages,
    build_repair_messages,
    build_zero_shot_messages,
    extract_sysml_source,
)
from .topo_metrics import compute_repair_stability_metrics, compute_topology_metrics

__all__ = [
    "AsyncEvalLLMClient",
    "BASE_SYSTEM_PROMPT",
    "EVAL_MODELS",
    "LLMCallResult",
    "REPAIR_SYSTEM_PROMPT",
    "build_cot_messages",
    "build_few_shot_messages",
    "build_repair_messages",
    "build_zero_shot_messages",
    "compute_repair_stability_metrics",
    "compute_topology_metrics",
    "extract_sysml_source",
]
