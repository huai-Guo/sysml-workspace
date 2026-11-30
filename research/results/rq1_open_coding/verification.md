# Verification and review record

Baseline: local research/thesis-agent at 130d434. Repository:
git@github-huai:huai-Guo/sysml-workspace.git. SSH recognizes huai-Guo;
Git author is huai-Guo. This is a local checkpoint, with no push or merge.

## Executed evidence

* Local Pilot 0.63.1 / 2026-09.1: baseline source and counterfactual imports.
* 675 independent single-round trajectories, 566 failures, 12,895 errors.
* 1,126 failed rounds including dependent GCR repeats, 23,498 errors.
* All 13 explicit input files have SHA256 recorded in CAUSAL_TRIAGE_REPORT.json.
* Independent failures: 42 import probes, 199 net errors eliminated, 3 instant fixes.
  That is 20.93% of errors in probed cases, 1.54% of all single-round errors,
  7.14% of probed cases and 0.53% of all single-round failures respectively.
* All failed rounds: 99 probes, 615 net errors eliminated, 8 instant fixes;
  two probes introduce new error signatures. Historical replay mismatches: zero.
* Raw/post-import diagnostic-cluster ratios: 1.9324 independent; 1.9483 all-round.
  These are compression proxies, not validated causal amplification estimates.
* Pinned-library membership audit rejects four handoff names. Ambiguous `min`
  is abstained. No indiscriminate full-library injection is used.
* 120 explicit + 30 silent + 66 GCR trajectories, 7 silent/GCR overlaps:
  209 globally unique annotation units. The GCR screens have 38 regression,
  33 delete-to-pass, and 5 overlapping flags. All 38 regression screens reproduce
  when partial models are recovered through local compiler replay.
* First-rater source/diagnostic decisions: 209 records, including candid evidence
  status per case. 82 explicit cases have replayed interventions; 30 patched
  sources compile. Nine cases have genuinely empty extracted source.
* Code coverage: 11 classes after 60 cases, 12 after 90, 12 after 120.
  Snapshots are retrospective. No prospective theoretical saturation is claimed.
* Anonymous packet: 24 explicit + 6 semantic/repair cases, all rating fields blank.
  IDs/model/baseline and case-level Coder 1 decisions are hidden. Private join key
  is outside the packet. No CODER2_FILLED.csv or empirical kappa is generated.

## Software checks

Command (repository root; PYTHONPATH=backend/src):

```powershell
.\backend\.venv\Scripts\python.exe -m pytest -p research.analysis.rq1_pytest_guard backend/tests research/tests -v
.\backend\.venv\Scripts\python.exe -m ruff check research/analysis research/tests/test_rq1_analysis.py
```

Observed: **43 passed, 4 skipped**; ruff: **all checks passed**.
The four skips are the existing test_dataset_integrity.py tests, each of which
reads blind Split 2 files. The plugin rejects attempted blind file opens and
non-loopback connections. Skips are not reported as passes. Raw local logs are
in ignored research/data/interim/rq1_coding_batches/pytest_final.log.

RQ1 tests cover actual pinned-Pilot import elimination, exact counts, targeted
mapping, comment safety, ambiguous/unavailable symbols, clustering scopes,
round-level truncation, deterministic sampling and uniqueness, global overlap,
codebook/annotation integrity, honest repair claims, blind-packet leakage,
GCR replay, hand-computed kappa, bootstrap degeneracy, Jaccard and invalid ratings.
Synthetic ratings exist only in unit-test fixtures, never as second-rater data.

## Requirements review — not all handoff acceptance criteria are satisfied

Completed: local-only probes; independent sampling; screens/source audits;
first-pass labels; versioned coding-framework exports; empirical tables;
anonymous packet; kappa tool; offline software verification.

Incomplete: exhaustive independent-root confirmation for 90 explicit cases;
semantic equivalence adjudication for 24 S1.5 cases; genuine prospective
three-batch coding freezes; a defensible theoretical saturation conclusion.
Independent human second ratings remain pending by design.

The proposed causal-root distribution must not be treated as paper-ready or as
an established Phase 3 design target until these limitations are resolved. The
file named CODEBOOK_FINAL is a frozen **first-pass framework**, not a claim that
the research coding and adjudication are finished.

## Change review

Analysis code is separate from application runtime; no backend behavior changed.
Inputs use an explicit allowlist and only Split 1 IDs. Failures never become
successful zero-error observations merely because diagnostics are absent.
Case-weighted raw error loads are clearly distinguished from per-diagnostic
causal attribution. S1.5 prevents inventing omissions from low metric scores.
Blank/duplicate/unknown second ratings are rejected; undefined kappa stays null.
Probe caches and raw sources remain ignored. Cache writes are atomic and are
checkpointed only after new compiler calls, avoiding repeated 91 MB rewrites.

Only analysis scripts, RQ1 outputs, and the new test file are staged. The original
raw/interim/baseline JSONL inputs and .env remain untracked. Remote branch state
is not altered, and no merge is performed.

The blind sample Markdown intentionally retains source-code whitespace verbatim.
Whitespace review excludes only that generated file; other staged files pass
`git diff --cached --check`. Repeated diagnostics in the packet are grouped by
severity/kind/message with counts and affected line numbers for readability.
