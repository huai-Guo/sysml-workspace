"""Unit tests for expanded deterministic semantic evidence coverage across 5 construct families."""

from __future__ import annotations

from types import SimpleNamespace

from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.requirements import check_requirement
from research.thesis_agent.retention import compare_evidence, inspect_clauses
from research.thesis_agent.scope_guard import evaluate_candidate_acceptance
from research.thesis_agent.structural_evidence import extract_obligations


def _state(source: str, entities: list[dict], relations: list[dict] | None = None, valid: bool = True):
    model = (
        {
            "coverage": "authored_elements_and_semantic_relationships",
            "entities": entities,
            "relations": relations or [],
        }
        if valid
        else None
    )
    return SimpleNamespace(
        valid=valid,
        source=source,
        semantic_model=model,
        partial_model=None,
        extracted_ok=True,
        truncated=False,
        error_count=0 if valid else 1,
        syntax_errors=0 if valid else 1,
        semantic_errors=0,
        modeling_total=max(1, len(entities)),
        entity_count=len(entities),
        family_counts={},
        statement_counts={},
        diagnostics=[],
        block_errors={},
        block_sources={},
        audit_high_count=0,
        audit_findings=[],
        obligations=[],
        round_idx=1,
        source_sha256="a" * 64,
    )


def _ent(
    eid: str,
    kind: str,
    name: str | None,
    owner_id: str | None = "e1",
    line: int = 1,
    offset: int = 0,
    length: int = 10,
    **extra,
) -> dict:
    return {
        "id": eid,
        "kind": kind,
        "name": name,
        "qualified_name": f"P::{name}" if name else None,
        "owner_id": owner_id,
        "location": {"line": line, "offset": offset, "length": length, "offset_encoding": "utf-16"},
        **extra,
    }


def test_clause_keys_stable_across_valid_and_invalid_states():
    req = (
        "Specify a model named DemoPkg. "
        "Component Hub exposes port linkPort of type LinkPort. "
        "Assembly contains zero or more slots. "
        "In Car, mass must be less than or equal to massLimit. "
        "States: idle, active, and done. From idle, the system can either move to active or go to done."
    )
    valid_s = _state("package DemoPkg {}", [_ent("e1", "Package", "DemoPkg", owner_id="e0")])
    invalid_s = _state("package DemoPkg {", [], valid=False)
    ev = compare_evidence(req, valid_s, invalid_s)
    assert set(ev["before"].keys()) == set(ev["after"].keys())
    assert len(ev["before"]) >= 6


def test_ownership_renamed_peer_is_at_risk_not_loss():
    req = "Component Hub exposes port linkPort of type LinkPort."
    before = _state(
        "",
        [
            _ent("e1", "PartDefinition", "Hub", owner_id="e0"),
            _ent("e2", "PortUsage", "linkPort", owner_id="e1", types=[{"label": "LinkPort", "implied": False}]),
        ],
    )
    renamed = _state(
        "",
        [
            _ent("e1", "PartDefinition", "Hub", owner_id="e0"),
            _ent("e2", "PortUsage", "altPort", owner_id="e1", types=[{"label": "LinkPort", "implied": False}]),
        ],
    )
    deleted = _state("", [_ent("e1", "PartDefinition", "Hub", owner_id="e0")])
    ev_ren = compare_evidence(req, before, renamed)
    assert not ev_ren["loss"]
    assert ev_ren["at_risk"]

    ev_del = compare_evidence(req, before, deleted)
    assert ev_del["loss"]


def test_multiplicity_star_equivalence_and_contradiction():
    req = "Assembly contains zero or more slots."
    s_0star = _state("", [_ent("e2", "PartUsage", "slots", multiplicity="[0..*]")])
    s_star = _state("", [_ent("e2", "PartUsage", "slots", multiplicity="[*]")])
    s_one = _state("", [_ent("e2", "PartUsage", "slots", multiplicity="[1]")])
    assert compare_evidence(req, s_0star, s_star)["preserved"]
    assert not compare_evidence(req, s_0star, s_star)["loss"]
    assert compare_evidence(req, s_0star, s_one)["loss"]


