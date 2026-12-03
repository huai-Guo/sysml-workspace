"""A local intervention and a round-to-round comparison of observed Pilot errors."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import asdict
from hashlib import sha256

from sysml_workspace.parser.ast_blocks import scan_sysml_blocks
from sysml_workspace.parser.contracts import SysMLValidationResult

# Quoted names and strings are tokens, comments are trivia. Never patch their contents.
_TOKENS = re.compile(
    r"""//[^\r\n]*|/\*[\s\S]*?(?:\*/|\Z)|"(?:\\.|[^"\\])*("|$)|'(?:\\.|[^'\\])*('|$)|\w+|[^\s]"""
)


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


def scoped_errors(source: str, result: SysMLValidationResult) -> dict:
    """Count lexical scopes conservatively; ambiguous names never identify a block."""
    errors = [d for d in result.diagnostics if d.severity == "error"]
    spans = [s for s in scan_sysml_blocks(source) if s.kind != "Package" and s.is_block]
    names = Counter(s.qualified_name for s in spans)
    counts = {s.qualified_name: 0 for s in spans if names[s.qualified_name] == 1}
    utf16 = source.encode("utf-16-le")
    unscoped = 0
    for d in errors:
        # Xtext offsets count UTF-16 code units. A line-only location is ambiguous.
        if d.offset is None or not 0 <= d.offset * 2 < len(utf16):
            unscoped += 1
            continue
        offset = len(utf16[: d.offset * 2].decode("utf-16-le", errors="surrogatepass"))
        containing = [s for s in spans if s.start_offset <= offset < s.end_offset]
        block = max(containing, key=lambda s: s.depth, default=None)
        if block is None or block.qualified_name not in counts:
            unscoped += 1
        else:
            counts[block.qualified_name] += 1
    hashes = {
        s.qualified_name: sha256(s.slice_text(source).encode()).hexdigest()
        for s in spans
        if s.qualified_name in counts
    }
    return {
        "error_count": len(errors),
        "syntax_errors": sum(d.kind == "syntax" for d in errors),
        "unscoped_errors": unscoped,
        "block_errors": counts,
        "block_sha256": hashes,
    }


def compare_counts(
    before_total: int, after_total: int, before: dict, after: dict
) -> dict:
    common = sorted(before.keys() & after.keys())
    return {
        "errors_before": before_total,
        "errors_after": after_total,
        "newly_reporting_blocks": [k for k in common if before[k] == 0 < after[k]],
        "cleared_blocks": [k for k in common if before[k] > 0 == after[k]],
        "no_longer_matched": sorted(before.keys() - after.keys()),
        "newly_matched": sorted(after.keys() - before.keys()),
    }


def compile_record(source: str, result: SysMLValidationResult) -> dict:
    return {
        "source_sha256": result.source_sha256,
        "compiler_valid": result.valid,
        "validator_version": result.validator_version,
        "duration_ms": result.duration_ms,
        "diagnostics": [asdict(d) for d in result.diagnostics],
        **scoped_errors(source, result),
    }
