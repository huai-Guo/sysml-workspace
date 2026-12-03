"""
Offline unit tests for `research.eval.sysm_eval` (0 external LLM API calls).
"""
from __future__ import annotations

import asyncio
import json
import re
import string
import sys
from pathlib import Path

import httpx
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))
sys.path.insert(0, str(REPO_ROOT))

from research.eval.llm_client import AsyncEvalLLMClient
from research.eval.sysm_eval import (
    CMU_PROMPT_DIR,
    TEMPLATE_DIR,
    UPSTREAM_PROMPT_DIR,
    aggregate_sysmeval_by_group,
    aggregate_sysmeval_results,
    build_sysmeval_prompts,
    compute_sample_f1,
    evaluate_sysmeval_pair,
    load_sysmeval_templates,
    make_llm_judge_fn,
    parse_sysmeval_score,
    render_sysmeval_prompt,
    verify_template_parity,
)
from research.eval.sysm_eval import (
    main as sysmeval_main,
)
from research.eval.sysm_eval import (
    parse_args as parse_sysmeval_args,
)


def test_vendored_templates_byte_parity_and_placeholders() -> None:
    p_tpl, r_tpl = load_sysmeval_templates(TEMPLATE_DIR)
    formatter = string.Formatter()
    p_fields = {fname for _, fname, _, _ in formatter.parse(p_tpl) if fname is not None}
    r_fields = {fname for _, fname, _, _ in formatter.parse(r_tpl) if fname is not None}
    assert p_fields == {"reference_model", "generated_model"}
    assert r_fields == {"reference_model", "generated_model"}
    assert "requirement" not in p_tpl.lower()
    assert "requirement" not in r_tpl.lower()

    parity = verify_template_parity(TEMPLATE_DIR)
    for fname in ("sysm-eval-p.txt", "sysm-eval-r.txt"):
        info = parity["files"][fname]
        assert info["byte_length"] > 100
        for mirror_name in ("cmu_mirror", "upstream_mirror"):
            mirror = info["mirrors"][mirror_name]
            if mirror["present"]:
                assert mirror["byte_equal"] is True
                assert mirror["sha256"] == info["sha256"]


def test_keyword_only_binding_and_brace_safety() -> None:
    p_tpl, _ = load_sysmeval_templates(TEMPLATE_DIR)
    with pytest.raises(TypeError):
        render_sysmeval_prompt(p_tpl, "ref", "gen")  # type: ignore[misc]

    ref_src = "package RefPkg { part def Engine; part def Wheel; }"
    gen_src = "package GenPkg { part def Engine; }"
    prompts = build_sysmeval_prompts(reference_model=ref_src, generated_model=gen_src)

    for key in ("precision", "recall"):
        text = prompts[key]
        ref_section, gen_section = text.split("Generated Model:", 1)
        assert "package RefPkg" in ref_section
        assert "package GenPkg" not in ref_section
        assert "package GenPkg" in gen_section
        assert "package RefPkg" not in gen_section


def _extract_claim_names(block: str) -> set[str]:
    return set(re.findall(r"part def\s+([A-Za-z_][A-Za-z0-9_]*)\s*;", block))


async def _offline_claim_stub_judge(metric_kind: str, prompt: str) -> str:
    """Deterministic offline stub judge that strictly honors prompt section order."""
    _, after_ref = prompt.split("Reference Model:\n", 1)
    ref_block, after_gen = after_ref.split("\n\nGenerated Model:\n", 1)
    gen_block, _ = after_gen.rsplit("\n\nOutput:", 1)
    ref_claims = _extract_claim_names(ref_block)
    gen_claims = _extract_claim_names(gen_block)
    overlap = len(ref_claims & gen_claims)
    if metric_kind == "precision":
        return f"Atomic claims checked.\nScore: {overlap}/{len(gen_claims)}"
    if metric_kind == "recall":
        return f"Reference claims checked.\nScore: {overlap}/{len(ref_claims)}"
    raise AssertionError(f"Unexpected metric_kind: {metric_kind}")


