"""
Internal evidence-grounded static semantic auditor for SysML v2 models (ThesisAgent M6).

IMPORTANT:
  - Strictly an INTERNAL bug-finder & repair-hint mechanism inside `ThesisAgent`.
  - Never exposed or claimed as an external evaluation metric.
  - Task-instance-agnostic: combines written specification clauses with OMG Pilot `0.63.1`
    `semantic_model` graph verification under a strict three-state contract:
      * `covered`: concrete witness found in `semantic_model` (or comment-stripped AST).
      * `missing`: requirement explicitly specifies endpoints/states, ALL required anchors
        are reliably located in `semantic_model` (or structural rule clearly violated),
        and the required edge/transition/construct is absent.
      * `unverifiable`: endpoints, states, or trigger cannot be reliably located or verified.
  - Unconnected ports are NEVER marked `missing`; they are recorded solely as non-triggering
    `inspection_notes` (`status="unverifiable"`).
"""
from __future__ import annotations

import re
from collections import defaultdict, deque
from typing import Any

from research.thesis_agent.scope_guard import strip_comments_and_strings

_IDENT = r"[A-Za-z_][A-Za-z0-9_]*"
_DOTTED_IDENT = rf"{_IDENT}(?:\.{_IDENT})+"

_ACTION_DEF_RE = re.compile(rf"\baction\s+def\s+({_IDENT})\s*\{{")
_STATE_DEF_RE = re.compile(rf"\b(?:exhibit\s+)?state(?:\s+def)?\s+({_IDENT})\s*\{{")
_PORT_DEF_RE = re.compile(rf"\bport\s+def\s+({_IDENT})\b([^{{;]*)(?:\{{|;)")
_REQ_DEF_RE = re.compile(rf"\brequirement\s+def\s+(?:<[^>]+>\s*)?({_IDENT})\s*\{{")
_PART_DEF_RE = re.compile(rf"\bpart\s+def\s+({_IDENT})\b([^{{;]*)\{{")

_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "this",
        "that",
        "these",
        "those",
        "each",
        "every",
        "its",
        "their",
        "his",
        "her",
        "our",
        "any",
        "some",
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "single",
        "own",
        "owned",
        "exact",
        "exactly",
        "direct",
        "directly",
        "explicit",
        "concrete",
        "internal",
        "external",
        "corresponding",
        "mating",
        "complementary",
        "conjugated",
        "specific",
        "appropriate",
        "respective",
        "associated",
        "other",
        "same",
        "new",
        "existing",
        "initial",
        "final",
        "target",
        "source",
        "of",
        "for",
        "on",
        "in",
        "at",
        "by",
        "as",
        "with",
        "from",
        "to",
        "into",
        "via",
        "using",
        "through",
        "and",
        "or",
    }
)

_ROLE_SUFFIX_WORDS = frozenset(
    {
        "state",
        "states",
        "mode",
        "modes",
        "component",
        "components",
        "part",
        "parts",
        "subsystem",
        "subsystems",
        "system",
        "systems",
        "port",
        "ports",
        "node",
        "nodes",
        "action",
        "actions",
        "block",
        "blocks",
        "entity",
        "entities",
        "instance",
        "instances",
        "endpoint",
        "endpoints",
        "end",
        "ends",
        "broker",
        "element",
        "elements",
        "feature",
        "features",
        "unit",
        "units",
        "item",
        "items",
        "signal",
        "signals",
        "event",
        "events",
        "trigger",
        "triggers",
        "interface",
        "interfaces",
        "connector",
        "connectors",
        "connection",
        "connections",
        "type",
        "types",
        "usage",
        "definition",
        "subcomponent",
        "subcomponents",
        "assembly",
    }
)

_REJECT_ENDPOINT_WORDS = frozenset(
    {
        "zero",
        "more",
        "least",
        "most",
        "none",
        "all",
        "both",
        "either",
        "neither",
        "snapshot",
        "timeslice",
        "timestamp",
        "second",
        "seconds",
        "minute",
        "minutes",
        "hour",
        "hours",
        "meter",
        "meters",
        "degree",
        "degrees",
        "percent",
        "value",
        "values",
        "number",
        "range",
        "level",
        "true",
        "false",
        "null",
        "prototype",
        "prototypes",
        "specification",
        "model",
        "package",
        "requirement",
        "requirements",
        "constraint",
        "constraints",
        "attribute",
        "attributes",
        "rule",
        "rules",
        "behavior",
        "behaviors",
        "execution",
        "workflow",
        "sequence",
    }
)

_CONN_FLOW_REL_KINDS = frozenset(
    {
        "ConnectionUsage",
        "FlowUsage",
        "SuccessionFlowUsage",
        "FlowConnectionUsage",
        "InterfaceUsage",
        "BindingConnectorAsUsage",
        "AllocationUsage",
    }
)

_FLOW_SPECIFIC_REL_KINDS = frozenset(
    {
        "FlowUsage",
        "SuccessionFlowUsage",
        "FlowConnectionUsage",
    }
)

_CONN_DEF_KINDS = frozenset(
    {
        "ConnectionDefinition",
        "InterfaceDefinition",
        "FlowDefinition",
        "AllocationDefinition",
    }
)

_TRANSITION_REL_KINDS = frozenset({"TransitionUsage", "SuccessionAsUsage"})

_STATE_ENTITY_KINDS = frozenset(
    {
        "StateUsage",
        "StateDefinition",
        "ExhibitStateUsage",
        "ActionUsage",
        "ActionDefinition",
        "PerformActionUsage",
        "AcceptActionUsage",
        "SendActionUsage",
        "AssignmentActionUsage",
    }
)

_CONTROL_NODE_KINDS = frozenset(
    {
        "DecisionNode",
        "MergeNode",
        "ForkNode",
        "JoinNode",
        "IfActionUsage",
        "ControlNode",
    }
)

_STRUCT_ENDPOINT_KINDS = frozenset(
    {
        "PartUsage",
        "PartDefinition",
        "PortUsage",
        "PortDefinition",
        "ItemUsage",
        "ItemDefinition",
        "ReferenceUsage",
        "ActionUsage",
        "ActionDefinition",
        "PerformActionUsage",
        "AcceptActionUsage",
        "SendActionUsage",
        "StateUsage",
        "StateDefinition",
        "OccurrenceUsage",
        "OccurrenceDefinition",
        "Feature",
    }
)


