"""
Chapter 7 (D) Shared Modeling Service Parity & Resilience Verification Suite.

Replays identical fixed-response scripts on real OMG Pilot 0.63.1 across:
  1. Three entrypoints (CLI, LocalExecutor, Queue Worker) -> verifies identical
     retained_sha256, first_valid_sha256, decision_sequence, request_count, stop_reason.
  2. Legacy `build_sysml_graph` control strategy preserved intact.
  3. Resilience & UI checks:
     - timeout
     - cancellation
     - optimistic version conflict (0 LLM calls)
     - error rollback (D4 invalid candidate rejected; valid first draft retained)
     - SVG diagram refresh on compiled semantic model
"""
from __future__ import annotations

import asyncio
import hashlib
from pathlib import Path
from typing import Any

from sysml_workspace.agent.models import ModelGateway, ModelRequest, ModelResponse, ModelUsage
from sysml_workspace.agent.shared_service import (
    ModelingServiceInput,
    SharedModelingService,
)
from sysml_workspace.parser import PilotSubprocessValidator

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLING_DIR = REPO_ROOT / "backend/tooling/sysml-validator"

VALID_SYSML = """package DemoService {
    part def Engine;
    part engine1 : Engine;
}
"""

TEMPORAL_R1_VALID = """package DemoTemporal {
    occurrence def Occ {
        occurrence s;
        occurrence t;
    }
}
"""

TEMPORAL_R2_POLISHED = """package DemoTemporal {
    occurrence def Occ {
        snapshot s;
        timeslice t;
    }
}
"""

BROKEN_SYNTAX = """package DemoTemporal {
    occurrence def Occ {
        attribute broken : ;
    }
}
"""


class FixedReplayGateway(ModelGateway):
    """Deterministic scripted ModelGateway for cross-entrypoint replay parity testing."""

    def __init__(self, responses: list[str], *, delay_seconds: float = 0.0) -> None:
        self._responses = list(responses)
        self._delay = delay_seconds
        self.calls = 0

    async def generate(self, request: ModelRequest) -> ModelResponse:
        if self._delay > 0:
            await asyncio.sleep(self._delay)
        text = self._responses[min(self.calls, len(self._responses) - 1)]
        self.calls += 1
        return ModelResponse(
            text=text,
            provider="replay-mock",
            model="replay-v1",
            usage=ModelUsage(input_tokens=80, output_tokens=40, total_tokens=120),
            finish_reason="stop",
        )


def test_shared_service_cli_local_worker_replay_parity_and_diagram_refresh() -> None:
    async def _run() -> None:
        validator = PilotSubprocessValidator(tooling_dir=TOOLING_DIR)
        service = SharedModelingService(validator=validator)
        script = [
            f"```sysml\n{TEMPORAL_R1_VALID}\n```",
            f"```sysml\n{TEMPORAL_R2_POLISHED}\n```",
        ]
        try:
            outputs = {}
            for ep in ("cli", "local_executor", "queue_worker"):
                gw = FixedReplayGateway(script)
                out = await service.execute(
                    ModelingServiceInput(
                        task_type="generate",
                        requirement="Define package DemoTemporal with occurrence def Occ containing a snapshot s and a timeslice t.",
                        strategy="thesis_agent_v2",
                        config_preset="controlled_v2_unclustered",
                        max_requests=4,
                        render_diagram=(ep == "local_executor"),
                        entrypoint=ep,
                    ),
                    model_gateway=gw,
                )
                outputs[ep] = out

            # Exact parity across CLI, LocalExecutor, and Queue Worker
            ref = outputs["cli"]
            assert ref.valid is True
            assert ref.request_count == 2
            assert ref.first_valid_sha256 is not None
            assert ref.retained_sha256 != ref.first_valid_sha256  # polished improved!
            for ep in ("local_executor", "queue_worker"):
                cur = outputs[ep]
                assert cur.retained_sha256 == ref.retained_sha256
                assert cur.first_valid_sha256 == ref.first_valid_sha256
                assert cur.decision_sequence == ref.decision_sequence
                assert cur.request_count == ref.request_count
                assert cur.stop_reason == ref.stop_reason
                assert cur.valid == ref.valid

            # Verify SVG diagram refresh succeeded on valid semantic model
            diag = outputs["local_executor"].diagram
            assert diag is not None
            assert "<svg" in str(diag.get("svg", "")).lower()
        finally:
            await validator.aclose()

    asyncio.run(_run())


