"""Prospective single-batch review, exact local intervention replay and sealing.

No automatic root inference: case plans are explicitly reviewed by Coder 1 (agent).
A seal is write-once; later batches cannot be opened until its digest is verified.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
from dataclasses import asdict
from datetime import UTC, datetime

from causal_triage import PilotSubprocessValidator
from rq1_common import INTERIM, OUT, ROOT, dump_json, file_sha, load_jsonl, sha
from sysml_workspace.parser.validator import SysMLValidatorError

PRIORITY = [
    "C1.1",
    "C1.2",
    "C2.1",
    "C2.2",
    "C2.3",
    "C3.1",
    "C3.2",
    "C3.3",
    "C3.4",
    "C4.1",
    "C4.2",
    "C4.3",
]
DEFINITIONS = [
    (
        "C1.1",
        "输出截断或空输出",
        "Empty extraction or explicit output-budget truncation; never invent continuation.",
    ),
    (
        "C1.2",
        "具体语法与关键字错误",
        "Concrete syntax, missing import visibility, keyword or malformed expression blocking parse.",
    ),
    (
        "C2.1",
        "缺失标准库导入",
        "A symbol empirically present in pinned 0.63.1 resolves after a valid targeted import.",
    ),
    (
        "C2.2",
        "作用域与访问路径错误",
        "An existing model element is inaccessible due to namespace, visibility or general feature path.",
    ),
    (
        "C2.3",
        "符号名称或库版本不匹配",
        "Unavailable pinned library symbol, misspelling or incompatible dialect name; not missing import.",
    ),
    (
        "C3.1",
        "元类或定义/使用错配",
        "Incompatible metaclass in type position or usage substituted for definition, including missing new.",
    ),
    (
        "C3.2",
        "固定绑定值与可覆盖默认值冲突",
        "A fixed parent binding is overridden without an overridable default.",
    ),
    (
        "C3.3",
        "特化、重定义或成员约束冲突",
        "Specialization/redefinition direction, constantness or member constraints violated.",
    ),
    (
        "C3.4",
        "个体定义基数约束",
        "An individual usage lacks exactly one individual definition; retained separately from C3.1.",
    ),
    (
        "C4.1",
        "连接或接口端点元数与共轭错误",
        "Connector/interface end arity or conjugation contract violated.",
    ),
    (
        "C4.2",
        "流端点特征路径未具体化",
        "Flow endpoints must designate concrete transferred features; separate from general scope paths.",
    ),
    (
        "C4.3",
        "行为、分析与需求契约违规",
        "Behavior/case/requirement statement operands or subject roles violate a contract.",
    ),
    (
        "S1.1",
        "接口或数据流遗漏",
        "A written interface or data-flow obligation is missing or weakened.",
    ),
    (
        "S1.2",
        "行为顺序或状态迁移遗漏",
        "A written sequencing or state-transition obligation is missing; empirical only if observed.",
    ),
    (
        "S1.3",
        "约束、目标或追溯遗漏",
        "A written constraint, objective, temporal coupling or traceability obligation is missing.",
    ),
    (
        "S1.4",
        "结构主体或共享引用缺失",
        "A required structure or shared identity reference is absent.",
    ),
    (
        "S0.1",
        "书面需求已有源码覆盖",
        "Written obligations have auditable source anchors; not formal equivalence.",
    ),
    (
        "S1.5",
        "待裁定筛查状态",
        "Pending review only; low topology scores alone cannot establish omission.",
    ),
    (
        "S2",
        "RPA-Del 删减通过筛查信号",
        "Invalid first round, valid last round, fewer final compiler entities; screening only.",
    ),
    (
        "S3",
        "RPA-Reg 跨块诊断回归信号",
        "Previously zero-error named nonpackage block gains errors; parser recovery may confound.",
    ),
]


def now():
    return datetime.now(UTC).isoformat()


def verify_seal(n):
    receipt = json.loads((OUT / f"BATCH_{n}_SEAL.json").read_text(encoding="utf-8"))
    for name, digest in receipt["sealed_files"].items():
        assert file_sha(OUT / name) == digest, name
    return receipt


def open_batch(n):
    if n > 1:
        verify_seal(n - 1)
    path = INTERIM / f"batch_{n}.jsonl"
    rows = load_jsonl(path)
    event = OUT / f"BATCH_{n}_OPEN.json"
    if not event.exists():
        dump_json(
            event,
            {
                "batch": n,
                "opened_utc": now(),
                "input_sha256": file_sha(path),
                "previous_seal_sha256": file_sha(OUT / f"BATCH_{n - 1}_SEAL.json")
                if n > 1
                else None,
            },
        )
    return rows


def transform(source, operation):
    if operation["kind"] == "literal":
        count = source.count(operation["old"])
        assert count == operation["count"], (count, operation)
        return source.replace(operation["old"], operation["new"])
    if operation["kind"] == "regex":
        text, count = re.subn(
            operation["pattern"], operation["replacement"], source, flags=re.MULTILINE
        )
        assert count == operation["count"], (count, operation)
        return text
    raise ValueError(operation["kind"])


async def replay(n):
    assert not (OUT / f"BATCH_{n}_SEAL.json").exists(), "Sealed evidence is immutable"
    rows = open_batch(n)
    plans_path = OUT / f"BATCH_{n}_PLANS.json"
    plans = (
        json.loads(plans_path.read_text(encoding="utf-8"))
        if plans_path.exists()
        else {}
    )
    evidence_path = OUT / f"BATCH_{n}_EVIDENCE.json"
    evidence = (
        json.loads(evidence_path.read_text(encoding="utf-8"))
        if evidence_path.exists()
        else {}
    )
    cache_path = INTERIM / "pilot_cache.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8"))
    validator = PilotSubprocessValidator(
        tooling_dir=ROOT / "backend/tooling/sysml-validator", use_daemon=True
    )

    async def validate(source):
        digest = sha(source)
        if digest not in cache:
            try:
                result = await validator.validate(source)
            except SysMLValidatorError as exc:
                return {
                    "valid": False,
                    "diagnostics": [
                        {"severity": "error", "kind": "internal", "message": str(exc)}
                    ],
                    "source_sha256": digest,
                    "validator_revision": "execution_failed",
                    "execution_error": str(exc),
                }
            assert result.validator_version == "0.63.1"
            cache[digest] = {
                "valid": result.valid,
                "diagnostics": [asdict(d) for d in result.diagnostics],
                "semantic_model": result.semantic_model,
                "partial_model": result.partial_model,
                "source_sha256": result.source_sha256,
                "validator_revision": result.validator_revision,
            }
        return {
            k: cache[digest][k]
            for k in ("valid", "diagnostics", "source_sha256", "validator_revision")
        }

    try:
        for row in rows:
            aid = row["annotation_id"]
            rd = row["rounds"][0]
            source = rd.get("source") or ""
            truncated = bool((rd.get("llm") or {}).get("truncated"))
            record = evidence.get(aid)
            if record is None:
                before = (
                    await validate(source)
                    if source.strip()
                    else {"valid": False, "diagnostics": rd["diagnostics"]}
                )
                record = {
                    "annotation_id": aid,
                    "source_sha256": sha(source),
                    "original_diagnostics": rd["diagnostics"],
                    "before": before,
                    "steps": [],
                    "original_output_truncated": truncated,
                    "empty_output": not source.strip(),
                    "final_source": source,
                    "final": before,
                    "root_set_exhaustively_verified": False,
                    "repair_minimality_proven": False,
                }
                evidence[aid] = record
            plan = plans.get(aid, {})
            operations = plan.get("operations", [])
            assert not (truncated or not source.strip()) or not operations, (
                "No continuation or patch of truncated/empty source"
            )
            current = source
            for index, operation in enumerate(operations):
                patched = transform(current, operation)
                if index < len(record["steps"]):
                    assert record["steps"][index]["operation"] == operation
                    assert record["steps"][index]["after_source_sha256"] == sha(patched)
                else:
                    after = await validate(patched)
                    record["steps"].append(
                        {
                            "operation": operation,
                            "before_source_sha256": sha(current),
                            "after_source_sha256": sha(patched),
                            "before": record["final"],
                            "after": after,
                        }
                    )
                    record["final"] = after
                    record["final_source"] = patched
                current = patched
            assert len(operations) == len(record["steps"]), "Plans are append-only"
            record["candidate_codes"] = plan.get(
                "codes", ["C1.1"] if truncated or not source.strip() else []
            )
            record["review_note"] = plan.get("note", "")
            print(
                aid,
                "truncated"
                if truncated
                else "empty"
                if not source.strip()
                else "valid"
                if record["final"]["valid"]
                else "FAIL",
                len(record["steps"]),
                sorted(
                    {
                        d["message"]
                        for d in record["final"]["diagnostics"]
                        if d["severity"] == "error"
                    }
                )[:8],
                flush=True,
            )
            dump_json(evidence_path, evidence)
    finally:
        await validator.aclose()
        dump_json(cache_path, cache)


def seal(n):
    rows = open_batch(n)
    assert not (OUT / f"BATCH_{n}_SEAL.json").exists(), "Write-once seal"
    evidence = json.loads(
        (OUT / f"BATCH_{n}_EVIDENCE.json").read_text(encoding="utf-8")
    )
    assert len(evidence) == len(rows)
    observed = set()
    for record in evidence.values():
        assert record["candidate_codes"] and record["review_note"]
        assert set(record["candidate_codes"]) <= set(PRIORITY)
        observed.update(record["candidate_codes"])
    if n > 1:
        previous = json.loads(
            (OUT / f"CODEBOOK_v{n - 1}.json").read_text(encoding="utf-8")
        )
        seen = set(previous["observed_codes"])
    else:
        seen = set()
    book = {
        "version": n,
        "sealed_utc": now(),
        "prospective": True,
        "coded_cases": (60, 90, 120)[n - 1],
        "primary_priority": PRIORITY,
        "observed_codes": sorted(seen | observed),
        "new_observed_codes": sorted(observed - seen),
        "new_categories": [],
        "definition_revisions": [],
        "coder1_identity": "Codex agent source reviewer; not an independent human rating",
        "codes": [
            {
                "code": c,
                "name": name,
                "definition": definition,
                "inclusion_criteria": definition,
                "exclusion_criteria": "Respect the four frozen boundary rules and independent surviving evidence after syntax repair.",
                "typical_pilot_signals": "Diagnostics are evidence leads, not standalone root labels.",
                "positive_example": definition,
            }
            for c, name, definition in DEFINITIONS
        ],
        "framework": {
            "compilation": PRIORITY,
            "requirement_omissions": ["S1.1", "S1.2", "S1.3", "S1.4"],
            "repair_process": ["RPA-Del", "RPA-Reg"],
            "audit_status": ["S0.1", "S1.5"],
        },
        "limitations": "Candidate label coverage only; exhaustive roots, minimality and semantic equivalence unproven.",
    }
    name = f"CODEBOOK_v{n}.json" if n < 3 else "CODEBOOK_FINAL.json"
    dump_json(OUT / name, book)
    names = [
        name,
        f"BATCH_{n}_EVIDENCE.json",
        f"BATCH_{n}_PLANS.json",
        f"BATCH_{n}_OPEN.json",
    ]
    dump_json(
        OUT / f"BATCH_{n}_SEAL.json",
        {
            "batch": n,
            "sealed_utc": now(),
            "sealed_files": {f: file_sha(OUT / f) for f in names},
        },
    )
    print("SEALED", name, book["observed_codes"])


def view(n, start, end):
    rows = open_batch(n)
    evidence_path = OUT / f"BATCH_{n}_EVIDENCE.json"
    evidence = (
        json.loads(evidence_path.read_text(encoding="utf-8"))
        if evidence_path.exists()
        else {}
    )
    for r in rows[start:end]:
        aid = r["annotation_id"]
        rd = r["rounds"][0]
        print("\nCASE", aid, "TRUNCATED", (rd.get("llm") or {}).get("truncated"))
        print(r["requirement"])
        record = evidence.get(aid)
        source = record["final_source"] if record else (rd.get("source") or "")
        for line, text in enumerate(source.splitlines(), 1):
            print(f"{line:3}: {text}")
        diags = record["final"]["diagnostics"] if record else rd["diagnostics"]
        for d in diags:
            if d["severity"] == "error":
                print(d.get("line"), d["kind"], d["message"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["view", "replay", "seal"])
    parser.add_argument("batch", type=int, choices=[1, 2, 3])
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--end", type=int, default=60)
    args = parser.parse_args()
    if args.action == "replay":
        asyncio.run(replay(args.batch))
    elif args.action == "seal":
        seal(args.batch)
    else:
        view(args.batch, args.start, args.end)
