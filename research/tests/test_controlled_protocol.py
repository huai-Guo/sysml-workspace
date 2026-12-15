"""Synthetic checks for the controlled development protocol, with no API calls."""
from dataclasses import replace

import pytest

from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult
from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.scope_guard import (
    build_candidate_snapshot, compute_repair_route_and_scope, content_evidence,
    evaluate_candidate_acceptance, target_progress,
)

CFG = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False)


def snapshot(source, diagnostics=(), entities=10):
    model = None if entities is None else {"entities": [{}] * entities}
    val = SysMLValidationResult(valid=not diagnostics, diagnostics=tuple(diagnostics),
                                partial_model=model if diagnostics else None,
                                semantic_model=None if diagnostics else model)
    return build_candidate_snapshot(round_idx=1, source=source, extracted_ok=True,
                                    truncated=False, val_result=val)


def decide(before, after, cfg=CFG):
    return evaluate_candidate_acceptance(best=before, cand=after, route_info={}, config=cfg)


def test_shared_windows_and_cards_preserve_syntax_sites():
    src = "package P {\npart def A {\npart a\npart b\n}\n}"
    issues = (SysMLDiagnostic("error", "semantic", "unknown", line=1, offset=0),
              *(SysMLDiagnostic("error", "syntax", "missing ';'", line=i, column=1,
                                offset=src.index(tok), code="Syntax")
                for i, tok in [(3, "part a"), (4, "part b")]))
    result = SysMLValidationResult(valid=False, diagnostics=issues)
    def route(mode, revised=True):
        return compute_repair_route_and_scope(
            source=src, extracted_ok=True, truncated=False, val_result=result,
            config=replace(CFG, diagnostic_mode=mode, controlled_v2=revised))
    a, b, c = [route(m) for m in ("raw_flat", "staged_unclustered", "staged_clustered")]
    for key in ("syntax_windows", "retrieval_diagnostics", "diagnostic_cap"):
        assert a[key] == b[key] == c[key]
    assert len(a["prompt_diagnostics"]) == 3
    assert len(route("staged_clustered", False)["prompt_diagnostics"]) == 1
    assert [d["line"] for d in c["prompt_diagnostics"]] == [3, 4]
    with pytest.raises(ValueError):
        route("unknown")


def parts(n):
    return "".join(f"part x{i};" for i in range(n))


@pytest.mark.parametrize("before_n,after_n,trigger", [
    (10, 6, False), (10, 5, True), (7, 2, False), (8, 4, True)])
def test_source_only_strict_cutoff(before_n, after_n, trigger):
    before = snapshot(parts(before_n), [SysMLDiagnostic("error","syntax","missing")])
    after = snapshot(parts(after_n), entities=20)
    assert (decide(before, after)["reason"] == "content_deletion_guard") == trigger
    assert decide(before, after, replace(CFG, enable_content_guard=False))["accepted"]


def test_joint_requires_observed_decrease_and_clean_syntax():
    issue = SysMLDiagnostic("error", "semantic", "type conflict")
    before = snapshot(parts(8), [issue])
    assert decide(before, snapshot(parts(6), entities=8))["accepted"]  # exactly 25%
    assert decide(before, snapshot(parts(5), entities=8))["details"]["trigger"] == "joint_statement_and_entity_drop"
    assert decide(before, snapshot(parts(5), entities=None))["accepted"]
    assert decide(before, snapshot(parts(5), entities=10))["accepted"]
    assert decide(before, snapshot(parts(5), [SysMLDiagnostic("error","syntax","bad")], 1))["reason"] != "content_deletion_guard"
    assert decide(snapshot(parts(4), [issue]), snapshot(parts(2), entities=2))["accepted"]


def test_family_threshold_and_masked_loss_are_distinct():
    before = snapshot(parts(17) + "constraint a; constraint b; constraint c;",
                      [SysMLDiagnostic("error", "syntax", "missing")])
    assert decide(before, snapshot(parts(17)))["accepted"]  # exactly 15%
    assert decide(before, snapshot(parts(16)))["details"]["trigger"] == "critical_family_wipeout"
    masked = snapshot(parts(20))
    assert content_evidence(before, masked)["lost_counts"] == {"constraint_requirement": 3}
    assert decide(before, masked)["accepted"]  # label for review, not automatic semantic loss


def test_target_cannot_be_cleared_by_deleting_the_block_or_moving_the_error():
    def with_errors(names):
        src = "package P { part def A { " + " ".join(f"part x{i}: {n};" for i,n in enumerate(names)) + " } }"
        return snapshot(src, [SysMLDiagnostic("error", "semantic", f"Couldn't resolve reference to Type '{n}'",
                                               offset=src.index(n)) for n in names])
    before = with_errors(["Gone", "Remain"])
    assert target_progress(before, snapshot("package P;"))["resolved"] == 0
    assert decide(before, with_errors(["NewType"]))["reason"] == "static_progress_unverified"
    # Dropping member `x1` to reduce error count MUST be rejected by member_loss_in_edits anti-cheat
    assert decide(before, with_errors(["Remain"]))["reason"] == "static_progress_unverified"
    # Genuinely fixing `x0: Gone` -> `x0: Ok` while preserving both members `x0` and `x1` is accepted
    fixed_src = "package P { part def A { part x0: Ok; part x1: Remain; } }"
    fixed = snapshot(
        fixed_src,
        [SysMLDiagnostic("error", "semantic", "Couldn't resolve reference to Type 'Remain'", offset=fixed_src.index("Remain"))],
    )
    assert decide(before, fixed)["reason"] == "semantic_errors_reduced"
