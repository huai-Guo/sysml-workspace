"""Paired offline Agent experiment on pinned development sources. No network client."""

import argparse
import asyncio
import difflib
import hashlib
import json
import tarfile
from collections import Counter
from dataclasses import replace
from pathlib import Path

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.c2_preflight_audit import ScriptedMockLLMClient
from research.analysis.review_joint_bank import requirements
from research.thesis_agent.agent import run_thesis_agent_sample
from research.thesis_agent.binding_repair import CODE, CONNECTOR, OPERATION
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned

ARCHIVE = (
    Path(__file__).resolve().parents[1]
    / "results/archives/stage_c_h1_recheck_v3_partial_raw.tar.xz"
)
EXPECTED = "3422844481e8b47b4d290a934326687897965bbcf49eddb9c8c6b55a0c3263fe"


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def cohort():
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("Development archive mismatch")
    grouped = {}
    exclusions = Counter()
    with tarfile.open(ARCHIVE, "r|xz") as stream:
        for member in stream:
            if not member.name.endswith("/thesis_agent.jsonl"):
                continue
            for line in stream.extractfile(member):
                record = json.loads(line)
                audits = {a["round"]: a for a in record["agent_audit"]["round_audits"]}
                for row in record["rounds"]:
                    audit = audits[row["round"]]
                    if row["valid"]:
                        continue
                    if not audit["accepted"]:
                        exclusions["rejected_repeat"] += 1
                        continue
                    if not row["extraction_success"] or audit.get(
                        "candidate_truncated", row["llm"].get("truncated", False)
                    ):
                        exclusions["incomplete"] += 1
                        continue
                    source = row["source"]
                    h = sha(source)
                    if h != audit["candidate_sha256"] or h != audit["best_sha256"]:
                        raise ValueError("Source identity mismatch")
                    key = record["sample_id"], h
                    inputs = grouped.setdefault(key, {"source": source, "origins": []})
                    inputs["origins"].append(
                        (record["model"], member.name.split("/")[2], row["round"])
                    )
    return grouped, exclusions


async def run_arm(pilot, lock, sample, source, preset):
    # One frozen output is replayed as a first proposal in both arms. The cap
    # prevents any follow-up model generation after the deterministic step.
    client = ScriptedMockLLMClient([{"content": "```sysml\n" + source + "\n```"}])
    config = replace(
        ThesisAgentConfig.from_ablation(preset),
        max_llm_calls=1,
        enable_semantic_polish=False,
    )
    record = await run_thesis_agent_sample(
        sample=sample,
        ref_model=None,
        model="offline",
        client=client,
        validator=pilot,
        val_lock=lock,
        config=config,
    )
    audit = record["agent_audit"]
    (step,) = audit["round_audits"]
    if (
        len(client.calls) != 1
        or step["raw_extracted_source"] != source
        or not step["accepted"]
    ):
        raise ValueError(
            "Replay altered frozen input or failed to retain the first proposal"
        )
    code = record["rounds"][0]["source"]
    if sha(code) != audit["final_source_sha256"]:
        raise ValueError("Retained source mismatch")
    errors = [e for e in step["candidate_diagnostics"] if e["severity"] == "error"]
    if (
        any("validator failed" in e["message"] for e in errors)
        or "audit_error" in step["fidelity"]
    ):
        raise ValueError("Validator or audit failure")
    data = {
        "valid": record["valid"],
        "errors": len(errors),
        "overrides": sum(e["code"] == CODE for e in errors),
        "connectors": sum(e["code"] == CONNECTOR for e in errors),
        "sha256": sha(code),
        "pilot_calls": audit["pilot_calls_used"],
    }
    return (
        data,
        code,
        [op for op in step["pre_repair_ops"] if op["operation"] == OPERATION],
    )


def summarize(rows):
    def total(arm, field):
        return sum(r[arm][field] for r in rows)

    return {
        "sources": len(rows),
        "requirements": len({r["sample"] for r in rows}),
        "trials": sum(bool(r["trials"]) for r in rows),
        "changed": sum(r["base"]["sha256"] != r["new"]["sha256"] for r in rows),
        "fewer_errors": sum(r["base"]["errors"] > r["new"]["errors"] for r in rows),
        "more_errors": sum(r["base"]["errors"] < r["new"]["errors"] for r in rows),
        "valid_to_invalid": sum(
            r["base"]["valid"] and not r["new"]["valid"] for r in rows
        ),
        "invalid_to_valid": sum(
            not r["base"]["valid"] and r["new"]["valid"] for r in rows
        ),
        **{
            arm: {
                field: total(arm, field)
                for field in (
                    "valid",
                    "errors",
                    "overrides",
                    "connectors",
                    "pilot_calls",
                )
            }
            for arm in ("base", "new")
        },
    }


async def evaluate():
    inputs, exclusions = cohort()
    reqs = requirements()
    lock = asyncio.Lock()
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    rows = []
    try:
        for (sid, h), item in sorted(inputs.items()):
            sample = {"sample_id": sid, "input": {"requirement_prompt": reqs[sid]}}
            base, left, _ = await run_arm(
                pilot, lock, sample, item["source"], "controlled_v2_unclustered"
            )
            new, right, ops = await run_arm(
                pilot, lock, sample, item["source"], "binding_repair_v1"
            )
            row = {
                "sample": sid,
                "source_sha256": h,
                "origins": item["origins"],
                "stage": "first"
                if any(o[-1] == 1 for o in item["origins"])
                else "later",
                "base": base,
                "new": new,
                "trials": ops,
            }
            if left != right:
                if not ops or not ops[-1]["accepted"]:
                    raise ValueError("Unexplained treatment change")
                result = await compile_pinned(pilot, right)
                if (
                    result.valid != new["valid"]
                    or result.source_sha256 != new["sha256"]
                ):
                    raise ValueError("Output validation mismatch")
                row["diff"] = list(
                    difflib.unified_diff(
                        left.splitlines(), right.splitlines(), n=0, lineterm=""
                    )
                )
            rows.append(row)
            if len(rows) % 20 == 0:
                print("revalidated", len(rows), "/", len(inputs), flush=True)
    finally:
        await pilot.aclose()
    return {
        "archive": EXPECTED,
        "pilot": "0.63.1",
        "excluded": dict(exclusions),
        "summary": {
            "all": summarize(rows),
            **{
                stage: summarize([r for r in rows if r["stage"] == stage])
                for stage in ("first", "later")
            },
        },
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    data = asyncio.run(evaluate())
    with args.output.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
    print(json.dumps(data["summary"], indent=2))
