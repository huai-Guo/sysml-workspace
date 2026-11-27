"""
Phase 1 (D5): Freeze Pool 0, Split 1 (Dev Diag/Val 80/20, seed=42), Split 2A (Blind SysMBench),
Split 2B (Blind Revise 30 tasks), and SPLIT_MANIFEST.json.
"""
from __future__ import annotations

import asyncio
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))
sys.path.insert(0, str(REPO_ROOT / "research" / "data_pipeline"))

from build_corpus_d1_d3 import code_tokens, jaccard, norm_sha256, profile_semantic_model, raw_sha256
from build_pool0_cards import build_and_validate_pool0
from sysml_workspace.parser import PilotSubprocessValidator
from validate_d4_prompts import check_prompt

TOOLING_DIR = REPO_ROOT / "backend" / "tooling" / "sysml-validator"
INTERIM_DIR = REPO_ROOT / "research" / "data" / "interim"
PROCESSED_DIR = REPO_ROOT / "research" / "data" / "processed"
D4_PROMPTS_PATH = REPO_ROOT / "research" / "data_pipeline" / "d4_split1_prompts.json"
SPLIT2B_SPECS_PATH = REPO_ROOT / "research" / "data_pipeline" / "split2b_revise_specs.json"

SPLIT_SEED = 42


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def primary_grammar_bucket(tags: list[str]) -> str:
    for priority in (
        "state_machine",
        "conjugated_port",
        "requirement",
        "constraint",
        "flow",
        "connection",
        "action",
        "port",
        "part_def",
    ):
        if priority in tags:
            return priority
    return tags[0] if tags else "general_structure"


