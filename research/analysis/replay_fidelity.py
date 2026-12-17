"""Offline development replay. No reference models, ratings, or API calls."""

import argparse
import asyncio
import hashlib
import json
import tarfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.review_joint_bank import requirements
from research.analysis.review_joint_candidates import ARCHIVE, EXPECTED
from research.thesis_agent.fidelity import FidelityLedger
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned


def verify(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected archive version: {path}")


def summarize(report, name, *, witnesses=False):
    if name not in report["anchors"]:
        return None
    d = report["comparisons"][report["anchors"][name]]
    edits = d["graph_changes"]
    removed = [e for e in edits or [] if e["removed"]]
    return {
        "from": d["from"],
        "to": d["to"],
        "stages": d["stages"],
        "observable": edits is not None,
        "removed_families": sorted({e["family"] for e in removed}),
        "anchored_removals": sorted({e["family"] for e in removed if e["anchored"]}),
        "anchored_additions": sorted(
            {e["family"] for e in edits or [] if e["anchored"] and e["added"]}
        ),
        "marker_drops": sorted(d["recovery_marker_drops"]),
        "projection_changes": {k: len(v) for k, v in d["projections"].items()},
        "limit_changes": d["limit_changes"],
        **(
            {
                "anchored_edits": [e for e in edits or [] if e["anchored"]],
                "marker_lines": d["recovery_marker_drops"],
            }
            if witnesses
            else {}
        ),
    }


def count_limit_coverage(counts, limits):
    """Separate candidate coverage from pairwise continuity and missing graphs."""
    if limits is None:
        counts["limit_graph_unavailable"] += 1
        return
    resolved = sum("limit" in entry for entry in limits)
    counts["limit_candidates"] += bool(limits)
    counts["limit_candidates_resolved_any"] += resolved > 0
    counts["limit_candidates_resolved_all"] += bool(limits) and resolved == len(limits)
    counts["limit_checks"] += len(limits)
    counts["limit_checks_resolved"] += resolved
    counts["limit_unresolved"] += any("unknown" in entry for entry in limits)


def retained_replay(cohort):
    path, expected = ARCHIVE, EXPECTED
    polish = cohort == "h3"
    if cohort == "h1_v3_partial":
        path = ARCHIVE.parent / "stage_c_h1_recheck_v3_partial_raw.tar.xz"
        expected = "3422844481e8b47b4d290a934326687897965bbcf49eddb9c8c6b55a0c3263fe"
    elif polish:
        path = ARCHIVE.parent / "h3_semantic_polish_raw.tar.xz"
        expected = "f85d543e0cf38639427cd0cf4524f31d2c4070501929bfe8b6abbeea216c145a"
    elif cohort != "controlled_v2":
        raise ValueError(cohort)
    verify(path, expected)
    reqs = requirements()
    counts = Counter()
    by_family = Counter()
    cases = []
    with tarfile.open(path, "r|xz") as tar:
        for member in tar:
            if polish and member.name.endswith("h3_d4_on.jsonl"):
                study, arm = "h3", "d4_on"
            elif not polish and member.name.endswith("/thesis_agent.jsonl"):
                _, study, arm, _, _ = member.name.split("/")
            else:
                continue
            for line in tar.extractfile(member):
                r = json.loads(line)
                key = r["sample_id"]
                ledger = FidelityLedger(reqs[key])
                counts["trajectories"] += 1
                counts["transport_errors"] += bool(
                    r.get("transport_error") or r.get("api_error")
                )
                prior = None
                audits = {x["round"]: x for x in r["agent_audit"]["round_audits"]}
                for row in r["rounds"]:
                    audit = audits[row["round"]]
                    src = row["source"]
                    h = hashlib.sha256(src.encode()).hexdigest()
                    if h != audit["best_sha256"]:
                        raise ValueError("Retained source mismatch")
                    if not audit["accepted"] and prior is not None:
                        if h != prior:
                            raise ValueError("Rejection changed retained source")
                        counts["rejected_excluded"] += 1
                        continue
                    if h != audit["candidate_sha256"]:
                        raise ValueError("Candidate mismatch")
                    prior = h
                    state = SimpleNamespace(
                        source=src,
                        valid=row["valid"],
                        extracted_ok=row["extraction_success"],
                        truncated=audit.get(
                            "candidate_truncated", row["llm"].get("truncated", False)
                        ),
                        semantic_model=row.get("semantic_model"),
                        partial_model=row.get("partial_model"),
                    )
                    report = ledger.record(state, retained=True)
                    if "audit_error" in report:
                        raise ValueError((key, row["round"], report["audit_error"]))
                    if not report["candidate"]:
                        counts["incomplete_retained"] += 1
                        continue
                    adj = summarize(report, "latest", witnesses=True)
                    if not adj:
                        continue
                    counts["adjacent"] += 1
                    if adj["from"] == adj["to"]:
                        counts["unchanged"] += 1
                        continue
                    counts["changed"] += 1
                    if adj["limit_changes"] is not None:
                        for category in (
                            "same_witness",
                            "newly_observed",
                            "no_longer_observed",
                        ):
                            counts["limit_" + category] += bool(
                                adj["limit_changes"][category]
                            )
                    count_limit_coverage(counts, report["limits"])
                    complete = adj["stages"][-1] == "valid"
                    counts["to_valid"] += complete
                    counts["unobservable"] += not adj["observable"]
                    counts["marker_drop"] += bool(adj["marker_drops"])
                    counts["projection_loss"] += bool(adj["projection_changes"]["loss"])
                    counts["projection_gain"] += bool(adj["projection_changes"]["gain"])
                    counts["anchored_removal"] += bool(adj["anchored_removals"])
                    counts["valid_with_anchored_removal"] += complete and bool(
                        adj["anchored_removals"]
                    )
                    counts["any_removal"] += bool(adj["removed_families"])
                    counts["valid_with_removal"] += complete and bool(
                        adj["removed_families"]
                    )
                    counts["valid_no_decidable_projection"] += complete and all(
                        x["status"] == "unverifiable"
                        for x in report["clauses"].values()
                    )
                    by_family.update(adj["removed_families"])
                    cumulative = summarize(report, "initial")
                    if cumulative and set(cumulative["removed_families"]) - set(
                        adj["removed_families"]
                    ):
                        counts["additional_cumulative_family"] += 1
                    cases.append(
                        {
                            "study": study,
                            "arm": arm,
                            "model": r["model"],
                            "sample": key,
                            "round": row["round"],
                            "candidate_limits": report["limits"],
                            "adjacent": adj,
                            "initial": cumulative,
                        }
                    )
    unique = {
        (c["sample"], c["adjacent"]["from"], c["adjacent"]["to"]): c["adjacent"]
        for c in cases
    }
    counts["unique_transitions"] = len(unique)
    counts["unique_anchored_removals"] = sum(
        bool(d["anchored_removals"]) for d in unique.values()
    )
    return {
        "archive": expected,
        "counts": dict(counts),
        "removed_by_family": dict(by_family),
        "cases": cases,
    }


async def challenge():
    # Optional separate historical challenges. Do not combine denominators.
    from research.analysis.analyze_h2b_dual_blind import H2B_DIR, load_blind_pairs

    archive = H2B_DIR / "blind_pairs_h2b.tar.xz"
    mapping = H2B_DIR / "unblinding_map_completed_h2b.json"
    verify(archive, "caea263f93d1d0272758a7c910f12070e153275a2a8a761366cd39f69cd85bf4")
    if (
        hashlib.sha256(mapping.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        != "ebd63297eb7a5d26e4abeb0de96199e89fe681a9767fca178c6ac1f91a97afb7"
    ):
        raise ValueError("Unexpected completed packet")
    direction = json.loads(mapping.read_text(encoding="utf8"))
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=90)
    cases = {}
    try:
        for key, (prompt, a, b) in sorted(load_blind_pairs(archive).items()):
            meta = direction[key]
            if not meta["sample"].startswith("dev_") or meta["candidate"] not in (
                "A",
                "B",
            ):
                raise ValueError("Unexpected challenge")
            ledger = FidelityLedger(prompt)
            for src in (a, b) if meta["candidate"] == "B" else (b, a):
                val = await compile_pinned(pilot, src)
                state = SimpleNamespace(
                    source=src,
                    valid=val.valid,
                    extracted_ok=True,
                    truncated=False,
                    semantic_model=val.semantic_model,
                    partial_model=val.partial_model,
                )
                report = ledger.record(state, retained=True)
                if "audit_error" in report:
                    raise ValueError((key, report["audit_error"]))
            cases[key] = summarize(report, "latest", witnesses=True)
    finally:
        await pilot.aclose()
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--challenge", action="store_true")
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional new JSON file with source hashes per comparison",
    )
    args = parser.parse_args()
    data = {
        name: retained_replay(name) for name in ("h1_v3_partial", "controlled_v2", "h3")
    }
    summary = {k: v["counts"] for k, v in data.items()}
    if args.challenge:
        data["historical_challenge"] = asyncio.run(challenge())
        summary["historical_challenge_pairs"] = len(data["historical_challenge"])
    if args.output:
        with args.output.open("x", encoding="utf8") as stream:
            json.dump(data, stream, ensure_ascii=False, sort_keys=True, indent=2)
    print(json.dumps(summary, indent=2))
