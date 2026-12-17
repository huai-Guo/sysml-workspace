"""
M2/M3/M5: Two-stage per-library deterministic pre-repair, staged/clustered repair routing,
healthy sibling identification, three-trigger content-retention guard, global block change
audit, and C5 four-layer candidate acceptance adjudication.
"""
from __future__ import annotations

import asyncio
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Any

from sysml_workspace.parser.ast_blocks import scan_sysml_blocks
from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult
from sysml_workspace.parser.validator import SysMLValidatorError

from research.thesis_agent import binding_repair
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.diagnostics import (
    cluster_diagnostics,
    diagnostic_identity_counter,
    compare_counts,
    import_probe,
    map_diagnostic_scopes,
    new_errors_multiset_diff,
    scoped_errors,
)
from research.thesis_agent.patch_engine import (
    build_authorization_plan,
    extract_depth0_statements,
    find_package_import_slots,
    verify_candidate_boundaries,
    verify_protected_utf8_bytes,
)
from research.thesis_agent.pool0_retriever import (
    PINNED_0631_LIBRARIES,
    UNAVAILABLE_0631_SYMBOLS,
)

_LEAD_MOD_RE = re.compile(
    r"^(?:(?:public|private|protected|abstract|variation|variant|individual|ref|"
    r"readonly|derived|in|out|inout|constant|ordered|nonunique)\s+)+"
)

_FAMILY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("package", re.compile(r"^package\b")),
    ("import_alias", re.compile(r"^(?:import|alias)\b")),
    (
        "transition_succession",
        re.compile(r"^(?:transition|first|then|succession|accept|send|if|else|fork|join|decide|merge)\b"),
    ),
    ("flow", re.compile(r"^(?:flow|stream)\b")),
    (
        "connection_interface",
        re.compile(r"^(?:connection|interface|bind|connect|allocation|allocate|binding)\b"),
    ),
    (
        "constraint_requirement",
        re.compile(
            r"^(?:assert\s+constraint|require\s+constraint|assume\s+constraint|"
            r"constraint|requirement|verification|analysis|satisfy|verify|objective|use\s+case|case|subject)\s+def\b"
            r"|^(?:assert\s+constraint|require\s+constraint|assume\s+constraint|"
            r"constraint|requirement|verification|analysis|satisfy|verify|objective|use\s+case|case|subject)\b"
        ),
    ),
    ("port", re.compile(r"^port(?:\s+def)?\b")),
    (
        "behavior_def_usage",
        re.compile(
            r"^(?:action|state|calc|calculation)\s+def\b"
            r"|^(?:perform\s+action|perform|exhibit\s+state|exhibit|action|state|calc|calculation|entry\s+action|do\s+action|exit\s+action)\b"
        ),
    ),
    (
        "structure_def",
        re.compile(
            r"^(?:part|item|attribute|enum|enumeration|occurrence|metadata|datatype|struct|assoc)\s+def\b"
        ),
    ),
    (
        "structure_usage",
        re.compile(r"^(?:part|item|attribute|enum|occurrence|metadata|end)\b"),
    ),
)

_UNRESOLVED_RE = re.compile(r"Couldn't resolve reference to (\w+) '([^']+)'")
_PKG_OPEN_RE = re.compile(r"\bpackage\b[^{;]*\{")


def strip_comments_and_strings(source: str, *, mask_single_quotes: bool = False) -> str:
    """
    Replace comments and double-quoted strings (and optionally single-quoted
    unrestricted names) with spaces, preserving newlines and character positions.
    Always recognizes single-quoted names with escapes first so `//` or `/*` inside
    unrestricted names is never mistaken for a comment.
    """
    chars = list(source)
    n = len(chars)
    i = 0
    while i < n:
        c = chars[i]
        nxt = chars[i + 1] if i + 1 < n else ""
        if c == "'":
            if mask_single_quotes:
                chars[i] = " "
            i += 1
            while i < n and chars[i] != "'":
                if chars[i] == "\\" and i + 1 < n:
                    if mask_single_quotes:
                        chars[i] = " "
                        chars[i + 1] = " "
                    i += 2
                    continue
                if mask_single_quotes and chars[i] not in {"\n", "\r"}:
                    chars[i] = " "
                i += 1
            if i < n:
                if mask_single_quotes:
                    chars[i] = " "
                i += 1
            continue
        if c == "/" and nxt == "/":
            chars[i] = " "
            chars[i + 1] = " "
            i += 2
            while i < n and chars[i] != "\n":
                if chars[i] != "\r":
                    chars[i] = " "
                i += 1
            continue
        if c == "/" and nxt == "*":
            chars[i] = " "
            chars[i + 1] = " "
            i += 2
            while i < n and not (chars[i] == "*" and i + 1 < n and chars[i + 1] == "/"):
                if chars[i] not in {"\n", "\r"}:
                    chars[i] = " "
                i += 1
            if i + 1 < n:
                chars[i] = " "
                chars[i + 1] = " "
                i += 2
            continue
        if c == '"':
            chars[i] = " "
            i += 1
            while i < n and chars[i] != '"':
                if chars[i] == "\\" and i + 1 < n:
                    chars[i] = " "
                    chars[i + 1] = " "
                    i += 2
                    continue
                if chars[i] not in {"\n", "\r"}:
                    chars[i] = " "
                i += 1
            if i < n:
                chars[i] = " "
                i += 1
            continue
        i += 1
    return "".join(chars)


def _split_top_statements(clean_src: str) -> list[str]:
    stmts: list[str] = []
    buf: list[str] = []
    for ch in clean_src:
        if ch in {";", "{", "}"}:
            seg = re.sub(r"\s+", " ", "".join(buf)).strip()
            if seg:
                stmts.append(seg)
            buf.clear()
        else:
            buf.append(ch)
    tail = re.sub(r"\s+", " ", "".join(buf)).strip()
    if tail:
        stmts.append(tail)
    return stmts


def count_extended_statements(source: str) -> dict[str, Any]:
    """
    Count SysML v2 declaration statement families across structure, ports,
    connections, flows, behaviors, transitions, constraints, and requirements.
    """
    clean = strip_comments_and_strings(source or "", mask_single_quotes=True)
    counts: dict[str, int] = {fam: 0 for fam, _ in _FAMILY_PATTERNS}
    counts["other_stmt"] = 0
    matched_examples: dict[str, list[str]] = defaultdict(list)

    for raw_stmt in _split_top_statements(clean):
        norm = _LEAD_MOD_RE.sub("", raw_stmt).strip()
        if not norm:
            continue
        assigned = False
        for fam, pat in _FAMILY_PATTERNS:
            if pat.match(norm):
                counts[fam] += 1
                if len(matched_examples[fam]) < 5:
                    matched_examples[fam].append(norm[:100])
                assigned = True
                break
        if not assigned:
            counts["other_stmt"] += 1

    modeling_families = (
        "structure_def",
        "structure_usage",
        "port",
        "connection_interface",
        "flow",
        "behavior_def_usage",
        "transition_succession",
        "constraint_requirement",
    )
    modeling_total = sum(counts[f] for f in modeling_families)
    return {
        "counts": counts,
        "modeling_total": modeling_total,
        "package_count": counts["package"],
        "import_alias_count": counts["import_alias"],
        "examples": dict(matched_examples),
    }


def _symbol_index() -> dict[str, list[str]]:
    idx: dict[str, list[str]] = defaultdict(list)
    for lib, symbols in PINNED_0631_LIBRARIES.items():
        for sym in symbols:
            if (lib, sym) not in UNAVAILABLE_0631_SYMBOLS:
                idx[sym].append(lib)
    return idx


_PINNED_SYMBOL_INDEX = _symbol_index()


def try_deterministic_pre_repair(
    source: str,
    val_result: SysMLValidationResult,
) -> tuple[str, list[dict[str, Any]]]:
    """
    Backward-compatible single-shot deterministic pre-repair helper.
    For v2 two-stage per-package/per-library zero-new-error probing, use `run_deterministic_pre_repair`.
    """
    if val_result.valid or not source.strip():
        return source, []

    ops: list[dict[str, Any]] = []
    cur = source

    # 1. Bare import visibility probe (syntax error anchored on 'import')
    fixed_import, import_positions = import_probe(cur, val_result)
    if import_positions:
        ops.append(
            {
                "operation": "insert_private_visibility",
                "positions": import_positions,
            }
        )
        return fixed_import, ops

    # 2. Pinned standard-library import injection (only when no syntax blockers exist)
    syntax_errs = [d for d in val_result.diagnostics if d.severity == "error" and d.kind == "syntax"]
    if syntax_errs:
        return source, []

    clean = strip_comments_and_strings(cur, mask_single_quotes=True)
    pkg_match = _PKG_OPEN_RE.search(clean)
    if not pkg_match:
        return source, []

    missing_libs: list[str] = []
    for d in val_result.diagnostics:
        if d.severity != "error":
            continue
        m = _UNRESOLVED_RE.search(d.message)
        if not m:
            continue
        symbol = m.group(2).split("::")[-1].strip()
        libs = _PINNED_SYMBOL_INDEX.get(symbol, [])
        if len(libs) != 1:
            continue
        lib = libs[0]
        already_imported = re.search(
            rf"\bimport\s+{re.escape(lib)}\s*::\s*(?:\*|{re.escape(symbol)})\s*;",
            clean,
        )
        if not already_imported and lib not in missing_libs:
            missing_libs.append(lib)

    if not missing_libs:
        return source, []

    insert_pos = pkg_match.end()
    import_lines = "".join(f"\n    private import {lib}::*;" for lib in missing_libs)
    new_source = cur[:insert_pos] + import_lines + cur[insert_pos:]
    ops.append(
        {
            "operation": "insert_pinned_stdlib_imports",
            "libraries": missing_libs,
            "insert_offset": insert_pos,
        }
    )
    return new_source, ops