def _extract_brace_body(source: str, open_brace_idx: int) -> tuple[str, int] | None:
    if open_brace_idx < 0 or open_brace_idx >= len(source) or source[open_brace_idx] != "{":
        return None
    depth = 0
    for idx in range(open_brace_idx, len(source)):
        ch = source[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return source[open_brace_idx + 1 : idx], idx
    return None


def _strip_base_model_section(requirement_prompt: str) -> str:
    """Exclude appended fenced code blocks / base model source when parsing prose obligations."""
    text = re.split(r"\n\s*Base model to revise:\s*\n", requirement_prompt or "", maxsplit=1)[0]
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    return text.strip()


def _split_sentences(prompt_prose: str) -> list[str]:
    """Split English specification prose into sentences without breaking dotted identifiers (e.g. `b.f.a`)."""
    raw_lines = [ln.strip() for ln in prompt_prose.splitlines() if ln.strip()]
    sentences: list[str] = []
    for line in raw_lines:
        # Split on sentence-ending punctuation followed by whitespace + uppercase/digit/quote, or end of line.
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'`])", line)
        for part in parts:
            cleaned = re.sub(r"\s+", " ", part).strip()
            if cleaned:
                sentences.append(cleaned)
    return sentences


def _split_ident_tokens(text: str, *, split_digits: bool = False) -> list[str]:
    """Split CamelCase, snake_case, kebab-case, and whitespace into lowercase tokens."""
    if not text:
        return []
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    spaced = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", spaced)
    if split_digits:
        spaced = re.sub(r"([A-Za-z])(\d)", r"\1 \2", spaced)
        spaced = re.sub(r"(\d)([A-Za-z])", r"\1 \2", spaced)
    raw = re.findall(r"[A-Za-z0-9]+", spaced)
    return [tok.lower() for tok in raw if tok]


def _singularize(token: str) -> str:
    if len(token) <= 3:
        return token
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith("es") and not token.endswith(("ses", "xes", "zes", "ches", "shes")):
        return token[:-1]
    if token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def _norm_phrase_key(phrase: str) -> str:
    toks = _split_ident_tokens(phrase)
    return "_".join(toks[:6]) if toks else re.sub(r"\W+", "_", phrase.strip().lower()).strip("_")


def _clean_endpoint_phrase(raw: str) -> str:
    s = re.sub(r"\([^)]*\)", " ", raw or "")
    s = re.sub(r"\s+on\s+port\s+\d+\b", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s+of\s+type\s+", " ", s, flags=re.IGNORECASE)
    s = re.sub(r"\s+tagged\s+with\s+\S+", "", s, flags=re.IGNORECASE)
    s = s.strip(" \t\r\n,.;:()[]\"'`")
    # Trim leading articles/modifiers repeatedly
    words = s.split()
    while words and words[0].lower() in _STOPWORDS:
        words.pop(0)
    return " ".join(words).strip(" \t\r\n,.;:()[]\"'`")


def _is_plausible_endpoint_phrase(phrase: str, *, allow_state_words: bool = False) -> bool:
    if not phrase:
        return False
    # Reject numeric/timestamp literals
    if re.fullmatch(r"[\d.,:+\-/TtZz ]+(?:[a-zA-Z]{1,3})?", phrase):
        return False
    if re.search(r"\b\d{4}-\d{2}-\d{2}\b", phrase):
        return False
    words = phrase.split()
    if len(words) > 6:
        return False
    # Single-letter identifier is allowed ONLY when it is a bare identifier (not lowercase English article/pronoun)
    if len(words) == 1 and len(words[0]) == 1:
        return words[0].isalpha() and words[0].lower() not in {"a", "i"}
    low_words = [w.lower().strip(".,;:") for w in words]
    if all(w in _STOPWORDS or w in _ROLE_SUFFIX_WORDS for w in low_words):
        return False
    return not (
        any(w in _REJECT_ENDPOINT_WORDS for w in low_words)
        and not (allow_state_words and set(low_words) <= {"completion", "done", "end", "final", "state"})
    )


def _content_tokens(
    phrase: str,
    *,
    strip_role_suffix: bool = True,
    split_digits: bool = False,
) -> list[str]:
    toks = _split_ident_tokens(phrase, split_digits=split_digits)
    out = [t for t in toks if t not in _STOPWORDS and not (split_digits and t.isdigit())]
    if strip_role_suffix:
        trimmed = [t for t in out if t not in _ROLE_SUFFIX_WORDS]
        if trimmed:
            out = trimmed
    return [_singularize(t) for t in out]


def _extract_type_refs(ent: dict[str, Any] | None) -> tuple[set[str], set[str]]:
    """Extract `(type_entity_ids, type_names_lower)` from Pilot `types` entries (dict or str)."""
    ids: set[str] = set()
    names: set[str] = set()
    if not isinstance(ent, dict):
        return ids, names
    for item in ent.get("types") or []:
        if isinstance(item, dict):
            tid = item.get("id")
            if tid:
                ids.add(str(tid))
            for key in ("name", "label"):
                val = item.get(key)
                if isinstance(val, str) and val.strip():
                    low = val.strip().lower()
                    names.add(low)
                    names.add(low.split("::")[-1])
        elif isinstance(item, str) and item.strip():
            low = item.strip().lower()
            names.add(low)
            names.add(low.split("::")[-1])
    return ids, names


# ---------------------------------------------------------------------------
# Pilot 0.63.1 semantic_model graph index
# ---------------------------------------------------------------------------


class _PilotGraphIndex:
    """Structured query index over Pilot 0.63.1 `semantic_model` JSON."""

    def __init__(self, semantic_model: dict[str, Any] | None) -> None:
        self.available = isinstance(semantic_model, dict) and isinstance(semantic_model.get("entities"), list)
        self.entities: dict[str, dict[str, Any]] = {}
        self.children: dict[str, list[str]] = defaultdict(list)
        self.owner_of: dict[str, str | None] = {}
        self.relations: list[dict[str, Any]] = []
        self.entities_by_type_name: dict[str, set[str]] = defaultdict(set)
        self.ref_subsetting_targets: dict[str, set[str]] = defaultdict(set)
        self.conn_edges: list[dict[str, Any]] = []
        self.trans_edges: list[dict[str, Any]] = []
        self.def_end_groups: list[dict[str, Any]] = []
        self.def_has_internal_flow: set[str] = set()
        self.port_usages: list[dict[str, Any]] = []
        self.connected_entity_ids: set[str] = set()

        if not self.available or semantic_model is None:
            return

        for ent in semantic_model.get("entities") or []:
            if not isinstance(ent, dict) or not ent.get("id"):
                continue
            eid = str(ent["id"])
            self.entities[eid] = ent
            oid = ent.get("owner_id")
            self.owner_of[eid] = str(oid) if oid else None
            if oid:
                self.children[str(oid)].append(eid)
            t_ids, t_names = _extract_type_refs(ent)
            for tname in t_names:
                self.entities_by_type_name[tname].add(eid)
            for tid in t_ids:
                self.entities_by_type_name[f"__id__:{tid}"].add(eid)
            if ent.get("kind") == "PortUsage":
                self.port_usages.append(ent)

        self.relations = [r for r in (semantic_model.get("relations") or []) if isinstance(r, dict)]

        for rel in self.relations:
            kind = str(rel.get("kind") or "")
            src_ref = rel.get("source") or {}
            tgt_ref = rel.get("target") or {}
            src_id = str(src_ref.get("id") or "")
            tgt_id = str(tgt_ref.get("id") or "")
            if kind in {"ReferenceSubsetting", "FeatureChaining", "Redefinition", "Subsetting"} and src_id and tgt_id:
                self.ref_subsetting_targets[src_id].add(tgt_id)

        # Detect which Connection/Interface/FlowDefinitions contain internal FlowUsage elements
        for eid, ent in self.entities.items():
            if ent.get("kind") in _FLOW_SPECIFIC_REL_KINDS:
                for anc in self.ancestors(eid):
                    anc_ent = self.entities.get(anc)
                    if anc_ent and anc_ent.get("kind") in _CONN_DEF_KINDS:
                        self.def_has_internal_flow.add(anc)

        # Index Connection / Flow / Interface / Binding / Allocation relations
        for rel in self.relations:
            kind = str(rel.get("kind") or "")
            if kind in _CONN_FLOW_REL_KINDS:
                src_ref = rel.get("source") or {}
                tgt_ref = rel.get("target") or {}
                src_raw_id = str(src_ref.get("id") or "")
                tgt_raw_id = str(tgt_ref.get("id") or "")
                src_exact = self._endpoint_exact_ids(src_raw_id)
                tgt_exact = self._endpoint_exact_ids(tgt_raw_id)
                src_expanded = self._expand_to_owners_and_types(src_exact)
                tgt_expanded = self._expand_to_owners_and_types(tgt_exact)
                self.connected_entity_ids.update(src_exact)
                self.connected_entity_ids.update(tgt_exact)

                # Check if this InterfaceUsage/ConnectionUsage is typed by a definition containing a FlowUsage
                has_flow = kind in _FLOW_SPECIFIC_REL_KINDS
                sem_id = str(rel.get("semantic_id") or "")
                sem_ent = self.entities.get(sem_id)
                if not has_flow and sem_ent:
                    t_ids, t_names = _extract_type_refs(sem_ent)
                    if any(tid in self.def_has_internal_flow for tid in t_ids):
                        has_flow = True
                    else:
                        for tname in t_names:
                            if any(cid in self.def_has_internal_flow for cid in self._defs_by_name(tname)):
                                has_flow = True
                                break

                self.conn_edges.append(
                    {
                        "id": str(rel.get("id") or ""),
                        "kind": kind,
                        "name": rel.get("name"),
                        "payload": rel.get("payload"),
                        "src_raw_id": src_raw_id,
                        "tgt_raw_id": tgt_raw_id,
                        "src_exact": src_exact,
                        "tgt_exact": tgt_exact,
                        "src_expanded": src_expanded,
                        "tgt_expanded": tgt_expanded,
                        "is_flow_capable": has_flow,
                    }
                )
            elif kind in _TRANSITION_REL_KINDS:
                src_ref = rel.get("source") or {}
                tgt_ref = rel.get("target") or {}
                src_id = str(src_ref.get("id") or "")
                tgt_id = str(tgt_ref.get("id") or "")
                src_name = str(src_ref.get("name") or (self._entity_name(src_id) if src_id else ""))
                tgt_name = str(tgt_ref.get("name") or (self._entity_name(tgt_id) if tgt_id else ""))
                if not (src_id or src_name) or not (tgt_id or tgt_name):
                    continue
                self.trans_edges.append(
                    {
                        "id": str(rel.get("id") or ""),
                        "kind": kind,
                        "label": str(rel.get("name") or ""),
                        "src_id": src_id,
                        "tgt_id": tgt_id,
                        "src_name": src_name,
                        "tgt_name": tgt_name,
                        "src_ids": self._transition_endpoint_ids(src_id) if src_id else set(),
                        "tgt_ids": self._transition_endpoint_ids(tgt_id) if tgt_id else set(),
                    }
                )

        # Also index ConnectionDefinition / InterfaceDefinition / FlowDefinition / AllocationDefinition
        # owned `end` features (e.g. `interface def MountingInterface { end axlePort: ...; end hubPort: ...; }`)
        for eid, ent in self.entities.items():
            if ent.get("kind") not in _CONN_DEF_KINDS:
                continue
            end_sets: list[set[str]] = []
            for cid in self.children.get(eid, []):
                cent = self.entities.get(cid)
                if not cent:
                    continue
                if cent.get("kind") in {"PortUsage", "ReferenceUsage", "PartUsage", "ItemUsage"}:
                    end_sets.append(self._expand_to_owners_and_types({cid}))
            if len(end_sets) >= 2:
                self.def_end_groups.append(
                    {
                        "id": eid,
                        "kind": str(ent.get("kind") or ""),
                        "name": str(ent.get("name") or ent.get("qualified_name") or eid),
                        "end_sets": end_sets,
                        "is_flow_capable": (ent.get("kind") == "FlowDefinition" or eid in self.def_has_internal_flow),
                    }
                )

    def _entity_name(self, eid: str) -> str:
        ent = self.entities.get(eid) or {}
        return str(ent.get("name") or ent.get("qualified_name") or eid)

    def ancestors(self, eid: str) -> list[str]:
        out: list[str] = []
        cur = self.owner_of.get(eid)
        seen: set[str] = {eid}
        while cur and cur not in seen:
            seen.add(cur)
            out.append(cur)
            cur = self.owner_of.get(cur)
        return out

    def descendants(self, eid: str, *, max_depth: int = 3) -> set[str]:
        out: set[str] = set()
        q: deque[tuple[str, int]] = deque([(eid, 0)])
        while q:
            cur, depth = q.popleft()
            if depth >= max_depth:
                continue
            for cid in self.children.get(cur, []):
                if cid not in out:
                    out.add(cid)
                    q.append((cid, depth + 1))
        return out

    def _defs_by_name(self, name: str) -> set[str]:
        low = name.strip().split("::")[-1].lower()
        out: set[str] = set()
        for eid, ent in self.entities.items():
            ename = str(ent.get("name") or "").strip().lower()
            if ename == low and str(ent.get("kind") or "").endswith("Definition"):
                out.add(eid)
        return out

    def _endpoint_exact_ids(self, raw_id: str) -> set[str]:
        if not raw_id:
            return set()
        out: set[str] = {raw_id}
        ent = self.entities.get(raw_id)
        if ent:
            chain = ent.get("chaining_features") or []
            if chain:
                for item in chain:
                    if isinstance(item, dict) and item.get("id"):
                        out.add(str(item["id"]))
        for tgt in self.ref_subsetting_targets.get(raw_id, ()):
            out.add(tgt)
        return out

    def _transition_endpoint_ids(self, raw_id: str) -> set[str]:
        out = self._endpoint_exact_ids(raw_id)
        ent = self.entities.get(raw_id)
        if ent:
            chain = ent.get("chaining_features") or []
            if chain and isinstance(chain[-1], dict) and chain[-1].get("id"):
                out.add(str(chain[-1]["id"]))
        return out

    def _expand_to_owners_and_types(self, exact_ids: set[str]) -> set[str]:
        out: set[str] = set(exact_ids)
        for eid in list(exact_ids):
            ent = self.entities.get(eid)
            if not ent:
                continue
            # Add type definitions of this feature/port/part
            t_ids, t_names = _extract_type_refs(ent)
            out.update(tid for tid in t_ids if tid in self.entities)
            for tname in t_names:
                out.update(self._defs_by_name(tname))
            # Walk up non-Package owning parts/states/actions (e.g. port -> owning part -> PartDefinition)
            for anc in self.ancestors(eid):
                aent = self.entities.get(anc)
                if not aent:
                    continue
                akind = str(aent.get("kind") or "")
                if akind in {"Package", "LibraryPackage", "Namespace"}:
                    break
                if akind in _CONN_DEF_KINDS or akind in _CONN_FLOW_REL_KINDS:
                    continue
                out.add(anc)
                at_ids, at_names = _extract_type_refs(aent)
                out.update(tid for tid in at_ids if tid in self.entities)
                for tname in at_names:
                    out.update(self._defs_by_name(tname))
        return out

    def resolve_endpoint(
        self,
        phrase: str,
        *,
        allowed_kinds: frozenset[str],
        allow_done: bool = False,
    ) -> dict[str, Any]:
        """
        Resolve a written endpoint/state phrase against `semantic_model["entities"]`.

        Returns:
          {
            "resolved": bool,
            "is_dotted": bool,
            "is_done": bool,
            "matched_ids": set[str],
            "expanded_ids": set[str],
            "labels": list[str],
            "match_quality": str,
          }
        """
        cleaned = _clean_endpoint_phrase(phrase)
        if allow_done and cleaned.lower() in {"completion", "done", "complete", "end", "finish"}:
            done_ids = {
                eid
                for eid, ent in self.entities.items()
                if str(ent.get("name") or "").strip().lower() == "done"
            }
            return {
                "resolved": True,
                "is_dotted": False,
                "is_done": True,
                "matched_ids": done_ids,
                "expanded_ids": done_ids,
                "labels": ["done"],
                "match_quality": "done_keyword",
            }

        if not self.available or not cleaned:
            return {
                "resolved": False,
                "is_dotted": False,
                "is_done": False,
                "matched_ids": set(),
                "expanded_ids": set(),
                "labels": [],
                "match_quality": "unavailable",
            }

        # 1. Exact dotted path resolution (e.g. `h.hallExit_to_Classroom`, `S2.S3`, `b.f.a`)
        dotted_m = re.search(rf"\b({_DOTTED_IDENT})\b", cleaned)
        if dotted_m:
            dotted = dotted_m.group(1)
            segs = [s.lower() for s in dotted.split(".")]
            matched_ids: set[str] = set()
            for eid, ent in self.entities.items():
                if ent.get("kind") not in allowed_kinds and ent.get("kind") not in {"ReferenceUsage", "Feature"}:
                    continue
                qname = str(ent.get("qualified_name") or "")
                qsegs = [s.lower() for s in re.split(r"::|\.", qname) if s]
                # Match suffix of qualified_name OR owner chain + entity name
                chain_names = [str(self.entities[a].get("name") or "").lower() for a in reversed(self.ancestors(eid))]
                chain_names.append(str(ent.get("name") or "").lower())
                chain_names = [x for x in chain_names if x]
                if (len(qsegs) >= len(segs) and qsegs[-len(segs) :] == segs) or (
                    len(chain_names) >= len(segs) and chain_names[-len(segs) :] == segs
                ):
                    matched_ids.add(eid)
                elif chain_names and chain_names[-1] == segs[-1] and len(segs) >= 2:
                    # Also match `ownerUsage.member` when `member` is declared on `ownerUsage`'s PartDefinition!
                    owner_seg = segs[-2]
                    member_name = segs[-1]
                    if str(ent.get("name") or "").lower() == member_name:
                        # Check if any usage named `owner_seg` is typed by `ent`'s owning definition
                        ent_owner = self.entities.get(self.owner_of.get(eid) or "")
                        ent_owner_name = str((ent_owner or {}).get("name") or "").lower()
                        for u_ent in self.entities.values():
                            if str(u_ent.get("name") or "").lower() == owner_seg:
                                u_tids, u_types = _extract_type_refs(u_ent)
                                ent_owner_id = str(self.owner_of.get(eid) or "")
                                if (ent_owner_id and ent_owner_id in u_tids) or (
                                    ent_owner_name and ent_owner_name in u_types
                                ):
                                    matched_ids.add(eid)
            if matched_ids:
                # For dotted paths, stay tight: exact entity + its children (NOT sibling ports!)
                expanded = set(matched_ids)
                for mid in matched_ids:
                    expanded.update(self.descendants(mid, max_depth=2))
                return {
                    "resolved": True,
                    "is_dotted": True,
                    "is_done": False,
                    "matched_ids": matched_ids,
                    "expanded_ids": expanded,
                    "labels": sorted({self._entity_name(i) for i in matched_ids})[:5],
                    "match_quality": "exact_dotted",
                }
            return {
                "resolved": False,
                "is_dotted": True,
                "is_done": False,
                "matched_ids": set(),
                "expanded_ids": set(),
                "labels": [],
                "match_quality": "dotted_not_found",
            }

        # 2. Exact identifier match (case-sensitive first, then case-insensitive)
        words = cleaned.split()
        is_port_phrase = bool(re.search(r"\bports?$", cleaned, re.IGNORECASE))
        eff_allowed_kinds = (
            allowed_kinds - {"ActionUsage", "ActionDefinition", "PerformActionUsage", "AcceptActionUsage", "SendActionUsage"}
            if is_port_phrase and allowed_kinds == _STRUCT_ENDPOINT_KINDS
            else allowed_kinds
        )

        # First check full-token match BEFORE stripping role suffix (e.g. "hull port" -> `hullPort`, not `hull`)
        full_phrase_toks = _content_tokens(cleaned, strip_role_suffix=False, split_digits=True)
        if len(full_phrase_toks) >= 2:
            full_set = set(full_phrase_toks)
            full_exact_raw: set[str] = set()
            owner_port_matches: set[str] = set()
            for eid, ent in self.entities.items():
                if ent.get("kind") not in eff_allowed_kinds:
                    continue
                ename = str(ent.get("name") or "").strip()
                if not ename:
                    continue
                etoks_raw = set(_content_tokens(ename, strip_role_suffix=False, split_digits=True))
                if etoks_raw == full_set:
                    full_exact_raw.add(eid)
                elif is_port_phrase and ent.get("kind") in {"PortUsage", "PortDefinition"}:
                    owner_ent = self.entities.get(self.owner_of.get(eid) or "")
                    owner_name = str((owner_ent or {}).get("name") or "")
                    combined = set(_content_tokens(f"{owner_name} {ename}", strip_role_suffix=True, split_digits=True))
                    req_core = set(_content_tokens(cleaned, strip_role_suffix=True, split_digits=True))
                    if req_core and req_core.issubset(combined) and len(combined - req_core) <= 2:
                        owner_port_matches.add(eid)
            if full_exact_raw:
                return self._pack_resolved(
                    full_exact_raw,
                    is_dotted=False,
                    quality="exact_full_tokens",
                    allowed_kinds=eff_allowed_kinds,
                    phrase_tokens=set(_content_tokens(cleaned, strip_role_suffix=True, split_digits=True)),
                )
            if owner_port_matches:
                return self._pack_resolved(
                    owner_port_matches,
                    is_dotted=False,
                    quality="owner_port_tokens",
                    allowed_kinds=eff_allowed_kinds,
                    phrase_tokens=set(_content_tokens(cleaned, strip_role_suffix=True, split_digits=True)),
                )

        # Extract candidate bare identifier (e.g., "action A1" -> "A1", "state ready" -> "ready", "TellUConsumer" -> "TellUConsumer")
        ident_candidates: list[str] = []
        if len(words) == 1 and re.fullmatch(_IDENT, words[0]):
            ident_candidates.append(words[0])
        elif len(words) == 2 and words[0].lower() in _ROLE_SUFFIX_WORDS and re.fullmatch(_IDENT, words[1]):
            ident_candidates.append(words[1])
        elif len(words) == 2 and words[1].lower() in _ROLE_SUFFIX_WORDS and re.fullmatch(_IDENT, words[0]):
            ident_candidates.append(words[0])

        if ident_candidates:
            cand_id = ident_candidates[0]
            exact_case: set[str] = set()
            ci_case: set[str] = set()
            for eid, ent in self.entities.items():
                if ent.get("kind") not in eff_allowed_kinds:
                    continue
                ename = str(ent.get("name") or "").strip()
                if not ename:
                    continue
                if ename == cand_id:
                    exact_case.add(eid)
                elif ename.lower() == cand_id.lower():
                    ci_case.add(eid)
            chosen = exact_case or ci_case
            if chosen:
                return self._pack_resolved(
                    chosen,
                    is_dotted=False,
                    quality="exact_ident",
                    allowed_kinds=eff_allowed_kinds,
                    phrase_tokens=set(_content_tokens(cleaned, strip_role_suffix=True, split_digits=True)),
                )

        # 3. Token-based normalized name match (for multi-word phrases like "wheel hub", "shopping cart", "service registry")
        phrase_toks = _content_tokens(cleaned, strip_role_suffix=True, split_digits=True)
        if not phrase_toks:
            return {
                "resolved": False,
                "is_dotted": False,
                "is_done": False,
                "matched_ids": set(),
                "expanded_ids": set(),
                "labels": [],
                "match_quality": "empty_tokens",
            }
        # Avoid matching a single 1-2 char generic token fuzzily
        if len(phrase_toks) == 1 and len(phrase_toks[0]) <= 2:
            return {
                "resolved": False,
                "is_dotted": False,
                "is_done": False,
                "matched_ids": set(),
                "expanded_ids": set(),
                "labels": [],
                "match_quality": "short_token_rejected",
            }

        phrase_set = set(phrase_toks)
        full_exact_matches: set[str] = set()
        subset_matches: list[tuple[int, str]] = []
        for eid, ent in self.entities.items():
            if ent.get("kind") not in eff_allowed_kinds:
                continue
            ename = str(ent.get("name") or "").strip()
            if not ename:
                continue
            ent_toks = _content_tokens(ename, strip_role_suffix=True, split_digits=True)
            if not ent_toks:
                continue
            ent_set = set(ent_toks)
            if ent_set == phrase_set:
                full_exact_matches.add(eid)
            elif phrase_set.issubset(ent_set):
                extra = len(ent_set - phrase_set)
                if extra <= 1:
                    subset_matches.append((extra, eid))

        if full_exact_matches:
            return self._pack_resolved(
                full_exact_matches,
                is_dotted=False,
                quality="exact_tokens",
                allowed_kinds=eff_allowed_kinds,
                phrase_tokens=phrase_set,
            )

        if subset_matches:
            min_extra = min(ex for ex, _ in subset_matches)
            best_ids = {eid for ex, eid in subset_matches if ex == min_extra}
            root_names = {
                tuple(sorted(_content_tokens(str(self.entities[i].get("name") or ""), strip_role_suffix=True, split_digits=True)))
                for i in best_ids
            }
            if len(root_names) <= 2:
                return self._pack_resolved(
                    best_ids,
                    is_dotted=False,
                    quality="subset_tokens",
                    allowed_kinds=eff_allowed_kinds,
                    phrase_tokens=phrase_set,
                )

        return {
            "resolved": False,
            "is_dotted": False,
            "is_done": False,
            "matched_ids": set(),
            "expanded_ids": set(),
            "labels": [],
            "match_quality": "not_found",
        }

    def _pack_resolved(
        self,
        matched_ids: set[str],
        *,
        is_dotted: bool,
        quality: str,
        allowed_kinds: frozenset[str],
        phrase_tokens: set[str] | None = None,
    ) -> dict[str, Any]:
        expanded = set(matched_ids)
        is_state_mode = allowed_kinds == _STATE_ENTITY_KINDS
        if not is_state_mode:
            for mid in list(matched_ids):
                ent = self.entities.get(mid)
                if not ent:
                    continue
                # Include usages typed by a matched Definition
                if str(ent.get("kind") or "").endswith("Definition"):
                    expanded.update(self.entities_by_type_name.get(f"__id__:{mid}", set()))
                    ename = str(ent.get("name") or "").strip().lower()
                    if ename:
                        expanded.update(self.entities_by_type_name.get(ename, set()))
                # Include Definition of a matched Usage
                t_ids, t_names = _extract_type_refs(ent)
                expanded.update(tid for tid in t_ids if tid in self.entities)
                for tname in t_names:
                    expanded.update(self._defs_by_name(tname))
            # Include owned ports/features of matched components
            for eid in list(expanded):
                expanded.update(self.descendants(eid, max_depth=2))
            # Include interface/connection-definition end ports whose name matches the resolved concept
            # (e.g. `MountingInterface::axleMount` for `Axle`, `HighSlotInterface::hullPort` for `hull`).
            if phrase_tokens and not is_dotted:
                for eid, ent in self.entities.items():
                    if ent.get("kind") not in {"PortUsage", "ReferenceUsage", "PartUsage"}:
                        continue
                    owner_ent = self.entities.get(self.owner_of.get(eid) or "")
                    if not owner_ent or owner_ent.get("kind") not in _CONN_DEF_KINDS:
                        continue
                    etoks = set(_content_tokens(str(ent.get("name") or ""), strip_role_suffix=True, split_digits=True))
                    if phrase_tokens.issubset(etoks) and len(etoks - phrase_tokens) <= 1:
                        expanded.add(eid)
        else:
            # For states/actions, also include usages typed by matched StateDefinition/ActionDefinition
            for mid in list(matched_ids):
                ent = self.entities.get(mid)
                if ent and str(ent.get("kind") or "").endswith("Definition"):
                    ename = str(ent.get("name") or "").strip().lower()
                    if ename:
                        expanded.update(self.entities_by_type_name.get(ename, set()))

        return {
            "resolved": True,
            "is_dotted": is_dotted,
            "is_done": False,
            "matched_ids": matched_ids,
            "expanded_ids": expanded,
            "labels": sorted({self._entity_name(i) for i in matched_ids})[:5],
            "match_quality": quality,
        }

    def find_connection_witness(
        self,
        src_res: dict[str, Any],
        tgt_res: dict[str, Any],
        *,
        directed: bool,
        prefer_flow: bool,
    ) -> dict[str, Any] | None:
        """
        Check whether Pilot `semantic_model` has a verified connection/flow/interface/binding/allocation
        edge (or 2-hop binding-bridged edge) linking `src_res` and `tgt_res`.
        """
        src_ids = src_res["expanded_ids"]
        tgt_ids = tgt_res["expanded_ids"]
        use_exact_src = bool(src_res["is_dotted"])
        use_exact_tgt = bool(tgt_res["is_dotted"])

        # 1. Direct relation match in `conn_edges`
        for edge in self.conn_edges:
            if prefer_flow and not edge["is_flow_capable"]:
                continue
            e_src = edge["src_exact"] if use_exact_src else edge["src_expanded"]
            e_tgt = edge["tgt_exact"] if use_exact_tgt else edge["tgt_expanded"]
            fwd = bool(e_src & src_ids) and bool(e_tgt & tgt_ids)
            rev = (not directed) and bool(e_src & tgt_ids) and bool(e_tgt & src_ids)
            if fwd or rev:
                return {
                    "witness_type": "pilot_relation",
                    "relation_id": edge["id"],
                    "relation_kind": edge["kind"],
                    "relation_name": edge["name"],
                    "payload": edge["payload"],
                    "is_flow_capable": edge["is_flow_capable"],
                    "direction_matched": "forward" if fwd else "undirected_reverse",
                }

        # 2. Definition-level owned `end` features (e.g. `interface def` / `connection def` / `allocation def`)
        if not (use_exact_src or use_exact_tgt):
            for grp in self.def_end_groups:
                if prefer_flow and not grp["is_flow_capable"]:
                    continue
                end_sets = grp["end_sets"]
                src_hits = [idx for idx, es in enumerate(end_sets) if es & src_ids]
                tgt_hits = [idx for idx, es in enumerate(end_sets) if es & tgt_ids]
                # Require two distinct ends touching src and tgt
                if any(si != ti for si in src_hits for ti in tgt_hits):
                    return {
                        "witness_type": "pilot_connector_definition_ends",
                        "definition_id": grp["id"],
                        "definition_kind": grp["kind"],
                        "definition_name": grp["name"],
                        "is_flow_capable": grp["is_flow_capable"],
                    }

        # 3. 2-hop binding/delegation path (e.g. A.port --bind--> sub.port --flow/connect--> B.port)
        adj: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
        for edge in self.conn_edges:
            e_src = edge["src_exact"] if use_exact_src else edge["src_expanded"]
            e_tgt = edge["tgt_exact"] if use_exact_tgt else edge["tgt_expanded"]
            for s in e_src:
                for t in e_tgt:
                    adj[s].append((t, edge))
                    if not directed or edge["kind"] in {"BindingConnectorAsUsage", "ConnectionUsage", "InterfaceUsage"}:
                        adj[t].append((s, edge))
        for start in src_ids:
            for mid, e1 in adj.get(start, ()):
                for end, e2 in adj.get(mid, ()):
                    if end in tgt_ids and e1["id"] != e2["id"]:
                        if prefer_flow and not (e1["is_flow_capable"] or e2["is_flow_capable"]):
                            continue
                        return {
                            "witness_type": "pilot_relation_2hop",
                            "hop1": {"id": e1["id"], "kind": e1["kind"], "is_flow_capable": e1["is_flow_capable"]},
                            "hop2": {"id": e2["id"], "kind": e2["kind"], "is_flow_capable": e2["is_flow_capable"]},
                        }
        return None

    def find_transition_witness(
        self,
        src_res: dict[str, Any],
        tgt_res: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """
        Find all directed `TransitionUsage` / `SuccessionAsUsage` edges (or 1-control-node paths
        like `S_src -> decide -> S_dst`) from `src_res` to `tgt_res`.
        """
        src_ids = src_res["expanded_ids"]
        tgt_ids = tgt_res["expanded_ids"]
        tgt_is_done = bool(tgt_res["is_done"])

        def _matches_tgt(edge: dict[str, Any]) -> bool:
            if edge["tgt_ids"] & tgt_ids:
                return True
            return bool(tgt_is_done and str(edge["tgt_name"]).strip().split("::")[-1].lower() == "done")

        matches: list[dict[str, Any]] = []
        # 1. Direct directed edge
        for edge in self.trans_edges:
            if (edge["src_ids"] & src_ids) and _matches_tgt(edge):
                matches.append(
                    {
                        "witness_type": "pilot_transition",
                        "relation_id": edge["id"],
                        "relation_kind": edge["kind"],
                        "label": edge["label"],
                        "source": edge["src_name"],
                        "target": edge["tgt_name"],
                    }
                )
        if matches:
            return matches

        # 2. 1-hop through a control node (`DecisionNode` / `MergeNode` / `ForkNode` / `JoinNode`)
        first_hops = [
            e
            for e in self.trans_edges
            if (e["src_ids"] & src_ids)
            and any(
                (self.entities.get(tid) or {}).get("kind") in _CONTROL_NODE_KINDS
                for tid in e["tgt_ids"]
            )
        ]
        for e1 in first_hops:
            for e2 in self.trans_edges:
                if (e2["src_ids"] & e1["tgt_ids"]) and _matches_tgt(e2):
                    combined_label = " ".join(x for x in (e1["label"], e2["label"]) if x).strip()
                    matches.append(
                        {
                            "witness_type": "pilot_control_node_transition",
                            "hop1_id": e1["id"],
                            "hop2_id": e2["id"],
                            "relation_kind": e2["kind"],
                            "label": combined_label,
                            "source": e1["src_name"],
                            "target": e2["tgt_name"],
                        }
                    )
        return matches

    def unconnected_port_notes(self) -> list[dict[str, Any]]:
        """Record unconnected `PortUsage`s strictly as non-triggering `inspection_notes`."""
        notes: list[dict[str, Any]] = []
        for port in self.port_usages:
            pid = str(port.get("id") or "")
            if pid and pid not in self.connected_entity_ids:
                qname = str(port.get("qualified_name") or port.get("name") or pid)
                notes.append(
                    {
                        "code": "unconnected_port_inspection_note",
                        "status": "unverifiable",
                        "confidence": "info",
                        "target": qname,
                        "message": (
                            f"PortUsage `{qname}` has no direct connection/flow edge in Pilot semantic_model "
                            "(recorded for inspection only; may be intentionally exposed externally)."
                        ),
                    }
                )
        return notes


# ---------------------------------------------------------------------------
# Obligation Class 1: Explicit Connection or Flow
# ---------------------------------------------------------------------------

_FLOW_CUE_RE = re.compile(
    r"\b(?:flow|flows|flowing|transfer|transfers|transferring|transferred|route|routes|routing|"
    r"deliver|delivers|delivering|supply|supplies|supplying|transmit|transmits|transmitting|"
    r"send|sends|sending|stream|streams|allocation|allocate|allocates)\b",
    re.IGNORECASE,
)

_STRICT_FLOW_CUE_RE = re.compile(
    r"\b(?:flow|flows|flowing|transfer|transfers|transferring|transferred|"
    r"deliver|delivers|delivering|supply|supplies|supplying|transmit|transmits|transmitting|"
    r"send|sends|sending|stream|streams)\b",
    re.IGNORECASE,
)

_FROM_TO_FLOW_RE = re.compile(
    r"\bfrom\s+(?P<src>[A-Za-z_][^,;:.!?]{0,70}?)\s+to\s+(?P<dst>[A-Za-z_][^,;:.!?]{0,70}?)(?=$|[,;:.!?]|\s+(?:via|using|through|with|when|while|whereas|which|that|carrying|defining|in\s+order|before|after)\b)",
    re.IGNORECASE,
)

_VERB_A_TO_B_RE = re.compile(
    r"\b(?P<verb>connect|connects|connecting|link|links|linking|bind|binds|binding|"
    r"join|joins|joining|allocate|allocates|allocating|map|maps|mapping)\s+"
    r"(?P<src>[A-Za-z_][^,;:.!?]{0,70}?)\s+(?:directly\s+)?(?:to|with)\s+"
    r"(?P<dst>[A-Za-z_][^,;:.!?]{0,70}?)(?=$|[,;:.!?]|\s+(?:via|using|through|with|when|while|whereas|which|that|carrying|defining|for|in)\b)",
    re.IGNORECASE,
)

_STATE_SENTENCE_GUARD_RE = re.compile(
    r"\b(?:transition|transitions|transitioning|state\s+machine|state\s+transitions?)\b",
    re.IGNORECASE,
)

_MODIFIER_ONLY_WORDS = frozenset(
    {
        "left",
        "right",
        "front",
        "rear",
        "top",
        "bottom",
        "upper",
        "lower",
        "high",
        "medium",
        "low",
        "input",
        "output",
        "in",
        "out",
        "primary",
        "secondary",
        "inner",
        "outer",
    }
)


def _split_clean_endpoint_list(raw_phrase: str) -> list[str]:
    """Split short `A and B` or `A, B, and C` lists when each element is a clean short endpoint."""
    if not raw_phrase:
        return []
    if re.search(r"\b(?:input\s+and\s+output|zero\s+or|one\s+or)\b", raw_phrase, re.IGNORECASE):
        return [raw_phrase]
    parts = [p.strip() for p in re.split(r",\s*and\s+|,\s+|\s+and\s+", raw_phrase) if p.strip()]
    if len(parts) <= 1 or len(parts) > 4:
        return [raw_phrase]
    cleaned = [_clean_endpoint_phrase(p) for p in parts]
    if any(c.lower() in _MODIFIER_ONLY_WORDS for c in cleaned):
        return [raw_phrase]
    if all(_is_plausible_endpoint_phrase(c) and len(c.split()) <= 4 for c in cleaned):
        return cleaned
    return [raw_phrase]


def _extract_connection_flow_candidates(sentences: list[str]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str, bool]] = set()

    for s_idx, sent in enumerate(sentences, start=1):
        # Skip sentences that are primarily state-transition specifications (handled by Class 2)
        if _STATE_SENTENCE_GUARD_RE.search(sent):
            continue
        scan_sent = re.sub(r"\([^)]*\)", " ", sent)
        scan_sent = re.sub(r"\s+", " ", scan_sent).strip()

        # 1A: `... <flow_verb> ... from <SRC> to <DST>`
        if _FLOW_CUE_RE.search(scan_sent):
            for m in _FROM_TO_FLOW_RE.finditer(scan_sent):
                raw_src = _clean_endpoint_phrase(m.group("src"))
                raw_dst = _clean_endpoint_phrase(m.group("dst"))
                # Guard against time/numeric spans (`from a start snapshot ... to a done snapshot`)
                if not (_is_plausible_endpoint_phrase(raw_src) and _is_plausible_endpoint_phrase(raw_dst)):
                    continue
                if _norm_phrase_key(raw_src) == _norm_phrase_key(raw_dst):
                    continue
                key = (_norm_phrase_key(raw_src), _norm_phrase_key(raw_dst), True)
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                candidates.append(
                    {
                        "sentence_idx": s_idx,
                        "sentence": sent,
                        "src_phrase": raw_src,
                        "dst_phrase": raw_dst,
                        "directed": True,
                        "prefer_flow": bool(_STRICT_FLOW_CUE_RE.search(scan_sent)),
                    }
                )

        # 1B: `connect/link/bind/join/allocate/map <SRC> to/with <DST>`
        for m in _VERB_A_TO_B_RE.finditer(scan_sent):
            verb = m.group("verb").lower()
            raw_src_group = m.group("src")
            raw_dst_group = m.group("dst")
            # Avoid matching "linking ... to their structural prototypes" or "maps ... to requirements"
            src_items = _split_clean_endpoint_list(raw_src_group)
            dst_items = _split_clean_endpoint_list(raw_dst_group)
            # Pairwise if small; otherwise 1-to-1 when equal length (e.g. `p3 and p4 to p.p1 and p.p2`)
            pairs: list[tuple[str, str]]
            if len(src_items) == len(dst_items) and len(src_items) > 1:
                pairs = list(zip(src_items, dst_items, strict=True))
            elif len(src_items) * len(dst_items) <= 6:
                pairs = [(a, b) for a in src_items for b in dst_items]
            else:
                pairs = [(_clean_endpoint_phrase(raw_src_group), _clean_endpoint_phrase(raw_dst_group))]

            directed = verb.startswith(("allocat", "map"))
            for a_raw, b_raw in pairs:
                a = _clean_endpoint_phrase(a_raw)
                b = _clean_endpoint_phrase(b_raw)
                if not (_is_plausible_endpoint_phrase(a) and _is_plausible_endpoint_phrase(b)):
                    continue
                na, nb = _norm_phrase_key(a), _norm_phrase_key(b)
                if not na or not nb or na == nb:
                    continue
                key = (na, nb, directed) if directed else (min(na, nb), max(na, nb), False)
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                candidates.append(
                    {
                        "sentence_idx": s_idx,
                        "sentence": sent,
                        "src_phrase": a,
                        "dst_phrase": b,
                        "directed": directed,
                        "prefer_flow": False,
                    }
                )

    return candidates


def _check_source_connection_fallback(
    clean_source: str,
    src_labels: list[str],
    tgt_labels: list[str],
    *,
    directed: bool,
    prefer_flow: bool = False,
) -> dict[str, Any] | None:
    """Secondary comment-stripped check for SysML `send ... to` / `flow ... from ... to ...` / `connect ... to ...`."""
    if not src_labels or not tgt_labels:
        return None
    kw_re = r"\b(?:flow|stream|send)\b" if prefer_flow else r"\b(?:flow|connect|bind|interface|allocate|send)\b"
    for s_lbl in src_labels:
        for t_lbl in tgt_labels:
            if not s_lbl or not t_lbl or s_lbl == t_lbl:
                continue
            s_re = re.escape(s_lbl)
            t_re = re.escape(t_lbl)
            for stmt in re.split(r"[;{}]", clean_source):
                if not re.search(kw_re, stmt):
                    continue
                fwd = bool(
                    re.search(rf"\b{s_re}\b[^\n;{{}}]*\bto\b[^\n;{{}}]*\b{t_re}\b", stmt)
                )
                rev = (not directed) and bool(
                    re.search(rf"\b{t_re}\b[^\n;{{}}]*\bto\b[^\n;{{}}]*\b{s_re}\b", stmt)
                )
                if fwd or rev:
                    return {
                        "witness_type": "source_statement_fallback",
                        "statement": re.sub(r"\s+", " ", stmt).strip()[:140],
                    }
    return None


def _audit_explicit_connections_and_flows(
    *,
    sentences: list[str],
    graph: _PilotGraphIndex,
    clean_source: str,
) -> list[dict[str, Any]]:
    obligations: list[dict[str, Any]] = []
    candidates = _extract_connection_flow_candidates(sentences)

    for cand in candidates:
        s_idx = cand["sentence_idx"]
        sent = cand["sentence"]
        src_p = cand["src_phrase"]
        dst_p = cand["dst_phrase"]
        directed = bool(cand["directed"])
        prefer_flow = bool(cand["prefer_flow"])
        oid = f"conn_flow::s{s_idx}::{_norm_phrase_key(src_p)}::{_norm_phrase_key(dst_p)}"
        arrow = "->" if directed else "<->"
        target_str = f"{src_p} {arrow} {dst_p}"

        if not graph.available:
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "explicit_connection_or_flow",
                    "category": "connection_flow",
                    "status": "unverifiable",
                    "confidence": "info",
                    "requirement_sentence": sent,
                    "target": target_str,
                    "message": (
                        f"Pilot semantic_model is unavailable; cannot verify connection/flow `{target_str}`."
                    ),
                    "details": {"reason": "no_semantic_model", "src_phrase": src_p, "dst_phrase": dst_p},
                    "witness": None,
                }
            )
            continue

        src_res = graph.resolve_endpoint(src_p, allowed_kinds=_STRUCT_ENDPOINT_KINDS)
        tgt_res = graph.resolve_endpoint(dst_p, allowed_kinds=_STRUCT_ENDPOINT_KINDS)

        if not (src_res["resolved"] and tgt_res["resolved"]):
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "explicit_connection_or_flow",
                    "category": "connection_flow",
                    "status": "unverifiable",
                    "confidence": "info",
                    "requirement_sentence": sent,
                    "target": target_str,
                    "message": (
                        f"Cannot reliably locate both endpoints (`{src_p}` resolved={src_res['resolved']}, "
                        f"`{dst_p}` resolved={tgt_res['resolved']}) in Pilot semantic_model."
                    ),
                    "details": {
                        "reason": "endpoint_unlocated",
                        "src_phrase": src_p,
                        "dst_phrase": dst_p,
                        "src_resolved": src_res["resolved"],
                        "dst_resolved": tgt_res["resolved"],
                        "src_labels": src_res["labels"],
                        "dst_labels": tgt_res["labels"],
                    },
                    "witness": None,
                }
            )
            continue

        # Guard: if both phrases accidentally resolve to the exact same entity set, do not emit false missing
        if src_res["matched_ids"] == tgt_res["matched_ids"]:
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "explicit_connection_or_flow",
                    "category": "connection_flow",
                    "status": "unverifiable",
                    "confidence": "info",
                    "requirement_sentence": sent,
                    "target": target_str,
                    "message": f"Both `{src_p}` and `{dst_p}` resolved to the same model entity set.",
                    "details": {"reason": "same_entity_resolution", "labels": src_res["labels"]},
                    "witness": None,
                }
            )
            continue

        witness = graph.find_connection_witness(
            src_res,
            tgt_res,
            directed=directed,
            prefer_flow=prefer_flow,
        )
        if witness is None:
            witness = _check_source_connection_fallback(
                clean_source,
                src_res["labels"],
                tgt_res["labels"],
                directed=directed,
                prefer_flow=prefer_flow,
            )

        if witness is not None:
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "explicit_connection_or_flow",
                    "category": "connection_flow",
                    "status": "covered",
                    "confidence": "info",
                    "requirement_sentence": sent,
                    "target": target_str,
                    "message": (
                        f"Verified connection/flow `{target_str}` via {witness.get('witness_type')} "
                        f"({witness.get('relation_kind') or witness.get('definition_kind') or 'source'})."
                    ),
                    "details": {
                        "src_labels": src_res["labels"],
                        "dst_labels": tgt_res["labels"],
                        "directed": directed,
                    },
                    "witness": witness,
                }
            )
        else:
            missing_kind_note = (
                "no FlowUsage, SuccessionFlowUsage, or flow-bearing InterfaceDefinition/InterfaceUsage transferring between them "
                "(a bare structural `connect` without a flow does not satisfy an explicit transfer/flow obligation)."
                if prefer_flow
                else "no ConnectionUsage, FlowUsage, InterfaceUsage, BindingConnectorAsUsage, or AllocationUsage linking them."
            )
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "explicit_connection_or_flow",
                    "category": "connection_flow",
                    "status": "missing",
                    "confidence": "high",
                    "requirement_sentence": sent,
                    "target": f"{', '.join(src_res['labels'])} {arrow} {', '.join(tgt_res['labels'])}",
                    "message": (
                        f"Specification requires explicit {'flow/transfer' if prefer_flow else 'connection/flow'} `{target_str}` "
                        f"(located endpoints: {src_res['labels']} and {tgt_res['labels']}), "
                        f"but Pilot semantic_model contains {missing_kind_note}"
                    ),
                    "details": {
                        "src_phrase": src_p,
                        "dst_phrase": dst_p,
                        "src_labels": src_res["labels"],
                        "dst_labels": tgt_res["labels"],
                        "directed": directed,
                        "prefer_flow": prefer_flow,
                    },
                    "witness": None,
                }
            )

    return obligations


