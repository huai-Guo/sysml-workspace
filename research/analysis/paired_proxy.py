"""Offline two-reader crossover for the locked eight-case R2 development panel.

'prepare' exposes only numbered messages to isolated proxy readers. 'score'
reconstructs and verifies those prompts, then consumes the frozen answers once.
The off-diagonal cells are fixed-answer processor tests, never new model runs.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from dataclasses import replace
from pathlib import Path

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.c2_preflight_audit import ScriptedMockLLMClient
from research.analysis.paired_pilot_plan import (
    ARCHIVE,
    EXPECTED,
    PRESETS,
    STRATA,
    TOOLING,
    P,
    ThesisAgentConfig,
    cohort,
    digest,
    requirements,
    resolve_model_temperature,
    run_thesis_agent_sample,
)
from research.analysis.stage4_ablation import _messages_sha256, _PromptCaptureClient
from research.eval.prompts import extract_sysml_source
from research.thesis_agent.pilot_runtime import compile_pinned

PLAN = P / "semantic_gate/PILOT_PLAN.json"
RESULTS = P / "proxy_r2"
READERS = ("north", "south")


def schedule(rows):
    """Block by route and source model. Both readers see the same item order."""
    models = sorted({r["model"] for r in rows}, key=lambda m: digest("proxy-v1|" + m))
    table = {(r["model"], r["route"]): r for r in rows}
    if (
        len(rows) != 8
        or len(models) != 4
        or len(table) != 8
        or len({r["sample"] for r in rows}) != 8
    ):
        raise ValueError("Invalid proxy panel")
    for i, model in enumerate(models):
        for j, route in enumerate(STRATA):
            yield f"{2 * i + j + 1:02d}", table[model, route], (i + j) % 2


def render(messages):
    return "\n\n".join(f"[{m['role']}]\n{m['content']}" for m in messages)


def starts(rows):
    wanted = {(r["model"], r["sample"]) for r in rows}
    sources = {}
    for arm, record in cohort(ARCHIVE):
        k = record["model"], record["sample_id"]
        if arm == "staged_unclustered" and k in wanted:
            if k in sources or record["agent_audit"]["round_audits"][0]["http_attempts"] != 1:
                raise ValueError("Invalid shared start")
            sources[k] = record["rounds"][0]["source"]
    return sources


async def run(row, preset, source, prompt, pilot, answer=None):
    cfg = replace(
        ThesisAgentConfig.from_ablation(preset), max_llm_calls=2, enable_semantic_polish=False
    )
    client = (
        _PromptCaptureClient() if answer is None else ScriptedMockLLMClient([{"content": answer}])
    )
    rec = await run_thesis_agent_sample(
        sample={"sample_id": row["sample"], "input": {"requirement_prompt": prompt}},
        model=row["model"],
        ref_model=None,
        validator=pilot,
        val_lock=asyncio.Lock(),
        temperature=resolve_model_temperature(row["model"]),
        client=client,
        config=cfg,
        initial_state={"source": source, "requests_used": 1},
    )
    if (
        len(client.calls) != 1
        or rec["rounds"][0]["source"] != source
        or digest(source) != row["start_sha256"]
    ):
        raise ValueError("Unexpected start or number of calls")
    messages = client.calls[0]["messages"]
    route = rec["agent_audit"]["round_audits"][1]["route"]
    if (
        route["route"] != row["route"]
        or route["selected_cards"] != row["cards"]
        or _messages_sha256(messages) != row["prompt_sha256"][preset]
    ):
        raise ValueError("Prompt or route drift")
    return render(messages), rec


async def execute(mode, folder):
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    if plan["archive"] != EXPECTED:
        raise ValueError("Archive mismatch")
    rows = plan["starts"]
    sources, prompts = starts(rows), requirements()
    if mode == "prepare":
        for name in READERS:
            (folder / name).mkdir(parents=True, exist_ok=False)
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    cells = []
    try:
        for number, row, swap in schedule(rows):
            src = sources[row["model"], row["sample"]]
            for i, name in enumerate(READERS):
                path = folder / name / number
                arm = PRESETS[i ^ swap]
                req = prompts[row["sample"]]
                if mode == "prepare":
                    msg, _ = await run(row, arm, src, req, pilot)
                    path.with_suffix(".txt").write_text(msg, encoding="utf-8")
                    print(number, name, arm, row["sample"], len(msg), flush=True)
                    continue
                answer = path.with_suffix(".reply").read_bytes().decode("utf-8")
                for processor in (arm, PRESETS[1 - (i ^ swap)]):
                    msg, rec = await run(row, processor, src, req, pilot, answer)
                    if arm == processor and msg != path.with_suffix(".txt").read_text(
                        encoding="utf-8"
                    ):
                        raise ValueError("Reader prompt mismatch")
                    cell = summarize(rec, row, number, name, arm, processor, answer)
                    cells.append(cell)
                    if mode == "score":
                        local = folder / "audit"
                        local.mkdir(exist_ok=True)
                        (local / f"{number}-{name}-{processor}.json").write_text(
                            json.dumps(rec["agent_audit"]["round_audits"], ensure_ascii=False),
                            encoding="utf-8",
                        )
    finally:
        await pilot.aclose()
    return cells


def summarize(rec, row, number, reader, arm, processor, answer):
    from research.thesis_agent.diagnostics import diagnostic_identity_counter

    _, b = rec["agent_audit"]["round_audits"]
    before, retained = rec["rounds"]
    old = diagnostic_identity_counter(before["source"], before["diagnostics"])
    new = diagnostic_identity_counter(retained["source"], retained["diagnostics"])
    remaining_syntax = sum(v for k, v in new.items() if k[0] == "syntax")
    patch = b.get("patch_meta") or {}
    route = b["route"]
    ready = b["accepted"] and b["candidate_extracted_ok"] and not b["candidate_truncated"]
    cleared = remaining_syntax == 0 if row["route"] == STRATA[0] else not new
    return {
        "item": number,
        "sample": row["sample"],
        "route": row["route"],
        "reader": reader,
        "prompt": arm,
        "processor": processor,
        "matched": processor == arm,
        "response_sha256": digest(answer),
        "prompt_sha256": row["prompt_sha256"][arm],
        "initial_errors": sum(old.values()),
        "retained_errors": sum(new.values()),
        "new_errors": sum((new - old).values()),
        "syntax_remaining": remaining_syntax,
        "mechanical_target": bool(ready and cleared),
        "compiled": retained["valid"],
        "accepted": b["accepted"],
        "decision": b["decision_reason"],
        "patch_reason": patch.get("reason"),
        "boundary_checked": bool(patch.get("protected_bytes_verified")),
        "scope_enforced": bool((route.get("authorization_plan") or {}).get("scope_enforced")),
        "retained_sha256": digest(retained["source"]),
        "pre_repairs": len(b.get("pre_repair_ops") or []),
    }


async def raw(folder):
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    output = []
    try:
        for number, row, swap in schedule(json.loads(PLAN.read_text(encoding="utf-8"))["starts"]):
            for i, reader in enumerate(READERS):
                path = folder / reader / (number + ".reply")
                answer = path.read_bytes().decode("utf-8")
                src, ok = extract_sysml_source(answer)
                if not ok:
                    raise ValueError("Not a complete file")
                r = await compile_pinned(pilot, src)
                named = {
                    e["qualified_name"]: e["kind"]
                    for e in (r.semantic_model or {}).get("entities", [])
                    if e["kind"] in ("ConstraintUsage", "AssertConstraintUsage")
                    and e.get("name")
                    and e.get("qualified_name")
                }
                output.append(
                    {
                        "item": number,
                        "reader": reader,
                        "sample": row["sample"],
                        "prompt": PRESETS[i ^ swap],
                        "sha256": digest(answer),
                        "raw_valid": r.valid,
                        "raw_errors": [d.message for d in r.diagnostics if d.severity == "error"],
                        "named_constraints": named,
                    }
                )
    finally:
        await pilot.aclose()
    return output


def validate_responses(folder):
    cells = json.loads((RESULTS / "CELLS.json").read_text(encoding="utf-8"))
    matched = [c for c in cells if c["matched"]]
    if len({(c["reader"], c["item"]) for c in matched}) != 16:
        raise ValueError("Incomplete locked panel")
    for c in matched:
        response = (folder / c["reader"] / (c["item"] + ".reply")).read_bytes().decode("utf-8")
        if digest(response) != c["response_sha256"]:
            raise ValueError("Frozen response mismatch")


async def main(mode, folder):
    if mode == "verify":
        validate_responses(folder)
    if mode != "raw":
        cells = await execute(mode, folder)
        if mode == "prepare":
            return
        if mode == "score":
            print(json.dumps(cells, sort_keys=True, indent=2, ensure_ascii=False))
            return
        if cells != json.loads((RESULTS / "CELLS.json").read_text(encoding="utf-8")):
            raise ValueError("Processor result drift")
    standalone = await raw(folder)
    if mode == "raw":
        print(json.dumps(standalone, sort_keys=True, indent=2, ensure_ascii=False))
    elif standalone != json.loads((RESULTS / "RAW.json").read_text(encoding="utf-8")):
        raise ValueError("Raw compile drift")
    else:
        print("Verified 16 proxy replies, 32 processor cells and 16 standalone compilations.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["prepare", "score", "raw", "verify"])
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    asyncio.run(main(args.mode, args.folder))
