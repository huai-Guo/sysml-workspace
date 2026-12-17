"""
M4: Authorization interval planner, Agentless-style block patch parser, deterministic
reverse-offset splicer, restricted full-file fallback, and UTF-8 protected-region verifier.

Design guarantees (`THESIS_AGENT_V2_DESIGN.md` Section 3 / M4):
  1. UTF-16 Pilot offsets -> Python str half-open `[start, end)` intervals (CRLF & non-BMP safe).
  2. Parent-child overlap resolution:
       - Writable child inside locked parent -> child span writable; parent shell & siblings locked in complement.
       - Writable parent containing locked healthy descendant(s) -> locked descendant spans subtracted from
         writable region; flagged `plan_status="scoped_compatible_only"` (`block_patch_compatible=False`),
         allowing only compatible whole-file candidates that prove identical protected UTF-8 bytes.
       - Nested allowed child inside allowed parent -> merged into outermost allowed span.
  3. Explicit `<<<BLOCK qname>>> ... <<<END>>>` (and optional authorized `<<<IMPORTS PkgName>>> ... <<<END>>>`)
     splicing in reverse character offset order with post-splice UTF-8 byte verification.
  4. Restricted fallback: unmarked complete SysML in `block_patch` mode extracts ONLY authorized targets
     when target spans are uniquely identifiable (`full_file_auto_spliced`); malformed/truncated markers reject.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from hashlib import sha256
from typing import Any

from sysml_workspace.parser.ast_blocks import SysMLBlockSpan, scan_sysml_blocks
from sysml_workspace.parser.contracts import SysMLValidationResult

from research.eval.prompts import extract_sysml_source
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.diagnostics import (
    map_diagnostic_scopes,
    scoped_errors,
    utf16_to_char_offset,
)

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.IGNORECASE | re.DOTALL)
_MARKER_DETECT_RE = re.compile(r"<<<\s*(?:BLOCK|IMPORTS|END)\b", re.IGNORECASE)
_MARKER_LINE_RE = re.compile(r"^\s*<<<\s*(BLOCK|IMPORTS|END)(?:\s+([^\r\n>]+?))?\s*>>>\s*$")
_IMPORT_STMT_RE = re.compile(
    r"^(?:(?:private|public)\s+)?import\s+[A-Za-z_][A-Za-z0-9_]*(?:::[A-Za-z0-9_*]+)*\s*;$"
)
_ANY_IMPORT_STMT_RE = re.compile(r"^(?:(?:private|public|protected)\s+)?import\b")
_DECL_STMT_RE = re.compile(
    r"^(?:(?:#[A-Za-z_][A-Za-z0-9_:]*\s+)*)"
    r"(?:(?:public|private|protected|abstract|variation|variant|individual|ref|"
    r"in|out|inout|readonly|derived|constant|assert|not|perform|exhibit|include|"
    r"satisfy|verify|allocate|end|subject|actor|objective|stakeholder|frame|"
    r"assume|require|event|snapshot|timeslice)\s+)*"
    r"(?P<kind>use\s+case|part|item|port|attribute|action|state|calc|constraint|"
    r"requirement|concern|case|analysis|verification|connection|interface|"
    r"allocation|flow|enum|occurrence|view|viewpoint|rendering|metadata|alias)\b"
    r"(?P<is_def>\s+def\b)?"
    r"(?:\s*<[^>]+>)?"
    r"(?:\s*(?::>>|redefines|:>|subsets))?"
    r"\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*\b|'(?:\\.|[^'\\])+')"
)
_BARE_ROLE_DECL_RE = re.compile(
    r"^(?:(?:#[A-Za-z_][A-Za-z0-9_:]*\s+)*)"
    r"(?:(?:public|private|protected|abstract|variation|variant|individual|"
    r"readonly|derived|constant|in|out|inout|ref|end)\s+)*"
    r"(?P<kind>snapshot|timeslice|event|subject|actor|objective|stakeholder|end|ref|in|out|inout)\b"
    r"(?:\s*\[[^\]]*\])?"
    r"(?:\s*<[^>]+>)?"
    r"(?:\s*(?::>>|redefines|:>|subsets))?"
    r"\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*\b|'(?:\\.|[^'\\])+')"
)
_REDEF_HEADER_RE = re.compile(r"(?::>>|\bredefines\b)")
_NON_NAME_KEYWORDS = frozenset({
    "def", "to", "from", "of", "by", "about", "first", "then", "if", "else",
    "connect", "bind", "flow", "allocate", "satisfy", "perform", "exhibit",
    "include", "assert", "not", "true", "false", "null", "all",
    "timeslice", "snapshot", "ref", "event", "individual", "variation", "variant",
    "in", "out", "inout", "end", "subject", "actor", "objective", "stakeholder",
    "part", "item", "port", "attribute", "action", "state", "calc", "constraint",
    "requirement", "concern", "case", "analysis", "verification", "connection",
    "interface", "allocation", "enum", "occurrence", "view", "viewpoint",
    "rendering", "metadata", "alias", "package", "import", "redefines",
    "subsets", "specializes", "default",
})
_BASIC_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def normalize_sysml_identifier(raw_name: str) -> str:
    """Canonicalize SysML v2 basic and single-quoted unrestricted names so `'p'` == `p`."""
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
        if _BASIC_NAME_RE.match(unesc) and unesc not in _NON_NAME_KEYWORDS:
            return unesc
    return s


_DOC_COMMENT_STMT_RE = re.compile(r"^(?:(?:public|private|protected)\s+)?(?:doc|comment|rep)\b")


def extract_depth0_statements(text: str) -> list[dict[str, Any]]:
    """Split a SysML code fragment at brace depth 0 into top-level statement records.

    Recognizes single-quoted unrestricted names (with backslash escapes) before comments,
    braces, and semicolons, terminates semicolon-less `doc`/`comment`/`rep /* ... */`
    annotations at `*/`, and canonicalizes simple quoted names (`'p'` -> `p`).
    """
    if not text or not text.strip():
        return []
    struct_masked = _strip_comments_and_strings(text, mask_single_quotes=True)
    decl_masked = _strip_comments_and_strings(text, mask_single_quotes=False)
    stmts: list[dict[str, Any]] = []
    n = len(struct_masked)
    i = 0
    while i < n:
        while i < n and struct_masked[i].isspace():
            i += 1
        if i >= n:
            break
        start = i
        depth = 0
        end = n
        is_doc_stmt = bool(_DOC_COMMENT_STMT_RE.match(decl_masked[start:]))
        while i < n:
            ch = struct_masked[i]
            if is_doc_stmt and depth == 0 and text[i : i + 2] == "/*" and struct_masked[i : i + 2] == "  ":
                close_pos = text.find("*/", i + 2)
                if close_pos != -1:
                    end = close_pos + 2
                    i = close_pos + 2
                    break
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth <= 0:
                    end = i + 1
                    i += 1
                    break
            elif ch == ";" and depth == 0:
                end = i + 1
                i += 1
                break
            i += 1
        raw_stmt = text[start:end].strip()
        decl_stmt = decl_masked[start:end].strip()
        if not decl_stmt:
            continue
        is_imp = bool(_ANY_IMPORT_STMT_RE.match(decl_stmt))
        is_def = False
        is_redefinition = False
        kind = ""
        name: str | None = None
        if not is_imp:
            m = _DECL_STMT_RE.match(decl_stmt) or _BARE_ROLE_DECL_RE.match(decl_stmt)
            if m:
                cand_name = m.group("name")
                if cand_name.startswith("'") or cand_name not in _NON_NAME_KEYWORDS:
                    kind = " ".join(m.group("kind").split())
                    is_def = bool(m.groupdict().get("is_def"))
                    name = normalize_sysml_identifier(cand_name)
                    header_part = re.split(r"[{;=]", decl_stmt, maxsplit=1)[0]
                    is_redefinition = bool(_REDEF_HEADER_RE.search(header_part))
        stmts.append({
            "is_import": is_imp,
            "is_def": is_def,
            "is_redefinition": is_redefinition,
            "kind": kind,
            "name": name,
            "text": raw_stmt,
        })
    return stmts


def _strip_comments_and_strings(source: str, *, mask_single_quotes: bool = True) -> str:
    """Single-pass lexer recognizing single-quoted unrestricted names before comments/strings."""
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


def _merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not intervals:
        return []
    ordered = sorted(intervals)
    merged: list[tuple[int, int]] = [ordered[0]]
    for start, end in ordered[1:]:
        prev_s, prev_e = merged[-1]
        if start <= prev_e:
            merged[-1] = (prev_s, max(prev_e, end))
        else:
            merged.append((start, end))
    return merged


def _subtract_intervals(
    base: list[tuple[int, int]],
    holes: list[tuple[int, int]],
) -> list[tuple[int, int]]:
    if not holes:
        return _merge_intervals(base)
    merged_holes = _merge_intervals(holes)
    out: list[tuple[int, int]] = []
    for b_start, b_end in _merge_intervals(base):
        cur = b_start
        for h_start, h_end in merged_holes:
            if h_end <= cur:
                continue
            if h_start >= b_end:
                break
            if h_start > cur:
                out.append((cur, h_start))
            cur = max(cur, h_end)
        if cur < b_end:
            out.append((cur, b_end))
    return out


def _complement_intervals(total_len: int, writable: list[tuple[int, int]]) -> list[tuple[int, int]]:
    return _subtract_intervals([(0, total_len)], writable)


def find_package_import_slots(source: str) -> dict[str, int]:
    """Return `{unique_package_qname: char_offset_after_open_brace}` safely skipping comments/strings."""
    all_spans = scan_sysml_blocks(source)
    pkg_spans = [s for s in all_spans if s.kind == "Package" and s.is_block]
    pkg_counts = Counter(s.qualified_name for s in pkg_spans)
    masked = _strip_comments_and_strings(source)
    slots: dict[str, int] = {}
    for sp in pkg_spans:
        if pkg_counts[sp.qualified_name] != 1:
            continue
        brace_idx = masked.find("{", sp.start_offset, sp.end_offset)
        if brace_idx != -1:
            slots[sp.qualified_name] = brace_idx + 1
    return slots


def scan_package_import_statements(source: str) -> list[dict[str, Any]]:
    """
    Locate exact package-level `import ...;` statements inside uniquely-named `Package` spans
    (outside any non-Package block, comment/string-safe).
    """
    all_spans = scan_sysml_blocks(source)
    pkg_spans = [s for s in all_spans if s.kind == "Package" and s.is_block]
    pkg_counts = Counter(s.qualified_name for s in pkg_spans)
    unique_pkgs = [s for s in pkg_spans if pkg_counts[s.qualified_name] == 1]
    non_pkg_blocks = [s for s in all_spans if s.kind != "Package" and s.is_block]

    masked = _strip_comments_and_strings(source)
    # Precompute 1-based line starts
    line_starts = [0]
    for idx, ch in enumerate(source):
        if ch == "\n":
            line_starts.append(idx + 1)

    def _line_of(off: int) -> int:
        lo, hi = 0, len(line_starts) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            if line_starts[mid] <= off:
                lo = mid + 1
            else:
                hi = mid - 1
        return max(1, hi + 1)

    raw_imports: list[dict[str, Any]] = []
    imp_pat = re.compile(r"(?:(?:private|public)\s+)?import\s+[^;{}\r\n]+;")
    for m in imp_pat.finditer(masked):
        s_off, e_off = m.start(), m.end()
        # Exclude imports inside any non-Package block
        if any(b.start_offset <= s_off and e_off <= b.end_offset for b in non_pkg_blocks):
            continue
        enclosing_pkgs = [p for p in unique_pkgs if p.start_offset <= s_off and e_off <= p.end_offset]
        if not enclosing_pkgs:
            continue
        deepest_pkg = max(enclosing_pkgs, key=lambda p: p.depth)
        ln = _line_of(s_off)
        raw_imports.append(
            {
                "qualified_name": f"{deepest_pkg.qualified_name}::__import_L{ln}",
                "package_qname": deepest_pkg.qualified_name,
                "kind": "ImportStatement",
                "name": f"__import_L{ln}",
                "start_offset": s_off,
                "end_offset": e_off,
                "start_line": ln,
                "end_line": _line_of(max(s_off, e_off - 1)),
                "text": source[s_off:e_off],
            }
        )

    # Keep only uniquely keyed import statements (skip multiple imports on the same line conservatively)
    q_counts = Counter(item["qualified_name"] for item in raw_imports)
    return [item for item in raw_imports if q_counts[item["qualified_name"]] == 1]


_PKG_STMT_KINDS: frozenset[str] = frozenset({"PackageStatement", "PackageBracedStatement"})


def _build_line_starts(source: str) -> list[int]:
    starts = [0]
    for idx, ch in enumerate(source):
        if ch == "\n":
            starts.append(idx + 1)
    return starts


def _offset_to_line_1based(off: int, line_starts: list[int]) -> int:
    lo, hi = 0, len(line_starts) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if line_starts[mid] <= off:
            lo = mid + 1
        else:
            hi = mid - 1
    return max(1, hi + 1)


def scan_package_top_level_statements(source: str) -> list[dict[str, Any]]:
    """
    Locate cleanly delimited top-level semicolon statements (`PackageStatement`) and
    braced declarations (`PackageBracedStatement`) directly inside uniquely-named
    `Package` bodies (outside any nested Package, existing non-Package SysMLBlockSpan,
    duplicate block, or `import ...;` statement; comment/string-safe).
    """
    all_spans = scan_sysml_blocks(source)
    pkg_spans = [s for s in all_spans if s.kind == "Package" and s.is_block]
    pkg_counts = Counter(s.qualified_name for s in pkg_spans)
    unique_pkgs = [s for s in pkg_spans if pkg_counts[s.qualified_name] == 1]
    non_pkg_blocks = [s for s in all_spans if s.kind != "Package" and s.is_block]
    pkg_imports = scan_package_import_statements(source)
    import_ranges = [(int(imp["start_offset"]), int(imp["end_offset"])) for imp in pkg_imports]

    masked = _strip_comments_and_strings(source)
    line_starts = _build_line_starts(source)
    stmts: list[dict[str, Any]] = []

    for pkg in unique_pkgs:
        open_brace = masked.find("{", pkg.start_offset, pkg.end_offset)
        if open_brace == -1 or pkg.end_offset <= open_brace + 1:
            continue
        body_start = open_brace + 1
        body_end = pkg.end_offset - 1

        # Skip spans that are direct/nested child packages OR any braced non-package block inside this package
        skip_spans: list[tuple[int, int]] = []
        for sp in all_spans:
            if sp is pkg or not sp.is_block:
                continue
            if body_start <= sp.start_offset and sp.end_offset <= body_end:
                skip_spans.append((sp.start_offset, sp.end_offset))
        skip_spans = _merge_intervals(skip_spans)

        # Verify package body is brace-balanced before emitting any statement spans
        pos = body_start
        skip_idx = 0
        pkg_items: list[dict[str, Any]] = []
        pkg_ok = True
        while pos < body_end:
            while skip_idx < len(skip_spans) and skip_spans[skip_idx][1] <= pos:
                skip_idx += 1
            if skip_idx < len(skip_spans) and skip_spans[skip_idx][0] <= pos < skip_spans[skip_idx][1]:
                pos = skip_spans[skip_idx][1]
                continue
            ch = masked[pos]
            if ch.isspace() or ch == ";":
                pos += 1
                continue
            if ch == "}":
                pkg_ok = False
                break

            s_off = pos
            local_depth = 0
            found_end: int | None = None
            kind = "PackageStatement"
            i = s_off
            while i < body_end:
                c = masked[i]
                if c == "{":
                    local_depth += 1
                    kind = "PackageBracedStatement"
                elif c == "}":
                    if local_depth == 0:
                        pkg_ok = False
                        break
                    local_depth -= 1
                    if local_depth == 0:
                        found_end = i + 1
                        break
                elif c == ";" and local_depth == 0:
                    found_end = i + 1
                    break
                i += 1
            if not pkg_ok or found_end is None:
                pkg_ok = False
                break

            e_off = found_end
            pos = e_off

            # Exclude spans overlapping any non-package block (including duplicate blocks) or import statement
            overlaps_block = any(
                not (e_off <= b.start_offset or s_off >= b.end_offset) for b in non_pkg_blocks
            )
            overlaps_import = any(
                not (e_off <= a or s_off >= b) for a, b in import_ranges
            )
            if overlaps_block or overlaps_import:
                continue

            s_line = _offset_to_line_1based(s_off, line_starts)
            e_line = _offset_to_line_1based(max(s_off, e_off - 1), line_starts)
            name = f"__pkg_stmt_L{s_line}_O{s_off}"
            pkg_items.append(
                {
                    "qualified_name": f"{pkg.qualified_name}::{name}",
                    "package_qname": pkg.qualified_name,
                    "kind": kind,
                    "name": name,
                    "start_offset": s_off,
                    "end_offset": e_off,
                    "start_line": s_line,
                    "end_line": e_line,
                    "text": source[s_off:e_off],
                }
            )
        if pkg_ok:
            stmts.extend(pkg_items)

    return stmts


def _merge_adjacent_pkg_statements(
    source: str,
    errored_stmts: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Merge consecutive errored package statements separated only by whitespace."""
    if len(errored_stmts) <= 1:
        return dict(errored_stmts)
    by_pkg: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for sp in errored_stmts.values():
        by_pkg[sp["package_qname"]].append(sp)
    merged: dict[str, dict[str, Any]] = {}
    for pkg, items in sorted(by_pkg.items()):
        items.sort(key=lambda x: (int(x["start_offset"]), int(x["end_offset"])))
        cur = dict(items[0])
        for nxt in items[1:]:
            gap = source[int(cur["end_offset"]) : int(nxt["start_offset"])]
            if gap.strip() == "":
                cur["end_offset"] = int(nxt["end_offset"])
                cur["end_line"] = int(nxt["end_line"])
                if nxt["kind"] == "PackageBracedStatement":
                    cur["kind"] = "PackageBracedStatement"
                cur["text"] = source[int(cur["start_offset"]) : int(cur["end_offset"])]
            else:
                merged[cur["qualified_name"]] = cur
                cur = dict(nxt)
        merged[cur["qualified_name"]] = cur
    return merged