def _diagnostic_key(d: SysMLDiagnostic | dict[str, Any]) -> tuple[Any, ...]:
    if isinstance(d, dict):
        return (d.get("kind"), d.get("line"), d.get("column"), d.get("message"))
    return (d.kind, d.line, d.column, d.message)


def _format_diag_dict(d: SysMLDiagnostic) -> dict[str, Any]:
    return {
        "severity": d.severity,
        "kind": d.kind,
        "message": d.message,
        "line": d.line,
        "column": d.column,
        "offset": d.offset,
        "length": d.length,
        "code": d.code,
    }


def _syntax_windows(source: str, diags: list[dict[str, Any]], *, radius: int = 3) -> list[dict[str, Any]]:
    lines = source.splitlines()
    windows: list[dict[str, Any]] = []
    seen_ranges: set[tuple[int, int]] = set()
    for d in diags:
        ln = d.get("line")
        if not isinstance(ln, int) or ln < 1 or not lines:
            continue
        start = max(1, ln - radius)
        end = min(len(lines), ln + radius)
        if (start, end) in seen_ranges:
            continue
        seen_ranges.add((start, end))
        snippet = "\n".join(f"{idx}: {lines[idx - 1]}" for idx in range(start, end + 1))
        windows.append({"start_line": start, "end_line": end, "anchor_line": ln, "snippet": snippet})
        if len(windows) >= 5:
            break
    return windows


def _healthy_balanced_siblings(source: str, val_result: SysMLValidationResult) -> list[str]:
    """Identify lexically balanced top-level non-Package blocks with 0 mapped diagnostics (Path B soft anchor)."""
    all_spans = scan_sysml_blocks(source)
    non_pkg_counts = Counter(s.qualified_name for s in all_spans if s.kind != "Package" and s.is_block)
    unique_non_pkg = {q for q, c in non_pkg_counts.items() if c == 1}
    pkg_counts = Counter(s.qualified_name for s in all_spans if s.kind == "Package" and s.is_block)
    unique_pkgs = {q for q, c in pkg_counts.items() if c == 1}

    errored_blocks: set[str] = set()
    errored_lines: set[int] = set()
    for d in val_result.diagnostics:
        if d.severity != "error":
            continue
        if isinstance(d.line, int):
            errored_lines.add(d.line)
        bq, _, _ = map_diagnostic_scopes(source, d, all_spans, unique_non_pkg, unique_pkgs)
        if bq:
            errored_blocks.add(bq)

    healthy: list[str] = []
    for sp in all_spans:
        if sp.kind == "Package" or not sp.is_block or sp.depth != 1:
            continue
        if sp.qualified_name not in unique_non_pkg:
            continue
        if sp.qualified_name in errored_blocks:
            continue
        # Ensure no error line falls inside this sibling span either
        if any(sp.start_line <= ln <= sp.end_line for ln in errored_lines):
            continue
        body = strip_comments_and_strings(sp.slice_text(source), mask_single_quotes=True)
        if body.count("{") > 0 and body.count("{") == body.count("}"):
            healthy.append(sp.qualified_name)
    return sorted(healthy)


def _dedupe_flat_diags(errors: list[SysMLDiagnostic], limit: int) -> list[dict[str, Any]]:
    ordered = sorted(
        errors,
        key=lambda d: (d.line if d.line is not None else 10**9, d.column if d.column is not None else 10**9),
    )
    out: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()
    for d in ordered:
        k = _diagnostic_key(d)
        if k in seen:
            continue
        seen.add(k)
        out.append(_format_diag_dict(d))
        if len(out) >= limit:
            break
    return out


def compute_repair_route_and_scope(
    *,
    source: str,
    extracted_ok: bool,
    truncated: bool,
    val_result: SysMLValidationResult | None,
    config: ThesisAgentConfig,
) -> dict[str, Any]:
    """
    Determine M3 repair route (Path A / Path B / Path C), diagnostic presentation
    (`staged_clustered` | `staged_unclustered` | `raw_flat`), and M4 authorization plan.
    """
    if (config.enable_truncation_recovery and (truncated or not extracted_ok)) or not source.strip():
        return {
            "route": "path_a_truncation_recovery",
            "diagnostic_mode": config.diagnostic_mode,
            "scope_enforced": False,
            "allowed_blocks": [],
            "locked_blocks": [],
            "locked_hashes": {},
            "prompt_diagnostics": [],
            "syntax_windows": [],
            "healthy_sibling_blocks": [],
            "authorization_plan": None,
        }

    assert val_result is not None
    errors = [d for d in val_result.diagnostics if d.severity == "error"]
    syntax_errs = [d for d in errors if d.kind == "syntax"]
    diag_mode = (config.diagnostic_mode or "staged_clustered").strip().lower()

    if diag_mode not in {"raw_flat", "staged_unclustered", "staged_clustered"}:
        raise ValueError(f"Unknown diagnostic mode {diag_mode!r}")
    # Keep non-diagnostic inputs fixed across arms at a common state.
    common = {}
    if config.controlled_v2:
        cap = config.max_syntax_diagnostics_in_prompt if syntax_errs else config.max_semantic_diagnostics_in_prompt
        common["retrieval_diagnostics"] = _dedupe_flat_diags(syntax_errs or errors, cap)
        common["diagnostic_cap"] = cap
    if syntax_errs:
        if diag_mode == "raw_flat":
            prompt_diags = _dedupe_flat_diags(errors, common.get("diagnostic_cap", config.max_semantic_diagnostics_in_prompt))
            suppressed = 0
        elif diag_mode == "staged_unclustered":
            prompt_diags = _dedupe_flat_diags(syntax_errs, config.max_syntax_diagnostics_in_prompt)
            suppressed = max(0, len(errors) - len(syntax_errs))
        else:
            prompt_diags = cluster_diagnostics(
                source,
                syntax_errs,
                max_clusters=config.max_syntax_diagnostics_in_prompt,
                kind_filter="syntax",
                conservative=config.controlled_v2,
            )
            suppressed = max(0, len(errors) - len(syntax_errs))

        return {
            "route": "path_b_syntax_unblock",
            "diagnostic_mode": diag_mode,
            "scope_enforced": False,
            "allowed_blocks": [],
            "locked_blocks": [],
            "locked_hashes": {},
            "prompt_diagnostics": prompt_diags,
            **common,
            "syntax_windows": _syntax_windows(source, common.get("retrieval_diagnostics", prompt_diags)),
            "suppressed_downstream_errors": suppressed,
            "healthy_sibling_blocks": _healthy_balanced_siblings(source, val_result),
            "authorization_plan": None,
        }

    # Path C: Syntax cleared; compute diagnostic presentation & M4 authorization plan.
    if diag_mode in {"raw_flat", "staged_unclustered"}:
        prompt_sem = _dedupe_flat_diags(errors, config.max_semantic_diagnostics_in_prompt)
    else:
        prompt_sem = cluster_diagnostics(
            source,
            errors,
            max_clusters=config.max_semantic_diagnostics_in_prompt,
            kind_filter=None,
            conservative=config.controlled_v2,
        )

    plan = build_authorization_plan(source=source, val_result=val_result, config=config)
    return {
        "route": "path_c_scoped_semantic",
        "diagnostic_mode": diag_mode,
        "scope_enforced": bool(plan["scope_enforced"]),
        "plan_status": plan["plan_status"],
        "block_patch_compatible": bool(plan["block_patch_compatible"]),
        "errored_blocks": plan["errored_blocks"],
        "expanded_blocks": plan["expanded_blocks"],
        "allowed_blocks": plan["allowed_blocks"],
        "locked_blocks": plan["locked_blocks"],
        "locked_hashes": plan["locked_hashes"],
        "prompt_diagnostics": prompt_sem,
        **common,
        "unscoped_errors": plan["unscoped_errors"],
        "healthy_sibling_blocks": [],
        "authorization_plan": plan,
    }


