"""Replay explicitly selected Coder 1 edits with Pilot; never infer labels.

Edits are fixed case-specific research interventions, not a general repair agent.
Every step records full before/after diagnostics and exact source hashes.
Unrepaired residual errors remain visible; passing a target check is not full repair.
"""

from __future__ import annotations

import asyncio
import json
import re
from collections import Counter
from dataclasses import asdict

import rq1_followup_edits
from causal_triage import ROOT, PilotSubprocessValidator, errors, inject, masked
from rq1_common import INTERIM, OUT, dump_json, load_jsonl, sha
from rq1_followup_edits import FOLLOWUP, TRANSFORMS

# Operations chosen after reading Batch 1 source and diagnostic contexts.
EDITS = {
    1: [(r"flow from ([\w.]+) to ([\w.]+) of (\w+);", r"flow of \3 from \1 to \2;")],
    2: [(r"succession (\w+) then", r"succession first \1 then")],
    4: [(r"\bDuration\b", "ISQ::DurationValue")],
    5: [
        (r"\bconnects\b", "connect"),
        (
            r"succession illuminationSequence\s*\{\s*first user.sendOnOffCommand;\s*then flashlight.produceDirectedLight;\s*then reflectingSource.reflectLight;\s*\}",
            "first user.sendOnOffCommand then flashlight.produceDirectedLight;\nfirst flashlight.produceDirectedLight then reflectingSource.reflectLight;",
        ),
    ],
    8: [(r"profile def", "package"), (r"stereotype def", "metadata def")],
    12: [
        (r"= A\(y = a, x = \"\"\)", '= new A(y = a, x = "")'),
        (r'= A\("test2"\)', '= new A("test2")'),
    ],
    15: [(r"end derived :", "end derivedRequirement :")],
    16: [
        (r"perform analysisCase :", "analysis analysisCase :"),
        (r"perform analysisPlan :", "analysis analysisPlan :"),
    ],
    18: [
        (r"FunctionalRequirement", "Requirement"),
        (r"PerformanceRequirement", "Requirement"),
    ],
    20: [(r"stakeholder def S;", "part def S;")],
    22: [(r"signal def", "item def")],
    23: [(r"stakeholder def S;", "part def S;")],
    25: [(r"attribute :>> explanation", ":>> explanation")],
    27: [
        (
            r"end :>> selectedProduct : Product\[0\.\.1\];",
            "end :>> selectedProduct[0..1];",
        ),
        (r"end :>> cart : ShoppingCart\[1\.\.1\];", "end :>> cart[1..1];"),
        (
            r"end :>> selectedProduct : Product\[1\.\.1\];",
            "end :>> selectedProduct[1..1];",
        ),
    ],
    30: [(r"function def", "calc def")],
    31: [(r"item def Torque \{\};", "item def Torque {}")],
    33: [
        (
            r"connect \(pusherEnd to pusher.forceOut, cartEnd to cart.forceIn\)",
            "connect pusher.forceOut to cart.forceIn",
        )
    ],
    38: [(r"alias Car = Vehicle", "alias Car for Vehicle")],
    41: [(r"perform action terminateProcessing :", "action terminateProcessing :")],
    45: [
        (r"succession from x.p to a1.aa.receiver;", "flow from x.p to a1.aa.receiver;"),
        (r"succession (\w+) then", r"succession first \1 then"),
    ],
    46: [
        (
            r"flow powerFlow : (\w+) from hull to module;",
            r"flow powerFlow of \1 from hull.power to module.power;",
        ),
        (
            r"flow commandFlow : (\w+) from hull to module;",
            r"flow commandFlow of \1 from hull.command to module.command;",
        ),
    ],
    47: [
        (r"succession (\w+) then", r"succession first \1 then"),
        (r"item flow from", "flow from"),
    ],
    48: [
        (
            r"alias Car for part def Vehicle;",
            "part def Vehicle;\n        alias Car for Vehicle;",
        )
    ],
    50: [(r"connector c2 from d1 to d2", "connection c2 connect d1 to d2")],
    54: [(r"::\*::\*;", "::**;")],
    56: [(r"part def P211 : P12", "part def P211 :> P12")],
    57: [
        (r"bind x to b.y;", "bind x = b.y;"),
        (r"decision decideLoop;", "decide decideLoop;"),
        (r"accept at 2022-01-30T01:00:00Z;", 'accept at "2022-01-30T01:00:00Z";'),
    ],
    58: [(r"accept at 2022-01-30T01:00:00Z;", 'accept at "2022-01-30T01:00:00Z";')],
    59: [
        (r"assert x_constraint", "assert constraint x_constraint"),
        (r"rep inOCL : OCL", 'rep inOCL language "OCL"'),
        (r"rep inALF : ALF", 'rep inALF language "ALF"'),
    ],
    66: [(r"(comment[^\n{]*?)\s*\{\s*(/\*[\s\S]*?\*/)\s*\}", r"\1 \2")],
    67: [(r"alias Car = Vehicle", "alias Car for Vehicle")],
    68: [(r"=>", "="), (r"= A\(", "= new A(")],
    69: [(r"private import Root::a;", "private import Root::P2::a;")],
    70: [(r"x > 0.0\s*rep", "rep")],
    71: [(r"fourWheels.lb->size\(\) == 24;", "size(fourWheels.lb) == 24")],
    78: [(r"x > 0.0\s*rep", "rep")],
    79: [(r"individual action a;", "individual action a : IA2;")],
    82: [(r"part def b : A;", "part def b :> A;")],
    83: [(r"association def", "connection def")],
    87: [(r"coordinate frame def", "item def")],
    93: [
        (r"flow from ([\w.]+)\s+to ([\w.]+)\s*: (\w+);", r"flow of \3 from \1 to \2;")
    ],
    95: [(r"<>", "!="), (r"\Z", "\n}\n}")],
    97: [(r"individual timeslice t3 : ind;", "individual timeslice t3 : Ind;")],
    98: [
        (r"success entry then ready;", "entry;\nthen ready;"),
        (r"success (\w+) then", r"first \1 then"),
    ],
    99: [
        (
            r"@ InterfaceCompatibilityIssue",
            "metadata issue : InterfaceCompatibilityIssue;",
        )
    ],
    100: [
        (r"(satisfy \w+ by )([A-Z]\w+);", r"\1\2Instance;"),
        (
            r"(package \w+ \{)",
            r"\1\npart DeviceInstance : Device;\npart WiFiRouterInstance : WiFiRouter;\npart DSLRouterInstance : DSLRouter;\npart MobileDeviceInstance : MobileDevice;",
        ),
    ],
    115: [],
    120: [(r"(?:axleEnd|hubEnd|driveSourceEnd|driveTargetEnd)\s*::\s*", "")],
}


