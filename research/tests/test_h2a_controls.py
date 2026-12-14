"""Synthetic first-intervention pairs. No corpus or external transport."""
import pytest

from research.analysis.run_stage_c_controls import h2a_conditions, verify_h2a_pairs


def cohort():
    starts = {"s": {"source_sha256": "initial", "model": "m", "requests_used": 2}}
    arms = {}
    for name, cfg in h2a_conditions().items():
        route = dict(plan_status="scoped_patch_ready", scope_enforced=True,
                     assigned_patch_protocol=cfg.patch_protocol, llm_import_slots=[],
                     context_sha256="located" if cfg.show_target_snippets else "basic",
                     selected_cards=["card"], prompt_diagnostics=["error"],
                     authorization_plan={"target": "P::A"})
        audit = dict(config=cfg.to_dict(), initial_state_sha256="initial", llm_budget_cap=4,
                     llm_http_attempts_total=3,
                     round_audits=[dict(http_attempts=2), dict(http_attempts=1, route=route)])
        arms[name] = {"s": dict(model="m", sample_id="s", agent_audit=audit)}
    return starts, arms


def test_compare_first_intervention_allow_later_divergence():
    starts, arms = cohort()
    audit = arms["block_patch"]["s"]["agent_audit"]
    audit["round_audits"].append(dict(http_attempts=1, route={"context_sha256": "new"}))
    audit["llm_http_attempts_total"] += 1
    verify_h2a_pairs(starts, arms)


@pytest.mark.parametrize("field,changed", [
    ("assigned_patch_protocol", "whole_file"), ("llm_import_slots", ["P"]),
    ("context_sha256", "different"), ("selected_cards", []), ("scope_enforced", False),
    ("prompt_diagnostics", ["other"]), ("authorization_plan", {"target": "P::B"}),
])
def test_reject_input_drift(field, changed):
    starts, arms = cohort()
    arms["block_patch"]["s"]["agent_audit"]["round_audits"][1]["route"][field] = changed
    with pytest.raises(ValueError):
        verify_h2a_pairs(starts, arms)


@pytest.mark.parametrize("field,changed", [
    ("initial_state_sha256", "different"), ("llm_budget_cap", 5), ("llm_http_attempts_total", 4),
])
def test_reject_budget_or_source_drift(field, changed):
    starts, arms = cohort()
    arms["whole_file"]["s"]["agent_audit"][field] = changed
    with pytest.raises(ValueError):
        verify_h2a_pairs(starts, arms)


def test_incomplete_pair_or_no_location_contrast():
    starts, arms = cohort()
    basic = arms["whole_file_basic"]["s"]["agent_audit"]
    basic["round_audits"][1]["route"]["context_sha256"] = "located"
    with pytest.raises(ValueError, match="location"):
        verify_h2a_pairs(starts, arms)
    del arms["whole_file_basic"]
    with pytest.raises(ValueError, match="arm"):
        verify_h2a_pairs(starts, arms)