def _is_valid_package_statement_replacement(
    replacement: str,
    locked_block_qnames: set[str] | None = None,
    original_text: str | None = None,
) -> tuple[bool, str | None]:
    """Validate that a package-level statement/declaration replacement is balanced, well-scoped,
    and neither smuggles unauthorized imports/siblings nor silently deletes original statements."""
    text = replacement.strip()
    if not text:
        return False, "empty_statement_replacement"
    masked = _strip_comments_and_strings(text)
    depth = 0
    for ch in masked:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return False, "unbalanced_braces"
    if depth != 0:
        return False, "unbalanced_braces"
    stripped_code = masked.strip()
    if not stripped_code or stripped_code[-1] not in {";", "}"}:
        return False, "unterminated_package_statement"
    spans = scan_sysml_blocks(text)
    if any(s.kind == "Package" for s in spans):
        return False, "unauthorized_package_declaration"
    if locked_block_qnames:
        locked_leaf = {q.split("::")[-1] for q in locked_block_qnames}
        for s in spans:
            if s.depth == 0 and s.name in locked_leaf:
                return False, "unauthorized_sibling_declaration"

    repl_stmts = extract_depth0_statements(text)
    if any(st["is_import"] for st in repl_stmts):
        return False, "unauthorized_import_patch"

    if original_text is not None:
        orig_stmts = extract_depth0_statements(original_text)
        orig_ids = Counter((st["is_def"], st["name"]) for st in orig_stmts if st["name"])
        repl_ids = Counter((st["is_def"], st["name"]) for st in repl_stmts if st["name"])
        # Reject adding extra top-level statements (named, quoted, or anonymous)
        if len(repl_stmts) > len(orig_stmts):
            return False, "unauthorized_sibling_declaration"
        # Reject any unauthorized new top-level sibling declaration, def/usage flip, or silent rename
        if repl_ids - orig_ids:
            return False, "unauthorized_sibling_declaration"
        # Reject dropping any original named declaration from the editable package span
        if orig_ids - repl_ids:
            return False, "unauthorized_statement_deletion"
        # Reject dropping statements inside a merged multi-statement span
        if len(orig_stmts) > 1 and len(repl_stmts) < len(orig_stmts):
            return False, "unauthorized_statement_deletion"

    return True, None


