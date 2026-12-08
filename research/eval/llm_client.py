"""
Unified async OpenAI-compatible client for evaluating thinking-enabled models
(dashscope/deepseek-v4.1-flash, qwen4-max, zhipu/glm-5.4) with identical hyperparameter specs.
"""
from __future__ import annotations

import asyncio
import json
import os
import random
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV_PATH = REPO_ROOT / "backend" / ".env"

EVAL_MODELS: tuple[str, ...] = (
    "dashscope/deepseek-v4.1-flash",
    "qwen4-max",
    "zhipu/glm-5.4",
    "moonshot/kimi-k3.1-pro",
    "doubao-seed-2.1-pro",
    "MiniMax-M3.1-Flash",
    "hy4",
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
class RequestBudget:
    """Strict outbound HTTP request counter shared across generation, repair, retries, and fallbacks."""

    max_attempts: int = 4
    used_attempts: int = 0
    events: list[dict[str, Any]] = field(default_factory=list)

    @property
    def remaining(self) -> int:
        return max(0, self.max_attempts - self.used_attempts)

    def consume(self, *, kind: str, model: str) -> bool:
        if self.used_attempts >= self.max_attempts:
            return False
        self.used_attempts += 1
        self.events.append({"attempt": self.used_attempts, "kind": kind, "model": model})
        return True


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
    http_attempts: int = 0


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
        stream: bool = False,
        retry_backoff_seconds: float = 1.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not base_url or not api_key:
            cfg_url, cfg_key = load_api_config()
            base_url = base_url or cfg_url
            api_key = api_key or cfg_key
        self._max_retries = max_retries
        self._stream = stream
        self._retry_backoff_seconds = max(0.0, float(retry_backoff_seconds))
        self._tpm_limiter = SlidingWindowTPMLimiter(tpm_limit) if (tpm_limit and tpm_limit > 0) else None
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/") + "/",
            timeout=httpx.Timeout(timeout_seconds),
            headers={"Authorization": f"Bearer {api_key}"},
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    @staticmethod
    def _build_success_result(
        *,
        requested_model: str,
        response_model: str | None,
        raw_content: str | None,
        raw_reasoning: str | None,
        finish_reason: str | None,
        usage_dict: dict[str, Any],
        latency_ms: float,
        timestamp_utc: str,
        request_params: dict[str, Any],
    ) -> tuple[LLMCallResult, int]:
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
        return (
            LLMCallResult(
                requested_model=requested_model,
                response_model=response_model,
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
                timestamp_utc=timestamp_utc,
                request_params=request_params,
                error=None,
            ),
            settled_tokens,
        )

    @classmethod
    def _parse_non_stream_data(
        cls,
        *,
        data: dict[str, Any],
        requested_model: str,
        latency_ms: float,
        timestamp_utc: str,
        request_params: dict[str, Any],
    ) -> tuple[LLMCallResult, int]:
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
        return cls._build_success_result(
            requested_model=requested_model,
            response_model=_as_str(data.get("model")),
            raw_content=raw_content,
            raw_reasoning=raw_reasoning,
            finish_reason=finish_reason,
            usage_dict=usage_dict,
            latency_ms=latency_ms,
            timestamp_utc=timestamp_utc,
            request_params=request_params,
        )

    def _retry_delay(self, attempt: int) -> float:
        if self._retry_backoff_seconds <= 0.0:
            return 0.0
        return self._retry_backoff_seconds * ((2**attempt) + random.uniform(0.1, 0.5))

    @staticmethod
    def _error_result(
        *,
        model: str,
        req_params: dict[str, Any],
        error: str,
        latency_ms: float,
        ts: str,
        http_attempts: int,
    ) -> LLMCallResult:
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
            error=error,
            http_attempts=http_attempts,
        )

    async def chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.0,
        max_tokens: int = 65536,
        seed: int | None = 42,
        stream: bool | None = None,
        budget: RequestBudget | None = None,
    ) -> LLMCallResult:
        use_stream = self._stream if stream is None else stream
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
            "stream": use_stream,
            "thinking_mode": "default_enabled",
        }

        include_stream_options = True
        last_err: str | None = None
        http_attempts = 0
        for attempt in range(self._max_retries + 1):
            started = time.perf_counter()
            ts = datetime.now(timezone.utc).isoformat()
            resv: list[Any] | None = None
            settled_tokens = 0
            try:
                if self._tpm_limiter is not None:
                    resv = await self._tpm_limiter.acquire(min(max_tokens, 6000))

                if not use_stream:
                    if budget is not None and not budget.consume(
                        kind="chat_non_stream" if http_attempts == 0 else "chat_retry",
                        model=model,
                    ):
                        return self._error_result(
                            model=model,
                            req_params=req_params,
                            error=last_err or "request_budget_exhausted",
                            latency_ms=round((time.perf_counter() - started) * 1000.0, 2),
                            ts=ts,
                            http_attempts=http_attempts,
                        )
                    http_attempts += 1
                    resp = await self._client.post("chat/completions", json=payload)
                    latency_ms = round((time.perf_counter() - started) * 1000.0, 2)

                    if resp.status_code in (429, 500, 502, 503, 504, 529):
                        last_err = f"HTTP {resp.status_code}: {resp.text[:300]}"
                        if attempt < self._max_retries and (budget is None or budget.remaining > 0):
                            delay = self._retry_delay(attempt)
                            if delay > 0:
                                await asyncio.sleep(delay)
                            continue
                        return self._error_result(
                            model=model,
                            req_params=req_params,
                            error=last_err,
                            latency_ms=latency_ms,
                            ts=ts,
                            http_attempts=http_attempts,
                        )

                    if resp.status_code >= 400:
                        return self._error_result(
                            model=model,
                            req_params=req_params,
                            error=f"HTTP {resp.status_code}: {resp.text[:400]}",
                            latency_ms=latency_ms,
                            ts=ts,
                            http_attempts=http_attempts,
                        )

                    result, settled_tokens = self._parse_non_stream_data(
                        data=resp.json(),
                        requested_model=model,
                        latency_ms=latency_ms,
                        timestamp_utc=ts,
                        request_params=req_params,
                    )
                    result.http_attempts = http_attempts
                    return result

                retry_transient = False
                for _opt_try in range(2):
                    if budget is not None and not budget.consume(
                        kind=(
                            "chat_stream_fallback"
                            if _opt_try > 0
                            else ("chat_stream" if http_attempts == 0 else "chat_retry")
                        ),
                        model=model,
                    ):
                        return self._error_result(
                            model=model,
                            req_params=req_params,
                            error=last_err or "request_budget_exhausted",
                            latency_ms=round((time.perf_counter() - started) * 1000.0, 2),
                            ts=ts,
                            http_attempts=http_attempts,
                        )
                    http_attempts += 1
                    attempt_payload = dict(payload)
                    attempt_payload["stream"] = True
                    if include_stream_options:
                        attempt_payload["stream_options"] = {"include_usage": True}

                    async with self._client.stream("POST", "chat/completions", json=attempt_payload) as resp:
                        if resp.status_code in (429, 500, 502, 503, 504, 529):
                            err_body = (await resp.aread()).decode("utf-8", errors="replace")[:300]
                            latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
                            last_err = f"HTTP {resp.status_code}: {err_body}"
                            if attempt < self._max_retries and (budget is None or budget.remaining > 0):
                                retry_transient = True
                                break
                            return self._error_result(
                                model=model,
                                req_params=req_params,
                                error=last_err,
                                latency_ms=latency_ms,
                                ts=ts,
                                http_attempts=http_attempts,
                            )

                        if resp.status_code == 400:
                            err_body = (await resp.aread()).decode("utf-8", errors="replace")[:400]
                            if include_stream_options and "stream_options" in err_body.lower():
                                include_stream_options = False
                                last_err = f"HTTP 400: {err_body}"
                                if budget is None or budget.remaining > 0:
                                    continue
                                return self._error_result(
                                    model=model,
                                    req_params=req_params,
                                    error=last_err,
                                    latency_ms=round((time.perf_counter() - started) * 1000.0, 2),
                                    ts=ts,
                                    http_attempts=http_attempts,
                                )
                            latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
                            return self._error_result(
                                model=model,
                                req_params=req_params,
                                error=f"HTTP 400: {err_body}",
                                latency_ms=latency_ms,
                                ts=ts,
                                http_attempts=http_attempts,
                            )

                        if resp.status_code >= 400:
                            err_body = (await resp.aread()).decode("utf-8", errors="replace")[:400]
                            latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
                            return self._error_result(
                                model=model,
                                req_params=req_params,
                                error=f"HTTP {resp.status_code}: {err_body}",
                                latency_ms=latency_ms,
                                ts=ts,
                                http_attempts=http_attempts,
                            )

                        ctype = (resp.headers.get("content-type") or "").lower()
                        if "application/json" in ctype and "text/event-stream" not in ctype:
                            raw_bytes = await resp.aread()
                            latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
                            result, settled_tokens = self._parse_non_stream_data(
                                data=json.loads(raw_bytes.decode("utf-8", errors="replace")),
                                requested_model=model,
                                latency_ms=latency_ms,
                                timestamp_utc=ts,
                                request_params=req_params,
                            )
                            result.http_attempts = http_attempts
                            return result

                        response_model: str | None = None
                        finish_reason: str | None = None
                        usage_dict: dict[str, Any] = {}
                        content_parts: list[str] = []
                        reasoning_parts: list[str] = []
                        saw_choice = False

                        async for raw_line in resp.aiter_lines():
                            line = raw_line.strip()
                            if not line or line.startswith(":") or not line.startswith("data:"):
                                continue
                            data_str = line[5:].strip()
                            if not data_str:
                                continue
                            if data_str == "[DONE]":
                                break
                            chunk = json.loads(data_str)
                            if not isinstance(chunk, dict):
                                continue
                            response_model = _as_str(chunk.get("model")) or response_model
                            chunk_usage = chunk.get("usage")
                            if isinstance(chunk_usage, dict) and chunk_usage:
                                usage_dict = chunk_usage
                            choices = chunk.get("choices")
                            if isinstance(choices, list) and choices:
                                saw_choice = True
                                first = choices[0]
                                if isinstance(first, dict):
                                    fr = _as_str(first.get("finish_reason"))
                                    if fr:
                                        finish_reason = fr
                                    delta = first.get("delta")
                                    if not isinstance(delta, dict):
                                        delta = first.get("message")
                                    if isinstance(delta, dict):
                                        c = delta.get("content")
                                        if isinstance(c, str) and c:
                                            content_parts.append(c)
                                        r = delta.get("reasoning_content")
                                        if not isinstance(r, str):
                                            r = delta.get("reasoning")
                                        if isinstance(r, str) and r:
                                            reasoning_parts.append(r)

                        if not saw_choice and not usage_dict:
                            raise ValueError("Streaming response contained no choices or usage")

                        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
                        raw_content = "".join(content_parts) if (content_parts or saw_choice) else None
                        raw_reasoning = "".join(reasoning_parts) if reasoning_parts else None
                        result, settled_tokens = self._build_success_result(
                            requested_model=model,
                            response_model=response_model,
                            raw_content=raw_content,
                            raw_reasoning=raw_reasoning,
                            finish_reason=finish_reason,
                            usage_dict=usage_dict,
                            latency_ms=latency_ms,
                            timestamp_utc=ts,
                            request_params=req_params,
                        )
                        result.http_attempts = http_attempts
                        return result

                if retry_transient:
                    delay = self._retry_delay(attempt)
                    if delay > 0:
                        await asyncio.sleep(delay)
                    continue

            except (httpx.TimeoutException, httpx.TransportError) as exc:
                latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
                last_err = f"{type(exc).__name__}: {exc}"
                if attempt < self._max_retries and (budget is None or budget.remaining > 0):
                    delay = self._retry_delay(attempt)
                    if delay > 0:
                        await asyncio.sleep(delay)
                    continue
                return self._error_result(
                    model=model,
                    req_params=req_params,
                    error=last_err,
                    latency_ms=latency_ms,
                    ts=ts,
                    http_attempts=http_attempts,
                )
            except Exception as exc:
                latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
                return self._error_result(
                    model=model,
                    req_params=req_params,
                    error=f"{type(exc).__name__}: {exc}",
                    latency_ms=latency_ms,
                    ts=ts,
                    http_attempts=http_attempts,
                )
            finally:
                if self._tpm_limiter is not None and resv is not None:
                    await self._tpm_limiter.settle(resv, settled_tokens)

        return self._error_result(
            model=model,
            req_params=req_params,
            error=last_err or "Unknown error",
            latency_ms=0.0,
            ts=datetime.now(timezone.utc).isoformat(),
            http_attempts=http_attempts,
        )
