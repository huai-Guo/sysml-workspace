"""
Shared Modeling Service encapsulating both the legacy LangGraph workflow (`build_sysml_graph`)
and the research-validated `ThesisAgent` strategy (`controlled_v2_unclustered`) behind a
single deterministic contract for CLI, LocalExecutor, and Queue Worker entrypoints.

Design boundaries (RESEARCH_PLAN.md D / Chapter 7):
  - Evaluation reference models NEVER enter this service (strictly research-side only).
  - Legacy `build_sysml_graph` remains intact as `"legacy_graph"` control.
  - Supports optimistic version-conflict detection (`expected_base_version_sha256`),
    cooperative cancellation (`cancel_event`), deadline timeout (`timeout_seconds`),
    rollback preservation of valid retained artifacts, and native SVG diagram refresh.
"""
from __future__ import annotations

import asyncio
import hashlib
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from sysml_workspace.agent.models import ModelGateway, ModelMessage, ModelRequest
from sysml_workspace.agent.models.errors import ModelGatewayError, ModelTimeoutError
from sysml_workspace.agent.workflow import build_sysml_graph
from sysml_workspace.diagram.svg import RenderRequest, SemanticModel, render_svg
from sysml_workspace.parser import SysMLValidator, SysMLValidatorError

StrategyName = Literal["legacy_graph", "thesis_agent_v2"]
TaskKind = Literal["generate", "revise", "repair", "validate"]


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class ModelingServiceInput:
    """Unified input contract shared by CLI, LocalExecutor, and Queue Worker (zero ref_model)."""

    task_type: TaskKind
    requirement: str = ""
    base_sysml: str = ""
    strategy: StrategyName = "legacy_graph"
    config_preset: str = "controlled_v2_unclustered"
    max_requests: int = 4
    timeout_seconds: float = 180.0
    model_name: str = "configured-gateway-model"
    expected_base_version_sha256: str | None = None
    render_diagram: bool = False
    root_id: str | None = None
    entrypoint: str = "service"


@dataclass(slots=True)
class ModelingServiceOutput:
    """Unified output contract returning retained draft, first-valid draft, decisions, and evidence."""

    entrypoint: str
    strategy_used: str
    run_status: str
    valid: bool
    retained_source: str
    retained_sha256: str
    first_valid_source: str | None
    first_valid_sha256: str | None
    diagnostics: list[dict[str, Any]] = field(default_factory=list)
    decision_sequence: list[dict[str, Any]] = field(default_factory=list)
    semantic_evidence: dict[str, Any] = field(default_factory=dict)
    stop_reason: str = ""
    request_count: int = 0
    diagram: dict[str, Any] | None = None
    error_code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class _GatewayToEvalClientAdapter:
    """Bridges production `ModelGateway` to `ThesisAgent`'s async chat interface with budget & cancel checks."""

    def __init__(
        self,
        gateway: ModelGateway,
        *,
        cancel_event: asyncio.Event | None = None,
    ) -> None:
        self._gateway = gateway
        self._cancel_event = cancel_event

    async def chat(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.0,
        max_tokens: int = 65536,
        seed: int | None = 42,
        budget: Any = None,
        **kwargs: Any,
    ) -> Any:
        from research.eval.llm_client import LLMCallResult

        if self._cancel_event is not None and self._cancel_event.is_set():
            raise asyncio.CancelledError("Modeling request cancelled before outbound call.")

        if budget is not None:
            if budget.remaining <= 0:
                return LLMCallResult(
                    requested_model=model,
                    response_model=model,
                    content="",
                    reasoning_content="",
                    has_reasoning=False,
                    finish_reason="budget_exhausted",
                    truncated=False,
                    prompt_tokens=0,
                    reasoning_tokens=0,
                    completion_tokens=0,
                    output_tokens=0,
                    total_tokens=0,
                    latency_ms=0.0,
                    error="RequestBudgetExhausted",
                    http_attempts=0,
                    request_params={"temperature": temperature, "max_tokens": max_tokens, "seed": seed},
                )
            budget.consume(kind="shared_service_gateway", model=model)

        req_msgs = tuple(
            ModelMessage(role=m["role"], content=m["content"])  # type: ignore[arg-type]
            for m in messages
            if str(m.get("content", "")).strip()
        )
        req = ModelRequest(
            messages=req_msgs,
            max_output_tokens=max_tokens,
            temperature=temperature,
            metadata={"source": "shared_modeling_service"},
        )
        resp = await self._gateway.generate(req)
        if self._cancel_event is not None and self._cancel_event.is_set():
            raise asyncio.CancelledError("Modeling request cancelled after outbound call.")

        return LLMCallResult(
            requested_model=model,
            response_model=resp.model,
            content=resp.text,
            reasoning_content="",
            has_reasoning=False,
            finish_reason=resp.finish_reason or "stop",
            truncated=(resp.finish_reason == "length"),
            prompt_tokens=resp.usage.input_tokens or 0,
            reasoning_tokens=0,
            completion_tokens=resp.usage.output_tokens or 0,
            output_tokens=resp.usage.output_tokens or 0,
            total_tokens=resp.usage.total_tokens or ((resp.usage.input_tokens or 0) + (resp.usage.output_tokens or 0)),
            latency_ms=0.0,
            error=None,
            http_attempts=1,
            request_params={"temperature": temperature, "max_tokens": max_tokens, "seed": seed},
        )


