"""New H1 input equivalence, clause coverage, and separate historical outcome sensitivity."""
from collections import Counter, defaultdict
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from research.analysis import rq1_isolation  # noqa: F401
from research.analysis.audit_stage_c_protocol import ARMS
from research.analysis.paired_review import paired, holm
from research.analysis.run_stage_c_controls import (
    REPO_ROOT, DEFAULT_OUT_DIR, STAGE_C_MODELS, _load_dev_diag_samples,
    _load_jsonl_map, _model_slug, _classify_r1_stratum)
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.pool0_retriever import select_pool0_cards
from research.thesis_agent.retention import inspect_clauses, named_anchors, evidence_tier
from research.thesis_agent.scope_guard import compute_repair_route_and_scope
from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult


def run(root):
    samples = {s["sample_id"]: s["input"]["requirement_prompt"] for s in _load_dev_diag_samples()}
    cfg = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False)
    counts, covered, rows = Counter(), set(), defaultdict(list)
    covered_non_container, compiled_reqs, anchored = set(), set(), set()
    m6 = json.loads((REPO_ROOT / "research/results/rq1_open_coding/M6_OFFLINE_AUDIT_323.json").read_text())
    tiers = Counter()
    for row in m6["per_output"]:
        for ob in row["obligations"]:
            tiers[ob["status"] + "/" + evidence_tier(samples[row["sample_id"]], ob)] += 1
    for model in STAGE_C_MODELS:
        slug = _model_slug(model)
        c0 = _load_jsonl_map(root / "c0_r1_states" / slug / "r1_states.jsonl")
        if c0.keys() != samples.keys():
            raise ValueError("Different development cohorts")
        arms = [_load_jsonl_map(root / "h1_staged_diagnostics" / a / slug / "thesis_agent.jsonl")
                for a in ARMS[:3]]
        for sid, rec in c0.items():
            init = rec["rounds"][0]
            src = init["source"]
            if rec["valid"]:
                compiled_reqs.add(sid)
                state = SimpleNamespace(valid=True, source=src, semantic_model=init.get("semantic_model"))
                if named_anchors(samples[sid], state):
                    counts["outputs_with_named_lead"] += 1
                    anchored.add(sid)
                counts["usable_graphs"] += bool(init.get("semantic_model"))
                clauses = inspect_clauses(samples[sid], state)
                obs = [x["status"] for x in clauses.values()]
                counts["compiled_outputs"] += 1
                counts.update(obs)
                any_ev = any(v != "unverifiable" for v in obs)
                non_cont_ev = any(
                    x["status"] != "unverifiable" and x["projection"] != "named_container"
                    for x in clauses.values()
                )
                for x in clauses.values():
                    if x["status"] != "unverifiable":
                        if x["projection"] == "named_container":
                            counts["covered_container_obligations"] += 1
                        else:
                            counts["covered_non_container_obligations"] += 1
                if any_ev:
                    covered.add(sid)
                    counts["outputs_with_any_evidence"] += 1
                    if non_cont_ev:
                        covered_non_container.add(sid)
                        counts["outputs_with_non_container_evidence"] += 1
                    else:
                        counts["outputs_with_container_only_evidence"] += 1
                continue
            if _classify_r1_stratum(rec, cfg)[0] != "syntax_blocked":
                continue
            counts["syntax_starts"] += 1
            result = SysMLValidationResult(valid=False, diagnostics=tuple(
                SysMLDiagnostic(**d) for d in init["diagnostics"]))
            common, flags = [], []
            for arm, mode in zip(arms, ARMS[:3], strict=True):
                row = arm[sid]
                if row["rounds"][0]["source"] != src:
                    raise ValueError("Unpaired start")
                route = compute_repair_route_and_scope(source=src, extracted_ok=True, truncated=False,
                    val_result=result, config=replace(cfg, diagnostic_mode=mode))
                cards = select_pool0_cards(requirement_prompt=samples[sid],
                    diagnostics=route["retrieval_diagnostics"], max_cards=cfg.max_path_bc_cards)
                common.append((cards, route["retrieval_diagnostics"], route["syntax_windows"], route["diagnostic_cap"]))
                step = row["agent_audit"]["round_audits"][1]
                flags.append(bool(step["accepted"] and step["candidate_extracted_ok"]
                                  and not row["rounds"][1]["llm"]["truncated"] and step["candidate_syntax_errors"] == 0))
            if not common[0] == common[1] == common[2]:
                raise ValueError("Different retrieval, cap, cards or windows")
            counts["matched_triplets"] += 1
            for i, label in enumerate(("filter", "cluster")):
                rows[label].append((sid, model, flags[i], flags[i+1]))
    if counts["syntax_starts"] != 100 or counts["compiled_outputs"] != 131:
        raise ValueError("Unexpected archive size")
    history, ps = {}, {}
    for label, data in rows.items():
        history[label] = {"pooled": paired(data)}
        for model in STAGE_C_MODELS:
            result = paired([x for x in data if x[1] == model])
            history[label][model] = result
            ps[label + "/" + model] = result["p_exact"]
    return dict(
        offline=counts,
        m6_323_tiers=tiers,
        unique_compiled_requirements=len(compiled_reqs),
        requirements_with_named_lead=len(anchored),
        requirements_with_any_evidence=len(covered),
        requirements_with_non_container_evidence=len(covered_non_container),
        historical_only=history,
        historical_holm=holm(ps),
    )


if __name__ == "__main__":
    directory = REPO_ROOT / "research/results/archives"
    path = directory / "stage_c_controls_raw.tar.xz"
    if sha256(path.read_bytes()).hexdigest() != json.loads(
            (directory / "ARCHIVE_MANIFEST.json").read_text())[path.name]["sha256"]:
        raise ValueError("Archive mismatch")
    with TemporaryDirectory() as tmp, tarfile.open(path) as archive:
        archive.extractall(tmp, filter="data")
        print(json.dumps(run(Path(tmp)/DEFAULT_OUT_DIR.relative_to(REPO_ROOT).with_name("stage_c_controls")),
                         indent=2, sort_keys=True))
