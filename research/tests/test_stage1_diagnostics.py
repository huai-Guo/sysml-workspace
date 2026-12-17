"""Pilot 0.63.1 unit tests for Stage 1 diagnostic grouping, scope, and unblock probes."""

from __future__ import annotations

from research.tests.test_fidelity import check_with_pilot
from research.thesis_agent.pilot_runtime import compile_pinned
from research.thesis_agent.stage1_diagnostics import (
    analyze_semantic_dependencies,
    analyze_syntax_blockers,
    propose_reference_unblock,
    propose_syntax_unblock,
    stdlib_index,
)


def test_stdlib_index_discovers_pinned_pilot_libraries():
    idx = stdlib_index()
    assert "RequirementDerivation" in idx["packages"]
    assert "CausationConnections" in idx["packages"]
    assert "Metaobjects" in idx["packages"]
    assert "RiskMetadata" in idx["packages"]
    assert "derivation" in idx["sysml_symbols"]
    assert "SemanticMetadata" in idx["kerml_symbols"]


def test_syntax_blocker_localization_and_unblock_probes():
    async def verify(compile_source, pilot):
        # 1. Healthy sibling preserved while first syntax anchor is localized & unblocked
        src = """package SynLab {
          part def Healthy {
            part a;
            part b;
          }
          assoc def BrokenLink {
            end x : Healthy;
            end y : Healthy;
          }
        }"""
        val = await compile_pinned(pilot, src)
        assert not val.valid
        report = analyze_syntax_blockers(src, val)
        assert report["has_syntax_errors"]
        assert report["first_anchor"]["hypothesis"] == "kerml_keyword_mismatch"
        assert (
            "SynLab::Healthy"
            in report["local_scope_prototype"]["protected_healthy_siblings"]
        )

        proposal = propose_syntax_unblock(src, val)
        assert proposal is not None
        fixed_src, ops = proposal
        assert ops[0]["operation"] == "kerml_keyword_mismatch"
        fixed_val = await compile_pinned(pilot, fixed_src)
        assert fixed_val.valid

        # 2. Binding `to` -> `=` and reserved keyword `metadata` quoting
        bind_src = """package BindLab {
          part def P {
            part a;
            part b;
            binding link bind a to b;
          }
        }"""
        bval = await compile_pinned(pilot, bind_src)
        assert not bval.valid
        brep = analyze_syntax_blockers(bind_src, bval)
        assert brep["first_anchor"]["hypothesis"] == "binding_to_instead_of_equals"
        bfixed, _ = propose_syntax_unblock(bind_src, bval)
        assert (await compile_pinned(pilot, bfixed)).valid

        meta_src = """package MetaLab {
          metadata def Info;
          part def Unit {
            attribute metadata : Info;
          }
        }"""
        mval = await compile_pinned(pilot, meta_src)
        assert not mval.valid
        mrep = analyze_syntax_blockers(meta_src, mval)
        assert mrep["first_anchor"]["hypothesis"] == "reserved_keyword_as_identifier"
        mfixed, _ = propose_syntax_unblock(meta_src, mval)
        mfixed_val = await compile_pinned(pilot, mfixed)
        assert (
            sum(
                d.kind == "syntax" and d.severity == "error"
                for d in mfixed_val.diagnostics
            )
            == 0
        )

        # 3. Unknown multi-token syntax abstains instead of guessing
        unknown_src = """package UnkLab {
          part def X {
            foo bar baz qux;
          }
        }"""
        uval = await compile_pinned(pilot, unknown_src)
        assert not uval.valid
        urep = analyze_syntax_blockers(unknown_src, uval)
        assert urep["first_anchor"]["hypothesis"] == "unknown_syntax"
        assert propose_syntax_unblock(unknown_src, uval) is None

    check_with_pilot(verify)


def test_semantic_reference_grouping_scope_and_probes():
    async def verify(compile_source, pilot):
        # 1. Missing sibling package import -> uniquely diagnosed & unblocked
        sibling_src = """package LibraryPkg {
          part def Wheel;
        }
        package UserPkg {
          part def Unrelated { part p; }
          part def Car {
            part w : Wheel;
          }
        }"""
        val = await compile_pinned(pilot, sibling_src)
        assert not val.valid
        rep = analyze_semantic_dependencies(sibling_src, val)
        assert rep["syntax_clean"]
        ref_grp = next(
            g for g in rep["groups"] if g["group_type"] == "reference_resolution"
        )
        assert ref_grp["hypothesis"] == "missing_sibling_package_import"
        assert ref_grp["details"]["candidate_import"] == "LibraryPkg::Wheel"
        # Unrelated block stays protected
        assert (
            "UserPkg::Unrelated"
            in rep["minimal_authorization_plan"]["protected_blocks"]
        )
        proposals = propose_reference_unblock(sibling_src, val)
        assert len(proposals) == 1
        assert (await compile_pinned(pilot, proposals[0][0])).valid

        # 2. Qualified `::` used instead of `.` feature chaining -> diagnosed & unblocked
        chain_src = """package ChainLab {
          part def Box { part pin; }
          part def System {
            part left : Box;
            part right : Box;
            connect left::pin to right.pin;
          }
        }"""
        cval = await compile_pinned(pilot, chain_src)
        assert not cval.valid
        crep = analyze_semantic_dependencies(chain_src, cval)
        cgrp = next(
            g for g in crep["groups"] if g["group_type"] == "reference_resolution"
        )
        assert cgrp["hypothesis"] == "qualified_separator_instead_of_feature_chain"
        cprops = propose_reference_unblock(chain_src, cval)
        assert len(cprops) == 1
        assert (await compile_pinned(pilot, cprops[0][0])).valid

        # 3. Definition referenced as Feature -> diagnosed as definition_referenced_as_feature (not blindly rewritten)
        def_as_feat_src = """package PerfLab {
          action def DoWork;
          part def Worker {
            perform DoWork;
          }
        }"""
        pval = await compile_pinned(pilot, def_as_feat_src)
        assert not pval.valid
        prep = analyze_semantic_dependencies(def_as_feat_src, pval)
        pgrp = next(
            g for g in prep["groups"] if g["group_type"] == "reference_resolution"
        )
        assert pgrp["hypothesis"] == "definition_referenced_as_feature"
        assert "PerfLab::DoWork" in pgrp["related_declarations"]
        assert propose_reference_unblock(def_as_feat_src, pval) == []

        # 4. Undeclared hallucinated symbol -> explicit unknown abstention
        unk_src = """package MissingLab {
          part def Car {
            part x : TotallyInventedTypeXYZ;
          }
        }"""
        uval = await compile_pinned(pilot, unk_src)
        assert not uval.valid
        urep = analyze_semantic_dependencies(unk_src, uval)
        ugrp = next(
            g for g in urep["groups"] if g["group_type"] == "reference_resolution"
        )
        assert ugrp["hypothesis"] == "unknown_reference"
        assert "undeclared_symbol" in ugrp["unknowns"]
        assert propose_reference_unblock(unk_src, uval) == []

    check_with_pilot(verify)