# ---------------------------------------------------------------------------
# Obligation Class 2: Explicit State Transition
# ---------------------------------------------------------------------------

_TRANS_CUE_RE = re.compile(
    r"\b(?:transition|transitions|transitioning|state|states|moves?\s+from|routes?\s+execution\s+from|returns?\s+to)\b",
    re.IGNORECASE,
)

# 2A: `transition(s) from <SRC> [when/on/upon/after/if <TRIG>] to <DST>` or `moves/routes execution from <SRC> ... to <DST>`
_TRANS_FROM_TO_RE = re.compile(
    r"\b(?:transition(?:s|ing)?|moves?|routes?\s+execution|goes?|switches?|changes?|advances?)\s+"
    r"from\s+(?P<src>[A-Za-z_][^,;:.!?]{0,55}?)\s+"
    r"(?:(?P<trig_kw>on|when|upon|after|if|receiving|accepting)\s+(?P<trig>[^,;:.!?]{1,55}?)\s+)?"
    r"to\s+(?P<dst>[A-Za-z_][^,;:.!?]{0,55}?)(?=$|[,;:.!?]|\s+(?:when|whenever|on|upon|after|if|while|via|by|and|or|which|that)\b)",
    re.IGNORECASE,
)

# 2B: `from <SRC> [state], <TRIG_CLAUSE> triggers (a|the) transition to <DST>`
_FROM_COMMA_TRANS_RE = re.compile(
    r"\bfrom\s+(?:the\s+)?(?P<src>[A-Za-z_][^,;:.!?]{0,45}?)(?:\s+state)?\s*,\s*"
    r"(?P<trig>[^.;!?]{0,75}?)\s+(?:triggers?\s+(?:a|the)\s+)?transition(?:s|ing)?\s+to\s+"
    r"(?P<dst>[A-Za-z_][^,;:.!?]{0,45}?)(?=$|[,;:.!?]|\s+(?:when|while|and|or|which|that)\b)",
    re.IGNORECASE,
)