def _is_valid_import_replacement(replacement: str) -> tuple[bool, str | None]:
    """Validate that an import-statement replacement contains only valid import lines (or empty removal)."""
    cleaned = _strip_comments_and_strings(replacement)
    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
    for ln in lines:
        if not _IMPORT_STMT_RE.match(ln):
            return False, "unauthorized_import_patch"
    return True, None


def _is_balanced_single_block(replacement: str, expected_name: str, expected_kind: str) -> tuple[bool, str | None]:
    """
    Verify replacement text contains a single brace-balanced declaration matching the authorized
    block name and introduces no unauthorized sibling top-level declarations.
    """
    text = replacement.strip()
    if not text:
        return False, "empty_block_replacement"
    masked = _strip_comments_and_strings(text)
    depth = 0
    for ch in masked:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return False, "unbalanced_braces"
    if depth != 0:
        return False, "unbalanced_braces"

    spans = scan_sysml_blocks(text)
    top_spans = [s for s in spans if s.depth == 0]
    if len(top_spans) != 1:
        return False, "unauthorized_sibling_declaration"
    only = top_spans[0]
    if normalize_sysml_identifier(only.name) != normalize_sysml_identifier(expected_name):
        return False, "mismatched_block_name"
    # Ensure no non-whitespace/non-comment trailing or leading sibling statements outside the single block
    outside_before = masked[: only.start_offset].strip()
    outside_after = masked[only.end_offset :].strip()
    if outside_before or outside_after:
        return False, "unauthorized_sibling_declaration"
    _ = expected_kind
    return True, None


