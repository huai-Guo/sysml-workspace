"""Trajectory-local, read-only requirement and structure audit for controlled runs."""

from __future__ import annotations

import re
from dataclasses import dataclass
from hashlib import sha256
from types import SimpleNamespace

from research.thesis_agent.dependencies import (
    compare_limits,
    match_demands,
    trace_limits,
)
from research.thesis_agent.fidelity_graph import (
    COVERAGE,
    Facts,
    changes,
    markers,
    project,
)
from research.thesis_agent.retention import compare_projections, inspect_clauses


@dataclass
class Frame:
    source_hash: str
    stage: str
    clauses: dict
    facts: Facts | None
    tokens: dict
    limits: list | None

    def summary(self):
        return {
            "sha256": self.source_hash,
            "stage": self.stage,
            "facts": sum(map(len, self.facts.rows.values())) if self.facts else None,
            "unresolved": dict(self.facts.skipped) if self.facts else None,
            "projection_count": sum(
                row["projection"] != "unsupported" for row in self.clauses.values()
            ),
            "unverifiable_count": sum(
                row["status"] == "unverifiable" for row in self.clauses.values()
            ),
        }


def _check_predicates(clauses, facts):
    """A matching substring inside a comment, disjunction or negation is insufficient."""
    for row in clauses.values():
        if (
            row["projection"] != "constraint_inequality"
            or row["status"] == "unverifiable"
        ):
            continue
        check = row["checks"][0]
        left, right = check["left"], check["right"]
        op = check["op"]
        if op in {">", ">="}:
            left, right = right, left
            op = "<" if op == ">" else "<="
        matches = []
        for (family, scope, _), entries in facts.rows.items():
            if family != "constraint":
                continue
            for (role, tokens), line in entries:
                if role not in {"AssertConstraintUsage", "require"}:
                    continue
                if tokens in (
                    ("assert", "constraint", "{", left, op, right, "}"),
                    ("constraint", "{", left, op, right, "}"),
                ):
                    matches.append((scope, line))
        # A non-enforced or opposed comparison alone cannot rule out another
        # enforcement path. Keep the old check for inspection, downgrade the verdict.
        identifiers = [x for x in (left, right) if re.fullmatch(r"[a-zA-Z_]\w*", x)]
        if (
            row["status"] != "covered"
            or len(matches) != 1
            or any(
                [q for q in facts.identities if q.split("::")[-1] == x]
                != [matches[0][0] + "::" + x]
                for x in identifiers
            )
        ):
            row.update(
                status="unverifiable", reason="no_unique_direct_enforced_predicate"
            )


def observe(requirement, state):
    """Partial graphs contribute review leads only, even with a full coverage tag."""
    if not state.extracted_ok or not state.source.strip() or state.truncated:
        return None
    graph = state.semantic_model if state.valid else state.partial_model
    available = bool(
        graph and graph.get("coverage") == COVERAGE and graph.get("entities")
    )
    stage = ("valid" if state.valid else "partial") if available else "source_only"
    view = SimpleNamespace(
        valid=stage == "valid", semantic_model=graph, source=state.source
    )
    clauses = inspect_clauses(requirement, view, include_text=True)
    facts = project(graph, state.source) if available else None
    limits = trace_limits(graph, state.source) if available else None
    if stage == "valid":
        _check_predicates(clauses, facts)
        match_demands(clauses, limits, facts)
    return Frame(
        sha256(state.source.encode()).hexdigest(),
        stage,
        clauses,
        facts,
        markers(state.source),
        limits,
    )


def _marker_drop(old, new):
    return {
        name: {"before_lines": lines, "after_lines": new.get(name, [])}
        for name, lines in old.items()
        if len(new.get(name, [])) < len(lines)
    }


def diff(old, new):
    """Separate deltas. No conversion from a graph/token loss into a requirement loss."""
    comparable = old.facts is not None and new.facts is not None
    evidence = compare_projections(old.clauses, new.clauses)
    evidence.pop("before")
    evidence.pop("after")

    def names(row):
        if "limit_witness" in row:
            return {row["limit_witness"]["subject"]}
        return {
            w["name"]
            for c in row["checks"]
            for w in c.get("evidence", [])
            if w.get("name")
        }

    # A repeated short name in another package must not certify continuity.
    evidence["changed_witness"] = []
    for key in list(evidence["preserved"]):
        a, b = names(old.clauses[key]), names(new.clauses[key])
        if a and a != b:
            evidence["preserved"].remove(key)
            evidence["changed_witness"].append(key)
    return {
        "from": old.source_hash,
        "to": new.source_hash,
        "stages": [old.stage, new.stage],
        "projections": evidence,
        "limit_changes": compare_limits(
            old.limits, new.limits, complete=old.stage == new.stage == "valid"
        )
        if comparable
        else None,
        "graph_changes": list(changes(old.facts, new.facts)) if comparable else None,
        "recovery_marker_drops": _marker_drop(old.tokens, new.tokens)
        if old.stage != "valid" or new.stage != "valid"
        else {},
    }


class FidelityLedger:
    """Compare each proposal against retained anchors, then commit only the retained frame."""

    def __init__(self, requirement, base_source=None):
        self.requirement = requirement
        self.initial = self.first_valid = self.latest = None
        self.base = None
        if base_source:
            # No compiler result for the supplied base. An edit request may
            # intentionally withdraw content. Do not infer obligations from it.
            self.base = (sha256(base_source.encode()).hexdigest(), markers(base_source))

    def record(self, state, *, retained):
        try:
            frame = observe(self.requirement, state)
            return self._record(frame, retained)
        except (KeyError, TypeError, ValueError, IndexError, AttributeError) as error:
            # A malformed exported graph must not interrupt the experiment or
            # make the next repair look adjacent to an earlier frame.
            if retained:
                self.latest = None
            return {
                "mode": "shadow_v2",
                "audit_error": type(error).__name__,
                "retained": retained,
                "retained_sha256": self.latest.source_hash if self.latest else None,
            }

    def _record(self, frame, retained):
        report = {
            "mode": "shadow_v2",
            "limits": frame.limits if frame else None,
            "candidate": frame.summary() if frame else None,
            "clauses": frame.clauses if frame else None,
            "comparisons": {},
            "anchors": {},
            "retained": retained,
        }
        if frame:
            if self.base:
                report["base_review"] = {
                    "sha256": self.base[0],
                    "intent": "unresolved",
                    "marker_drops": _marker_drop(self.base[1], frame.tokens),
                }
            for name, anchor in (
                ("latest", self.latest),
                ("initial", self.initial),
                ("first_valid", self.first_valid),
            ):
                if anchor is None:
                    continue
                # The same source can be both the initial and the latest state.
                key = anchor.source_hash
                report["anchors"][name] = key
                if key not in report["comparisons"]:
                    report["comparisons"][key] = diff(anchor, frame)
            if retained:
                self.latest = frame
                if self.initial is None:
                    self.initial = frame
                if self.first_valid is None and frame.stage == "valid":
                    self.first_valid = frame
        elif retained:
            # An empty or truncated retained state cannot serve as an adjacent witness.
            self.latest = None
        report["retained_sha256"] = self.latest.source_hash if self.latest else None
        return report