def check_locked_blocks_unchanged(
    cand_source: str,
    locked_hashes: dict[str, str],
) -> tuple[bool, list[str]]:
    """Verify every locked out-of-scope block exists with an identical SHA-256."""
    if not locked_hashes:
        return True, []
    spans = [s for s in scan_sysml_blocks(cand_source) if s.kind != "Package" and s.is_block]
    qname_slices: dict[str, list[str]] = defaultdict(list)
    for sp in spans:
        qname_slices[sp.qualified_name].append(sha256(sp.slice_text(cand_source).encode("utf-8")).hexdigest())

    violated: list[str] = []
    for qname, expected_hash in sorted(locked_hashes.items()):
        cand_hashes = qname_slices.get(qname, [])
        if len(cand_hashes) != 1 or cand_hashes[0] != expected_hash:
            violated.append(qname)
    return len(violated) == 0, violated


@dataclass(slots=True)
class CandidateSnapshot:
    round_idx: int
    source: str
    source_sha256: str
    extracted_ok: bool
    truncated: bool
    valid: bool
    error_count: int
    syntax_errors: int
    semantic_errors: int
    entity_count: int | None
    modeling_total: int
    statement_counts: dict[str, int]
    block_errors: dict[str, int]
    block_sha256: dict[str, str]
    diagnostics: list[dict[str, Any]]
    semantic_model: dict[str, Any] | None = None
    partial_model: dict[str, Any] | None = None
    audit_findings: list[dict[str, Any]] = field(default_factory=list)
    obligations: list[dict[str, Any]] = field(default_factory=list)
    inspection_notes: list[dict[str, Any]] = field(default_factory=list)
    pre_repair_ops: list[dict[str, Any]] = field(default_factory=list)

    @property
    def audit_high_count(self) -> int:
        return sum(1 for f in self.audit_findings if f.get("confidence") == "high")

    @property
    def missing_obligation_ids(self) -> list[str]:
        return [
            str(ob["obligation_id"])
            for ob in self.obligations
            if ob.get("status") == "missing" and ob.get("confidence") == "high" and ob.get("obligation_id")
        ]


def build_candidate_snapshot(
    *,
    round_idx: int,
    source: str,
    extracted_ok: bool,
    truncated: bool,
    val_result: SysMLValidationResult | None,
    audit_findings: list[dict[str, Any]] | None = None,
    obligations: list[dict[str, Any]] | None = None,
    inspection_notes: list[dict[str, Any]] | None = None,
    pre_repair_ops: list[dict[str, Any]] | None = None,
) -> CandidateSnapshot:
    stmt_info = count_extended_statements(source)
    if val_result is None:
        return CandidateSnapshot(
            round_idx=round_idx,
            source=source,
            source_sha256=sha256(source.encode("utf-8")).hexdigest(),
            extracted_ok=extracted_ok,
            truncated=truncated,
            valid=False,
            error_count=10**6,
            syntax_errors=10**6,
            semantic_errors=0,
            entity_count=None,
            modeling_total=stmt_info["modeling_total"],
            statement_counts=stmt_info["counts"],
            block_errors={},
            block_sha256={},
            diagnostics=[],
            semantic_model=None,
            partial_model=None,
            audit_findings=audit_findings or [],
            obligations=obligations or [],
            inspection_notes=inspection_notes or [],
            pre_repair_ops=pre_repair_ops or [],
        )

    scope_snap = scoped_errors(source, val_result)
    err_list = [_format_diag_dict(d) for d in val_result.diagnostics]
    model_dict = val_result.semantic_model or val_result.partial_model
    ent_count = len((model_dict or {}).get("entities") or []) if isinstance(model_dict, dict) else None
    return CandidateSnapshot(
        round_idx=round_idx,
        source=source,
        source_sha256=val_result.source_sha256,
        extracted_ok=extracted_ok,
        truncated=truncated,
        valid=val_result.valid,
        error_count=scope_snap["error_count"],
        syntax_errors=scope_snap["syntax_errors"],
        semantic_errors=scope_snap["error_count"] - scope_snap["syntax_errors"],
        entity_count=ent_count,
        modeling_total=stmt_info["modeling_total"],
        statement_counts=stmt_info["counts"],
        block_errors=scope_snap["block_errors"],
        block_sha256=scope_snap["block_sha256"],
        diagnostics=err_list,
        semantic_model=val_result.semantic_model,
        partial_model=val_result.partial_model,
        audit_findings=audit_findings or [],
        obligations=obligations or [],
        inspection_notes=inspection_notes or [],
        pre_repair_ops=pre_repair_ops or [],
    )


def _snapshot_to_val_result(snap: CandidateSnapshot) -> SysMLValidationResult:
    diags = tuple(
        SysMLDiagnostic(
            severity=str(d.get("severity") or "error"),
            kind=str(d.get("kind") or "semantic"),
            message=str(d.get("message") or ""),
            line=d.get("line"),
            column=d.get("column"),
            offset=d.get("offset"),
            length=d.get("length"),
            code=d.get("code"),
        )
        for d in snap.diagnostics
    )
    return SysMLValidationResult(
        valid=snap.valid,
        diagnostics=diags,
        semantic_model=snap.semantic_model,
        partial_model=snap.partial_model,
        source_sha256=snap.source_sha256,
    )


async def _validate_locked(
    validator: Any,
    val_lock: asyncio.Lock,
    source: str,
    expected_version: str,
) -> SysMLValidationResult:
    async with val_lock:
        try:
            res = await validator.validate(source)
        except SysMLValidatorError as exc:
            return SysMLValidationResult(
                valid=False,
                validator_version=expected_version,
                diagnostics=(
                    SysMLDiagnostic(
                        severity="error",
                        kind="syntax",
                        message=f"OMG Pilot validator failed during pre-repair probe: {exc}",
                    ),
                ),
                source_sha256=sha256(source.encode("utf-8")).hexdigest(),
            )
    if res.validator_version != expected_version:
        raise RuntimeError(f"Expected Pilot {expected_version}, received {res.validator_version!r}")
    return res