def build_authorization_plan(
    *,
    source: str,
    val_result: SysMLValidationResult,
    config: ThesisAgentConfig,
) -> dict[str, Any]:
    """
    Compute M4 authorization plan for a syntax-free Path C state.

    Explicitly tracks parent-child overlap, duplicate block identities, unscoped errors,
    disjoint writable intervals, exact UTF-8 complement protected intervals, and
    authorized package import insertion slots.
    """
    all_spans = scan_sysml_blocks(source)
    non_pkg_spans = [s for s in all_spans if s.kind != "Package" and s.is_block]
    name_counts = Counter(s.qualified_name for s in non_pkg_spans)
    duplicate_blocks = sorted(q for q, c in name_counts.items() if c > 1)
    unique_spans = [s for s in non_pkg_spans if name_counts[s.qualified_name] == 1]
    span_by_qname: dict[str, SysMLBlockSpan] = {s.qualified_name: s for s in unique_spans}
    pkg_slots_all = find_package_import_slots(source)

    snap = scoped_errors(source, val_result)
    block_errors: dict[str, int] = snap["block_errors"]
    block_hashes: dict[str, str] = snap["block_sha256"]
    errored_blocks = sorted(q for q, cnt in block_errors.items() if cnt > 0)
    dup_block_errors = int(snap["duplicate_block_errors"])

    # Locate exact package-level `import ...;` and top-level statement/declaration spans
    # that own diagnostics outside unique non-Package blocks (layered multi-granularity scope).
    pkg_imports = scan_package_import_statements(source)
    pkg_stmts = scan_package_top_level_statements(source)
    unique_non_pkg_set = set(span_by_qname)
    unique_pkg_set = set(pkg_slots_all)
    errored_import_spans: dict[str, dict[str, Any]] = {}
    errored_pkg_stmt_spans_raw: dict[str, dict[str, Any]] = {}
    truly_unscoped_errors = 0
    unscoped_breakdown: Counter[str] = Counter()
    for d in val_result.diagnostics:
        if d.severity != "error":
            continue
        bq, pq, in_dup = map_diagnostic_scopes(source, d, all_spans, unique_non_pkg_set, unique_pkg_set)
        if bq is not None:
            continue
        if in_dup:
            truly_unscoped_errors += 1
            unscoped_breakdown["in_duplicate_block"] += 1
            continue
        char_off = utf16_to_char_offset(source, d.offset if isinstance(d.offset, int) else None)
        if char_off is None:
            truly_unscoped_errors += 1
            unscoped_breakdown["missing_or_invalid_offset"] += 1
            continue
        matched_imp = None
        for imp in pkg_imports:
            if imp["start_offset"] <= char_off < imp["end_offset"]:
                matched_imp = imp
                break
        if matched_imp is not None:
            errored_import_spans[matched_imp["qualified_name"]] = matched_imp
            continue
        matched_stmt = None
        for st in pkg_stmts:
            if st["start_offset"] <= char_off < st["end_offset"]:
                matched_stmt = st
                break
        if matched_stmt is not None:
            errored_pkg_stmt_spans_raw[matched_stmt["qualified_name"]] = matched_stmt
            continue
        truly_unscoped_errors += 1
        unscoped_breakdown["unlocatable_package_statement" if pq is not None else "ambiguous_package_owner"] += 1
    errored_pkg_stmt_spans = _merge_adjacent_pkg_statements(source, errored_pkg_stmt_spans_raw)
    unscoped_errors = truly_unscoped_errors

    def _fallback(status: str, reason: str) -> dict[str, Any]:
        return {
            "plan_status": status,
            "fallback_reason": reason,
            "scope_enforced": False,
            "block_patch_compatible": False,
            "errored_blocks": errored_blocks,
            "errored_import_statements": sorted(errored_import_spans),
            "errored_package_statements": sorted(errored_pkg_stmt_spans),
            "expanded_blocks": [],
            "expansion_reasons": {},
            "allowed_blocks": errored_blocks,
            "locked_blocks": [],
            "locked_hashes": {},
            "locked_descendants": {},
            "writable_intervals": [],
            "protected_intervals": [(0, len(source))] if source else [],
            "protected_utf8_hashes": [sha256(source.encode("utf-8")).hexdigest()] if source else [],
            "target_spans": {},
            "authorized_import_slots": pkg_slots_all,
            "duplicate_blocks": duplicate_blocks,
            "unscoped_errors": unscoped_errors,
            "unscoped_breakdown": dict(unscoped_breakdown),
            "duplicate_block_errors": dup_block_errors,
        }

    if not config.enable_scoped_repair_and_rollback:
        return _fallback("fallback_unscoped", "scope_guard_disabled")
    if dup_block_errors > 0:
        return _fallback("fallback_ambiguous_scope", "error_in_duplicate_block")
    if unscoped_errors > 0:
        return _fallback("fallback_ambiguous_scope", "unscoped_diagnostics_present")
    if not errored_blocks and not errored_import_spans and not errored_pkg_stmt_spans:
        return _fallback("fallback_unscoped", "no_errored_blocks")
    if len(unique_spans) <= 1 and not errored_import_spans and not errored_pkg_stmt_spans:
        return _fallback("fallback_unscoped", "insufficient_unique_blocks")

    clean_slices = {
        q: _strip_comments_and_strings(sp.slice_text(source), mask_single_quotes=False)
        for q, sp in span_by_qname.items()
    }

    # Graph-driven cross-declaration expansion when `enable_cross_decl_repair` is active;
    # otherwise retain exact legacy 1-hop lexical expansion for C2 reproducibility.
    expanded: set[str] = set()
    expansion_reasons: dict[str, list[str]] = defaultdict(list)
    cross_decl_import_slots: dict[str, int] = {}
    used_graph_expansion = False

    if config.enable_cross_decl_repair:
        from research.thesis_agent.stage1_diagnostics import (
            analyze_semantic_dependencies,
        )

        dep_analysis = analyze_semantic_dependencies(
            source, val_result, include_m4_baseline=False
        )
        min_plan = dep_analysis.get("minimal_authorization_plan") or {}
        for rel_q in min_plan.get("dependency_related_blocks") or []:
            if rel_q in span_by_qname and rel_q not in errored_blocks:
                expanded.add(rel_q)
                expansion_reasons[rel_q].append("graph_dependency")
                used_graph_expansion = True
        for pq in min_plan.get("authorized_import_packages") or []:
            if pq in pkg_slots_all:
                cross_decl_import_slots[pq] = pkg_slots_all[pq]

    if not used_graph_expansion:
        # 1-hop bidirectional declarative dependency expansion (excluding trivial self-containment)
        for eq in errored_blocks:
            e_sp = span_by_qname[eq]
            e_text = clean_slices[eq]
            e_name = e_sp.name
            e_pat = re.compile(rf"\b{re.escape(e_name)}\b")
            for other_q, other_sp in span_by_qname.items():
                if other_q in errored_blocks:
                    continue
                o_pat = re.compile(rf"\b{re.escape(other_sp.name)}\b")
                # Mask out nested child's own declaration span so containment alone is never misread as a reference.
                if e_sp.start_offset <= other_sp.start_offset and other_sp.end_offset <= e_sp.end_offset:
                    rel_s = other_sp.start_offset - e_sp.start_offset
                    rel_e = other_sp.end_offset - e_sp.start_offset
                    e_search_text = e_text[:rel_s] + " " + e_text[rel_e:]
                else:
                    e_search_text = e_text

                if other_sp.start_offset <= e_sp.start_offset and e_sp.end_offset <= other_sp.end_offset:
                    rel_s = e_sp.start_offset - other_sp.start_offset
                    rel_e = e_sp.end_offset - other_sp.start_offset
                    o_search_text = clean_slices[other_q][:rel_s] + " " + clean_slices[other_q][rel_e:]
                else:
                    o_search_text = clean_slices[other_q]

                if o_pat.search(e_search_text):
                    expanded.add(other_q)
                    expansion_reasons[other_q].append(f"referenced_by:{eq}")
                elif e_pat.search(o_search_text):
                    expanded.add(other_q)
                    expansion_reasons[other_q].append(f"references:{eq}")

    total_blocks = max(1, len(unique_spans))
    allowed_set = set(errored_blocks) | expanded
    if len(allowed_set) / total_blocks > config.max_scope_block_ratio:
        allowed_set = set(errored_blocks)
        expanded = set()
        expansion_reasons = defaultdict(list)

    locked_set = set(span_by_qname) - allowed_set
    has_pkg_level_targets = bool(errored_import_spans or errored_pkg_stmt_spans)
    ratio_exceeded = bool(allowed_set) and (len(allowed_set) / total_blocks > config.max_scope_block_ratio)
    if ratio_exceeded or (not locked_set and not has_pkg_level_targets):
        return _fallback("fallback_unscoped", "scope_ratio_exceeded_or_no_locked_blocks")

    # Resolve parent-child relationships strictly per M4 spec:
    # - Allowed parent + locked descendant -> subtract locked descendant from parent writable interval
    #   and mark `scoped_compatible_only` (block_patch_compatible=False).
    # - Allowed child + locked parent -> child stays writable; parent shell & siblings stay in protected complement!
    # - Allowed child + allowed parent -> absorbed into outermost allowed span.
    locked_descendants: dict[str, list[str]] = {}
    locked_descendant_spans: list[tuple[int, int]] = []
    for aq in sorted(allowed_set):
        a_sp = span_by_qname[aq]
        desc = []
        for lq in sorted(locked_set):
            l_sp = span_by_qname[lq]
            if a_sp.start_offset <= l_sp.start_offset and l_sp.end_offset <= a_sp.end_offset and lq != aq:
                desc.append(lq)
                locked_descendant_spans.append((l_sp.start_offset, l_sp.end_offset))
        if desc:
            locked_descendants[aq] = desc

    # Exclude any locked ancestor whose span encloses an allowed child from raw whole-block hash check
    # (its outer shell & other children are verified strictly via protected complement UTF-8 segments!).
    locked_ancestors_of_allowed: set[str] = set()
    for lq in locked_set:
        l_sp = span_by_qname[lq]
        for aq in allowed_set:
            a_sp = span_by_qname[aq]
            if l_sp.start_offset <= a_sp.start_offset and a_sp.end_offset <= l_sp.end_offset and lq != aq:
                locked_ancestors_of_allowed.add(lq)
                break

    raw_allowed_intervals = (
        [(span_by_qname[q].start_offset, span_by_qname[q].end_offset) for q in sorted(allowed_set)]
        + [(int(imp["start_offset"]), int(imp["end_offset"])) for _, imp in sorted(errored_import_spans.items())]
        + [(int(st["start_offset"]), int(st["end_offset"])) for _, st in sorted(errored_pkg_stmt_spans.items())]
    )
    merged_allowed = _merge_intervals(raw_allowed_intervals)
    writable_intervals = _subtract_intervals(merged_allowed, locked_descendant_spans)
    protected_intervals = _complement_intervals(len(source), writable_intervals)
    protected_utf8_hashes = [
        sha256(source[a:b].encode("utf-8")).hexdigest() for a, b in protected_intervals
    ]

    # Outermost allowed blocks (not strictly nested inside another allowed block)
    outer_allowed: list[str] = []
    for aq in sorted(allowed_set):
        a_sp = span_by_qname[aq]
        enclosed_by_allowed = any(
            other != aq
            and span_by_qname[other].start_offset <= a_sp.start_offset
            and a_sp.end_offset <= span_by_qname[other].end_offset
            for other in allowed_set
        )
        if not enclosed_by_allowed:
            outer_allowed.append(aq)

    # Determine authorized package import slots (packages enclosing any allowed block or errored import)
    authorized_import_slots: dict[str, int] = {}
    pkg_spans = [s for s in all_spans if s.kind == "Package" and s.is_block and s.qualified_name in pkg_slots_all]
    for aq in allowed_set:
        a_sp = span_by_qname[aq]
        enclosing_pkgs = [
            p for p in pkg_spans if p.start_offset <= a_sp.start_offset and a_sp.end_offset <= p.end_offset
        ]
        if enclosing_pkgs:
            deepest_pkg = max(enclosing_pkgs, key=lambda p: p.depth)
            authorized_import_slots[deepest_pkg.qualified_name] = pkg_slots_all[deepest_pkg.qualified_name]
    for imp in errored_import_spans.values():
        pq = imp["package_qname"]
        if pq in pkg_slots_all:
            authorized_import_slots[pq] = pkg_slots_all[pq]
    for st in errored_pkg_stmt_spans.values():
        pq = st["package_qname"]
        if pq in pkg_slots_all:
            authorized_import_slots[pq] = pkg_slots_all[pq]

    has_locked_descendants = bool(locked_descendants)
    if has_locked_descendants:
        plan_status = "scoped_compatible_only"
        block_patch_compatible = False
        target_spans: dict[str, dict[str, Any]] = {}
    else:
        plan_status = "scoped_patch_ready"
        block_patch_compatible = True
        target_spans = {
            q: {
                "qualified_name": q,
                "kind": span_by_qname[q].kind,
                "name": span_by_qname[q].name,
                "start_offset": span_by_qname[q].start_offset,
                "end_offset": span_by_qname[q].end_offset,
                "start_line": span_by_qname[q].start_line,
                "end_line": span_by_qname[q].end_line,
                "text": span_by_qname[q].slice_text(source),
            }
            for q in outer_allowed
        }
        for imp_q, imp in sorted(errored_import_spans.items()):
            target_spans[imp_q] = dict(imp)
        for st_q, st in sorted(errored_pkg_stmt_spans.items()):
            target_spans[st_q] = dict(st)

    # Strict locked_hashes for non-ancestor locked blocks (locked ancestors are protected via complement segments)
    strict_locked_blocks = sorted(locked_set - locked_ancestors_of_allowed)
    locked_hashes = {q: block_hashes[q] for q in strict_locked_blocks}

    return {
        "plan_status": plan_status,
        "fallback_reason": "parent_with_locked_descendants" if has_locked_descendants else None,
        "scope_enforced": True,
        "block_patch_compatible": block_patch_compatible,
        "errored_blocks": errored_blocks,
        "errored_import_statements": sorted(errored_import_spans),
        "errored_package_statements": sorted(errored_pkg_stmt_spans),
        "expanded_blocks": sorted(expanded),
        "expansion_reasons": {k: sorted(v) for k, v in sorted(expansion_reasons.items())},
        "allowed_blocks": sorted(allowed_set),
        "outer_allowed_blocks": outer_allowed,
        "locked_blocks": sorted(locked_set),
        "locked_ancestors_of_allowed": sorted(locked_ancestors_of_allowed),
        "locked_hashes": locked_hashes,
        "locked_descendants": locked_descendants,
        "writable_intervals": writable_intervals,
        "protected_intervals": protected_intervals,
        "protected_utf8_hashes": protected_utf8_hashes,
        "target_spans": target_spans,
        "authorized_import_slots": authorized_import_slots,
        "duplicate_blocks": duplicate_blocks,
        "unscoped_errors": unscoped_errors,
        "unscoped_breakdown": dict(unscoped_breakdown),
        "duplicate_block_errors": dup_block_errors,
        **(
            {
                "authorization_mode": "graph_cross_decl",
                "cross_decl_authorized_import_slots": cross_decl_import_slots,
            }
            if config.enable_cross_decl_repair
            else {}
        ),
    }


