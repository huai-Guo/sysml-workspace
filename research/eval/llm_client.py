"""
Unified async OpenAI-compatible client for evaluating thinking-enabled models
(dashscope/deepseek-v4.1-flash, qwen4-max, zhipu/glm-5.4) with identical hyperparameter specs.
"""
from __future__ import annotations

import asyncio
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
import os
from pathlib import Path
import random
import time
from typing import Any

import httpx

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV_PATH = REPO_ROOT / "backend" / ".env"

EVAL_MODELS: tuple[str, ...] = (
    "dashscope/deepseek-v4.1-flash",
    "qwen4-max",
    "zhipu/glm-5.4",
)


def load_api_config(env_path: Path | None = None) -> tuple[str, str]:
    """Read base_url and api_key from backend/.env (preferred, matching ModelGatewayConfig) or env."""
    env_file_vars: dict[str, str] = {}
    target_env = env_path or DEFAULT_ENV_PATH
    if target_env.is_file():
        for raw in target_env.read_text(encoding="utf-8", errors="replace").splitlines():
            ln = raw.strip()
            if not ln or ln.startswith("#") or "=" not in ln:
                continue
            k, v = ln.split("=", 1)
            env_file_vars[k.strip()] = v.strip().strip('"').strip("'")

    base_url = (
        env_file_vars.get("SYSML_AGENT_MODEL_BASE_URL", "").strip()
        or os.getenv("SYSML_AGENT_MODEL_BASE_URL", "").strip()
    )
    api_key = (
        env_file_vars.get("SYSML_AGENT_MODEL_API_KEY", "").strip()
        or env_file_vars.get("BLUE_GATEWAY_API_KEY", "").strip()
        or os.getenv("SYSML_AGENT_MODEL_API_KEY", "").strip()
        or os.getenv("BLUE_GATEWAY_API_KEY", "").strip()
        or os.getenv("OPENAI_API_KEY", "").strip()
    )
    if not base_url or not api_key:
        raise RuntimeError(
            "Missing SYSML_AGENT_MODEL_BASE_URL or SYSML_AGENT_MODEL_API_KEY in backend/.env / environment."
        )
    return base_url.rstrip("/"), api_key


@dataclass(slots=True)
class LLMCallResult:
    requested_model: str
    response_model: str | None
    content: str | None
    reasoning_content: str | None
    has_reasoning: bool
    finish_reason: str | None
    truncated: bool
    prompt_tokens: int | None
    reasoning_tokens: int | None
    completion_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    raw_usage: dict[str, Any] = field(default_factory=dict)
    latency_ms: float = 0.0
    timestamp_utc: str = ""
    request_params: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


def _as_int(value: Any) -> int | None:
    return value if type(value) is int and value >= 0 else None


