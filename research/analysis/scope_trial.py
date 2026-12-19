"""Isolated, paired development experiment. Never call an external model."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.depth_scope_probe import ORIGINS
from research.analysis.paired_proxy import TOOLING, compile_pinned, digest
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.patch_engine import (
    build_authorization_plan,
    verify_candidate_boundaries,
)

HOME = Path(__file__).resolve().parents[2]
TASKS = HOME / "experiment/sysml-two-agents/X"
CASES = {
    "12": "1d02f35f6d2d8a0f0f9193d2ef2cc62915290abfa491a456e73d38900b59be34",
    "06": "a04c3408ce46ac66f394ff6ca587ded983db84f2ceb4bddd5c95baa18c545630",
}
LIMIT = 10
CFG = ThesisAgentConfig.from_ablation("cross_decl_v1")


def inputs(key):
    text = (TASKS / f"X-{key}.txt").read_text()
    req, rest = text.split("Specification:\n")[1].split(
        "\n\nCurrent SysML v2 source:\n```sysml\n"
    )
    source, tail = rest.split("\n```\n", 1)
    if digest(source) != CASES[key]:
        raise ValueError("starting source changed")
    return req, source, tail.split("Cross-declaration diagnostic summary:")[0].strip()


def extended(reader, key):
    return (reader == "L") == (key == "12")


def prompt(reader, key):
    req, src, info = inputs(key)
    condition = (
        "Keep a sequential flow from x.p to a1.aa.receiver with the full endpoint. The target action accepts S."
        if key == "12"
        else "Keep the external definitions, original names and local part q. All five explicit C/C3 type uses must resolve to the external package q. A local part may shadow a package."
    )
    exception = (
        "One extra edit allowed inside the locked action aa: immediately after its opening brace insert exactly a newline, 16 spaces and 'in item receiver : S;' (keep original newline and everything else)."
        if key == "12"
        else "One extra transaction allowed: add 'alias qNamespace for q;' on its own line immediately before package RequirementSpecification and change 'private import q::*;' to 'private import qNamespace::*;'. If using this transaction make no other edits."
    )
    return f"""Submit a complete candidate from the ORIGINAL source each time, as a JSON list of [unique literal old substring, replacement] pairs applied in order. No markdown. A list of zero edits is allowed. Do not alter text outside AUTHORIZED blocks, including nested LOCKED regions and imports, except for explicit extra permission below. No import insertion slots. Keep all unrelated content and behavior. Resolve compiler errors and satisfy the requirement. Checks include: {condition}
{exception if extended(reader, key) else "No extra permission."}
If no remaining compliant approach, submit {{"blocked":"short reason"}} to end this case. Up to {LIMIT} submissions, stop on verified success.

Requirement
{req}

Original source
{src}

{info}
"""


def apply(source, answer):
    if not isinstance(answer, list):
        raise TypeError("list expected")
    for p in answer:
        if (
            not isinstance(p, list)
            or len(p) != 2
            or not all(isinstance(x, str) for x in p)
            or not p[0]
            or source.count(p[0]) != 1
        ):
            raise ValueError("each edit must identify one exact source substring")
        source = source.replace(*p)
    return source


async def score(folder):
    from research.analysis.definition_origin import check_origins
    from research.analysis.targeted_scope import alias_edit, alias_proof, flow_slot

    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    data = []
    try:
        for key in CASES:
            req, src, _ = inputs(key)
            v = await compile_pinned(pilot, src)
            plan = build_authorization_plan(source=src, val_result=v, config=CFG)
            errors = {
                (d.line, d.message) for d in v.diagnostics if d.severity == "error"
            }
            slot = flow_slot(src, req, errors, plan)
            alias = alias_edit(src, errors, plan)
            if (
                not plan["scope_enforced"]
                or (key == "12" and not slot)
                or (key == "06" and not alias)
            ):
                raise ValueError("no supported extension")
            for reader in "LR":
                path = folder / reader
                if (path / f"{key}.txt").read_text() != prompt(reader, key):
                    raise ValueError("changed input")
                dynamic = extended(reader, key)
                for n in range(1, LIMIT + 1):
                    file = path / f"{key}-{n:02d}.json"
                    if not file.exists():
                        break
                    raw = file.read_text()
                    event = {
                        "key": key,
                        "reader": reader,
                        "extended": dynamic,
                        "attempt": n,
                        "prompt": digest(prompt(reader, key)),
                        "reply": digest(raw),
                    }
                    data.append(event)
                    try:
                        answer = json.loads(raw)
                        if isinstance(answer, dict) and answer.get("blocked"):
                            event.update(stop="blocked")
                            break
                        candidate = apply(src, answer)
                    except (ValueError, TypeError) as exc:
                        event.update(format_error=str(exc))
                        continue
                    strict = verify_candidate_boundaries(src, candidate, plan)[0]
                    extra = (
                        slot.permits(src, candidate, plan)
                        if slot
                        else candidate == alias and alias_proof(src, candidate)
                    )
                    v2 = await compile_pinned(pilot, candidate)
                    primary = "unknown"
                    if v2.valid:
                        if slot:
                            primary = slot.verify(candidate, v2)
                        else:
                            origins = check_origins(v2.semantic_model, ORIGINS)
                            event["origins"] = origins
                            primary = (
                                "match"
                                if all(o["status"] == "match" for o in origins)
                                else "unverified"
                            )
                    event.update(
                        candidate=digest(candidate),
                        compiled=v2.valid,
                        strict=strict,
                        permitted=bool(strict or dynamic and extra),
                        extension_proof=extra,
                        target=primary,
                        errors=[
                            d.message for d in v2.diagnostics if d.severity == "error"
                        ],
                    )
                    event["strict_success"] = bool(
                        strict and v2.valid and primary == "match"
                    )
                    event["extended_success"] = bool(
                        (strict or extra) and v2.valid and primary == "match"
                    )
                    if event["permitted"] and v2.valid and primary == "match":
                        event.update(stop="verified")
                        break
                submitted = [
                    e for e in data if e["reader"] == reader and e["key"] == key
                ]
                if not submitted or (
                    not submitted[-1].get("stop") and len(submitted) != LIMIT
                ):
                    raise ValueError("incomplete trajectory")
                if len(list(path.glob(f"{key}-*.json"))) != len(submitted):
                    raise ValueError("extra replies")
    finally:
        await pilot.aclose()
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    a = p.parse_args()
    print(json.dumps(asyncio.run(score(a.folder)), indent=2))
