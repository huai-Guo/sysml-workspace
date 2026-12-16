"""Regression tests for layered multi-granularity package-level scoped authorization (M4)."""

from __future__ import annotations

from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult

from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.patch_engine import (
    apply_block_patch_plan,
    build_authorization_plan,
    verify_candidate_boundaries,
)
from research.thesis_agent.scope_guard import (
    build_candidate_snapshot,
    evaluate_candidate_acceptance,
    target_progress,
)


def _utf16_offset(source: str, needle: str) -> int:
    idx = source.index(needle)
    return len(source[:idx].encode("utf-16-le")) // 2


def _diag_at(source: str, needle: str, msg: str = "Semantic error") -> SysMLDiagnostic:
    idx = source.index(needle)
    line = source.count("\n", 0, idx) + 1
    return SysMLDiagnostic(
        severity="error",
        kind="semantic",
        message=msg,
        line=line,
        column=1,
        offset=_utf16_offset(source, needle),
        length=len(needle),
    )


def test_package_semicolon_statement_scoped_and_protects_siblings():
    src = (
        "package Demo {\n"
        "    part def HealthyA { attribute x : Real = 1.0; }\n"
        "    part def HealthyB { attribute y : Real = 2.0; }\n"
        "    satisfy badReq by ghostTarget;\n"
        "    satisfy goodReq by realTarget;\n"
        "}\n"
    )
    val = SysMLValidationResult(valid=False, diagnostics=(_diag_at(src, "badReq"),))
    cfg = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False)
    plan = build_authorization_plan(source=src, val_result=val, config=cfg)

    assert plan["plan_status"] == "scoped_patch_ready"
    assert plan["scope_enforced"] is True
    assert len(plan["errored_package_statements"]) == 1
    assert set(plan["locked_blocks"]) == {"Demo::HealthyA", "Demo::HealthyB"}

    target_q = plan["errored_package_statements"][0]
    # Valid whole-file edit changing ONLY the authorized satisfy line passes
    good_cand = src.replace("satisfy badReq by ghostTarget;", "satisfy fixedReq by realTarget;")
    ok, reason, _ = verify_candidate_boundaries(src, good_cand, plan)
    assert ok is True and reason is None

    # Valid explicit block_patch passes
    raw_patch = f"<<<BLOCK {target_q}>>>\nsatisfy fixedReq by realTarget;\n<<<END>>>"
    spliced, meta = apply_block_patch_plan(
        original_source=src,
        raw_content=raw_patch,
        plan=plan,
        truncated=False,
        patch_protocol="block_patch",
        controlled_v2=True,
    )
    assert meta["ok"] is True
    assert meta["protected_bytes_verified"] is True
    assert spliced == good_cand

    # Out-of-scope edit touching HealthyA MUST be rejected
    bad_blk = good_cand.replace("1.0;", "999.0;")
    ok_b, reason_b, _ = verify_candidate_boundaries(src, bad_blk, plan)
    assert ok_b is False and reason_b == "out_of_scope_modification"

    # Out-of-scope edit touching untouched sibling satisfy statement MUST be rejected
    bad_sib = good_cand.replace("goodReq", "tamperedReq")
    ok_s, reason_s, _ = verify_candidate_boundaries(src, bad_sib, plan)
    assert ok_s is False and reason_s == "out_of_scope_modification"


