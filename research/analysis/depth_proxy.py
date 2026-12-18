"""Ten-repair development branch, no change to the four-request study.

Each round comes from run_thesis_agent_sample with a local file client. Never
reuse a reply with another prompt. A pending request waits for an atomic rename.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from dataclasses import replace
from pathlib import Path

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.c2_preflight_audit import ScriptedMockLLMClient
from research.analysis.paired_pilot_plan import P, select
from research.analysis.paired_proxy import (
    PLAN,
    PRESETS,
    READERS,
    RESULTS,
    TOOLING,
    ThesisAgentConfig,
    digest,
    render,
    requirements,
    resolve_model_temperature,
    run_thesis_agent_sample,
    schedule,
    starts,
    validate_responses,
)
from research.analysis.stage4_ablation import _messages_sha256

LIMIT = 10


def save_once(path, text):
    if path.exists():
        if path.read_bytes() != text.encode():
            raise ValueError(f"Replay drift at {path.name}")
    else:
        tmp = path.with_suffix(".pending")
        tmp.write_bytes(text.encode())
        tmp.rename(path)


class FileClient:
    def __init__(self, root, number, first, locked, mode):
        self.root, self.number, self.first, self.locked, self.mode = (
            root,
            number,
            first,
            locked,
            mode,
        )
        self.trace = []
        self.expected = None

    async def chat(self, **kwargs):
        msgs = kwargs["messages"]
        n = len(self.trace) + 1
        if n > LIMIT:
            raise ValueError("Repair budget exceeded")
        key = f"{self.number}-{n:02d}"
        h = _messages_sha256(msgs)
        text = render(msgs)
        if n == 1 and self.expected and not h.startswith(self.expected):
            raise ValueError(f"First prompt changed for {key}")
        if n == 1 and self.first:
            if (
                h != self.locked["prompt_sha256"]
                or self.first.with_suffix(".txt").read_text(encoding="utf-8") != text
            ):
                raise ValueError("Pinned first repair prompt drift")
            answer = self.first.with_suffix(".reply").read_bytes().decode()
            if digest(answer) != self.locked["response_sha256"]:
                raise ValueError("Pinned first repair reply drift")
        else:
            prompt = self.root / (key + ".txt")
            reply = self.root / (key + ".reply")
            if self.mode == "live":
                if reply.exists() and not prompt.exists():
                    raise ValueError("Unpaired reply")
                save_once(prompt, text)
                while not reply.exists():
                    await asyncio.sleep(0.5)
            if prompt.read_bytes().decode() != text:
                raise ValueError("Wrong input for reply")
            answer = reply.read_bytes().decode()
        self.trace.append({"key": key, "prompt": h, "reply": digest(answer)})
        return await ScriptedMockLLMClient([{"content": answer}]).chat(**kwargs)


def compact(rec, client, row, reader, arm):
    events = []
    audits = rec["agent_audit"]["round_audits"]
    attempts = [a for a in audits if a.get("http_attempts") and a["round"] > 1]
    for link, a in zip(client.trace, attempts, strict=True):
        patch = a.get("patch_meta") or {}
        errors = [d for d in a.get("candidate_diagnostics", []) if d.get("severity") == "error"]
        events.append(
            {
                **link,
                "route": a["route"]["route"],
                "accepted": a["accepted"],
                "decision": a["decision_reason"],
                "candidate": a.get("candidate_sha256"),
                "kept": a["best_sha256"],
                "patch": patch.get("reason"),
                "candidate_errors": len(errors) if a.get("candidate_extracted_ok") else None,
                "valid": a["candidate_valid"],
                "repair": a["round"] - 1,
                "errors": [d["message"] for d in errors],
            }
        )
    if len(events) > LIMIT or rec["agent_audit"]["llm_http_attempts_total"] != len(events) + 1:
        raise ValueError("Synthetic budget accounting mismatch")
    return {
        "sample": row["sample"],
        "origin": row["model"],
        "reader": reader,
        "arm": arm,
        "start": rec["agent_audit"]["initial_state_sha256"],
        "events": events,
        "stop": rec["agent_audit"]["stop_reason"],
        "first_pass": rec["first_valid_round"] - 1 if rec["valid"] else None,
    }


def study_schedule(extension):
    locked = json.loads(PLAN.read_text(encoding="utf-8"))["starts"]
    if not extension:
        return list(schedule(locked))
    old = {r["sample"] for r in locked}
    data = json.loads((P / "next_stage_m2/stage4_prefix_audit_v2.json").read_text(encoding="utf-8"))
    rows = select([r for r in data["rows"][PRESETS[1]] if r["sample"] not in old])
    chosen = [
        {
            "model": r["model"],
            "sample": r["sample"],
            "route": r["cand_r2_route"],
            "start_sha256": r["init_sha256"],
            "prefixes": dict(
                zip(PRESETS, (r["base_prompt_sha256"], r["cand_prompt_sha256"]), strict=True)
            ),
        }
        for r in rows
    ]
    return [(f"{int(n) + 8:02d}", r, 1 - swap) for n, r, swap in schedule(chosen)]


async def study(panel, out, mode, extension=False):
    if panel and extension:
        raise ValueError("The extra panel requires fresh first replies")
    order = study_schedule(extension)
    plan = [r for _, r, _ in order]
    frozen = {}
    if panel:
        validate_responses(panel)
        frozen = {
            (c["item"], c["reader"]): c
            for c in json.loads((RESULTS / "CELLS.json").read_text(encoding="utf-8"))
            if c["matched"]
        }
    sources = starts(plan)
    prompts = requirements()
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    lock = asyncio.Lock()

    async def reader_task(index, name):
        root = out / name
        if mode == "live":
            root.mkdir(exist_ok=True, parents=True)
        summaries = []
        for number, row, swap in order:
            arm = PRESETS[index ^ swap]
            src = sources[row["model"], row["sample"]]
            if not digest(src).startswith(row["start_sha256"]):
                raise ValueError("Changed start")
            pinned = frozen.get((number, name))
            client = FileClient(
                root, number, panel / name / number if panel else None, pinned, mode
            )
            client.expected = row.get("prefixes", row.get("prompt_sha256"))[arm]
            cfg = replace(
                ThesisAgentConfig.from_ablation(arm),
                max_llm_calls=LIMIT + 1,
                enable_semantic_polish=False,
            )
            rec = await run_thesis_agent_sample(
                sample={
                    "sample_id": row["sample"],
                    "input": {"requirement_prompt": prompts[row["sample"]]},
                },
                model=row["model"],
                ref_model=None,
                validator=pilot,
                val_lock=lock,
                client=client,
                temperature=resolve_model_temperature(row["model"]),
                config=cfg,
                initial_state={"source": src, "requests_used": 1},
            )
            item = compact(rec, client, row, name, arm)
            if pinned and (
                arm != pinned["processor"] or item["events"][0]["kept"] != pinned["retained_sha256"]
            ):
                raise ValueError("Changed first decision")
            summaries.append(item)
            if mode == "live":
                print(number, name, item["first_pass"], item["stop"], len(client.trace), flush=True)
                (out / f"{number}-{name}.audit").write_text(
                    json.dumps(rec["agent_audit"]["round_audits"], ensure_ascii=False),
                    encoding="utf-8",
                )
        if mode == "live":
            save_once(root / "DONE", "done")
        return summaries

    try:
        runs = await asyncio.gather(*(reader_task(i, r) for i, r in enumerate(READERS)))
    finally:
        await pilot.aclose()
    records = [r for run in runs for r in run]
    text = json.dumps(records, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if mode == "verify" and not (out / "trace.json").is_file():
        raise ValueError("Missing locked trace")
    save_once(out / "trace.json", text)
    print(
        "Verified", len(records), "trajectories", sum(len(r["events"]) for r in records), "repairs"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("live", "verify"))
    p.add_argument("out", type=Path)
    p.add_argument(
        "--panel", type=Path, help="Optional frozen first replies. Omit for a fresh executor."
    )
    p.add_argument("--extension", action="store_true")
    args = p.parse_args()
    asyncio.run(study(args.panel, args.out, args.mode, args.extension))