def test_shared_service_legacy_control_and_resilience_guards() -> None:
    async def _run() -> None:
        validator = PilotSubprocessValidator(tooling_dir=TOOLING_DIR)
        service = SharedModelingService(validator=validator)
        try:
            # 1. Legacy build_sysml_graph control remains intact
            gw_legacy = FixedReplayGateway([f"```sysml\n{VALID_SYSML}\n```"])
            out_legacy = await service.execute(
                ModelingServiceInput(
                    task_type="generate",
                    requirement="Define Engine.",
                    strategy="legacy_graph",
                    max_requests=4,
                    entrypoint="control",
                ),
                model_gateway=gw_legacy,
            )
            assert out_legacy.valid is True
            assert out_legacy.strategy_used == "legacy_graph"
            assert out_legacy.request_count == 1

            # 2. Version conflict guard (zero LLM calls!)
            gw_conflict = FixedReplayGateway([f"```sysml\n{VALID_SYSML}\n```"])
            out_conflict = await service.execute(
                ModelingServiceInput(
                    task_type="revise",
                    requirement="Update Engine.",
                    base_sysml=VALID_SYSML,
                    expected_base_version_sha256="0" * 64,
                    strategy="thesis_agent_v2",
                    entrypoint="worker",
                ),
                model_gateway=gw_conflict,
            )
            assert out_conflict.run_status == "version_conflict"
            assert out_conflict.request_count == 0
            assert gw_conflict.calls == 0

            # 3. Cooperative cancellation guard
            cancel_ev = asyncio.Event()
            cancel_ev.set()
            gw_cancel = FixedReplayGateway([f"```sysml\n{VALID_SYSML}\n```"])
            out_cancel = await service.execute(
                ModelingServiceInput(
                    task_type="generate",
                    requirement="Define Engine.",
                    strategy="thesis_agent_v2",
                    entrypoint="local_executor",
                ),
                model_gateway=gw_cancel,
                cancel_event=cancel_ev,
            )
            assert out_cancel.run_status == "cancelled"
            assert gw_cancel.calls == 0

            # 4. Timeout guard
            gw_slow = FixedReplayGateway([f"```sysml\n{VALID_SYSML}\n```"], delay_seconds=0.5)
            out_timeout = await service.execute(
                ModelingServiceInput(
                    task_type="generate",
                    requirement="Define Engine.",
                    strategy="thesis_agent_v2",
                    timeout_seconds=0.05,
                    entrypoint="worker",
                ),
                model_gateway=gw_slow,
            )
            assert out_timeout.run_status == "timeout"

            # 5. Error rollback on invalid D4 candidate (preserves valid R1 draft!)
            gw_rb = FixedReplayGateway([
                f"```sysml\n{TEMPORAL_R1_VALID}\n```",
                f"```sysml\n{BROKEN_SYNTAX}\n```",
            ])
            out_rb = await service.execute(
                ModelingServiceInput(
                    task_type="generate",
                    requirement="Define package DemoTemporal with occurrence def Occ containing a snapshot s and a timeslice t.",
                    strategy="thesis_agent_v2",
                    config_preset="controlled_v2_unclustered",
                    max_requests=4,
                    entrypoint="local_executor",
                ),
                model_gateway=gw_rb,
            )
            assert out_rb.valid is True
            assert out_rb.retained_sha256 == out_rb.first_valid_sha256
            assert out_rb.decision_sequence[1]["accepted"] is False
            assert out_rb.request_count == 2
        finally:
            await validator.aclose()

    asyncio.run(_run())