def _as_str(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def _extract_reasoning_tokens(usage: dict[str, Any]) -> int | None:
    details = usage.get("completion_tokens_details")
    if isinstance(details, dict):
        rt = _as_int(details.get("reasoning_tokens"))
        if rt is not None:
            return rt
    rt = _as_int(usage.get("reasoning_tokens"))
    if rt is not None:
        return rt
    out_details = usage.get("output_tokens_details")
    if isinstance(out_details, dict):
        rt = _as_int(out_details.get("reasoning_tokens"))
        if rt is not None:
            return rt
    return None


class SlidingWindowTPMLimiter:
    """Async 60-second sliding-window token-per-minute rate limiter."""

    def __init__(self, max_tokens_per_min: int) -> None:
        self._limit = max_tokens_per_min
        self._lock = asyncio.Lock()
        self._events: deque[list[Any]] = deque()

    async def acquire(self, estimated_tokens: int) -> list[Any]:
        est = max(0, estimated_tokens)
        while True:
            wait_s = 0.0
            async with self._lock:
                now = time.monotonic()
                while self._events and now - self._events[0][0] >= 60.0:
                    self._events.popleft()
                used = sum(e[1] for e in self._events)
                if used + est <= self._limit or not self._events:
                    entry = [now, est]
                    self._events.append(entry)
                    return entry
                wait_s = max(0.05, 60.0 - (now - self._events[0][0]) + 0.05)
            await asyncio.sleep(wait_s)

    async def settle(self, entry: list[Any], actual_tokens: int) -> None:
        async with self._lock:
            entry[1] = max(0, actual_tokens)


class AsyncEvalLLMClient:
    """Async Chat Completions client preserving default thinking-enabled behavior."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout_seconds: float = 600.0,
        max_retries: int = 3,
        tpm_limit: int | None = 500_000,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not base_url or not api_key:
            cfg_url, cfg_key = load_api_config()
            base_url = base_url or cfg_url
            api_key = api_key or cfg_key
        self._max_retries = max_retries
        self._tpm_limiter = SlidingWindowTPMLimiter(tpm_limit) if (tpm_limit and tpm_limit > 0) else None
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/") + "/",
            timeout=httpx.Timeout(timeout_seconds),
            headers={"Authorization": f"Bearer {api_key}"},
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.0,
        max_tokens: int = 32768,
        seed: int | None = 42,
    ) -> LLMCallResult:
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if seed is not None:
            payload["seed"] = seed

        req_params = {
            "temperature": temperature,
            "max_tokens": max_tokens,
            "seed": seed,
            "thinking_mode": "default_enabled",
        }

        last_err: str | None = None
        for attempt in range(self._max_retries + 1):
            started = time.perf_counter()
            ts = datetime.now(timezone.utc).isoformat()
            resv: list[Any] | None = None
            settled_tokens = 0
            try:
                if self._tpm_limiter is not None:
                    resv = await self._tpm_limiter.acquire(min(max_tokens, 6000))
                resp = await self._client.post("chat/completions", json=payload)
                latency_ms = round((time.perf_counter() - started) * 1000.0, 2)

                if resp.status_code in (429, 500, 502, 503, 504):
                    last_err = f"HTTP {resp.status_code}: {resp.text[:300]}"
                    if attempt < self._max_retries:
                        await asyncio.sleep((2**attempt) + random.uniform(0.1, 0.5))
                        continue
                    return LLMCallResult(
                        requested_model=model,
                        response_model=None,
                        content=None,
                        reasoning_content=None,
                        has_reasoning=False,
                        finish_reason=None,
                        truncated=False,
                        prompt_tokens=None,
                        reasoning_tokens=None,
                        completion_tokens=None,
                        output_tokens=None,
                        total_tokens=None,
                        latency_ms=latency_ms,
                        timestamp_utc=ts,
                        request_params=req_params,
                        error=last_err,
                    )

                if resp.status_code >= 400:
                    return LLMCallResult(
                        requested_model=model,
                        response_model=None,
                        content=None,
                        reasoning_content=None,
                        has_reasoning=False,
                        finish_reason=None,
                        truncated=False,
                        prompt_tokens=None,
                        reasoning_tokens=None,
                        completion_tokens=None,
                        output_tokens=None,
                        total_tokens=None,
                        latency_ms=latency_ms,
                        timestamp_utc=ts,
                        request_params=req_params,
                        error=f"HTTP {resp.status_code}: {resp.text[:400]}",
                    )

                data = resp.json()
                choices = data.get("choices")
                if not isinstance(choices, list) or not choices:
                    raise ValueError("Response JSON has no choices")
                first = choices[0]
                msg = first.get("message") if isinstance(first, dict) else None
                if not isinstance(msg, dict):
                    raise ValueError("Response choice missing message object")

                raw_content = _as_str(msg.get("content"))
                raw_reasoning = _as_str(msg.get("reasoning_content")) or _as_str(msg.get("reasoning"))
                finish_reason = _as_str(first.get("finish_reason"))

                usage = data.get("usage")
                usage_dict = usage if isinstance(usage, dict) else {}
                prompt_tokens = _as_int(usage_dict.get("prompt_tokens"))
                completion_tokens = _as_int(usage_dict.get("completion_tokens"))
                total_tokens = _as_int(usage_dict.get("total_tokens"))
                settled_tokens = total_tokens or ((prompt_tokens or 0) + (completion_tokens or 0))
                reasoning_tokens = _extract_reasoning_tokens(usage_dict)
                if (
                    completion_tokens is not None
                    and reasoning_tokens is not None
                    and completion_tokens >= reasoning_tokens
                ):
                    output_tokens = completion_tokens - reasoning_tokens
                else:
                    output_tokens = completion_tokens

                has_reasoning = bool(
                    (raw_reasoning is not None and raw_reasoning.strip())
                    or (reasoning_tokens is not None and reasoning_tokens > 0)
                )

                return LLMCallResult(
                    requested_model=model,
                    response_model=_as_str(data.get("model")),
                    content=raw_content,
                    reasoning_content=raw_reasoning,
                    has_reasoning=has_reasoning,
                    finish_reason=finish_reason,
                    truncated=(finish_reason == "length"),
                    prompt_tokens=prompt_tokens,
                    reasoning_tokens=reasoning_tokens,
                    completion_tokens=completion_tokens,
                    output_tokens=output_tokens,
                    total_tokens=total_tokens,
                    raw_usage=usage_dict,
                    latency_ms=latency_ms,
                    timestamp_utc=ts,
                    request_params=req_params,
                    error=None,
                )

            except (httpx.TimeoutException, httpx.TransportError) as exc:
                latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
                last_err = f"{type(exc).__name__}: {exc}"
                if attempt < self._max_retries:
                    await asyncio.sleep((2**attempt) + random.uniform(0.1, 0.5))
                    continue
                return LLMCallResult(
                    requested_model=model,
                    response_model=None,
                    content=None,
                    reasoning_content=None,
                    has_reasoning=False,
                    finish_reason=None,
                    truncated=False,
                    prompt_tokens=None,
                    reasoning_tokens=None,
                    completion_tokens=None,
                    output_tokens=None,
                    total_tokens=None,
                    latency_ms=latency_ms,
                    timestamp_utc=ts,
                    request_params=req_params,
                    error=last_err,
                )
            except Exception as exc:
                latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
                return LLMCallResult(
                    requested_model=model,
                    response_model=None,
                    content=None,
                    reasoning_content=None,
                    has_reasoning=False,
                    finish_reason=None,
                    truncated=False,
                    prompt_tokens=None,
                    reasoning_tokens=None,
                    completion_tokens=None,
                    output_tokens=None,
                    total_tokens=None,
                    latency_ms=latency_ms,
                    timestamp_utc=ts,
                    request_params=req_params,
                    error=f"{type(exc).__name__}: {exc}",
                )
            finally:
                if self._tpm_limiter is not None and resv is not None:
                    await self._tpm_limiter.settle(resv, settled_tokens)

        return LLMCallResult(
            requested_model=model,
            response_model=None,
            content=None,
            reasoning_content=None,
            has_reasoning=False,
            finish_reason=None,
            truncated=False,
            prompt_tokens=None,
            reasoning_tokens=None,
            completion_tokens=None,
            output_tokens=None,
            total_tokens=None,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            request_params=req_params,
            error=last_err or "Unknown error",
        )
