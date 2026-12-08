"""
Offline unit tests for the Gemini Web (Neon) SysMEval blinded pipeline
(`pack` / `run-cdp` / `run-clipboard` / `score`).
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))
sys.path.insert(0, str(REPO_ROOT))

from research.eval.gemini_web_sysmeval import (
    DEFAULT_SELECTORS,
    DEFAULT_SELECTORS_PATH,
    compute_retest_metrics,
    pack_blind_tasks,
    run_cdp_queue,
    run_clipboard_queue,
    score_blind_run,
)
from research.eval.gemini_web_sysmeval import (
    main as neon_main,
)


def _write_fake_split_and_results(tmp_path: Path) -> tuple[Path, list[Path]]:
    split_path = tmp_path / "split1_dev_diag.jsonl"
    samples = [
        {
            "sample_id": f"dev_mock_{i:03d}",
            "metadata": {"difficulty": "easy" if i % 2 == 0 else "medium"},
            "reference": {"sysml_source": f"package Ref{i} {{ part def P{i}; }}"},
        }
        for i in range(1, 5)
    ]
    split_path.write_text("\n".join(json.dumps(s) for s in samples) + "\n", encoding="utf-8")

    # Method 1: 3 valid + 1 invalid
    res1 = tmp_path / "vanilla_gcr.jsonl"
    rows1 = [
        {
            "sample_id": f"dev_mock_{i:03d}",
            "model": "qwen4-max",
            "baseline": "vanilla_gcr",
            "valid": i <= 3,
            "rounds": [{"source": f"package Gen{i} {{ part def P{i}; }}" if i <= 3 else ""}],
        }
        for i in range(1, 5)
    ]
    res1.write_text("\n".join(json.dumps(r) for r in rows1) + "\n", encoding="utf-8")
    return split_path, [res1]


def test_pack_blind_tasks_isolates_invalid_and_injects_retest(tmp_path: Path) -> None:
    split_path, inputs = _write_fake_split_and_results(tmp_path)
    work_dir = tmp_path / "neon_work"
    meta = pack_blind_tasks(
        split_path=split_path,
        input_paths=inputs,
        out_dir=work_dir,
        retest_count=2,
        seed=42,
    )
    assert meta["valid_pairs"] == 3
    assert meta["invalid_zero_pairs"] == 1
    assert meta["retest_pairs"] == 2
    # 3 primary pairs * 2 metrics + 2 retest pairs * 2 metrics = 10 tasks
    assert meta["total_tasks"] == 10

    queue = [
        json.loads(line)
        for line in (work_dir / "tasks_queue.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(queue) == 10
    # Zero model/method leakage in prompts or queue rows
    for task in queue:
        assert "qwen4-max" not in task["prompt_text"]
        assert "vanilla_gcr" not in task["prompt_text"]
        assert "Reference Model:" in task["prompt_text"]
        assert "Generated Model:" in task["prompt_text"]

    # Blind-split guard rejects sealed splits before opening any file
    sealed = tmp_path / "split1_dev_val.jsonl"
    with pytest.raises(RuntimeError):
        pack_blind_tasks(split_path=sealed, input_paths=inputs, out_dir=tmp_path / "bad")


def test_run_clipboard_queue_batch_pause_and_resume(tmp_path: Path) -> None:
    split_path, inputs = _write_fake_split_and_results(tmp_path)
    work_dir = tmp_path / "clip_work"
    pack_blind_tasks(split_path=split_path, input_paths=inputs, out_dir=work_dir, retest_count=1, seed=7)
    # 3*2 + 1*2 = 8 tasks; batch_size=3 -> pauses after 3, user hits Enter, pauses after 6, user quits
    clip_state = {"text": ""}
    pause_prompts: list[str] = []
    answers = iter(["", "q"])

    def clip_set(txt: str) -> None:
        clip_state["text"] = txt

    def clip_get() -> str:
        # Simulate user copying model output containing Score
        if "Reference Model:" in clip_state["text"]:
            clip_state["text"] = "1. Claim A supported.\nScore: 4/5"
        return clip_state["text"]

    def fake_input(prompt: str) -> str:
        pause_prompts.append(prompt)
        return next(answers)

    stats1 = run_clipboard_queue(
        work_dir=work_dir,
        batch_size=3,
        clipboard_set=clip_set,
        clipboard_get=clip_get,
        input_fn=fake_input,
        sleep_fn=lambda _s: None,
        auto_capture=True,
    )
    assert stats1["processed"] == 6
    assert stats1["ok"] == 6
    assert stats1["remaining"] == 2
    assert len(pause_prompts) == 2

    # Resume finishes remaining 2 tasks without re-running completed 6
    stats2 = run_clipboard_queue(
        work_dir=work_dir,
        batch_size=3,
        clipboard_set=clip_set,
        clipboard_get=clip_get,
        input_fn=lambda _p: "",
        sleep_fn=lambda _s: None,
        auto_capture=True,
    )
    assert stats2["processed"] == 2
    assert stats2["remaining"] == 0


class _FakeLocator:
    def __init__(self, page: _FakePage, selector: str) -> None:
        self._page = page
        self._sel = selector

    def count(self) -> int:
        if "new-chat" in self._sel or "New chat" in self._sel:
            return 1
        if "contenteditable" in self._sel or self._sel == "textarea":
            return 1
        if "Send" in self._sel:
            return 1
        if "Stop" in self._sel:
            return 0
        if "Copy" in self._sel:
            return 1 if self._page.responses else 0
        if "model-response" in self._sel:
            return len(self._page.responses)
        return 0

    def nth(self, _idx: int) -> _FakeLocator:
        return self

    def is_visible(self) -> bool:
        return self.count() > 0

    def click(self, timeout: int = 5000) -> None:
        _ = timeout
        if "Copy" in self._sel and self._page.responses:
            self._page.clip_sink(self._page.responses[-1])
        elif "Send" in self._sel:
            self._page.submit()

    def fill(self, text: str, timeout: int = 10000) -> None:
        _ = timeout
        self._page.draft = text

    def inner_text(self, timeout: int = 5000) -> str:
        _ = timeout
        return self._page.responses[-1] if self._page.responses else ""


class _FakePage:
    def __init__(self, reply_stream: list[str], clip_sink: Any, challenge_on_call: int | None = None) -> None:
        self.url = "https://gemini.google.com/app"
        self.draft = ""
        self.responses: list[str] = []
        self._replies = list(reply_stream)
        self._calls = 0
        self.clip_sink = clip_sink
        self.challenge_on_call = challenge_on_call
        self.challenge_cleared = False

    def locator(self, selector: str) -> _FakeLocator:
        return _FakeLocator(self, selector)

    def inner_text(self, selector: str, timeout: int = 3000) -> str:
        _ = (selector, timeout)
        if self.challenge_on_call is not None and self._calls == self.challenge_on_call and not self.challenge_cleared:
            return "Please verify you are human to continue."
        return "Gemini Neon workspace"

    def submit(self) -> None:
        self._calls += 1
        reply = self._replies.pop(0) if self._replies else "Score: 3/4"
        self.responses.append(reply)


def test_run_cdp_queue_batch_pause_challenge_halt_and_score(tmp_path: Path) -> None:
    split_path, inputs = _write_fake_split_and_results(tmp_path)
    work_dir = tmp_path / "cdp_work"
    pack_blind_tasks(split_path=split_path, input_paths=inputs, out_dir=work_dir, retest_count=2, seed=11)

    clip_buf = {"v": ""}
    # 10 total tasks; simulate a human-verification challenge before call #2 and batch pauses every 4 tasks
    replies = [f"Claims verified.\nScore: {3 + (i % 2)}/4" for i in range(12)]
    fake_page = _FakePage(replies, clip_sink=lambda s: clip_buf.__setitem__("v", s), challenge_on_call=1)
    prompts_seen: list[str] = []

    def fake_input(prompt: str) -> str:
        prompts_seen.append(prompt)
        if "重试当前题" in prompt:
            fake_page.challenge_cleared = True
        return ""

    stats = run_cdp_queue(
        work_dir=work_dir,
        page=fake_page,
        selectors=DEFAULT_SELECTORS,
        batch_size=4,
        delay_min=0.0,
        delay_max=0.0,
        response_timeout=10.0,
        input_fn=fake_input,
        sleep_fn=lambda _s: None,
        clipboard_set=lambda s: clip_buf.__setitem__("v", s),
        clipboard_get=lambda: clip_buf["v"],
        rng=random.Random(1),
    )
    assert stats["processed"] == 10
    assert stats["ok"] == 10
    assert stats["remaining"] == 0
    # 1 challenge intervention pause + 2 batch pauses (after 4 and after 8) = 3 pauses
    assert len(prompts_seen) == 3

    # Also test cross-judge alignment during scoring
    cj_path = tmp_path / "cross_judge.json"
    cj_path.write_text(
        json.dumps(
            {
                "judge_model": "hy4-flash",
                "records": [
                    {"sample_id": "dev_mock_001", "f1_score": 0.85},
                    {"sample_id": "dev_mock_002", "f1_score": 0.90},
                    {"sample_id": "dev_mock_003", "f1_score": 0.80},
                ],
            }
        ),
        encoding="utf-8",
    )

    summary = score_blind_run(work_dir=work_dir, cross_judge_json=cj_path)
    mm = summary["by_model_method"]["qwen4-max::vanilla_gcr"]
    assert mm["total_samples"] == 4
    assert mm["compiled_valid_n"] == 3
    assert mm["invalid_zero_n"] == 1
    assert mm["valid_only"]["valid_scored_n"] == 3
    assert mm["full_split"]["denominator_n"] == 4
    assert mm["full_split"]["mean_f1"] < mm["valid_only"]["mean_f1_all_valid"]
    assert summary["test_retest"]["f1"]["n_pairs"] == 2
    assert summary["cross_judge"]["f1_alignment"]["n_pairs"] == 3
    assert (work_dir / "SUMMARY_SYSMEVAL.json").is_file()
    assert (work_dir / "SUMMARY_SYSMEVAL.md").is_file()
    assert (work_dir / "MANIFEST.sha256").is_file()


def test_compute_retest_metrics_exact_and_near_identical() -> None:
    m_exact = compute_retest_metrics([(0.5, 0.5), (0.8, 0.8), (1.0, 1.0)])
    assert m_exact["mad"] == 0.0
    assert m_exact["exact_match_rate"] == 1.0
    assert m_exact["icc_a1"] == pytest.approx(1.0)
    assert m_exact["spearman_rho"] == pytest.approx(1.0)


def test_selectors_json_and_cli_pack_score_on_real_dev_sample(tmp_path: Path) -> None:
    assert DEFAULT_SELECTORS_PATH.is_file()
    sel_data = json.loads(DEFAULT_SELECTORS_PATH.read_text(encoding="utf-8"))
    for key in DEFAULT_SELECTORS:
        assert key in sel_data and isinstance(sel_data[key], list) and len(sel_data[key]) >= 1

    dev_path = REPO_ROOT / "research" / "data" / "processed" / "split1_dev_diag.jsonl"
    first_sample = json.loads(
        next(ln for ln in dev_path.read_text(encoding="utf-8").splitlines() if ln.strip())
    )
    fake_res = tmp_path / "qwen_one.jsonl"
    fake_res.write_text(
        json.dumps(
            {
                "sample_id": first_sample["sample_id"],
                "model": "qwen4-max",
                "baseline": "vanilla_gcr",
                "valid": True,
                "rounds": [{"source": first_sample["reference"]["sysml_source"]}],
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    work_dir = tmp_path / "cli_work"
    assert neon_main(
        [
            "pack",
            "--split",
            str(dev_path),
            "--inputs",
            str(fake_res),
            "--out-dir",
            str(work_dir),
            "--retest-count",
            "1",
        ]
    ) == 0
    queue = [
        json.loads(ln)
        for ln in (work_dir / "tasks_queue.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    assert len(queue) == 4  # 1 sample * (precision + recall) * (rep1 + rep2)
    raw_lines = [
        json.dumps(
            {
                "task_uid": t["task_uid"],
                "metric": t["metric"],
                "prompt_sha256": t["prompt_sha256"],
                "timestamp_utc": "2026-12-03T08:45:00Z",
                "ui_model_label": "Gemini Web (Neon)",
                "runner_mode": "cdp",
                "attempt": 1,
                "final_status": "ok",
                "parsed": {"numerator": 5.0, "denominator": 5.0, "score": 1.0, "parse_status": "ok"},
                "raw_response": "All claims match.\nScore: 5/5",
            },
            ensure_ascii=False,
        )
        for t in queue
    ]
    (work_dir / "raw_responses.jsonl").write_text("\n".join(raw_lines) + "\n", encoding="utf-8")
    assert neon_main(["score", "--work-dir", str(work_dir)]) == 0
    summary = json.loads((work_dir / "SUMMARY_SYSMEVAL.json").read_text(encoding="utf-8"))
    assert summary["run_complete"] is True
    assert summary["by_model_method"]["qwen4-max::vanilla_gcr"]["full_split"]["mean_f1"] == pytest.approx(1.0)
    assert summary["test_retest"]["f1"]["exact_match_rate"] == pytest.approx(1.0)


def test_score_marks_incomplete_when_judge_responses_missing(tmp_path: Path) -> None:
    split_path, inputs = _write_fake_split_and_results(tmp_path)
    work_dir = tmp_path / "incomplete_work"
    pack_blind_tasks(split_path=split_path, input_paths=inputs, out_dir=work_dir, retest_count=0, seed=42)
    queue = [
        json.loads(ln)
        for ln in (work_dir / "tasks_queue.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    # Only return responses for the first 2 tasks (leaving other valid samples unreturned)
    raw_lines = [
        json.dumps(
            {
                "task_uid": t["task_uid"],
                "metric": t["metric"],
                "prompt_sha256": t["prompt_sha256"],
                "timestamp_utc": "2026-12-07T08:00:00Z",
                "ui_model_label": "Gemini Web (Neon)",
                "runner_mode": "cdp",
                "attempt": 1,
                "final_status": "ok",
                "parsed": {"numerator": 4.0, "denominator": 4.0, "score": 1.0, "parse_status": "ok"},
                "raw_response": "Score: 4/4",
            },
            ensure_ascii=False,
        )
        for t in queue[:2]
    ]
    (work_dir / "raw_responses.jsonl").write_text("\n".join(raw_lines) + "\n", encoding="utf-8")

    summary = score_blind_run(work_dir=work_dir)
    assert summary["run_complete"] is False
    assert summary["missing_judge_tasks"] == len(queue) - 2
    mm = summary["by_model_method"]["qwen4-max::vanilla_gcr"]
    assert mm["complete"] is False
    assert mm["invalid_zero_n"] == 1
    assert mm["missing_judge_n"] >= 2
    # Official full_split mean must NOT silently treat missing judge responses as 0.0
    assert mm["full_split"]["mean_f1"] is None


def test_cross_judge_aligns_by_model_method_sample_id_without_mixing(tmp_path: Path) -> None:
    split_path, inputs1 = _write_fake_split_and_results(tmp_path)
    # Add a second method (thesis_agent) on the exact same sample_ids
    res2 = tmp_path / "thesis_agent.jsonl"
    rows2 = [
        {
            "sample_id": f"dev_mock_{i:03d}",
            "model": "qwen4-max",
            "baseline": "thesis_agent",
            "valid": i <= 3,
            "rounds": [{"source": f"package GenTA{i} {{ part def P{i}; }}" if i <= 3 else ""}],
        }
        for i in range(1, 5)
    ]
    res2.write_text("\n".join(json.dumps(r) for r in rows2) + "\n", encoding="utf-8")

    work_dir = tmp_path / "multi_mm_work"
    pack_blind_tasks(
        split_path=split_path,
        input_paths=[*inputs1, res2],
        out_dir=work_dir,
        retest_count=0,
        seed=42,
    )
    manifest = json.loads((work_dir / "blind_manifest.json").read_text(encoding="utf-8"))
    raw_lines = []
    for uid, meta in manifest.items():
        # Give vanilla_gcr score=0.50 (2/4) and thesis_agent score=1.00 (4/4)
        score_str = "2/4" if meta["method"] == "vanilla_gcr" else "4/4"
        num = 2.0 if meta["method"] == "vanilla_gcr" else 4.0
        raw_lines.append(
            json.dumps(
                {
                    "task_uid": uid,
                    "metric": meta["metric"],
                    "prompt_sha256": meta["prompt_sha256"],
                    "timestamp_utc": "2026-12-07T08:05:00Z",
                    "ui_model_label": "Gemini Web (Neon)",
                    "runner_mode": "cdp",
                    "attempt": 1,
                    "final_status": "ok",
                    "parsed": {"numerator": num, "denominator": 4.0, "score": num / 4.0, "parse_status": "ok"},
                    "raw_response": f"Score: {score_str}",
                },
                ensure_ascii=False,
            )
        )
    (work_dir / "raw_responses.jsonl").write_text("\n".join(raw_lines) + "\n", encoding="utf-8")

    # 1. Cross-judge WITHOUT model/method keys on multi-method run must raise ValueError
    bad_cj = tmp_path / "bad_cj.json"
    bad_cj.write_text(
        json.dumps({"judge_model": "hy4-flash", "records": [{"sample_id": "dev_mock_001", "f1_score": 0.5}]}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="model"):
        score_blind_run(work_dir=work_dir, cross_judge_json=bad_cj)

    # 2. Cross-judge WITH (model, method, sample_id) keys aligns cleanly with exact match (MAD=0.0)
    good_cj = tmp_path / "good_cj.json"
    good_cj.write_text(
        json.dumps(
            {
                "judge_model": "hy4-flash",
                "records": [
                    {"model": "qwen4-max", "method": "vanilla_gcr", "sample_id": f"dev_mock_{i:03d}", "f1_score": 0.5}
                    for i in range(1, 4)
                ]
                + [
                    {"model": "qwen4-max", "method": "thesis_agent", "sample_id": f"dev_mock_{i:03d}", "f1_score": 1.0}
                    for i in range(1, 4)
                ],
            }
        ),
        encoding="utf-8",
    )
    summary = score_blind_run(work_dir=work_dir, cross_judge_json=good_cj)
    assert summary["cross_judge"]["match_key"] == "(model, method, sample_id)"
    assert summary["cross_judge"]["f1_alignment"]["n_pairs"] == 6
    assert summary["cross_judge"]["f1_alignment"]["mad"] == pytest.approx(0.0)
