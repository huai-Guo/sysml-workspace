# Verification and review record

2026-11-30, local research/thesis-agent, continued from checkpoint e0f7fba.
Existing origin is git@github-huai:huai-Guo/sysml-workspace.git.
This delivery creates a local commit, without pushing or merging.

## Evidence

- Fixed inputs: 675 independent single-round trajectories (566 failures; 12,895 errors), and 1,126 failed rounds including dependent GCR repeats (23,498 errors).
- Independent-pool imports: 42 probes, 199 net errors eliminated, 3 instant fixes. All-round pool: 99 probes, 615 errors eliminated, 8 instant fixes; 2 probes introduce new error signatures.
- Diagnostic cluster compression is 1.9324 / 1.9483. These ratios are not experimentally proven causal amplification estimates.
- Coder 1: 120 explicit + 30 low-topology + 66 GCR trajectories, with 7 overlaps between the latter pools, giving 209 unique trajectory annotations.
- All 108 nonempty, nontruncated explicit sources compile after fixed case-level interventions. There are 9 empty and 3 nonempty budget-truncated outputs. No missing continuation was generated.
- One truncated prefix (ann_095) compiles after syntactic closure and local corrections. It is included only in the 109 compiler-counterfactual passes, not the 108 complete-source repairs.
- All 111 nonempty sources have replayed interventions. Exact replacements, substitution counts, hashes and before/after diagnostics are retained, including unsuccessful intermediate attempts.
- All 30 low-topology sources compile on replay and have clause-level written-obligation evidence: 9 confirmed gaps (2 S1.1, 4 S1.3, 3 S1.4); 21 source-covered screen negatives (S0.1). Source coverage is not formal behavioral equivalence.
- GCR: 38 regression and 33 deletion screens, with 5 overlaps; all 38 regression screens reproduce through local scope replay. These screens are not independently established semantic-harm prevalence.
- Label coverage at 60/90/120 explicit cases is 11/12/12. Snapshots are retrospective; no prospective theoretical saturation claim is made.
- The regenerated blind packet contains 24 explicit and 6 semantic/repair cases. All rating fields are blank; the private identity map remains outside the packet. No empirical kappa or Coder 2 answers were generated.

## Checks

From the repository root, with PYTHONPATH=backend/src:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest -p research.analysis.rq1_pytest_guard backend/tests research/tests -v
.\backend\.venv\Scripts\python.exe -m ruff check research/analysis research/tests/test_rq1_analysis.py
```

46 passed, 4 skipped. The four legacy data-integrity tests read Split 2 and are skipped under the explicit no-blind-data constraint, not counted as passes. Ruff checks pass.
The isolation plugin rejects blind file opens and non-loopback Python connections.
Logs: ignored research/data/interim/rq1_coding_batches/pytest_continued.log.

New checks reconstruct every intervention and assert intermediate/final hashes and substitution counts; verify all semantic review anchors and absent patterns; distinguish truncated-prefix compilation from full-source repair; and guard parameter/equality preservation during constraint normalization.
Existing checks cover real pinned-Pilot probes, deterministic sampling, counts and overlap, annotations/codebooks, packet anonymity, GCR replay, kappa mathematics, bootstrap degeneracy and invalid ratings.

## Scientific limits

Compiler success establishes a reproducible sufficient intervention, not a unique exhaustive causal set or globally minimal repair.
root_set_exhaustively_verified and repair_minimality_proven stay false; the legacy minimal_fix_verified field records successful scoped compiler intervention only for nontruncated sources.
Edit-operation codes are not automatically promoted to original root causes: Coder 1 decisions exclude categories attributable only to failed/introduced intermediate repairs.
Retrospective batch snapshots cannot establish a prospective coding chronology. Saturation remains a descriptive coverage plateau.
Independent human second ratings and adjudication remain pending; the current agent does not simulate either.

## Change scope

Only research analysis, RQ1 evidence/reports and deterministic tests change. Backend application behavior is unchanged.
No external LLM API was called and no Split 2 file was read. Inputs use the existing explicit Split 1 allowlist.
Raw/interim data, baseline JSONL traces and .env remain excluded from this commit.
The blind sample document retains exact source whitespace; it was not rewritten during this continuation.
