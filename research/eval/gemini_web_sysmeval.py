"""
Blinded, auditable Gemini Web (Neon) SysMEval evaluation pipeline.

Supports two compliant, human-supervised browser workflows:
  1. `run-cdp` (Plan A): Playwright attached to the user's already-signed-in
     visible Chrome window via CDP (`--remote-debugging-port=9222`), executing
     in bounded batches (`--batch-size`, default 25) and pausing between batches
     for manual user confirmation. Immediately halts and hands control to the
     user on any login prompt, CAPTCHA/human-verification check, or rate limit.
  2. `run-clipboard` (Plan B): Zero-DOM-risk clipboard queue assistant CLI that
     loads each blinded verbatim SysMEval prompt to the clipboard, watches for
     the user's copied response, validates `Score: <num>/<denom>`, checkpoints
     immediately, and pauses every `--batch-size` items.

Shared deterministic I/O stages:
  - `pack`: Filters compiled-valid outputs, renders 100% verbatim official
    `sysm-eval-p.txt` / `sysm-eval-r.txt` prompts, assigns irreversible salted
    `task_uid`s, shuffles globally while avoiding adjacent same-sample pairs,
    and injects blinded Test-Retest duplicates (`rep=2`).
  - `score`: Unblinds `raw_responses.jsonl` via `blind_manifest.json`, merges
    invalid-zero records for dual-denominator `SysMEval-P/R/F1`, computes
    Test-Retest reliability (`MAD`, `Pearson r`, `Spearman rho`, `ICC(A,1)`),
    optional cross-judge correlation, and writes `MANIFEST.sha256`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import math
import random
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from research.eval.run_baselines import guard_blind_split
from research.eval.sysm_eval import (
    aggregate_sysmeval_results,
    build_sysmeval_prompts,
    compute_sample_f1,
    parse_sysmeval_score,
)

logger = logging.getLogger(__name__)
_UI_ERRORS = (RuntimeError, OSError, ValueError, TypeError, AttributeError, ImportError)

DEFAULT_SELECTORS: dict[str, Any] = {
    "new_chat": [
        "button[aria-label*='New chat']",
        "button[aria-label*='新对话']",
        "a[aria-label*='New chat']",
        "a[aria-label*='新对话']",
        "[data-test-id='new-chat-button']",
    ],
    "prompt_input": [
        "div.ql-editor[contenteditable='true']",
        "rich-textarea div[contenteditable='true']",
        "div[role='textbox'][contenteditable='true']",
        "textarea",
    ],
    "send_button": [
        "button[aria-label*='Send']",
        "button[aria-label*='发送']",
        "button.send-button",
    ],
    "stop_button": [
        "button[aria-label*='Stop']",
        "button[aria-label*='停止']",
        "button.stop-button",
    ],
    "copy_button": [
        "button[aria-label*='Copy']",
        "button[aria-label*='复制']",
        "copy-button button",
    ],
    "response_blocks": [
        "model-response message-content",
        "message-content .markdown",
        ".model-response-text",
        "[data-message-author-role='model']",
    ],
    "challenge_keywords": [
        "verify you are human",
        "unusual traffic",
        "captcha",
        "sign in",
        "too many requests",
        "rate limit",
        "验证您是人类",
        "异常流量",
        "请求过于频繁",
    ],
}


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _append_jsonl(path: Path, obj: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def _guard_dataset_path(split_path: Path, *, allow_blind: bool) -> None:
    guard_blind_split(split_path, allow_blind=allow_blind)
    if "split1_dev_val" in str(split_path).lower() and not allow_blind:
        raise RuntimeError(
            f"Refusing to pack sealed validation split ({split_path}) without --allow-blind-split."
        )


def _extract_generated_source(record: dict[str, Any]) -> str:
    if isinstance(record.get("generated_model"), str):
        return record["generated_model"]
    rounds = record.get("rounds") or []
    if rounds and isinstance(rounds[-1], dict):
        src = rounds[-1].get("source")
        if isinstance(src, str):
            return src
    return ""


def _shuffle_avoiding_adjacent_samples(
    tasks: list[dict[str, Any]],
    sample_id_by_uid: dict[str, str],
    rng: random.Random,
) -> list[dict[str, Any]]:
    shuffled = list(tasks)
    rng.shuffle(shuffled)
    result: list[dict[str, Any]] = []
    pool = shuffled
    last_sid = ""
    while pool:
        picked_idx = 0
        for idx, item in enumerate(pool):
            if sample_id_by_uid[item["task_uid"]] != last_sid:
                picked_idx = idx
                break
        chosen = pool.pop(picked_idx)
        result.append(chosen)
        last_sid = sample_id_by_uid[chosen["task_uid"]]
    return result


def pack_blind_tasks(
    *,
    split_path: Path,
    input_paths: Sequence[Path],
    out_dir: Path,
    retest_count: int = 30,
    seed: int = 42,
    salt: str = "sysmeval-neon-v1",
    allow_blind_split: bool = False,
    prompt_dir: Path | None = None,
) -> dict[str, Any]:
    """
    Build blinded verbatim SysMEval task queue (`tasks_queue.jsonl`) and sealed
    mapping (`blind_manifest.json`) from one or more frozen result JSONL files.
    """
    _guard_dataset_path(split_path, allow_blind=allow_blind_split)
    dataset_rows = _load_jsonl(split_path)
    refs_by_sid: dict[str, dict[str, Any]] = {
        str(r["sample_id"]): r for r in dataset_rows if r.get("sample_id")
    }

    valid_items: list[dict[str, Any]] = []
    invalid_zero_records: list[dict[str, Any]] = []

    for in_path in sorted(input_paths):
        for rec in _load_jsonl(in_path):
            sid = str(rec.get("sample_id") or "")
            if sid not in refs_by_sid:
                raise KeyError(f"Sample {sid!r} from {in_path} not found in {split_path}")
            model = str(rec.get("model") or in_path.parent.name)
            method = str(rec.get("baseline") or rec.get("method") or in_path.stem)
            meta = rec.get("metadata") or refs_by_sid[sid].get("metadata") or {}
            is_valid = bool(rec.get("valid"))
            gen_src = _extract_generated_source(rec)
            if not is_valid or not gen_src.strip():
                invalid_zero_records.append(
                    {
                        "sample_id": sid,
                        "model": model,
                        "method": method,
                        "valid": False,
                        "difficulty": meta.get("difficulty"),
                        "source_file": str(in_path),
                    }
                )
                continue
            ref_src = str((refs_by_sid[sid].get("reference") or {}).get("sysml_source") or "")
            if not ref_src.strip():
                raise ValueError(f"Reference sample {sid!r} missing reference.sysml_source")
            valid_items.append(
                {
                    "sample_id": sid,
                    "model": model,
                    "method": method,
                    "difficulty": meta.get("difficulty"),
                    "reference_model": ref_src,
                    "generated_model": gen_src,
                    "source_file": str(in_path),
                }
            )

    rng = random.Random(seed)
    retest_n = min(max(0, retest_count), len(valid_items))
    retest_indices = set(rng.sample(range(len(valid_items)), retest_n)) if retest_n else set()

    tasks: list[dict[str, Any]] = []
    manifest: dict[str, dict[str, Any]] = {}
    sid_by_uid: dict[str, str] = {}

    for idx, item in enumerate(valid_items):
        prompts = build_sysmeval_prompts(
            reference_model=item["reference_model"],
            generated_model=item["generated_model"],
            prompt_dir=prompt_dir,
        )
        reps = (1, 2) if idx in retest_indices else (1,)
        for rep in reps:
            for metric in ("precision", "recall"):
                prefix = "P" if metric == "precision" else "R"
                raw_key = f"{salt}|{item['sample_id']}|{item['model']}|{item['method']}|{metric}|rep={rep}"
                uid = f"{prefix}-{hashlib.sha256(raw_key.encode('utf-8')).hexdigest()[:10]}"
                prompt_text = prompts[metric]
                prompt_sha = _sha256_text(prompt_text)
                tasks.append(
                    {
                        "task_uid": uid,
                        "metric": metric,
                        "prompt_sha256": prompt_sha,
                        "prompt_chars": len(prompt_text),
                        "prompt_text": prompt_text,
                    }
                )
                manifest[uid] = {
                    "sample_id": item["sample_id"],
                    "model": item["model"],
                    "method": item["method"],
                    "metric": metric,
                    "rep": rep,
                    "difficulty": item["difficulty"],
                    "prompt_sha256": prompt_sha,
                    "source_file": item["source_file"],
                }
                sid_by_uid[uid] = item["sample_id"]

    ordered_tasks = _shuffle_avoiding_adjacent_samples(tasks, sid_by_uid, rng)

    out_dir.mkdir(parents=True, exist_ok=True)
    queue_path = out_dir / "tasks_queue.jsonl"
    manifest_path = out_dir / "blind_manifest.json"
    invalid_path = out_dir / "invalid_zero_records.jsonl"
    meta_path = out_dir / "pack_meta.json"

    queue_path.write_text(
        "\n".join(json.dumps(t, ensure_ascii=False) for t in ordered_tasks) + ("\n" if ordered_tasks else ""),
        encoding="utf-8",
    )
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    invalid_path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in invalid_zero_records)
        + ("\n" if invalid_zero_records else ""),
        encoding="utf-8",
    )
    pack_meta = {
        "created_utc": _utc_now_iso(),
        "split_path": str(split_path),
        "input_files": [str(p) for p in sorted(input_paths)],
        "seed": seed,
        "valid_pairs": len(valid_items),
        "invalid_zero_pairs": len(invalid_zero_records),
        "retest_pairs": retest_n,
        "total_tasks": len(ordered_tasks),
        "queue_sha256": _sha256_file(queue_path),
        "manifest_sha256": _sha256_file(manifest_path),
    }
    meta_path.write_text(json.dumps(pack_meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return pack_meta


def _load_completed_uids(raw_path: Path) -> set[str]:
    done: set[str] = set()
    for row in _load_jsonl(raw_path):
        uid = row.get("task_uid")
        status = (row.get("parsed") or {}).get("parse_status")
        if uid and (status == "ok" or row.get("final_status") in {"ok", "skipped", "parse_failed_final"}):
            done.add(str(uid))
    return done


def _clipboard_set(text: str) -> None:
    try:
        import tkinter as tk

        root = tk.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()
        root.destroy()
        return
    except _UI_ERRORS as exc:
        logger.debug("tkinter clipboard_set fallback: %s", exc)
    if sys.platform == "win32":
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value ([Console]::In.ReadToEnd())"],
            input=text,
            text=True,
            check=True,
        )
        return
    raise RuntimeError("No clipboard backend available (tkinter failed and platform is not Windows).")


def _clipboard_get() -> str:
    try:
        import tkinter as tk

        root = tk.Tk()
        root.withdraw()
        try:
            data = str(root.clipboard_get())
        except tk.TclError:
            data = ""
        root.destroy()
        return data
    except _UI_ERRORS as exc:
        logger.debug("tkinter clipboard_get fallback: %s", exc)
    if sys.platform == "win32":
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.stdout or ""
    return ""


def _record_response(
    *,
    raw_path: Path,
    task: dict[str, Any],
    raw_text: str,
    ui_model_label: str,
    mode: str,
    attempt: int,
    final_status: str,
) -> dict[str, Any]:
    parsed = parse_sysmeval_score(raw_text)
    rec = {
        "task_uid": task["task_uid"],
        "metric": task["metric"],
        "prompt_sha256": task["prompt_sha256"],
        "timestamp_utc": _utc_now_iso(),
        "ui_model_label": ui_model_label,
        "runner_mode": mode,
        "attempt": attempt,
        "final_status": final_status,
        "parsed": {
            "numerator": parsed.numerator,
            "denominator": parsed.denominator,
            "score": parsed.score,
            "parse_status": parsed.parse_status,
        },
        "raw_response": raw_text,
    }
    _append_jsonl(raw_path, rec)
    return rec


def run_clipboard_queue(
    *,
    work_dir: Path,
    batch_size: int = 25,
    ui_model_label: str = "Gemini Web (Neon)",
    poll_interval: float = 0.5,
    clipboard_set: Callable[[str], None] = _clipboard_set,
    clipboard_get: Callable[[], str] = _clipboard_get,
    input_fn: Callable[[str], str] = input,
    sleep_fn: Callable[[float], None] = time.sleep,
    auto_capture: bool = True,
) -> dict[str, Any]:
    """
    Plan B: Zero-DOM-risk clipboard queue runner with human batch pauses.
    """
    queue_path = work_dir / "tasks_queue.jsonl"
    raw_path = work_dir / "raw_responses.jsonl"
    tasks = _load_jsonl(queue_path)
    done_uids = _load_completed_uids(raw_path)
    pending = [t for t in tasks if t["task_uid"] not in done_uids]

    processed = 0
    ok_count = 0
    failed_count = 0
    batch_count = 0

    for idx, task in enumerate(pending, start=1):
        uid = task["task_uid"]
        prompt_text = task["prompt_text"]
        clipboard_set(prompt_text)
        print(
            f"\n[{idx}/{len(pending)} | 累计 {len(done_uids) + processed}/{len(tasks)}] "
            f"task_uid={uid} metric={task['metric']} chars={len(prompt_text)}",
            flush=True,
        )
        print(
            "  已自动复制 Prompt 到剪贴板 -> 请在 Gemini 网页版新建临时对话粘贴发送；"
            "生成完毕后点击回答底部 Copy 按钮。",
            flush=True,
        )

        captured_text = ""
        if auto_capture:
            print("  等待剪贴板出现含 `Score:` 的回复（自动捕获中）...", flush=True)
            while True:
                sleep_fn(poll_interval)
                cur = clipboard_get()
                if cur and cur.strip() != prompt_text.strip():
                    p = parse_sysmeval_score(cur)
                    if p.parse_status == "ok":
                        captured_text = cur
                        break
            print(f"  [自动捕获成功] {uid}: {parse_sysmeval_score(captured_text)}", flush=True)
        else:
            while True:
                cmd = input_fn("  完成后按 Enter 读取剪贴板（r=重拷Prompt / s=跳过 / q=保存退出）: ").strip().lower()
                if cmd == "q":
                    return {
                        "processed": processed,
                        "ok": ok_count,
                        "failed": failed_count,
                        "remaining": len(pending) - processed,
                    }
                if cmd == "r":
                    clipboard_set(prompt_text)
                    print("  已重新复制 Prompt。", flush=True)
                    continue
                if cmd == "s":
                    _record_response(
                        raw_path=raw_path,
                        task=task,
                        raw_text="",
                        ui_model_label=ui_model_label,
                        mode="clipboard",
                        attempt=1,
                        final_status="skipped",
                    )
                    processed += 1
                    failed_count += 1
                    batch_count += 1
                    captured_text = "__SKIPPED__"
                    break
                cur = clipboard_get()
                if not cur or cur.strip() == prompt_text.strip():
                    print("  [提示] 剪贴板仍是 Prompt 原文或为空，请点击回复的 Copy 按钮后再按 Enter。", flush=True)
                    continue
                p = parse_sysmeval_score(cur)
                if p.parse_status != "ok":
                    confirm = input_fn(
                        f"  [警告] 未解析到合法 Score ({p.parse_status})，按 Enter 重试读取，输入 f 强制保存为 parse_failed: "
                    ).strip().lower()
                    if confirm == "f":
                        captured_text = cur
                        break
                    continue
                captured_text = cur
                break

        if captured_text != "__SKIPPED__":
            parsed = parse_sysmeval_score(captured_text)
            final_st = "ok" if parsed.parse_status == "ok" else "parse_failed_final"
            _record_response(
                raw_path=raw_path,
                task=task,
                raw_text=captured_text,
                ui_model_label=ui_model_label,
                mode="clipboard",
                attempt=1,
                final_status=final_st,
            )
            processed += 1
            batch_count += 1
            if final_st == "ok":
                ok_count += 1
            else:
                failed_count += 1

        if batch_size > 0 and batch_count >= batch_size and idx < len(pending):
            print(
                f"\a\n=== [批次暂停] 本批已完成 {batch_count} 条 | 累计 {len(done_uids) + processed}/{len(tasks)} "
                f"(成功 {ok_count}, 失败/跳过 {failed_count}) ===",
                flush=True,
            )
            ans = input_fn("请检查浏览器状态；按 Enter 继续下一批，输入 q 保存退出: ").strip().lower()
            batch_count = 0
            if ans == "q":
                break

    return {
        "processed": processed,
        "ok": ok_count,
        "failed": failed_count,
        "remaining": len(pending) - processed,
    }


DEFAULT_SELECTORS_PATH = Path(__file__).resolve().parent / "gemini_web_selectors.json"


def _load_selectors(selectors_json: Path | None) -> dict[str, Any]:
    merged = json.loads(json.dumps(DEFAULT_SELECTORS))
    target = selectors_json if selectors_json is not None else DEFAULT_SELECTORS_PATH
    if target.is_file():
        custom = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(custom, dict):
            merged.update(custom)
    return merged


def _detect_challenge_reason(page_text: str, page_url: str, keywords: Sequence[str]) -> str | None:
    low_url = page_url.lower()
    if any(tok in low_url for tok in ("accounts.google.com", "/signin", "/challenge", "sorry/index")):
        return f"login_or_challenge_url:{page_url}"
    low_txt = page_text.lower()
    for kw in keywords:
        if kw.lower() in low_txt:
            return f"challenge_keyword:{kw}"
    return None


def _find_first_visible(page: Any, selectors: Sequence[str]) -> Any | None:
    for sel in selectors:
        loc = page.locator(sel)
        try:
            cnt = loc.count()
        except _UI_ERRORS as exc:
            logger.debug("selector count failed (%s): %s", sel, exc)
            continue
        if cnt <= 0:
            continue
        for i in range(cnt - 1, -1, -1):
            item = loc.nth(i)
            try:
                if item.is_visible():
                    return item
            except _UI_ERRORS as exc:
                logger.debug("selector is_visible failed (%s): %s", sel, exc)
                continue
    return None


def _extract_last_response_text(
    page: Any,
    selectors: dict[str, Any],
    *,
    clipboard_get: Callable[[], str],
    clipboard_set: Callable[[str], None],
    sleep_fn: Callable[[float], None],
) -> str:
    # Prefer the UI's native Copy button for exact markdown fidelity
    copy_btn = _find_first_visible(page, selectors["copy_button"])
    if copy_btn is not None:
        sentinel = f"__GEMINI_COPY_SENTINEL_{time.time_ns()}__"
        try:
            clipboard_set(sentinel)
            copy_btn.click(timeout=5000)
            for _ in range(10):
                sleep_fn(0.25)
                clip = clipboard_get()
                if clip and clip != sentinel:
                    return clip
        except _UI_ERRORS as exc:
            logger.debug("copy button fallback to DOM: %s", exc)

    # Fallback: read the last visible response block directly from DOM
    for sel in selectors["response_blocks"]:
        loc = page.locator(sel)
        try:
            cnt = loc.count()
            if cnt > 0:
                txt = str(loc.nth(cnt - 1).inner_text(timeout=5000)).strip()
                if txt:
                    return txt
        except _UI_ERRORS as exc:
            logger.debug("response_blocks DOM read failed (%s): %s", sel, exc)
            continue
    return ""


def _wait_for_generation_complete(
    page: Any,
    selectors: dict[str, Any],
    *,
    prev_block_count: int,
    timeout_s: float,
    sleep_fn: Callable[[float], None],
) -> str | None:
    """Wait until generation finishes and text stabilizes; returns challenge reason if blocked."""
    deadline = time.monotonic() + timeout_s
    stable_ticks = 0
    last_len = -1
    saw_new_content = False

    while time.monotonic() < deadline:
        try:
            body_text = str(page.inner_text("body", timeout=3000))
            reason = _detect_challenge_reason(body_text, str(page.url), selectors["challenge_keywords"])
            if reason is not None:
                return reason
        except _UI_ERRORS as exc:
            logger.debug("body challenge check skipped: %s", exc)

        stop_visible = _find_first_visible(page, selectors["stop_button"]) is not None
        cur_len = 0
        cur_count = 0
        for sel in selectors["response_blocks"]:
            loc = page.locator(sel)
            try:
                cnt = loc.count()
                if cnt > 0:
                    cur_count = max(cur_count, cnt)
                    cur_len = max(cur_len, len(str(loc.nth(cnt - 1).inner_text(timeout=3000)).strip()))
            except _UI_ERRORS as exc:
                logger.debug("wait response block read failed (%s): %s", sel, exc)
                continue

        if cur_count > prev_block_count or cur_len > 0:
            saw_new_content = True

        if saw_new_content and not stop_visible and cur_len > 0:
            if cur_len == last_len:
                stable_ticks += 1
                if stable_ticks >= 3:
                    return None
            else:
                stable_ticks = 0
            last_len = cur_len
        else:
            stable_ticks = 0
        sleep_fn(1.0)
    return "response_timeout"


def run_cdp_queue(
    *,
    work_dir: Path,
    page: Any,
    selectors: dict[str, Any],
    batch_size: int = 25,
    delay_min: float = 8.0,
    delay_max: float = 15.0,
    response_timeout: float = 240.0,
    max_attempts: int = 2,
    ui_model_label: str = "Gemini Web (Neon)",
    input_fn: Callable[[str], str] = input,
    sleep_fn: Callable[[float], None] = time.sleep,
    clipboard_set: Callable[[str], None] = _clipboard_set,
    clipboard_get: Callable[[], str] = _clipboard_get,
    rng: random.Random | None = None,
) -> dict[str, Any]:
    """
    Plan A: Human-supervised Playwright CDP queue runner with strict batch pauses
    and immediate halt on any login/CAPTCHA/rate-limit challenge.
    """
    queue_path = work_dir / "tasks_queue.jsonl"
    raw_path = work_dir / "raw_responses.jsonl"
    tasks = _load_jsonl(queue_path)
    done_uids = _load_completed_uids(raw_path)
    pending = [t for t in tasks if t["task_uid"] not in done_uids]
    rand = rng or random.Random()

    processed = 0
    ok_count = 0
    failed_count = 0
    batch_count = 0
    batch_start = time.monotonic()

    idx = 0
    while idx < len(pending):
        task = pending[idx]
        uid = task["task_uid"]
        prompt_text = task["prompt_text"]
        print(
            f"\n[{idx + 1}/{len(pending)} | 累计 {len(done_uids) + processed}/{len(tasks)}] "
            f"task_uid={uid} metric={task['metric']} chars={len(prompt_text)}",
            flush=True,
        )

        succeeded = False
        last_raw = ""
        halted_reason: str | None = None
        attempt = 0

        while attempt < max_attempts:
            attempt += 1
            # 1. Start a fresh chat to prevent cross-sample memory contamination
            new_btn = _find_first_visible(page, selectors["new_chat"])
            if new_btn is not None:
                try:
                    new_btn.click(timeout=5000)
                    sleep_fn(1.5)
                except _UI_ERRORS as exc:
                    logger.debug("new_chat click skipped: %s", exc)

            # Check for login/CAPTCHA before typing
            try:
                reason = _detect_challenge_reason(
                    str(page.inner_text("body", timeout=3000)),
                    str(page.url),
                    selectors["challenge_keywords"],
                )
            except _UI_ERRORS:
                reason = None
            if reason is not None:
                halted_reason = reason
                break

            inp = _find_first_visible(page, selectors["prompt_input"])
            if inp is None:
                halted_reason = "prompt_input_not_found"
                break

            prev_blocks = 0
            for sel in selectors["response_blocks"]:
                try:
                    prev_blocks = max(prev_blocks, int(page.locator(sel).count()))
                except _UI_ERRORS as exc:
                    logger.debug("prev_blocks count skipped (%s): %s", sel, exc)
                    continue

            # Fill prompt cleanly (focus + fill or keyboard insert_text)
            try:
                inp.click(timeout=5000)
                inp.fill(prompt_text, timeout=10000)
            except _UI_ERRORS:
                try:
                    page.keyboard.insert_text(prompt_text)
                except _UI_ERRORS:
                    halted_reason = "prompt_fill_failed"
                    break
            sleep_fn(0.5)

            send_btn = _find_first_visible(page, selectors["send_button"])
            if send_btn is not None:
                try:
                    send_btn.click(timeout=5000)
                except _UI_ERRORS:
                    page.keyboard.press("Enter")
            else:
                page.keyboard.press("Enter")

            wait_err = _wait_for_generation_complete(
                page,
                selectors,
                prev_block_count=prev_blocks,
                timeout_s=response_timeout,
                sleep_fn=sleep_fn,
            )
            if wait_err is not None:
                halted_reason = wait_err
                break

            raw_text = _extract_last_response_text(
                page,
                selectors,
                clipboard_get=clipboard_get,
                clipboard_set=clipboard_set,
                sleep_fn=sleep_fn,
            )
            last_raw = raw_text
            parsed = parse_sysmeval_score(raw_text)
            print(
                f"  attempt={attempt} status={parsed.parse_status} "
                f"score={parsed.numerator}/{parsed.denominator}",
                flush=True,
            )
            if parsed.parse_status == "ok":
                _record_response(
                    raw_path=raw_path,
                    task=task,
                    raw_text=raw_text,
                    ui_model_label=ui_model_label,
                    mode="cdp",
                    attempt=attempt,
                    final_status="ok",
                )
                succeeded = True
                break
            sleep_fn(2.0)

        if halted_reason is not None:
            print(
                f"\a\n=== [人工介入暂停] 检测到异常或页面门禁: {halted_reason} ===\n"
                "请在可见 Chrome 窗口中手动检查/完成登录或验证（本脚本绝不绕过任何验证）。",
                flush=True,
            )
            action = input_fn("处理完毕后按 Enter 重试当前题，输入 s 跳过本题，输入 q 保存退出: ").strip().lower()
            if action == "q":
                break
            if action == "s":
                _record_response(
                    raw_path=raw_path,
                    task=task,
                    raw_text=last_raw,
                    ui_model_label=ui_model_label,
                    mode="cdp",
                    attempt=max(1, attempt),
                    final_status="skipped",
                )
                processed += 1
                failed_count += 1
                batch_count += 1
                idx += 1
            continue

        if not succeeded:
            _record_response(
                raw_path=raw_path,
                task=task,
                raw_text=last_raw,
                ui_model_label=ui_model_label,
                mode="cdp",
                attempt=max_attempts,
                final_status="parse_failed_final",
            )
            failed_count += 1
        else:
            ok_count += 1

        processed += 1
        batch_count += 1
        idx += 1

        # Pause every `batch_size` items for explicit human click/Enter confirmation
        if batch_size > 0 and batch_count >= batch_size and idx < len(pending):
            elapsed = time.monotonic() - batch_start
            print(
                f"\a\n=== [批次暂停] 本批完成 {batch_count} 条（耗时 {elapsed:.1f}s）| "
                f"累计 {len(done_uids) + processed}/{len(tasks)} "
                f"(成功 {ok_count}, 失败/跳过 {failed_count}) ===",
                flush=True,
            )
            ans = input_fn(
                f"请确认网页端模型仍是 {ui_model_label} 且状态正常；按 Enter 继续下一批（最多 {batch_size} 条），输入 q 保存退出: "
            ).strip().lower()
            batch_count = 0
            batch_start = time.monotonic()
            if ans == "q":
                break
        elif idx < len(pending) and delay_max > 0:
            pause_s = rand.uniform(max(0.0, delay_min), max(delay_min, delay_max))
            sleep_fn(pause_s)

    return {
        "processed": processed,
        "ok": ok_count,
        "failed": failed_count,
        "remaining": len(pending) - processed,
    }


def _pearson_r(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    if len(xs) < 2 or len(xs) != len(ys):
        return None
    mx = statistics.fmean(xs)
    my = statistics.fmean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0.0 or dy == 0.0:
        return None
    return num / (dx * dy)


def _rank_average(vals: Sequence[float]) -> list[float]:
    indexed = sorted(enumerate(vals), key=lambda p: p[1])
    ranks = [0.0] * len(vals)
    i = 0
    while i < len(indexed):
        j = i
        while j + 1 < len(indexed) and indexed[j + 1][1] == indexed[i][1]:
            j += 1
        avg_r = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[indexed[k][0]] = avg_r
        i = j + 1
    return ranks


def _spearman_rho(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    if len(xs) < 2 or len(xs) != len(ys):
        return None
    return _pearson_r(_rank_average(xs), _rank_average(ys))


def _icc_a1(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    """Two-way random, single-measure absolute agreement ICC(A,1) for k=2 ratings."""
    n = len(xs)
    if n < 2 or len(ys) != n:
        return None
    k = 2
    grand = statistics.fmean([*xs, *ys])
    row_means = [(x + y) / 2.0 for x, y in zip(xs, ys, strict=True)]
    col_means = [statistics.fmean(xs), statistics.fmean(ys)]
    ssr = k * sum((rm - grand) ** 2 for rm in row_means)
    ssc = n * sum((cm - grand) ** 2 for cm in col_means)
    sse = sum(
        (x - rm - col_means[0] + grand) ** 2 + (y - rm - col_means[1] + grand) ** 2
        for x, y, rm in zip(xs, ys, row_means, strict=True)
    )
    msr = ssr / (n - 1)
    msc = ssc / (k - 1)
    mse = sse / ((n - 1) * (k - 1))
    denom = msr + (k - 1) * mse + (k * (msc - mse) / n)
    if denom == 0.0:
        return 1.0 if sse == 0.0 and ssc == 0.0 else None
    return (msr - mse) / denom


def compute_retest_metrics(pairs: Sequence[tuple[float, float]]) -> dict[str, Any]:
    if not pairs:
        return {
            "n_pairs": 0,
            "mad": None,
            "max_abs_diff": None,
            "exact_match_rate": None,
            "pearson_r": None,
            "spearman_rho": None,
            "icc_a1": None,
        }
    xs = [p[0] for p in pairs]
    ys = [p[1] for p in pairs]
    diffs = [abs(x - y) for x, y in pairs]
    return {
        "n_pairs": len(pairs),
        "mad": statistics.fmean(diffs),
        "max_abs_diff": max(diffs),
        "exact_match_rate": sum(1 for d in diffs if d < 1e-9) / len(diffs),
        "pearson_r": _pearson_r(xs, ys),
        "spearman_rho": _spearman_rho(xs, ys),
        "icc_a1": _icc_a1(xs, ys),
    }


def score_blind_run(
    *,
    work_dir: Path,
    cross_judge_json: Path | None = None,
) -> dict[str, Any]:
    """
    Unblind `raw_responses.jsonl`, recompute dual-denominator `SysMEval-P/R/F1`,
    compute Test-Retest reliability and optional cross-judge alignment, and write
    `SUMMARY_SYSMEVAL.json`, `SUMMARY_SYSMEVAL.md`, and `MANIFEST.sha256`.
    """
    manifest = json.loads((work_dir / "blind_manifest.json").read_text(encoding="utf-8"))
    raw_rows = _load_jsonl(work_dir / "raw_responses.jsonl")
    invalid_rows = _load_jsonl(work_dir / "invalid_zero_records.jsonl")

    # Keep latest response per task_uid
    latest_by_uid: dict[str, dict[str, Any]] = {}
    for row in raw_rows:
        uid = str(row.get("task_uid") or "")
        if uid:
            latest_by_uid[uid] = row

    # Group by (model, method, sample_id, rep) -> {precision: ..., recall: ...}
    grouped: dict[tuple[str, str, str, int], dict[str, Any]] = {}
    timestamps: list[str] = []
    ui_labels: set[str] = set()

    for uid, meta in manifest.items():
        key = (str(meta["model"]), str(meta["method"]), str(meta["sample_id"]), int(meta["rep"]))
        entry = grouped.setdefault(
            key,
            {
                "sample_id": meta["sample_id"],
                "model": meta["model"],
                "method": meta["method"],
                "rep": int(meta["rep"]),
                "difficulty": meta.get("difficulty"),
                "precision": None,
                "recall": None,
            },
        )
        resp = latest_by_uid.get(uid)
        if resp is not None:
            if resp.get("timestamp_utc"):
                timestamps.append(str(resp["timestamp_utc"]))
            if resp.get("ui_model_label"):
                ui_labels.add(str(resp["ui_model_label"]))
            parsed = parse_sysmeval_score(resp.get("raw_response"))
            entry[meta["metric"]] = {
                "task_uid": uid,
                "numerator": parsed.numerator,
                "denominator": parsed.denominator,
                "score": parsed.score,
                "parse_status": parsed.parse_status,
            }

    # Build primary (rep=1) scored records and Test-Retest pairs (rep=1 vs rep=2)
    by_model_method: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    rep_index: dict[tuple[str, str, str], dict[int, dict[str, Any]]] = defaultdict(dict)

    for (model, method, sid, rep), item in sorted(grouped.items()):
        p_score = (item["precision"] or {}).get("score")
        r_score = (item["recall"] or {}).get("score")
        f1_score = compute_sample_f1(p_score, r_score)
        rec = {
            **item,
            "precision_score": p_score,
            "recall_score": r_score,
            "f1_score": f1_score,
        }
        rep_index[(model, method, sid)][rep] = rec
        if rep == 1:
            by_model_method[(model, method)].append(rec)

    invalid_by_mm: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for inv in invalid_rows:
        invalid_by_mm[(str(inv["model"]), str(inv["method"]))].append(inv)

    all_mm = sorted(set(by_model_method.keys()) | set(invalid_by_mm.keys()))
    summary_by_mm: dict[str, dict[str, Any]] = {}
    for model, method in all_mm:
        valid_recs = by_model_method.get((model, method), [])
        inv_recs = invalid_by_mm.get((model, method), [])
        agg_valid = aggregate_sysmeval_results(valid_recs)
        total_n = len(valid_recs) + len(inv_recs)

        missing_judge_n = sum(
            1 for r in valid_recs if r.get("precision") is None or r.get("recall") is None
        )
        returned_recs = [
            r for r in valid_recs if r.get("precision") is not None and r.get("recall") is not None
        ]
        parse_failed_returned_n = sum(
            1
            for r in returned_recs
            if r["precision_score"] is None or r["recall_score"] is None
        )
        scored_recs = [
            r
            for r in returned_recs
            if r["precision_score"] is not None and r["recall_score"] is not None and r["f1_score"] is not None
        ]
        sum_p = sum(float(r["precision_score"]) for r in scored_recs)
        sum_r = sum(float(r["recall_score"]) for r in scored_recs)
        sum_f1 = sum(float(r["f1_score"]) for r in scored_recs)

        is_complete = (missing_judge_n == 0) and (parse_failed_returned_n == 0)
        partial_denom = len(scored_recs) + len(inv_recs)
        label = f"{model}::{method}"
        summary_by_mm[label] = {
            "model": model,
            "method": method,
            "total_samples": total_n,
            "compiled_valid_n": len(valid_recs),
            "invalid_zero_n": len(inv_recs),
            "missing_judge_n": missing_judge_n,
            "parse_failed_n": parse_failed_returned_n,
            "complete": is_complete,
            "valid_only": agg_valid,
            "full_split": {
                "complete": is_complete,
                "denominator_n": total_n,
                "invalid_zero_n": len(inv_recs),
                "missing_judge_n": missing_judge_n,
                "parse_failed_n": parse_failed_returned_n,
                # Do NOT treat unreturned judge responses as 0.0 in official full-split means.
                "mean_precision": (sum_p / total_n) if (total_n and missing_judge_n == 0) else None,
                "mean_recall": (sum_r / total_n) if (total_n and missing_judge_n == 0) else None,
                "mean_f1": (sum_f1 / total_n) if (total_n and missing_judge_n == 0) else None,
                "partial_scored_plus_invalid_n": partial_denom,
                "partial_mean_f1": (sum_f1 / partial_denom) if partial_denom else None,
            },
        }

    p_pairs: list[tuple[float, float]] = []
    r_pairs: list[tuple[float, float]] = []
    f1_pairs: list[tuple[float, float]] = []
    for reps in rep_index.values():
        if 1 in reps and 2 in reps:
            r1, r2 = reps[1], reps[2]
            if r1["precision_score"] is not None and r2["precision_score"] is not None:
                p_pairs.append((float(r1["precision_score"]), float(r2["precision_score"])))
            if r1["recall_score"] is not None and r2["recall_score"] is not None:
                r_pairs.append((float(r1["recall_score"]), float(r2["recall_score"])))
            if r1["f1_score"] is not None and r2["f1_score"] is not None:
                f1_pairs.append((float(r1["f1_score"]), float(r2["f1_score"])))

    retest_report = {
        "precision": compute_retest_metrics(p_pairs),
        "recall": compute_retest_metrics(r_pairs),
        "f1": compute_retest_metrics(f1_pairs),
    }

    cross_judge_report: dict[str, Any] | None = None
    if cross_judge_json is not None and cross_judge_json.is_file():
        cj_data = json.loads(cross_judge_json.read_text(encoding="utf-8"))
        cj_recs = cj_data.get("records") if isinstance(cj_data, dict) else cj_data
        if isinstance(cj_recs, list):
            cj_by_triple: dict[tuple[str, str, str], dict[str, Any]] = {}
            cj_by_sid: dict[str, dict[str, Any]] = {}
            has_triple_keys = False
            for r in cj_recs:
                if not isinstance(r, dict) or not r.get("sample_id") or r.get("f1_score") is None:
                    continue
                sid_s = str(r["sample_id"])
                m_s = str(r.get("model") or "")
                meth_s = str(r.get("method") or r.get("baseline") or "")
                if m_s and meth_s:
                    has_triple_keys = True
                    cj_by_triple[(m_s, meth_s, sid_s)] = r
                else:
                    cj_by_sid[sid_s] = r

            if not has_triple_keys and len(all_mm) > 1:
                raise ValueError(
                    "Cross-judge records must include `model` and `method`/`baseline` when aligning "
                    "multi-model or multi-method runs (preventing cross-model sample_id collision)."
                )

            matched_f1: list[tuple[float, float]] = []
            match_key_mode = "(model, method, sample_id)" if has_triple_keys else "sample_id_single_group"
            for (model, method, sid), reps in rep_index.items():
                if 1 not in reps or reps[1]["f1_score"] is None:
                    continue
                cj_rec = cj_by_triple.get((model, method, sid)) if has_triple_keys else cj_by_sid.get(sid)
                if cj_rec is not None:
                    matched_f1.append((float(reps[1]["f1_score"]), float(cj_rec["f1_score"])))
            cross_judge_report = {
                "cross_judge_file": str(cross_judge_json),
                "cross_judge_model": cj_data.get("judge_model") if isinstance(cj_data, dict) else None,
                "match_key": match_key_mode,
                "f1_alignment": compute_retest_metrics(matched_f1),
            }

    missing_tasks_total = len(manifest) - len(latest_by_uid)
    run_complete = (missing_tasks_total == 0) and all(v["complete"] for v in summary_by_mm.values())

    summary = {
        "generated_utc": _utc_now_iso(),
        "run_complete": run_complete,
        "missing_judge_tasks": missing_tasks_total,
        "ui_model_labels": sorted(ui_labels),
        "time_window_utc": {
            "first": min(timestamps) if timestamps else None,
            "last": max(timestamps) if timestamps else None,
        },
        "total_manifest_tasks": len(manifest),
        "completed_raw_tasks": len(latest_by_uid),
        "by_model_method": summary_by_mm,
        "test_retest": retest_report,
        "cross_judge": cross_judge_report,
        "records": [
            reps[1] for _, reps in sorted(rep_index.items()) if 1 in reps
        ],
    }

    out_json = work_dir / "SUMMARY_SYSMEVAL.json"
    out_md = work_dir / "SUMMARY_SYSMEVAL.md"
    out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    md_lines = [
        "# Gemini Web (Neon) SysMEval Evaluation Summary",
        "",
        f"- Run Complete: `{run_complete}` (missing judge tasks: `{missing_tasks_total}`)",
        f"- UI Model Labels: `{', '.join(sorted(ui_labels)) or 'N/A'}`",
        f"- Time Window (UTC): `{summary['time_window_utc']['first']}` -> `{summary['time_window_utc']['last']}`",
        f"- Completed Tasks: `{len(latest_by_uid)} / {len(manifest)}`",
        "",
        "## 1. Dual-Denominator SysMEval Results",
        "",
        "| Model | Method | Complete | Total N | Valid N | Invalid(0) | Scored N | MissingJudge | ParseFail | Valid-P | Valid-R | Valid-F1 | Full-F1 |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    def _fmt_score(v: Any) -> str:
        return f"{v:.4f}" if isinstance(v, (int, float)) else "N/A"

    for item in summary_by_mm.values():
        vo = item["valid_only"]
        fs = item["full_split"]
        md_lines.append(
            f"| `{item['model']}` | `{item['method']}` | `{item['complete']}` | {item['total_samples']} | "
            f"{item['compiled_valid_n']} | {item['invalid_zero_n']} | {vo['valid_scored_n']} | "
            f"{item['missing_judge_n']} | {item['parse_failed_n']} | {_fmt_score(vo['mean_precision'])} | "
            f"{_fmt_score(vo['mean_recall'])} | {_fmt_score(vo['mean_f1_all_valid'])} | {_fmt_score(fs['mean_f1'])} |"
        )

    f1_rt = retest_report["f1"]
    md_lines.extend(
        [
            "",
            "## 2. Test-Retest Reliability (`rep=1` vs `rep=2`)",
            "",
            (
                f"- F1 Pairs: `{f1_rt['n_pairs']}` | MAD: `{f1_rt['mad']}` | "
                f"Exact Match: `{f1_rt['exact_match_rate']}` | Spearman rho: `{f1_rt['spearman_rho']}` | "
                f"ICC(A,1): `{f1_rt['icc_a1']}`"
            ),
        ]
    )
    if cross_judge_report is not None:
        cj_f1 = cross_judge_report["f1_alignment"]
        md_lines.extend(
            [
                "",
                "## 3. Cross-Judge Alignment",
                "",
                (
                    f"- Cross Judge: `{cross_judge_report['cross_judge_model']}` | Pairs: `{cj_f1['n_pairs']}` | "
                    f"MAD: `{cj_f1['mad']}` | Spearman rho: `{cj_f1['spearman_rho']}` | ICC(A,1): `{cj_f1['icc_a1']}`"
                ),
            ]
        )

    out_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # Write tamper-evident SHA256 manifest
    manifest_lines: list[str] = []
    for fname in (
        "tasks_queue.jsonl",
        "blind_manifest.json",
        "invalid_zero_records.jsonl",
        "raw_responses.jsonl",
        "SUMMARY_SYSMEVAL.json",
        "SUMMARY_SYSMEVAL.md",
    ):
        fpath = work_dir / fname
        if fpath.is_file():
            manifest_lines.append(f"{_sha256_file(fpath)}  {fname}")
    (work_dir / "MANIFEST.sha256").write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
    return summary


def _connect_cdp_page(cdp_url: str, url_contains: str) -> tuple[Any, Any, Any]:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "Playwright is required for `run-cdp`. Install it via:\n"
            "  uv pip install --python .\\backend\\.venv\\Scripts\\python.exe playwright"
        ) from exc

    pw = sync_playwright().start()
    browser = pw.chromium.connect_over_cdp(cdp_url)
    target_page = None
    for ctx in browser.contexts:
        for pg in ctx.pages:
            if url_contains.lower() in str(pg.url).lower():
                target_page = pg
                break
        if target_page is not None:
            break
    if target_page is None:
        pw.stop()
        raise RuntimeError(
            f"No open tab matching {url_contains!r} found at {cdp_url}. "
            "Open Gemini in the CDP Chrome window and sign in manually first."
        )
    return pw, browser, target_page


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Blinded Gemini Web (Neon) SysMEval evaluation pipeline (pack / run-cdp / run-clipboard / score)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_pack = sub.add_parser("pack", help="Blind-pack verbatim SysMEval prompts with Test-Retest duplicates.")
    p_pack.add_argument("--split", type=Path, required=True, help="Dataset split JSONL path.")
    p_pack.add_argument("--inputs", type=Path, nargs="+", required=True, help="Frozen result JSONL file(s).")
    p_pack.add_argument("--out-dir", type=Path, required=True, help="Working directory for queue & manifest.")
    p_pack.add_argument("--retest-count", type=int, default=30, help="Number of valid samples duplicated for Test-Retest.")
    p_pack.add_argument("--seed", type=int, default=42)
    p_pack.add_argument("--salt", type=str, default="sysmeval-neon-v1")
    p_pack.add_argument("--allow-blind-split", action="store_true", default=False)

    p_cdp = sub.add_parser("run-cdp", help="Plan A: Playwright CDP runner with human batch pauses.")
    p_cdp.add_argument("--work-dir", type=Path, required=True)
    p_cdp.add_argument("--cdp-url", type=str, default="http://127.0.0.1:9222")
    p_cdp.add_argument("--url-contains", type=str, default="gemini.google.com")
    p_cdp.add_argument("--batch-size", type=int, default=25, help="Pause for user confirmation every N tasks.")
    p_cdp.add_argument("--delay-min", type=float, default=8.0)
    p_cdp.add_argument("--delay-max", type=float, default=15.0)
    p_cdp.add_argument("--response-timeout", type=float, default=240.0)
    p_cdp.add_argument("--max-attempts", type=int, default=2)
    p_cdp.add_argument("--ui-model-label", type=str, default="Gemini Web (Neon)")
    p_cdp.add_argument("--selectors-json", type=Path, default=None)
    p_cdp.add_argument(
        "--calibrate",
        action="store_true",
        default=False,
        help="Inspect selector matches on the active Gemini tab without sending prompts.",
    )

    p_clip = sub.add_parser("run-clipboard", help="Plan B: Zero-DOM-risk clipboard queue assistant.")
    p_clip.add_argument("--work-dir", type=Path, required=True)
    p_clip.add_argument("--batch-size", type=int, default=25, help="Pause for user confirmation every N tasks.")
    p_clip.add_argument("--ui-model-label", type=str, default="Gemini Web (Neon)")
    p_clip.add_argument("--poll-interval", type=float, default=0.5)
    p_clip.add_argument(
        "--manual-confirm",
        action="store_true",
        default=False,
        help="Require pressing Enter to capture clipboard instead of auto-capturing `Score:`.",
    )

    p_score = sub.add_parser("score", help="Unblind responses, recompute SysMEval-P/R/F1, Test-Retest, and SHA256.")
    p_score.add_argument("--work-dir", type=Path, required=True)
    p_score.add_argument("--cross-judge-json", type=Path, default=None)

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.command == "pack":
        meta = pack_blind_tasks(
            split_path=args.split,
            input_paths=args.inputs,
            out_dir=args.out_dir,
            retest_count=args.retest_count,
            seed=args.seed,
            salt=args.salt,
            allow_blind_split=args.allow_blind_split,
        )
        print(json.dumps(meta, indent=2, ensure_ascii=False))
        return 0

    if args.command == "run-clipboard":
        stats = run_clipboard_queue(
            work_dir=args.work_dir,
            batch_size=args.batch_size,
            ui_model_label=args.ui_model_label,
            poll_interval=args.poll_interval,
            auto_capture=not args.manual_confirm,
        )
        print(json.dumps(stats, indent=2, ensure_ascii=False))
        return 0

    if args.command == "run-cdp":
        selectors = _load_selectors(args.selectors_json)
        pw, _browser, page = _connect_cdp_page(args.cdp_url, args.url_contains)
        try:
            if args.calibrate:
                report = {}
                for k in ("new_chat", "prompt_input", "send_button", "stop_button", "copy_button", "response_blocks"):
                    matches = {}
                    for sel in selectors[k]:
                        try:
                            matches[sel] = int(page.locator(sel).count())
                        except _UI_ERRORS:
                            matches[sel] = -1
                    report[k] = matches
                print(json.dumps({"url": str(page.url), "selector_counts": report}, indent=2, ensure_ascii=False))
                return 0
            stats = run_cdp_queue(
                work_dir=args.work_dir,
                page=page,
                selectors=selectors,
                batch_size=args.batch_size,
                delay_min=args.delay_min,
                delay_max=args.delay_max,
                response_timeout=args.response_timeout,
                max_attempts=args.max_attempts,
                ui_model_label=args.ui_model_label,
            )
            print(json.dumps(stats, indent=2, ensure_ascii=False))
            return 0
        finally:
            pw.stop()

    if args.command == "score":
        summary = score_blind_run(
            work_dir=args.work_dir,
            cross_judge_json=args.cross_judge_json,
        )
        print(
            json.dumps(
                {
                    "completed_raw_tasks": summary["completed_raw_tasks"],
                    "total_manifest_tasks": summary["total_manifest_tasks"],
                    "by_model_method": summary["by_model_method"],
                    "test_retest": summary["test_retest"],
                    "cross_judge": summary["cross_judge"],
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