async def run_deterministic_pre_repair(
    *,
    snap: CandidateSnapshot,
    validator: Any,
    val_lock: asyncio.Lock,
    config: ThesisAgentConfig,
    authorization_plan: dict[str, Any] | None = None,
    original_protected_source: str | None = None,
) -> tuple[CandidateSnapshot, int]:
    """
    M2: Zero-LLM deterministic pre-repair with per-package/per-library probing
    and zero-new-error multiset gating.

    Stage 1: Fix bare `import` pointed to by Pilot syntax errors; accept only when syntax
             errors strictly decrease with 0 new syntax error identities. Record revealed
             downstream semantic diagnostics, then continue to Stage 2 if syntax cleared.
    Stage 2: When syntax_errors == 0, probe unique pinned 0.63.1 library imports one
             candidate at a time inside the exact owning package. Prefer exact `SI::<sym>;`
             for SI symbols to prevent single-letter feature collisions. Accept only when
             `new_errors_multiset_diff == []` and (valid or strict semantic error drop).
    Optional binding repair uses at most one remaining probe on unscoped candidates.
    """
    if not config.enable_deterministic_pre_repair or snap.valid or not snap.source.strip():
        return snap, 0

    cur = snap
    ops: list[dict[str, Any]] = list(snap.pre_repair_ops)
    probes_used = 0
    max_probes = max(0, int(config.max_pre_repair_pilot_probes))
    enforce_plan = bool(authorization_plan and authorization_plan.get("scope_enforced"))
    authorized_pkgs = (
        set((authorization_plan or {}).get("authorized_import_slots") or {})
        if enforce_plan
        else None
    )
    accepted_import_insertions: list[tuple[int, str]] = []

    # Stage 1: Bare `import` visibility fix (syntax-targeted)
    if cur.syntax_errors > 0 and probes_used < max_probes and not enforce_plan:
        cur_val = _snapshot_to_val_result(cur)
        fixed_import, import_positions = import_probe(cur.source, cur_val)
        if import_positions and fixed_import != cur.source:
            probes_used += 1
            pre_val = await _validate_locked(validator, val_lock, fixed_import, config.pinned_pilot_version)
            new_syn = new_errors_multiset_diff(
                cur.source, cur.diagnostics, fixed_import, pre_val.diagnostics, kind_filter="syntax"
            )
            pre_snap = build_candidate_snapshot(
                round_idx=cur.round_idx,
                source=fixed_import,
                extracted_ok=True,
                truncated=cur.truncated,
                val_result=pre_val,
            )
            if (pre_snap.valid or (pre_snap.syntax_errors < cur.syntax_errors and len(new_syn) == 0)):
                ops.append(
                    {
                        "operation": "insert_private_visibility",
                        "positions": import_positions,
                        "syntax_before": cur.syntax_errors,
                        "syntax_after": pre_snap.syntax_errors,
                        "revealed_semantic_errors": max(0, pre_snap.semantic_errors - cur.semantic_errors),
                        "accepted": True,
                    }
                )
                pre_snap.pre_repair_ops = list(ops)
                cur = pre_snap
            else:
                ops.append(
                    {
                        "operation": "insert_private_visibility",
                        "positions": import_positions,
                        "accepted": False,
                        "rejected_reason": "new_syntax_errors_or_no_progress",
                    }
                )
                cur.pre_repair_ops = list(ops)

    # Stage 1b: High-confidence localized syntax unblock for `cross_decl_v1` BEFORE
    # returning early on syntax errors so normal-generation and shared-start paths match.
    if (
        config.enable_cross_decl_repair
        and not cur.valid
        and cur.syntax_errors > 0
        and probes_used < max_probes
        and not enforce_plan
        and authorization_plan is None
        and original_protected_source is None
    ):
        from research.thesis_agent.cross_decl_repair import (
            run_cross_decl_syntax_probe,
        )

        cur, syn_used = await run_cross_decl_syntax_probe(
            cur,
            validator,
            val_lock,
            config,
            max_probes=max_probes - probes_used,
        )
        probes_used += syn_used
        ops = list(cur.pre_repair_ops)

    # Stage 2: Per-package, per-library/symbol probe ONLY when syntax is clear
    if cur.valid or cur.syntax_errors > 0 or probes_used >= max_probes:
        return cur, probes_used

    all_spans = scan_sysml_blocks(cur.source)
    non_pkg_counts = Counter(s.qualified_name for s in all_spans if s.kind != "Package" and s.is_block)
    unique_non_pkg = {q for q, c in non_pkg_counts.items() if c == 1}
    pkg_counts = Counter(s.qualified_name for s in all_spans if s.kind == "Package" and s.is_block)
    unique_pkgs = {q for q, c in pkg_counts.items() if c == 1}

    # Build deterministic ordered candidate queue: `(pkg_qname, lib, symbol, stmt, op_name)`
    candidates_queue: list[tuple[str, str, str, str, str]] = []
    seen_stmt: set[tuple[str, str]] = set()
    for d in cur.diagnostics:
        if str(d.get("severity") or "error") != "error":
            continue
        m = _UNRESOLVED_RE.search(str(d.get("message") or ""))
        if not m:
            continue
        raw_sym = m.group(2).strip()
        if "::" in raw_sym:
            # Already qualified (e.g., SI::ms) -> do not inject unqualified wildcard
            continue
        libs = _PINNED_SYMBOL_INDEX.get(raw_sym, [])
        if len(libs) != 1:
            continue
        lib = libs[0]
        _, pkg_q, _ = map_diagnostic_scopes(cur.source, d, all_spans, unique_non_pkg, unique_pkgs)
        if pkg_q is None:
            continue
        if authorized_pkgs is not None and pkg_q not in authorized_pkgs:
            continue
        if lib == "SI":
            stmt = f"private import SI::{raw_sym};"
            op_name = "insert_exact_stdlib_import"
        else:
            stmt = f"private import {lib}::*;"
            op_name = "insert_pinned_stdlib_import"
        if (pkg_q, stmt) not in seen_stmt:
            seen_stmt.add((pkg_q, stmt))
            candidates_queue.append((pkg_q, lib, raw_sym, stmt, op_name))

    candidates_queue.sort(key=lambda item: (item[0], item[1], item[2], item[3]))
    newline = "\r\n" if "\r\n" in cur.source else "\n"

    for pkg_q, lib, sym, stmt, op_name in candidates_queue:
        if cur.valid or probes_used >= max_probes:
            break
        cur_slots = find_package_import_slots(cur.source)
        slot = cur_slots.get(pkg_q)
        if slot is None:
            continue
        # Skip if this package already imports the library or exact symbol
        cur_pkg_spans = [
            s for s in scan_sysml_blocks(cur.source) if s.kind == "Package" and s.qualified_name == pkg_q
        ]
        if len(cur_pkg_spans) != 1:
            continue
        pkg_clean = strip_comments_and_strings(cur_pkg_spans[0].slice_text(cur.source), mask_single_quotes=True)
        if re.search(rf"\bimport\s+{re.escape(lib)}\s*::\s*(?:\*|{re.escape(sym)})\s*;", pkg_clean):
            continue

        ins_text = f"{newline}    {stmt}"
        cand_src = cur.source[:slot] + ins_text + cur.source[slot:]

        # In Path C, enforce protected-region UTF-8 byte preservation against original_protected_source
        if enforce_plan and authorization_plan is not None and original_protected_source is not None:
            orig_slot = (authorization_plan.get("authorized_import_slots") or {}).get(pkg_q)
            if orig_slot is None:
                continue
            trial_insertions = [*accepted_import_insertions, (int(orig_slot), ins_text)]
            if not verify_protected_utf8_bytes(
                original_protected_source,
                cand_src,
                authorization_plan,
                authorized_import_insertions=trial_insertions,
            ):
                ops.append(
                    {
                        "operation": op_name,
                        "package": pkg_q,
                        "library": lib,
                        "symbol": sym,
                        "statement": stmt,
                        "accepted": False,
                        "rejected_reason": "protected_region_mismatch",
                    }
                )
                continue
        else:
            trial_insertions = accepted_import_insertions

        probes_used += 1
        pre_val = await _validate_locked(validator, val_lock, cand_src, config.pinned_pilot_version)
        new_errs = new_errors_multiset_diff(cur.source, cur.diagnostics, cand_src, pre_val.diagnostics)
        pre_snap = build_candidate_snapshot(
            round_idx=cur.round_idx,
            source=cand_src,
            extracted_ok=True,
            truncated=cur.truncated,
            val_result=pre_val,
        )
        strict_progress = pre_snap.valid or (
            pre_snap.syntax_errors == 0 and pre_snap.error_count < cur.error_count
        )
        if strict_progress and len(new_errs) == 0:
            accepted_import_insertions = trial_insertions
            ops.append(
                {
                    "operation": op_name,
                    "package": pkg_q,
                    "library": lib,
                    "symbol": sym,
                    "statement": stmt,
                    "errors_before": cur.error_count,
                    "errors_after": pre_snap.error_count,
                    "accepted": True,
                }
            )
            pre_snap.pre_repair_ops = list(ops)
            cur = pre_snap
        else:
            ops.append(
                {
                    "operation": op_name,
                    "package": pkg_q,
                    "library": lib,
                    "symbol": sym,
                    "statement": stmt,
                    "errors_before": cur.error_count,
                    "errors_after": pre_snap.error_count,
                    "new_errors_count": len(new_errs),
                    "accepted": False,
                    "rejected_reason": "new_errors_introduced" if new_errs else "no_error_reduction",
                }
            )
            cur.pre_repair_ops = list(ops)

    # Scope-constrained patches have separate byte-level authorizations.
    # An outer binding cannot be inserted under an import-only permit.
    if (
        config.enable_cross_decl_repair
        and probes_used < max_probes
        and authorization_plan is None
        and original_protected_source is None
    ):
        from research.thesis_agent.cross_decl_repair import (
            run_cross_decl_semantic_probe,
        )

        cur, used = await run_cross_decl_semantic_probe(
            cur,
            validator,
            val_lock,
            config,
            max_probes=max_probes - probes_used,
        )
        probes_used += used
    elif (config.enable_binding_repair and probes_used < max_probes
            and authorization_plan is None and original_protected_source is None):
        cur, used = await run_binding_probe(cur, validator, val_lock, config)
        probes_used += used

    return cur, probes_used


async def run_binding_probe(
    cur: CandidateSnapshot, validator: Any, val_lock: asyncio.Lock, config: ThesisAgentConfig,
) -> tuple[CandidateSnapshot, int]:
    """One atomic rewrite or none. A failed probe never becomes the repair context."""
    if not (config.enable_binding_repair and config.enable_deterministic_pre_repair
            and config.max_pre_repair_pilot_probes > 0):
        return cur, 0
    proposal = binding_repair.propose(cur)
    if not proposal:
        return cur, 0
    source, plans = proposal
    result = await _validate_locked(validator, val_lock, source, config.pinned_pilot_version)
    trial = build_candidate_snapshot(
        round_idx=cur.round_idx, source=source, extracted_ok=True, truncated=False, val_result=result,
    )

    def target_errors(state: CandidateSnapshot) -> Counter:
        return Counter(
            d["code"] for d in state.diagnostics
            if d.get("severity") == "error" and d.get("code") in (binding_repair.CODE, binding_repair.CONNECTOR)
        )

    expected = Counter(
        binding_repair.CONNECTOR if "ends" in plan else binding_repair.CODE for plan in plans
    )
    if trial.syntax_errors or cur.error_count - trial.error_count != len(plans):
        reason = "unexpected_error_delta"
    elif target_errors(cur) != target_errors(trial) + expected:
        reason = "target_error_delta"
    elif new_errors_multiset_diff(cur.source, cur.diagnostics, source, result.diagnostics):
        reason = "new_diagnostic"
    else:
        reason = binding_repair.verify(cur, trial, plans)
    retained = trial if reason is None else cur
    retained.pre_repair_ops = [*cur.pre_repair_ops, {
        "operation": binding_repair.OPERATION, "edits": plans,
        "before_sha256": cur.source_sha256, "trial_sha256": trial.source_sha256,
        "errors_before": cur.error_count, "errors_after": trial.error_count,
        "accepted": reason is None, "rejected_reason": reason,
    }]
    return retained, 1


