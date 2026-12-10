"""
Offline replay and stratified human-audit packet for evidence-grounded M6
(`static_auditor.audit_model_obligations`) across all 323 valid `vanilla_gcr`
outputs on `split1_dev_diag`.

Zero LLM API calls. Compiles any uncached valid source via pinned local Pilot `0.63.1`
daemon and caches `semantic_model` by `sha256(source)`.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend" / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend" / "src"))

from sysml_workspace.parser import PilotSubprocessValidator

from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned
from research.thesis_agent.static_auditor import audit_model_obligations

DEV_DIAG_PATH = REPO_ROOT / "research" / "data" / "processed" / "split1_dev_diag.jsonl"
BASELINE_DIR = REPO_ROOT / "research" / "results" / "phase2_split1_diag"
OLD_CACHE_PATH = REPO_ROOT / "research" / "data" / "interim" / "rq1_open_coding" / "pilot_cache.json"
CACHE_PATH = REPO_ROOT / "research" / "data" / "interim" / "rq1_open_coding" / "pilot_valid_323_cache.json"
OUT_JSON = REPO_ROOT / "research" / "results" / "rq1_open_coding" / "M6_OFFLINE_AUDIT_323.json"
OUT_MD = REPO_ROOT / "research" / "results" / "rq1_open_coding" / "M6_OFFLINE_AUDIT_323.md"


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _load_cache() -> dict[str, dict[str, Any]]:
    cache: dict[str, dict[str, Any]] = {}
    for path in (OLD_CACHE_PATH, CACHE_PATH):
        if not path.is_file():
            continue
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            for k, v in raw.items():
                if isinstance(v, dict):
                    if isinstance(v.get("semantic_model"), dict):
                        cache[str(k)] = v["semantic_model"]
                    elif isinstance(v.get("entities"), list) and isinstance(v.get("relations"), list):
                        cache[str(k)] = v
    return cache


def _extract_valid_source(rec: dict[str, Any]) -> tuple[str, int]:
    rounds = rec.get("rounds") or []
    for r in reversed(rounds):
        if r.get("valid") and isinstance(r.get("source"), str) and r["source"].strip():
            return str(r["source"]), int(r.get("round") or len(rounds))
    if rounds and isinstance(rounds[-1].get("source"), str):
        return str(rounds[-1]["source"]), int(rounds[-1].get("round") or len(rounds))
    return "", 0


async def _ensure_semantic_models(records: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    cache = _load_cache()
    missing_sources: dict[str, str] = {}
    for item in records:
        h = item["source_sha256"]
        if h not in cache:
            missing_sources[h] = item["source"]

    if missing_sources:
        validator = PilotSubprocessValidator(tooling_dir=TOOLING, use_daemon=True, timeout_seconds=45)
        await validator.warmup()
        try:
            for idx, (h, src) in enumerate(missing_sources.items(), start=1):
                res = await compile_pinned(validator, src)
                if res.valid and isinstance(res.semantic_model, dict):
                    cache[h] = res.semantic_model
                if idx % 50 == 0:
                    print(f"  compiled {idx}/{len(missing_sources)} uncached valid sources...")
        finally:
            await validator.aclose()

        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    return cache


def _compact_relations_preview(sm: dict[str, Any] | None, *, limit: int = 8) -> list[str]:
    if not isinstance(sm, dict):
        return []
    ents = {str(e.get("id")): e for e in (sm.get("entities") or []) if isinstance(e, dict) and e.get("id")}
    interesting = {
        "FlowUsage",
        "SuccessionFlowUsage",
        "ConnectionUsage",
        "InterfaceUsage",
        "BindingConnectorAsUsage",
        "AllocationUsage",
        "TransitionUsage",
        "SuccessionAsUsage",
    }
    out: list[str] = []
    for rel in sm.get("relations") or []:
        if not isinstance(rel, dict) or rel.get("kind") not in interesting:
            continue
        s_ref = rel.get("source") or {}
        t_ref = rel.get("target") or {}
        s_id = str(s_ref.get("id") or "")
        t_id = str(t_ref.get("id") or "")
        s_chain = [str(c.get("name") or c.get("label") or "") for c in (ents.get(s_id, {}).get("chaining_features") or [])]
        t_chain = [str(c.get("name") or c.get("label") or "") for c in (ents.get(t_id, {}).get("chaining_features") or [])]
        s_lbl = ".".join(x for x in s_chain if x) or str(s_ref.get("name") or s_id)
        t_lbl = ".".join(x for x in t_chain if x) or str(t_ref.get("name") or t_id)
        lbl = f" [{rel['name']}]" if rel.get("name") else ""
        out.append(f"{rel['kind']}: {s_lbl} -> {t_lbl}{lbl}")
        if len(out) >= limit:
            break
    return out


async def main() -> None:
    prompts_by_sid: dict[str, str] = {}
    for line in DEV_DIAG_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        prompts_by_sid[str(row["sample_id"])] = str(row["input"]["requirement_prompt"])

    valid_items: list[dict[str, Any]] = []
    for model_dir in sorted(BASELINE_DIR.iterdir()):
        if not model_dir.is_dir():
            continue
        jsonl_path = model_dir / "vanilla_gcr.jsonl"
        if not jsonl_path.is_file():
            continue
        for line in jsonl_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if not rec.get("valid"):
                continue
            src, valid_round = _extract_valid_source(rec)
            if not src.strip():
                continue
            sid = str(rec["sample_id"])
            topo = rec.get("topology") or {}
            valid_items.append(
                {
                    "model": str(rec.get("model") or model_dir.name),
                    "sample_id": sid,
                    "valid_round": valid_round,
                    "entity_f1": float(topo.get("entity_f1") or 0.0),
                    "relation_f1": float(topo.get("relation_f1") or 0.0),
                    "unconnected_port_rate": topo.get("unconnected_port_rate"),
                    "source": src,
                    "source_sha256": _sha256(src),
                    "requirement_prompt": prompts_by_sid[sid],
                }
            )

    print(f"Loaded {len(valid_items)} valid vanilla_gcr outputs across split1_dev_diag.")
    sm_cache = await _ensure_semantic_models(valid_items)

    per_output: list[dict[str, Any]] = []
    totals = Counter()
    by_code: dict[str, Counter[str]] = defaultdict(Counter)
    by_model: dict[str, Counter[str]] = defaultdict(Counter)
    unverifiable_reasons = Counter()
    witness_types = Counter()
    triggered_sids: set[str] = set()
    triggered_by_code_outputs: dict[str, int] = defaultdict(int)
    unconnected_port_notes_total = 0

    for item in valid_items:
        sm = sm_cache.get(item["source_sha256"])
        rep = audit_model_obligations(
            requirement_prompt=item["requirement_prompt"],
            source=item["source"],
            semantic_model=sm,
        )
        obs = rep["obligations"]
        findings = rep["findings"]
        notes = rep["inspection_notes"]
        unconnected_port_notes_total += len(notes)

        summary = rep["summary"]
        totals["outputs"] += 1
        if sm is not None:
            totals["semantic_model_available"] += 1
        totals["total_obligations"] += summary["total_obligations"]
        totals["covered"] += summary["covered"]
        totals["missing"] += summary["missing"]
        totals["unverifiable"] += summary["unverifiable"]
        totals["determinable"] += summary["determinable"]

        has_missing = len(findings) > 0
        if has_missing:
            totals["triggered_outputs"] += 1
            triggered_sids.add(item["sample_id"])
            for code in {str(f["code"]) for f in findings}:
                triggered_by_code_outputs[code] += 1
        if summary["total_obligations"] > 0:
            totals["outputs_with_any_obligation"] += 1
        if summary["determinable"] > 0:
            totals["outputs_with_determinable_obligation"] += 1

        m_cnt = by_model[item["model"]]
        m_cnt["valid_outputs"] += 1
        m_cnt["triggered_outputs"] += int(has_missing)
        m_cnt["total_obligations"] += summary["total_obligations"]
        m_cnt["covered"] += summary["covered"]
        m_cnt["missing"] += summary["missing"]
        m_cnt["unverifiable"] += summary["unverifiable"]

        for ob in obs:
            c = str(ob["code"])
            st = str(ob["status"])
            by_code[c][st] += 1
            by_code[c]["total"] += 1
            if st == "unverifiable":
                unverifiable_reasons[f"{c}::{(ob.get('details') or {}).get('reason', 'unknown')}"] += 1
            elif st == "covered" and isinstance(ob.get("witness"), dict):
                witness_types[f"{c}::{ob['witness'].get('witness_type', 'unknown')}"] += 1

        per_output.append(
            {
                "model": item["model"],
                "sample_id": item["sample_id"],
                "valid_round": item["valid_round"],
                "entity_f1": round(item["entity_f1"], 4),
                "relation_f1": round(item["relation_f1"], 4),
                "unconnected_port_rate": item["unconnected_port_rate"],
                "summary": summary,
                "triggered": has_missing,
                "findings": findings,
                "obligations": obs,
                "inspection_notes_count": len(notes),
                "relations_preview": _compact_relations_preview(sm, limit=8),
            }
        )

    # Build Stratified Human-Audit Packet
    # Bucket A: Triggered (`missing >= 1`) - diverse across codes & sample_ids
    triggered_rows = [r for r in per_output if r["triggered"]]
    bucket_a: list[dict[str, Any]] = []
    seen_a_sids: set[tuple[str, str]] = set()
    for target_code in (
        "explicit_connection_or_flow",
        "explicit_state_transition",
        "behavior_linearized_branch",
        "port_missing_direction",
        "requirement_unformalized",
        "variation_uncoupled_in_constraints",
    ):
        for r in triggered_rows:
            matching_f = [f for f in r["findings"] if f["code"] == target_code]
            if not matching_f:
                continue
            key = (target_code, r["sample_id"])
            if key in seen_a_sids:
                continue
            seen_a_sids.add(key)
            bucket_a.append(
                {
                    "primary_code": target_code,
                    "model": r["model"],
                    "sample_id": r["sample_id"],
                    "entity_f1": r["entity_f1"],
                    "relation_f1": r["relation_f1"],
                    "summary": r["summary"],
                    "missing_findings": matching_f[:3],
                    "relations_preview": r["relations_preview"],
                }
            )
            if sum(1 for x in bucket_a if x["primary_code"] == target_code) >= 5:
                break

    # Bucket B: Untriggered (`0 missing`) - stratified: lowest Entity-F1 + highest unverifiable count
    untriggered_rows = [r for r in per_output if not r["triggered"]]
    bucket_b: list[dict[str, Any]] = []
    seen_b_sids: set[str] = set()
    # B1: Low Entity-F1 untriggered (to probe false negatives / miss rate)
    for r in sorted(untriggered_rows, key=lambda x: (x["entity_f1"], -x["summary"]["unverifiable"])):
        if r["sample_id"] in seen_b_sids:
            continue
        seen_b_sids.add(r["sample_id"])
        bucket_b.append(
            {
                "stratum": "low_entity_f1_untriggered",
                "model": r["model"],
                "sample_id": r["sample_id"],
                "entity_f1": r["entity_f1"],
                "relation_f1": r["relation_f1"],
                "summary": r["summary"],
                "unverifiable_obligations": [ob for ob in r["obligations"] if ob["status"] == "unverifiable"][:3],
                "covered_obligations": [ob for ob in r["obligations"] if ob["status"] == "covered"][:2],
                "inspection_notes_count": r["inspection_notes_count"],
            }
        )
        if len(bucket_b) >= 6:
            break
    # B2: High unverifiable count untriggered
    for r in sorted(untriggered_rows, key=lambda x: (-x["summary"]["unverifiable"], x["entity_f1"])):
        if r["summary"]["unverifiable"] == 0 or r["sample_id"] in seen_b_sids:
            continue
        seen_b_sids.add(r["sample_id"])
        bucket_b.append(
            {
                "stratum": "high_unverifiable_untriggered",
                "model": r["model"],
                "sample_id": r["sample_id"],
                "entity_f1": r["entity_f1"],
                "relation_f1": r["relation_f1"],
                "summary": r["summary"],
                "unverifiable_obligations": [ob for ob in r["obligations"] if ob["status"] == "unverifiable"][:3],
                "covered_obligations": [ob for ob in r["obligations"] if ob["status"] == "covered"][:2],
                "inspection_notes_count": r["inspection_notes_count"],
            }
        )
        if len(bucket_b) >= 12:
            break

    # Bucket C: Legitimate Equivalent Variants (`covered` via Interface/Binding/DefEnds/2hop/ControlNode/Fallback)
    bucket_c: list[dict[str, Any]] = []
    seen_c_keys: set[tuple[str, str]] = set()
    # Prioritize non-trivial equivalent encodings first
    priority_order = [
        "pilot_connector_definition_ends",
        "pilot_relation_2hop",
        "pilot_control_node_transition",
        "source_statement_fallback",
        "pilot_relation",
        "pilot_transition",
    ]
    for wtype in priority_order:
        for r in untriggered_rows:
            cov_hits = [
                ob
                for ob in r["obligations"]
                if ob["status"] == "covered"
                and isinstance(ob.get("witness"), dict)
                and ob["witness"].get("witness_type") == wtype
            ]
            if not cov_hits:
                continue
            key = (wtype, r["sample_id"])
            if key in seen_c_keys:
                continue
            seen_c_keys.add(key)
            bucket_c.append(
                {
                    "witness_type": wtype,
                    "model": r["model"],
                    "sample_id": r["sample_id"],
                    "entity_f1": r["entity_f1"],
                    "covered_example": cov_hits[0],
                }
            )
            if sum(1 for x in bucket_c if x["witness_type"] == wtype) >= 3:
                break
        if len(bucket_c) >= 12:
            break

    total_ob = totals["total_obligations"]
    det_rate = (totals["determinable"] / total_ob) if total_ob else 0.0
    trig_rate = (totals["triggered_outputs"] / totals["outputs"]) if totals["outputs"] else 0.0

    report = {
        "split": "split1_dev_diag",
        "baseline": "vanilla_gcr",
        "valid_outputs_audited": totals["outputs"],
        "semantic_model_available": totals["semantic_model_available"],
        "overall": {
            "total_obligations": total_ob,
            "covered": totals["covered"],
            "missing": totals["missing"],
            "unverifiable": totals["unverifiable"],
            "determinable": totals["determinable"],
            "determinability_rate": round(det_rate, 4),
            "outputs_with_any_obligation": totals["outputs_with_any_obligation"],
            "outputs_with_determinable_obligation": totals["outputs_with_determinable_obligation"],
            "triggered_outputs": totals["triggered_outputs"],
            "trigger_rate": round(trig_rate, 4),
            "triggered_distinct_requirements": len(triggered_sids),
            "triggered_by_code_outputs": dict(triggered_by_code_outputs),
            "unconnected_port_inspection_notes_total": unconnected_port_notes_total,
            "unconnected_port_missing_triggers": 0,
        },
        "by_code": {k: dict(v) for k, v in sorted(by_code.items())},
        "by_model": {k: dict(v) for k, v in sorted(by_model.items())},
        "unverifiable_reasons": dict(unverifiable_reasons.most_common(20)),
        "witness_types": dict(witness_types.most_common(20)),
        "human_audit_packet": {
            "bucket_a_triggered": bucket_a,
            "bucket_b_untriggered": bucket_b,
            "bucket_c_legitimate_variants": bucket_c,
        },
        "per_output": per_output,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Write concise human-review Markdown report
    md_lines = [
        "# M6 Evidence-Grounded Obligation Offline Audit (323 Valid `vanilla_gcr` Outputs, `split1_dev_diag`)",
        "",
        "## 1. Overall Trigger & Determinability Summary",
        "",
        f"- **Valid outputs audited**: `{totals['outputs']}` (Pilot `0.63.1` `semantic_model` available: `{totals['semantic_model_available']}`)",
        f"- **Total extracted obligations**: `{total_ob}` (`covered={totals['covered']}`, `missing={totals['missing']}`, `unverifiable={totals['unverifiable']}`)",
        f"- **Determinability rate** (`(covered + missing) / total`): **`{det_rate * 100:.1f}%`** (`{totals['determinable']} / {total_ob}`)",
        f"- **Outputs with >=1 extracted obligation**: `{totals['outputs_with_any_obligation']} / {totals['outputs']}` (`{totals['outputs_with_any_obligation'] / max(1, totals['outputs']) * 100:.1f}%`)",
        f"- **Outputs with >=1 determinable obligation**: `{totals['outputs_with_determinable_obligation']} / {totals['outputs']}` (`{totals['outputs_with_determinable_obligation'] / max(1, totals['outputs']) * 100:.1f}%`)",
        f"- **Trigger rate (`missing >= 1`)**: **`{totals['triggered_outputs']} / {totals['outputs']}` (`{trig_rate * 100:.1f}%`)** across **`{len(triggered_sids)}`** distinct requirements",
        f"- **Unconnected port inspection notes**: `{unconnected_port_notes_total}` (all `status=\"unverifiable\"`, **`0` triggered as `missing`**)",
        "",
        "## 2. Breakdown by Obligation Code",
        "",
        "| Code | Total | Covered | Missing | Unverifiable | Determinability | Triggered Outputs |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for code, cnt in sorted(by_code.items()):
        det = cnt["covered"] + cnt["missing"]
        dr = (det / cnt["total"] * 100.0) if cnt["total"] else 0.0
        md_lines.append(
            f"| `{code}` | {cnt['total']} | {cnt['covered']} | {cnt['missing']} | {cnt['unverifiable']} | {dr:.1f}% | {triggered_by_code_outputs.get(code, 0)} |"
        )

    md_lines.extend(
        [
            "",
            "## 3. Breakdown by Model",
            "",
            "| Model | Valid | Triggered | Trigger Rate | Covered | Missing | Unverifiable |",
            "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for model, cnt in sorted(by_model.items()):
        tr = cnt["triggered_outputs"] / max(1, cnt["valid_outputs"]) * 100.0
        md_lines.append(
            f"| `{model}` | {cnt['valid_outputs']} | {cnt['triggered_outputs']} | {tr:.1f}% | {cnt['covered']} | {cnt['missing']} | {cnt['unverifiable']} |"
        )

    md_lines.extend(["", "## 4. Bucket A — Triggered (`missing >= 1`) Sample Cases for False-Positive Audit", ""])
    for idx, row in enumerate(bucket_a, start=1):
        f0 = row["missing_findings"][0]
        md_lines.append(
            f"### A{idx}. `{row['model']}` / `{row['sample_id']}` (`{row['primary_code']}`, Ent-F1={row['entity_f1']}, Rel-F1={row['relation_f1']})"
        )
        if f0.get("requirement_sentence"):
            md_lines.append(f"- **Requirement sentence**: {f0['requirement_sentence']}")
        md_lines.append(f"- **Target**: `{f0['target']}`")
        md_lines.append(f"- **Audit message**: {f0['message']}")
        if row["relations_preview"]:
            md_lines.append(f"- **Observed Pilot relations (preview)**: `{'; '.join(row['relations_preview'][:4])}`")
        md_lines.append("")

    md_lines.extend(["## 5. Bucket B — Untriggered (`0 missing`) Sample Cases for Miss-Rate Audit", ""])
    for idx, row in enumerate(bucket_b, start=1):
        md_lines.append(
            f"### B{idx}. `{row['model']}` / `{row['sample_id']}` (`{row['stratum']}`, Ent-F1={row['entity_f1']}, Rel-F1={row['relation_f1']})"
        )
        s = row["summary"]
        md_lines.append(
            f"- **Summary**: `total={s['total_obligations']}`, `covered={s['covered']}`, `missing={s['missing']}`, `unverifiable={s['unverifiable']}`, `unconnected_port_notes={row['inspection_notes_count']}`"
        )
        for u in row["unverifiable_obligations"][:2]:
            md_lines.append(f"- **Unverifiable**: `[{u['code']}] {u['target']}` -> {u['message']}")
        for c in row["covered_obligations"][:1]:
            md_lines.append(f"- **Covered**: `[{c['code']}] {c['target']}` -> {c['message']}")
        md_lines.append("")

    md_lines.extend(["## 6. Bucket C — Legitimate Equivalent Variants Recognized as `covered`", ""])
    for idx, row in enumerate(bucket_c, start=1):
        ce = row["covered_example"]
        md_lines.append(
            f"### C{idx}. `{row['model']}` / `{row['sample_id']}` (`{row['witness_type']}`, Ent-F1={row['entity_f1']})"
        )
        if ce.get("requirement_sentence"):
            md_lines.append(f"- **Requirement sentence**: {ce['requirement_sentence']}")
        md_lines.append(f"- **Target**: `{ce['target']}`")
        md_lines.append(f"- **Witness**: `{json.dumps(ce.get('witness'), ensure_ascii=False)}`")
        md_lines.append("")

    OUT_MD.write_text("\n".join(md_lines), encoding="utf-8")
    print(json.dumps(report["overall"], indent=2, ensure_ascii=False))
    print("\nBy code:", json.dumps(report["by_code"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
