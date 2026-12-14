"""Formal witnesses for named states and the next-state projection of a flat workflow."""

from __future__ import annotations

import re
from collections import defaultdict
from itertools import pairwise

ID = r"[A-Za-z_][A-Za-z_0-9]*"
_LIST = re.compile(
    rf"(?:States|The state machine (?:has|includes|encompasses) "
    rf"(?:\w+ )?(?:named )?(?:operational )?states|"
    rf"(?:defines?|declares?|contains?|includes?) (?:the )?(?:\w+ )?states):\s*"
    rf"(?P<names>{ID}(?:(?:,\s*(?:and\s+)?|\s+and\s+){ID})+)",
    re.IGNORECASE,
)
_MOVE = r"(?:(?:resume operation by )?(?:transition(?:ing)?(?: back)?|advance|return|move|go) to (?:the )?)"
_BRANCH = re.compile(
    rf"From (?:the )?(?P<source>{ID})(?: (?:mode|state))?, "
    rf"(?:(?:receiving [\w -]+? signal|the system|the controller) can )?(?:either )?"
    rf"{_MOVE}(?P<a>{ID})(?: state)? or {_MOVE}(?P<b>{ID})(?: state)?",
    re.IGNORECASE,
)
_SINGLE = re.compile(
    rf"From (?:the )?(?P<source>{ID})(?: (?:mode|state))?, "
    rf"(?:(?:receiving [\w -]+? signal|the system|the controller|it) (?:can |will |shall |must )?)?"
    rf"(?:transitions?|moves?|advances?|returns?|goes?|transition|move|advance|return|go) to "
    rf"(?:the )?(?P<target>{ID})(?: (?:mode|state))?",
    re.IGNORECASE,
)
_ACTION = re.compile(
    rf"\s*action\s+({ID})\s*(?:;|\{{\s*accept\s+{ID}\s*:\s*{ID}\s*;\s*\}})"
)
_STEP = re.compile(rf"\s*(first|then)\s+({ID})\s*;")


def state_list(sentence):
    found = _LIST.fullmatch(sentence)
    if not found:
        return ()
    return tuple(
        re.split(r",\s*(?:and\s+)?|\s+and\s+", found["names"], flags=re.IGNORECASE)
    )


def _flat_graph(owner, source, states):
    """Accept a complete action body made solely of declarations and explicit successions."""
    loc = owner["location"]
    data = source.encode("utf-16-le")
    text = data[2 * loc["offset"] : 2 * (loc["offset"] + loc["length"])].decode(
        "utf-16-le"
    )
    # Keep quoted tokens opaque so comment-shaped string contents cannot invent edges.
    clean = re.sub(
        r"""//[^\r\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'""",
        lambda m: " " if m[0].startswith("/") else "@",
        text,
    )
    header = re.fullmatch(rf"\s*action\s+def\s+{ID}\s*\{{(.*)\}}\s*", clean, re.DOTALL)
    if not header:
        return None
    body = header[1].rstrip()
    pos = 0
    declared = set()
    while match := _ACTION.match(body, pos):
        if match[1] in declared:
            return None
        declared.add(match[1])
        pos = match.end()
    if not set(states) <= declared:
        return None
    sequence = []
    while match := _STEP.match(body, pos):
        if match[1] != ("then" if sequence else "first") or match[2] not in declared:
            return None
        sequence.append(match[2])
        pos = match.end()
    if not sequence or pos != len(body):
        return None
    graph = defaultdict(set)
    for a, b in pairwise(sequence):
        graph[a].add(b)
    return graph


