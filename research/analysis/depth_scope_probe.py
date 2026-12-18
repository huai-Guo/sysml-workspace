"""Source interventions on one development failure. Never feed probes to an executor."""

import argparse
import asyncio
import json
import re
from pathlib import Path

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.definition_origin import alias_probe, check_origins
from research.analysis.paired_proxy import PLAN, TOOLING, compile_pinned, digest, starts
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.patch_engine import (
    build_authorization_plan,
    verify_candidate_boundaries,
)


def variants(src):
    def qualify(source, prefix):
        return re.sub(r": (C3?);", lambda m: ": " + prefix + m[1] + ";", source)

    def insert(source, text):
        return source.replace(
            "package RequirementSpecification {", "package RequirementSpecification {" + text
        )

    yield "original", src
    yield "qualify", qualify(src, "q::")
    yield "root_qualify", qualify(src, "::q::")
    yield "explicit_import", insert(src, "\n    private import q::C;\n    private import q::C3;")
    yield "rename_component", src.replace("part q {", "part host {").replace("by q;", "by host;")
    yield (
        "rename_namespace",
        src.replace("package q {", "package Types {").replace("import q::*;", "import Types::*;"),
    )
    yield (
        "restore_collision",
        src.replace("package q {", "package Types {")
        .replace("import q::*;", "import Types::*;")
        .replace("part q {", "part Types {")
        .replace("by q;", "by Types;"),
    )
    yield (
        "bridge",
        src.replace(
            "package RequirementSpecification {",
            "package VisibleTypes { public import q::C; public import q::C3; }\npackage RequirementSpecification {",
        ).replace("import q::*;", "import VisibleTypes::*;"),
    )


# Post-hoc manual requirements for this case, never supplied to generation.
ORIGINS = {"RequirementSpecification::" + use: "q::C" for use in ("c", "R::c1", "R2::c1", "R2::c2")}
ORIGINS["RequirementSpecification::R2::c3"] = "q::C3"


async def probe(folder):
    (row,) = [
        r
        for r in json.loads(PLAN.read_text(encoding="utf-8"))["starts"]
        if r["sample"] == "dev_src04_062"
    ]
    src = starts([row])[row["model"], row["sample"]]
    if digest(src) != row["start_sha256"]:
        raise ValueError("Wrong initial source")
    cfg = ThesisAgentConfig.from_ablation("cross_decl_v1")
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    records = []
    try:
        candidates = dict(variants(src))
        initial = await compile_pinned(pilot, src)
        unresolved = {
            m[1]
            for d in initial.diagnostics
            if (m := re.search(r"Couldn't resolve reference to Type '([^']+)'", d.message))
        }
        alias = alias_probe(src, unresolved)
        if not alias:
            raise ValueError("No alias for diagnostic")
        candidates["alias_before_package"] = alias
        candidates["alias_in_package"] = src.replace(
            "private import q::*;", "alias qNamespace for q;\n    private import qNamespace::*;"
        )
        trace = json.loads((folder / "trace.json").read_text(encoding="utf-8"))
        for reader in ("north", "south"):
            a = json.loads((folder / f"06-{reader}.audit").read_text(encoding="utf-8"))
            final = a[-1]["candidate_source"]
            (ref,) = [r for r in trace if r["reader"] == reader and r["sample"] == row["sample"]]
            if (
                digest(final) != ref["events"][-1]["kept"]
                or digest(a[0]["candidate_source"]) != ref["start"]
            ):
                raise ValueError("Source hash mismatch")
            candidates[reader] = final
        cache = {src: initial}
        for name, source in candidates.items():
            if source not in cache:
                cache[source] = await compile_pinned(pilot, source)
            val = cache[source]
            if name == "original":
                plan = build_authorization_plan(source=src, val_result=val, config=cfg)
            ok, reason, _ = verify_candidate_boundaries(src, source, plan)
            errs = [d for d in val.diagnostics if d.severity == "error"]
            records.append(
                {
                    "probe": name,
                    "sha256": digest(source),
                    "valid": val.valid,
                    "origins": check_origins(val.semantic_model, ORIGINS) if val.valid else [],
                    "errors": len(errs),
                    "unresolved": sum("Couldn't resolve" in d.message for d in errs),
                    "within_boundary": ok,
                    "reason": reason,
                    "examples": sorted({d.message for d in errs})[:5],
                }
            )
    finally:
        await pilot.aclose()
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(asyncio.run(probe(parser.parse_args().folder)), sort_keys=True, indent=2))
