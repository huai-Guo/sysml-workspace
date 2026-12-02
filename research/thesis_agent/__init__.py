"""Offline diagnostic evidence and <=4-call ThesisAgent runtime package."""

from research.thesis_agent.agent import run_thesis_agent_sample
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.pool0_retriever import select_pool0_cards
from research.thesis_agent.scope_guard import (
    count_extended_statements,
    evaluate_candidate_acceptance,
    try_deterministic_pre_repair,
)
from research.thesis_agent.static_auditor import audit_valid_model

__all__ = [
    "ThesisAgentConfig",
    "audit_valid_model",
    "count_extended_statements",
    "evaluate_candidate_acceptance",
    "run_thesis_agent_sample",
    "select_pool0_cards",
    "try_deterministic_pre_repair",
]