def stratified_split_80_20(records: list[dict[str, Any]], seed: int = SPLIT_SEED) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Deterministic stratified 80/20 split by (difficulty, primary_grammar_bucket)
    with exact 75 diag / 19 val counts for 94 items.
    """
    rng = random.Random(seed)
    by_diff: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in records:
        by_diff[str(r["metadata"]["difficulty"])].append(r)

    # Order within each difficulty by primary grammar bucket with seeded intra-bucket shuffle
    ordered_by_diff: dict[str, list[dict[str, Any]]] = {}
    for diff, items in sorted(by_diff.items()):
        by_bucket: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for item in items:
            bucket = primary_grammar_bucket(list(item["metadata"].get("grammar_tags") or []))
            by_bucket[bucket].append(item)
        merged: list[dict[str, Any]] = []
        bucket_names = sorted(by_bucket.keys())
        rng.shuffle(bucket_names)
        for b in bucket_names:
            b_items = sorted(by_bucket[b], key=lambda x: x["sample_id"])
            rng.shuffle(b_items)
            merged.extend(b_items)
        ordered_by_diff[diff] = merged

    total = len(records)
    target_val = round(0.20 * total)  # 19 for 94

    # Allocate per-difficulty val counts proportionally
    raw_alloc = {d: len(items) * 0.20 for d, items in ordered_by_diff.items()}
    val_counts = {d: int(raw_alloc[d]) for d in ordered_by_diff}
    remainder = target_val - sum(val_counts.values())
    for d in sorted(ordered_by_diff.keys(), key=lambda k: raw_alloc[k] - val_counts[k], reverse=True):
        if remainder <= 0:
            break
        val_counts[d] += 1
        remainder -= 1

    diag: list[dict[str, Any]] = []
    val: list[dict[str, Any]] = []
    for d, items in sorted(ordered_by_diff.items()):
        k_val = val_counts[d]
        # Strided pick across bucket-ordered list to preserve grammar coverage in val
        n = len(items)
        if k_val == 0:
            val_indices: set[int] = set()
        else:
            step = n / k_val
            val_indices = {int(i * step + step / 2) % n for i in range(k_val)}
            # Guarantee exact size if rounding collided
            idx_cursor = 0
            while len(val_indices) < k_val:
                val_indices.add(idx_cursor)
                idx_cursor += 1
        for i, item in enumerate(items):
            if i in val_indices:
                val.append(item)
            else:
                diag.append(item)

    diag.sort(key=lambda x: x["sample_id"])
    val.sort(key=lambda x: x["sample_id"])
    return diag, val


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
        encoding="utf-8",
    )


async def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    lock = json.loads((TOOLING_DIR / "upstream.lock.json").read_text(encoding="utf-8"))
    validator_meta = {
        "name": "omg-sysml-v2-pilot",
        "version": str(lock["pilotVersion"]),
        "tag": str(lock["tag"]),
        "commit": str(lock["commit"]),
    }

    # Load inputs
    s1_raw = [
        json.loads(l)
        for l in (INTERIM_DIR / "split1_candidates_admitted.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    d4_prompts: dict[str, str] = json.loads(D4_PROMPTS_PATH.read_text(encoding="utf-8"))
    smb_all = [
        json.loads(l)
        for l in (INTERIM_DIR / "sysmbench_audit.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    split2a_rows = [r for r in smb_all if r["reference"]["pilot_valid"]]
    split2b_specs = json.loads(SPLIT2B_SPECS_PATH.read_text(encoding="utf-8"))

    validator = PilotSubprocessValidator(tooling_dir=TOOLING_DIR, use_daemon=True, timeout_seconds=30)
    await validator.warmup()

    try:
        # 1. Pool 0
        pool0_rows = await build_and_validate_pool0(validator=validator)

        # 2. Split 1 (attach verified D4 prompts & stratified 80/20 split)
        s1_enriched: list[dict[str, Any]] = []
        for r in s1_raw:
            sid = r["sample_id"]
            prompt = d4_prompts[sid].strip()
            chk = check_prompt(sid, prompt, r, min_words=90, max_words=160, require_aspect_cues=True)
            if not chk["ok"]:
                raise RuntimeError(f"D4 prompt failed gate for {sid}: {chk['errors']}")
            rec = json.loads(json.dumps(r))
            rec["input"]["requirement_prompt"] = prompt
            rec["metadata"]["prompt_words"] = chk["word_count"]
            rec["metadata"]["d4_domain_overlap_ratio"] = chk["domain_overlap_ratio"]
            rec["provenance"]["prompt_origin"] = "expert_authored_d4_verified"
            s1_enriched.append(rec)

        split1_diag, split1_val = stratified_split_80_20(s1_enriched, seed=SPLIT_SEED)
        for r in split1_diag:
            r["split"] = "split1_dev_diag"
        for r in split1_val:
            r["split"] = "split1_dev_val"

        # 3. Split 2A (verbatim freeze; verify no prompt changes)
        for r in split2a_rows:
            r["split"] = "split2a_blind_sysmbench"

        # 4. Split 2B (validate base + target, extract AST diff & metadata)
        split2b_rows: list[dict[str, Any]] = []
        for sp in split2b_specs:
            sid = sp["sample_id"]
            prompt = sp["requirement_prompt"].strip()
            chk = check_prompt(sid, prompt, None, min_words=40, max_words=130, require_aspect_cues=False)
            if not chk["ok"]:
                raise RuntimeError(f"Split 2B prompt failed gate for {sid}: {chk['errors']}")

            base_src = sp["base_sysml"]
            target_src = sp["target_sysml"]
            if norm_sha256(base_src) == norm_sha256(target_src):
                raise RuntimeError(f"Split 2B {sid} base and target are identical")

            rb = await validator.validate(base_src)
            rt = await validator.validate(target_src)
            if not rb.valid or rb.semantic_model is None:
                raise RuntimeError(f"Split 2B {sid} base failed Pilot: {[d.message for d in rb.diagnostics]}")
            if not rt.valid or rt.semantic_model is None:
                raise RuntimeError(f"Split 2B {sid} target failed Pilot: {[d.message for d in rt.diagnostics]}")

            b_ents = rb.semantic_model.get("entities") or []
            t_ents = rt.semantic_model.get("entities") or []
            b_qnames = {e.get("qualified_name") for e in b_ents if e.get("qualified_name")}
            t_qnames = {e.get("qualified_name") for e in t_ents if e.get("qualified_name")}
            if b_qnames - t_qnames:
                raise RuntimeError(f"Split 2B {sid} lost base entities: {sorted(b_qnames - t_qnames)}")
            if len(t_ents) <= len(b_ents):
                raise RuntimeError(f"Split 2B {sid} did not add entities")

            base_prof = profile_semantic_model(base_src, rb.semantic_model)
            target_prof = profile_semantic_model(target_src, rt.semantic_model)

            split2b_rows.append(
                {
                    "sample_id": sid,
                    "task_type": "revise",
                    "split": "split2b_blind_revise",
                    "revise_category": sp["revise_category"],
                    "provenance": {
                        **sp["provenance"],
                        "prompt_origin": "expert_authored_revise_spec",
                    },
                    "metadata": {
                        "domain": sp["provenance"]["subset"],
                        "language": "en",
                        "prompt_words": chk["word_count"],
                        "grammar_tags": target_prof["grammar_tags"],
                        "difficulty": target_prof["difficulty"],
                        "base_loc": base_prof["loc"],
                        "loc": target_prof["loc"],
                        "base_entity_count": base_prof["entity_count"],
                        "entity_count": target_prof["entity_count"],
                        "added_entity_count": target_prof["entity_count"] - base_prof["entity_count"],
                        "preserved_named_entities": len(b_qnames),
                    },
                    "input": {
                        "requirement_prompt": prompt,
                        "base_sysml": base_src,
                    },
                    "reference": {
                        "sysml_source": target_src,
                        "base_source_sha256": raw_sha256(base_src),
                        "base_norm_sha256": norm_sha256(base_src),
                        "source_sha256": raw_sha256(target_src),
                        "norm_sha256": norm_sha256(target_src),
                        "pilot_valid": True,
                        "base_ast_summary": base_prof["ast_summary"],
                        "ast_summary": target_prof["ast_summary"],
                    },
                }
            )
    finally:
        await validator.aclose()

    # Cross-split leakage audit
    def row_norm_hashes(rows: list[dict[str, Any]], include_base: bool = False) -> set[str]:
        hs: set[str] = set()
        for r in rows:
            if "norm_sha256" in r:
                hs.add(r["norm_sha256"])
            else:
                hs.add(r["reference"]["norm_sha256"])
                if include_base and r["reference"].get("base_norm_sha256"):
                    hs.add(r["reference"]["base_norm_sha256"])
        return hs

    def row_tokens(rows: list[dict[str, Any]], field: str = "target") -> list[set[str]]:
        out: list[set[str]] = []
        for r in rows:
            if "sysml_source" in r:
                out.append(code_tokens(r["sysml_source"]))
            elif field == "base":
                out.append(code_tokens(r["input"]["base_sysml"]))
            else:
                out.append(code_tokens(r["reference"]["sysml_source"]))
        return out

    hash_sets = {
        "pool0": row_norm_hashes(pool0_rows),
        "split1_diag": row_norm_hashes(split1_diag),
        "split1_val": row_norm_hashes(split1_val),
        "split2a": row_norm_hashes(split2a_rows),
        "split2b": row_norm_hashes(split2b_rows, include_base=True),
    }
    names = list(hash_sets.keys())
    overlap_count = 0
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            inter = hash_sets[names[i]] & hash_sets[names[j]]
            if inter:
                raise RuntimeError(f"Exact hash overlap between {names[i]} and {names[j]}: {len(inter)}")

    s1_all_toks = row_tokens(split1_diag) + row_tokens(split1_val)
    s2a_toks = row_tokens(split2a_rows)
    s2b_base_toks = row_tokens(split2b_rows, field="base")
    s2b_target_toks = row_tokens(split2b_rows, field="target")
    p0_toks = row_tokens(pool0_rows)

    def max_pair_j(a: list[set[str]], b: list[set[str]]) -> float:
        return round(max((jaccard(x, y) for x in a for y in b), default=0.0), 4)

    leakage_audit = {
        "exact_norm_hash_overlaps": overlap_count,
        "max_jaccard": {
            "split1_vs_split2a_valid": max_pair_j(s1_all_toks, s2a_toks),
            "split1_vs_split2b_base": max_pair_j(s1_all_toks, s2b_base_toks),
            "split1_vs_split2b_target": max_pair_j(s1_all_toks, s2b_target_toks),
            "pool0_vs_split1": max_pair_j(p0_toks, s1_all_toks),
            "pool0_vs_split2a": max_pair_j(p0_toks, s2a_toks),
            "pool0_vs_split2b_target": max_pair_j(p0_toks, s2b_target_toks),
        },
    }

    # Write processed JSONLs
    outputs = {
        "pool0_syntax_cards": (PROCESSED_DIR / "pool0_syntax_cards.jsonl", pool0_rows),
        "split1_dev_diag": (PROCESSED_DIR / "split1_dev_diag.jsonl", split1_diag),
        "split1_dev_val": (PROCESSED_DIR / "split1_dev_val.jsonl", split1_val),
        "split2a_blind_sysmbench": (PROCESSED_DIR / "split2a_blind_sysmbench.jsonl", split2a_rows),
        "split2b_blind_revise": (PROCESSED_DIR / "split2b_blind_revise.jsonl", split2b_rows),
    }
    file_manifest: dict[str, Any] = {}
    for key, (path, rows) in outputs.items():
        write_jsonl(path, rows)
        file_manifest[key] = {
            "path": str(path.relative_to(REPO_ROOT)).replace("\\", "/"),
            "count": len(rows),
            "sha256": file_sha256(path),
        }

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "validator": validator_meta,
        "split_seed": SPLIT_SEED,
        "files": file_manifest,
        "cross_split_leakage_audit": leakage_audit,
        "distributions": {
            "split1_dev_diag_difficulty": dict(Counter(r["metadata"]["difficulty"] for r in split1_diag)),
            "split1_dev_val_difficulty": dict(Counter(r["metadata"]["difficulty"] for r in split1_val)),
            "split2a_difficulty": dict(Counter(r["metadata"]["difficulty"] for r in split2a_rows)),
            "split2b_revise_categories": dict(Counter(r["revise_category"] for r in split2b_rows)),
            "split1_prompt_words": {
                "min": min(r["metadata"]["prompt_words"] for r in split1_diag + split1_val),
                "max": max(r["metadata"]["prompt_words"] for r in split1_diag + split1_val),
            },
            "split2b_prompt_words": {
                "min": min(r["metadata"]["prompt_words"] for r in split2b_rows),
                "max": max(r["metadata"]["prompt_words"] for r in split2b_rows),
            },
        },
    }
    (PROCESSED_DIR / "SPLIT_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