def compute_global_block_audit(
    best: CandidateSnapshot,
    cand: CandidateSnapshot,
) -> dict[str, Any]:
    """Record global block changes between `best` and `cand`, separating changed vs unchanged text."""
    diff = compare_counts(best.error_count, cand.error_count, best.block_errors, cand.block_errors)
    newly_reporting = diff["newly_reporting_blocks"]
    unchanged_newly_reporting = [
        q
        for q in newly_reporting
        if best.block_sha256.get(q) is not None and best.block_sha256.get(q) == cand.block_sha256.get(q)
    ]
    changed_newly_reporting = [q for q in newly_reporting if q not in unchanged_newly_reporting]
    return {
        "errors_before": diff["errors_before"],
        "errors_after": diff["errors_after"],
        "newly_reporting_blocks": newly_reporting,
        "unchanged_text_newly_reporting": unchanged_newly_reporting,
        "changed_text_newly_reporting": changed_newly_reporting,
        "cleared_blocks": diff["cleared_blocks"],
        "unmatched_blocks": diff["no_longer_matched"],
        "newly_matched_blocks": diff["newly_matched"],
    }


def _package_sha256_map(source: str) -> dict[str, str]:
    """Map uniquely-named Package scopes (`pkg:<qname>`) to their UTF-8 SHA-256 digests."""
    if not source.strip():
        return {}
    all_spans = scan_sysml_blocks(source)
    pkg_spans = [s for s in all_spans if s.kind == "Package" and s.is_block]
    counts = Counter(s.qualified_name for s in pkg_spans)
    return {
        f"pkg:{s.qualified_name}": sha256(s.slice_text(source).encode("utf-8")).hexdigest()
        for s in pkg_spans
        if counts[s.qualified_name] == 1
    }


def _scope_member_identities(source: str) -> dict[str, Counter[tuple[bool, str, str]]]:
    """Map uniquely-named block and package scopes to their direct depth-1 `(is_def, kind, name)` identities."""
    if not source.strip():
        return {}
    all_spans = scan_sysml_blocks(source)
    block_spans = [s for s in all_spans if s.kind != "Package" and s.is_block]
    pkg_spans = [s for s in all_spans if s.kind == "Package" and s.is_block]
    b_counts = Counter(s.qualified_name for s in block_spans)
    p_counts = Counter(s.qualified_name for s in pkg_spans)

    out: dict[str, Counter[tuple[bool, str, str]]] = {}
    for sp, key in (
        [(s, s.qualified_name) for s in block_spans if b_counts[s.qualified_name] == 1]
        + [(s, f"pkg:{s.qualified_name}") for s in pkg_spans if p_counts[s.qualified_name] == 1]
    ):
        txt = sp.slice_text(source)
        masked_txt = strip_comments_and_strings(txt, mask_single_quotes=True)
        open_idx = masked_txt.find("{")
        close_idx = masked_txt.rfind("}")
        if open_idx == -1 or close_idx <= open_idx:
            out[key] = Counter()
            continue
        body = txt[open_idx + 1 : close_idx]
        stmts = extract_depth0_statements(body)
        out[key] = Counter(
            (bool(st["is_def"]), str(st["kind"]), str(st["name"]))
            for st in stmts
            if st["name"]
        )
    return out


_STRUCTURAL_BEHAVIORAL_USAGE_KINDS = frozenset({
    "part", "port", "action", "state", "calc", "constraint", "requirement",
    "concern", "case", "analysis", "verification", "use case",
    "connection", "interface", "allocation", "flow", "occurrence",
})
_BIND_SUBSTITUTABLE_KINDS = frozenset({
    "attribute", "in", "out", "inout", "ref", "subject",
})
_COLLAPSE_BINDING_KINDS = frozenset({
    "attribute", "in", "out", "inout", "subject", "end", "constraint", "flow",
})
_BIND_STMT_RE = re.compile(
    r"^(?:(?:public|private|protected)\s+)?(?:binding\s+(?:[A-Za-z_][A-Za-z0-9_]*|'(?:\\.|[^'\\])+')\s+)?bind\s+"
    r"(?P<lhs>[^=;{}]+?)\s*=\s*(?P<rhs>[^;{}]+?)\s*;$"
)
_IDENT_TOKEN_RE = r"(?:[A-Za-z_][A-Za-z0-9_]*|'(?:\\.|[^'\\])+')"


def _scope_body_map(source: str) -> dict[str, str]:
    """Map uniquely-named block and package scopes to their inner body text."""
    if not source.strip():
        return {}
    all_spans = scan_sysml_blocks(source)
    block_spans = [s for s in all_spans if s.kind != "Package" and s.is_block]
    pkg_spans = [s for s in all_spans if s.kind == "Package" and s.is_block]
    b_counts = Counter(s.qualified_name for s in block_spans)
    p_counts = Counter(s.qualified_name for s in pkg_spans)
    bodies: dict[str, str] = {}
    for sp, key in (
        [(s, s.qualified_name) for s in block_spans if b_counts[s.qualified_name] == 1]
        + [(s, f"pkg:{s.qualified_name}") for s in pkg_spans if p_counts[s.qualified_name] == 1]
    ):
        txt = sp.slice_text(source)
        masked_txt = strip_comments_and_strings(txt, mask_single_quotes=True)
        open_idx = masked_txt.find("{")
        close_idx = masked_txt.rfind("}")
        if open_idx == -1 or close_idx <= open_idx:
            bodies[key] = ""
        else:
            bodies[key] = txt[open_idx + 1 : close_idx]
    return bodies


def _scope_explicit_bind_targets(body: str) -> set[str]:
    """Return canonical member names explicitly bound via depth-0 `bind <lhs> = <rhs>;` statements."""
    if not body or "bind" not in body:
        return set()
    from research.thesis_agent.patch_engine import normalize_sysml_identifier

    bound: set[str] = set()
    for st in extract_depth0_statements(body):
        decl = strip_comments_and_strings(st["text"], mask_single_quotes=False).strip()
        m = _BIND_STMT_RE.match(decl)
        if not m:
            continue
        for side in (m.group("lhs").strip(), m.group("rhs").strip()):
            # Accept direct member name (`molarMass`), `self.molarMass`, or `this.molarMass`
            segs = [seg.strip() for seg in side.split(".") if seg.strip()]
            if len(segs) == 1 and re.fullmatch(_IDENT_TOKEN_RE, segs[0]):
                bound.add(normalize_sysml_identifier(segs[0]))
            elif len(segs) == 2 and segs[0] in {"self", "this"} and re.fullmatch(_IDENT_TOKEN_RE, segs[1]):
                bound.add(normalize_sysml_identifier(segs[1]))
    return bound