def test_port_conjugation_and_feature_direction():
    req_c = "Component Sink exposes port rx typed as a mating reversed LinkPort."
    ok_c = _state(
        "",
        [
            _ent("e1", "PartDefinition", "Sink", owner_id="e0"),
            _ent("e2", "PortUsage", "rx", owner_id="e1", types=[{"label": "~LinkPort", "implied": False}]),
        ],
        [
            {
                "kind": "ConjugatedPortTyping",
                "source": {"id": "e2", "label": "rx"},
                "target": {"id": None, "label": "~LinkPort"},
            }
        ],
    )
    drop_c = _state(
        "",
        [
            _ent("e1", "PartDefinition", "Sink", owner_id="e0"),
            _ent("e2", "PortUsage", "rx", owner_id="e1", types=[{"label": "LinkPort", "implied": False}]),
        ],
    )
    assert compare_evidence(req_c, ok_c, drop_c)["loss"]

    req_d = "Port def OutP declares an output item sig."
    ok_d = _state("", [_ent("e2", "ItemUsage", "sig", direction="out")])
    flip_d = _state("", [_ent("e2", "ItemUsage", "sig", direction="in")])
    assert compare_evidence(req_d, ok_d, flip_d)["loss"]


def test_constraint_inequality_equivalent_flip_and_unasserted_loss():
    req = "In Car, mass must be less than or equal to massLimit."
    src_ok = "assert constraint { mass <= massLimit }"
    src_flip = "assert constraint { massLimit >= mass }"
    src_unassert = "constraint { mass <= massLimit }"
    s_ok = _state(src_ok, [_ent("e2", "AssertConstraintUsage", None, offset=0, length=len(src_ok))])
    s_flip = _state(src_flip, [_ent("e2", "AssertConstraintUsage", None, offset=0, length=len(src_flip))])
    s_unassert = _state(src_unassert, [_ent("e2", "ConstraintUsage", None, offset=0, length=len(src_unassert))])
    assert compare_evidence(req, s_ok, s_flip)["preserved"]
    assert compare_evidence(req, s_ok, s_unassert)["loss"]


def test_state_machine_transition_usage_projection():
    req = "States: idle, active, and done. From idle, the system can either move to active or go to done."
    ents = [
        _ent("e1", "StateDefinition", "M", owner_id="e0"),
        _ent("e2", "StateUsage", "idle", owner_id="e1"),
        _ent("e3", "StateUsage", "active", owner_id="e1"),
        _ent("e4", "StateUsage", "done", owner_id="e1"),
        _ent("e5", "TransitionUsage", "t1", owner_id="e1"),
        _ent("e6", "TransitionUsage", "t2", owner_id="e1"),
    ]
    rels_both = [
        {"kind": "TransitionUsage", "semantic_id": "e5", "source": {"id": "e2"}, "target": {"id": "e3"}},
        {"kind": "TransitionUsage", "semantic_id": "e6", "source": {"id": "e2"}, "target": {"id": "e4"}},
    ]
    rels_one = [rels_both[0]]
    s_both = _state("", ents, rels_both)
    s_one = _state("", ents[:5], rels_one)
    assert compare_evidence(req, s_both, s_one)["loss"]
    assert compare_evidence(req, s_one, s_both)["gain"]

    # Inherited state machine (open-world) must NOT trigger false loss
    rels_inherited = [
        *rels_one,
        {"kind": "Subclassification", "source": {"id": "e1"}, "target": {"id": "e99"}},
    ]
    s_inh = _state("", ents[:5], rels_inherited)
    ev_inh = compare_evidence(req, s_both, s_inh)
    assert not ev_inh["loss"]
    assert ev_inh["at_risk"]


def test_clause_change_audit_remains_observational_only():
    """Per OFFLINE_HANDOFF.md, expanded semantic evidence must NOT reject candidates yet."""
    req = "Assembly contains zero or more slots."
    s_before = _state("package P { part slots : S [0..*]; }", [_ent("e2", "PartUsage", "slots", multiplicity="[0..*]")])
    s_after = _state("package P { part slots : S [1]; }", [_ent("e2", "PartUsage", "slots", multiplicity="[1]")])
    assert compare_evidence(req, s_before, s_after)["loss"]
    dec = evaluate_candidate_acceptance(
        best=s_before,
        cand=s_after,
        route_info={},
        config=ThesisAgentConfig(controlled_v2=True),
    )
    assert dec["reason"] != "content_deletion_guard"
    assert dec["reason"] != "clause_change_audit"


def test_no_false_extraction_on_vague_english_prose():
    assert extract_obligations("Provide adequate headroom and graceful recovery.") == []
    s = _state("", [])
    rows = check_requirement("Provide adequate headroom.", "", s)
    assert len(rows) == 1
    assert rows[0]["checks"][0]["status"] == "unverifiable"
    assert all(v["status"] == "unverifiable" for v in inspect_clauses("Provide adequate headroom.", s).values())
