"""Exercise all three prompts on historical development starts. No model or held-out access."""
import asyncio
from collections import Counter
import hashlib
import json
import tarfile

from research.analysis import rq1_isolation  # noqa: F401
from research.analysis.run_stage_c_controls import (
    REPO_ROOT, _load_dev_diag_samples, h2a_conditions, verify_h2a_pairs,
)
from research.eval.llm_client import LLMCallResult
from research.thesis_agent.agent import run_thesis_agent_sample
from research.thesis_agent.patch_engine import verify_candidate_boundaries
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned
from sysml_workspace.parser import PilotSubprocessValidator


class Capture:
    """Stop at the transport boundary. Return no candidate or quality score."""
    async def chat(self, *, messages, model, **kwargs):
        self.messages = messages
        return LLMCallResult(requested_model=model, response_model=None, content=None,
                             reasoning_content=None, has_reasoning=False, finish_reason=None,
                             truncated=False, prompt_tokens=None, reasoning_tokens=None,
                             completion_tokens=None, output_tokens=None, total_tokens=None,
                             error="offline_capture", http_attempts=0)


class FrozenPilot:
    def __init__(self, source, result):
        self.source, self.result = source, result

    async def validate(self, source):
        if source != self.source:
            raise ValueError("Preflight must not generate new candidates")
        return self.result


def archived_starts():
    directory = REPO_ROOT / "research/results/archives"
    archive = directory / "stage_c_controls_raw.tar.xz"
    digest = json.loads((directory / "ARCHIVE_MANIFEST.json").read_text())[archive.name]["sha256"]
    if hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
        raise ValueError("Archive checksum mismatch")
    with tarfile.open(archive, "r|xz") as tar:
        for member in tar:
            if member.name.endswith("/shared_path_c_states.jsonl") and "/h2a_patch_protocol/" in member.name:
                for line in tar.extractfile(member):
                    yield json.loads(line)


async def main():
    samples = {s["sample_id"]: s for s in _load_dev_diag_samples()}
    seen = set()
    counts = Counter()
    pilot = PilotSubprocessValidator(tooling_dir=TOOLING, use_daemon=True, timeout_seconds=90)
    try:
        await pilot.warmup()
        for start in archived_starts():
            model, sid, src = start["model"], start["sample_id"], start["source"]
            if (model, sid) in seen or hashlib.sha256(src.encode()).hexdigest() != start["source_sha256"]:
                raise ValueError("Duplicate or altered start")
            seen.add((model, sid))
            frozen = FrozenPilot(src, await compile_pinned(pilot, src))
            arms, prompts = {}, {}
            for name, cfg in h2a_conditions().items():
                capture = Capture()
                row = await run_thesis_agent_sample(
                    sample=samples[sid], ref_model={}, model=model, client=capture,
                    validator=frozen, val_lock=asyncio.Lock(), config=cfg, initial_state=start)
                arms[name] = {sid: row}
                prompts[name] = capture.messages
                route = row["agent_audit"]["round_audits"][1]["route"]
                if not verify_candidate_boundaries(src, src, route["authorization_plan"])[0]:
                    raise ValueError(f"Unchanged source rejected: {model} {sid}")
            verify_h2a_pairs({sid: start}, arms)
            if (prompts["whole_file"][0] != prompts["whole_file_basic"][0]
                    or prompts["whole_file"][1] != prompts["block_patch"][1]
                    or prompts["whole_file"][0] == prompts["block_patch"][0]):
                raise ValueError(f"Prompt mismatch: {model} {sid}")
            counts[model] += 1
    finally:
        await pilot.aclose()
    if len(seen) != 66:
        raise ValueError("Historical development cohort incomplete")
    print(json.dumps(dict(starts=len(seen), distinct_requirements=len({s for _, s in seen}),
                          prompts=3*len(seen), by_model=counts, external_requests=0), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
