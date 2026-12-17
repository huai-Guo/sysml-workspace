"""Stage 1 diagnostic root-cause grouping, dependency graph, and minimal scope prototype.

Works strictly from the current SysML source, Pilot 0.63.1 diagnostics/graph, and
the pinned local Pilot 0.63.1 `sysml.library`. Zero sample IDs, model names, or
reference models. Does not modify C2 defaults.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from typing import Any

from sysml_workspace.parser.ast_blocks import scan_sysml_blocks
from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult

from research.thesis_agent.diagnostics import map_diagnostic_scopes
from research.thesis_agent.patch_engine import (
    _strip_comments_and_strings,
    build_authorization_plan,
    find_package_import_slots,
    scan_package_import_statements,
    scan_package_top_level_statements,
    utf16_to_char_offset,
)
from research.thesis_agent.pilot_runtime import TOOLING
from research.thesis_agent.scope_guard import _healthy_balanced_siblings

_UNRESOLVED_RE = re.compile(
    r"Couldn't resolve reference to (?P<meta>\w+) '(?P<sym>[^']+)'"
)
_STDLIB_ROOT = TOOLING.parents[1] / ".tools/sysml-pilot-0.63.1/sysml/sysml.library"
_STDLIB_PKG_RE = re.compile(
    r"^\s*(?:standard\s+)?library\s+package\s+([A-Za-z_]\w*)\b", re.MULTILINE
)
_STDLIB_DECL_RE = re.compile(
    r"^\s*(?:(?:public|private|protected|abstract|variation|individual|readonly|derived|in|out|inout)\s+)*"
    r"(?:(?:part|item|attribute|port|connection|interface|allocation|flow|action|state|calc|constraint|"
    r"requirement|concern|case|analysis|verification|use\s+case|view|viewpoint|rendering|metadata|"
    r"enum|occurrence|datatype|struct|assoc|behavior|function|predicate|classifier|class|feature|metaclass)"
    r"(?:\s+def)?|alias)\s+(?:<(?P<short>[A-Za-z_]\w*)>\s+)?(?P<name>[A-Za-z_]\w*)\b",
    re.MULTILINE,
)
_NO_VIABLE_INPUT_RE = re.compile(r"no viable alternative at input '([^']+)'")
_SYSML_RESERVED_IDENT = {
    "metadata",
    "message",
    "unit",
    "binding",
    "derive",
    "flow",
    "loop",
    "while",
    "if",
    "else",
    "decide",
    "then",
    "first",
    "parallel",
    "include",
    "rep",
    "about",
}
_REL_KINDS = {
    "FeatureTyping",
    "Subclassification",
    "Subsetting",
    "Redefinition",
    "ReferenceSubsetting",
    "FeatureChaining",
    "ConnectionUsage",
    "InterfaceUsage",
    "AllocationUsage",
    "BindingConnectorAsUsage",
    "FlowUsage",
    "SuccessionFlowUsage",
    "SuccessionAsUsage",
    "TransitionUsage",
}


def _sha256(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _diag_list(val_result: SysMLValidationResult) -> list[SysMLDiagnostic]:
    return [d for d in val_result.diagnostics if d.severity == "error"]


def _utf16_slice(
    source: str, offset: int | None, length: int | None
) -> tuple[int, int] | None:
    if offset is None or length is None or offset < 0 or length < 0:
        return None
    start = utf16_to_char_offset(source, offset)
    end = utf16_to_char_offset(source, offset + length)
    if start is None or end is None or end < start:
        return None
    return start, end


@lru_cache(maxsize=1)
def stdlib_index() -> dict[str, Any]:
    """Scan pinned Pilot 0.63.1 `sysml.library` for packages and exported symbols."""
    packages: set[str] = set()
    sysml_syms: dict[str, set[str]] = defaultdict(set)
    kerml_syms: dict[str, set[str]] = defaultdict(set)
    if not _STDLIB_ROOT.exists():
        return {"packages": packages, "sysml_symbols": {}, "kerml_symbols": {}}

    for path in sorted(_STDLIB_ROOT.rglob("*")):
        if path.suffix not in {".sysml", ".kerml"} or not path.is_file():
            continue
        text = _strip_comments_and_strings(
            path.read_text(encoding="utf-8", errors="ignore"),
            mask_single_quotes=True,
        )
        m_pkg = _STDLIB_PKG_RE.search(text)
        if not m_pkg:
            continue
        pkg = m_pkg.group(1)
        packages.add(pkg)
        target = sysml_syms if path.suffix == ".sysml" else kerml_syms
        # Only collect depth-1 declarations inside the library package body
        brace_open = text.find("{", m_pkg.end())
        if brace_open < 0:
            continue
        depth = 0
        top_lines: list[str] = []
        for line in text[brace_open + 1 :].splitlines():
            if depth == 0:
                top_lines.append(line)
            depth += line.count("{") - line.count("}")
            if depth < 0:
                break
        for dm in _STDLIB_DECL_RE.finditer("\n".join(top_lines)):
            for sym in (dm.group("short"), dm.group("name")):
                if sym and sym != pkg:
                    target[sym].add(pkg)

    return {
        "packages": packages,
        "sysml_symbols": {k: tuple(sorted(v)) for k, v in sysml_syms.items()},
        "kerml_symbols": {k: tuple(sorted(v)) for k, v in kerml_syms.items()},
    }


def _lookup_stdlib_unique(symbol: str) -> tuple[str | None, list[str]]:
    """Return (unique_package, all_candidates) from pinned Pilot 0.63.1 stdlib."""
    idx = stdlib_index()
    sysml_hits = list(idx["sysml_symbols"].get(symbol, ()))
    if len(sysml_hits) == 1:
        return sysml_hits[0], sysml_hits
    if len(sysml_hits) > 1:
        # Prefer dedicated domain/metadata library over broad umbrella `SysML`
        narrowed = [p for p in sysml_hits if p not in {"SysML", "ISQ"}]
        if len(narrowed) == 1:
            return narrowed[0], sysml_hits
        return None, sysml_hits
    kerml_hits = list(idx["kerml_symbols"].get(symbol, ()))
    if len(kerml_hits) == 1:
        return kerml_hits[0], kerml_hits
    return None, kerml_hits


def _classify_syntax_error(
    source: str, diag: SysMLDiagnostic
) -> tuple[str, str, list[str]]:
    """Return (hypothesis, confidence, unknowns) for one Pilot syntax diagnostic."""
    msg = diag.message
    lines = source.splitlines()
    ln = diag.line or 0
    line_text = lines[ln - 1].strip() if 1 <= ln <= len(lines) else ""
    span = _utf16_slice(source, diag.offset, diag.length)
    tok = source[span[0] : span[1]] if span else ""

    if "mismatched input 'to' expecting '='" in msg or (
        "no viable alternative at input 'to'" in msg
        and re.search(r"\bbind\b.+\bto\b", line_text)
    ):
        return "binding_to_instead_of_equals", "high", []

    if tok == "def" and re.search(r"\b(?:assoc|datatype)\s+def\b", line_text):
        return "kerml_keyword_mismatch", "high", []

    m_in = _NO_VIABLE_INPUT_RE.search(msg)
    bad_tok = m_in.group(1) if m_in else tok
    if bad_tok in _SYSML_RESERVED_IDENT and re.search(
        rf"\battribute\s+{re.escape(bad_tok)}\s*:",
        line_text,
    ):
        return "reserved_keyword_as_identifier", "high", []

    if "mismatched input 'parallel'" in msg and re.search(
        r"\bparallel\s+state\b", line_text
    ):
        return "parallel_state_modifier_order", "high", []

    if "no viable alternative at input ';'" in msg and span:
        prefix = _strip_comments_and_strings(
            source[: span[0]], mask_single_quotes=True
        ).rstrip()
        if prefix.endswith("}"):
            return "stray_semicolon_after_brace", "high", []

    if re.search(r"\battribute\s+def\b[^;{]*=", line_text) or (
        "missing 'def'" in msg and re.search(r"\battribute\b.*=", line_text)
    ):
        return (
            "definition_value_assignment",
            "medium",
            ["requires_usage_or_value_decision"],
        )

    if (
        re.match(r"^(?:if|else|while|loop|decide)\b", line_text)
        or re.search(r"\bflow\s+\w+\s+then\b", line_text)
        or re.match(r"^[A-Za-z_]\w*\.[A-Za-z_]\w*\s*=\s*", line_text)
    ):
        return (
            "control_flow_or_imperative_syntax",
            "medium",
            ["requires_sysml_action_rewrite"],
        )

    if re.match(
        r"^(?:derive|unit|include\s+use\s+case|rep\b|comment\b|@|payload\b)", line_text
    ) or ("expecting RULE_REGULAR_COMMENT" in msg):
        return (
            "construct_clause_or_keyword_form",
            "medium",
            ["multi_token_syntax_rewrite"],
        )

    if re.search(r"\bpart\s+(?::>>\s+)?objective\b", line_text) or (
        "mismatched input ':>>'" in msg
    ):
        return (
            "redefinition_or_modifier_placement",
            "medium",
            ["requires_declaration_header_rewrite"],
        )

    return "unknown_syntax", "low", ["unclassified_syntax_pattern"]


def _locate_enclosing_declaration(
    source: str,
    diag: SysMLDiagnostic,
    *,
    all_spans: list[Any] | None = None,
    unique_non_pkg: set[str] | None = None,
    unique_pkgs: set[str] | None = None,
    pkg_stmts: list[dict[str, Any]] | None = None,
    pkg_imports: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, Any] | None, list[str]]:
    """Map a diagnostic offset to its enclosing block or package statement."""
    if all_spans is None:
        all_spans = scan_sysml_blocks(source)
    if unique_non_pkg is None:
        non_pkg_counts = Counter(
            s.qualified_name for s in all_spans if s.kind != "Package" and s.is_block
        )
        unique_non_pkg = {q for q, c in non_pkg_counts.items() if c == 1}
    if unique_pkgs is None:
        pkg_counts = Counter(
            s.qualified_name for s in all_spans if s.kind == "Package" and s.is_block
        )
        unique_pkgs = {q for q, c in pkg_counts.items() if c == 1}

    bq, pq, in_dup = map_diagnostic_scopes(
        source, diag, all_spans, unique_non_pkg, unique_pkgs
    )
    if bq:
        sp = next(s for s in all_spans if s.qualified_name == bq and s.is_block)
        return {
            "qualified_name": bq,
            "kind": sp.kind,
            "start_line": sp.start_line,
            "end_line": sp.end_line,
            "start_offset": sp.start_offset,
            "end_offset": sp.end_offset,
            "granularity": "block",
        }, []

    char_off = utf16_to_char_offset(
        source, diag.offset if isinstance(diag.offset, int) else None
    )
    if char_off is not None:
        stmts = (
            pkg_stmts
            if pkg_stmts is not None
            else scan_package_top_level_statements(source)
        )
        for st in stmts:
            if st["start_offset"] <= char_off < st["end_offset"]:
                return {
                    "qualified_name": st["qualified_name"],
                    "kind": st["kind"],
                    "start_line": st["start_line"],
                    "end_line": st["end_line"],
                    "start_offset": st["start_offset"],
                    "end_offset": st["end_offset"],
                    "granularity": "package_statement",
                }, []
        imps = (
            pkg_imports
            if pkg_imports is not None
            else scan_package_import_statements(source)
        )
        for imp in imps:
            if imp["start_offset"] <= char_off < imp["end_offset"]:
                return {
                    "qualified_name": imp["qualified_name"],
                    "kind": "ImportStatement",
                    "start_line": imp["start_line"],
                    "end_line": imp["end_line"],
                    "start_offset": imp["start_offset"],
                    "end_offset": imp["end_offset"],
                    "granularity": "import_statement",
                }, []

    unknowns = []
    if in_dup:
        unknowns.append("error_in_duplicate_block")
    elif pq:
        # Brace recovery fallback: still identify package owner
        sp = next(s for s in all_spans if s.qualified_name == pq and s.is_block)
        unknowns.append("package_level_or_unbalanced_declaration")
        return {
            "qualified_name": pq,
            "kind": sp.kind,
            "start_line": sp.start_line,
            "end_line": sp.end_line,
            "start_offset": sp.start_offset,
            "end_offset": sp.end_offset,
            "granularity": "package_fallback",
        }, unknowns
    else:
        unknowns.append("unlocatable_syntax_declaration")
    return None, unknowns


def analyze_syntax_blockers(
    source: str, val_result: SysMLValidationResult
) -> dict[str, Any]:
    """Analyze syntax blockers from the first reliable syntax anchor."""
    errors = _diag_list(val_result)
    syntax_errs = sorted(
        [d for d in errors if d.kind == "syntax"],
        key=lambda d: (
            d.offset if isinstance(d.offset, int) else 10**9,
            d.line if isinstance(d.line, int) else 10**9,
            d.column if isinstance(d.column, int) else 10**9,
        ),
    )
    if not syntax_errs:
        return {"has_syntax_errors": False, "groups": []}

    first = syntax_errs[0]
    first_off = first.offset if isinstance(first.offset, int) else -1
    secondary = [d for d in errors if d.kind != "syntax"]
    secondary_after = [
        d
        for d in secondary
        if isinstance(d.offset, int) and first_off >= 0 and d.offset >= first_off
    ]

    all_spans = scan_sysml_blocks(source)
    non_pkg_counts = Counter(
        s.qualified_name for s in all_spans if s.kind != "Package" and s.is_block
    )
    unique_non_pkg = {q for q, c in non_pkg_counts.items() if c == 1}
    pkg_counts = Counter(
        s.qualified_name for s in all_spans if s.kind == "Package" and s.is_block
    )
    unique_pkgs = {q for q, c in pkg_counts.items() if c == 1}
    pkg_stmts = scan_package_top_level_statements(source)
    pkg_imports = scan_package_import_statements(source)
    loc_kw = {
        "all_spans": all_spans,
        "unique_non_pkg": unique_non_pkg,
        "unique_pkgs": unique_pkgs,
        "pkg_stmts": pkg_stmts,
        "pkg_imports": pkg_imports,
    }

    groups_map: dict[tuple[str, str], dict[str, Any]] = {}
    all_unknowns: list[str] = []
    affected_decls: dict[str, dict[str, Any]] = {}

    for d in syntax_errs:
        hyp, conf, hyp_unknowns = _classify_syntax_error(source, d)
        decl, loc_unknowns = _locate_enclosing_declaration(source, d, **loc_kw)
        decl_key = decl["qualified_name"] if decl else "<unlocated>"
        if decl:
            affected_decls[decl_key] = decl
        gkey = (hyp, decl_key)
        grp = groups_map.setdefault(
            gkey,
            {
                "group_type": "syntax",
                "hypothesis": hyp,
                "confidence": conf,
                "affected_declaration": decl_key,
                "granularity": decl["granularity"] if decl else "unknown",
                "affected_references": [],
                "unknowns": sorted(set(hyp_unknowns + loc_unknowns)),
            },
        )
        grp["affected_references"].append(
            {
                "line": d.line,
                "column": d.column,
                "offset": d.offset,
                "length": d.length,
                "message": d.message,
            }
        )
        all_unknowns.extend(hyp_unknowns + loc_unknowns)

    first_hyp, first_conf, first_unk = _classify_syntax_error(source, first)
    first_decl, first_loc_unk = _locate_enclosing_declaration(source, first, **loc_kw)
    healthy_siblings = _healthy_balanced_siblings(source, val_result)
    spans_by_q = {
        s.qualified_name: s for s in all_spans if s.kind != "Package" and s.is_block
    }
    protected_hashes = {
        q: _sha256(spans_by_q[q].slice_text(source))
        for q in healthy_siblings
        if q in spans_by_q
    }

    return {
        "has_syntax_errors": True,
        "syntax_error_count": len(syntax_errs),
        "suppressed_secondary_error_count": len(secondary),
        "secondary_at_or_after_first_syntax": len(secondary_after),
        "first_anchor": {
            "line": first.line,
            "column": first.column,
            "offset": first.offset,
            "length": first.length,
            "message": first.message,
            "hypothesis": first_hyp,
            "confidence": first_conf,
            "affected_declaration": first_decl,
            "unknowns": sorted(set(first_unk + first_loc_unk)),
        },
        "groups": list(groups_map.values()),
        "local_scope_prototype": {
            "scope_status": (
                "localized_declaration"
                if first_decl
                and first_decl["granularity"]
                in {"block", "package_statement", "import_statement"}
                else "package_or_unlocatable"
            ),
            "affected_declarations": sorted(affected_decls),
            "protected_healthy_siblings": healthy_siblings,
            "protected_hashes": protected_hashes,
        },
        "unknowns": sorted(set(all_unknowns)),
    }


def _extract_declared_packages_and_imports(
    source: str,
) -> tuple[dict[str, dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    spans = scan_sysml_blocks(source)
    pkg_spans = {
        s.qualified_name: {
            "qualified_name": s.qualified_name,
            "name": s.name,
            "start_offset": s.start_offset,
            "end_offset": s.end_offset,
            "start_line": s.start_line,
            "end_line": s.end_line,
        }
        for s in spans
        if s.kind == "Package" and s.is_block
    }
    imports_by_pkg: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for imp in scan_package_import_statements(source):
        imports_by_pkg[imp["package_qname"]].append(imp)
    return pkg_spans, dict(imports_by_pkg)


def _owning_package_of_entity(
    ent: dict[str, Any], ent_by_id: dict[str, dict[str, Any]]
) -> str | None:
    cur = ent
    seen = set()
    while cur and cur.get("id") not in seen:
        seen.add(cur.get("id"))
        if cur.get("kind") == "Package":
            return cur.get("qualified_name")
        cur = ent_by_id.get(cur.get("owner_id"))
    return None


def analyze_semantic_dependencies(
    source: str,
    val_result: SysMLValidationResult,
    *,
    include_m4_baseline: bool = True,
) -> dict[str, Any]:
    """Reconstruct declaration/dependency graph and group semantic root causes."""
    errors = _diag_list(val_result)
    if any(d.kind == "syntax" for d in errors):
        return {"syntax_clean": False, "groups": []}

    graph = val_result.semantic_model or val_result.partial_model
    entities = (graph or {}).get("entities") or []
    relations = (graph or {}).get("relations") or []
    ent_by_id = {e["id"]: e for e in entities if e.get("id")}
    decls_by_leaf: dict[str, list[dict[str, Any]]] = defaultdict(list)
    decls_by_qname: dict[str, dict[str, Any]] = {}
    for e in entities:
        qn = e.get("qualified_name")
        nm = e.get("name")
        if qn:
            decls_by_qname[qn] = e
        if nm and e["kind"] not in {
            "Namespace",
            "NamespaceImport",
            "MembershipImport",
            "Comment",
            "Documentation",
        }:
            decls_by_leaf[nm].append(e)

    # Build relation dependency index from Pilot graph
    dep_edges: dict[str, set[str]] = defaultdict(set)
    rel_counts: Counter[str] = Counter()
    for rel in relations:
        rk = rel.get("kind")
        if rk not in _REL_KINDS:
            continue
        rel_counts[rk] += 1
        src = ent_by_id.get((rel.get("source") or {}).get("id"))
        tgt = ent_by_id.get((rel.get("target") or {}).get("id"))
        if src and tgt and src.get("qualified_name") and tgt.get("qualified_name"):
            dep_edges[src["qualified_name"]].add(tgt["qualified_name"])

    all_spans = scan_sysml_blocks(source)
    non_pkg_counts = Counter(
        s.qualified_name for s in all_spans if s.kind != "Package" and s.is_block
    )
    unique_non_pkg = {q for q, c in non_pkg_counts.items() if c == 1}
    pkg_slots = find_package_import_slots(source)
    unique_pkgs = set(pkg_slots)
    pkg_spans, imports_by_pkg = _extract_declared_packages_and_imports(source)
    pkg_stmts = scan_package_top_level_statements(source)
    pkg_imports = scan_package_import_statements(source)
    loc_kw = {
        "all_spans": all_spans,
        "unique_non_pkg": unique_non_pkg,
        "unique_pkgs": unique_pkgs,
        "pkg_stmts": pkg_stmts,
        "pkg_imports": pkg_imports,
    }

    # Group semantic diagnostics by root cause
    ref_groups: dict[tuple[str | None, str, str], dict[str, Any]] = {}
    non_ref_groups: dict[tuple[str, str], dict[str, Any]] = {}
    related_decls: set[str] = set()
    errored_decls: set[str] = set()
    authorized_import_pkgs: set[str] = set()
    all_unknowns: list[str] = []

    for d in errors:
        bq, pq, in_dup = map_diagnostic_scopes(
            source, d, all_spans, unique_non_pkg, unique_pkgs
        )
        loc_decl, loc_unk = _locate_enclosing_declaration(source, d, **loc_kw)
        decl_q = bq or (loc_decl["qualified_name"] if loc_decl else None)
        if decl_q:
            errored_decls.add(decl_q)
        if in_dup:
            all_unknowns.append("error_in_duplicate_block")
        all_unknowns.extend(loc_unk)

        m = _UNRESOLVED_RE.search(d.message)
        if m:
            meta, raw_sym = m.group("meta"), m.group("sym")
            norm_sym = re.sub(r"\s*::\s*", "::", raw_sym.strip())
            gkey = (pq, meta, norm_sym)
            if gkey not in ref_groups:
                hyp, conf, details, rels, unks = _diagnose_unresolved_reference(
                    meta=meta,
                    symbol=norm_sym,
                    owning_pkg=pq,
                    enclosing_block=bq,
                    decls_by_leaf=decls_by_leaf,
                    decls_by_qname=decls_by_qname,
                    ent_by_id=ent_by_id,
                    pkg_spans=pkg_spans,
                )
                ref_groups[gkey] = {
                    "group_type": "reference_resolution",
                    "metaclass": meta,
                    "symbol": norm_sym,
                    "owning_package": pq,
                    "hypothesis": hyp,
                    "confidence": conf,
                    "details": details,
                    "related_declarations": sorted(rels),
                    "affected_references": [],
                    "unknowns": sorted(set(unks)),
                }
                related_decls.update(rels)
                all_unknowns.extend(unks)
                if (
                    hyp
                    in {
                        "missing_stdlib_import",
                        "missing_sibling_package_import",
                        "broken_import_membership_remap",
                        "broken_import_namespace",
                    }
                    and pq
                ):
                    authorized_import_pkgs.add(pq)
            ref_groups[gkey]["affected_references"].append(
                {
                    "line": d.line,
                    "column": d.column,
                    "offset": d.offset,
                    "length": d.length,
                    "declaration": decl_q,
                    "message": d.message,
                }
            )
        else:
            code = d.code or "UNKNOWN_SEMANTIC"
            # Catch Pilot `validateSubsettingFeaturingTypes` ("use dot notation for nesting")
            span = _utf16_slice(source, d.offset, d.length)
            frag = source[span[0] : span[1]] if span else ""
            if (
                code == "validateSubsettingFeaturingTypes"
                and "use dot notation" in d.message.lower()
                and "::" in frag
            ):
                norm_sym = re.sub(r"\s*::\s*", "::", frag.strip())
                parts = norm_sym.split("::")
                if len(parts) == 2:
                    gkey = (pq, "Feature", norm_sym)
                    if gkey not in ref_groups:
                        ref_groups[gkey] = {
                            "group_type": "reference_resolution",
                            "metaclass": "Feature",
                            "symbol": norm_sym,
                            "owning_package": pq,
                            "hypothesis": "qualified_separator_instead_of_feature_chain",
                            "confidence": "high",
                            "details": {
                                "head": parts[0],
                                "tail": parts[1],
                                "candidate_chain": f"{parts[0]}.{parts[1]}",
                                "source_code": code,
                            },
                            "related_declarations": [],
                            "affected_references": [],
                            "unknowns": [],
                        }
                    ref_groups[gkey]["affected_references"].append(
                        {
                            "line": d.line,
                            "column": d.column,
                            "offset": d.offset,
                            "length": d.length,
                            "declaration": decl_q,
                            "message": d.message,
                        }
                    )
                    continue
            gkey = (code, decl_q or "<unlocated>")
            grp = non_ref_groups.setdefault(
                gkey,
                {
                    "group_type": "semantic_validation",
                    "code": code,
                    "affected_declaration": decl_q or "<unlocated>",
                    "hypothesis": f"validation_rule:{code}",
                    "confidence": "medium" if decl_q else "low",
                    "related_declarations": sorted(
                        dep_edges.get(decl_q, set()) & unique_non_pkg
                    )
                    if decl_q
                    else [],
                    "affected_references": [],
                    "unknowns": [] if decl_q else ["unlocatable_semantic_declaration"],
                },
            )
            related_decls.update(grp["related_declarations"])
            grp["affected_references"].append(
                {
                    "line": d.line,
                    "column": d.column,
                    "offset": d.offset,
                    "length": d.length,
                    "message": d.message,
                }
            )

    m4_plan = None
    if include_m4_baseline:
        from research.thesis_agent.config import ThesisAgentConfig

        m4_plan = build_authorization_plan(
            source=source,
            val_result=val_result,
            config=ThesisAgentConfig.from_ablation("controlled_v2_unclustered"),
        )

    def _enclosing_unique_block(qname: str) -> str | None:
        cur = qname
        while cur:
            if cur in unique_non_pkg:
                return cur
            if "::" not in cur:
                return None
            cur = cur.rsplit("::", 1)[0]
        return None

    # Map related_declarations up to nearest enclosing unique block qname
    related_blocks = sorted(
        {
            blk
            for q in related_decls
            if (blk := _enclosing_unique_block(q)) is not None
            and blk not in errored_decls
        }
    )
    errored_blocks = sorted(q for q in errored_decls if q in unique_non_pkg)
    authorized_blocks = sorted(set(errored_blocks) | set(related_blocks))
    protected_blocks = sorted(unique_non_pkg - set(authorized_blocks))
    spans_by_q = {
        s.qualified_name: s
        for s in all_spans
        if s.kind != "Package" and s.is_block and s.qualified_name in unique_non_pkg
    }
    protected_hashes = {
        q: _sha256(spans_by_q[q].slice_text(source)) for q in protected_blocks
    }

    return {
        "syntax_clean": True,
        "graph_available": bool(entities),
        "dependency_summary": {
            "entities": len(entities),
            "packages": sorted(pkg_spans),
            "imports_per_package": {k: len(v) for k, v in imports_by_pkg.items()},
            "relation_counts": dict(rel_counts),
        },
        "groups": [*ref_groups.values(), *non_ref_groups.values()],
        "reference_group_count": len(ref_groups),
        "non_reference_group_count": len(non_ref_groups),
        "minimal_authorization_plan": {
            "errored_declarations": sorted(errored_decls),
            "errored_blocks": errored_blocks,
            "dependency_related_blocks": related_blocks,
            "authorized_blocks": authorized_blocks,
            "authorized_import_packages": sorted(authorized_import_pkgs),
            "protected_blocks": protected_blocks,
            "protected_hashes": protected_hashes,
            "protected_block_ratio": (
                round(len(protected_blocks) / len(unique_non_pkg), 4)
                if unique_non_pkg
                else 0.0
            ),
            "m4_baseline_status": m4_plan["plan_status"] if m4_plan else None,
            "m4_baseline_allowed_count": (
                len(m4_plan["allowed_blocks"]) if m4_plan else None
            ),
            "m4_baseline_protected_count": (
                len(m4_plan["locked_blocks"]) if m4_plan else None
            ),
        },
        "unknowns": sorted(set(all_unknowns)),
    }


def _diagnose_unresolved_reference(
    *,
    meta: str,
    symbol: str,
    owning_pkg: str | None,
    enclosing_block: str | None,
    decls_by_leaf: dict[str, list[dict[str, Any]]],
    decls_by_qname: dict[str, dict[str, Any]],
    ent_by_id: dict[str, dict[str, Any]],
    pkg_spans: dict[str, dict[str, Any]],
) -> tuple[str, str, dict[str, Any], set[str], list[str]]:
    """Derive a structured root-cause hypothesis for an unresolved reference."""
    related: set[str] = set()
    unknowns: list[str] = []
    parts = [p for p in symbol.split("::") if p]
    leaf = parts[-1] if parts else symbol

    # 1. Broken import namespace or membership
    if meta == "Namespace":
        idx = stdlib_index()
        if leaf in idx["packages"]:
            return (
                "broken_import_namespace",
                "medium",
                {"namespace": symbol},
                related,
                ["namespace_already_in_stdlib_check_scope"],
            )
        return (
            "broken_import_namespace",
            "high",
            {"namespace": symbol, "exists_in_stdlib": False},
            related,
            ["no_unique_stdlib_namespace_replacement"],
        )

    if meta == "Membership":
        lib, cands = _lookup_stdlib_unique(leaf)
        if lib:
            return (
                "broken_import_membership_remap",
                "high",
                {"original": symbol, "candidate_import": f"{lib}::{leaf}"},
                related,
                [],
            )
        return (
            "broken_import_membership",
            "low",
            {"original": symbol, "stdlib_candidates": cands},
            related,
            ["ambiguous_or_unknown_import_member"],
        )

    # 2. Doubled package prefix: e.g. Pkg::Pkg
    if len(parts) >= 2 and parts[0] == parts[1] and parts[0] in pkg_spans:
        return (
            "doubled_package_prefix",
            "high",
            {"symbol": symbol, "package": parts[0]},
            related,
            ["requires_target_disambiguation"],
        )

    # 3. `a::b` separator used where `a` is an in-scope feature/part/end (should be `a.b`)
    if meta == "Feature" and len(parts) == 2:
        head, tail = parts
        head_hits = [
            e
            for e in decls_by_leaf.get(head, [])
            if e["kind"] != "Package"
            and (
                (
                    enclosing_block
                    and (e.get("qualified_name") or "").startswith(
                        enclosing_block + "::"
                    )
                )
                or (
                    owning_pkg and _owning_package_of_entity(e, ent_by_id) == owning_pkg
                )
            )
        ]
        if head_hits and head not in pkg_spans:
            for e in head_hits:
                if e.get("qualified_name"):
                    related.add(e["qualified_name"])
            return (
                "qualified_separator_instead_of_feature_chain",
                "high",
                {"head": head, "tail": tail, "candidate_chain": f"{head}.{tail}"},
                related,
                [],
            )

    # 4. Unique declaration in a sibling package inside the same file
    file_hits = decls_by_leaf.get(leaf, [])
    if len(parts) == 1 and owning_pkg:
        sibling_defs = [
            e
            for e in file_hits
            if _owning_package_of_entity(e, ent_by_id) not in {None, owning_pkg}
            and (
                (meta in {"Type", "Classifier"} and e["kind"].endswith("Definition"))
                or (meta == "Element")
                or (
                    meta == "Feature"
                    and (e["kind"].endswith("Usage") or e["kind"] == "Feature")
                )
            )
        ]
        # Prefer direct package members in sibling packages
        sibling_top = [
            e
            for e in sibling_defs
            if ent_by_id.get(e.get("owner_id"), {}).get("kind") == "Package"
        ]
        if len(sibling_top) == 1:
            tgt = sibling_top[0]
            tgt_pkg = _owning_package_of_entity(tgt, ent_by_id)
            if tgt.get("qualified_name"):
                related.add(tgt["qualified_name"])
            return (
                "missing_sibling_package_import",
                "high",
                {
                    "target_qname": tgt.get("qualified_name"),
                    "candidate_import": f"{tgt_pkg}::{leaf}",
                },
                related,
                [],
            )

    # 5. Feature reference actually names a Definition declared in the file
    if meta == "Feature" and len(parts) == 1:
        def_hits = [e for e in file_hits if e["kind"].endswith("Definition")]
        usage_hits = [
            e
            for e in file_hits
            if e["kind"].endswith("Usage")
            and owning_pkg
            and _owning_package_of_entity(e, ent_by_id) == owning_pkg
        ]
        if def_hits and not usage_hits:
            for e in def_hits:
                if e.get("qualified_name"):
                    related.add(e["qualified_name"])
            return (
                "definition_referenced_as_feature",
                "high" if len(def_hits) == 1 else "medium",
                {"definition_targets": [e.get("qualified_name") for e in def_hits]},
                related,
                [] if len(def_hits) == 1 else ["multiple_definition_matches"],
            )

    # 6. Unique symbol in pinned Pilot 0.63.1 standard library
    if not file_hits:
        query_sym = parts[0] if (meta == "Element" and len(parts) == 2) else leaf
        lib, cands = _lookup_stdlib_unique(query_sym)
        if lib:
            return (
                "missing_stdlib_import",
                "high",
                {"symbol": query_sym, "candidate_import": f"{lib}::{query_sym}"},
                related,
                [],
            )
        if cands:
            unknowns.append("ambiguous_stdlib_symbol")
            return (
                "ambiguous_stdlib_import",
                "low",
                {"symbol": query_sym, "stdlib_candidates": cands},
                related,
                unknowns,
            )

    # 7. Exists elsewhere in the file (wrong scope / receiver / unexported member)
    if file_hits:
        owners = sorted(
            {
                ent_by_id.get(e.get("owner_id"), {}).get("qualified_name")
                or e.get("qualified_name")
                for e in file_hits
                if e.get("qualified_name")
            }
        )
        related.update(owners[:5])
        if len(owners) > 1:
            unknowns.append("multiple_cross_scope_declarations")
        return (
            "out_of_scope_or_receiver_mismatch",
            "medium" if len(owners) == 1 else "low",
            {"candidate_owners": owners[:5]},
            related,
            unknowns,
        )

    # 8. Truly undeclared symbol -> abstain
    unknowns.append("undeclared_symbol")
    return "unknown_reference", "low", {"symbol": symbol}, related, unknowns


def propose_syntax_unblock(
    source: str, val_result: SysMLValidationResult
) -> tuple[str, list[dict[str, Any]]] | None:
    """Propose strictly unique, UTF-16-anchored syntax unblock edits (zero guessing)."""
    errors = _diag_list(val_result)
    syntax_errs = sorted(
        [d for d in errors if d.kind == "syntax"],
        key=lambda d: (
            d.offset if isinstance(d.offset, int) else 10**9,
            d.line if isinstance(d.line, int) else 10**9,
        ),
    )
    if not syntax_errs:
        return None

    # Only act on high-confidence localized syntax anchors; never overlap edits
    edits: list[tuple[int, int, str, dict[str, Any]]] = []
    used_ranges: list[tuple[int, int]] = []

    def _overlaps(s: int, e: int) -> bool:
        return any(not (e <= rs or s >= re_) for rs, re_ in used_ranges)

    lines_starts = [0]
    for line in source.splitlines(keepends=True):
        lines_starts.append(lines_starts[-1] + len(line))

    for d in syntax_errs:
        hyp, conf, _ = _classify_syntax_error(source, d)
        if conf != "high":
            continue
        span = _utf16_slice(source, d.offset, d.length)
        if not span:
            continue
        s, e = span
        tok = source[s:e]

        if hyp == "binding_to_instead_of_equals" and tok == "to":
            if not _overlaps(s, e):
                used_ranges.append((s, e))
                edits.append(
                    (
                        s,
                        e,
                        "=",
                        {
                            "operation": hyp,
                            "line": d.line,
                            "before": "to",
                            "after": "=",
                        },
                    )
                )
        elif hyp == "kerml_keyword_mismatch" and tok == "def":
            # Locate `assoc` or `datatype` immediately preceding `def`
            prefix = source[max(0, s - 24) : s]
            m = re.search(r"\b(assoc|datatype)(\s+)$", prefix)
            if m:
                kw = m.group(1)
                rep_kw = "connection" if kw == "assoc" else "attribute"
                ks = s - len(m.group(0))
                ke = ks + len(kw)
                if not _overlaps(ks, ke):
                    used_ranges.append((ks, ke))
                    edits.append(
                        (
                            ks,
                            ke,
                            rep_kw,
                            {
                                "operation": hyp,
                                "line": d.line,
                                "before": f"{kw} def",
                                "after": f"{rep_kw} def",
                            },
                        )
                    )
        elif hyp == "reserved_keyword_as_identifier":
            m_in = _NO_VIABLE_INPUT_RE.search(d.message)
            bad_tok = m_in.group(1) if m_in else tok
            if bad_tok in _SYSML_RESERVED_IDENT:
                window = source[s : min(len(source), e + len(bad_tok) + 16)]
                m_attr = re.match(
                    rf"(attribute\s+)({re.escape(bad_tok)})(\s*:)", window
                )
                if m_attr:
                    ks = s + len(m_attr.group(1))
                    ke = ks + len(bad_tok)
                elif tok == bad_tok:
                    ks, ke = s, e
                else:
                    ks = ke = -1
                if ks >= 0 and not _overlaps(ks, ke):
                    used_ranges.append((ks, ke))
                    edits.append(
                        (
                            ks,
                            ke,
                            f"'{bad_tok}'",
                            {
                                "operation": hyp,
                                "line": d.line,
                                "before": bad_tok,
                                "after": f"'{bad_tok}'",
                            },
                        )
                    )
        elif hyp == "parallel_state_modifier_order" and tok == "parallel":
            # Rewrite `parallel state <name>` -> `state <name> parallel`
            tail = source[s : min(len(source), s + 80)]
            m = re.match(r"parallel(\s+state\s+[A-Za-z_]\w*)", tail)
            if m:
                ms, me = s, s + len(m.group(0))
                rep = f"{m.group(1).lstrip()} parallel"
                if not _overlaps(ms, me):
                    used_ranges.append((ms, me))
                    edits.append(
                        (
                            ms,
                            me,
                            rep,
                            {
                                "operation": hyp,
                                "line": d.line,
                                "before": m.group(0),
                                "after": rep,
                            },
                        )
                    )
        elif (
            hyp == "stray_semicolon_after_brace" and tok == ";" and not _overlaps(s, e)
        ):
            used_ranges.append((s, e))
            edits.append(
                (
                    s,
                    e,
                    "",
                    {"operation": hyp, "line": d.line, "before": ";", "after": ""},
                )
            )

    if not edits:
        return None
    out = source
    ops = []
    for s, e, rep, meta in sorted(edits, key=lambda x: x[0], reverse=True):
        out = out[:s] + rep + out[e:]
        ops.append(meta)
    ops.reverse()
    return out, ops


def propose_reference_unblock(
    source: str, val_result: SysMLValidationResult
) -> list[tuple[str, dict[str, Any]]]:
    """Propose atomic, rollback-testable deterministic probes for syntax-clean reference errors.

    Returns a list of independent single-hypothesis `(candidate_source, op_meta)` proposals
    so each can be individually Pilot-verified and rolled back on any regression.
    """
    analysis = analyze_semantic_dependencies(source, val_result)
    if not analysis.get("syntax_clean"):
        return []

    pkg_slots = find_package_import_slots(source)
    pkg_imports = scan_package_import_statements(source)
    clean_src = _strip_comments_and_strings(source, mask_single_quotes=True)
    proposals: list[tuple[str, dict[str, Any]]] = []
    seen_imports: set[tuple[str, str]] = set()

    for grp in analysis["groups"]:
        if grp["group_type"] != "reference_resolution" or grp["confidence"] != "high":
            continue
        hyp = grp["hypothesis"]
        pq = grp.get("owning_package")

        if hyp in {"missing_sibling_package_import", "missing_stdlib_import"}:
            cand_imp = grp["details"].get("candidate_import")
            if not pq or pq not in pkg_slots or not cand_imp:
                continue
            if (pq, cand_imp) in seen_imports:
                continue
            if re.search(rf"\bimport\s+{re.escape(cand_imp)}\s*;", clean_src):
                continue
            seen_imports.add((pq, cand_imp))
            slot = pkg_slots[pq]
            insert_line = f"\n    private import {cand_imp};"
            new_src = source[:slot] + insert_line + source[slot:]
            proposals.append(
                (
                    new_src,
                    {
                        "operation": hyp,
                        "package": pq,
                        "import": cand_imp,
                        "symbol": grp["symbol"],
                    },
                )
            )

        elif hyp == "broken_import_membership_remap":
            orig = grp["details"].get("original")
            cand_imp = grp["details"].get("candidate_import")
            if not orig or not cand_imp:
                continue
            for ref in grp["affected_references"]:
                char_off = utf16_to_char_offset(source, ref.get("offset"))
                if char_off is None:
                    continue
                hit_imp = next(
                    (
                        imp
                        for imp in pkg_imports
                        if imp["start_offset"] <= char_off < imp["end_offset"]
                    ),
                    None,
                )
                if not hit_imp:
                    continue
                stmt = source[hit_imp["start_offset"] : hit_imp["end_offset"]]
                if orig in stmt:
                    replaced = stmt.replace(orig, cand_imp, 1)
                    new_src = (
                        source[: hit_imp["start_offset"]]
                        + replaced
                        + source[hit_imp["end_offset"] :]
                    )
                    proposals.append(
                        (
                            new_src,
                            {
                                "operation": hyp,
                                "line": ref.get("line"),
                                "before": orig,
                                "after": cand_imp,
                            },
                        )
                    )
                    break

        elif hyp == "qualified_separator_instead_of_feature_chain":
            head = grp["details"].get("head")
            tail = grp["details"].get("tail")
            if not head or not tail:
                continue
            edits: list[tuple[int, int, str]] = []
            for ref in grp["affected_references"]:
                span = _utf16_slice(source, ref.get("offset"), ref.get("length"))
                if not span:
                    continue
                s, e = span
                frag = source[s:e]
                if re.fullmatch(rf"{re.escape(head)}\s*::\s*{re.escape(tail)}", frag):
                    edits.append((s, e, f"{head}.{tail}"))
            if edits:
                new_src = source
                for s, e, rep in sorted(edits, key=lambda x: x[0], reverse=True):
                    new_src = new_src[:s] + rep + new_src[e:]
                proposals.append(
                    (
                        new_src,
                        {
                            "operation": hyp,
                            "symbol": grp["symbol"],
                            "replacement": f"{head}.{tail}",
                            "sites": len(edits),
                        },
                    )
                )

    return proposals