# 2C: `<SRC> transitions to <DST> [when/on/upon/after/if <TRIG>]` (verb only, never `the transition to`)
_SRC_TRANS_TO_RE = re.compile(
    r"(?:^|[,;:]\s+|\band\s+)(?:state\s+)?(?P<src>[A-Za-z_][A-Za-z0-9_.\- ]{0,40}?)\s+"
    r"transitions\s+to\s+(?P<dst>[A-Za-z_][^,;:.!?]{0,45}?)"
    r"(?:\s+(?P<trig_kw>when|whenever|on|upon|after|if)\s+(?P<trig>[^,;:.!?]{1,55}?))?"
    r"(?=$|[,;:.!?]|\s+(?:while|and|or|which|that)\b)",
    re.IGNORECASE,
)

# 2D: `from <SRC> ... either ... to <DST1> or ... to <DST2>`
_FROM_EITHER_OR_RE = re.compile(
    r"\bfrom\s+(?:the\s+)?(?P<src>[A-Za-z_][^,;:.!?]{0,35}?)(?:\s+state)?\s+"
    r"(?:either\s+)?[^.;!?]{0,60}?\bto\s+(?P<dst1>[A-Za-z_][^,;:.!?]{0,35}?)\s+or\s+"
    r"[^.;!?]{0,60}?\bto\s+(?P<dst2>[A-Za-z_][^,;:.!?]{0,35}?)(?=$|[,;:.!?])",
    re.IGNORECASE,
)

# 2E: `transition to <DST> ... and returns to <BACK>` (gives explicit <DST> -> <BACK>)
_TRANS_AND_RETURNS_RE = re.compile(
    r"\btransition(?:s|ing)?\s+to\s+(?:the\s+)?(?P<mid>[A-Za-z_][^,;:.!?]{0,35}?)\s+"
    r"[^.;!?]{0,90}?\band\s+returns?\s+to\s+(?:the\s+)?(?P<back>[A-Za-z_][^,;:.!?]{0,35}?)(?=$|[,;:.!?])",
    re.IGNORECASE,
)

# 2F: `links <S1> to <S2> via transition`
_LINKS_VIA_TRANS_RE = re.compile(
    r"\blinks?\s+(?P<src>[A-Za-z_][A-Za-z0-9_.\-]{0,35})\s+to\s+(?P<dst>[A-Za-z_][A-Za-z0-9_.\-]{0,35})\s+via\s+transition\b",
    re.IGNORECASE,
)

_POST_TRIG_RE = re.compile(
    r"\b(?:when|whenever|upon\s+accepting|upon\s+receiving|on|after)\s+(?P<trig>[^,;:.!?]{1,55})",
    re.IGNORECASE,
)