def error_counts(result):
    return Counter(d["kind"] for d in errors(result["diagnostics"]))


async def main():
    rows = load_jsonl(INTERIM / "all_samples.jsonl")
    cache_path = INTERIM / "pilot_cache.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8"))
    initial_cache_size = len(cache)
    v = PilotSubprocessValidator(
        tooling_dir=ROOT / "backend/tooling/sysml-validator", use_daemon=True
    )

    async def validate(source):
        k = sha(source)
        if k not in cache:
            r = await v.validate(source)
            assert r.validator_version == "0.63.1"
            cache[k] = {
                "valid": r.valid,
                "diagnostics": [asdict(d) for d in r.diagnostics],
                "semantic_model": r.semantic_model,
                "partial_model": r.partial_model,
                "source_sha256": r.source_sha256,
                "validator_revision": r.validator_revision,
            }
        return cache[k]

    evidence = []
    try:
        for row in rows[:120]:
            number = int(row["annotation_id"].split("_")[1])
            source = row["rounds"][0]["source"] or ""
            item = {
                "annotation_id": row["annotation_id"],
                "steps": [],
                "initial_source_sha256": sha(source),
                "original_output_truncated": bool(
                    row["rounds"][0].get("llm", {}).get("truncated")
                ),
                "source_continuation_generated": False,
            }
            if not source:
                item.update(
                    final_valid=False,
                    final_diagnostics=row["rounds"][0]["diagnostics"],
                    verification_status="empty_output_observed_no_counterfactual_completion",
                )
                evidence.append(item)
                continue
            before = await validate(source)
            # The observed bare-import grammar violation is repaired wherever present.
            ops = []
            clean = masked(source)
            bare_offsets = [m.start() for m in re.finditer(r"(?m)^\s*import\b", clean)]
            if bare_offsets:
                ops.append(
                    (
                        "bare_import_visibility",
                        r"(?m)^(\s*)import\b",
                        r"\1private import",
                    )
                )
            targeted = row["triage"][0]["tier2"]["injected_imports"]
            if targeted:
                ops.append(("targeted_import", None, targeted))
            ops.extend(
                (f"manual_edit_{i + 1}", p, repl)
                for i, (p, repl) in enumerate(EDITS.get(number, []))
            )
            ops.extend(
                (f"adjudication_{code}:{reason}", pattern, replacement)
                for code, pattern, replacement, reason in FOLLOWUP.get(number, [])
            )
            ops.extend(
                (f"adjudication_{code}:{transform}", "$transform", transform)
                for code, transform in TRANSFORMS.get(number, [])
            )
            for name, pattern, replacement in ops:
                if pattern == "$transform":
                    patched, changes = getattr(rq1_followup_edits, replacement)(source)
                elif pattern is None:
                    patched = inject(source, replacement)
                    changes = len(replacement)
                else:
                    patched, changes = re.subn(pattern, replacement, source)
                if not changes or patched == source:
                    continue
                after = await validate(patched)
                item["steps"].append(
                    {
                        "operation": name,
                        "pattern": pattern,
                        "replacement": replacement,
                        "substitutions": changes,
                        "before_sha256": sha(source),
                        "after_sha256": sha(patched),
                        "before_counts": dict(error_counts(before)),
                        "after_counts": dict(error_counts(after)),
                        "after_valid": after["valid"],
                        "before_diagnostics": before["diagnostics"],
                        "after_diagnostics": after["diagnostics"],
                    }
                )
                source, before = patched, after
            item.update(
                final_valid=before["valid"],
                final_source_sha256=sha(source),
                final_diagnostics=before["diagnostics"],
                verification_status="truncated_prefix_counterfactual_only"
                if item["original_output_truncated"]
                else "counterfactual_replayed"
                if item["steps"]
                else "source_inspected_no_counterfactual_edit",
            )
            evidence.append(item)
            if number % 10 == 0:
                print(f"verified edits through {row['annotation_id']}", flush=True)
    finally:
        if len(cache) != initial_cache_size:
            dump_json(cache_path, cache)
        await v.aclose()
    dump_json(OUT / "CODER1_REPAIR_EVIDENCE.json", evidence)
    print(
        f"Compiler counterfactual passes (including truncated prefixes): {sum(e.get('final_valid', False) for e in evidence)}/120; "
        f"complete original outputs repaired: {sum(e.get('final_valid', False) and not e['original_output_truncated'] for e in evidence)}"
    )


if __name__ == "__main__":
    asyncio.run(main())
