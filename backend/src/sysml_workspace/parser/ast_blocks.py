"""
Comment/string-safe lexical brace-block scanner and diagnostic scope locator for SysML v2.

Provides a deterministic fallback when Xtext cannot construct a complete EMF AST due to
severe syntax errors, and fuses with `ValidatorMain`'s `partial_model` offsets whenever
available to locate the minimum enclosing scope for scoped repair.
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from .contracts import SysMLDiagnostic


@dataclass(frozen=True, slots=True)
class SysMLBlockSpan:
    kind: str
    name: str
    qualified_name: str
    parent_qualified_name: str | None
    depth: int
    start_offset: int
    end_offset: int
    start_line: int
    end_line: int
    is_block: bool
    indent: str
    source_origin: str = "lexical_fallback"

    def slice_text(self, source: str) -> str:
        return source[self.start_offset : self.end_offset]


_REJECT_PREFIX_RE = re.compile(
    r"^(?:connection(?!\s+def\b)|connect|flow(?!\s+def\b)|transition|first|then|satisfy|verify|"
    r"import|alias|comment|doc|entry|do|exit|bind|succession|end)\b"
)
_MODIFIER_RE = re.compile(
    r"^(?:(?:public|private|protected|abstract|variation|variant|individual|ref|"
    r"readonly|derived|in|out|inout|constant|ordered|nonunique|standard|library)\s+)+"
)

_ID = r"([A-Za-z_][A-Za-z0-9_]*\b|'(?:\\.|[^'\\])+')"
_OPT_SHORT = r"(?:<[^>]+>\s*)?"
_BASIC_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_RESERVED_KEYWORDS = frozenset({
    "def", "to", "from", "of", "by", "about", "first", "then", "if", "else",
    "connect", "bind", "flow", "allocate", "satisfy", "perform", "exhibit",
    "include", "assert", "not", "true", "false", "null", "all",
})


def _normalize_identifier(raw_name: str) -> str:
    s = raw_name.strip()
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        inner = s[1:-1]
        out: list[str] = []
        i = 0
        escapes = {"'": "'", '"': '"', "\\": "\\", "b": "\b", "f": "\f", "t": "\t", "n": "\n", "r": "\r"}
        while i < len(inner):
            if inner[i] == "\\" and i + 1 < len(inner):
                out.append(escapes.get(inner[i + 1], inner[i + 1]))
                i += 2
            else:
                out.append(inner[i])
                i += 1
        unesc = "".join(out)
        if _BASIC_NAME_RE.match(unesc) and unesc not in _RESERVED_KEYWORDS:
            return unesc
    return s


_HEADER_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(rf"^package\s+{_ID}"), "Package"),
    (re.compile(rf"^part\s+def\s+{_OPT_SHORT}{_ID}"), "PartDefinition"),
    (re.compile(rf"^port\s+def\s+{_OPT_SHORT}{_ID}"), "PortDefinition"),
    (re.compile(rf"^item\s+def\s+{_OPT_SHORT}{_ID}"), "ItemDefinition"),
    (re.compile(rf"^attribute\s+def\s+{_OPT_SHORT}{_ID}"), "AttributeDefinition"),
    (re.compile(rf"^(?:enum|enumeration)\s+def\s+{_OPT_SHORT}{_ID}"), "EnumerationDefinition"),
    (re.compile(rf"^occurrence\s+def\s+{_OPT_SHORT}{_ID}"), "OccurrenceDefinition"),
    (re.compile(rf"^metadata\s+def\s+{_OPT_SHORT}{_ID}"), "MetadataDefinition"),
    (re.compile(rf"^connection\s+def\s+{_OPT_SHORT}{_ID}"), "ConnectionDefinition"),
    (re.compile(rf"^interface\s+def\s+{_OPT_SHORT}{_ID}"), "InterfaceDefinition"),
    (re.compile(rf"^allocation\s+def\s+{_OPT_SHORT}{_ID}"), "AllocationDefinition"),
    (re.compile(rf"^flow\s+def\s+{_OPT_SHORT}{_ID}"), "FlowDefinition"),
    (re.compile(rf"^state\s+def\s+{_OPT_SHORT}{_ID}"), "StateDefinition"),
    (re.compile(rf"^action\s+def\s+{_OPT_SHORT}{_ID}"), "ActionDefinition"),
    (re.compile(rf"^(?:calc|calculation)\s+def\s+{_OPT_SHORT}{_ID}"), "CalculationDefinition"),
    (re.compile(rf"^constraint\s+def\s+{_OPT_SHORT}{_ID}"), "ConstraintDefinition"),
    (re.compile(rf"^requirement\s+def\s+{_OPT_SHORT}{_ID}"), "RequirementDefinition"),
    (re.compile(rf"^concern\s+def\s+{_OPT_SHORT}{_ID}"), "ConcernDefinition"),
    (re.compile(rf"^use\s+case\s+def\s+{_OPT_SHORT}{_ID}"), "UseCaseDefinition"),
    (re.compile(rf"^analysis\s+def\s+{_OPT_SHORT}{_ID}"), "AnalysisCaseDefinition"),
    (re.compile(rf"^verification\s+def\s+{_OPT_SHORT}{_ID}"), "VerificationCaseDefinition"),
    (re.compile(rf"^case\s+def\s+{_OPT_SHORT}{_ID}"), "CaseDefinition"),
    (re.compile(rf"^view\s+def\s+{_OPT_SHORT}{_ID}"), "ViewDefinition"),
    (re.compile(rf"^viewpoint\s+def\s+{_OPT_SHORT}{_ID}"), "ViewpointDefinition"),
    (re.compile(rf"^rendering\s+def\s+{_OPT_SHORT}{_ID}"), "RenderingDefinition"),
    (re.compile(rf"^(?:assoc|association)\s+(?:def\s+)?{_OPT_SHORT}{_ID}"), "AssociationDefinition"),
    (re.compile(rf"^(?:struct|datatype|class|classifier|metaclass|behavior|function|predicate)\s+{_OPT_SHORT}{_ID}"), "KerMLDefinition"),
    (re.compile(rf"^part\s+{_OPT_SHORT}{_ID}"), "PartUsage"),
    (re.compile(rf"^port\s+{_OPT_SHORT}{_ID}"), "PortUsage"),
    (re.compile(rf"^item\s+{_OPT_SHORT}{_ID}"), "ItemUsage"),
    (re.compile(rf"^attribute\s+{_OPT_SHORT}{_ID}"), "AttributeUsage"),
    (re.compile(rf"^enum\s+{_OPT_SHORT}{_ID}"), "EnumerationUsage"),
    (re.compile(rf"^occurrence\s+{_OPT_SHORT}{_ID}"), "OccurrenceUsage"),
    (re.compile(rf"^metadata\s+{_OPT_SHORT}{_ID}"), "MetadataUsage"),
    (re.compile(rf"^interface\s+{_OPT_SHORT}{_ID}"), "InterfaceUsage"),
    (re.compile(rf"^allocation\s+{_OPT_SHORT}{_ID}"), "AllocationUsage"),
    (re.compile(rf"^(?:exhibit\s+)?state\s+{_OPT_SHORT}{_ID}"), "StateUsage"),
    (re.compile(rf"^(?:perform\s+)?action\s+{_OPT_SHORT}{_ID}"), "ActionUsage"),
    (re.compile(rf"^(?:calc|calculation)\s+{_OPT_SHORT}{_ID}"), "CalculationUsage"),
    (re.compile(rf"^(?:(?:assert|require|assume)\s+)?constraint\s+{_OPT_SHORT}{_ID}"), "ConstraintUsage"),
    (re.compile(rf"^requirement\s+{_OPT_SHORT}{_ID}"), "RequirementUsage"),
    (re.compile(rf"^concern\s+{_OPT_SHORT}{_ID}"), "ConcernUsage"),
    (re.compile(rf"^use\s+case\s+{_OPT_SHORT}{_ID}"), "UseCaseUsage"),
    (re.compile(rf"^analysis\s+{_OPT_SHORT}{_ID}"), "AnalysisCaseUsage"),
    (re.compile(rf"^verification\s+{_OPT_SHORT}{_ID}"), "VerificationCaseUsage"),
    (re.compile(rf"^case\s+{_OPT_SHORT}{_ID}"), "CaseUsage"),
    (re.compile(rf"^view\s+{_OPT_SHORT}{_ID}"), "ViewUsage"),
    (re.compile(rf"^viewpoint\s+{_OPT_SHORT}{_ID}"), "ViewpointUsage"),
    (re.compile(rf"^rendering\s+{_OPT_SHORT}{_ID}"), "RenderingUsage"),
)


_COMMENT_TERMINATED_STMT_RE = re.compile(
    r"^(?:(?:public|private|protected)\s+)?(?:doc|comment|rep)\b"
)


def _mask_comments_and_strings(
    source: str,
    *,
    mask_single_quotes: bool = True,
    block_comment_ends: dict[int, int] | None = None,
) -> str:
    chars = list(source)
    i = 0
    n = len(chars)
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
            comment_start = i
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
                if block_comment_ends is not None:
                    block_comment_ends[i + 1] = comment_start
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


def _line_starts(source: str) -> list[int]:
    starts = [0]
    for idx, ch in enumerate(source):
        if ch == "\n":
            starts.append(idx + 1)
    return starts


def _offset_to_line(offset: int, starts: list[int]) -> int:
    lo, hi = 0, len(starts) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if starts[mid] <= offset:
            lo = mid + 1
        else:
            hi = mid - 1
    return max(1, hi + 1)


_INDIVIDUAL_DEF_RE = re.compile(rf"^(?:(?:public|private|protected|abstract)\s+)*individual\s+def\s+{_OPT_SHORT}{_ID}")


def _classify_header(header_text: str) -> tuple[str, str] | None:
    clean = re.sub(r"\s+", " ", header_text).strip()
    if not clean or _REJECT_PREFIX_RE.match(clean):
        return None
    m_ind = _INDIVIDUAL_DEF_RE.match(clean)
    if m_ind:
        return "OccurrenceDefinition", _normalize_identifier(m_ind.group(1))
    stripped = _MODIFIER_RE.sub("", clean)
    for pattern, kind in _HEADER_PATTERNS:
        m = pattern.match(stripped)
        if m:
            return kind, _normalize_identifier(m.group(1))
    return None


def scan_sysml_blocks(source: str) -> list[SysMLBlockSpan]:
    """Scan SysML v2 source into brace-balanced container/declaration spans (1-based lines)."""
    block_comment_ends: dict[int, int] = {}
    struct_masked = _mask_comments_and_strings(
        source, mask_single_quotes=True, block_comment_ends=block_comment_ends
    )
    header_masked = _mask_comments_and_strings(source, mask_single_quotes=False)
    starts = _line_starts(source)
    results: list[dict[str, Any]] = []
    stack: list[dict[str, Any] | None] = []

    def _indent_at(offset: int) -> str:
        line_start = offset
        while line_start > 0 and source[line_start - 1] != "\n":
            line_start -= 1
        k = line_start
        while k < len(source) and source[k] in {" ", "\t"}:
            k += 1
        return source[line_start:k]

    def _active_parent() -> dict[str, Any] | None:
        for item in reversed(stack):
            if item is not None:
                return item
        return None

    stmt_start = 0
    for i, ch in enumerate(struct_masked):
        if i in block_comment_ends:
            prefix = header_masked[stmt_start : block_comment_ends[i]].lstrip()
            if _COMMENT_TERMINATED_STMT_RE.match(prefix):
                stmt_start = i + 1
            continue
        if ch == "{":
            header_slice = header_masked[stmt_start:i]
            m_ws = re.search(r"\S", header_slice)
            header_start = stmt_start + m_ws.start() if m_ws else stmt_start
            parsed = _classify_header(header_slice)
            if parsed is not None:
                kind, name = parsed
                parent = _active_parent()
                qname = f"{parent['qualified_name']}::{name}" if parent else name
                entry = {
                    "kind": kind,
                    "name": name,
                    "qualified_name": qname,
                    "parent_qualified_name": parent["qualified_name"] if parent else None,
                    "depth": (parent["depth"] + 1) if parent else 0,
                    "start_offset": header_start,
                    "end_offset": len(source),
                    "is_block": True,
                    "indent": _indent_at(header_start),
                }
                results.append(entry)
                stack.append(entry)
            else:
                stack.append(None)
            stmt_start = i + 1
        elif ch == "}":
            popped = stack.pop() if stack else None
            if popped is not None:
                popped["end_offset"] = i + 1
            stmt_start = i + 1
        elif ch == ";":
            header_slice = header_masked[stmt_start:i]
            m_ws = re.search(r"\S", header_slice)
            header_start = stmt_start + m_ws.start() if m_ws else stmt_start
            parsed = _classify_header(header_slice)
            if parsed is not None:
                kind, name = parsed
                parent = _active_parent()
                qname = f"{parent['qualified_name']}::{name}" if parent else name
                results.append(
                    {
                        "kind": kind,
                        "name": name,
                        "qualified_name": qname,
                        "parent_qualified_name": parent["qualified_name"] if parent else None,
                        "depth": (parent["depth"] + 1) if parent else 0,
                        "start_offset": header_start,
                        "end_offset": i + 1,
                        "is_block": False,
                        "indent": _indent_at(header_start),
                    }
                )
            stmt_start = i + 1

    spans: list[SysMLBlockSpan] = []
    for r in results:
        spans.append(
            SysMLBlockSpan(
                kind=r["kind"],
                name=r["name"],
                qualified_name=r["qualified_name"],
                parent_qualified_name=r["parent_qualified_name"],
                depth=r["depth"],
                start_offset=r["start_offset"],
                end_offset=r["end_offset"],
                start_line=_offset_to_line(r["start_offset"], starts),
                end_line=_offset_to_line(max(r["start_offset"], r["end_offset"] - 1), starts),
                is_block=r["is_block"],
                indent=r["indent"],
                source_origin="lexical_fallback",
            )
        )
    return spans


def _spans_from_partial_model(source: str, partial_model: dict[str, Any] | None) -> list[SysMLBlockSpan]:
    if not partial_model or not isinstance(partial_model.get("entities"), list):
        return []
    starts = _line_starts(source)
    entities = partial_model["entities"]
    by_id = {e.get("id"): e for e in entities if isinstance(e, dict) and e.get("id")}

    def _depth(ent: dict[str, Any]) -> int:
        d = 0
        cur = ent.get("owner_id")
        seen: set[str] = set()
        while cur and cur in by_id and cur not in seen:
            seen.add(cur)
            d += 1
            cur = by_id[cur].get("owner_id")
        return d

    spans: list[SysMLBlockSpan] = []
    for ent in entities:
        if not isinstance(ent, dict):
            continue
        loc = ent.get("location")
        name = ent.get("name")
        if not isinstance(loc, dict) or not name:
            continue
        offset = loc.get("offset")
        length = loc.get("length")
        if not isinstance(offset, int) or not isinstance(length, int) or length <= 0:
            continue
        end_offset = min(len(source), offset + length)
        if offset < 0 or offset >= len(source):
            continue
        owner = by_id.get(ent.get("owner_id"))
        line_start = offset
        while line_start > 0 and source[line_start - 1] != "\n":
            line_start -= 1
        k = line_start
        while k < len(source) and source[k] in {" ", "\t"}:
            k += 1
        spans.append(
            SysMLBlockSpan(
                kind=str(ent.get("kind") or "Element"),
                name=str(name),
                qualified_name=str(ent.get("qualified_name") or name),
                parent_qualified_name=str(owner.get("qualified_name")) if owner and owner.get("qualified_name") else None,
                depth=_depth(ent),
                start_offset=offset,
                end_offset=end_offset,
                start_line=_offset_to_line(offset, starts),
                end_line=_offset_to_line(max(offset, end_offset - 1), starts),
                is_block="{" in source[offset:end_offset],
                indent=source[line_start:k],
                source_origin="partial_ast",
            )
        )
    return spans


def locate_enclosing_block(
    source: str,
    *,
    line: int | None = None,
    offset: int | None = None,
    partial_model: dict[str, Any] | None = None,
    prefer_container: bool = True,
    _candidates_ast: list[SysMLBlockSpan] | None = None,
    _candidates_lex: list[SysMLBlockSpan] | None = None,
) -> SysMLBlockSpan | None:
    """
    Find the narrowest enclosing SysML block for a diagnostic location.
    Uses `partial_model` (real Xtext AST offsets) first, falling back to lexical brace scanning.
    """
    candidates_ast = (
        _candidates_ast
        if _candidates_ast is not None
        else _spans_from_partial_model(source, partial_model)
    )
    candidates_lex = (
        _candidates_lex
        if _candidates_lex is not None
        else scan_sysml_blocks(source)
    )

    def _pick(spans: list[SysMLBlockSpan]) -> SysMLBlockSpan | None:
        matched: list[SysMLBlockSpan] = []
        for s in spans:
            if offset is not None:
                if s.start_offset <= offset <= s.end_offset:
                    matched.append(s)
            elif line is not None:
                if s.start_line <= line <= s.end_line:
                    matched.append(s)
        if not matched:
            return None
        if prefer_container:
            blocks = [m for m in matched if m.is_block]
            if blocks:
                matched = blocks
        # Narrowest span (deepest nesting, smallest character length)
        matched.sort(key=lambda m: (-m.depth, m.end_offset - m.start_offset))
        return matched[0]

    return _pick(candidates_ast) or _pick(candidates_lex)


def locate_diagnostic_scopes(
    source: str,
    diagnostics: Iterable[SysMLDiagnostic],
    *,
    partial_model: dict[str, Any] | None = None,
) -> list[tuple[SysMLDiagnostic, SysMLBlockSpan | None]]:
    """Map every error/warning diagnostic to its minimum enclosing SysML block span."""
    diag_list = list(diagnostics)
    if not diag_list:
        return []
    candidates_ast = _spans_from_partial_model(source, partial_model)
    candidates_lex = scan_sysml_blocks(source)
    return [
        (
            diag,
            locate_enclosing_block(
                source,
                line=diag.line,
                offset=diag.offset,
                partial_model=partial_model,
                _candidates_ast=candidates_ast,
                _candidates_lex=candidates_lex,
            ),
        )
        for diag in diag_list
    ]
