"""Separate recorded rule transitions, linked text and independent H3 judgments."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import tarfile

from research.analysis import rq1_isolation  # noqa: F401
from research.analysis.audit_stage_c_protocol import export_review
from research.analysis.run_stage_c_controls import REPO_ROOT, _load_dev_diag_samples
from research.thesis_agent.retention import evidence_tier


def audit(folder=None):
    directory = REPO_ROOT / "research/results/archives"
    path = directory / "h3_semantic_polish_raw.tar.xz"
    if hashlib.sha256(path.read_bytes()).hexdigest() != json.loads(
            (directory/"ARCHIVE_MANIFEST.json").read_text())[path.name]["sha256"]:
        raise ValueError("Archive hash mismatch")
    prompts = {r["sample_id"]: r["input"]["requirement_prompt"] for r in _load_dev_diag_samples()}
    m6 = REPO_ROOT / "research/results/rq1_open_coding/M6_OFFLINE_AUDIT_323.json"
    baseline = {(r["model"], r["sample_id"]): r for r in json.loads(m6.read_text())["per_output"]}
    counts, tiers, pool, seen = Counter(), Counter(), [], set()
    with tarfile.open(path) as archive:
        for file in archive:
            if not file.name.endswith("h3_d4_on.jsonl"):
                continue
            for line in archive.extractfile(file):
                row = json.loads(line)
                sid, model = row["sample_id"], row["model"]
                if (model, sid) in seen:
                    raise ValueError("Duplicate pair")
                seen.add((model, sid))
                start, step = row["agent_audit"]["round_audits"]
                counts["accepted" if step["accepted"] else "rejected"] += 1
                counts["additional_attempts"] += step["http_attempts"]
                counts["candidate_valid"] += step["candidate_valid"]
                if step["accepted"]:
                    gains = step["decision_details"]["newly_covered_obligations"]
                    for key in gains:
                        prior = [o for o in baseline[model, sid]["obligations"]
                                 if o["obligation_id"] == key and o["status"] == "missing"]
                        later = [o for o in step["obligations"] if o["obligation_id"] == key
                                 and o["status"] == "covered" and o.get("witness")]
                        if len(prior) == len(later) == 1:
                            tiers[evidence_tier(prompts[sid], prior[0])] += 1
                        else:
                            tiers["unresolved_alignment"] += 1
                pool.append(("trigger", sid, start["candidate_source"], step["candidate_source"],
                             dict(model=model, accepted=step["accepted"])))
    if len(pool) != 21:
        raise ValueError("Incomplete historical cohort")
    if folder:
        if folder.resolve().is_relative_to(REPO_ROOT):
            raise ValueError("Store keys outside the repository")
        folder.mkdir(parents=True, exist_ok=False)
        export_review(folder, pool)
    return dict(outputs=len(pool), requirements=len({sid for _, sid in seen}),
                counts=counts, accepted_gain_tiers=tiers, historical_prior_http_counts_verified=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--review-dir", type=Path)
    print(json.dumps(audit(parser.parse_args().review_dir), indent=2))