def test_package_braced_declaration_scoped_and_rejects_package_injection():
    src = (
        "package ConnPkg {\n"
        "    part def A {}\n"
        "    part def B {}\n"
        "    connection cTwo : Link connect (a, b) {\n"
        "        end extra : A;\n"
        "    }\n"
        "}\n"
    )
    val = SysMLValidationResult(valid=False, diagnostics=(_diag_at(src, "end extra : A;"),))
    cfg = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False)
    plan = build_authorization_plan(source=src, val_result=val, config=cfg)

    assert plan["plan_status"] == "scoped_patch_ready"
    assert plan["scope_enforced"] is True
    assert len(plan["errored_package_statements"]) == 1
    q = plan["errored_package_statements"][0]
    assert plan["target_spans"][q]["kind"] == "PackageBracedStatement"

    fixed = src.replace("        end extra : A;\n", "")
    ok, reason, _ = verify_candidate_boundaries(src, fixed, plan)
    assert ok is True and reason is None

    # Injecting an unauthorized nested `package` inside the statement gap MUST fail
    smuggled = src.replace(
        "    connection cTwo : Link connect (a, b) {\n        end extra : A;\n    }",
        "    package Sneaky {}\n    connection cTwo : Link connect (a, b) {}",
    )
    ok_sm, reason_sm, _ = verify_candidate_boundaries(src, smuggled, plan)
    assert ok_sm is False and reason_sm == "unauthorized_package_declaration"


def test_mixed_package_statement_and_block_errors_merge_while_protecting_healthy():
    src = (
        "package Mixed {\n"
        "    part def Healthy { attribute ok : Real = 1.0; }\n"
        "    part def Broken { attribute bad : Missing; }\n"
        "    part def AlsoHealthy { attribute z : Real = 3.0; }\n"
        "    satisfy badReq by ghost;\n"
        "}\n"
    )
    val = SysMLValidationResult(
        valid=False,
        diagnostics=(_diag_at(src, "Missing"), _diag_at(src, "ghost")),
    )
    cfg = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False)
    plan = build_authorization_plan(source=src, val_result=val, config=cfg)

    assert plan["plan_status"] == "scoped_patch_ready"
    assert plan["scope_enforced"] is True
    assert plan["errored_blocks"] == ["Mixed::Broken"]
    assert len(plan["errored_package_statements"]) == 1
    assert set(plan["locked_blocks"]) == {"Mixed::Healthy", "Mixed::AlsoHealthy"}

    good = src.replace("Missing", "Real").replace("ghost", "realObj")
    ok, reason, _ = verify_candidate_boundaries(src, good, plan)
    assert ok is True and reason is None

    bad = good.replace("3.0;", "4.0;")
    ok_b, reason_b, _ = verify_candidate_boundaries(src, bad, plan)
    assert ok_b is False and reason_b == "out_of_scope_modification"


def test_nested_package_statement_and_adjacent_statement_merge():
    src = (
        "package Outer {\n"
        "    part def OuterKeep { attribute k : Real = 1.0; }\n"
        "    package Inner {\n"
        "        part def InnerKeep { attribute m : Real = 2.0; }\n"
        "        satisfy r1 by bad1;\n"
        "        satisfy r2 by bad2;\n"
        "    }\n"
        "}\n"
    )
    val = SysMLValidationResult(
        valid=False,
        diagnostics=(_diag_at(src, "bad1"), _diag_at(src, "bad2")),
    )
    cfg = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False)
    plan = build_authorization_plan(source=src, val_result=val, config=cfg)

    assert plan["plan_status"] == "scoped_patch_ready"
    assert plan["scope_enforced"] is True
    # Adjacent whitespace-only errored statements merged into 1 contiguous span in Outer::Inner
    assert len(plan["errored_package_statements"]) == 1
    assert plan["errored_package_statements"][0].startswith("Outer::Inner::__pkg_stmt_")
    assert set(plan["locked_blocks"]) == {"Outer::OuterKeep", "Outer::Inner::InnerKeep"}

    fixed = src.replace("bad1", "ok1").replace("bad2", "ok2")
    ok, reason, _ = verify_candidate_boundaries(src, fixed, plan)
    assert ok is True and reason is None

    bad_outer = fixed.replace("1.0;", "9.0;")
    ok_o, reason_o, _ = verify_candidate_boundaries(src, bad_outer, plan)
    assert ok_o is False and reason_o == "out_of_scope_modification"


