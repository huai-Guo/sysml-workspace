"""Offline diagnostic for same-name imports. No changes to runtime permissions."""

from __future__ import annotations

import re
from collections import Counter

from sysml_workspace.parser.ast_blocks import scan_sysml_blocks

from research.thesis_agent.patch_engine import scan_package_import_statements


def alias_probe(src: str, unresolved: set[str]) -> str | None:
    """Generate one candidate for a narrowly identifiable lexical collision.

    A hypothesis only. Compile and verify declarations independently. The new
    alias exists outside the regular writable intervals, so never auto-apply.
    """
    spans = scan_sysml_blocks(src)
    packages = {b.name: b for b in spans if b.kind == "Package" and b.depth == 0 and b.is_block}
    count = Counter(b.qualified_name for b in spans)
    edits = []
    for imp in scan_package_import_statements(src):
        found = re.fullmatch(r"private\s+import\s+([A-Za-z_]\w*)::\*;", imp["text"])
        if not found:
            continue
        library, owner = found[1], imp["package_qname"]
        if library == owner or library not in packages or owner not in packages:
            continue
        if count[library] != 1 or count[owner] != 1 or count[f"{owner}::{library}"] != 1:
            continue
        if not any(
            b.kind == "PartUsage" and b.parent_qualified_name == owner and b.name == library
            for b in spans
        ):
            continue
        exported = {
            b.name
            for b in spans
            if b.parent_qualified_name == library
            and b.kind.endswith("Definition")
            and count[b.qualified_name] == 1
        }
        if not unresolved or not unresolved.issubset(exported):
            continue
        alias = library + "Namespace"
        if re.search(r"\b" + re.escape(alias) + r"\b", src):
            continue
        pos = packages[owner].start_offset
        start, end = imp["start_offset"], imp["end_offset"]
        if not pos < start or src[start:end] != imp["text"]:
            continue
        edits.append(
            src[:pos]
            + f"alias {alias} for {library};\n"
            + src[pos:start]
            + f"private import {alias}::*;"
            + src[end:]
        )
    return edits[0] if len(edits) == 1 else None


def check_origins(graph, obligations):
    """Match explicit type edges to declarations in the same compiled graph.
    Missing/ambiguous evidence stays unknown. ID values are local to one graph.
    """
    entities = (graph or {}).get("entities", [])
    by_id = {e["id"]: e for e in entities if e.get("id")}
    rows = []
    for use, expected in obligations.items():
        hits = [e for e in entities if e.get("qualified_name") == use]
        actual = None
        if len(hits) == 1:
            refs = [t for t in hits[0].get("types", []) if not t.get("implied")]
            if len(refs) == 1:
                target = by_id.get(refs[0].get("id"), {})
                if target.get("kind", "").endswith("Definition"):
                    actual = target.get("qualified_name")
        rows.append(
            {
                "use": use,
                "expected": expected,
                "actual": actual,
                "status": "unknown"
                if not actual
                else ("match" if actual == expected else "different"),
            }
        )
    return rows