def test_asymmetric_precision_recall_direction() -> None:
    ref_2 = "package R { part def Engine; part def Brake; }"
    gen_4 = "package G { part def Engine; part def Brake; part def Tire; part def Lamp; }"
    superset_res = asyncio.run(
        evaluate_sysmeval_pair(
            sample_id="superset_case",
            reference_model=ref_2,
            generated_model=gen_4,
            judge_fn=_offline_claim_stub_judge,
        )
    )
    assert superset_res["precision_score"] == pytest.approx(0.5)
    assert superset_res["recall_score"] == pytest.approx(1.0)
    assert superset_res["f1_score"] == pytest.approx(2.0 / 3.0)

    ref_4 = "package R { part def Engine; part def Brake; part def Tire; part def Lamp; }"
    gen_2 = "package G { part def Engine; part def Brake; }"
    subset_res = asyncio.run(
        evaluate_sysmeval_pair(
            sample_id="subset_case",
            reference_model=ref_4,
            generated_model=gen_2,
            judge_fn=_offline_claim_stub_judge,
        )
    )
    assert subset_res["precision_score"] == pytest.approx(1.0)
    assert subset_res["recall_score"] == pytest.approx(0.5)
    assert subset_res["f1_score"] == pytest.approx(2.0 / 3.0)

    gen_disjoint = "package G { part def Sunroof; part def Spoiler; }"
    zero_res = asyncio.run(
        evaluate_sysmeval_pair(
            sample_id="disjoint_case",
            reference_model=ref_2,
            generated_model=gen_disjoint,
            judge_fn=_offline_claim_stub_judge,
        )
    )
    assert zero_res["precision_score"] == 0.0
    assert zero_res["recall_score"] == 0.0
    assert zero_res["f1_score"] == 0.0


def test_parse_sysmeval_score_edge_cases() -> None:
    s1 = parse_sysmeval_score("Reasoning...\nScore: 7/10\n")
    assert s1.parse_status == "ok"
    assert s1.score == pytest.approx(0.7)

    s2 = parse_sysmeval_score("draft score: 1/4\nfinal Score: 3.5 / 5")
    assert s2.parse_status == "ok"
    assert s2.numerator == 3.5
    assert s2.denominator == 5.0
    assert s2.score == pytest.approx(0.7)

    s_zero = parse_sysmeval_score("Score: 0/4")
    assert s_zero.parse_status == "ok"
    assert s_zero.score == 0.0

    s_zdenom = parse_sysmeval_score("Score: 0/0")
    assert s_zdenom.parse_status == "zero_denominator"
    assert s_zdenom.score is None

    s_bad_num = parse_sysmeval_score("Score: 6/5")
    assert s_bad_num.parse_status == "numerator_exceeds_denominator"
    assert s_bad_num.score is None

    s_missing = parse_sysmeval_score("No explicit ratio provided.")
    assert s_missing.parse_status == "missing_score"
    assert s_missing.score is None

    assert compute_sample_f1(0.0, 0.0) == 0.0
    assert compute_sample_f1(None, 0.5) is None


