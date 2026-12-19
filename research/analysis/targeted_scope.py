"""Conservative development-only extensions to a frozen whole-file permission plan."""

from __future__ import annotations

import re
from dataclasses import dataclass
from types import SimpleNamespace

from sysml_workspace.parser.ast_blocks import scan_sysml_blocks

from research.analysis.definition_origin import alias_probe, check_origins
from research.thesis_agent.patch_engine import (
    _strip_comments_and_strings,
    verify_candidate_boundaries,
)
from research.thesis_agent.semantic_checks import (
    evaluate_semantic_specs,
    extract_semantic_specs,
)


@dataclass(frozen=True)
class Slot:
    owner: str
    leaf: str
    item: str
    definition: str
    spec: dict
    insertion: str
    original: str

    def insert(self, source):
        hits = [s for s in scan_sysml_blocks(source) if s.qualified_name == self.owner]
        if len(hits) != 1 or hits[0].slice_text(source) != self.original:
            return None
        pos = hits[0].start_offset + self.original.index("{") + 1
        return source[:pos] + self.insertion + source[pos:]

    def permits(self, src, candidate, plan):
        # Undo the ONLY new splice and ask the old verifier for a byte-level proof.
        hits = [
            s for s in scan_sysml_blocks(candidate) if s.qualified_name == self.owner
        ]
        if len(hits) != 1:
            return False
        hit = hits[0]
        pos = hit.start_offset + self.original.index("{") + 1
        if not candidate.startswith(self.insertion, pos):
            return False
        restored = candidate[:pos] + candidate[pos + len(self.insertion) :]
        return (
            self.insert(restored) == candidate
            and plan.get("scope_enforced")
            and self.owner in plan["locked_blocks"]
            and verify_candidate_boundaries(src, restored, plan)[0]
        )

    def restore(self, candidate):
        """Test only one unambiguous truncation of an existing directed flow."""
        start, end = self.spec["endpoints"]
        short = end.rsplit(".", 1)[0]
        code = _strip_comments_and_strings(candidate)
        pattern = (
            r"\bflow\b[^;{}]*?\bfrom\s+"
            + re.escape(start)
            + r"\s+to\s+(?P<dst>"
            + re.escape(short)
            + r")\s*;"
        )
        hits = list(re.finditer(pattern, code))
        if len(hits) != 1 or re.search(r"\bto\s+" + re.escape(end) + r"\s*;", code):
            return None
        hit = hits[0]
        blocks = [
            s
            for s in scan_sysml_blocks(candidate)
            if s.is_block and s.start_offset < hit.start() < s.end_offset
        ]
        if (
            not blocks
            or max(blocks, key=lambda b: b.depth).qualified_name != self.flow_owner
        ):
            return None
        pos = hit.end("dst")
        return candidate[:pos] + "." + self.leaf + candidate[pos:]

    @property
    def flow_owner(self):
        return self.owner.rsplit("::", self.spec["endpoints"][1].count("."))[0]

    def verify(self, source, result):
        if not result.valid:
            return "unknown"
        state = SimpleNamespace(
            valid=True, source=source, semantic_model=result.semantic_model
        )
        report = evaluate_semantic_specs([self.spec], state)
        if not report["complete"]:
            return "unknown"
        check = report["results"][0]
        if check["status"] != "satisfied":
            return check["status"]
        witness = check["witness"]
        if witness["kind"] != self.spec["kind"] or witness["owner"] != self.flow_owner:
            return "different"
        target = self.owner + "::" + self.leaf
        graph = result.semantic_model
        origin = check_origins(graph, {target: self.definition})[0]["status"]
        if origin != "match":
            return origin
        ent = next(e for e in graph["entities"] if e.get("qualified_name") == target)
        if ent.get("direction") != "in" or ent["kind"] != "ItemUsage":
            return "different"
        # Require the actual target FlowEnd to redefine this item, not just a
        # declaration somewhere in the graph. Reject ambiguous same-line links.
        flows = [
            e
            for e in graph["entities"]
            if e["kind"] == witness["kind"]
            and (e.get("location") or {}).get("line") == witness["line"]
        ]
        if len(flows) != 1:
            return "unknown"
        ends = [
            e
            for e in graph["entities"]
            if e.get("owner_id") == flows[0]["id"] and e["kind"] == "FlowEnd"
        ]
        if len(ends) != 2:
            return "unknown"
        expected_start = (
            self.flow_owner + "::" + self.spec["endpoints"][0].replace(".", "::")
        )
        sources = [
            e["id"]
            for e in graph["entities"]
            if e.get("qualified_name") == expected_start
        ]
        children = {
            e["id"] for e in graph["entities"] if e.get("owner_id") == ends[0]["id"]
        }
        edges = [
            (r.get("target") or {}).get("id")
            for r in graph["relations"]
            if r["kind"] == "Redefinition"
            and (r.get("source") or {}).get("id") in children
        ]
        if len(sources) != 1 or edges != sources:
            return "unknown"
        children = {
            e["id"] for e in graph["entities"] if e.get("owner_id") == ends[1]["id"]
        }
        ids = [
            (r.get("target") or {}).get("id")
            for r in graph["relations"]
            if r["kind"] == "Redefinition"
            and (r.get("source") or {}).get("id") in children
        ]
        return "match" if ids == [ent["id"]] else "unknown"