def _detect_collapsed_block_bindings(
    best_source: str,
    cand_source: str,
) -> dict[str, dict[str, Any]]:
    """Detect uniquely-named braced blocks in `best_source` that collapsed into semicolon statements
    (`{ ... }` -> `;`) in `cand_source`, stripping inner bindings/parameters/constraints, and check
    whether an explicit external coupling witness (`satisfy ... by ...`, `bind <leaf>.<m>`,
    `allocate ... to ...`, `connect ... to ...`) remains in `cand_source`."""
    if not best_source.strip() or not cand_source.strip():
        return {}
    from research.thesis_agent.patch_engine import normalize_sysml_identifier

    best_spans = [s for s in scan_sysml_blocks(best_source) if s.kind != "Package" and s.is_block]
    cand_spans = [s for s in scan_sysml_blocks(cand_source) if s.kind != "Package" and s.is_block]
    b_counts = Counter(s.qualified_name for s in best_spans)
    cand_block_qnames = {s.qualified_name for s in cand_spans}
    best_bodies = _scope_body_map(best_source)
    cand_bodies = _scope_body_map(cand_source)
    cand_clean = strip_comments_and_strings(cand_source, mask_single_quotes=False)

    collapsed: dict[str, dict[str, Any]] = {}
    for sp in best_spans:
        q = sp.qualified_name
        if b_counts[q] != 1 or q in cand_block_qnames:
            continue
        body = best_bodies.get(q, "")
        if not body.strip():
            continue
        inner_stmts = extract_depth0_statements(body)
        dropped: list[str] = []
        for st in inner_stmts:
            if st["name"] and (st.get("is_redefinition") or st["kind"] in _COLLAPSE_BINDING_KINDS):
                dropped.append(f"{st['kind']}:{st['name']}" if st["kind"] else str(st["name"]))
            elif _BIND_STMT_RE.match(strip_comments_and_strings(st["text"], mask_single_quotes=False).strip()):
                dropped.append("bind_stmt")
        if not dropped:
            continue

        # Locate enclosing parent scope in `cand_source` and verify the leaf declaration collapsed to `;`
        parts = q.split("::")
        leaf_norm = normalize_sysml_identifier(sp.name)
        parent_q = "::".join(parts[:-1])
        parent_body = cand_bodies.get(parent_q)
        if parent_body is None:
            parent_body = cand_bodies.get(f"pkg:{parent_q}")
        if parent_body is None:
            continue
        collapsed_stmt_text: str | None = None
        for pst in extract_depth0_statements(parent_body):
            if pst["name"] and normalize_sysml_identifier(pst["name"]) == leaf_norm:
                p_struct = strip_comments_and_strings(pst["text"], mask_single_quotes=True).strip()
                if p_struct.endswith(";") and "{" not in p_struct:
                    collapsed_stmt_text = strip_comments_and_strings(pst["text"], mask_single_quotes=False).strip()
                    break
        if collapsed_stmt_text is None:
            continue

        witness_kinds: list[str] = []
        esc_leaf = re.escape(leaf_norm)
        if re.search(r"\ballocate\b[^;]+\bto\b", collapsed_stmt_text):
            witness_kinds.append("inline_allocate")
        if re.search(r"\bconnect\b[^;]+\bto\b", collapsed_stmt_text):
            witness_kinds.append("inline_connect")
        if re.search(rf"\bsatisfy\b[^;{{}}]*\b{esc_leaf}\b[^;{{}}]*\bby\b", cand_clean):
            witness_kinds.append("satisfy_by")
        if re.search(rf"\bbind\b[^;{{}}]*\b{esc_leaf}\s*\.", cand_clean):
            witness_kinds.append("external_bind")

        collapsed[q] = {
            "dropped_members": sorted(set(dropped)),
            "witness_status": "external_witness_present" if witness_kinds else "no_external_witness",
            "witness_kinds": sorted(set(witness_kinds)),
        }
    return collapsed


def _compute_member_edits_audit(
    best_source: str,
    best_scopes: dict[str, str],
    cand_source: str,
    cand_scopes: dict[str, str],
) -> tuple[dict[str, list[str]], dict[str, list[str]], dict[str, list[str]], dict[str, dict[str, Any]]]:
    """Compare direct declared `(is_def, kind, name)` identities in edited scopes.

    Returns `(member_loss_in_edits, kind_change_advisory, bind_substitution_advisory, collapsed_binding_advisory)`:
      - `member_loss_in_edits`: flags genuinely deleted/renamed `(is_def, name)` members AND
        suspicious downgrades of structural/behavioral occurrence usages (e.g., `part p`)
        into scalar `attribute` usages (`attribute p`).
      - `kind_change_advisory`: logs non-downgrade same-name kind transitions (e.g.,
        legitimate `attribute <-> item` or `attribute def <-> item def` SysML typing fixes).
      - `bind_substitution_advisory`: logs redefinition/value usages (`attribute :>> m = v;`,
        `in m = v;`, etc.) rewritten into explicit depth-0 `bind m = v;` statements in the
        same scope instead of falsely flagging them as member deletions.
      - `collapsed_binding_advisory`: logs braced blocks that collapsed into semicolon
        statements (`{ ... }` -> `;`) dropping inner bindings, annotated with external witness status.
    """
    best_bodies = _scope_body_map(best_source)
    cand_bodies = _scope_body_map(cand_source)
    member_loss_in_edits: dict[str, list[str]] = {}
    kind_change_advisory: dict[str, list[str]] = {}
    bind_substitution_advisory: dict[str, list[str]] = {}

    for sc, old_hash in best_scopes.items():
        if sc in cand_scopes and cand_scopes[sc] != old_hash:
            b_stmts = extract_depth0_statements(best_bodies.get(sc, ""))
            c_stmts = extract_depth0_statements(cand_bodies.get(sc, ""))
            bm = Counter(
                (bool(st["is_def"]), str(st["kind"]), str(st["name"]))
                for st in b_stmts
                if st["name"]
            )
            cm = Counter(
                (bool(st["is_def"]), str(st["kind"]), str(st["name"]))
                for st in c_stmts
                if st["name"]
            )
            b_redef_or_subst: dict[str, bool] = {}
            for st in b_stmts:
                if st["name"] and not st["is_def"]:
                    if st.get("is_redefinition") or st["kind"] in _BIND_SUBSTITUTABLE_KINDS:
                        b_redef_or_subst[str(st["name"])] = bool(st.get("is_redefinition"))

            cand_bound_names = _scope_explicit_bind_targets(cand_bodies.get(sc, ""))

            b_by_id = Counter((is_def, name) for is_def, _k, name in bm.elements())
            c_by_id = Counter((is_def, name) for is_def, _k, name in cm.elements())
            lost_ids = b_by_id - c_by_id

            losses: list[str] = []
            bind_subs: list[str] = []
            for is_def, name in sorted(lost_ids.elements()):
                if (not is_def) and (name in b_redef_or_subst) and (name in cand_bound_names):
                    tag = "redef->bind" if b_redef_or_subst[name] else "usage->bind"
                    bind_subs.append(f"{tag}:{name}")
                else:
                    losses.append(f"{'def:' if is_def else ''}{name}")

            advisories: list[str] = []
            # Check same-(is_def, name) kind changes for suspicious occurrence -> attribute downgrades
            for (is_def, kind, name), cnt in (bm - cm).items():
                if lost_ids.get((is_def, name), 0) > 0:
                    continue
                new_kinds = [nk for nd, nk, nn in (cm - bm).elements() if nd == is_def and nn == name]
                if (not is_def) and (kind in _STRUCTURAL_BEHAVIORAL_USAGE_KINDS) and ("attribute" in new_kinds):
                    losses.extend([f"{kind}->{'attribute'}:{name}"] * cnt)
                elif new_kinds:
                    advisories.append(f"{'def:' if is_def else ''}{kind}->{new_kinds[0]}:{name}")

            if losses:
                member_loss_in_edits[sc] = sorted(losses)
            if advisories:
                kind_change_advisory[sc] = sorted(set(advisories))
            if bind_subs:
                bind_substitution_advisory[sc] = sorted(set(bind_subs))

    collapsed_binding_advisory = _detect_collapsed_block_bindings(best_source, cand_source)
    return member_loss_in_edits, kind_change_advisory, bind_substitution_advisory, collapsed_binding_advisory