def test_aggregation_discloses_double_zero_and_cmu_divergence() -> None:
    records = [
        {"sample_id": "s1", "precision_score": 1.0, "recall_score": 1.0, "domain": "veh", "difficulty": "easy"},
        {"sample_id": "s2", "precision_score": 0.5, "recall_score": 0.5, "domain": "veh", "difficulty": "hard"},
        {"sample_id": "s3", "precision_score": 0.0, "recall_score": 0.0, "domain": "aer", "difficulty": "hard"},
        {"sample_id": "s4", "precision_score": None, "recall_score": 0.5, "domain": "aer", "difficulty": "easy"},
    ]
    agg = aggregate_sysmeval_results(records)
    assert agg["total_submitted"] == 4
    assert agg["valid_scored_n"] == 3
    assert agg["parse_failed_n"] == 1
    assert agg["double_zero_n"] == 1
    assert agg["cmu_nonzero_n"] == 2

    assert agg["mean_precision"] == pytest.approx(0.5)
    assert agg["mean_recall"] == pytest.approx(0.5)
    assert agg["mean_f1_all_valid"] == pytest.approx(0.5)
    assert agg["macro_harmonic_f1"] == pytest.approx(0.5)
    assert agg["cmu_nonzero_f1_mean"] == pytest.approx(0.75)
    assert agg["mean_precision_all_submitted"] == pytest.approx(1.5 / 4.0)
    assert agg["mean_recall_all_submitted"] == pytest.approx(1.5 / 4.0)
    assert agg["mean_f1_all_submitted"] == pytest.approx(1.5 / 4.0)

    by_domain = aggregate_sysmeval_by_group(records, "domain")
    assert set(by_domain) == {"aer", "veh"}
    assert by_domain["veh"]["valid_scored_n"] == 2
    assert by_domain["veh"]["mean_f1_all_valid"] == pytest.approx(0.75)
    assert by_domain["aer"]["valid_scored_n"] == 1
    assert by_domain["aer"]["cmu_nonzero_f1_mean"] is None


def test_mock_transport_and_cli_dry_run_and_blind_guard(tmp_path: Path) -> None:
    seen_prompts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        prompt = body["messages"][0]["content"]
        seen_prompts.append(prompt)
        score = "2/2" if "evaluate the precision" in prompt else "1/2"
        return httpx.Response(
            200,
            json={
                "id": "mock-1",
                "model": "gpt-4.1-2025-04-14",
                "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": f"Score: {score}"}}],
                "usage": {"prompt_tokens": 50, "completion_tokens": 10, "total_tokens": 60},
            },
        )

    async def _run() -> dict:
        client = AsyncEvalLLMClient(
            base_url="https://mock.local/v1",
            api_key="dummy-key",
            transport=httpx.MockTransport(handler),
        )
        try:
            jfn = make_llm_judge_fn(client, judge_model="gpt-4.1-2025-04-14")
            return await evaluate_sysmeval_pair(
                sample_id="mock_case",
                reference_model="package R { part def A; part def B; }",
                generated_model="package G { part def A; part def B; }",
                judge_fn=jfn,
            )
        finally:
            await client.aclose()

    res = asyncio.run(_run())
    assert len(seen_prompts) == 2
    assert res["precision_score"] == pytest.approx(1.0)
    assert res["recall_score"] == pytest.approx(0.5)
    assert res["f1_score"] == pytest.approx(2.0 / 3.0)

    in_jsonl = tmp_path / "pairs.jsonl"
    in_jsonl.write_text(
        json.dumps({"sample_id": "x1", "reference_model": "package R {}", "generated_model": "package G {}"}) + "\n",
        encoding="utf-8",
    )
    out_json = tmp_path / "dry_out.json"
    rc = sysmeval_main(["--input-jsonl", str(in_jsonl), "--output-json", str(out_json), "--dry-run"])
    assert rc == 0
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert payload["mode"] == "dry_run_no_external_api_calls"
    assert payload["total_rows"] == 1

    sealed_path = REPO_ROOT / "research" / "data" / "processed" / "split2a_blind_sysmbench.jsonl"
    with pytest.raises(RuntimeError):
        sysmeval_main(["--input-jsonl", str(sealed_path), "--dry-run"])

    val_path = REPO_ROOT / "research" / "data" / "processed" / "split1_dev_val.jsonl"
    with pytest.raises(RuntimeError):
        sysmeval_main(["--input-jsonl", str(val_path), "--dry-run"])

    cli_args = parse_sysmeval_args(["--judge-model", "moonshot/kimi-k3.1-pro", "--temperature", "1.0", "--concurrency", "4"])
    assert cli_args.judge_model == "moonshot/kimi-k3.1-pro"
    assert cli_args.temperature == 1.0
    assert cli_args.concurrency == 4

    # Sanity check that constants point under REPO_ROOT
    assert CMU_PROMPT_DIR.is_relative_to(REPO_ROOT)
    assert UPSTREAM_PROMPT_DIR.is_relative_to(REPO_ROOT)