def flow_slot(source, req, errors, plan):
    """A diagnostic on a required flow leaf, a unique locked action, one accepted type."""
    if not plan.get("scope_enforced") or plan.get("duplicate_blocks"):
        return None
    clean = _strip_comments_and_strings(source)
    spans = scan_sysml_blocks(source)
    found = []
    for spec in extract_semantic_specs(req):
        if spec.get("kind") != "FlowUsage":
            continue
        start, end = spec["endpoints"]
        if "." not in end:
            continue
        path, leaf = end.rsplit(".", 1)
        if not re.fullmatch(r"[A-Za-z_]\w*", leaf):
            continue
        pattern = (
            r"\bflow\b[^;{}]*?\bfrom\s+"
            + re.escape(start)
            + r"\s+to\s+"
            + re.escape(path)
            + r"\.(?P<leaf>"
            + re.escape(leaf)
            + r")\s*;"
        )
        flows = list(re.finditer(pattern, clean))
        if len(flows) != 1:
            continue
        flow = flows[0]
        if (
            clean.count("\n", 0, flow.start("leaf")) + 1,
            f"Couldn't resolve reference to Feature '{leaf}'.",
        ) not in errors:
            continue
        parents = [
            b
            for b in spans
            if b.is_block and b.start_offset < flow.start() < b.end_offset
        ]
        if not parents:
            continue
        parent = max(parents, key=lambda b: b.depth)
        if spec.get("scope") and parent.name != spec["scope"]:
            continue
        owner = parent.qualified_name + "::" + path.replace(".", "::")
        hits = [b for b in spans if b.qualified_name == owner]
        if (
            len(hits) != 1
            or owner not in plan["locked_blocks"]
            or parent.qualified_name not in plan["allowed_blocks"]
        ):
            continue
        b = hits[0]
        if b.kind != "ActionUsage" or not b.is_block:
            continue
        original = b.slice_text(source)
        # Restrict inference to a single, simple accept action.
        accept = re.fullmatch(
            r"action\s+\w+\s*\{\s*accept\s+([A-Za-z_]\w*)\s*;\s*\}", original
        )
        if not accept:
            continue
        item = accept[1]
        definitions = [s for s in spans if s.name == item]
        if len(definitions) != 1 or definitions[0].kind != "ItemDefinition":
            continue
        if any(s.qualified_name == owner + "::" + leaf for s in spans):
            continue
        spec = dict(spec)
        if re.search(
            r"\bsequential\s+flow\s+from\s+"
            + re.escape(start)
            + r"\s+to\s+"
            + re.escape(end)
            + r"\b",
            req,
            re.IGNORECASE,
        ):
            spec["kind"] = "SuccessionFlowUsage"
        found.append(
            Slot(
                owner,
                leaf,
                item,
                definitions[0].qualified_name,
                spec,
                "\n" + b.indent + "    in item " + leaf + " : " + item + ";",
                original,
            )
        )
    return found[0] if len(found) == 1 else None


def alias_edit(src, errors, plan):
    if not plan.get("scope_enforced"):
        return None
    missing = {
        m[1]
        for _, msg in errors
        if (m := re.fullmatch(r"Couldn't resolve reference to Type '([^']+)'\.", msg))
    }
    return alias_probe(src, missing)


def alias_proof(original, candidate):
    """Independently reverse a file-level alias and its single import substitution."""
    masks = _strip_comments_and_strings(candidate)
    hits = list(
        re.finditer(r"(?m)^alias (\w+Namespace) for (\w+);\n(?=package\s)", masks)
    )
    if len(hits) != 1:
        return False
    hit = hits[0]
    name, package = hit.groups()
    if name != package + "Namespace" or re.search(
        r"\b" + re.escape(name) + r"\b", original
    ):
        return False
    statement = f"private import {name}::*;"
    if masks.count(statement) != 1 or masks.index(statement) < hit.end():
        return False
    restored = candidate[: hit.start()] + candidate[hit.end() :]
    return restored.replace(statement, f"private import {package}::*;", 1) == original