def _match_protected_segments_with_gaps(
    original_source: str,
    candidate_source: str,
    plan: dict[str, Any],
    *,
    authorized_import_insertions: list[tuple[int, str]] | None = None,
) -> tuple[bool, list[str]]:
    """
    Match every protected complement UTF-8 segment strictly in order (anchoring byte 0
    and EOF with zero relaxation) and return `(matched, writable_gap_strings)`.
    """
    protected = plan.get("protected_intervals") or []
    if not protected:
        return True, [candidate_source]

    insert_map: dict[int, list[str]] = defaultdict(list)
    for off, text in (authorized_import_insertions or []):
        insert_map[off].append(text)

    # Build one expected UTF-8 byte sequence per protected interval (preserving exact count
    # of gaps between protected intervals, which equals `len(writable_intervals)`).
    segment_bytes: list[bytes] = []
    for a, b in protected:
        pts = sorted(off for off in insert_map if a < off < b)
        pieces: list[bytes] = []
        cur = a
        for p in pts:
            pieces.append(original_source[cur:p].encode("utf-8"))
            for ins in insert_map[p]:
                pieces.append(ins.encode("utf-8"))
            cur = p
        pieces.append(original_source[cur:b].encode("utf-8"))
        if b in insert_map:
            for ins in insert_map[b]:
                pieces.append(ins.encode("utf-8"))
        segment_bytes.append(b"".join(pieces))

    cand_bytes = candidate_source.encode("utf-8")
    n_seg = len(segment_bytes)
    anchored_start = protected[0][0] == 0
    anchored_end = protected[-1][1] == len(original_source)

    matched_ranges: list[tuple[int, int]] = []
    pos = 0
    for idx, seg in enumerate(segment_bytes):
        if idx == 0 and anchored_start:
            if not cand_bytes.startswith(seg):
                return False, []
            matched_ranges.append((0, len(seg)))
            pos = len(seg)
            continue
        if idx == n_seg - 1 and anchored_end:
            if len(cand_bytes) - pos < len(seg) or not cand_bytes.endswith(seg):
                return False, []
            start_b = len(cand_bytes) - len(seg)
            matched_ranges.append((start_b, len(cand_bytes)))
            pos = len(cand_bytes)
            continue
        found = cand_bytes.find(seg, pos)
        if found == -1:
            return False, []
        matched_ranges.append((found, found + len(seg)))
        pos = found + len(seg)

    gaps: list[str] = []
    if not anchored_start:
        gaps.append(cand_bytes[: matched_ranges[0][0]].decode("utf-8"))
    for i in range(n_seg - 1):
        gaps.append(cand_bytes[matched_ranges[i][1] : matched_ranges[i + 1][0]].decode("utf-8"))
    if not anchored_end:
        gaps.append(cand_bytes[matched_ranges[-1][1] :].decode("utf-8"))
    return True, gaps


