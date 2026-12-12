"""Local intervention, scope attribution, diagnostic identity diff, and clustering."""
from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import asdict
from hashlib import sha256
from typing import Any

from sysml_workspace.parser.ast_blocks import SysMLBlockSpan, scan_sysml_blocks
from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult

# Quoted names and strings are tokens, comments are trivia. Never patch their contents.
_TOKENS = re.compile(
    r"""//[^\r\n]*|/\*[\s\S]*?(?:\*/|\Z)|"(?:\\.|[^"\\])*("|$)|'(?:\\.|[^'\\])*('|$)|\w+|[^\s]"""
)
_QUOTED_SYMBOL_RE = re.compile(r"'([^']+)'")
_UNRESOLVED_SYMBOL_RE = re.compile(r"Couldn't resolve reference to (\w+) '([^']+)'")
_NORM_QUOTED_RE = re.compile(r"'[^']*'")
_NORM_DQUOTED_RE = re.compile(r'"[^"]*"')
_NORM_NUM_RE = re.compile(r"\b\d+(?:\.\d+)?\b")


def utf16_to_char_offset(source: str, utf16_offset: int | None) -> int | None:
    """Convert Xtext UTF-16 code-unit offset safely to Python str character offset."""
    if utf16_offset is None or utf16_offset < 0:
        return None
    utf16 = source.encode("utf-16-le")
    byte_pos = utf16_offset * 2
    if byte_pos > len(utf16):
        return None
    if byte_pos == len(utf16):
        return len(source)
    return len(utf16[:byte_pos].decode("utf-16-le", errors="surrogatepass"))