def test_duplicate_block_and_missing_offset_still_strictly_abort():
    dup_src = (
        "package DupPkg {\n"
        "    part def Same { attribute a : Missing; }\n"
        "    part def Same { attribute b : Real; }\n"
        "}\n"
    )
    cfg = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False)
    val_dup = SysMLValidationResult(valid=False, diagnostics=(_diag_at(dup_src, "Missing"),))
    plan_dup = build_authorization_plan(source=dup_src, val_result=val_dup, config=cfg)
    assert plan_dup["plan_status"] == "fallback_ambiguous_scope"
    assert plan_dup["fallback_reason"] == "error_in_duplicate_block"

    # Missing offset MUST still strictly abort
    no_off_src = (
        "package NoOff {\n"
        "    part def Healthy { attribute a : Real = 1.0; }\n"
        "    satisfy badReq by ghost;\n"
        "}\n"
    )
    val_no_off = SysMLValidationResult(
        valid=False,
        diagnostics=(
            SysMLDiagnostic(
                severity="error",
                kind="semantic",
                message="Unlocated error",
                line=3,
                column=1,
                offset=None,
                length=None,
            ),
        ),
    )
    plan_no_off = build_authorization_plan(source=no_off_src, val_result=val_no_off, config=cfg)
    assert plan_no_off["plan_status"] == "fallback_ambiguous_scope"
    assert plan_no_off["fallback_reason"] == "unscoped_diagnostics_present"
    assert plan_no_off["unscoped_breakdown"]["missing_or_invalid_offset"] == 1


def _snap(src: str, diags: list[SysMLDiagnostic], round_idx: int = 1):
    return build_candidate_snapshot(
        round_idx=round_idx,
        source=src,
        extracted_ok=True,
        truncated=False,
        val_result=SysMLValidationResult(valid=not diags, diagnostics=tuple(diags)),
    )


def test_target_progress_tracks_unquoted_multiset_and_package_level_diagnostics():
    cfg = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False)

    # 1. Unquoted Pilot semantic diagnostics + partial multiset reduction (2 -> 1)
    src_b = (
        "package P {\n"
        "    connection def Link {\n"
        "        end e1 : A [0..*];\n"
        "        end e2 : B [0..*];\n"
        "    }\n"
        "}\n"
    )
    src_a = src_b.replace("end e1 : A [0..*];", "end e1 : A [1];")
    d1 = _diag_at(src_b, "end e1 : A [0..*];", "End feature must have multiplicity 1")
    d2 = _diag_at(src_b, "end e2 : B [0..*];", "End feature must have multiplicity 1")
    d2_after = _diag_at(src_a, "end e2 : B [0..*];", "End feature must have multiplicity 1")
    best = _snap(src_b, [d1, d2], 1)
    cand = _snap(src_a, [d2_after], 2)
    prog = target_progress(best, cand)
    assert prog["targets"] == 2
    assert prog["resolved"] == 1
    assert prog["new_in_edits"] == 0
    dec = evaluate_candidate_acceptance(best=best, cand=cand, route_info={}, config=cfg)
    assert dec["accepted"] is True and dec["reason"] == "semantic_errors_reduced"

    # 2. Package-level semantic errors reduced (2 -> 1) while Package still exists -> accepted
    pkg_b = (
        "package Top {\n"
        "    part def Healthy {}\n"
        "    satisfy r1 by bad1;\n"
        "    satisfy r2 by bad2;\n"
        "}\n"
    )
    pkg_a = pkg_b.replace("satisfy r1 by bad1;", "satisfy r1 by ok1;")
    pd1 = _diag_at(pkg_b, "bad1", "Cannot override a binding feature value")
    pd2 = _diag_at(pkg_b, "bad2", "Cannot override a binding feature value")
    pd2_a = _diag_at(pkg_a, "bad2", "Cannot override a binding feature value")
    pb, pa = _snap(pkg_b, [pd1, pd2], 1), _snap(pkg_a, [pd2_a], 2)
    prog_pkg = target_progress(pb, pa)
    assert prog_pkg["targets"] == 2 and prog_pkg["resolved"] == 1 and prog_pkg["new_in_edits"] == 0
    assert evaluate_candidate_acceptance(best=pb, cand=pa, route_info={}, config=cfg)["accepted"] is True

    # 3. Anti-cheat: deleting/renaming the enclosing Package MUST yield resolved == 0
    pkg_renamed = pkg_a.replace("package Top", "package Other")
    pr = _snap(pkg_renamed, [_diag_at(pkg_renamed, "bad2", "Cannot override a binding feature value")], 2)
    assert target_progress(pb, pr)["resolved"] == 0

    # 4. Anti-cheat: introducing a NEW error inside the edited Package MUST be rejected
    pkg_new = pkg_a
    p_new_err = _diag_at(pkg_new, "ok1", "Must reference a requirement.")
    p_swap = _snap(pkg_new, [p_new_err], 2)
    prog_swap = target_progress(pb, p_swap)
    assert prog_swap["new_in_edits"] == 1
    dec_swap = evaluate_candidate_acceptance(best=pb, cand=p_swap, route_info={}, config=cfg)
    assert dec_swap["accepted"] is False and dec_swap["reason"] == "static_progress_unverified"


