"""Offline Stage C audit. Run as a module from repository root. No held-out inputs."""
import hashlib
import json
import tarfile
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from research.analysis.run_stage_c_controls import (
    DEFAULT_OUT_DIR, REPO_ROOT, STAGE_C_MODELS, _classify_r1_stratum,
    _load_jsonl_map, _model_slug, _run_h2b_offline_counterfactual,
)
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.scope_guard import compute_repair_route_and_scope
from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult

ARMS = ("raw_flat", "staged_unclustered", "staged_clustered", "no_content_guard")


def audit_starts(root):
    """Compare the actual first intervention, before trajectories diverge."""
    metrics = defaultdict(Counter)
    totals = Counter()
    paired = defaultdict(Counter)
    cfg = ThesisAgentConfig(enable_semantic_polish=False)
    for model in STAGE_C_MODELS:
        slug = _model_slug(model)
        c0 = _load_jsonl_map(root / "c0_r1_states" / slug / "r1_states.jsonl")
        assert len(c0) == 75
        failed = {k for k, r in c0.items() if not r["valid"]}
        arms = {}
        for arm in ARMS:
            group = "h2b_content_guard" if arm == "no_content_guard" else "h1_staged_diagnostics"
            arms[arm] = _load_jsonl_map(root / group / arm / slug / "thesis_agent.jsonl")
            assert set(arms[arm]) == failed
        for sid in sorted(failed):
            r1 = c0[sid]
            initial = r1["rounds"][0]
            src = initial["source"]
            sha = hashlib.sha256(src.encode()).hexdigest()
            stratum, _ = _classify_r1_stratum(r1, cfg)
            totals[stratum] += 1
            actions = {}
            clear_flags = {}
            for arm in ARMS:
                row = arms[arm][sid]
                a = row["agent_audit"]
                assert a["initial_state_sha256"] == sha and row["rounds"][0]["source"] == src
                assert a["round_audits"][0]["http_attempts"] == r1["agent_audit"]["llm_http_attempts_total"]
                assert a["llm_http_attempts_total"] <= 4
                mode = arm if arm != "no_content_guard" else "staged_clustered"
                assert ThesisAgentConfig(**a["config"]) == replace(
                    cfg, diagnostic_mode=mode, enable_content_guard=arm != "no_content_guard")
                step = a["round_audits"][1]
                actions[arm] = step["route"]
                m = metrics[arm]
                m["repaired"] += int(row["valid"])
                m["final_" + stratum] += int(row["valid"])
                if stratum == "syntax_blocked":
                    clear = step.get("candidate_extracted_ok") and step.get("candidate_syntax_errors") == 0
                    clear_flags[arm] = bool(clear and step["accepted"])
                    m["syntax_clear_candidate"] += int(bool(clear))
                    m["syntax_clear_retained"] += int(bool(clear and step["accepted"]))
            if stratum != "syntax_blocked":
                continue
            for a, b in ((ARMS[2], ARMS[0]), (ARMS[1], ARMS[0]), (ARMS[2], ARMS[1])):
                paired[a + "_vs_" + b][f"{int(clear_flags[a])}{int(clear_flags[b])}"] += 1
            diags = tuple(SysMLDiagnostic(**d) for d in initial["diagnostics"])
            mixed = any(d.severity == "error" and d.kind != "syntax" for d in diags)
            totals["mixed"] += int(mixed)
            for field in ("selected_cards", "syntax_windows", "prompt_diagnostics"):
                totals["different_" + field] += int(actions["raw_flat"][field] != actions["staged_clustered"][field])
            old = actions["staged_clustered"]["prompt_diagnostics"]
            totals["old_multiline_clusters_present"] += int(any(len(d["lines"]) > 1 for d in old))
            # Offline input checks only. Never infer a new model response.
            result = SysMLValidationResult(valid=False, diagnostics=diags, source_sha256=sha)
            routes = [compute_repair_route_and_scope(
                source=src, extracted_ok=True, truncated=False, val_result=result,
                config=replace(cfg, diagnostic_mode=arm, controlled_v2=True)
            ) for arm in ARMS[:3]]
            for field in ("retrieval_diagnostics", "syntax_windows", "diagnostic_cap"):
                assert routes[0][field] == routes[1][field] == routes[2][field]
            new = routes[2]["prompt_diagnostics"]
            totals["revised_multiline_clusters_present"] += int(any(len(d["lines"]) > 1 for d in new))
            totals["revised_display_changed"] += int(old != new)
    return {"r2_syntax_retained_pairs": dict(paired), "common_starts": totals, "arms": dict(metrics)}


def export_review(folder, pool):
    """Randomized A/B packets. Keep linkage separately from both reviewers."""
    import random
    import csv
    from research.analysis.run_stage_c_controls import _load_dev_diag_samples
    specs = {s["sample_id"]: s["input"]["requirement_prompt"] for s in _load_dev_diag_samples()}
    rng = random.SystemRandom()
    rng.shuffle(pool)
    seen = set()
    strata = Counter()
    picked = []
    for priority, sid, before, candidate, meta in pool:
        identity = (sid, before, candidate)
        if identity in seen or (priority != "trigger" and strata[priority] >= 12):
            continue
        seen.add(identity)
        strata[priority] += 1
        picked.append((sid, before, candidate, meta, priority))
    rng.shuffle(picked)
    key = {}
    packets = folder / "reviewers"
    packets.mkdir()
    (packets / "H2B_REVIEW.md").write_bytes((REPO_ROOT / "research/docs/H2B_REVIEW.md").read_bytes())
    with (packets / "ratings.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["id", "elements", "relations", "constraints", "behavior", "evidence", "uncertainty"])
        for i, (sid, x, y, meta, priority) in enumerate(picked, 1):
            pid = f"PAIR_{i:03}"
            flip = rng.choice([True, False])
            if flip:
                x, y = y, x
            key[pid] = dict(meta, sample=sid, candidate="A" if flip else "B", stratum=priority)
            body = specs[sid]
            for name, src in (("A", x), ("B", y)):
                body += f"\n\n## {name}\n" + "\n".join(f"L{j:03} {line}" for j,line in enumerate(src.splitlines(),1))
            (packets / (pid + ".txt")).write_text(body, encoding="utf-8")
            writer.writerow([pid] + [""] * 6)
    (folder / "private_key.json").write_text(json.dumps(key, indent=2), encoding="utf-8")


def main():
    from research.analysis import rq1_isolation  # noqa: F401
    archives = REPO_ROOT / "research/results/archives"
    path = archives / "stage_c_controls_raw.tar.xz"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    expected = json.loads((archives / "ARCHIVE_MANIFEST.json").read_text())[path.name]
    if digest != expected["sha256"] or not __debug__:
        raise ValueError("Archive mismatch or Python assertions disabled")
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--review-dir", type=Path, help="Fresh local directory outside the repository")
    review = parser.parse_args().review_dir
    if review:
        if review.resolve().is_relative_to(REPO_ROOT):
            raise ValueError("Keep review keys outside Git")
        review.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory() as tmp, tarfile.open(path) as archive:
        archive.extractall(tmp, filter="data")
        root = Path(tmp) / DEFAULT_OUT_DIR.relative_to(REPO_ROOT).with_name("stage_c_controls")
        pool = [] if review else None
        result = {"sha256": digest, "h1": audit_starts(root),
                  "h2b": _run_h2b_offline_counterfactual(root, pool)}
        if review:
            export_review(review, pool)
        print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
