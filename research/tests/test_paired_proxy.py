"""Protocol invariants for the small proxy panel and the isolated scope correction."""

import json
from collections import Counter
from copy import deepcopy

import pytest

from research.analysis.paired_proxy import (
    PLAN,
    PRESETS,
    READERS,
    RESULTS,
    STRATA,
    schedule,
)
from research.thesis_agent.config import ThesisAgentConfig, config_field_diff
from research.thesis_agent.prompts import (
    align_protection_note,
    build_path_c_scoped_messages,
)


def test_crossover_pairs_same_case_and_balances_both_factors():
    rows = json.loads(PLAN.read_text(encoding="utf-8"))["starts"]
    panel = list(schedule(rows))
    assert panel == list(schedule(rows[::-1]))
    for reader in range(2):
        assigned = [(row, reader ^ swap) for _, row, swap in panel]
        assert Counter((row["route"], arm) for row, arm in assigned) == {
            (route, arm): 2 for arm in range(2) for route in STRATA
        }
        assert len({(row["model"], arm) for row, arm in assigned}) == 8
    with pytest.raises(ValueError):
        list(schedule(rows[1:] + rows[1:2]))


def test_logged_cells_have_one_matched_response_and_one_processor_control():
    rows = json.loads(PLAN.read_text(encoding="utf-8"))["starts"]
    cells = json.loads((RESULTS / "CELLS.json").read_text(encoding="utf-8"))
    raw = json.loads((RESULTS / "RAW.json").read_text(encoding="utf-8"))
    assert len(cells) == 32 and len(raw) == 16
    for number, row, swap in schedule(rows):
        for i, reader in enumerate(READERS):
            group = [c for c in cells if c["item"] == number and c["reader"] == reader]
            assert {c["processor"] for c in group} == set(PRESETS)
            assert sum(c["matched"] for c in group) == 1
            (standalone,) = [r for r in raw if r["item"] == number and r["reader"] == reader]
            for c in group:
                assert c["response_sha256"] == standalone["sha256"]
                assert c["sample"] == row["sample"] == standalone["sample"]
                assert c["prompt"] == PRESETS[i ^ swap] == standalone["prompt"]
                assert c["prompt_sha256"] == row["prompt_sha256"][c["prompt"]]
                assert c["matched"] == (c["prompt"] == c["processor"])


def test_scope_note_does_not_expand_authorization_or_remove_child_lock():
    info = {
        "scope_enforced": True,
        "allowed_blocks": ["P::Outer::Item"],
        "locked_blocks": ["P::Outer::Item::Locked"],
        "authorization_plan": {"block_patch_compatible": False},
        "cross_decl_guidance": {
            "protected_blocks": [
                "P::Outer",
                "P::Outer::Item",
                "P::Outer::Item::Locked",
                "P::Out",
                "P::Other",
            ]
        },
    }
    original = deepcopy(info)
    assert align_protection_note(info)["protected_blocks"] == [
        "P::Outer::Item::Locked",
        "P::Out",
        "P::Other",
    ]
    assert align_protection_note(dict(info, scope_enforced=False)) == info["cross_decl_guidance"]
    args = {
        "route_info": info,
        "current_source": "package P;",
        "requirement_prompt": "Keep the locked member.",
    }
    before = build_path_c_scoped_messages(**args)[1]["content"]
    after = build_path_c_scoped_messages(**args, align_scope_guidance=True)[1]["content"]
    assert before != after
    assert before.replace("P::Outer, P::Outer::Item, ", "") == after
    assert "LOCKED blocks (do not alter): P::Outer::Item::Locked" in after
    assert info == original


def test_prompt_fix_is_opt_in_and_does_not_change_historical_presets():
    base, new, aligned = map(ThesisAgentConfig.from_ablation, (*PRESETS, "cross_decl_v1_aligned"))
    assert config_field_diff(base, new) == {"enable_cross_decl_repair": (False, True)}
    assert config_field_diff(new, aligned) == {"align_scope_guidance": (False, True)}
    assert "align_scope_guidance" not in new.to_dict()
    assert aligned.to_dict()["align_scope_guidance"]