def test_package_statement_anti_smuggling_and_anti_deletion():
    """Defend against all 4 package-level adversarial counterexamples from audit-72e89dc/challenge.log."""
    cfg = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False)
    src = (
        "package P {\n"
        "  part def Safe {}\n"
        "  part p : Gone;\n"
        "  part q : Gone;\n"
        "}\n"
    )
    d1 = _diag_at(src, "part p : Gone;", "Couldn't resolve reference to Type 'Gone'.")
    d2 = _diag_at(src, "part q : Gone;", "Couldn't resolve reference to Type 'Gone'.")
    val = SysMLValidationResult(valid=False, diagnostics=(d1, d2))
    plan = build_authorization_plan(source=src, val_result=val, config=cfg)
    assert plan["plan_status"] == "scoped_patch_ready"
    assert len(plan["target_spans"]) == 1
    qname = next(iter(plan["target_spans"].keys()))

    # 1. Deleting `part p : Gone;` inside merged span -> rejected
    raw_del = f"<<<BLOCK {qname}>>>\npart q : Gone;\n<<<END>>>"
    _, meta_del = apply_block_patch_plan(
        original_source=src, raw_content=raw_del, plan=plan, patch_protocol="block_patch", truncated=False, controlled_v2=True
    )
    assert meta_del["ok"] is False and meta_del["reason"] == "unauthorized_statement_deletion"

    # 2. Renaming `part q : Gone;` -> `part z : Gone;` -> rejected
    raw_ren = f"<<<BLOCK {qname}>>>\npart p : Safe;\n  part z : Gone;\n<<<END>>>"
    _, meta_ren = apply_block_patch_plan(
        original_source=src, raw_content=raw_ren, plan=plan, patch_protocol="block_patch", truncated=False, controlled_v2=True
    )
    assert meta_ren["ok"] is False and meta_ren["reason"] == "unauthorized_sibling_declaration"

    # 3. Smuggling `private import ScalarValues::*;` into non-import span -> rejected
    raw_imp = f"<<<BLOCK {qname}>>>\nprivate import ScalarValues::*;\n  part p : Safe;\n  part q : Safe;\n<<<END>>>"
    _, meta_imp = apply_block_patch_plan(
        original_source=src, raw_content=raw_imp, plan=plan, patch_protocol="block_patch", truncated=False, controlled_v2=True
    )
    assert meta_imp["ok"] is False and meta_imp["reason"] == "unauthorized_import_patch"

    # 4. Smuggling unauthorized sibling `part def Surprise {}` -> rejected
    raw_sib = f"<<<BLOCK {qname}>>>\npart def Surprise {{}}\n  part p : Safe;\n  part q : Safe;\n<<<END>>>"
    _, meta_sib = apply_block_patch_plan(
        original_source=src, raw_content=raw_sib, plan=plan, patch_protocol="block_patch", truncated=False, controlled_v2=True
    )
    assert meta_sib["ok"] is False and meta_sib["reason"] == "unauthorized_sibling_declaration"

    # 5. Same 4 exploits attempted via whole_file protocol MUST also fail verify_candidate_boundaries
    for bad_repl, expected_err in [
        ("part q : Gone;", "unauthorized_statement_deletion"),
        ("part p : Safe;\n  part z : Gone;", "unauthorized_sibling_declaration"),
        ("private import ScalarValues::*;\n  part p : Safe;\n  part q : Safe;", "unauthorized_import_patch"),
        ("part def Surprise {}\n  part p : Safe;\n  part q : Safe;", "unauthorized_sibling_declaration"),
    ]:
        cand_wf = src.replace("part p : Gone;\n  part q : Gone;", bad_repl)
        _, meta_wf = apply_block_patch_plan(
            original_source=src,
            raw_content=f"```sysml\n{cand_wf}\n```",
            plan=plan,
            patch_protocol="whole_file",
            truncated=False,
            controlled_v2=True,
        )
        assert meta_wf["ok"] is False and meta_wf["reason"] == expected_err

    # 6. Legitimate fix preserving both p and q -> accepted
    raw_ok = f"<<<BLOCK {qname}>>>\npart p : Safe;\n  part q : Safe;\n<<<END>>>"
    spliced_ok, meta_ok = apply_block_patch_plan(
        original_source=src, raw_content=raw_ok, plan=plan, patch_protocol="block_patch", truncated=False, controlled_v2=True
    )
    assert meta_ok["ok"] is True
    assert "part p : Safe;" in spliced_ok and "part q : Safe;" in spliced_ok


