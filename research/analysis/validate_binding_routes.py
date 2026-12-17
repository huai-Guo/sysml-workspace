"""Validate early exits on original routes and check a separate terminal-failure cohort."""

import argparse
import asyncio
import json
import tarfile
from collections import Counter
from dataclasses import replace
from pathlib import Path

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.c2_preflight_audit import ScriptedMockLLMClient
from research.analysis.evaluate_binding_repair import ARCHIVE, EXPECTED, sha, summarize
from research.analysis.replay_fidelity import verify
from research.analysis.review_joint_bank import requirements
from research.analysis.review_joint_candidates import (
    ARCHIVE as CONTROL,
)
from research.analysis.review_joint_candidates import (
    EXPECTED as CONTROL_HASH,
)
from research.thesis_agent.agent import run_thesis_agent_sample
from research.thesis_agent.binding_repair import CODE, CONNECTOR
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.fidelity_graph import project
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned


def records(path):
    with tarfile.open(path, "r|xz") as stream:
        for member in stream:
            if member.name.endswith("/thesis_agent.jsonl"):
                for line in stream.extractfile(member):
                    yield member.name.split("/")[2], json.loads(line)


def connections(result, source):
    """Keep all observed usage paths, not just the links fixed by the agent."""
    if not result.valid or result.source_sha256 != sha(source):
        raise ValueError("Independent validation failed")
    facts = project(result.semantic_model, source)
    return [
        {"kind": kind, "owner": owner, "name": name, "ends": ends, "line": line}
        for (kind, owner, name), rows in sorted(facts.rows.items())
        if kind
        in {
            "ConnectionUsage",
            "InterfaceUsage",
            "BindingConnectorAsUsage",
            "AllocationUsage",
            "FlowUsage",
        }
        for ends, line in rows
    ]


async def prefix(pilot, record, stop, prompt, active):
    steps = record["agent_audit"]["round_audits"][:stop]
    first, *tail = steps
    if any(a["route"]["route"] != "path_b_syntax_unblock" for a in tail):
        raise ValueError("Only archived full-source syntax replies can be replayed")
    script = [
        {
            "content": "```sysml\n" + a["raw_extracted_source"] + "\n```",
            "http_attempts": a["http_attempts"],
            "truncated": a["candidate_truncated"],
        }
        for a in tail
    ]
    client = ScriptedMockLLMClient(script)
    base = ThesisAgentConfig(**record["agent_audit"]["config"])
    budget = sum(a["http_attempts"] for a in steps)
    # Stop the control at the identical prefix. No post-divergence response is fed to either policy.
    cfg = replace(
        base,
        enable_binding_repair=active,
        max_llm_calls=base.max_llm_calls if active else budget,
    )
    rec = await run_thesis_agent_sample(
        sample={
            "sample_id": record["sample_id"],
            "input": {"requirement_prompt": prompt},
        },
        ref_model=None,
        model=record["model"],
        client=client,
        validator=pilot,
        val_lock=asyncio.Lock(),
        initial_state={
            "source": first["candidate_source"],
            "requests_used": first["http_attempts"],
        },
        config=cfg,
    )
    audit = rec["agent_audit"]
    if audit["initial_state_sha256"] != first["candidate_sha256"] or len(
        client.calls
    ) != len(script):
        raise ValueError("Shared start or prefix mismatch")
    for i, (actual, expected) in enumerate(
        zip(audit["round_audits"], steps, strict=True)
    ):
        if actual["route"]["route"] != expected["route"]["route"]:
            raise ValueError("Route diverged before repair")
        if (not active or i < stop - 1) and actual["best_sha256"] != expected[
            "best_sha256"
        ]:
            raise ValueError("Retained prefix mismatch")
    return rec


async def check_routes(pilot, inputs, prompts):
    passed = {
        (r["sample"], r["source_sha256"]): r["new"]["sha256"]
        for r in inputs["rows"]
        if r["new"]["valid"] and not r["base"]["valid"]
    }
    results = []
    for arm, r in records(ARCHIVE):
        sid = r["sample_id"]
        for a in r["agent_audit"]["round_audits"]:
            key = sid, a.get("candidate_sha256")
            if not a["accepted"] or key not in passed:
                continue
            stop = a["round"]
            off = await prefix(pilot, r, stop, prompts[sid], False)
            on = await prefix(pilot, r, stop, prompts[sid], True)
            if (
                off["valid"]
                or not on["valid"]
                or on["agent_audit"]["final_source_sha256"] != passed[key]
            ):
                raise ValueError(
                    "First-proposal improvement not replicated on actual route"
                )
            source = on["rounds"][-1]["source"]
            links = connections(await compile_pinned(pilot, source), source)
            results.append(
                {
                    "sample": sid,
                    "model": r["model"],
                    "arm": arm,
                    "replayed_valid_round": on["first_valid_round"],
                    "historical_valid_round": r["first_valid_round"],
                    "historical_final_valid": r["valid"],
                    "input": key[1],
                    "output": passed[key],
                    "links": links,
                }
            )
            break
    if set(passed) != {(row["sample"], row["input"]) for row in results}:
        raise ValueError("Missing trajectory confirmation")
    return results


