"""
Offline-verifiable SysMEval (SysM-P / SysM-R / SysMEval-F1) integration.

Reference:
    Jin et al., "A System Model Generation Benchmark from Natural Language
    Requirements", arXiv:2508.03215 (SysMBench / SysMEval).

Design invariants:
    - Uses verbatim upstream templates (`sysm-eval-p.txt`, `sysm-eval-r.txt`).
    - Enforces keyword-only `(reference_model, generated_model)` binding to avoid
      the upstream positional-argument swap bug (`get_sysm_eval.py:96,98`).
    - Discloses both all-valid-sample aggregation (including `P=R=0` as `F1=0`)
      and the CMU script's `P+R > 0` subset mean (`summarize_gpt41_scores.py:160`).
    - Blind-split guard prevents accidental runs on sealed validation/test splits.
    - Never feeds evaluator scores back into any generation/repair Agent.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import statistics
from collections import defaultdict
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from research.eval.llm_client import AsyncEvalLLMClient, load_api_config
from research.eval.run_baselines import guard_blind_split

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
CMU_PROMPT_DIR = (
    REPO_ROOT
    / "research"
    / "data"
    / "raw"
    / "src01_02_cmu_gcr_sysmbench"
    / "evaluation_scripts"
    / "Evaluation_Prompts"
)
UPSTREAM_PROMPT_DIR = (
    REPO_ROOT
    / "research"
    / "data"
    / "raw"
    / "src01_02_cmu_gcr_sysmbench"
    / "sysmbench_original_upstream"
    / "src"
    / "metrics"
)

SCORE_RE = re.compile(r"Score:\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)", re.IGNORECASE)


def load_sysmeval_templates(prompt_dir: Path | None = None) -> tuple[str, str]:
    """Load verbatim `sysm-eval-p.txt` and `sysm-eval-r.txt` templates."""
    base = prompt_dir or TEMPLATE_DIR
    p_path = base / "sysm-eval-p.txt"
    r_path = base / "sysm-eval-r.txt"
    if not p_path.is_file() or not r_path.is_file():
        raise FileNotFoundError(f"Missing SysMEval templates under {base}")
    return p_path.read_text(encoding="utf-8"), r_path.read_text(encoding="utf-8")


def verify_template_parity(template_dir: Path | None = None) -> dict[str, Any]:
    """Verify byte-for-byte parity between vendored templates and upstream mirrors."""
    base = template_dir or TEMPLATE_DIR
    report: dict[str, Any] = {"template_dir": str(base), "files": {}}
    for fname in ("sysm-eval-p.txt", "sysm-eval-r.txt"):
        vendored_path = base / fname
        vendored_bytes = vendored_path.read_bytes()
        vendored_sha = hashlib.sha256(vendored_bytes).hexdigest()
        mirrors: dict[str, Any] = {}
        for label, mdir in (("cmu_mirror", CMU_PROMPT_DIR), ("upstream_mirror", UPSTREAM_PROMPT_DIR)):
            mpath = mdir / fname
            if mpath.is_file():
                mbytes = mpath.read_bytes()
                mirrors[label] = {
                    "present": True,
                    "byte_equal": mbytes == vendored_bytes,
                    "sha256": hashlib.sha256(mbytes).hexdigest(),
                }
            else:
                mirrors[label] = {"present": False, "byte_equal": None, "sha256": None}
        report["files"][fname] = {
            "sha256": vendored_sha,
            "byte_length": len(vendored_bytes),
            "mirrors": mirrors,
        }
    return report


def render_sysmeval_prompt(
    template: str,
    *,
    reference_model: str,
    generated_model: str,
) -> str:
    """Render an official SysMEval prompt using strict keyword-only arguments."""
    return template.format(
        reference_model=reference_model,
        generated_model=generated_model,
    )


def build_sysmeval_prompts(
    *,
    reference_model: str,
    generated_model: str,
    prompt_dir: Path | None = None,
) -> dict[str, str]:
    """Build both `precision` and `recall` official SysMEval prompts."""
    p_tpl, r_tpl = load_sysmeval_templates(prompt_dir)
    return {
        "precision": render_sysmeval_prompt(
            p_tpl,
            reference_model=reference_model,
            generated_model=generated_model,
        ),
        "recall": render_sysmeval_prompt(
            r_tpl,
            reference_model=reference_model,
            generated_model=generated_model,
        ),
    }


@dataclass(frozen=True, slots=True)
class ParsedSysMEvalScore:
    numerator: float | None
    denominator: float | None
    score: float | None
    parse_status: str


def parse_sysmeval_score(text: str | None) -> ParsedSysMEvalScore:
    """Extract the final `Score: <num>/<denom>` ratio from judge text."""
    if not isinstance(text, str) or not text.strip():
        return ParsedSysMEvalScore(None, None, None, "missing_score")

    matches = list(SCORE_RE.finditer(text))
    if not matches:
        return ParsedSysMEvalScore(None, None, None, "missing_score")

    last = matches[-1]
    num = float(last.group(1))
    denom = float(last.group(2))
    if denom == 0.0:
        return ParsedSysMEvalScore(num, denom, None, "zero_denominator")
    if num > denom:
        return ParsedSysMEvalScore(num, denom, None, "numerator_exceeds_denominator")
    return ParsedSysMEvalScore(num, denom, num / denom, "ok")


def compute_sample_f1(precision: float | None, recall: float | None) -> float | None:
    """Compute per-sample F1, returning `0.0` when both precision and recall are zero."""
    if precision is None or recall is None:
        return None
    denom = precision + recall
    if denom == 0.0:
        return 0.0
    return (2.0 * precision * recall) / denom


def _extract_score_pair(rec: dict[str, Any]) -> tuple[float | None, float | None]:
    if "precision_score" in rec or "recall_score" in rec:
        p = rec.get("precision_score")
        r = rec.get("recall_score")
        return (float(p) if p is not None else None, float(r) if r is not None else None)
    p_obj = rec.get("precision")
    r_obj = rec.get("recall")
    p = p_obj.get("score") if isinstance(p_obj, dict) else None
    r = r_obj.get("score") if isinstance(r_obj, dict) else None
    return (float(p) if p is not None else None, float(r) if r is not None else None)


def aggregate_sysmeval_results(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """
    Aggregate SysMEval P/R/F1 across samples with unrounded means and explicit denominators.

    Explicitly separates:
      - `mean_f1_all_valid`: per-sample F1 mean over ALL valid scored records (counting `P=R=0` as `0.0`);
      - `macro_harmonic_f1`: `2 * mean_P * mean_R / (mean_P + mean_R)` (`parse_sysm_eval.py:71`);
      - `cmu_nonzero_f1_mean`: per-sample F1 mean skipping `P=R=0` (`summarize_gpt41_scores.py:160`);
      - `mean_*_all_submitted`: treating `parse_failed` records as `0.0` over `total_submitted`.
    """
    rec_list = list(records)
    total_submitted = len(rec_list)

    valid_p: list[float] = []
    valid_r: list[float] = []
    valid_f1: list[float] = []
    cmu_nonzero_f1: list[float] = []
    submitted_p: list[float] = []
    submitted_r: list[float] = []
    submitted_f1: list[float] = []
    double_zero_n = 0

    for rec in rec_list:
        p, r = _extract_score_pair(rec)
        f1 = compute_sample_f1(p, r)
        if p is not None and r is not None and f1 is not None:
            valid_p.append(p)
            valid_r.append(r)
            valid_f1.append(f1)
            if p == 0.0 and r == 0.0:
                double_zero_n += 1
            else:
                cmu_nonzero_f1.append(f1)
            submitted_p.append(p)
            submitted_r.append(r)
            submitted_f1.append(f1)
        else:
            submitted_p.append(0.0)
            submitted_r.append(0.0)
            submitted_f1.append(0.0)

    valid_scored_n = len(valid_f1)
    parse_failed_n = total_submitted - valid_scored_n
    cmu_nonzero_n = len(cmu_nonzero_f1)

    mean_p = statistics.fmean(valid_p) if valid_p else None
    mean_r = statistics.fmean(valid_r) if valid_r else None
    mean_f1_all_valid = statistics.fmean(valid_f1) if valid_f1 else None
    macro_harmonic_f1 = compute_sample_f1(mean_p, mean_r)
    cmu_nonzero_f1_mean = statistics.fmean(cmu_nonzero_f1) if cmu_nonzero_f1 else None

    return {
        "total_submitted": total_submitted,
        "valid_scored_n": valid_scored_n,
        "parse_failed_n": parse_failed_n,
        "double_zero_n": double_zero_n,
        "cmu_nonzero_n": cmu_nonzero_n,
        "mean_precision": mean_p,
        "mean_recall": mean_r,
        "mean_f1_all_valid": mean_f1_all_valid,
        "macro_harmonic_f1": macro_harmonic_f1,
        "cmu_nonzero_f1_mean": cmu_nonzero_f1_mean,
        "mean_precision_all_submitted": statistics.fmean(submitted_p) if total_submitted else None,
        "mean_recall_all_submitted": statistics.fmean(submitted_r) if total_submitted else None,
        "mean_f1_all_submitted": statistics.fmean(submitted_f1) if total_submitted else None,
    }


def aggregate_sysmeval_by_group(
    records: Iterable[dict[str, Any]],
    group_key: str,
) -> dict[str, dict[str, Any]]:
    """Aggregate SysMEval results grouped by a metadata field (e.g. `domain`, `difficulty`)."""
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rec in records:
        key_val = rec.get(group_key)
        bucket = str(key_val) if key_val is not None and str(key_val).strip() else "unknown"
        buckets[bucket].append(rec)
    return {k: aggregate_sysmeval_results(buckets[k]) for k in sorted(buckets)}


async def evaluate_sysmeval_pair(
    *,
    sample_id: str,
    reference_model: str,
    generated_model: str,
    judge_fn: Callable[[str, str], Awaitable[str | tuple[str, dict[str, Any]]]],
    prompt_dir: Path | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Evaluate one `(reference_model, generated_model)` pair using an async judge callable.

    `judge_fn(metric_kind, prompt)` receives `"precision"` or `"recall"` and the rendered
    official prompt string, and returns either raw judge text or `(text, meta_dict)`.
    """
    prompts = build_sysmeval_prompts(
        reference_model=reference_model,
        generated_model=generated_model,
        prompt_dir=prompt_dir,
    )
    p_resp, r_resp = await asyncio.gather(
        judge_fn("precision", prompts["precision"]),
        judge_fn("recall", prompts["recall"]),
    )
    p_raw, p_meta = p_resp if isinstance(p_resp, tuple) else (p_resp, {})
    r_raw, r_meta = r_resp if isinstance(r_resp, tuple) else (r_resp, {})
    p_parsed = parse_sysmeval_score(p_raw)
    r_parsed = parse_sysmeval_score(r_raw)
    sample_f1 = compute_sample_f1(p_parsed.score, r_parsed.score)

    out: dict[str, Any] = {
        "sample_id": sample_id,
        "precision": {
            "numerator": p_parsed.numerator,
            "denominator": p_parsed.denominator,
            "score": p_parsed.score,
            "parse_status": p_parsed.parse_status,
            "raw_response": p_raw,
            **({"llm": p_meta} if p_meta else {}),
        },
        "recall": {
            "numerator": r_parsed.numerator,
            "denominator": r_parsed.denominator,
            "score": r_parsed.score,
            "parse_status": r_parsed.parse_status,
            "raw_response": r_raw,
            **({"llm": r_meta} if r_meta else {}),
        },
        "precision_score": p_parsed.score,
        "recall_score": r_parsed.score,
        "f1_score": sample_f1,
    }
    if metadata:
        for k, v in metadata.items():
            if k not in out:
                out[k] = v
    return out