def _extract_state_transition_candidates(sentences: list[str]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str, str]] = set()

    def _add(s_idx: int, sent: str, raw_src: str, raw_dst: str, raw_trig: str | None) -> None:
        src = _clean_endpoint_phrase(raw_src)
        dst = _clean_endpoint_phrase(raw_dst)
        trig = (raw_trig or "").strip(" \t\r\n,.;:")
        # Strip trailing `state` from src/dst when present as a prose noun
        src_no_state = re.sub(r"\s+state$", "", src, flags=re.IGNORECASE).strip() or src
        dst_no_state = re.sub(r"\s+state$", "", dst, flags=re.IGNORECASE).strip() or dst
        if not (
            _is_plausible_endpoint_phrase(src_no_state, allow_state_words=False)
            and _is_plausible_endpoint_phrase(dst_no_state, allow_state_words=True)
        ):
            return
        # Guard against non-state subject/clause fragments captured as `src`
        if re.match(
            r"^(?:receiving|accepting|triggering|executing|performing|sending|when|if|after)\b",
            src_no_state,
            re.IGNORECASE,
        ) or re.search(r"\b(?:sends|triggers|causes|executes|performs|and|or|the|a|an)$", src_no_state, re.IGNORECASE):
            return
        ns, nd = _norm_phrase_key(src_no_state), _norm_phrase_key(dst_no_state)
        if not ns or not nd or ns == nd:
            return
        nt = _norm_phrase_key(trig) if trig else ""
        key = (ns, nd, nt)
        if key in seen_keys:
            return
        seen_keys.add(key)
        candidates.append(
            {
                "sentence_idx": s_idx,
                "sentence": sent,
                "src_phrase": src_no_state,
                "dst_phrase": dst_no_state,
                "trigger_phrase": trig or None,
            }
        )

    for s_idx, sent in enumerate(sentences, start=1):
        if not _TRANS_CUE_RE.search(sent):
            continue

        # 2D: Branching `from <SRC> ... to <DST1> or ... to <DST2>`
        for m in _FROM_EITHER_OR_RE.finditer(sent):
            _add(s_idx, sent, m.group("src"), m.group("dst1"), None)
            _add(s_idx, sent, m.group("src"), m.group("dst2"), None)

        # 2A: `transition/moves/routes from <SRC> ... to <DST>`
        for m in _TRANS_FROM_TO_RE.finditer(sent):
            trig = m.group("trig")
            if not trig:
                # Check trailing `when/whenever/upon/after` immediately following `<dst>`
                tail = sent[m.end() : m.end() + 70]
                tm = _POST_TRIG_RE.match(tail.strip())
                if tm:
                    trig = tm.group("trig")
            _add(s_idx, sent, m.group("src"), m.group("dst"), trig)

        # 2B: `from <SRC> [state], <TRIG> triggers transition to <DST>`
        for m in _FROM_COMMA_TRANS_RE.finditer(sent):
            _add(s_idx, sent, m.group("src"), m.group("dst"), m.group("trig"))

        # 2C: `<SRC> transitions to <DST>`
        for m in _SRC_TRANS_TO_RE.finditer(sent):
            _add(s_idx, sent, m.group("src"), m.group("dst"), m.group("trig"))

        # 2E: `transition to <MID> ... and returns to <BACK>`
        for m in _TRANS_AND_RETURNS_RE.finditer(sent):
            _add(s_idx, sent, m.group("mid"), m.group("back"), None)

        # 2F: `links <S1> to <S2> via transition`
        for m in _LINKS_VIA_TRANS_RE.finditer(sent):
            _add(s_idx, sent, m.group("src"), m.group("dst"), None)

    return candidates


def _verify_transition_trigger(
    *,
    trigger_phrase: str | None,
    matched_edges: list[dict[str, Any]],
    graph: _PilotGraphIndex,
) -> tuple[str, dict[str, Any] | None]:
    """
    Verify optional transition trigger/guard against matched `TransitionUsage` labels.

    Returns `(status, witness)`:
      - `("covered", edge)` when no trigger required OR trigger clearly matches edge label.
      - `("missing", None)` ONLY when trigger resolves unambiguously to a declared signal/event
        or explicit numeric timeout, AND every matched edge has an empty or conflicting label.
      - `("unverifiable", None)` when trigger is free-form prose that cannot be reliably verified.
    """
    if not trigger_phrase:
        return "covered", matched_edges[0]

    # 1. Check explicit numeric timeout trigger (`after 10 s`, `after 5 seconds`)
    timeout_m = re.search(r"\bafter\s+(\d+(?:\.\d+)?)\b", trigger_phrase, re.IGNORECASE)
    if timeout_m:
        num = timeout_m.group(1)
        for edge in matched_edges:
            lbl = str(edge.get("label") or "")
            if re.search(rf"\bafter\b.*\b{re.escape(num)}\b", lbl, re.IGNORECASE):
                return "covered", edge
        return "missing", None

    # 2. Check explicit guard comparison (`x equals 0`, `x > 1`, `x == 0`)
    guard_m = re.search(
        r"\b([A-Za-z_][A-Za-z0-9_]*)\s+(?:equals|==|exceeds|>|>=|<|<=|!=)\s+(-?\d+(?:\.\d+)?)\b",
        trigger_phrase,
        re.IGNORECASE,
    )
    if guard_m:
        var_name, val = guard_m.group(1), guard_m.group(2)
        for edge in matched_edges:
            lbl = str(edge.get("label") or "")
            if re.search(rf"\b{re.escape(var_name)}\b", lbl) and val in lbl:
                return "covered", edge
        return "unverifiable", None

    # 3. Try resolving trigger against declared entities (Signal / Item / Attribute / Action) in Pilot graph
    trig_toks = _content_tokens(trigger_phrase, strip_role_suffix=True)
    if not trig_toks:
        return "covered", matched_edges[0]

    # Direct token match against any edge label first (fast & handles inline signals/guards cleanly!)
    for edge in matched_edges:
        lbl = str(edge.get("label") or "")
        lbl_toks = set(_content_tokens(lbl, strip_role_suffix=False))
        if lbl_toks and (set(trig_toks).issubset(lbl_toks) or any(t in lbl_toks for t in trig_toks if len(t) >= 3)):
            return "covered", edge

    # Check if trigger names a concrete declared ItemDefinition/AttributeDefinition/Signal in the model
    declared_signal_ids: set[str] = set()
    for eid, ent in graph.entities.items():
        if ent.get("kind") not in {"ItemDefinition", "ItemUsage", "AttributeDefinition", "AttributeUsage", "OccurrenceDefinition"}:
            continue
        ename = str(ent.get("name") or "")
        etoks = set(_content_tokens(ename, strip_role_suffix=True))
        if etoks and set(trig_toks) == etoks:
            declared_signal_ids.add(eid)

    if declared_signal_ids:
        # We have a concrete declared signal in the model, yet none of the matched edges mention it!
        return "missing", None

    # Trigger is free-form prose that cannot be reliably mapped to a model symbol -> unverifiable!
    return "unverifiable", None


def _audit_explicit_state_transitions(
    *,
    sentences: list[str],
    graph: _PilotGraphIndex,
) -> list[dict[str, Any]]:
    obligations: list[dict[str, Any]] = []
    candidates = _extract_state_transition_candidates(sentences)

    for cand in candidates:
        s_idx = cand["sentence_idx"]
        sent = cand["sentence"]
        src_p = cand["src_phrase"]
        dst_p = cand["dst_phrase"]
        trig_p = cand["trigger_phrase"]
        oid_parts = ["state_trans", f"s{s_idx}", _norm_phrase_key(src_p), _norm_phrase_key(dst_p)]
        if trig_p:
            oid_parts.append(_norm_phrase_key(trig_p)[:32])
        oid = "::".join(oid_parts)
        target_str = f"{src_p} -> {dst_p}" + (f" [trigger: {trig_p}]" if trig_p else "")

        if not graph.available:
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "explicit_state_transition",
                    "category": "state_transition",
                    "status": "unverifiable",
                    "confidence": "info",
                    "requirement_sentence": sent,
                    "target": target_str,
                    "message": f"Pilot semantic_model is unavailable; cannot verify state transition `{target_str}`.",
                    "details": {"reason": "no_semantic_model", "src_phrase": src_p, "dst_phrase": dst_p},
                    "witness": None,
                }
            )
            continue

        src_res = graph.resolve_endpoint(src_p, allowed_kinds=_STATE_ENTITY_KINDS, allow_done=False)
        tgt_res = graph.resolve_endpoint(dst_p, allowed_kinds=_STATE_ENTITY_KINDS, allow_done=True)

        if not (src_res["resolved"] and tgt_res["resolved"]):
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "explicit_state_transition",
                    "category": "state_transition",
                    "status": "unverifiable",
                    "confidence": "info",
                    "requirement_sentence": sent,
                    "target": target_str,
                    "message": (
                        f"Cannot reliably locate both states (`{src_p}` resolved={src_res['resolved']}, "
                        f"`{dst_p}` resolved={tgt_res['resolved']}) in Pilot semantic_model."
                    ),
                    "details": {
                        "reason": "state_unlocated",
                        "src_phrase": src_p,
                        "dst_phrase": dst_p,
                        "src_resolved": src_res["resolved"],
                        "dst_resolved": tgt_res["resolved"],
                        "src_labels": src_res["labels"],
                        "dst_labels": tgt_res["labels"],
                    },
                    "witness": None,
                }
            )
            continue

        if src_res["matched_ids"] and src_res["matched_ids"] == tgt_res["matched_ids"]:
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "explicit_state_transition",
                    "category": "state_transition",
                    "status": "unverifiable",
                    "confidence": "info",
                    "requirement_sentence": sent,
                    "target": target_str,
                    "message": f"Both `{src_p}` and `{dst_p}` resolved to the same state entity.",
                    "details": {"reason": "same_state_resolution", "labels": src_res["labels"]},
                    "witness": None,
                }
            )
            continue

        matched_edges = graph.find_transition_witness(src_res, tgt_res)
        if not matched_edges:
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "explicit_state_transition",
                    "category": "state_transition",
                    "status": "missing",
                    "confidence": "high",
                    "requirement_sentence": sent,
                    "target": f"{', '.join(src_res['labels'])} -> {', '.join(tgt_res['labels'])}",
                    "message": (
                        f"Specification requires directed transition `{target_str}` "
                        f"(located states: {src_res['labels']} -> {tgt_res['labels']}), "
                        "but Pilot semantic_model contains no directed TransitionUsage/SuccessionAsUsage "
                        "between those exact endpoints."
                    ),
                    "details": {
                        "src_phrase": src_p,
                        "dst_phrase": dst_p,
                        "trigger_phrase": trig_p,
                        "src_labels": src_res["labels"],
                        "dst_labels": tgt_res["labels"],
                    },
                    "witness": None,
                }
            )
            continue

        trig_status, trig_witness = _verify_transition_trigger(
            trigger_phrase=trig_p,
            matched_edges=matched_edges,
            graph=graph,
        )
        if trig_status == "covered" and trig_witness is not None:
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "explicit_state_transition",
                    "category": "state_transition",
                    "status": "covered",
                    "confidence": "info",
                    "requirement_sentence": sent,
                    "target": target_str,
                    "message": (
                        f"Verified directed transition `{target_str}` via {trig_witness.get('relation_kind')} "
                        f"(label={trig_witness.get('label')!r})."
                    ),
                    "details": {
                        "src_labels": src_res["labels"],
                        "dst_labels": tgt_res["labels"],
                        "trigger_phrase": trig_p,
                    },
                    "witness": trig_witness,
                }
            )
        elif trig_status == "missing":
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "explicit_state_transition",
                    "category": "state_transition",
                    "status": "missing",
                    "confidence": "high",
                    "requirement_sentence": sent,
                    "target": target_str,
                    "message": (
                        f"Directed transition `{src_res['labels']} -> {tgt_res['labels']}` exists, "
                        f"but its label ({[e.get('label') for e in matched_edges]}) omits the verifiable "
                        f"trigger/timeout `{trig_p}` required by the specification."
                    ),
                    "details": {
                        "reason": "trigger_mismatch",
                        "src_labels": src_res["labels"],
                        "dst_labels": tgt_res["labels"],
                        "trigger_phrase": trig_p,
                        "observed_labels": [e.get("label") for e in matched_edges],
                    },
                    "witness": None,
                }
            )
        else:
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "explicit_state_transition",
                    "category": "state_transition",
                    "status": "unverifiable",
                    "confidence": "info",
                    "requirement_sentence": sent,
                    "target": target_str,
                    "message": (
                        f"Directed transition `{src_res['labels']} -> {tgt_res['labels']}` exists, "
                        f"but prose trigger `{trig_p}` cannot be reliably verified against label "
                        f"{[e.get('label') for e in matched_edges]}."
                    ),
                    "details": {
                        "reason": "trigger_unverifiable",
                        "src_labels": src_res["labels"],
                        "dst_labels": tgt_res["labels"],
                        "trigger_phrase": trig_p,
                        "observed_labels": [e.get("label") for e in matched_edges],
                    },
                    "witness": None,
                }
            )

    return obligations


# ---------------------------------------------------------------------------
# Existing High-Precision Structural Rules (Aligned to 3-State Obligation Schema)
# ---------------------------------------------------------------------------


def _check_behavior_flows(
    *,
    requirement_prompt: str,
    clean_source: str,
) -> list[dict[str, Any]]:
    obligations: list[dict[str, Any]] = []
    req_mentions_branch = bool(
        re.search(
            r"\b(?:either|branch\w*|transition\w*|or\s+(?:advance|return|move|go|resume|exit)|state\s+machine)\b",
            requirement_prompt,
            re.IGNORECASE,
        )
    )

    # 1. Flat action def with accept sub-actions linearized into one bare `first ...; then ...;` chain
    for m in _ACTION_DEF_RE.finditer(clean_source):
        name = m.group(1)
        body_info = _extract_brace_body(clean_source, m.end() - 1)
        if not body_info:
            continue
        body, _ = body_info
        has_accept = bool(re.search(r"\baccept\b", body))
        steps = re.findall(rf"\b(first|then)\s+({_IDENT})\s*;", body)
        has_control_branch = bool(re.search(r"\b(?:decide|fork|if\s+.+\s+then)\b", body))
        has_binary_succession = bool(re.search(rf"\bsuccession\b|\bfirst\s+{_IDENT}\s+then\s+{_IDENT}\b", body))
        if has_accept and steps:
            then_targets = [target for kw, target in steps if kw == "then"]
            if (
                not has_control_branch
                and not has_binary_succession
                and any(then_targets.count(t) >= 2 for t in set(then_targets))
            ):
                obligations.append(
                    {
                        "obligation_id": f"struct::behavior_linearized_branch::{name.lower()}",
                        "code": "behavior_linearized_branch",
                        "category": "structural_rule",
                        "status": "missing",
                        "confidence": "high",
                        "requirement_sentence": "",
                        "target": name,
                        "message": (
                            f"`action def {name}` uses a single unbranched `first ...; then ...;` chain where "
                            "multiple `accept` paths revisit the same step sequentially instead of explicit branching "
                            "(`state def` transitions or explicit `first <src> then <dst>` / `decide` branches)."
                        ),
                        "details": {"action_def": name},
                        "witness": None,
                    }
                )
            elif has_control_branch or has_binary_succession:
                obligations.append(
                    {
                        "obligation_id": f"struct::behavior_linearized_branch::{name.lower()}",
                        "code": "behavior_linearized_branch",
                        "category": "structural_rule",
                        "status": "covered",
                        "confidence": "info",
                        "requirement_sentence": "",
                        "target": name,
                        "message": f"`action def {name}` uses explicit branching/succession constructs.",
                        "details": {"action_def": name},
                        "witness": {"witness_type": "ast_explicit_branching", "action_def": name},
                    }
                )

    # 2. State machine with >=3 states but zero transitions
    if req_mentions_branch:
        for m in _STATE_DEF_RE.finditer(clean_source):
            name = m.group(1)
            body_info = _extract_brace_body(clean_source, m.end() - 1)
            if not body_info:
                continue
            body, _ = body_info
            state_count = len(re.findall(rf"\bstate\s+{_IDENT}\b", body))
            trans_count = len(re.findall(r"\btransition\b|\bfirst\s+\w+\s+(?:accept\s+|if\s+|then\s+)", body))
            if state_count >= 3 and trans_count == 0:
                obligations.append(
                    {
                        "obligation_id": f"struct::state_machine_no_transitions::{name.lower()}",
                        "code": "state_machine_no_transitions",
                        "category": "structural_rule",
                        "status": "missing",
                        "confidence": "high",
                        "requirement_sentence": "",
                        "target": name,
                        "message": (
                            f"State container `{name}` declares {state_count} sub-states with zero explicit transitions, "
                            "whereas the specification describes event-driven transitions/branches."
                        ),
                        "details": {"state_container": name, "state_count": state_count},
                        "witness": None,
                    }
                )
            elif state_count >= 3 and trans_count > 0:
                obligations.append(
                    {
                        "obligation_id": f"struct::state_machine_no_transitions::{name.lower()}",
                        "code": "state_machine_no_transitions",
                        "category": "structural_rule",
                        "status": "covered",
                        "confidence": "info",
                        "requirement_sentence": "",
                        "target": name,
                        "message": f"State container `{name}` declares {state_count} sub-states and {trans_count} transitions.",
                        "details": {"state_container": name, "state_count": state_count, "trans_count": trans_count},
                        "witness": {"witness_type": "ast_state_transitions", "trans_count": trans_count},
                    }
                )
    return obligations


