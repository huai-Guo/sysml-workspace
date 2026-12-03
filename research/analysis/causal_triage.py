"""Deterministic four-tier triage with local Pilot counterfactual import probes.

Run from repository root: backend/.venv/Scripts/python research/analysis/causal_triage.py
No LLM client is imported. Caches and detailed source material stay in ignored interim/.
Diagnostic clustering is a compression proxy, never asserted to be causal proof.
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import asdict

from rq1_common import (
    INTERIM,
    MODELS,
    OUT,
    ROOT,
    SINGLE,
    dump_json,
    errors,
    load_inputs,
    round_key,
    sha,
)

sys.path.insert(0, str(ROOT / "backend/src"))
from sysml_workspace.parser import PilotSubprocessValidator
from sysml_workspace.parser.ast_blocks import scan_sysml_blocks

LIBRARIES = {
    "ScalarValues": [
        "Real",
        "Integer",
        "Natural",
        "Positive",
        "String",
        "Boolean",
        "ScalarValue",
    ],
    "ISQ": [
        "MassValue",
        "LengthValue",
        "TimeValue",
        "DurationValue",
        "TemperatureValue",
        "ForceValue",
        "PowerValue",
        "PressureValue",
        "SpeedValue",
        "AccelerationValue",
        "EnergyValue",
        "VolumeValue",
        "mass",
        "length",
        "force",
        "pressure",
        "power",
        "time",
        "duration",
    ],
    "SI": [
        "m",
        "mm",
        "cm",
        "km",
        "kg",
        "g",
        "s",
        "ms",
        "h",
        "min",
        "deg",
        "rad",
        "N",
        "W",
        "kW",
        "V",
        "A",
        "J",
        "Pa",
        "Hz",
        "L",
    ],
    "Time": ["TimeInstantValue", "Iso8601DateTime"],
    "NumericalFunctions": ["sum", "prod", "min", "max", "abs", "sqrt"],
    "TradeStudies": ["TradeStudy", "MaximizeObjective", "MinimizeObjective"],
}
# Membership aliases tested against the pinned official distribution. The handoff
# list contains these four unavailable names; injecting their supposed library
# cannot be interpreted as a missing-import intervention.
UNAVAILABLE_PINNED = {
    ("SI", "ms"),
    ("SI", "deg"),
    ("NumericalFunctions", "prod"),
    ("NumericalFunctions", "sqrt"),
}
UNRESOLVED = re.compile(r"Couldn't resolve reference to (\w+) '([^']+)'")
LEX = re.compile(
    r"/\*.*?\*/|//[^\n]*|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'", re.DOTALL
)


def masked(source):
    # Preserve length and newlines so offsets remain usable.
    return LEX.sub(lambda m: "".join("\n" if c == "\n" else " " for c in m[0]), source)


def candidates(source, diagnostics):
    clean = masked(source)
    targets = defaultdict(set)
    ambiguous = []
    for d in errors(diagnostics):
        match = UNRESOLVED.search(d["message"])
        if not match:
            continue
        kind, symbol = match.groups()
        libs = [lib for lib, symbols in LIBRARIES.items() if symbol in symbols]
        if len(libs) > 1:
            # `min` is both a unit and a numerical function. Do not guess.
            ambiguous.append({"symbol": symbol, "reference_kind": kind})
            continue
        for lib in libs:
            if (lib, symbol) in UNAVAILABLE_PINNED:
                ambiguous.append(
                    {
                        "symbol": symbol,
                        "library": lib,
                        "reason": "unavailable_in_pinned_library",
                    }
                )
                continue
            # An existing selective import of a different symbol is insufficient.
            pattern = rf"\bimport\s+{lib}\s*::\s*(?:\*|{re.escape(symbol)})\s*;"
            if not re.search(pattern, clean):
                targets[lib].add(symbol)
    return {lib: sorted(targets[lib]) for lib in sorted(targets)}, ambiguous


def inject(source, libraries):
    return "".join(f"private import {lib}::*;\n" for lib in sorted(libraries)) + source


def signature(diag):
    return (diag.get("kind"), diag.get("code"), diag["message"])


def normalize(message):
    return re.sub(r"\b\d+\b", "<N>", re.sub(r"'[^']*'", "'<ID>'", message))


def clusters(source, diagnostics):
    blocks = scan_sysml_blocks(source)
    grouped = {}
    for d in errors(diagnostics):
        offset = d.get("offset")
        if offset is None and d.get("line"):
            offset = sum(
                len(s) for s in source.splitlines(keepends=True)[: d["line"] - 1]
            )
        scopes = [
            b
            for b in blocks
            if offset is not None and b.start_offset <= offset < b.end_offset
        ]
        block = (
            max(scopes, key=lambda b: b.depth).qualified_name if scopes else "<root>"
        )
        match = UNRESOLVED.search(d["message"])
        symbol = match[2] if match else ""
        k = (normalize(d["message"]), symbol, block)
        if k not in grouped:
            grouped[k] = {
                "normalized_message": k[0],
                "target_symbol": symbol,
                "enclosing_block": block,
                "count": 0,
                "example": d,
            }
        grouped[k]["count"] += 1
    return list(grouped.values())


def tier0(source, rd):
    clean = masked(source)
    delta = clean.count("{") - clean.count("}")
    reasons = []
    if not source.strip():
        reasons.append("empty_source")
    if rd.get("extraction_success") is False:
        reasons.append("extraction_failed")
    if (rd.get("llm") or {}).get("truncated") is True:
        reasons.append("token_budget_truncated")
    if abs(delta) >= 2:
        reasons.append("severe_brace_imbalance")
    return reasons


async def probe(source, diagnostics, validate):
    targets, ambiguous = candidates(source, diagnostics)
    result = {
        "eligible_libraries": targets,
        "ambiguous_symbols": ambiguous,
        "injected_imports": [],
        "single_library_probes": [],
        "historical_error_count": len(errors(diagnostics)),
        "before_error_count": len(errors(diagnostics)),
        "after_error_count": len(errors(diagnostics)),
        "delta_errors": 0,
        "new_error_introduced": False,
        "instant_fix": False,
        "probe_executed": False,
        "before_diagnostics": diagnostics,
        "after_diagnostics": diagnostics,
        "patched_source_sha256": sha(source),
    }
    if not source.strip() or not targets:
        return result
    before = await validate(source)
    before_diags = before["diagnostics"]
    result.update(
        probe_executed=True,
        before_diagnostics=before_diags,
        before_error_count=len(errors(before_diags)),
        historical_replay_matches=Counter(map(signature, errors(before_diags)))
        == Counter(map(signature, errors(diagnostics))),
    )
    # Separate single-library counterfactuals, followed by a joint probe if necessary.
    before_counts = Counter(map(signature, errors(before_diags)))
    for lib in targets:
        after = await validate(inject(source, [lib]))
        added = Counter(map(signature, errors(after["diagnostics"]))) - before_counts
        result["single_library_probes"].append(
            {
                "library": lib,
                "symbols": targets[lib],
                "before_error_count": len(errors(before_diags)),
                "after_error_count": len(errors(after["diagnostics"])),
                "delta_errors": len(errors(before_diags))
                - len(errors(after["diagnostics"])),
                "new_error_introduced": bool(added),
                "valid": after["valid"],
            }
        )
    patched = inject(source, targets)
    after = await validate(patched)
    new = Counter(map(signature, errors(after["diagnostics"]))) - before_counts
    result.update(
        injected_imports=list(targets),
        after_diagnostics=after["diagnostics"],
        after_error_count=len(errors(after["diagnostics"])),
        delta_errors=len(errors(before_diags)) - len(errors(after["diagnostics"])),
        new_error_introduced=bool(new),
        new_error_signatures=[list(k) for k in new],
        instant_fix=bool(after["valid"]) and not errors(after["diagnostics"]),
        patched_source_sha256=sha(patched),
    )
    return result


def summarize(items):
    failed = [i for i in items if not i["valid"]]
    probed = [i for i in failed if i["tier2"]["probe_executed"]]
    n_raw = sum(i["raw_error_count"] for i in failed)
    n_cluster = sum(i["distinct_cluster_count"] for i in failed)
    before = sum(i["tier2"]["before_error_count"] for i in probed)
    after = sum(i["tier2"]["after_error_count"] for i in probed)
    instant = sum(i["tier2"]["instant_fix"] for i in probed)
    syntax_free = [i for i in probed if not i["tier1_syntax_blocked"]]
    ratios = [
        i["post_import_error_count"] / i["distinct_cluster_count"]
        for i in failed
        if i["distinct_cluster_count"]
    ]
    return {
        "units": len(items),
        "failed_units": len(failed),
        "raw_errors": n_raw,
        "post_import_errors": sum(i["post_import_error_count"] for i in failed),
        "distinct_diagnostic_clusters": n_cluster,
        "raw_to_post_import_cluster_ratio": n_raw / n_cluster if n_cluster else None,
        "mean_post_import_error_to_cluster_ratio": sum(ratios) / len(ratios)
        if ratios
        else None,
        "tier0_flagged": sum(bool(i["tier0_reasons"]) for i in failed),
        "syntax_blocked": sum(i["tier1_syntax_blocked"] for i in failed),
        "probed_units": len(probed),
        "probe_errors_before": before,
        "probe_errors_after": after,
        "net_errors_eliminated": before - after,
        "net_error_elimination_fraction": (before - after) / before if before else None,
        "net_elimination_fraction_of_all_raw_errors": (before - after) / n_raw
        if n_raw
        else None,
        "instant_fixes": instant,
        "instant_fix_rate_among_probed": instant / len(probed) if probed else None,
        "instant_fix_rate_among_failures": instant / len(failed) if failed else None,
        "historical_replay_mismatches": sum(
            not i["tier2"]["historical_replay_matches"] for i in probed
        ),
        "syntax_free_probed_units": len(syntax_free),
        "syntax_free_net_errors_eliminated": sum(
            i["tier2"]["delta_errors"] for i in syntax_free
        ),
        "probes_introducing_new_errors": sum(
            i["tier2"]["new_error_introduced"] for i in probed
        ),
    }


async def main():
    rows, _, hashes = load_inputs()
    cache_path = INTERIM / "pilot_cache.json"
    cache = (
        json.loads(cache_path.read_text(encoding="utf-8"))
        if cache_path.exists()
        else {}
    )
    v = PilotSubprocessValidator(
        tooling_dir=ROOT / "backend/tooling/sysml-validator", use_daemon=True
    )
    calls = 0
    saved_calls = 0

    async def validate(source):
        nonlocal calls
        k = sha(source)
        if k not in cache:
            r = await v.validate(source)
            if r.validator_version != "0.63.1":
                raise RuntimeError(f"Expected Pilot 0.63.1: {r.validator_version}")
            cache[k] = {
                "valid": r.valid,
                "diagnostics": [asdict(d) for d in r.diagnostics],
                "semantic_model": r.semantic_model,
                "partial_model": r.partial_model,
                "source_sha256": r.source_sha256,
                "validator_revision": r.validator_revision,
            }
            calls += 1
        return cache[k]

    items = []
    try:
        for row_index, row in enumerate(rows, 1):
            for rd in row["rounds"]:
                if rd["valid"] and row["baseline"] not in SINGLE:
                    continue
                source = rd.get("source") or ""
                diags = rd.get("diagnostics") or []
                p = (
                    await probe(source, diags, validate)
                    if not rd["valid"]
                    else await probe(source, [], validate)
                )
                post_source = (
                    inject(source, p["injected_imports"])
                    if p["injected_imports"]
                    else source
                )
                cs = clusters(post_source, p["after_diagnostics"])
                syntax = [d for d in errors(diags) if d["kind"] == "syntax"]
                items.append(
                    {
                        "round_key": round_key(row, rd),
                        "sample_id": row["sample_id"],
                        "model": row["model"],
                        "baseline": row["baseline"],
                        "round": rd["round"],
                        "valid": rd["valid"],
                        "source_sha256": sha(source),
                        "tier0_reasons": tier0(source, rd),
                        "tier1_syntax_blocked": bool(syntax),
                        "first_syntax_diagnostic": min(
                            syntax, key=lambda d: d.get("offset") or 0
                        )
                        if syntax
                        else None,
                        "semantic_diagnostics_under_syntax_block": sum(
                            d["kind"] == "semantic" for d in errors(diags)
                        )
                        if syntax
                        else 0,
                        "raw_error_count": len(errors(diags)),
                        "post_import_error_count": p["after_error_count"],
                        "distinct_cluster_count": len(cs),
                        "remaining_clusters": cs,
                        "tier2": p,
                    }
                )
            if row_index % 75 == 0:
                print(
                    f"triaged {len(items)} units; new Pilot calls={calls}", flush=True
                )
                if calls != saved_calls:
                    dump_json(cache_path, cache)
                    saved_calls = calls
    finally:
        if calls != saved_calls:
            dump_json(cache_path, cache)
        await v.aclose()
    single = [i for i in items if i["baseline"] in SINGLE]
    failed = [i for i in items if not i["valid"]]
    assert len(single) == len(MODELS) * len(SINGLE) * 75
    assert len(failed) == sum(not rd["valid"] for row in rows for rd in row["rounds"])
    assert sum(i["raw_error_count"] for i in failed) == sum(
        len(errors(rd.get("diagnostics") or []))
        for row in rows for rd in row["rounds"] if not rd["valid"]
    )
    dump_json(INTERIM / "triage_details.json", items)
    report = {
        "input_sha256": hashes,
        "pilot_version": "0.63.1",
        "seed": 42,
        "independent_single_round": summarize(single),
        "all_failed_rounds": summarize(failed),
        "limitations": [
            "Cluster compression is not validated causal-root counting.",
            "All-round numbers include dependent GCR repetitions; use single-round for prevalence.",
            "Syntax-blocked import probes may be uninterpretable; new errors are disclosed.",
            "Ambiguous min abstained; mapped symbol list is a preregistered conservative subset.",
            "Four unavailable handoff symbols were excluded after local pinned-library membership checks; see LIBRARY_SYMBOL_MAP_AUDIT.json.",
        ],
        "detail_path": str((INTERIM / "triage_details.json").relative_to(ROOT)),
    }
    dump_json(OUT / "CAUSAL_TRIAGE_REPORT.json", report)
    lines = [
        "# RQ1 causal triage",
        "",
        "Pilot 0.63.1; local compiler only; Split 1 only.",
        "",
        "Cluster ratios are diagnostic compression proxies; import effects are actual counterfactuals.",
        "",
    ]
    for name in ("independent_single_round", "all_failed_rounds"):
        lines += [f"## {name}", "", "| Metric | Value |", "| --- | ---: |"]
        lines += [f"| {k} | {v} |" for k, v in report[name].items()]
        lines += [""]
    lines += report["limitations"]
    (OUT / "CAUSAL_TRIAGE_REPORT.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {k: report[k] for k in ("independent_single_round", "all_failed_rounds")},
            indent=2,
        )
    )


if __name__ == "__main__":
    asyncio.run(main())