def test_block_member_deletion_or_rename_gets_no_static_progress():
    """Defend against the 2 block-level member-deletion/rename counterexamples from audit-72e89dc/challenge.log."""
    cfg = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False)
    src = (
        "package P {\n"
        "  part def Safe {}\n"
        "  part def Outer {\n"
        "    part p : Gone;\n"
        "    part q : Gone;\n"
        "  }\n"
        "}\n"
    )
    d_p = _diag_at(src, "part p : Gone;", "Couldn't resolve reference to Type 'Gone'.")
    d_q = _diag_at(src, "part q : Gone;", "Couldn't resolve reference to Type 'Gone'.")
    best = _snap(src, [d_p, d_q], 1)

    # 1. Deleting `part p : Gone;` inside Outer (errors 2 -> 1) -> MUST NOT get static progress
    src_del = src.replace("    part p : Gone;\n", "")
    cand_del = _snap(src_del, [_diag_at(src_del, "part q : Gone;", "Couldn't resolve reference to Type 'Gone'.")], 2)
    tp_del = target_progress(best, cand_del)
    assert tp_del["resolved"] == 0
    assert tp_del["member_loss_in_edits"] == {"P::Outer": ["p"]}
    dec_del = evaluate_candidate_acceptance(best=best, cand=cand_del, route_info={}, config=cfg)
    assert dec_del["accepted"] is False and dec_del["reason"] == "static_progress_unverified"

    # 2. Replacing `part p : Gone; part q : Gone;` with `part z : Gone;` -> MUST NOT get static progress
    src_ren = src.replace("    part p : Gone;\n    part q : Gone;\n", "    part z : Gone;\n")
    cand_ren = _snap(src_ren, [_diag_at(src_ren, "part z : Gone;", "Couldn't resolve reference to Type 'Gone'.")], 2)
    tp_ren = target_progress(best, cand_ren)
    assert tp_ren["resolved"] == 0
    assert set(tp_ren["member_loss_in_edits"]["P::Outer"]) == {"p", "q"}
    dec_ren = evaluate_candidate_acceptance(best=best, cand=cand_ren, route_info={}, config=cfg)
    assert dec_ren["accepted"] is False and dec_ren["reason"] == "static_progress_unverified"

    # 3. Same-name kind downgrade (`part p : Gone;` -> `attribute p;`) -> MUST NOT get static progress
    src_kind = src.replace("part p : Gone;", "attribute p;")
    cand_kind = _snap(src_kind, [_diag_at(src_kind, "part q : Gone;", "Couldn't resolve reference to Type 'Gone'.")], 2)
    tp_kind = target_progress(best, cand_kind)
    assert tp_kind["resolved"] == 0
    assert tp_kind["member_loss_in_edits"] == {"P::Outer": ["part->attribute:p"]}
    dec_kind = evaluate_candidate_acceptance(best=best, cand=cand_kind, route_info={}, config=cfg)
    assert dec_kind["accepted"] is False and dec_kind["reason"] == "static_progress_unverified"

    # 4. Legitimate SysML typing fix (`attribute sel : Bad;` -> `item sel : Good;`) MUST NOT be falsely rejected
    src_attr = "package P {\n  item def Good {}\n  part def C {\n    attribute sel : Good;\n    part q : Gone;\n  }\n}\n"
    src_item = src_attr.replace("attribute sel : Good;", "item sel : Good;")
    b_attr = _snap(
        src_attr,
        [
            _diag_at(src_attr, "attribute sel : Good;", "An attribute must be typed by attribute definitions."),
            _diag_at(src_attr, "part q : Gone;", "Couldn't resolve reference to Type 'Gone'."),
        ],
        1,
    )
    c_item = _snap(src_item, [_diag_at(src_item, "part q : Gone;", "Couldn't resolve reference to Type 'Gone'.")], 2)
    tp_item = target_progress(b_attr, c_item)
    assert tp_item["resolved"] == 1 and not tp_item["member_loss_in_edits"]
    assert tp_item["kind_change_advisory"] == {"P::C": ["attribute->item:sel"]}
    assert evaluate_candidate_acceptance(best=b_attr, cand=c_item, route_info={}, config=cfg)["accepted"] is True

    # 4. Legitimate partial fix (`part p : Safe; part q : Gone;`) -> accepted!
    src_ok = src.replace("part p : Gone;", "part p : Safe;")
    cand_ok = _snap(src_ok, [_diag_at(src_ok, "part q : Gone;", "Couldn't resolve reference to Type 'Gone'.")], 2)
    tp_ok = target_progress(best, cand_ok)
    assert tp_ok["resolved"] == 1 and tp_ok["new_in_edits"] == 0 and not tp_ok["member_loss_in_edits"]
    dec_ok = evaluate_candidate_acceptance(best=best, cand=cand_ok, route_info={}, config=cfg)
    assert dec_ok["accepted"] is True and dec_ok["reason"] == "semantic_errors_reduced"