def _check_port_directions(
    *,
    requirement_prompt: str,
    clean_source: str,
) -> list[dict[str, Any]]:
    req_directional_ports = bool(
        re.search(r"\bport(?:s)?\b", requirement_prompt, re.IGNORECASE)
        and re.search(
            r"\b(?:directional|input\s+and\s+output|output\s+and\s+input|in/out|transfer\w*|mating)\b",
            requirement_prompt,
            re.IGNORECASE,
        )
    )
    if not req_directional_ports:
        return []

    port_defs_with_features: list[str] = []
    has_directed_feature = False
    for m in _PORT_DEF_RE.finditer(clean_source):
        pname = m.group(1)
        tail_idx = m.end() - 1
        if clean_source[tail_idx] == "{":
            body_info = _extract_brace_body(clean_source, tail_idx)
            if not body_info:
                continue
            body, _ = body_info
            if re.search(r"\b(?:item|attribute|ref|flow)\b", body):
                port_defs_with_features.append(pname)
            if re.search(r"\b(?:in|out|inout)\s+(?:item|attribute|ref|flow|[A-Za-z_])", body):
                has_directed_feature = True

    has_conjugation = bool(re.search(r":\s*~", clean_source))
    if port_defs_with_features and not has_directed_feature and not has_conjugation:
        return [
            {
                "obligation_id": "struct::port_missing_direction",
                "code": "port_missing_direction",
                "category": "structural_rule",
                "status": "missing",
                "confidence": "high",
                "requirement_sentence": "",
                "target": ", ".join(port_defs_with_features),
                "message": (
                    f"Requirement requests directional transfer ports, and `port def` block(s) "
                    f"({', '.join(port_defs_with_features)}) declare features without explicit `in`/`out`/`inout` "
                    "directions or conjugated `~` port usages."
                ),
                "details": {"port_defs": port_defs_with_features},
                "witness": None,
            }
        ]
    if port_defs_with_features and (has_directed_feature or has_conjugation):
        return [
            {
                "obligation_id": "struct::port_missing_direction",
                "code": "port_missing_direction",
                "category": "structural_rule",
                "status": "covered",
                "confidence": "info",
                "requirement_sentence": "",
                "target": ", ".join(port_defs_with_features),
                "message": "Directional port features (`in`/`out`/`inout` or conjugation `~`) are declared.",
                "details": {"port_defs": port_defs_with_features},
                "witness": {
                    "witness_type": "ast_port_direction",
                    "has_directed_feature": has_directed_feature,
                    "has_conjugation": has_conjugation,
                },
            }
        ]
    return []


def _check_constraints_and_variations(
    *,
    requirement_prompt: str,
    raw_source: str,
    clean_source: str,
) -> list[dict[str, Any]]:
    obligations: list[dict[str, Any]] = []
    req_has_formal_rule = bool(
        re.search(
            r"<=|>=|==|!=|\b(?:must\s+not\s+exceed|not\s+exceed|exceeds?|greater\s+than|less\s+than|"
            r"at\s+least|at\s+most|equal\s+to|equals|minimum\s+of|maximum\s+of)\s+[-+]?\d+"
            r"|\b(?:require\s+constraint|formal\s+constraint|constraint\s+expression)\b"
            r"|\bconstraint\s*:",
            requirement_prompt,
            re.IGNORECASE,
        )
    )

    # 1. `requirement def` containing `doc` prose stating an explicit rule/bound but zero formal `constraint` expressions
    if req_has_formal_rule:
        all_reqs: list[str] = []
        doc_only_reqs: list[str] = []
        for m in _REQ_DEF_RE.finditer(clean_source):
            rname = m.group(1)
            all_reqs.append(rname)
            open_idx = m.end() - 1
            clean_body_info = _extract_brace_body(clean_source, open_idx)
            raw_body_info = _extract_brace_body(raw_source, open_idx)
            if not clean_body_info or not raw_body_info:
                continue
            clean_body, _ = clean_body_info
            raw_body, _ = raw_body_info
            has_doc = bool(re.search(r"\bdoc\b|/\*|//", raw_body))
            doc_states_rule = bool(
                re.search(
                    r"<=|>=|==|!=|\b(?:exceed|greater\s+than|less\s+than|at\s+least|at\s+most|"
                    r"exclusively|must\s+(?:not\s+)?(?:exceed|be\s+<=|be\s+>=|select|equal))\b",
                    raw_body,
                    re.IGNORECASE,
                )
            )
            has_formal_constraint = bool(
                re.search(
                    r"\b(?:require\s+constraint|assume\s+constraint|assert\s+constraint|constraint)\b"
                    r"|==|!=|<=|>=|<|>",
                    clean_body,
                )
            )
            if has_doc and doc_states_rule and not has_formal_constraint:
                doc_only_reqs.append(rname)

        has_any_require_constraint = bool(re.search(r"\brequire\s+constraint\b", clean_source))
        if doc_only_reqs and not has_any_require_constraint:
            obligations.append(
                {
                    "obligation_id": "struct::requirement_unformalized",
                    "code": "requirement_unformalized",
                    "category": "structural_rule",
                    "status": "missing",
                    "confidence": "high",
                    "requirement_sentence": "",
                    "target": ", ".join(doc_only_reqs[:5]),
                    "message": (
                        f"Requirement definition(s) ({', '.join(doc_only_reqs[:5])}) document rules only in `doc` prose "
                        "and omit formal `require constraint { ... }` expressions."
                    ),
                    "details": {"doc_only_reqs": doc_only_reqs},
                    "witness": None,
                }
            )
        elif all_reqs:
            obligations.append(
                {
                    "obligation_id": "struct::requirement_unformalized",
                    "code": "requirement_unformalized",
                    "category": "structural_rule",
                    "status": "covered",
                    "confidence": "info",
                    "requirement_sentence": "",
                    "target": ", ".join(all_reqs[:5]),
                    "message": "Declared requirement definitions include formal constraint expressions.",
                    "details": {"requirement_defs": all_reqs},
                    "witness": {"witness_type": "ast_formal_requirement_constraint"},
                }
            )

    # 2. Optional action/part usages + boolean flags + assert constraints where optional action is never referenced
    for m in _PART_DEF_RE.finditer(clean_source):
        pname = m.group(1)
        body_info = _extract_brace_body(clean_source, m.end() - 1)
        if not body_info:
            continue
        body, _ = body_info
        bool_attrs = re.findall(
            rf"\battribute\s+({_IDENT})\s*:\s*(?:ScalarValues::)?Boolean\b",
            body,
        )
        optional_actions = re.findall(
            rf"\b(?:variation\s+)?action\s+({_IDENT})\s*:\s*{_IDENT}\s*\[\s*0\s*\.\.\s*(?:1|\*)\s*\]",
            body,
        )
        if not bool_attrs or not optional_actions:
            continue

        constraint_bodies: list[str] = []
        for cm in re.finditer(rf"\b(?:assert|require|assume)?\s*constraint(?:\s+{_IDENT})?\s*\{{", body):
            c_info = _extract_brace_body(body, cm.end() - 1)
            if c_info:
                constraint_bodies.append(c_info[0])
        if not constraint_bodies:
            continue

        all_c_text = "\n".join(constraint_bodies)
        bool_used = any(re.search(rf"\b{re.escape(b)}\b", all_c_text) for b in bool_attrs)
        uncoupled = [
            act for act in optional_actions if not re.search(rf"\b{re.escape(act)}\b", all_c_text)
        ]
        if bool_used and uncoupled:
            obligations.append(
                {
                    "obligation_id": f"struct::variation_uncoupled_in_constraints::{pname.lower()}",
                    "code": "variation_uncoupled_in_constraints",
                    "category": "structural_rule",
                    "status": "missing",
                    "confidence": "high",
                    "requirement_sentence": "",
                    "target": f"{pname}: {', '.join(uncoupled)}",
                    "message": (
                        f"`part def {pname}` constrains boolean flag(s) ({', '.join(bool_attrs)}) without binding "
                        f"them to optional behavioral usage(s) ({', '.join(uncoupled)}); compatibility rules may be "
                        "unenforced on actual action occurrences."
                    ),
                    "details": {"part_def": pname, "uncoupled_actions": uncoupled},
                    "witness": None,
                }
            )
        elif bool_used:
            obligations.append(
                {
                    "obligation_id": f"struct::variation_uncoupled_in_constraints::{pname.lower()}",
                    "code": "variation_uncoupled_in_constraints",
                    "category": "structural_rule",
                    "status": "covered",
                    "confidence": "info",
                    "requirement_sentence": "",
                    "target": pname,
                    "message": f"`part def {pname}` couples boolean flags with optional behavioral usages in constraints.",
                    "details": {"part_def": pname},
                    "witness": {"witness_type": "ast_variation_constraint_coupling", "part_def": pname},
                }
            )

    return obligations


# ---------------------------------------------------------------------------
# M6 v2 Domain-Agnostic SysML v2 Metamodel Semantic Rules
# ---------------------------------------------------------------------------

_LIFECYCLE_TERM_SPEC_RE = re.compile(
    r"\b(?:forcibly\s+terminat\w+|lifecycle\s+termination|terminate\s+the\s+enclosing|"
    r"terminates?\s+the\s+(?:processor|referenced\s+workflow|enclosing|overall\s+workflow|activity)|"
    r"termination\s+(?:operation|step|action))\b",
    re.IGNORECASE,
)
_ENCLOSING_TERM_SPEC_RE = re.compile(
    r"\bterminate\s+the\s+enclosing\b|\bhalts?\s+all\s+remaining\s+concurrent\s+execution\b",
    re.IGNORECASE,
)
_PORTION_STOPWORDS = frozenset(
    {
        "at",
        "of",
        "with",
        "in",
        "to",
        "from",
        "for",
        "that",
        "and",
        "or",
        "the",
        "a",
        "an",
        "is",
        "are",
        "as",
        "by",
        "on",
        "spanning",
        "values",
        "conditions",
        "boundary",
        "boundaries",
        "semantics",
        "designation",
    }
)
_CONN_DEF_RE = re.compile(rf"\bconnection\s+def\s+({_IDENT})\b[^{{;]*\{{")
_REQ_BLOCK_RE = re.compile(rf"\brequirement(?:\s+def)?\s+(?:<[^>]+>\s*)?({_IDENT})\b[^{{;]*\{{")
_BARE_BINARY_CONNECT_RE = re.compile(
    rf"(?<!\w)connect\s+({_IDENT}(?:\.{_IDENT})*)\s+to\s+({_IDENT}(?:\.{_IDENT})*)\s*;",
)
_PART_CONSTRAINT_SPEC_RE = re.compile(
    r"\b(?:constrained\s+evenly|sets?\s+its\s+local\s+clock|equal\s+to\s+\w+\s+plus|"
    r"parametric\s+[\w-]+\s+constraints?|must\s+hold|enforces?\s+the\s+constraint)\b",
    re.IGNORECASE,
)


def _check_lifecycle_termination(
    *,
    requirement_prompt: str,
    clean_source: str,
    graph: _PilotGraphIndex,
) -> list[dict[str, Any]]:
    if not _LIFECYCLE_TERM_SPEC_RE.search(requirement_prompt):
        return []

    obligations: list[dict[str, Any]] = []
    if graph.available:
        term_ents = [e for e in graph.entities.values() if e.get("kind") == "TerminateActionUsage"]
    else:
        term_ents = [
            {"id": f"ast_term_{i}", "kind": "TerminateActionUsage", "owner_id": None}
            for i, _ in enumerate(re.finditer(r"(?<!\w)terminate\b", clean_source))
        ]

    if not term_ents:
        obligations.append(
            {
                "obligation_id": "lifecycle::terminate_action",
                "code": "missing_terminate_action",
                "category": "lifecycle_semantics",
                "status": "missing",
                "confidence": "high",
                "requirement_sentence": "",
                "target": "TerminateActionUsage",
                "message": (
                    "Specification mandates explicit lifecycle termination, but the model contains zero "
                    "`TerminateActionUsage` (`terminate <target>;` or `terminate;`) actions; termination "
                    "appears stubbed out in empty action definitions or comments."
                ),
                "details": {"terminate_count": 0},
                "witness": None,
            }
        )
        return obligations

    obligations.append(
        {
            "obligation_id": "lifecycle::terminate_action",
            "code": "missing_terminate_action",
            "category": "lifecycle_semantics",
            "status": "covered",
            "confidence": "info",
            "requirement_sentence": "",
            "target": "TerminateActionUsage",
            "message": f"Model includes {len(term_ents)} formal `TerminateActionUsage` element(s).",
            "details": {"terminate_count": len(term_ents)},
            "witness": {
                "witness_type": "pilot_terminate_action",
                "terminate_ids": [e.get("id") for e in term_ents[:5]],
            },
        }
    )

    # Check enclosing-activity termination scope when spec explicitly mandates terminating the enclosing activity
    if _ENCLOSING_TERM_SPEC_RE.search(requirement_prompt) and graph.available:
        enclosing_term_ids: list[str] = []
        trapped_helper_names: list[str] = []
        for te in term_ents:
            tid = str(te.get("id") or "")
            ow = graph.entities.get(str(te.get("owner_id") or ""))
            # Check if `terminate` has an explicit target expression/child or sits directly in an enclosing activity
            term_children = [
                e for e in graph.entities.values() if str(e.get("owner_id") or "") == tid
            ]
            has_explicit_target = any(
                c.get("kind") in {"FeatureReferenceExpression", "FeatureChainExpression", "ReferenceUsage"}
                for c in term_children
            )
            if has_explicit_target:
                enclosing_term_ids.append(tid)
                continue
            if ow and ow.get("kind") == "ActionDefinition":
                siblings = [
                    e
                    for e in graph.entities.values()
                    if str(e.get("owner_id") or "") == str(ow.get("id") or "")
                    and str(e.get("id") or "") != tid
                ]
                if any(s.get("kind") in {"ForkNode", "ActionUsage", "SuccessionAsUsage"} for s in siblings):
                    enclosing_term_ids.append(tid)
                else:
                    trapped_helper_names.append(str(ow.get("name") or ow.get("id") or "helper"))
            else:
                enclosing_term_ids.append(tid)

        if not enclosing_term_ids and trapped_helper_names:
            obligations.append(
                {
                    "obligation_id": "lifecycle::terminate_enclosing_scope",
                    "code": "terminate_wrong_enclosing_scope",
                    "category": "lifecycle_semantics",
                    "status": "missing",
                    "confidence": "high",
                    "requirement_sentence": "",
                    "target": ", ".join(dict.fromkeys(trapped_helper_names)),
                    "message": (
                        f"Bare `terminate;` is encapsulated inside separate helper action definition(s) "
                        f"({', '.join(dict.fromkeys(trapped_helper_names))}), which only terminates the helper "
                        "sub-action itself rather than the enclosing monitored activity. Place `action <name> terminate;` "
                        "(or `terminate <target>;`) directly inside the enclosing `action def`."
                    ),
                    "details": {"trapped_helpers": trapped_helper_names},
                    "witness": None,
                }
            )
        else:
            obligations.append(
                {
                    "obligation_id": "lifecycle::terminate_enclosing_scope",
                    "code": "terminate_wrong_enclosing_scope",
                    "category": "lifecycle_semantics",
                    "status": "covered",
                    "confidence": "info",
                    "requirement_sentence": "",
                    "target": "enclosing_terminate",
                    "message": "Terminate action is properly scoped to the enclosing activity or explicit target.",
                    "details": {"enclosing_terminate_ids": enclosing_term_ids},
                    "witness": {
                        "witness_type": "pilot_enclosing_terminate",
                        "terminate_ids": enclosing_term_ids[:5],
                    },
                }
            )

    return obligations


