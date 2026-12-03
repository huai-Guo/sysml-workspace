"""
Phase 1 (D6): Automated Anti-Leakage, Schema, Prompt Gate, and Pilot 0.63.1 Integrity Tests.
"""
from __future__ import annotations

import asyncio
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))
sys.path.insert(0, str(REPO_ROOT / "research" / "data_pipeline"))

from build_corpus_d1_d3 import code_tokens, jaccard, norm_sha256, raw_sha256
from sysml_workspace.parser import PilotSubprocessValidator
from validate_d4_prompts import find_forbidden_leaks

PROCESSED_DIR = REPO_ROOT / "research" / "data" / "processed"
INTERIM_DIR = REPO_ROOT / "research" / "data" / "interim"
TOOLING_DIR = REPO_ROOT / "backend" / "tooling" / "sysml-validator"


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_manifest_counts_and_checksums() -> None:
    manifest = json.loads((PROCESSED_DIR / "SPLIT_MANIFEST.json").read_text(encoding="utf-8"))
    lock = json.loads((TOOLING_DIR / "upstream.lock.json").read_text(encoding="utf-8"))
    assert manifest["validator"]["version"] == lock["pilotVersion"]
    assert manifest["validator"]["tag"] == lock["tag"]
    assert manifest["split_seed"] == 42

    expected_counts = {
        "pool0_syntax_cards": 18,
        "split1_dev_diag": 75,
        "split1_dev_val": 19,
        "split2a_blind_sysmbench": 118,
        "split2b_blind_revise": 30,
    }
    all_ids: list[str] = []
    for key, exp_count in expected_counts.items():
        info = manifest["files"][key]
        fpath = REPO_ROOT / info["path"]
        assert fpath.is_file(), f"Missing frozen file: {fpath}"
        digest = hashlib.sha256(fpath.read_bytes()).hexdigest()
        assert digest == info["sha256"], f"SHA256 mismatch on {key}"
        rows = _load_jsonl(fpath)
        assert len(rows) == info["count"] == exp_count
        for row in rows:
            rid = row.get("sample_id") or row.get("card_id")
            assert isinstance(rid, str) and rid
            all_ids.append(rid)

    assert len(all_ids) == len(set(all_ids)), "Duplicate sample_id/card_id across frozen splits"


def test_zero_exact_overlap_and_strict_jaccard_isolation() -> None:
    pool0 = _load_jsonl(PROCESSED_DIR / "pool0_syntax_cards.jsonl")
    s1_diag = _load_jsonl(PROCESSED_DIR / "split1_dev_diag.jsonl")
    s1_val = _load_jsonl(PROCESSED_DIR / "split1_dev_val.jsonl")
    s2a = _load_jsonl(PROCESSED_DIR / "split2a_blind_sysmbench.jsonl")
    s2b = _load_jsonl(PROCESSED_DIR / "split2b_blind_revise.jsonl")

    def extract_hashes(rows: list[dict[str, Any]], include_base: bool = False) -> set[str]:
        out: set[str] = set()
        for r in rows:
            if "norm_sha256" in r:
                out.add(r["norm_sha256"])
                out.add(r["source_sha256"])
            else:
                out.add(r["reference"]["norm_sha256"])
                out.add(r["reference"]["source_sha256"])
                if include_base:
                    out.add(r["reference"]["base_norm_sha256"])
                    out.add(r["reference"]["base_source_sha256"])
        return out

    groups = {
        "pool0": extract_hashes(pool0),
        "split1_diag": extract_hashes(s1_diag),
        "split1_val": extract_hashes(s1_val),
        "split2a": extract_hashes(s2a),
        "split2b": extract_hashes(s2b, include_base=True),
    }
    keys = list(groups)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            assert not (groups[keys[i]] & groups[keys[j]]), (
                f"Hash overlap detected between {keys[i]} and {keys[j]}"
            )

    s1_toks = [code_tokens(r["reference"]["sysml_source"]) for r in s1_diag + s1_val]
    s2a_toks = [code_tokens(r["reference"]["sysml_source"]) for r in s2a]
    s2b_base_toks = [code_tokens(r["input"]["base_sysml"]) for r in s2b]
    s2b_target_toks = [code_tokens(r["reference"]["sysml_source"]) for r in s2b]
    p0_toks = [code_tokens(r["sysml_source"]) for r in pool0]

    assert max(jaccard(a, b) for a in s1_toks for b in s2a_toks) < 0.50
    assert max(jaccard(a, b) for a in s1_toks for b in s2b_base_toks) < 0.50
    assert max(jaccard(a, b) for a in s1_toks for b in s2b_target_toks) < 0.50
    assert max(jaccard(a, b) for a in p0_toks for b in s1_toks) < 0.45
    assert max(jaccard(a, b) for a in p0_toks for b in s2a_toks) < 0.45
    assert max(jaccard(a, b) for a in p0_toks for b in s2b_target_toks) < 0.45

    audit_path = INTERIM_DIR / "sysmbench_audit.jsonl"
    if audit_path.is_file():
        all_smb_toks = [code_tokens(r["reference"]["sysml_source"]) for r in _load_jsonl(audit_path)]
        assert max(jaccard(a, b) for a in s1_toks for b in all_smb_toks) < 0.50