def _compute_member_loss_in_edits(
    best_source: str,
    best_scopes: dict[str, str],
    cand_source: str,
    cand_scopes: dict[str, str],
) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Backward-compatible wrapper returning `(member_loss_in_edits, kind_change_advisory)`."""
    mloss, kadvisory, _bind_sub, _collapsed = _compute_member_edits_audit(
        best_source, best_scopes, cand_source, cand_scopes
    )
    return mloss, kadvisory


def target_progress(best: CandidateSnapshot, cand: CandidateSnapshot) -> dict[str, Any]:
    """Use the same pre-edit, locatable static errors for all H1 arms.

    Tracks both uniquely-scoped non-Package blocks (`block_sha256`) and uniquely-scoped
    Package containers (`pkg:<PkgName>`), including semantic diagnostics without quoted
    target symbols (`k[1] or k[2] or k[3]`), and credits multiset error reduction only
    while the owning block/package AND its direct declared `(is_def, name)` identities
    (plus protection against structural/behavioral usage -> attribute downgrades) still
    exist in `cand` (allowing explicit `bind` substitutions of redefinitions/value usages)
    and no new error is introduced inside edited scopes.
    """
    def errors(snap):
        return diagnostic_identity_counter(snap.source, snap.diagnostics)

    before, after = errors(best), errors(cand)
    best_scopes = {**best.block_sha256, **_package_sha256_map(best.source)}
    cand_scopes = {**cand.block_sha256, **_package_sha256_map(cand.source)}
    (
        member_loss_in_edits,
        kind_change_advisory,
        bind_substitution_advisory,
        collapsed_binding_advisory,
    ) = _compute_member_edits_audit(
        best.source, best_scopes, cand.source, cand_scopes
    )

    # No credit for disappearing declarations/packages, disappearing/downgraded members inside
    # an edited scope, anonymous empty errors, or parser failure.
    targets = {
        k
        for k in before
        if k[0] != "syntax" and (k[1] or k[2] or k[3]) and k[4] in best_scopes
    }
    comparable = {k for k in targets if k[4] in cand_scopes}
    resolved_count = sum(
        before[k] - after[k]
        for k in comparable
        if after[k] < before[k] and k[4] not in member_loss_in_edits
    )
    new_in_edits = sum(
        cnt
        for k, cnt in (after - before).items()
        if k[4] in cand_scopes and best_scopes.get(k[4]) != cand_scopes[k[4]]
    )
    out: dict[str, Any] = {
        "targets": sum(before[k] for k in targets),
        "unmatched": sum(before[k] for k in targets - comparable),
        "resolved": resolved_count if not cand.syntax_errors and cand.extracted_ok and not cand.truncated else 0,
        "new_in_edits": new_in_edits,
        "member_loss_in_edits": member_loss_in_edits,
        "kind_change_advisory": kind_change_advisory,
    }
    if bind_substitution_advisory:
        out["bind_substitution_advisory"] = bind_substitution_advisory
    if collapsed_binding_advisory:
        out["collapsed_binding_advisory"] = collapsed_binding_advisory
    return out


def compute_cumulative_erosion(
    initial: CandidateSnapshot,
    cand: CandidateSnapshot,
    config: ThesisAgentConfig,
) -> dict[str, Any]:
    """Track cumulative R1 -> Rk statement and family erosion across multi-round repairs so
    gradual per-round drops that each stay below single-step thresholds remain visible."""
    if initial.modeling_total <= 0:
        return {
            "initial_modeling_total": initial.modeling_total,
            "cand_modeling_total": cand.modeling_total,
            "cumulative_drop_ratio": 0.0,
            "exceeds_max_drop_ratio": False,
            "exceeds_extreme_drop_ratio": False,
            "wiped_families": [],
            "lost_counts": {},
        }
    drop_ratio = (initial.modeling_total - cand.modeling_total) / initial.modeling_total
    wiped_families = [
        fam
        for fam in ("constraint_requirement", "transition_succession")
        if int(initial.statement_counts.get(fam, 0)) >= 2 and int(cand.statement_counts.get(fam, 0)) == 0
    ]
    lost_counts = {
        k: n - cand.statement_counts.get(k, 0)
        for k, n in initial.statement_counts.items()
        if k not in {"package", "import_alias", "other_stmt"} and n > cand.statement_counts.get(k, 0)
    }
    return {
        "initial_modeling_total": initial.modeling_total,
        "cand_modeling_total": cand.modeling_total,
        "cumulative_drop_ratio": round(drop_ratio, 4),
        "exceeds_max_drop_ratio": bool(
            initial.modeling_total >= config.min_modeling_statements_for_drop_guard
            and drop_ratio > config.max_statement_drop_ratio
        ),
        "exceeds_extreme_drop_ratio": bool(
            initial.modeling_total >= config.min_modeling_statements_for_extreme_drop
            and drop_ratio > config.extreme_statement_drop_ratio
        ),
        "wiped_families": wiped_families,
        "lost_counts": lost_counts,
    }


def content_evidence(best: CandidateSnapshot, cand: CandidateSnapshot) -> dict[str, Any]:
    """Side-channel for manual review, including losses masked by additions."""
    losses = {k: n - cand.statement_counts.get(k, 0) for k, n in best.statement_counts.items()
              if k not in {"package", "import_alias", "other_stmt"} and n > cand.statement_counts.get(k, 0)}
    comparable = (not best.syntax_errors and not cand.syntax_errors
                  and best.entity_count is not None and cand.entity_count is not None)
    return {"lost_counts": losses, "statement_delta": cand.modeling_total - best.modeling_total,
            "entities_observable": comparable,
            "entity_delta": cand.entity_count - best.entity_count if comparable else None}


def evaluate_candidate_acceptance(
    *,
    best: CandidateSnapshot | None,
    cand: CandidateSnapshot,
    route_info: dict[str, Any],
    config: ThesisAgentConfig,
    patch_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    M5: Four-Layer Sequential Candidate Acceptance Adjudicator with Global Block Audit.

    Returns `{"accepted": bool, "reason": str, "details": dict, "block_audit": dict | None}`.
    """
    block_audit = compute_global_block_audit(best, cand) if best is not None else None

    # Layer 1a: patch protocol failure, truncation, or extraction failure
    if patch_meta is not None and not patch_meta.get("ok", True):
        return {
            "accepted": False,
            "reason": str(patch_meta.get("reason") or "patch_protocol_failed"),
            "details": dict(patch_meta.get("details") or {}),
            "block_audit": block_audit,
        }

    if not cand.extracted_ok or not cand.source.strip():
        return {"accepted": False, "reason": "extraction_failed", "details": {}, "block_audit": block_audit}

    if best is not None and cand.truncated:
        return {"accepted": False, "reason": "truncated_output", "details": {}, "block_audit": block_audit}

    # Layer 1b: Path C ambiguous-scope retention + protected-region & candidate boundary check
    if (
        best is not None
        and config.enable_scoped_repair_and_rollback
        and route_info.get("route") == "path_c_scoped_semantic"
    ):
        plan = route_info.get("authorization_plan")
        plan_status = route_info.get("plan_status") or (plan.get("plan_status") if isinstance(plan, dict) else None)
        if plan_status == "fallback_ambiguous_scope":
            return {
                "accepted": False,
                "reason": "ambiguous_authorization_scope",
                "details": {"fallback_reason": (plan or {}).get("fallback_reason")},
                "block_audit": block_audit,
            }
        if route_info.get("scope_enforced") and not (patch_meta and patch_meta.get("protected_bytes_verified")):
            if isinstance(plan, dict) and plan.get("protected_intervals"):
                bound_ok, bound_reason, bound_details = verify_candidate_boundaries(
                    best.source, cand.source, plan
                )
                if not bound_ok:
                    return {
                        "accepted": False,
                        "reason": bound_reason or "out_of_scope_modification",
                        "details": bound_details,
                        "block_audit": block_audit,
                    }
            else:
                ok_scope, violated = check_locked_blocks_unchanged(cand.source, route_info.get("locked_hashes") or {})
                if not ok_scope:
                    return {
                        "accepted": False,
                        "reason": "out_of_scope_modification",
                        "details": {"violated_blocks": violated},
                        "block_audit": block_audit,
                    }

    if best is None:
        return {"accepted": True, "reason": "initial_candidate", "details": {}, "block_audit": None}

    # Layer 3: Three-trigger Content-Retention Guard (M5 / P4 / H2b)
    if config.enable_scoped_repair_and_rollback and config.enable_content_guard and best.modeling_total > 0:
        drop_ratio = (best.modeling_total - cand.modeling_total) / best.modeling_total

        # Trigger 1: Extreme source-statement collapse (independent of partial AST entity_count!)
        if (
            best.modeling_total >= config.min_modeling_statements_for_extreme_drop
            and drop_ratio > config.extreme_statement_drop_ratio
        ):
            return {
                "accepted": False,
                "reason": "content_deletion_guard",
                "details": {
                    "trigger": "extreme_statement_drop",
                    "best_modeling_total": best.modeling_total,
                    "cand_modeling_total": cand.modeling_total,
                    "drop_ratio": round(drop_ratio, 4),
                    "best_entity_count": best.entity_count,
                    "cand_entity_count": cand.entity_count,
                },
                "block_audit": block_audit,
            }

        # Trigger 2: Critical family wipeout (constraint_requirement or transition_succession >=2 -> 0)
        wiped_families = [
            fam
            for fam in ("constraint_requirement", "transition_succession")
            if int(best.statement_counts.get(fam, 0)) >= 2 and int(cand.statement_counts.get(fam, 0)) == 0
        ]
        if wiped_families and drop_ratio > config.critical_family_wipeout_drop_ratio:
            return {
                "accepted": False,
                "reason": "content_deletion_guard",
                "details": {
                    "trigger": "critical_family_wipeout",
                    "wiped_families": wiped_families,
                    "best_modeling_total": best.modeling_total,
                    "cand_modeling_total": cand.modeling_total,
                    "drop_ratio": round(drop_ratio, 4),
                },
                "block_audit": block_audit,
            }

        # Trigger 3: Syntax-clear joint statement + Pilot entity count guard
        if (
            best.syntax_errors == 0
            and best.modeling_total >= config.min_modeling_statements_for_drop_guard
            and drop_ratio > config.max_statement_drop_ratio
        ):
            entities_dropped = (
                best.entity_count is None
                or cand.entity_count is None
                or cand.entity_count < best.entity_count
            )
            if config.controlled_v2:
                # Missing evidence is not evidence of deletion. Partial graphs remain proxies.
                evidence = content_evidence(best, cand)
                entities_dropped = evidence["entities_observable"] and evidence["entity_delta"] < 0
            if entities_dropped:
                return {
                    "accepted": False,
                    "reason": "content_deletion_guard",
                    "details": {
                        "trigger": "joint_statement_and_entity_drop",
                        "best_modeling_total": best.modeling_total,
                        "cand_modeling_total": cand.modeling_total,
                        "drop_ratio": round(drop_ratio, 4),
                        "best_entity_count": best.entity_count,
                        "cand_entity_count": cand.entity_count,
                    },
                    "block_audit": block_audit,
                }

    # Ablation mode (`no_scope_guard`): GCR-like unconditional replacement without regressing valid -> invalid
    if not config.enable_scoped_repair_and_rollback:
        if best.valid and not cand.valid:
            return {"accepted": False, "reason": "broke_valid_compilation", "details": {}, "block_audit": block_audit}
        return {"accepted": True, "reason": "ablation_unscoped_replace", "details": {}, "block_audit": block_audit}

    # Layer 2: Staged Compile Progress + Strict S2 Obligation Progress + Edited-Block Regression Check
    if best.valid:
        if not cand.valid:
            return {"accepted": False, "reason": "broke_valid_compilation", "details": {}, "block_audit": block_audit}

        if best.obligations:
            best_by_id = {
                str(ob["obligation_id"]): ob
                for ob in best.obligations
                if ob.get("obligation_id")
            }
            cand_by_id = {
                str(ob["obligation_id"]): ob
                for ob in cand.obligations
                if ob.get("obligation_id")
            }

            # S2 Rule 1: Every previously covered obligation MUST remain covered (zero regression)
            regressed_covered = sorted(
                oid
                for oid, ob in best_by_id.items()
                if ob.get("status") == "covered"
                and (
                    cand_by_id.get(oid, {}).get("status") != "covered"
                    or not cand_by_id.get(oid, {}).get("witness")
                )
            )
            if regressed_covered:
                return {
                    "accepted": False,
                    "reason": "semantic_polish_regressed_covered_obligation",
                    "details": {
                        "regressed_covered_obligations": regressed_covered,
                        "before_covered": sum(1 for ob in best_by_id.values() if ob.get("status") == "covered"),
                        "after_covered": sum(1 for ob in cand_by_id.values() if ob.get("status") == "covered"),
                    },
                    "block_audit": block_audit,
                }

            # S2 Rule 2: At least one targeted `missing` obligation MUST become `covered` with witness
            # (`missing -> unverifiable` or disappearance does NOT count as improvement!)
            targeted_ids = list(
                route_info.get("targeted_obligation_ids")
                or [
                    oid
                    for oid, ob in best_by_id.items()
                    if ob.get("status") == "missing" and ob.get("confidence") == "high"
                ]
            )
            newly_covered = sorted(
                oid
                for oid in targeted_ids
                if best_by_id.get(oid, {}).get("status") == "missing"
                and cand_by_id.get(oid, {}).get("status") == "covered"
                and bool(cand_by_id.get(oid, {}).get("witness"))
            )
            turned_unverifiable = sorted(
                oid
                for oid in targeted_ids
                if best_by_id.get(oid, {}).get("status") == "missing"
                and cand_by_id.get(oid, {}).get("status") in {"unverifiable", None}
            )
            still_missing = sorted(
                oid
                for oid in targeted_ids
                if best_by_id.get(oid, {}).get("status") == "missing"
                and cand_by_id.get(oid, {}).get("status") == "missing"
            )
            if newly_covered:
                return {
                    "accepted": True,
                    "reason": "semantic_polish_verified_coverage_gain",
                    "details": {
                        "targeted_obligations": targeted_ids,
                        "newly_covered_obligations": newly_covered,
                        "still_missing_obligations": still_missing,
                        "turned_unverifiable_obligations": turned_unverifiable,
                        "before_high_findings": best.audit_high_count,
                        "after_high_findings": cand.audit_high_count,
                    },
                    "block_audit": block_audit,
                }
            return {
                "accepted": False,
                "reason": "semantic_polish_no_verified_coverage_gain",
                "details": {
                    "targeted_obligations": targeted_ids,
                    "newly_covered_obligations": [],
                    "still_missing_obligations": still_missing,
                    "turned_unverifiable_obligations": turned_unverifiable,
                    "before_high_findings": best.audit_high_count,
                    "after_high_findings": cand.audit_high_count,
                },
                "block_audit": block_audit,
            }

        # Backward-compatible fallback only when synthetic snapshots omit `obligations`
        if cand.audit_high_count < best.audit_high_count:
            return {
                "accepted": True,
                "reason": "semantic_polish_improved",
                "details": {
                    "before_high_findings": best.audit_high_count,
                    "after_high_findings": cand.audit_high_count,
                },
                "block_audit": block_audit,
            }
        return {"accepted": False, "reason": "semantic_polish_no_improvement", "details": {}, "block_audit": block_audit}

    if cand.valid:
        valid_details: dict[str, Any] = {}
        if best is not None and best.syntax_errors == 0:
            best_scopes = {**best.block_sha256, **_package_sha256_map(best.source)}
            cand_scopes = {**cand.block_sha256, **_package_sha256_map(cand.source)}
            mloss, kadvisory, bind_sub, collapsed = _compute_member_edits_audit(
                best.source, best_scopes, cand.source, cand_scopes
            )
            if mloss:
                valid_details["member_loss_in_edits_advisory"] = mloss
            if kadvisory:
                valid_details["kind_change_advisory"] = kadvisory
            if bind_sub:
                valid_details["bind_substitution_advisory"] = bind_sub
            if collapsed:
                valid_details["collapsed_binding_advisory"] = collapsed
        return {"accepted": True, "reason": "compiled_valid", "details": valid_details, "block_audit": block_audit}

    # Syntax-unblock priority: clearing syntax errors is genuine progress even if downstream errors appear.
    if best.syntax_errors > 0 and cand.syntax_errors == 0:
        return {
            "accepted": True,
            "reason": "syntax_unblocked_progress",
            "details": {
                "before_syntax_errors": best.syntax_errors,
                "after_syntax_errors": 0,
                "before_total_errors": best.error_count,
                "after_total_errors": cand.error_count,
            },
            "block_audit": block_audit,
        }

    if best.syntax_errors > 0 and cand.syntax_errors < best.syntax_errors:
        return {
            "accepted": True,
            "reason": "syntax_errors_reduced",
            "details": {
                "before_syntax_errors": best.syntax_errors,
                "after_syntax_errors": cand.syntax_errors,
            },
            "block_audit": block_audit,
        }

    if best.syntax_errors == 0 and cand.syntax_errors == 0 and cand.error_count < best.error_count:
        evidence: dict[str, Any] | None = None
        if config.controlled_v2:
            evidence = target_progress(best, cand)
            if evidence["new_in_edits"] or evidence.get("member_loss_in_edits") or not evidence["resolved"]:
                return {"accepted": False, "reason": "static_progress_unverified",
                        "details": evidence, "block_audit": block_audit}
        # Same-stage check: reject if a reliably-attributed text-changed block introduced new errors
        changed_reg = (block_audit or {}).get("changed_text_newly_reporting") or []
        if changed_reg:
            return {
                "accepted": False,
                "reason": "edited_block_regression",
                "details": {
                    "changed_text_newly_reporting": changed_reg,
                    "before_total_errors": best.error_count,
                    "after_total_errors": cand.error_count,
                },
                "block_audit": block_audit,
            }
        sem_details: dict[str, Any] = {
            "before_total_errors": best.error_count,
            "after_total_errors": cand.error_count,
        }
        if evidence is not None:
            sem_details["target_progress"] = evidence
            if evidence.get("kind_change_advisory"):
                sem_details["kind_change_advisory"] = evidence["kind_change_advisory"]
            if evidence.get("bind_substitution_advisory"):
                sem_details["bind_substitution_advisory"] = evidence["bind_substitution_advisory"]
            if evidence.get("collapsed_binding_advisory"):
                sem_details["collapsed_binding_advisory"] = evidence["collapsed_binding_advisory"]
        return {
            "accepted": True,
            "reason": "semantic_errors_reduced",
            "details": sem_details,
            "block_audit": block_audit,
        }

    return {
        "accepted": False,
        "reason": "no_compile_progress",
        "details": {
            "best_syntax_errors": best.syntax_errors,
            "cand_syntax_errors": cand.syntax_errors,
            "best_total_errors": best.error_count,
            "cand_total_errors": cand.error_count,
        },
        "block_audit": block_audit,
    }