def retained_input(record):
    """The final row reports retained code but possibly a rejected reply's LLM metadata."""
    audit = record["agent_audit"]
    retained = next(a for a in reversed(audit["round_audits"]) if a["accepted"])
    row = next(x for x in record["rounds"] if x["round"] == retained["round"])
    if not (
        row["source"] == record["rounds"][-1]["source"]
        and sha(row["source"])
        == audit["final_source_sha256"]
        == retained["candidate_sha256"]
    ):
        raise ValueError("Retained candidate mismatch")
    truncated = retained.get("candidate_truncated", row["llm"].get("truncated", False))
    return row, retained["candidate_extracted_ok"] and not truncated


async def terminal(pilot, prompts):
    seen = set()
    origins = {}
    rows = []
    excluded = Counter()
    for arm, r in records(CONTROL):
        if r["valid"] or not r["rounds"]:
            continue
        end, complete = retained_input(r)
        source = end["source"]
        sid = r["sample_id"]
        key = sid, sha(source)
        seen.add(key)
        if not complete:
            continue
        origin = [r["model"], arm, end["round"]]
        if key in origins:
            origins[key].append(origin)
            continue
        origins[key] = [origin]
        errs = [e for e in end["diagnostics"] if e["severity"] == "error"]
        if any(e["kind"] == "syntax" for e in errs) or not any(
            e.get("code") in (CODE, CONNECTOR) for e in errs
        ):
            excluded["syntax_or_no_target"] += 1
            continue
        outputs = []
        for active in (False, True):
            cfg = replace(
                ThesisAgentConfig.from_ablation("controlled_v2_unclustered"),
                enable_binding_repair=active,
                enable_semantic_polish=False,
            )
            rec = await run_thesis_agent_sample(
                sample={
                    "sample_id": sid,
                    "input": {"requirement_prompt": prompts[sid]},
                },
                ref_model=None,
                model="offline",
                client=None,
                validator=pilot,
                val_lock=asyncio.Lock(),
                initial_state={"source": source, "requests_used": cfg.max_llm_calls},
                config=cfg,
            )
            audit = rec["agent_audit"]
            if audit["initial_state_sha256"] != key[1] or len(rec["rounds"]) != 1:
                raise ValueError("Unexpected terminal input")
            final = rec["rounds"][0]
            errors = [d for d in final["diagnostics"] if d["severity"] == "error"]
            if any("validator failed" in d["message"] for d in errors):
                raise ValueError("Invalid validator result")
            if audit["final_source_sha256"] != sha(final["source"]):
                raise ValueError("Unexpected retained source")
            if not active and (final["valid"] or final["source"] != source):
                raise ValueError("Terminal control drift")
            links = []
            if final["valid"] or source != final["source"]:
                check = await compile_pinned(pilot, final["source"])
                if (
                    check.valid != final["valid"]
                    or check.source_sha256 != sha(final["source"])
                    or sum(d.severity == "error" for d in check.diagnostics)
                    != len(errors)
                ):
                    raise ValueError("Terminal revalidation failed")
                if check.valid:
                    links = connections(check, final["source"])
            outputs.append(
                {
                    "sha256": sha(final["source"]),
                    "valid": final["valid"],
                    "pilot_calls": audit["pilot_calls_used"],
                    "links": links,
                    "errors": len(errors),
                    "overrides": sum(d["code"] == CODE for d in errors),
                    "connectors": sum(d["code"] == CONNECTOR for d in errors),
                    "trials": audit["round_audits"][0].get("pre_repair_ops", []),
                }
            )
        rows.append(
            {
                "sample": sid,
                "origins": origins[key],
                "trials": outputs[1].pop("trials"),
                "base": outputs[0],
                "new": outputs[1],
            }
        )
    excluded["incomplete"] = len(seen) - len(origins)
    return {
        "archive": CONTROL_HASH,
        "unique_failed": len(seen),
        "excluded": dict(excluded),
        "summary": summarize(rows),
        "eligible": rows,
    }


async def evaluate(inputs):
    verify(ARCHIVE, EXPECTED)
    verify(CONTROL, CONTROL_HASH)
    if inputs["archive"] != EXPECTED:
        raise ValueError("Wrong paired replay")
    prompts = requirements()
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    try:
        return {
            "routes": await check_routes(pilot, inputs, prompts),
            "terminal": await terminal(pilot, prompts),
        }
    finally:
        await pilot.aclose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paired", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = asyncio.run(evaluate(json.loads(args.paired.read_text(encoding="utf8"))))
    with args.output.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("routes", len(data["routes"]), "terminal", len(data["terminal"]["eligible"]))