def _state_machine_graph(owner, entities, relations, states):
    """Build directed next-state graph from Pilot TransitionUsage relations on a state container.

    Returns (graph, is_closed). `is_closed` is True only when the state container
    has no superclassification, no nested opaque behaviors/sub-machines, and every
    owned TransitionUsage resolves between declared child states.
    """
    state_by_id = {
        e["id"]: e["name"]
        for e in entities
        if e.get("owner_id") == owner["id"]
        and e["kind"] == "StateUsage"
        and e.get("name")
    }
    if not set(states) <= set(state_by_id.values()):
        return None, False

    direct_children = [e for e in entities if e.get("owner_id") == owner["id"]]
    allowed_kinds = {
        "StateUsage",
        "TransitionUsage",
        "SuccessionAsUsage",
        "Comment",
        "Documentation",
    }
    has_super = any(
        r.get("kind") in {"Subclassification", "Subsetting", "Redefinition"}
        and (r.get("source") or {}).get("id") == owner["id"]
        for r in relations
    )
    has_nested_substates = any(
        e.get("owner_id") in state_by_id and e["kind"] in {"StateUsage", "TransitionUsage"}
        for e in entities
    )
    is_closed = (
        not has_super
        and not has_nested_substates
        and all(c["kind"] in allowed_kinds for c in direct_children)
    )

    trans_ids = {c["id"] for c in direct_children if c["kind"] == "TransitionUsage"}
    graph = defaultdict(set)
    resolved_trans = set()
    for rel in relations:
        if rel.get("kind") != "TransitionUsage":
            continue
        sem_id = rel.get("semantic_id")
        if sem_id not in trans_ids:
            continue
        src_id = (rel.get("source") or {}).get("id")
        tgt_id = (rel.get("target") or {}).get("id")
        if src_id in state_by_id and tgt_id in state_by_id:
            graph[state_by_id[src_id]].add(state_by_id[tgt_id])
            resolved_trans.add(sem_id)
    if resolved_trans != trans_ids:
        is_closed = False
    return graph, is_closed


def behavior_context(sentences, model, source):
    groups = [names for s in sentences if (names := state_list(s))]
    if len(groups) != 1 or not model:
        return None
    states = groups[0]
    if len(set(states)) != len(states):
        return None
    entities = model["entities"]
    relations = model.get("relations") or []
    choices = []
    for owner in entities:
        if owner["kind"] not in {"StateDefinition", "StateUsage", "ActionDefinition"}:
            continue
        kind = "ActionUsage" if owner["kind"] == "ActionDefinition" else "StateUsage"
        children = [
            e
            for e in entities
            if e["kind"] == kind
            and e.get("owner_id") == owner["id"]
            and e.get("name") in states
        ]
        if len(children) != len(states) or {e["name"] for e in children} != set(states):
            continue
        if kind == "ActionUsage":
            graph = _flat_graph(owner, source, states)
            is_closed = graph is not None
        else:
            graph, is_closed = _state_machine_graph(owner, entities, relations, states)
        choices.append((owner, children, graph, is_closed))
    return (states, choices[0] if len(choices) == 1 else None)


def behavior_checks(sentence, context):
    listing = state_list(sentence)
    branch = _BRANCH.fullmatch(sentence)
    single = _SINGLE.fullmatch(sentence) if not branch else None
    if not listing and not branch and not single:
        return None
    if not context or not context[1]:
        return [
            {
                "check": "state_projection",
                "status": "unverifiable",
                "evidence": [],
                "reason": "ambiguous_or_unsupported_state_representation",
            }
        ]
    states, (owner, children, graph, is_closed) = context
    if listing:
        return [
            {
                "check": "named_behavior_elements",
                "status": "covered",
                "evidence": [
                    {
                        "name": e["qualified_name"],
                        "kind": e["kind"],
                        "line": e["location"]["line"],
                    }
                    for e in children
                ],
                "scope": "named_behavior_nodes_only",
            }
        ]
    if branch:
        start, targets = branch["source"], (branch["a"], branch["b"])
    else:
        start, targets = single["source"], (single["target"],)
    if graph is None or start not in states or not set(targets) <= set(states):
        return [
            {
                "check": "next_state_options",
                "status": "unverifiable",
                "evidence": [],
                "reason": "no_closed_successions_projection",
            }
        ]
    # First reach of another named-state node ends one move. Intermediate accept
    # actions are traversed without testing guards or signal values.
    pending = list(graph.get(start, ()))
    visited = set()
    reachable = set()
    while pending:
        node = pending.pop()
        if node in states:
            reachable.add(node)
        elif node not in visited:
            visited.add(node)
            pending.extend(graph.get(node, ()))
    missing = sorted(set(targets) - reachable)
    if missing and not is_closed:
        status = "unverifiable"
    else:
        status = "missing" if missing else "covered"
    return [
        {
            "check": "next_state_options",
            "status": status,
            "evidence": [
                {"name": owner["qualified_name"], "line": owner["location"]["line"]}
            ],
            "source_node": start,
            "expected": list(targets),
            "observed": sorted(reachable),
            "missing": missing if status == "missing" else [],
            "scope": "directed_next_state_projection",
        },
        {
            "check": "trigger_and_execution_semantics",
            "status": "unverifiable",
            "evidence": [],
            "reason": "projection_ignores_signal_and_execution_conditions",
        },
    ]
