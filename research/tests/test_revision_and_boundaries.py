import asyncio
from pathlib import Path
import pytest

from research.eval.run_baselines import _eval_single_turn, guard_blind_split
from research.eval.prompts import task_prompt
from research.thesis_agent.agent import run_thesis_agent_sample
from research.thesis_agent.patch_engine import verify_candidate_boundaries, scan_sysml_blocks


@pytest.mark.parametrize("arm", ["zero_shot", "few_shot", "cot", "agent"])
def test_same_revision_context(arm):
    class Captured(Exception):
        pass

    class Capture:
        async def chat(self, **kwargs):
            prompt = str(kwargs["messages"])
            assert "UniqueOriginal" in prompt and "UniqueTarget" not in prompt
            raise Captured

    sample = {"sample_id": "synthetic", "task_type": "revise",
              "input": {"base_sysml": "package UniqueOriginal;", "requirement_prompt": "Add B."},
              "reference": {"sysml_source": "package UniqueTarget;"}}
    kw = dict(sample=sample, ref_model={}, model="qwen4-max", client=Capture(), validator=None,
              val_lock=asyncio.Lock(), temperature=0.0, max_tokens=100, seed=42)
    with pytest.raises(Captured):
        asyncio.run(run_thesis_agent_sample(**kw) if arm == "agent" else _eval_single_turn(baseline=arm, **kw))


def test_missing_revision_input_and_sealed_validation():
    with pytest.raises(ValueError):
        task_prompt({"task_type": "revise", "input": {"requirement_prompt": "Add B."}})
    assert task_prompt({"input": {"requirement_prompt": "Make A.", "base_sysml": None}}) == "Make A."
    with pytest.raises(RuntimeError):
        guard_blind_split(Path("split1_dev_val.jsonl"), False)


def test_repeated_separator_is_not_a_boundary():
    src = "package P {\n  part def A {\n    part a;\n  }\n  part def B {\n    part b;\n  }\n  part def C;\n}"
    spans = [s for s in scan_sysml_blocks(src) if s.name in {"A", "B"}]
    a, b = spans
    plan = {"plan_status": "scoped_patch_ready",
            "protected_intervals": [(0, a.start_offset), (a.end_offset, b.start_offset), (b.end_offset, len(src))],
            "target_spans": {s.qualified_name: vars_for_span(s) for s in spans}}
    assert verify_candidate_boundaries(src, src, plan)[0]
    assert verify_candidate_boundaries(src, src.replace("part a;", "part x;"), plan)[0]
    assert not verify_candidate_boundaries(src, src.replace("def C;", "def Z;"), plan)[0]
    assert not verify_candidate_boundaries(src, src.replace("part def B", "part def E; part def B"), plan)[0]


def vars_for_span(s):
    return {k: getattr(s, k) for k in ("name", "kind", "qualified_name", "start_offset", "end_offset")}


def test_controlled_arms_enforce_output_and_share_boundary_checks():
    from research.thesis_agent.patch_engine import apply_block_patch_plan
    src = "package P {\n  part def A {\n    part a;\n  }\n  part def B {\n    part b;\n  }\n}"
    a, b = [s for s in scan_sysml_blocks(src) if s.name in {"A", "B"}]
    plan = dict(plan_status="scoped_patch_ready", scope_enforced=True, block_patch_compatible=True,
                authorized_import_slots={"P": 11},
                protected_intervals=[(0, a.start_offset), (a.end_offset, b.start_offset), (b.end_offset, len(src))],
                target_spans={s.qualified_name: vars_for_span(s) for s in [a, b]})
    whole = src.replace("part a;", "part z;")
    patch = "<<<BLOCK P::A>>>\npart def A {\n    part z;\n  }\n<<<END>>>"
    extra = "\n<<<IMPORTS P>>>\nprivate import ScalarValues::*;\n<<<END>>>"

    def attempt(protocol, text, controlled=True):
        return apply_block_patch_plan(original_source=src, raw_content=text, plan=plan,
                                      patch_protocol=protocol, truncated=False, controlled_v2=controlled)
    assert attempt("block_patch", whole)[1]["reason"] == "wrong_output_protocol"
    assert attempt("whole_file", patch)[1]["reason"] == "wrong_output_protocol"
    assert attempt("block_patch", patch + extra)[1]["reason"] == "unauthorized_import_patch"
    assert plan["authorized_import_slots"] == {"P": 11}
    assert attempt("block_patch", whole, False)[1]["ok"]
    for protocol, raw in [("block_patch", patch), ("whole_file", whole)]:
        source, meta = attempt(protocol, raw)
        assert meta["ok"] and source == whole


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_same_leaf_name_and_nested_blocks(newline):
    src = ("package P {\n  part def A {\n    part def Device {\n      part x;\n    }\n  }\n"
           "  part def B {\n    part def Device {\n      part y;\n    }\n  }\n}").replace("\n", newline)
    a, b = [s for s in scan_sysml_blocks(src) if s.name == "Device"]
    assert a.qualified_name != b.qualified_name
    plan = dict(plan_status="scoped_patch_ready",
                protected_intervals=[(0, a.start_offset), (a.end_offset, b.start_offset), (b.end_offset, len(src))],
                target_spans={s.qualified_name: vars_for_span(s) for s in [a, b]})
    assert verify_candidate_boundaries(src, src, plan)[0]
    assert verify_candidate_boundaries(src, src.replace("part y;", "part z;"), plan)[0]
    assert not verify_candidate_boundaries(src, src.replace("def B", "def C"), plan)[0]
    if newline == "\r\n":
        assert not verify_candidate_boundaries(src, src.replace("\r\n", "\n"), plan)[0]