def verify_protected_utf8_bytes(
    original_source: str,
    candidate_source: str,
    plan: dict[str, Any],
    *,
    authorized_import_insertions: list[tuple[int, str]] | None = None,
) -> bool:
    """
    Strictly verify every protected complement segment in `plan["protected_intervals"]`
    appears byte-for-byte identically (UTF-8) in order inside `candidate_source`,
    anchoring byte 0 and EOF with zero relaxation.
    """
    ok, _ = _match_protected_segments_with_gaps(
        original_source,
        candidate_source,
        plan,
        authorized_import_insertions=authorized_import_insertions,
    )
    return ok


def verify_candidate_boundaries(
    original_source: str,
    candidate_source: str,
    plan: dict[str, Any],
    *,
    authorized_import_insertions: list[tuple[int, str]] | None = None,
) -> tuple[bool, str | None, dict[str, Any]]:
    """
    Verify BOTH strict protected UTF-8 bytes AND candidate declaration boundaries:
      - In `scoped_patch_ready`: every writable gap between protected segments MUST
        contain exactly one balanced declaration matching its authorized target block
        (rejects injected unauthorized sibling declarations or stray statements).
      - In `scoped_compatible_only`: every locked block/descendant remains unique &
        byte-identical, and every newly added block MUST be strictly nested inside an
        authorized parent (not at package/sibling scope or inside a locked descendant).
    """
    # Separators such as a newline plus indentation also occur inside a block.
    # A first-match search may split a valid target at its own first line break.
    # Prove exact reconstruction from the unique authorized declarations first.
    targets = plan.get("target_spans") or {}
    if (plan.get("plan_status") == "scoped_patch_ready" and len(targets) > 1
            and not authorized_import_insertions
            and all(sp["kind"] not in {"ImportStatement", *_PKG_STMT_KINDS} for sp in targets.values())):
        spans = [s for s in scan_sysml_blocks(candidate_source) if s.qualified_name in targets]
        if len(spans) == len(targets) and {s.qualified_name for s in spans} == set(targets):
            replacements = {s.qualified_name: s.slice_text(candidate_source) for s in spans}
            if all(_is_balanced_single_block(replacements[q], sp["name"], sp["kind"])[0]
                   for q, sp in targets.items()):
                rebuilt, _ = _apply_splices(original_source, replacements, {}, plan)
                if rebuilt == candidate_source:
                    return True, None, {"proof": "exact_target_reconstruction"}
    ok_prot, gaps = _match_protected_segments_with_gaps(
        original_source,
        candidate_source,
        plan,
        authorized_import_insertions=authorized_import_insertions,
    )
    if not ok_prot:
        cand_spans = [s for s in scan_sysml_blocks(candidate_source) if s.kind != "Package" and s.is_block]
        cand_hashes: dict[str, list[str]] = defaultdict(list)
        for sp in cand_spans:
            cand_hashes[sp.qualified_name].append(sha256(sp.slice_text(candidate_source).encode("utf-8")).hexdigest())
        violated = [
            q
            for q, expected in sorted((plan.get("locked_hashes") or {}).items())
            if len(cand_hashes.get(q, [])) != 1 or cand_hashes[q][0] != expected
        ]
        return False, "out_of_scope_modification", {"violated_blocks": violated}

    plan_status = plan.get("plan_status")
    if plan_status == "scoped_patch_ready":
        ordered_targets = sorted(
            (plan.get("target_spans") or {}).values(),
            key=lambda sp: (int(sp["start_offset"]), int(sp["end_offset"])),
        )
        if len(gaps) != len(ordered_targets):
            return (
                False,
                "out_of_scope_modification",
                {"expected_gaps": len(ordered_targets), "observed_gaps": len(gaps)},
            )
        locked_qnames = set((plan.get("locked_hashes") or {}).keys())
        for sp, gap_text in zip(ordered_targets, gaps, strict=True):
            if sp.get("kind") == "ImportStatement":
                ok_imp, imp_err = _is_valid_import_replacement(gap_text)
                if not ok_imp:
                    return (
                        False,
                        imp_err or "unauthorized_import_patch",
                        {"block": sp["qualified_name"]},
                    )
                continue
            if sp.get("kind") in _PKG_STMT_KINDS:
                ok_st, st_err = _is_valid_package_statement_replacement(
                    gap_text, locked_qnames, original_text=sp.get("text")
                )
                if not ok_st:
                    return (
                        False,
                        st_err or "invalid_package_statement_patch",
                        {"block": sp["qualified_name"]},
                    )
                continue
            ok_blk, err_code = _is_balanced_single_block(gap_text, sp["name"], sp["kind"])
            if not ok_blk:
                return (
                    False,
                    err_code or "unauthorized_sibling_declaration",
                    {"block": sp["qualified_name"]},
                )
        return True, None, {}

    if plan_status == "scoped_compatible_only":
        orig_spans = [s for s in scan_sysml_blocks(original_source) if s.kind != "Package" and s.is_block]
        cand_spans = [s for s in scan_sysml_blocks(candidate_source) if s.kind != "Package" and s.is_block]
        orig_qnames = {s.qualified_name for s in orig_spans}
        allowed_set = set(plan.get("allowed_blocks") or [])
        locked_desc_set = {
            d for ds in (plan.get("locked_descendants") or {}).values() for d in ds
        }

        # Verify all strict locked blocks (including locked descendants) exist uniquely and unchanged
        cand_hashes_map: dict[str, list[str]] = defaultdict(list)
        for sp in cand_spans:
            cand_hashes_map[sp.qualified_name].append(sha256(sp.slice_text(candidate_source).encode("utf-8")).hexdigest())
        violated = [
            q
            for q, expected in sorted((plan.get("locked_hashes") or {}).items())
            if len(cand_hashes_map.get(q, [])) != 1 or cand_hashes_map[q][0] != expected
        ]
        if violated:
            return False, "out_of_scope_modification", {"violated_blocks": violated}

        # Any newly introduced block must be strictly nested inside an authorized block (never a new sibling!)
        unauthorized_new: list[str] = []
        for sp in cand_spans:
            q = sp.qualified_name
            if q in orig_qnames or q in allowed_set:
                continue
            parts = q.split("::")
            ancestors = ["::".join(parts[:i]) for i in range(1, len(parts))]
            in_allowed = any(anc in allowed_set for anc in ancestors)
            in_locked_desc = any(anc in locked_desc_set for anc in ancestors)
            if (not in_allowed) or in_locked_desc:
                unauthorized_new.append(q)
        if unauthorized_new:
            return (
                False,
                "unauthorized_sibling_declaration",
                {"unauthorized_blocks": sorted(unauthorized_new)},
            )
        return True, None, {}

    return True, None, {}