def test_prompts_and_split2b_categories() -> None:
    s1 = _load_jsonl(PROCESSED_DIR / "split1_dev_diag.jsonl") + _load_jsonl(PROCESSED_DIR / "split1_dev_val.jsonl")
    for r in s1:
        prompt = r["input"]["requirement_prompt"]
        words = len(prompt.split())
        assert 90 <= words <= 160, f"{r['sample_id']} words={words}"
        assert not find_forbidden_leaks(prompt), f"{r['sample_id']} leaked syntax"
        assert r["provenance"]["prompt_origin"] == "expert_authored_d4_verified"

    s2a = _load_jsonl(PROCESSED_DIR / "split2a_blind_sysmbench.jsonl")
    for r in s2a:
        assert r["input"]["requirement_prompt"].strip()
        assert r["provenance"]["prompt_origin"] == "human_original_verbatim"

    s2b = _load_jsonl(PROCESSED_DIR / "split2b_blind_revise.jsonl")
    cats = Counter(r["revise_category"] for r in s2b)
    assert dict(cats) == {
        "add_nested_part": 8,
        "add_conjugated_port_connection": 8,
        "add_state_transition": 7,
        "add_requirement_trace": 7,
    }
    for r in s2b:
        prompt = r["input"]["requirement_prompt"]
        words = len(prompt.split())
        assert 40 <= words <= 130, f"{r['sample_id']} words={words}"
        assert not find_forbidden_leaks(prompt), f"{r['sample_id']} leaked syntax"
        assert norm_sha256(r["input"]["base_sysml"]) != norm_sha256(r["reference"]["sysml_source"])


def test_all_frozen_models_compile_with_pilot_and_split2b_preserves_ast() -> None:
    pool0 = _load_jsonl(PROCESSED_DIR / "pool0_syntax_cards.jsonl")
    s1 = _load_jsonl(PROCESSED_DIR / "split1_dev_diag.jsonl") + _load_jsonl(PROCESSED_DIR / "split1_dev_val.jsonl")
    s2a = _load_jsonl(PROCESSED_DIR / "split2a_blind_sysmbench.jsonl")
    s2b = _load_jsonl(PROCESSED_DIR / "split2b_blind_revise.jsonl")

    async def _run() -> None:
        validator = PilotSubprocessValidator(tooling_dir=TOOLING_DIR, use_daemon=True, timeout_seconds=30)
        await validator.warmup()
        try:
            for c in pool0:
                res = await validator.validate(c["sysml_source"])
                assert res.valid and res.semantic_model is not None, f"Pool0 invalid: {c['card_id']}"

            for r in s1 + s2a:
                res = await validator.validate(r["reference"]["sysml_source"])
                assert res.valid and res.semantic_model is not None, f"Sample invalid: {r['sample_id']}"

            for r in s2b:
                rb = await validator.validate(r["input"]["base_sysml"])
                rt = await validator.validate(r["reference"]["sysml_source"])
                assert rb.valid and rb.semantic_model is not None, f"2B base invalid: {r['sample_id']}"
                assert rt.valid and rt.semantic_model is not None, f"2B target invalid: {r['sample_id']}"
                b_ents = rb.semantic_model.get("entities") or []
                t_ents = rt.semantic_model.get("entities") or []
                assert len(t_ents) > len(b_ents), f"2B did not add AST entities: {r['sample_id']}"
                b_q = {e.get("qualified_name") for e in b_ents if e.get("qualified_name")}
                t_q = {e.get("qualified_name") for e in t_ents if e.get("qualified_name")}
                assert not (b_q - t_q), f"2B lost base entities in {r['sample_id']}: {sorted(b_q - t_q)}"
        finally:
            await validator.aclose()

    asyncio.run(_run())