def normalize_diagnostic_pattern(message: str) -> str:
    """Conservatively normalize identifiers/literals in Pilot diagnostic messages."""
    text = _NORM_QUOTED_RE.sub("'<ID>'", (message or "").strip())
    text = _NORM_DQUOTED_RE.sub('"<STR>"', text)
    text = _NORM_NUM_RE.sub("<NUM>", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_target_symbol(message: str) -> str | None:
    """Extract the primary referenced symbol name from a Pilot diagnostic message, if any."""
    msg = (message or "").strip()
    m_unres = _UNRESOLVED_SYMBOL_RE.search(msg)
    if m_unres:
        return m_unres.group(2).strip()
    m_q = _QUOTED_SYMBOL_RE.search(msg)
    if m_q:
        return m_q.group(1).strip()
    return None


def _diag_field(d: SysMLDiagnostic | dict[str, Any], name: str, default: Any = None) -> Any:
    if isinstance(d, dict):
        return d.get(name, default)
    return getattr(d, name, default)


def import_probe(source: str, result: SysMLValidationResult) -> tuple[str, list[int]]:
    """Try a private-visibility hypothesis only after Pilot points to a bare import."""
    points = {
        d.offset
        for d in result.diagnostics
        if d.severity == "error" and d.kind == "syntax" and "'import'" in d.message
    }
    if result.valid or not points:
        return source, []
    previous = None
    positions = []
    for token in _TOKENS.finditer(source):
        word = token[0]
        if word.startswith(("//", "/*")):
            continue
        if word == "import" and previous in {None, ";", "{", "}"}:
            positions.append(token.start())
        previous = word
    if not any(len(source[:i].encode("utf-16-le")) // 2 in points for i in positions):
        return source, []
    parts = []
    start = 0
    for i in positions:
        parts.extend((source[start:i], "private "))
        start = i
    return "".join([*parts, source[start:]]), positions


def map_diagnostic_scopes(
    source: str,
    diag: SysMLDiagnostic | dict[str, Any],
    spans: list[SysMLBlockSpan],
    unique_non_pkg: set[str],
    unique_pkgs: set[str],
) -> tuple[str | None, str | None, bool]:
    """
    Map one diagnostic to `(unique_block_qname, unique_package_qname, fell_in_duplicate_block)`.

    Uses Xtext UTF-16 offset first; falls back to 1-based line ONLY for package ownership
    when offset is absent. Ambiguous/duplicate names are never forced into a single identity.
    """
    raw_offset = _diag_field(diag, "offset")
    char_off = utf16_to_char_offset(source, raw_offset if isinstance(raw_offset, int) else None)
    if char_off is None or char_off >= len(source):
        return None, None, False

    containing_blocks = [
        s for s in spans if s.kind != "Package" and s.is_block and s.start_offset <= char_off < s.end_offset
    ]
    deepest_block = max(containing_blocks, key=lambda s: s.depth, default=None)
    block_q: str | None = None
    in_dup = False
    if deepest_block is not None:
        if deepest_block.qualified_name in unique_non_pkg:
            block_q = deepest_block.qualified_name
        else:
            in_dup = True

    containing_pkgs = [
        s for s in spans if s.kind == "Package" and s.is_block and s.start_offset <= char_off < s.end_offset
    ]
    deepest_pkg = max(containing_pkgs, key=lambda s: s.depth, default=None)
    pkg_q = deepest_pkg.qualified_name if (deepest_pkg is not None and deepest_pkg.qualified_name in unique_pkgs) else None
    return block_q, pkg_q, in_dup


def scoped_errors(source: str, result: SysMLValidationResult) -> dict[str, Any]:
    """Count lexical scopes conservatively; ambiguous names never identify a block."""
    errors = [d for d in result.diagnostics if d.severity == "error"]
    all_spans = scan_sysml_blocks(source)
    spans = [s for s in all_spans if s.kind != "Package" and s.is_block]
    names = Counter(s.qualified_name for s in spans)
    unique_non_pkg = {q for q, c in names.items() if c == 1}
    pkg_names = Counter(s.qualified_name for s in all_spans if s.kind == "Package" and s.is_block)
    unique_pkgs = {q for q, c in pkg_names.items() if c == 1}

    counts = {q: 0 for q in unique_non_pkg}
    unscoped = 0
    duplicate_block_errors = 0
    for d in errors:
        block_q, _, in_dup = map_diagnostic_scopes(source, d, all_spans, unique_non_pkg, unique_pkgs)
        if block_q is None:
            unscoped += 1
            if in_dup:
                duplicate_block_errors += 1
        else:
            counts[block_q] += 1
    hashes = {
        s.qualified_name: sha256(s.slice_text(source).encode("utf-8")).hexdigest()
        for s in spans
        if s.qualified_name in counts
    }
    return {
        "error_count": len(errors),
        "syntax_errors": sum(d.kind == "syntax" for d in errors),
        "unscoped_errors": unscoped,
        "duplicate_block_errors": duplicate_block_errors,
        "duplicate_blocks": sorted(q for q, c in names.items() if c > 1),
        "block_errors": counts,
        "block_sha256": hashes,
    }


def diagnostic_identity_counter(
    source: str,
    diagnostics: Iterable[SysMLDiagnostic | dict[str, Any]],
    *,
    kind_filter: str | None = None,
) -> Counter[tuple[str, str, str, str, str]]:
    """
    Build a line-shift-tolerant multiset of diagnostic identities keyed by
    `(kind, code, normalized_pattern, target_symbol, stable_scope)`.
    """
    all_spans = scan_sysml_blocks(source) if source.strip() else []
    non_pkg_counts = Counter(s.qualified_name for s in all_spans if s.kind != "Package" and s.is_block)
    unique_non_pkg = {q for q, c in non_pkg_counts.items() if c == 1}
    pkg_counts = Counter(s.qualified_name for s in all_spans if s.kind == "Package" and s.is_block)
    unique_pkgs = {q for q, c in pkg_counts.items() if c == 1}

    identities: Counter[tuple[str, str, str, str, str]] = Counter()
    for d in diagnostics:
        if str(_diag_field(d, "severity", "error")) != "error":
            continue
        kind = str(_diag_field(d, "kind", "semantic"))
        if kind_filter is not None and kind != kind_filter:
            continue
        code = str(_diag_field(d, "code") or "")
        msg = str(_diag_field(d, "message") or "")
        pattern = normalize_diagnostic_pattern(msg)
        symbol = extract_target_symbol(msg) or ""
        block_q, pkg_q, _ = map_diagnostic_scopes(source, d, all_spans, unique_non_pkg, unique_pkgs)
        scope_key = block_q or (f"pkg:{pkg_q}" if pkg_q else f"unscoped:{msg.strip()}")
        identities[(kind, code, pattern, symbol, scope_key)] += 1
    return identities


def new_errors_multiset_diff(
    before_source: str,
    before_diags: Iterable[SysMLDiagnostic | dict[str, Any]],
    after_source: str,
    after_diags: Iterable[SysMLDiagnostic | dict[str, Any]],
    *,
    kind_filter: str | None = None,
    conservative: bool = False,
) -> list[dict[str, Any]]:
    """Return all error identities whose multiplicity increased from before -> after."""
    before_c = diagnostic_identity_counter(before_source, before_diags, kind_filter=kind_filter)
    after_c = diagnostic_identity_counter(after_source, after_diags, kind_filter=kind_filter)
    added = after_c - before_c
    return [
        {
            "kind": k[0],
            "code": k[1] or None,
            "pattern": k[2],
            "symbol": k[3] or None,
            "scope": k[4],
            "added_count": count,
        }
        for k, count in sorted(added.items())
    ]


def cluster_diagnostics(
    source: str,
    diagnostics: Iterable[SysMLDiagnostic | dict[str, Any]],
    *,
    max_clusters: int,
    kind_filter: str | None = None,
    conservative: bool = False,
) -> list[dict[str, Any]]:
    """
    Aggregate Pilot diagnostics into root-cause clusters keyed by
    `(kind, code_or_pattern, target_symbol, reliable_scope)`.

    When both target_symbol and reliable_scope are missing, keeps distinct lines separate
    to avoid over-merging unrelated syntax/position blockers.
    """
    all_spans = scan_sysml_blocks(source) if source.strip() else []
    non_pkg_counts = Counter(s.qualified_name for s in all_spans if s.kind != "Package" and s.is_block)
    unique_non_pkg = {q for q, c in non_pkg_counts.items() if c == 1}
    pkg_counts = Counter(s.qualified_name for s in all_spans if s.kind == "Package" and s.is_block)
    unique_pkgs = {q for q, c in pkg_counts.items() if c == 1}

    grouped: dict[tuple, dict[str, Any]] = {}
    for d in diagnostics:
        if str(_diag_field(d, "severity", "error")) != "error":
            continue
        kind = str(_diag_field(d, "kind", "semantic"))
        if kind_filter is not None and kind != kind_filter:
            continue
        msg = str(_diag_field(d, "message") or "")
        code = str(_diag_field(d, "code") or "")
        pattern = normalize_diagnostic_pattern(msg)
        symbol = extract_target_symbol(msg) or ""
        line = _diag_field(d, "line")
        col = _diag_field(d, "column")
        block_q, pkg_q, _ = map_diagnostic_scopes(source, d, all_spans, unique_non_pkg, unique_pkgs)
        reliable_scope = block_q or pkg_q or ""

        if not reliable_scope and not symbol:
            cluster_scope = f"line:{line}:{col}"
        else:
            cluster_scope = reliable_scope or f"line:{line}"

        key = (kind, code or pattern, symbol, cluster_scope)
        if conservative:
            # Xtext uses one generic Syntax code, and quoted punctuation is not a symbol.
            # Do not collapse distinct sites or messages under this generic code.
            site = (_diag_field(d, "offset"), line, col)
            if kind == "syntax" or not block_q or not symbol:
                key = (kind, code, msg, reliable_scope, site)
            else:
                key = (kind, code, pattern, symbol, block_q)
        line_val = line if isinstance(line, int) else 10**9
        col_val = col if isinstance(col, int) else 10**9
        entry = grouped.get(key)
        if entry is None:
            grouped[key] = {
                "severity": "error",
                "kind": kind,
                "code": code or None,
                "message": msg,
                "pattern": pattern,
                "target_symbol": symbol or None,
                "scope": reliable_scope or None,
                "line": line,
                "column": col,
                "earliest_line": line_val,
                "earliest_col": col_val,
                "count": 1,
                "lines": [line] if isinstance(line, int) else [],
            }
        else:
            entry["count"] += 1
            if isinstance(line, int) and line not in entry["lines"] and len(entry["lines"]) < 8:
                entry["lines"].append(line)
            if (line_val, col_val) < (entry["earliest_line"], entry["earliest_col"]):
                entry["earliest_line"] = line_val
                entry["earliest_col"] = col_val
                entry["line"] = line
                entry["column"] = col
                entry["message"] = msg

    items = list(grouped.values())
    if kind_filter == "syntax":
        # Prioritize earliest syntax blockers and distinct positions; count breaks ties.
        items.sort(key=lambda x: (x["earliest_line"], x["earliest_col"], -x["count"], x["message"]))
    else:
        # Prioritize earliest location while still surfacing high-count root causes cleanly.
        items.sort(key=lambda x: (-x["count"], x["earliest_line"], x["earliest_col"], x["message"]))

    if conservative and kind_filter == "syntax":
        # Spend the diagnostic budget on distinct lines before repeating a location.
        first, extra, seen = [], [], set()
        for item in items:
            (extra if item["line"] in seen else first).append(item)
            seen.add(item["line"])
        items = first + extra
    result: list[dict[str, Any]] = []
    for item in items[:max_clusters]:
        clean_item = dict(item)
        clean_item.pop("earliest_line", None)
        clean_item.pop("earliest_col", None)
        clean_item["lines"] = sorted(clean_item["lines"])
        result.append(clean_item)
    return result


def compare_counts(
    before_total: int, after_total: int, before: dict[str, int], after: dict[str, int]
) -> dict[str, Any]:
    common = sorted(before.keys() & after.keys())
    return {
        "errors_before": before_total,
        "errors_after": after_total,
        "newly_reporting_blocks": [k for k in common if before[k] == 0 < after[k]],
        "cleared_blocks": [k for k in common if before[k] > 0 == after[k]],
        "no_longer_matched": sorted(before.keys() - after.keys()),
        "newly_matched": sorted(after.keys() - before.keys()),
    }


def compile_record(source: str, result: SysMLValidationResult) -> dict[str, Any]:
    return {
        "source_sha256": result.source_sha256,
        "compiler_valid": result.valid,
        "validator_version": result.validator_version,
        "duration_ms": result.duration_ms,
        "diagnostics": [asdict(d) for d in result.diagnostics],
        **scoped_errors(source, result),
    }