def _check_temporal_and_event_kinds(
    *,
    requirement_prompt: str,
    clean_source: str,
    graph: _PilotGraphIndex,
) -> list[dict[str, Any]]:
    obligations: list[dict[str, Any]] = []

    # 1. Named `snapshot <name>` / `timeslice <name>` degraded to plain `occurrence <name>`
    named_portions: list[tuple[str, str]] = []
    seen_portions: set[tuple[str, str]] = set()
    for kind, pattern in (
        ("snapshot", r"\b(?:individual\s+)?snapshot\s+([A-Za-z_][A-Za-z0-9_]*)\b"),
        ("timeslice", r"\b(?:individual\s+)?timeslice\s+(?:named\s+)?([A-Za-z_][A-Za-z0-9_]*)\b"),
    ):
        for m in re.finditer(pattern, requirement_prompt):
            nm = m.group(1)
            if nm.lower() in _PORTION_STOPWORDS:
                continue
            key = (kind, nm.lower())
            if key in seen_portions:
                continue
            seen_portions.add(key)
            named_portions.append((kind, nm))

    for kind, nm in named_portions:
        has_correct = bool(
            re.search(rf"\b(?:individual\s+)?{kind}\s+(?:occurrence\s+)?{re.escape(nm)}\b", clean_source)
        )
        has_plain_occ = bool(
            re.search(rf"\b(?:individual\s+)?occurrence\s+{re.escape(nm)}\b", clean_source)
        )
        oid = f"temporal::portion_kind::{kind}::{nm.lower()}"
        if has_correct:
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "temporal_portion_degraded_to_occurrence",
                    "category": "temporal_semantics",
                    "status": "covered",
                    "confidence": "info",
                    "requirement_sentence": "",
                    "target": f"{kind} {nm}",
                    "message": f"Named temporal portion `{kind} {nm}` uses explicit `{kind}` semantics.",
                    "details": {"kind": kind, "name": nm},
                    "witness": {"witness_type": f"ast_{kind}_usage", "name": nm},
                }
            )
        elif has_plain_occ:
            obligations.append(
                {
                    "obligation_id": oid,
                    "code": "temporal_portion_degraded_to_occurrence",
                    "category": "temporal_semantics",
                    "status": "missing",
                    "confidence": "high",
                    "requirement_sentence": "",
                    "target": f"{kind} {nm}",
                    "message": (
                        f"Specification explicitly designates `{nm}` as a `{kind}`, but the model declares it as "
                        f"a generic `occurrence {nm}` instead of `{kind} {nm}` (or `individual {kind} {nm}`)."
                    ),
                    "details": {"expected_kind": kind, "name": nm},
                    "witness": None,
                }
            )

    # 2. Explicit `event occurrence(s)` degraded to plain `OccurrenceUsage`
    if re.search(r"\bevent\s+occurrence(?:s)?\b", requirement_prompt, re.IGNORECASE):
        if graph.available:
            event_occ_ids = [
                str(e.get("id")) for e in graph.entities.values() if e.get("kind") == "EventOccurrenceUsage"
            ]
            plain_occ_count = sum(
                1 for e in graph.entities.values() if e.get("kind") == "OccurrenceUsage"
            )
        else:
            event_occ_ids = [
                f"ast_ev_{i}" for i, _ in enumerate(re.finditer(r"\bevent\s+occurrence\b", clean_source))
            ]
            plain_occ_count = len(re.findall(r"(?<!event\s)\boccurrence\s+[A-Za-z_]", clean_source))

        if event_occ_ids:
            obligations.append(
                {
                    "obligation_id": "temporal::event_occurrence_kind",
                    "code": "event_occurrence_degraded_to_occurrence",
                    "category": "temporal_semantics",
                    "status": "covered",
                    "confidence": "info",
                    "requirement_sentence": "",
                    "target": "EventOccurrenceUsage",
                    "message": f"Model includes {len(event_occ_ids)} formal `event occurrence` usage(s).",
                    "details": {"event_occurrence_count": len(event_occ_ids)},
                    "witness": {
                        "witness_type": "pilot_event_occurrence",
                        "event_occurrence_ids": event_occ_ids[:5],
                    },
                }
            )
        elif plain_occ_count > 0:
            obligations.append(
                {
                    "obligation_id": "temporal::event_occurrence_kind",
                    "code": "event_occurrence_degraded_to_occurrence",
                    "category": "temporal_semantics",
                    "status": "missing",
                    "confidence": "high",
                    "requirement_sentence": "",
                    "target": "EventOccurrenceUsage",
                    "message": (
                        "Specification explicitly requires `event occurrence` usages, but the model declares only "
                        "plain composite `occurrence` usages (`EventOccurrenceUsage == 0`). Use `event occurrence`."
                    ),
                    "details": {"plain_occurrence_count": plain_occ_count, "event_occurrence_count": 0},
                    "witness": None,
                }
            )

    return obligations


def _check_structured_control_flow(
    *,
    requirement_prompt: str,
    clean_source: str,
    graph: _PilotGraphIndex,
) -> list[dict[str, Any]]:
    req_loop = bool(
        re.search(
            r"\b(?:while[\s-]loop|for[\s-]loop|unconditional\s+loop|loop\s+step)\b",
            requirement_prompt,
            re.IGNORECASE,
        )
    )
    req_cond = bool(
        re.search(
            r"\b(?:multi[\s-]branch\s+conditional|if\s+.{1,40}\s+else\s+if|conditional\s+step)\b",
            requirement_prompt,
            re.IGNORECASE,
        )
    )
    if not (req_loop or req_cond):
        return []

    if graph.available:
        loop_ids = [
            str(e.get("id"))
            for e in graph.entities.values()
            if e.get("kind") in {"WhileLoopActionUsage", "ForLoopActionUsage"}
        ]
        if_ids = [
            str(e.get("id"))
            for e in graph.entities.values()
            if e.get("kind") in {"IfActionUsage", "DecisionNode"}
        ]
    else:
        loop_ids = []
        if_ids = []

    has_loop = bool(loop_ids) or bool(
        re.search(r"\b(?:while|loop|for)\s*(?:\(|[A-Za-z_])", clean_source)
    )
    has_if = bool(if_ids) or bool(re.search(r"(?<!\w)if\s+", clean_source))

    missing_parts: list[str] = []
    if req_loop and not has_loop:
        missing_parts.append("loop/while/for action")
    if req_cond and not has_if:
        missing_parts.append("if/else conditional action")

    if missing_parts:
        return [
            {
                "obligation_id": "behavior::structured_control_flow",
                "code": "stubbed_control_flow_action",
                "category": "behavior_semantics",
                "status": "missing",
                "confidence": "high",
                "requirement_sentence": "",
                "target": ", ".join(missing_parts),
                "message": (
                    f"Specification explicitly mandates structured control flow ({', '.join(missing_parts)}), "
                    "but the model contains zero formal SysML v2 control-flow constructs (such as `if ... else`, "
                    "`while ...`, `loop ... until`, `for ... in`, `assign ... := ...`, and `first ... then ...`), "
                    "leaving behavior stubbed out in comments or plain actions."
                ),
                "details": {"missing_constructs": missing_parts},
                "witness": None,
            }
        ]

    return [
        {
            "obligation_id": "behavior::structured_control_flow",
            "code": "stubbed_control_flow_action",
            "category": "behavior_semantics",
            "status": "covered",
            "confidence": "info",
            "requirement_sentence": "",
            "target": "structured_control_flow",
            "message": "Model includes formal structured control-flow constructs matching the specification.",
            "details": {"loop_ids": loop_ids[:5], "if_ids": if_ids[:5]},
            "witness": {
                "witness_type": "pilot_or_ast_control_flow",
                "has_loop": has_loop,
                "has_if": has_if,
            },
        }
    ]


def _check_part_constraints_and_req_groups(
    *,
    requirement_prompt: str,
    clean_source: str,
    graph: _PilotGraphIndex,
) -> list[dict[str, Any]]:
    obligations: list[dict[str, Any]] = []

    # 1. Unasserted `ConstraintUsage` owned directly by `PartDefinition` / `PartUsage`
    spec_allows_unasserted = bool(re.search(r"\bunasserted\b", requirement_prompt, re.IGNORECASE))
    spec_requires_part_enforcement = bool(_PART_CONSTRAINT_SPEC_RE.search(requirement_prompt))

    if not spec_allows_unasserted and graph.available:
        by_owner: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(
            lambda: {"unasserted": [], "asserted": []}
        )
        for e in graph.entities.values():
            kd = e.get("kind")
            if kd not in {"ConstraintUsage", "AssertConstraintUsage"}:
                continue
            ow = graph.entities.get(str(e.get("owner_id") or ""))
            if not ow or ow.get("kind") not in {"PartDefinition", "PartUsage"}:
                continue
            ow_name = str(ow.get("name") or ow.get("id") or "")
            if not ow_name:
                continue
            if kd == "AssertConstraintUsage":
                by_owner[ow_name]["asserted"].append(e)
            else:
                cname = str(e.get("name") or "")
                # Skip if asserted elsewhere by name
                if cname and re.search(
                    rf"\bassert\s+(?:constraint\s+)?(?:[\w:]+::)?{re.escape(cname)}\b",
                    clean_source,
                ):
                    by_owner[ow_name]["asserted"].append(e)
                else:
                    by_owner[ow_name]["unasserted"].append(e)

        for ow_name, buckets in sorted(by_owner.items()):
            unasserted = buckets["unasserted"]
            asserted = buckets["asserted"]
            # High-precision trigger: either mixed (part already uses `assert constraint` elsewhere,
            # so omitting `assert` is a clear oversight like Transport2.currentTimeEquation),
            # OR spec explicitly states part-level enforcement (like Wheel bolt pattern constraints).
            if not (asserted or spec_requires_part_enforcement):
                continue
            oid = f"constraint::asserted_part_constraints::{ow_name.lower()}"
            if unasserted:
                c_names = [str(e.get("name") or e.get("id")) for e in unasserted[:5]]
                obligations.append(
                    {
                        "obligation_id": oid,
                        "code": "unasserted_part_constraint",
                        "category": "constraint_semantics",
                        "status": "missing",
                        "confidence": "high",
                        "requirement_sentence": "",
                        "target": f"{ow_name}: {', '.join(c_names)}",
                        "message": (
                            f"`{ow_name}` declares unasserted `constraint` usage(s) ({', '.join(c_names)}) "
                            "without `assert`. In SysML v2, bare `constraint` inside a part does not enforce "
                            "the predicate; use `assert constraint`."
                        ),
                        "details": {"owner": ow_name, "unasserted_constraints": c_names},
                        "witness": None,
                    }
                )
            elif asserted:
                c_names = [str(e.get("name") or e.get("id")) for e in asserted[:5]]
                obligations.append(
                    {
                        "obligation_id": oid,
                        "code": "unasserted_part_constraint",
                        "category": "constraint_semantics",
                        "status": "covered",
                        "confidence": "info",
                        "requirement_sentence": "",
                        "target": ow_name,
                        "message": f"All constraint usages owned by `{ow_name}` are properly asserted.",
                        "details": {"owner": ow_name, "asserted_constraints": c_names},
                        "witness": {
                            "witness_type": "pilot_assert_constraint",
                            "owner": ow_name,
                            "asserted_constraints": c_names,
                        },
                    }
                )

    # 2. Requirement group mandating sub-requirements by reference using `ref requirement` instead of `require`
    if re.search(
        r"\bmandates?\b.{0,140}\bby\s+reference\b|\brequirement\s+group\b.{0,140}\bmandates?\b",
        requirement_prompt,
        re.IGNORECASE,
    ):
        for m in _REQ_BLOCK_RE.finditer(clean_source):
            rname = m.group(1)
            body_info = _extract_brace_body(clean_source, m.end() - 1)
            if not body_info:
                continue
            body, _ = body_info
            ref_reqs = re.findall(rf"\bref\s+requirement\s+({_IDENT})\b", body)
            req_clauses = re.findall(rf"\brequire\s+(?!constraint\b)({_IDENT})\b", body)
            if len(ref_reqs) < 2 and len(req_clauses) < 2:
                continue
            oid = f"constraint::requirement_group_require::{rname.lower()}"
            if len(ref_reqs) >= 2 and not req_clauses:
                obligations.append(
                    {
                        "obligation_id": oid,
                        "code": "requirement_group_missing_require",
                        "category": "constraint_semantics",
                        "status": "missing",
                        "confidence": "high",
                        "requirement_sentence": "",
                        "target": f"{rname} ({', '.join(ref_reqs[:5])})",
                        "message": (
                            f"Requirement group `{rname}` declares {len(ref_reqs)} non-composite `ref requirement` "
                            "usages without `require`. In SysML v2, mandating referenced requirements in a "
                            "requirement group requires `require <ReqName>;` (RequirementConstraintMembership)."
                        ),
                        "details": {"requirement_group": rname, "ref_requirements": ref_reqs},
                        "witness": None,
                    }
                )
            elif req_clauses:
                obligations.append(
                    {
                        "obligation_id": oid,
                        "code": "requirement_group_missing_require",
                        "category": "constraint_semantics",
                        "status": "covered",
                        "confidence": "info",
                        "requirement_sentence": "",
                        "target": rname,
                        "message": f"Requirement group `{rname}` formally mandates referenced requirements with `require`.",
                        "details": {"requirement_group": rname, "require_targets": req_clauses},
                        "witness": {
                            "witness_type": "ast_requirement_group_require",
                            "requirement_group": rname,
                            "require_targets": req_clauses[:6],
                        },
                    }
                )

    return obligations