def parse_block_patches(raw_content: str | None) -> dict[str, Any]:
    """
    Parse explicit `<<<BLOCK qname>>> ... <<<END>>>` and `<<<IMPORTS PkgName>>> ... <<<END>>>` patches.

    Strips `<think>...</think>` blocks first. Returns:
      - `status`: "explicit_patches" | "no_markers" | "malformed_patch"
      - `blocks`: dict[qname, replacement_text]
      - `imports`: dict[pkg_name, list[str]]
      - `error`: str | None
    """
    if not raw_content or not raw_content.strip():
        return {"status": "no_markers", "blocks": {}, "imports": {}, "error": None}
    cleaned = _THINK_BLOCK_RE.sub("", raw_content)
    # Strip optional outer markdown fence wrapping the patch payload
    stripped = cleaned.strip()
    if stripped.startswith("```") and stripped.endswith("```"):
        inner_lines = stripped.splitlines()
        if len(inner_lines) >= 2:
            cleaned = "\n".join(inner_lines[1:-1])

    if not _MARKER_DETECT_RE.search(cleaned):
        return {"status": "no_markers", "blocks": {}, "imports": {}, "error": None}

    blocks: dict[str, str] = {}
    imports: dict[str, list[str]] = {}
    mode: str | None = None
    target: str | None = None
    buf: list[str] = []

    for line in cleaned.splitlines():
        m = _MARKER_LINE_RE.match(line)
        if m:
            tag = m.group(1).upper()
            arg = (m.group(2) or "").strip()
            if tag in {"BLOCK", "IMPORTS"}:
                if mode is not None:
                    return {
                        "status": "malformed_patch",
                        "blocks": {},
                        "imports": {},
                        "error": f"nested_or_unclosed_marker_before_{tag}",
                    }
                if not arg:
                    return {
                        "status": "malformed_patch",
                        "blocks": {},
                        "imports": {},
                        "error": f"missing_target_for_{tag}",
                    }
                mode = tag
                target = arg
                buf = []
                continue
            if tag == "END":
                if mode is None or target is None:
                    return {
                        "status": "malformed_patch",
                        "blocks": {},
                        "imports": {},
                        "error": "stray_end_marker",
                    }
                body = "\n".join(buf).strip("\r\n")
                if mode == "BLOCK":
                    body_stripped = body.strip()
                    if body_stripped.startswith("```") and body_stripped.endswith("```"):
                        fence_lines = body_stripped.splitlines()
                        if len(fence_lines) >= 2 and fence_lines[-1].strip() == "```":
                            body = "\n".join(fence_lines[1:-1]).strip("\r\n")
                    if target in blocks:
                        return {
                            "status": "malformed_patch",
                            "blocks": {},
                            "imports": {},
                            "error": f"duplicate_block_target:{target}",
                        }
                    # Allow empty body ONLY for deleting a broken package-level import statement (`::__import_L...`)
                    if not body.strip() and "::__import_L" not in target:
                        return {
                            "status": "malformed_patch",
                            "blocks": {},
                            "imports": {},
                            "error": f"empty_block_target:{target}",
                        }
                    blocks[target] = body
                else:
                    if target in imports:
                        return {
                            "status": "malformed_patch",
                            "blocks": {},
                            "imports": {},
                            "error": f"duplicate_import_target:{target}",
                        }
                    imp_lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
                    imports[target] = imp_lines
                mode = None
                target = None
                buf = []
                continue
        if mode is not None:
            buf.append(line)

    if mode is not None:
        return {
            "status": "malformed_patch",
            "blocks": {},
            "imports": {},
            "error": f"unclosed_marker:{mode}:{target}",
        }
    if not blocks and not imports:
        return {
            "status": "malformed_patch",
            "blocks": {},
            "imports": {},
            "error": "markers_without_payload",
        }
    return {"status": "explicit_patches", "blocks": blocks, "imports": imports, "error": None}


def _normalize_patch_target_key(raw_key: str, target_spans: dict[str, Any]) -> str:
    """Resolve unambiguous prompt-echo wrappers (backticks/quotes/literal `Qualified::` prefix)
    ONLY when the unwrapped key exactly matches an authorized target in `target_spans`."""
    if raw_key in target_spans:
        return raw_key
    cleaned = raw_key.strip().strip("`\"'<>").strip()
    if cleaned in target_spans:
        return cleaned
    if cleaned.startswith("Qualified::"):
        stripped = cleaned[len("Qualified::") :]
        if stripped in target_spans:
            return stripped
    return raw_key


def _apply_splices(
    original_source: str,
    block_replacements: dict[str, str],
    import_additions: dict[str, list[str]],
    plan: dict[str, Any],
) -> tuple[str, list[tuple[int, str]]]:
    """Deterministically splice authorized block replacements and package imports in reverse offset order."""
    target_spans = plan["target_spans"]
    import_slots = plan.get("authorized_import_slots") or {}
    newline = "\r\n" if "\r\n" in original_source else "\n"

    # Build unified edit operations `(start, end, replacement_text, is_import)`
    ops: list[tuple[int, int, str, bool]] = []
    import_records: list[tuple[int, str]] = []

    for qname, repl in block_replacements.items():
        sp = target_spans[qname]
        # Preserve original CRLF style if original file uses CRLF
        norm_repl = repl.replace("\r\n", "\n")
        if newline == "\r\n":
            norm_repl = norm_repl.replace("\n", "\r\n")
        ops.append((int(sp["start_offset"]), int(sp["end_offset"]), norm_repl, False))

    for pkg_name, lines in import_additions.items():
        slot = int(import_slots[pkg_name])
        ins_text = "".join(f"{newline}    {ln}" for ln in lines)
        ops.append((slot, slot, ins_text, True))
        import_records.append((slot, ins_text))

    # Reverse offset order ensures earlier offsets stay 100% invariant
    ops.sort(key=lambda item: (item[0], item[1]), reverse=True)
    cur = original_source
    for start, end, repl, _ in ops:
        cur = cur[:start] + repl + cur[end:]
    return cur, import_records


