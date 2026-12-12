"""Recompile the first archived whole-file candidates flagged for brace imbalance.
Offline sensitivity audit only. Run from repository root after Pilot bootstrap.
"""
import asyncio
import hashlib
import json
import tarfile
from pathlib import Path

from research.analysis import rq1_isolation  # noqa: F401
from research.thesis_agent import patch_engine, scope_guard
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned
from sysml_workspace.parser import PilotSubprocessValidator
from sysml_workspace.parser.contracts import SysMLValidationResult, SysMLDiagnostic


def historical_pairs():
    directory = Path(__file__).resolve().parents[1] / "results/archives"
    archive = directory / "stage_c_controls_raw.tar.xz"
    manifest = json.loads((directory / "ARCHIVE_MANIFEST.json").read_text())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != manifest[archive.name]["sha256"]:
        raise ValueError("Stage C archive mismatch")
    arms = {"whole_file": {}, "block_patch": {}}
    with tarfile.open(archive, "r|xz") as tar:
        for member in tar:
            path = Path(member.name)
            arm = path.parent.parent.name
            if path.name != "thesis_agent.jsonl" or arm not in arms:
                continue
            for raw in tar.extractfile(member):
                row = json.loads(raw)
                key = (row["model"], row["sample_id"])
                if key in arms[arm]:
                    raise ValueError(f"Duplicate {key}")
                arms[arm][key] = row
    local, whole = arms["block_patch"], arms["whole_file"]
    if local.keys() != whole.keys() or len(local) != 66:
        raise ValueError("Incomplete paired cohort")
    for key in sorted(local):
        if local[key]["rounds"][0]["source"] != whole[key]["rounds"][0]["source"]:
            raise ValueError(f"Start mismatch {key}")
        yield key, local[key], whole[key]


async def main():
    pilot = PilotSubprocessValidator(tooling_dir=TOOLING, use_daemon=True, timeout_seconds=90)
    rows, other = [], []
    try:
        await pilot.warmup()
        for (model, sid), patch, whole in historical_pairs():
            audit = whole["agent_audit"]
            step = audit["round_audits"][1]
            route = step["route"]
            plan = route["authorization_plan"]
            prev = whole["rounds"][0]
            src = prev["source"]
            if not patch_engine.verify_candidate_boundaries(src, src, plan)[0]:
                raise ValueError(f"Unchanged source rejected {model} {sid}")
            if step["decision_reason"] != "unbalanced_braces":
                other.append((patch["valid"], whole["valid"]))
                continue
            candidate = step["raw_extracted_source"]
            ok, _, proof = patch_engine.verify_candidate_boundaries(src, candidate, plan)
            if not ok or proof.get("proof") != "exact_target_reconstruction":
                raise ValueError(f"Missing reconstruction proof {model} {sid}")
            # Start AFTER extraction, BEFORE any subsequent deterministic edits.
            res = await compile_pinned(pilot, candidate)
            val = SysMLValidationResult(
                valid=False, diagnostics=tuple(SysMLDiagnostic(**d) for d in prev["diagnostics"]),
                partial_model=prev["partial_model"], source_sha256=hashlib.sha256(src.encode()).hexdigest())
            best = scope_guard.build_candidate_snapshot(
                round_idx=1, source=src, extracted_ok=True, truncated=False, val_result=val)
            cand = scope_guard.build_candidate_snapshot(
                round_idx=2, source=candidate, extracted_ok=True, truncated=False, val_result=res)
            decision = scope_guard.evaluate_candidate_acceptance(
                best=best, cand=cand, route_info=route, config=ThesisAgentConfig(**audit["config"]),
                patch_meta={"ok": True, "protected_bytes_verified": True})
            rows.append(dict(model=model, sample=sid, old_patch=patch["valid"],
                             old_whole=whole["valid"], pilot_valid=res.valid,
                             new_reason=decision["reason"], candidate_sha256=cand.source_sha256))
    finally:
        await pilot.aclose()
    print(json.dumps({"first_candidate_checks": rows, "other_pairs": len(other),
                      "other_old_patch": sum(x for x, y in other),
                      "other_old_whole": sum(y for x, y in other)}, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