def _check_multicausation_and_multiplicities(
    *,
    requirement_prompt: str,
    clean_source: str,
) -> list[dict[str, Any]]:
    obligations: list[dict[str, Any]] = []

    # 1. Multi-causation split into >=2 bare untyped binary `connect A to Z; connect B to Z;`
    if re.search(r"\bmulti[\s-]causation\b|\bjointly\s+act\s+as\s+causes\b", requirement_prompt, re.IGNORECASE):
        has_nary_conn = False
        for cm in _CONN_DEF_RE.finditer(clean_source):
            binfo = _extract_brace_body(clean_source, cm.end() - 1)
            if binfo:
                end_cnt = len(re.findall(r"(?<!\w)end\b[^;]*;", binfo[0]))
                if end_cnt >= 3:
                    has_nary_conn = True
                    break
        has_mc_construct = has_nary_conn or bool(
            re.search(
                r"\b[A-Za-z_]*[Mm]ulti[Cc]ausation[A-Za-z0-9_]*\b|#multicausation\b|"
                r"\b[A-Za-z_]*[Jj]oint[Cc]ausation[A-Za-z0-9_]*\b",
                clean_source,
            )
        )
        # Count bare untyped binary connects sharing a target
        tgt_counts: dict[str, list[str]] = defaultdict(list)
        for m in _BARE_BINARY_CONNECT_RE.finditer(clean_source):
            # Exclude typed `connection foo : Type connect ...`
            prefix = clean_source[max(0, m.start() - 80) : m.start()]
            if re.search(r"\b(?:connection|interface|flow)\b[^;{}]*$", prefix):
                continue
            tgt_counts[m.group(2).lower()].append(m.group(1))
        convergent = {t: srcs for t, srcs in tgt_counts.items() if len(srcs) >= 2}

        if has_mc_construct:
            obligations.append(
                {
                    "obligation_id": "relation::multicausation_connection",
                    "code": "split_multicausation_connection",
                    "category": "relation_semantics",
                    "status": "covered",
                    "confidence": "info",
                    "requirement_sentence": "",
                    "target": "Multicausation",
                    "message": "Model encodes multi-causation via an n-ary or dedicated multi-causation connection.",
                    "details": {"has_nary_conn": has_nary_conn},
                    "witness": {"witness_type": "ast_multicausation_connection", "has_nary_conn": has_nary_conn},
                }
            )
        elif convergent:
            tgt, srcs = next(iter(convergent.items()))
            obligations.append(
                {
                    "obligation_id": "relation::multicausation_connection",
                    "code": "split_multicausation_connection",
                    "category": "relation_semantics",
                    "status": "missing",
                    "confidence": "high",
                    "requirement_sentence": "",
                    "target": f"({', '.join(srcs)}) -> {tgt}",
                    "message": (
                        f"Specification requires a joint multi-causation relationship, but the model splits causes "
                        f"({', '.join(srcs)}) into separate untyped binary `connect ... to {tgt};` statements "
                        "with no n-ary (`>=3` ends) or `Multicausation` connection definition."
                    ),
                    "details": {"convergent_target": tgt, "sources": srcs},
                    "witness": None,
                }
            )

    # 2. Connection end multiplicity offloaded to non-`end` proxy `item`/`part` inside `connection def`
    if re.search(r"\b(?:zero\s+or\s+one|zero\s+or\s+more|0\.\.1|0\.\.\*)\b", requirement_prompt, re.IGNORECASE):
        for cm in _CONN_DEF_RE.finditer(clean_source):
            cname = cm.group(1)
            binfo = _extract_brace_body(clean_source, cm.end() - 1)
            if not binfo:
                continue
            body, _ = binfo
            ends = re.findall(r"(?<!\w)end\b[^;]*;", body)
            if len(ends) < 2:
                continue
            ends_have_zero_bound = any(
                re.search(r"\[\s*(?:0\s*\.\.\s*(?:1|\*)|\*)\s*\]", e) for e in ends
            )
            proxy_items = re.findall(
                rf"\b(?:item|part)\s+({_IDENT})\s*:\s*{_IDENT}\s*\[\s*0\s*\.\.\s*(?:1|\*)\s*\]",
                body,
            )
            oid = f"relation::connection_end_multiplicity::{cname.lower()}"
            if not ends_have_zero_bound and proxy_items:
                obligations.append(
                    {
                        "obligation_id": oid,
                        "code": "connection_end_multiplicity_offloaded",
                        "category": "relation_semantics",
                        "status": "missing",
                        "confidence": "high",
                        "requirement_sentence": "",
                        "target": f"{cname} (proxy: {', '.join(proxy_items[:3])})",
                        "message": (
                            f"`connection def {cname}` fixes its actual `end` features without `[0..1]`/`[0..*]` "
                            f"multiplicities while placing `[0..1]`/`[0..*]` on separate non-end feature(s) "
                            f"({', '.join(proxy_items[:3])}). Apply crossing multiplicities directly on the `end` declarations."
                        ),
                        "details": {"connection_def": cname, "proxy_features": proxy_items},
                        "witness": None,
                    }
                )
            elif ends_have_zero_bound:
                obligations.append(
                    {
                        "obligation_id": oid,
                        "code": "connection_end_multiplicity_offloaded",
                        "category": "relation_semantics",
                        "status": "covered",
                        "confidence": "info",
                        "requirement_sentence": "",
                        "target": cname,
                        "message": f"`connection def {cname}` specifies optional/unbounded multiplicities directly on `end` features.",
                        "details": {"connection_def": cname},
                        "witness": {"witness_type": "ast_connection_end_multiplicity", "connection_def": cname},
                    }
                )

    # 3. Aggregate total count mis-scoped directly onto a nested child inside a multi-valued parent `[K>=2]`
    m_tot = re.search(
        r"\btotal\s+count\s+of\s+([A-Za-z_]\w*)\s+across\s+all\s+\w+\s+\w+\s+to\s+(\d+)\b",
        requirement_prompt,
        re.IGNORECASE,
    )
    if m_tot:
        tot_n = int(m_tot.group(2))
        nested_bad = re.search(
            rf"\[\s*([2-9]|\d{{2,}})\s*\][^{{}}]*\{{[^{{}}]*\[\s*{tot_n}\s*\]",
            clean_source,
        )
        if nested_bad:
            parent_k = int(nested_bad.group(1))
            obligations.append(
                {
                    "obligation_id": "constraint::nested_aggregate_multiplicity",
                    "code": "nested_aggregate_multiplicity_conflict",
                    "category": "constraint_semantics",
                    "status": "missing",
                    "confidence": "high",
                    "requirement_sentence": m_tot.group(0),
                    "target": f"[{parent_k}] {{ ... [{tot_n}] }}",
                    "message": (
                        f"Specification constrains the aggregate total across all {parent_k} parent parts to {tot_n}, "
                        f"but the model puts `[{tot_n}]` directly on the nested child inside a `[{parent_k}]` parent "
                        f"(yielding {parent_k * tot_n} total instead of {tot_n}). Move the aggregate total constraint "
                        "to the enclosing scope (e.g., an `assert constraint` or aggregate feature bound across parent.child)."
                    ),
                    "details": {"parent_multiplicity": parent_k, "aggregate_total": tot_n},
                    "witness": None,
                }
            )
        elif re.search(rf"\b{tot_n}\b", clean_source):
            obligations.append(
                {
                    "obligation_id": "constraint::nested_aggregate_multiplicity",
                    "code": "nested_aggregate_multiplicity_conflict",
                    "category": "constraint_semantics",
                    "status": "covered",
                    "confidence": "info",
                    "requirement_sentence": m_tot.group(0),
                    "target": f"aggregate_total={tot_n}",
                    "message": f"Aggregate total count ({tot_n}) is not mis-scoped onto a nested multi-valued parent.",
                    "details": {"aggregate_total": tot_n},
                    "witness": {"witness_type": "ast_aggregate_multiplicity_scope", "aggregate_total": tot_n},
                }
            )

    return obligations


def _check_metadata_attachment(
    *,
    requirement_prompt: str,
    clean_source: str,
) -> list[dict[str, Any]]:
    if not re.search(r"\bannotated\s+with\b.{0,80}\bmetadata\b", requirement_prompt, re.IGNORECASE):
        return []

    unattached: list[str] = []
    has_attached = False
    depth = 0
    for line in clean_source.splitlines():
        s = line.strip()
        if not s:
            continue
        is_at_meta = bool(re.match(r"^@[A-Za-z_][\w:]*\b", s))
        is_kw_meta = bool(re.match(r"^metadata\s+[A-Za-z_][\w:]*\b", s))
        if is_at_meta or is_kw_meta:
            if depth == 1 and not re.search(r"\babout\b", s):
                if is_at_meta:
                    unattached.append(s[:60])
            else:
                has_attached = True
        depth += s.count("{") - s.count("}")

    if unattached:
        return [
            {
                "obligation_id": "metadata::attached_metadata_annotation",
                "code": "unattached_package_metadata",
                "category": "metadata_semantics",
                "status": "missing",
                "confidence": "high",
                "requirement_sentence": "",
                "target": unattached[0],
                "message": (
                    f"Standalone `{unattached[0]}` is declared at package scope without an `about <target>` clause. "
                    "In SysML v2, `@Meta { ... }` at package level annotates the enclosing package rather than the "
                    "following declaration; nest it inside the target element's `{ ... }` body or add `about <target>`."
                ),
                "details": {"unattached_metadata": unattached},
                "witness": None,
            }
        ]
    if has_attached:
        return [
            {
                "obligation_id": "metadata::attached_metadata_annotation",
                "code": "unattached_package_metadata",
                "category": "metadata_semantics",
                "status": "covered",
                "confidence": "info",
                "requirement_sentence": "",
                "target": "metadata_annotation",
                "message": "Metadata annotation is properly attached via nesting or an explicit `about` clause.",
                "details": {},
                "witness": {"witness_type": "ast_attached_metadata"},
            }
        ]
    return []


# ---------------------------------------------------------------------------
# Public Entrypoints
# ---------------------------------------------------------------------------


def audit_model_obligations(
    *,
    requirement_prompt: str,
    source: str,
    semantic_model: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Run evidence-grounded three-state (`covered` / `missing` / `unverifiable`) obligation audit
    combining written requirements with Pilot `0.63.1` `semantic_model` and comment-stripped AST.
    """
    if not source or not source.strip():
        return {
            "obligations": [],
            "findings": [],
            "inspection_notes": [],
            "summary": {
                "total_obligations": 0,
                "covered": 0,
                "missing": 0,
                "unverifiable": 0,
                "determinable": 0,
                "by_code": {},
            },
        }

    prose = _strip_base_model_section(requirement_prompt)
    sentences = _split_sentences(prose)
    clean = strip_comments_and_strings(source, mask_single_quotes=True)
    graph = _PilotGraphIndex(semantic_model)

    obligations: list[dict[str, Any]] = []
    obligations.extend(
        _audit_explicit_connections_and_flows(
            sentences=sentences,
            graph=graph,
            clean_source=clean,
        )
    )
    obligations.extend(
        _audit_explicit_state_transitions(
            sentences=sentences,
            graph=graph,
        )
    )
    obligations.extend(_check_behavior_flows(requirement_prompt=prose, clean_source=clean))
    obligations.extend(_check_port_directions(requirement_prompt=prose, clean_source=clean))
    obligations.extend(
        _check_constraints_and_variations(
            requirement_prompt=prose,
            raw_source=source,
            clean_source=clean,
        )
    )
    # M6 v2 domain-agnostic SysML v2 metamodel semantic rules
    obligations.extend(
        _check_lifecycle_termination(
            requirement_prompt=prose,
            clean_source=clean,
            graph=graph,
        )
    )
    obligations.extend(
        _check_temporal_and_event_kinds(
            requirement_prompt=prose,
            clean_source=clean,
            graph=graph,
        )
    )
    obligations.extend(
        _check_structured_control_flow(
            requirement_prompt=prose,
            clean_source=clean,
            graph=graph,
        )
    )
    obligations.extend(
        _check_part_constraints_and_req_groups(
            requirement_prompt=prose,
            clean_source=clean,
            graph=graph,
        )
    )
    obligations.extend(
        _check_multicausation_and_multiplicities(
            requirement_prompt=prose,
            clean_source=clean,
        )
    )
    obligations.extend(
        _check_metadata_attachment(
            requirement_prompt=prose,
            clean_source=clean,
        )
    )

    from research.thesis_agent.retention import evidence_tier
    for ob in obligations:
        ob["evidence_tier"] = evidence_tier(requirement_prompt, ob)

    findings = [
        {
            "evidence_tier": ob["evidence_tier"],
            "obligation_id": ob["obligation_id"],
            "code": ob["code"],
            "category": ob["category"],
            "status": ob["status"],
            "confidence": ob["confidence"],
            "target": ob["target"],
            "message": ob["message"],
            "requirement_sentence": ob.get("requirement_sentence", ""),
            "details": ob.get("details") or {},
        }
        for ob in obligations
        if ob.get("status") == "missing" and ob.get("confidence") == "high"
    ]

    inspection_notes = graph.unconnected_port_notes() if graph.available else []

    by_code: dict[str, dict[str, int]] = {}
    for ob in obligations:
        code = str(ob.get("code") or "unknown")
        st = str(ob.get("status") or "unverifiable")
        bucket = by_code.setdefault(code, {"covered": 0, "missing": 0, "unverifiable": 0, "total": 0})
        if st in bucket:
            bucket[st] += 1
        bucket["total"] += 1

    covered_n = sum(1 for ob in obligations if ob.get("status") == "covered")
    missing_n = sum(1 for ob in obligations if ob.get("status") == "missing")
    unverifiable_n = sum(1 for ob in obligations if ob.get("status") == "unverifiable")

    return {
        "obligations": obligations,
        "findings": findings,
        "inspection_notes": inspection_notes,
        "summary": {
            "total_obligations": len(obligations),
            "covered": covered_n,
            "missing": missing_n,
            "unverifiable": unverifiable_n,
            "determinable": covered_n + missing_n,
            "by_code": by_code,
        },
    }


def audit_valid_model(
    *,
    requirement_prompt: str,
    source: str,
    semantic_model: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """
    Backward-compatible entrypoint returning high-confidence `"missing"` obligations
    used inside ThesisAgent Path D.
    """
    report = audit_model_obligations(
        requirement_prompt=requirement_prompt,
        source=source,
        semantic_model=semantic_model,
    )
    return list(report["findings"])