def apply_block_patch_plan(
    *,
    original_source: str,
    raw_content: str | None,
    plan: dict[str, Any],
    truncated: bool,
    patch_protocol: str,
    controlled_v2: bool = False,
) -> tuple[str, dict[str, Any]]:
    """
    Execute M4 candidate assembly & protection verification for Path C.

    Returns `(candidate_source, meta)` where `meta["ok"]` indicates whether the candidate
    passed protocol parsing and protected-region UTF-8 byte checks.
    """
    if truncated:
        return "", {
            "ok": False,
            "reason": "truncated_output",
            "patch_mode": patch_protocol,
            "protected_bytes_verified": False,
        }

    # Ambiguous authorization scope MUST retain previous state rather than accept unscoped rewrites.
    if plan.get("plan_status") == "fallback_ambiguous_scope":
        return "", {
            "ok": False,
            "reason": "ambiguous_authorization_scope",
            "details": {"fallback_reason": plan.get("fallback_reason")},
            "patch_mode": "retained_ambiguous_scope",
            "protected_bytes_verified": False,
        }

    scope_enforced = bool(plan.get("scope_enforced"))
    block_patch_compatible = bool(plan.get("block_patch_compatible"))

    strict = controlled_v2 and scope_enforced and block_patch_compatible
    if strict:
        # In C2, LLM import slots remain closed. In `graph_cross_decl` mode, open
        # ONLY the exact package slots with verified dependency import hypotheses.
        allowed_llm_imports = (
            dict(plan.get("cross_decl_authorized_import_slots") or {})
            if plan.get("authorization_mode") == "graph_cross_decl"
            else {}
        )
        plan = {**plan, "authorized_import_slots": allowed_llm_imports}
        marked = parse_block_patches(raw_content)["status"] != "no_markers"
        if marked != (patch_protocol == "block_patch"):
            return "", {"ok": False, "reason": "wrong_output_protocol",
                        "patch_mode": patch_protocol, "protected_bytes_verified": False}

    # Path 1: whole_file protocol OR scoped_compatible_only / genuinely unscoped fallback
    if patch_protocol == "whole_file" or not scope_enforced or not block_patch_compatible:
        extracted, ok = extract_sysml_source(raw_content)
        if not ok or not extracted.strip():
            return "", {
                "ok": False,
                "reason": "extraction_failed",
                "patch_mode": "whole_file" if patch_protocol == "whole_file" else "compatible_whole_file",
                "protected_bytes_verified": False,
            }
        # Preserve original EOF newline stripped by markdown fence extraction so strict UTF-8
        # byte verification operates with zero relaxation inside `verify_protected_utf8_bytes`.
        if original_source.endswith("\r\n") and not extracted.endswith("\n"):
            extracted = extracted + "\r\n"
        elif original_source.endswith("\n") and not extracted.endswith("\n"):
            extracted = extracted + "\n"
        mode_name = "whole_file" if patch_protocol == "whole_file" else (
            "compatible_whole_file" if scope_enforced else "unscoped_whole_file"
        )
        if not scope_enforced:
            return extracted, {
                "ok": True,
                "reason": "unscoped_whole_file",
                "patch_mode": mode_name,
                "protected_bytes_verified": False,
            }
        # Strict UTF-8 complement + candidate declaration boundary check (rejects injected siblings!)
        bound_ok, bound_reason, bound_details = verify_candidate_boundaries(
            original_source, extracted, plan
        )
        if not bound_ok:
            return extracted, {
                "ok": False,
                "reason": bound_reason or "out_of_scope_modification",
                "details": bound_details,
                "patch_mode": mode_name,
                "protected_bytes_verified": False,
            }
        return extracted, {
            "ok": True,
            "reason": "whole_file_verified",
            "patch_mode": mode_name,
            "protected_bytes_verified": True,
        }

    # Path 2: explicit block_patch mode with `scoped_patch_ready` plan
    parsed = parse_block_patches(raw_content)
    if parsed["status"] == "malformed_patch":
        return "", {
            "ok": False,
            "reason": "malformed_patch",
            "details": {"parse_error": parsed["error"]},
            "patch_mode": "explicit_block_patch",
            "protected_bytes_verified": False,
        }

    target_spans = plan["target_spans"]
    authorized_slots = plan.get("authorized_import_slots") or {}

    if parsed["status"] == "explicit_patches":
        raw_blocks_in: dict[str, str] = parsed["blocks"]
        imports_in: dict[str, list[str]] = parsed["imports"]
        blocks_in: dict[str, str] = {}
        normalized_headers: dict[str, str] = {}
        for raw_q, repl in raw_blocks_in.items():
            norm_q = _normalize_patch_target_key(raw_q, target_spans)
            if norm_q in blocks_in:
                return "", {
                    "ok": False,
                    "reason": "malformed_patch",
                    "details": {"parse_error": f"duplicate_block_target:{norm_q}"},
                    "patch_mode": "explicit_block_patch",
                    "protected_bytes_verified": False,
                }
            if norm_q != raw_q:
                normalized_headers[raw_q] = norm_q
            blocks_in[norm_q] = repl

        out_of_scope = sorted(q for q in blocks_in if q not in target_spans)
        if out_of_scope:
            return "", {
                "ok": False,
                "reason": "patch_target_out_of_scope",
                "details": {"violated_blocks": out_of_scope},
                "patch_mode": "explicit_block_patch",
                "protected_bytes_verified": False,
            }

        for pkg_name, lines in imports_in.items():
            if pkg_name not in authorized_slots:
                return "", {
                    "ok": False,
                    "reason": "unauthorized_import_patch",
                    "details": {"package": pkg_name},
                    "patch_mode": "explicit_block_patch",
                    "protected_bytes_verified": False,
                }
            if not lines or any(not _IMPORT_STMT_RE.match(ln) for ln in lines):
                return "", {
                    "ok": False,
                    "reason": "unauthorized_import_patch",
                    "details": {"package": pkg_name, "invalid_lines": lines},
                    "patch_mode": "explicit_block_patch",
                    "protected_bytes_verified": False,
                }

        # Validate each block replacement is complete, balanced, and adds no unauthorized siblings
        locked_qnames = set((plan.get("locked_hashes") or {}).keys())
        for qname, repl in blocks_in.items():
            sp = target_spans[qname]
            if sp.get("kind") == "ImportStatement":
                ok_imp, err_code = _is_valid_import_replacement(repl)
                if not ok_imp:
                    return "", {
                        "ok": False,
                        "reason": err_code or "unauthorized_import_patch",
                        "details": {"block": qname},
                        "patch_mode": "explicit_block_patch",
                        "protected_bytes_verified": False,
                    }
                continue
            if sp.get("kind") in _PKG_STMT_KINDS:
                ok_st, err_code = _is_valid_package_statement_replacement(
                    repl, locked_qnames, original_text=sp.get("text")
                )
                if not ok_st:
                    return "", {
                        "ok": False,
                        "reason": err_code or "invalid_package_statement_patch",
                        "details": {"block": qname},
                        "patch_mode": "explicit_block_patch",
                        "protected_bytes_verified": False,
                    }
                continue
            ok_blk, err_code = _is_balanced_single_block(repl, sp["name"], sp["kind"])
            if not ok_blk:
                return "", {
                    "ok": False,
                    "reason": err_code or "malformed_patch",
                    "details": {"block": qname},
                    "patch_mode": "explicit_block_patch",
                    "protected_bytes_verified": False,
                }

        spliced, imp_recs = _apply_splices(original_source, blocks_in, imports_in, plan)
        if strict and not imp_recs:
            verified, reason, details = verify_candidate_boundaries(original_source, spliced, plan)
            if not verified:
                return spliced, {"ok": False, "reason": reason, "details": details,
                                 "patch_mode": "explicit_block_patch", "protected_bytes_verified": False}
        else:
            verified = verify_protected_utf8_bytes(
                original_source, spliced, plan, authorized_import_insertions=imp_recs
            )
        if not verified:
            return spliced, {
                "ok": False,
                "reason": "protected_region_verification_failed",
                "patch_mode": "explicit_block_patch",
                "protected_bytes_verified": False,
            }
        ok_meta: dict[str, Any] = {
            "ok": True,
            "reason": "explicit_block_patch_applied",
            "patch_mode": "explicit_block_patch",
            "patched_blocks": sorted(blocks_in),
            "patched_imports": sorted(imports_in),
            "protected_bytes_verified": True,
        }
        if normalized_headers:
            ok_meta["normalized_target_headers"] = normalized_headers
        return spliced, ok_meta

    # Path 3: Restricted unmarked whole-file fallback -> `full_file_auto_spliced`
    extracted, ok = extract_sysml_source(raw_content)
    if not ok or not extracted.strip():
        return "", {
            "ok": False,
            "reason": "extraction_failed",
            "patch_mode": "full_file_auto_spliced",
            "protected_bytes_verified": False,
        }

    cand_spans = [s for s in scan_sysml_blocks(extracted) if s.kind != "Package" and s.is_block]
    cand_counts = Counter(s.qualified_name for s in cand_spans)
    cand_by_q = {s.qualified_name: s for s in cand_spans if cand_counts[s.qualified_name] == 1}

    extracted_targets: dict[str, str] = {}
    for qname, sp in target_spans.items():
        if qname not in cand_by_q:
            return extracted, {
                "ok": False,
                "reason": "fallback_target_ambiguous",
                "details": {"missing_or_duplicate_target": qname},
                "patch_mode": "full_file_auto_spliced",
                "protected_bytes_verified": False,
            }
        cand_slice = cand_by_q[qname].slice_text(extracted)
        ok_blk, err_code = _is_balanced_single_block(cand_slice, sp["name"], sp["kind"])
        if not ok_blk:
            return extracted, {
                "ok": False,
                "reason": err_code or "malformed_patch",
                "details": {"block": qname},
                "patch_mode": "full_file_auto_spliced",
                "protected_bytes_verified": False,
            }
        extracted_targets[qname] = cand_slice

    spliced, _ = _apply_splices(original_source, extracted_targets, {}, plan)
    verified = verify_protected_utf8_bytes(original_source, spliced, plan)
    if not verified:
        return spliced, {
            "ok": False,
            "reason": "protected_region_verification_failed",
            "patch_mode": "full_file_auto_spliced",
            "protected_bytes_verified": False,
        }
    return spliced, {
        "ok": True,
        "reason": "full_file_auto_spliced_applied",
        "patch_mode": "full_file_auto_spliced",
        "patched_blocks": sorted(extracted_targets),
        "protected_bytes_verified": True,
    }
