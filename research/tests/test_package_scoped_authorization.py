"""Regression tests for layered multi-granularity package-level scoped authorization (M4)."""

from __future__ import annotations

from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult

from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.patch_engine import (
    apply_block_patch_plan,
    build_authorization_plan,
    verify_candidate_boundaries,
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