def _render_diagram_if_requested(
    *,
    render_diagram: bool,
    semantic_model: dict[str, Any] | None,
    source: str,
    root_id: str | None,
) -> dict[str, Any] | None:
    if not render_diagram or not semantic_model:
        return None
    sem_obj = SemanticModel.model_validate(semantic_model)
    req = RenderRequest(
        source_sha256=_sha256_text(source),
        semantic_model=sem_obj,
        root_id=root_id,
    )
    rendered = render_svg(req)
    return rendered.model_dump() if hasattr(rendered, "model_dump") else dict(rendered)


class SharedModelingService:
    """Single shared execution service for CLI, LocalExecutor, and Queue Worker."""

    def __init__(self, *, validator: SysMLValidator) -> None:
        self._validator = validator
        self._val_lock = asyncio.Lock()

    async def execute(
        self,
        inp: ModelingServiceInput,
        *,
        model_gateway: ModelGateway | None = None,
        cancel_event: asyncio.Event | None = None,
    ) -> ModelingServiceOutput:
        # 1. Optimistic version conflict guard (zero LLM calls!)
        if inp.expected_base_version_sha256 is not None:
            actual_base_sha = _sha256_text(inp.base_sysml)
            if actual_base_sha != inp.expected_base_version_sha256:
                return ModelingServiceOutput(
                    entrypoint=inp.entrypoint,
                    strategy_used=inp.strategy,
                    run_status="version_conflict",
                    valid=False,
                    retained_source=inp.base_sysml,
                    retained_sha256=actual_base_sha,
                    first_valid_source=None,
                    first_valid_sha256=None,
                    stop_reason="version_conflict",
                    request_count=0,
                    error_code="version_conflict",
                )

        # 2. Pre-flight cancellation check
        if cancel_event is not None and cancel_event.is_set():
            return ModelingServiceOutput(
                entrypoint=inp.entrypoint,
                strategy_used=inp.strategy,
                run_status="cancelled",
                valid=False,
                retained_source=inp.base_sysml,
                retained_sha256=_sha256_text(inp.base_sysml),
                first_valid_source=None,
                first_valid_sha256=None,
                stop_reason="cancelled",
                request_count=0,
                error_code="cancelled",
            )

        # 3. Pure validation task
        if inp.task_type == "validate" or model_gateway is None:
            try:
                async with asyncio.timeout(inp.timeout_seconds):
                    val = await self._validator.validate(inp.base_sysml)
            except TimeoutError:
                return ModelingServiceOutput(
                    entrypoint=inp.entrypoint,
                    strategy_used=inp.strategy,
                    run_status="timeout",
                    valid=False,
                    retained_source=inp.base_sysml,
                    retained_sha256=_sha256_text(inp.base_sysml),
                    first_valid_source=None,
                    first_valid_sha256=None,
                    stop_reason="timeout",
                    request_count=0,
                    error_code="timeout",
                )
            diags = [
                {
                    "severity": d.severity,
                    "kind": d.kind,
                    "message": d.message,
                    "line": d.line,
                    "column": d.column,
                }
                for d in val.diagnostics
            ]
            diag_svg = _render_diagram_if_requested(
                render_diagram=inp.render_diagram,
                semantic_model=val.semantic_model,
                source=inp.base_sysml,
                root_id=inp.root_id,
            )
            sha = _sha256_text(inp.base_sysml)
            return ModelingServiceOutput(
                entrypoint=inp.entrypoint,
                strategy_used=inp.strategy,
                run_status="succeeded" if val.valid else "invalid",
                valid=val.valid,
                retained_source=inp.base_sysml,
                retained_sha256=sha,
                first_valid_source=inp.base_sysml if val.valid else None,
                first_valid_sha256=sha if val.valid else None,
                diagnostics=diags,
                decision_sequence=[{"round": 1, "accepted": True, "reason": "validate_only"}],
                semantic_evidence={"semantic_model": val.semantic_model},
                stop_reason="validated" if val.valid else "validation_failed",
                request_count=0,
                diagram=diag_svg,
            )

        # 4. Dispatch strategy under unified timeout + cancellation protection
        try:
            async with asyncio.timeout(inp.timeout_seconds):
                if inp.strategy == "legacy_graph":
                    return await self._run_legacy_graph(inp, model_gateway)
                if inp.strategy == "thesis_agent_v2":
                    return await self._run_thesis_agent_v2(inp, model_gateway, cancel_event=cancel_event)
                raise ValueError(f"Unsupported strategy: {inp.strategy!r}")
        except (TimeoutError, ModelTimeoutError):
            return ModelingServiceOutput(
                entrypoint=inp.entrypoint,
                strategy_used=inp.strategy,
                run_status="timeout",
                valid=False,
                retained_source=inp.base_sysml,
                retained_sha256=_sha256_text(inp.base_sysml),
                first_valid_source=None,
                first_valid_sha256=None,
                stop_reason="timeout",
                request_count=0,
                error_code="timeout",
            )
        except asyncio.CancelledError:
            return ModelingServiceOutput(
                entrypoint=inp.entrypoint,
                strategy_used=inp.strategy,
                run_status="cancelled",
                valid=False,
                retained_source=inp.base_sysml,
                retained_sha256=_sha256_text(inp.base_sysml),
                first_valid_source=None,
                first_valid_sha256=None,
                stop_reason="cancelled",
                request_count=0,
                error_code="cancelled",
            )
        except (ModelGatewayError, SysMLValidatorError) as exc:
            return ModelingServiceOutput(
                entrypoint=inp.entrypoint,
                strategy_used=inp.strategy,
                run_status="model_error" if isinstance(exc, ModelGatewayError) else "tool_error",
                valid=False,
                retained_source=inp.base_sysml,
                retained_sha256=_sha256_text(inp.base_sysml),
                first_valid_source=None,
                first_valid_sha256=None,
                stop_reason=type(exc).__name__,
                request_count=0,
                error_code=type(exc).__name__,
            )

    async def _run_legacy_graph(
        self,
        inp: ModelingServiceInput,
        model_gateway: ModelGateway,
    ) -> ModelingServiceOutput:
        class _CountingGateway(ModelGateway):
            def __init__(self, inner: ModelGateway) -> None:
                self._inner = inner
                self.count = 0

            async def generate(self, request: ModelRequest):
                self.count += 1
                return await self._inner.generate(request)

        counted = _CountingGateway(model_gateway)
        max_repairs = max(0, inp.max_requests - 1)
        graph = build_sysml_graph(
            model_gateway=counted,
            validator=self._validator,
            default_max_repair_count=max_repairs,
            default_run_timeout_seconds=inp.timeout_seconds,
        )
        state = await graph.ainvoke(
            {
                "task_type": inp.task_type,
                "request": inp.requirement,
                "sysml_source": inp.base_sysml,
                "max_repair_count": max_repairs,
                "run_timeout_seconds": inp.timeout_seconds,
            }
        )
        src = str(state.get("sysml_source") or "")
        sha = _sha256_text(src)
        is_valid = bool(state.get("valid", False))
        sem_model = state.get("semantic_model")
        cands = list(state.get("candidates") or [])
        decisions = [
            {"round": idx + 1, "accepted": True, "reason": str(c.get("status", "candidate"))}
            for idx, c in enumerate(cands)
        ] or [{"round": 1, "accepted": is_valid, "reason": str(state.get("run_status") or "completed")}]
        diagram = _render_diagram_if_requested(
            render_diagram=inp.render_diagram,
            semantic_model=sem_model,
            source=src,
            root_id=inp.root_id,
        )
        return ModelingServiceOutput(
            entrypoint=inp.entrypoint,
            strategy_used="legacy_graph",
            run_status=str(state.get("run_status") or ("succeeded" if is_valid else "invalid")),
            valid=is_valid,
            retained_source=src,
            retained_sha256=sha,
            first_valid_source=src if is_valid else None,
            first_valid_sha256=sha if is_valid else None,
            diagnostics=list(state.get("diagnostics") or []),
            decision_sequence=decisions,
            semantic_evidence={"semantic_model": sem_model},
            stop_reason=str(state.get("run_status") or "completed"),
            request_count=counted.count,
            diagram=diagram,
            error_code=state.get("error_message"),
        )

    async def _run_thesis_agent_v2(
        self,
        inp: ModelingServiceInput,
        model_gateway: ModelGateway,
        *,
        cancel_event: asyncio.Event | None = None,
    ) -> ModelingServiceOutput:
        from research.thesis_agent.agent import run_thesis_agent_sample
        from research.thesis_agent.config import ThesisAgentConfig

        cfg = ThesisAgentConfig.from_ablation(inp.config_preset)
        if inp.max_requests != cfg.max_llm_calls:
            cfg = ThesisAgentConfig(**{**cfg.to_dict(), "max_llm_calls": inp.max_requests})

        sample: dict[str, Any] = {
            "sample_id": f"service_{inp.entrypoint}",
            "task_type": inp.task_type,
            "input": {
                "requirement_prompt": inp.requirement,
                **({"base_sysml": inp.base_sysml} if inp.base_sysml else {}),
            },
            "metadata": {"entrypoint": inp.entrypoint, "strategy": inp.strategy},
            "provenance": {"relative_path": f"runtime/{inp.entrypoint}"},
        }
        client = _GatewayToEvalClientAdapter(model_gateway, cancel_event=cancel_event)
        rec = await run_thesis_agent_sample(
            sample=sample,
            ref_model=None,  # Evaluation reference models strictly stay on research side!
            model=inp.model_name,
            client=client,
            validator=self._validator,  # type: ignore[arg-type]
            val_lock=self._val_lock,
            config=cfg,
            temperature=0.0,
            max_tokens=65536,
            seed=42,
        )

        rounds = list(rec.get("rounds") or [])
        final_rd = rounds[-1] if rounds else {}
        retained_src = str(final_rd.get("source") or inp.base_sysml)
        retained_sha = _sha256_text(retained_src)

        first_valid_round = rec.get("first_valid_round")
        first_valid_src = None
        first_valid_sha = None
        if isinstance(first_valid_round, int):
            for rd in rounds:
                if rd.get("round") == first_valid_round and rd.get("valid"):
                    first_valid_src = str(rd.get("source") or "")
                    first_valid_sha = _sha256_text(first_valid_src)
                    break

        audit = rec.get("agent_audit") or {}
        decisions = [
            {
                "round": ra.get("round"),
                "accepted": bool(ra.get("accepted")),
                "reason": str(ra.get("decision_reason") or ""),
                "route": (ra.get("route") or {}).get("route", ""),
            }
            for ra in (audit.get("round_audits") or [])
        ]
        last_ra = (audit.get("round_audits") or [{}])[-1]
        sem_model = final_rd.get("semantic_model")
        diagram = _render_diagram_if_requested(
            render_diagram=inp.render_diagram,
            semantic_model=sem_model,
            source=retained_src,
            root_id=inp.root_id,
        )
        is_valid = bool(rec.get("valid"))
        return ModelingServiceOutput(
            entrypoint=inp.entrypoint,
            strategy_used=f"thesis_agent_v2:{inp.config_preset}",
            run_status="succeeded" if is_valid else "invalid",
            valid=is_valid,
            retained_source=retained_src,
            retained_sha256=retained_sha,
            first_valid_source=first_valid_src,
            first_valid_sha256=first_valid_sha,
            diagnostics=list(final_rd.get("diagnostics") or []),
            decision_sequence=decisions,
            semantic_evidence={
                "obligations": last_ra.get("obligations") or [],
                "audit_findings": last_ra.get("audit_findings") or [],
                "semantic_model": sem_model,
            },
            stop_reason=str(audit.get("stop_reason") or ""),
            request_count=int(audit.get("llm_http_attempts_total") or 0),
            diagram=diagram,
            error_code=rec.get("api_error"),
        )
