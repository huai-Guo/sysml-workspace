"""
Deterministic pre-repair, three-way repair routing, 1-hop dependency expansion,
locked-block byte-equality verification, extended SysML v2 statement-family guard,
and C5 four-layer candidate acceptance adjudication.
"""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Any

from sysml_workspace.parser.ast_blocks import scan_sysml_blocks
from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult

from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.diagnostics import import_probe, scoped_errors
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
    Replace comments (and optionally strings/quoted ids) with spaces, preserving
    newlines and character positions.
    """
    chars = list(source)
    n = len(chars)
    i = 0
    while i < n:
        c = chars[i]
        nxt = chars[i + 1] if i + 1 < n else ""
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
        if c == '"' or (mask_single_quotes and c == "'"):
            quote = c
            chars[i] = " "
            i += 1
            while i < n and chars[i] != quote:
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
    Apply safe, zero-LLM-call deterministic pre-repairs:
      1. `import` -> `private import` when Pilot points to a bare import syntax error;
      2. Uniquely resolved Pilot 0.63.1 standard-library `import <Lib>::*;` when syntax
         has already cleared and `Couldn't resolve reference` names a unique pinned symbol.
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
        # Strictly require an unambiguous single library match.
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


def compute_repair_route_and_scope(
    *,
    source: str,
    extracted_ok: bool,
    truncated: bool,
    val_result: SysMLValidationResult | None,
    config: ThesisAgentConfig,
) -> dict[str, Any]:
    """
    Determine C4 repair route (Path A / Path B / Path C) and 1-hop allowed edit scope.
    """
    if (config.enable_truncation_recovery and (truncated or not extracted_ok)) or not source.strip():
        return {
            "route": "path_a_truncation_recovery",
            "scope_enforced": False,
            "allowed_blocks": [],
            "locked_blocks": [],
            "locked_hashes": {},
            "prompt_diagnostics": [],
            "syntax_windows": [],
        }

    assert val_result is not None
    errors = [d for d in val_result.diagnostics if d.severity == "error"]
    syntax_errs = [d for d in errors if d.kind == "syntax"]

    if syntax_errs:
        sorted_syn = sorted(
            syntax_errs,
            key=lambda d: (d.line if d.line is not None else 10**9, d.column if d.column is not None else 10**9),
        )
        deduped: list[dict[str, Any]] = []
        seen: set[tuple[Any, ...]] = set()
        for d in sorted_syn:
            k = _diagnostic_key(d)
            if k in seen:
                continue
            seen.add(k)
            deduped.append(_format_diag_dict(d))
            if len(deduped) >= config.max_syntax_diagnostics_in_prompt:
                break
        return {
            "route": "path_b_syntax_unblock",
            "scope_enforced": False,
            "allowed_blocks": [],
            "locked_blocks": [],
            "locked_hashes": {},
            "prompt_diagnostics": deduped,
            "syntax_windows": _syntax_windows(source, deduped),
            "suppressed_downstream_errors": max(0, len(errors) - len(syntax_errs)),
        }

    # Path C: Syntax cleared; inspect semantic errors and build 1-hop AST/lexical scope.
    sorted_sem = sorted(
        errors,
        key=lambda d: (d.line if d.line is not None else 10**9, d.column if d.column is not None else 10**9),
    )
    prompt_sem: list[dict[str, Any]] = []
    seen_sem: set[tuple[Any, ...]] = set()
    for d in sorted_sem:
        k = _diagnostic_key(d)
        if k in seen_sem:
            continue
        seen_sem.add(k)
        prompt_sem.append(_format_diag_dict(d))
        if len(prompt_sem) >= config.max_semantic_diagnostics_in_prompt:
            break

    snap = scoped_errors(source, val_result)
    block_errors: dict[str, int] = snap["block_errors"]
    block_hashes: dict[str, str] = snap["block_sha256"]
    errored_blocks = sorted(qname for qname, cnt in block_errors.items() if cnt > 0)

    spans = [
        s
        for s in scan_sysml_blocks(source)
        if s.kind != "Package" and s.is_block and s.qualified_name in block_errors
    ]
    span_by_qname = {s.qualified_name: s for s in spans}
    clean_slices = {
        qname: strip_comments_and_strings(sp.slice_text(source), mask_single_quotes=False)
        for qname, sp in span_by_qname.items()
    }

    # If >0 unscoped errors or no identified errored blocks or disabled guard, do not enforce hard lock.
    if (
        not config.enable_scoped_repair_and_rollback
        or not errored_blocks
        or len(block_errors) <= 1
    ):
        return {
            "route": "path_c_scoped_semantic",
            "scope_enforced": False,
            "errored_blocks": errored_blocks,
            "expanded_blocks": [],
            "allowed_blocks": errored_blocks,
            "locked_blocks": [],
            "locked_hashes": {},
            "prompt_diagnostics": prompt_sem,
            "unscoped_errors": snap["unscoped_errors"],
        }

    # 1-hop bidirectional declarative dependency expansion across unique blocks
    expanded: set[str] = set()
    for eq in errored_blocks:
        e_text = clean_slices[eq]
        e_name = span_by_qname[eq].name
        e_pat = re.compile(rf"\b{re.escape(e_name)}\b")
        for other_q, other_sp in span_by_qname.items():
            if other_q in errored_blocks:
                continue
            o_pat = re.compile(rf"\b{re.escape(other_sp.name)}\b")
            if o_pat.search(e_text) or e_pat.search(clean_slices[other_q]):
                expanded.add(other_q)

    # Also allow adding imports/referenced symbols cleanly without breaking if > ratio threshold.
    total_blocks = len(block_errors)
    allowed_set = set(errored_blocks) | expanded
    if len(allowed_set) / total_blocks > config.max_scope_block_ratio:
        # Trim 1-hop expansion back to directly errored blocks if budget ratio exceeded.
        allowed_set = set(errored_blocks)
        expanded = set()

    # If still >= max_scope_block_ratio or nothing left to lock, enforce only if >= 1 locked block remains.
    locked_blocks = sorted(set(block_errors) - allowed_set)
    scope_enforced = bool(locked_blocks) and (len(allowed_set) / total_blocks <= config.max_scope_block_ratio)
    locked_hashes = {q: block_hashes[q] for q in locked_blocks} if scope_enforced else {}

    return {
        "route": "path_c_scoped_semantic",
        "scope_enforced": scope_enforced,
        "errored_blocks": errored_blocks,
        "expanded_blocks": sorted(expanded),
        "allowed_blocks": sorted(allowed_set),
        "locked_blocks": locked_blocks if scope_enforced else [],
        "locked_hashes": locked_hashes,
        "prompt_diagnostics": prompt_sem,
        "unscoped_errors": snap["unscoped_errors"],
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
        qname_slices[sp.qualified_name].append(sha256(sp.slice_text(cand_source).encode()).hexdigest())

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
    pre_repair_ops: list[dict[str, Any]] = field(default_factory=list)

    @property
    def audit_high_count(self) -> int:
        return sum(1 for f in self.audit_findings if f.get("confidence") == "high")


def build_candidate_snapshot(
    *,
    round_idx: int,
    source: str,
    extracted_ok: bool,
    truncated: bool,
    val_result: SysMLValidationResult | None,
    audit_findings: list[dict[str, Any]] | None = None,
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
        pre_repair_ops=pre_repair_ops or [],
    )


def evaluate_candidate_acceptance(
    *,
    best: CandidateSnapshot | None,
    cand: CandidateSnapshot,
    route_info: dict[str, Any],
    config: ThesisAgentConfig,
) -> dict[str, Any]:
    """
    C5 Four-Layer Sequential Candidate Acceptance Adjudicator.

    Returns `{"accepted": bool, "reason": str, "details": dict}`.
    """
    # Layer 1a: extraction & non-empty usability check
    if not cand.extracted_ok or not cand.source.strip():
        return {"accepted": False, "reason": "extraction_failed", "details": {}}

    # Layer 1b: Path C out-of-scope byte-equality check
    if (
        best is not None
        and config.enable_scoped_repair_and_rollback
        and route_info.get("route") == "path_c_scoped_semantic"
        and route_info.get("scope_enforced")
    ):
        ok_scope, violated = check_locked_blocks_unchanged(cand.source, route_info.get("locked_hashes") or {})
        if not ok_scope:
            return {
                "accepted": False,
                "reason": "out_of_scope_modification",
                "details": {"violated_blocks": violated},
            }

    if best is None:
        return {"accepted": True, "reason": "initial_candidate", "details": {}}

    # Layer 3: Joint Content-Retention Guard (Extended statement-family count + Pilot entities)
    if (
        config.enable_scoped_repair_and_rollback
        and best.modeling_total >= config.min_modeling_statements_for_drop_guard
    ):
        drop_ratio = (best.modeling_total - cand.modeling_total) / best.modeling_total
        entities_dropped = (
            best.entity_count is None
            or cand.entity_count is None
            or cand.entity_count < best.entity_count
        )
        if drop_ratio > config.max_statement_drop_ratio and entities_dropped:
            return {
                "accepted": False,
                "reason": "content_deletion_guard",
                "details": {
                    "best_modeling_total": best.modeling_total,
                    "cand_modeling_total": cand.modeling_total,
                    "drop_ratio": round(drop_ratio, 4),
                    "best_entity_count": best.entity_count,
                    "cand_entity_count": cand.entity_count,
                },
            }

    # If scope guard is disabled (ablation mode), fall back to GCR-like unconditional replacement
    # as long as extracted_ok is True and we do not regress from valid -> invalid.
    if not config.enable_scoped_repair_and_rollback:
        if best.valid and not cand.valid:
            return {"accepted": False, "reason": "broke_valid_compilation", "details": {}}
        return {"accepted": True, "reason": "ablation_unscoped_replace", "details": {}}

    # Layer 2: Staged Compile Progress + Semantic Polish Progress
    if best.valid:
        if not cand.valid:
            return {"accepted": False, "reason": "broke_valid_compilation", "details": {}}
        if cand.audit_high_count < best.audit_high_count:
            return {
                "accepted": True,
                "reason": "semantic_polish_improved",
                "details": {
                    "before_high_findings": best.audit_high_count,
                    "after_high_findings": cand.audit_high_count,
                },
            }
        return {"accepted": False, "reason": "semantic_polish_no_improvement", "details": {}}

    if cand.valid:
        return {"accepted": True, "reason": "compiled_valid", "details": {}}

    # Syntax-unblock priority: clearing syntax errors is genuine progress even if total errors rise.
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
        }

    if best.syntax_errors > 0 and cand.syntax_errors < best.syntax_errors:
        return {
            "accepted": True,
            "reason": "syntax_errors_reduced",
            "details": {
                "before_syntax_errors": best.syntax_errors,
                "after_syntax_errors": cand.syntax_errors,
            },
        }

    if best.syntax_errors == 0 and cand.syntax_errors == 0 and cand.error_count < best.error_count:
        return {
            "accepted": True,
            "reason": "semantic_errors_reduced",
            "details": {
                "before_total_errors": best.error_count,
                "after_total_errors": cand.error_count,
            },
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
    }