def test_quoted_identifiers_anti_cheat_in_package_and_block():
    """Defend against the 2 quoted-identifier counterexamples from audit-7593a2a/REVIEW.md."""
    cfg = ThesisAgentConfig(controlled_v2=True, enable_semantic_polish=False)

    # 1. Quoted member deleted inside block `Outer`: `part 'left part' : Gone;` dropped -> rejected
    blk_src = (
        "package P {\n"
        "  part def Safe {}\n"
        "  part def Outer {\n"
        "    part 'left part' : Gone;\n"
        "    part 'right part' : Gone;\n"
        "  }\n"
        "}\n"
    )
    b_best = _snap(
        blk_src,
        [
            _diag_at(blk_src, "part 'left part' : Gone;", "Couldn't resolve reference to Type 'Gone'."),
            _diag_at(blk_src, "part 'right part' : Gone;", "Couldn't resolve reference to Type 'Gone'."),
        ],
        1,
    )
    blk_del = blk_src.replace("    part 'left part' : Gone;\n", "")
    b_cand = _snap(blk_del, [_diag_at(blk_del, "part 'right part' : Gone;", "Couldn't resolve reference to Type 'Gone'.")], 2)
    tp_q = target_progress(b_best, b_cand)
    assert tp_q["resolved"] == 0
    assert tp_q["member_loss_in_edits"] == {"P::Outer": ["'left part'"]}
    assert evaluate_candidate_acceptance(best=b_best, cand=b_cand, route_info={}, config=cfg)["accepted"] is False

    # 2. Adding a quoted sibling `part 'added part' : Safe;` into a merged package statement span -> rejected
    pkg_src = "package P {\n  part def Safe {}\n  part p : Gone;\n  part q : Gone;\n}\n"
    val_pkg = SysMLValidationResult(
        valid=False,
        diagnostics=(
            _diag_at(pkg_src, "part p : Gone;", "Couldn't resolve reference to Type 'Gone'."),
            _diag_at(pkg_src, "part q : Gone;", "Couldn't resolve reference to Type 'Gone'."),
        ),
    )
    plan = build_authorization_plan(source=pkg_src, val_result=val_pkg, config=cfg)
    qname = next(iter(plan["target_spans"].keys()))
    bad_repl = "part p : Safe;\n  part q : Safe;\n  part 'added part' : Safe;"
    _, meta_bp = apply_block_patch_plan(
        original_source=pkg_src,
        raw_content=f"<<<BLOCK {qname}>>>\n{bad_repl}\n<<<END>>>",
        plan=plan,
        patch_protocol="block_patch",
        truncated=False,
        controlled_v2=True,
    )
    assert meta_bp["ok"] is False and meta_bp["reason"] == "unauthorized_sibling_declaration"
    cand_wf = pkg_src.replace("part p : Gone;\n  part q : Gone;", bad_repl)
    _, meta_wf = apply_block_patch_plan(
        original_source=pkg_src,
        raw_content=f"```sysml\n{cand_wf}\n```",
        plan=plan,
        patch_protocol="whole_file",
        truncated=False,
        controlled_v2=True,
    )
    assert meta_wf["ok"] is False and meta_wf["reason"] == "unauthorized_sibling_declaration"

    # 3. Missing budget_events must fail 3-way verification strictly
    import pytest
    from research.analysis.run_stage_c_pkg_scope_followup import _verified_prior_http_attempts

    missing_events = {
        "sample_id": "s3",
        "rounds": [{"llm": {"http_attempts": 1}}],
        "agent_audit": {"llm_http_attempts_total": 1},
    }
    with pytest.raises(ValueError, match="Missing or empty budget_events"):
        _verified_prior_http_attempts(missing_events)


def test_verified_prior_http_attempts_three_way_check():
    """Verify followup budget collector reads nested agent_audit and rejects mismatches."""
    import pytest
    from research.analysis.run_stage_c_pkg_scope_followup import _verified_prior_http_attempts

    good = {
        "sample_id": "s1",
        "rounds": [{"llm": {"http_attempts": 1}}, {"llm": {"http_attempts": 2}}],
        "agent_audit": {
            "llm_http_attempts_total": 3,
            "budget_events": [{"http_attempts": 1}, {"http_attempts": 2}],
        },
    }
    assert _verified_prior_http_attempts(good) == 3

    mismatch = {
        "sample_id": "s2",
        "rounds": [{"llm": {"http_attempts": 1}}, {"llm": {"http_attempts": 1}}],
        "agent_audit": {"llm_http_attempts_total": 3},
    }
    with pytest.raises(ValueError, match="Budget mismatch"):
        _verified_prior_http_attempts(mismatch)