def make_llm_judge_fn(
    client: AsyncEvalLLMClient,
    *,
    judge_model: str,
    temperature: float = 0.0,
    max_tokens: int = 8192,
    include_meta: bool = False,
) -> Callable[[str, str], Awaitable[str | tuple[str, dict[str, Any]]]]:
    """Wrap `AsyncEvalLLMClient` into the `judge_fn` interface for `evaluate_sysmeval_pair`."""

    async def _judge(_metric_kind: str, prompt: str) -> str | tuple[str, dict[str, Any]]:
        res = await client.chat(
            model=judge_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        if res.error:
            raise RuntimeError(f"SysMEval judge API error ({judge_model}): {res.error}")
        text = res.content or ""
        if not include_meta:
            return text
        meta = {
            "requested_model": res.requested_model,
            "response_model": res.response_model,
            "finish_reason": res.finish_reason,
            "truncated": res.truncated,
            "has_reasoning": res.has_reasoning,
            "prompt_tokens": res.prompt_tokens,
            "reasoning_tokens": res.reasoning_tokens,
            "output_tokens": res.output_tokens,
            "latency_ms": res.latency_ms,
        }
        return text, meta

    return _judge


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Offline-safe SysMEval runner & template verifier.")
    parser.add_argument(
        "--verify-templates",
        action="store_true",
        help="Check byte parity and SHA256 of vendored SysMEval templates against upstream mirrors.",
    )
    parser.add_argument("--input-jsonl", type=Path, default=None, help="Input pairs JSONL file.")
    parser.add_argument("--output-json", type=Path, default=None, help="Output summary/records JSON path.")
    parser.add_argument("--judge-model", type=str, default="hy4-flash")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=32768)
    parser.add_argument("--timeout", type=float, default=300.0)
    parser.add_argument(
        "--stream",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Use SSE streaming for LLM judge calls to prevent idle disconnects.",
    )
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument("--tpm-limit", type=int, default=500000)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Validate input and render prompts without calling external LLM APIs.",
    )
    parser.add_argument(
        "--allow-api-calls",
        action="store_true",
        default=False,
        help="Explicit opt-in required to send live external LLM API requests.",
    )
    parser.add_argument("--allow-blind-split", action="store_true", default=False)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.verify_templates or args.input_jsonl is None:
        parity = verify_template_parity()
        print(json.dumps(parity, indent=2, ensure_ascii=False))
        if args.input_jsonl is None:
            return 0

    guard_blind_split(args.input_jsonl, allow_blind=args.allow_blind_split)
    if "split1_dev_val" in str(args.input_jsonl).lower() and not args.allow_blind_split:
        raise RuntimeError(
            f"Refusing to run evaluation on sealed validation split ({args.input_jsonl}) without explicit --allow-blind-split."
        )

    rows = [
        json.loads(line)
        for line in args.input_jsonl.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    if args.dry_run or not args.allow_api_calls:
        preview = []
        for row in rows[:3]:
            prompts = build_sysmeval_prompts(
                reference_model=str(row["reference_model"]),
                generated_model=str(row["generated_model"]),
            )
            preview.append(
                {
                    "sample_id": row.get("sample_id"),
                    "precision_prompt_chars": len(prompts["precision"]),
                    "recall_prompt_chars": len(prompts["recall"]),
                }
            )
        payload = {
            "mode": "dry_run_no_external_api_calls",
            "total_rows": len(rows),
            "preview": preview,
        }
        if args.output_json:
            args.output_json.parent.mkdir(parents=True, exist_ok=True)
            args.output_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    async def _run_live() -> list[dict[str, Any]]:
        base_url, api_key = load_api_config()
        client = AsyncEvalLLMClient(
            base_url=base_url,
            api_key=api_key,
            timeout_seconds=args.timeout,
            tpm_limit=args.tpm_limit,
            stream=args.stream,
        )
        sem = asyncio.Semaphore(max(1, args.concurrency))
        def _row_cache_key(r: dict[str, Any], fallback_sid: str) -> tuple[str, str, str]:
            return (
                str(r.get("model") or ""),
                str(r.get("method") or r.get("baseline") or ""),
                str(r.get("sample_id") or fallback_sid),
            )

        cached: dict[tuple[str, str, str], dict[str, Any]] = {}
        if args.output_json and args.output_json.is_file():
            try:
                prev = json.loads(args.output_json.read_text(encoding="utf-8"))
                for r in prev.get("records") or []:
                    if isinstance(r, dict) and r.get("sample_id") and r.get("precision_score") is not None and r.get("recall_score") is not None:
                        cached[_row_cache_key(r, str(r["sample_id"]))] = r
            except (OSError, json.JSONDecodeError, TypeError):
                cached = {}

        try:
            judge_fn = make_llm_judge_fn(
                client,
                judge_model=args.judge_model,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
                include_meta=True,
            )

            async def _eval_row(idx: int, row: dict[str, Any]) -> dict[str, Any]:
                sid = str(row.get("sample_id") or f"row_{idx}")
                ckey = _row_cache_key(row, sid)
                if ckey in cached:
                    return cached[ckey]
                async with sem:
                    return await evaluate_sysmeval_pair(
                        sample_id=sid,
                        reference_model=str(row["reference_model"]),
                        generated_model=str(row["generated_model"]),
                        judge_fn=judge_fn,
                        metadata={
                            k: row[k]
                            for k in ("model", "method", "baseline", "domain", "grammar", "difficulty")
                            if k in row
                        },
                    )

            return list(await asyncio.gather(*(_eval_row(idx, row) for idx, row in enumerate(rows))))
        finally:
            await client.aclose()

    records = asyncio.run(_run_live())
    summary = {
        "judge_model": args.judge_model,
        "temperature": args.temperature,
        "overall": aggregate_sysmeval_results(records),
        "records": records,
    }
    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary["overall"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
