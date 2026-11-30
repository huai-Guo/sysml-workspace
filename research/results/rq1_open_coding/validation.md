# RQ1 Phase 2B readiness

Source: user-supplied rq1_open_coding_handoff_plan.md; local baseline 130d434,
research/thesis-agent, huai-Guo/sysml-workspace. Initial read-only SSH greeting:
GuoStudent. User correction: all subsequent GitHub access uses github-huai;
verified greeting huai-Guo. Existing origin already uses github-huai.
Delivery is a local commit on this research branch; no merge or remote update.
Remote research branch has a different tip; it will not be overwritten or merged.

GO for local analysis, subject to the following explicit methodological boundaries:

* Only the named 12 experiment files and split1_dev_diag are inputs. No Split 2 access.
* The validator must receive backend/tooling/sysml-validator explicitly: its default
  path is relative to backend, whereas this task runs at the repository root.
* Count errors, not warnings. Use round-level truncation, not the trajectory-wide flag.
* Syntax blocking and duplicate diagnostic clusters are observational proxies, not
  proven causal roots. Only actual counterfactual repairs establish elimination.
* Match imports lexically outside comments/strings; a bare import is invalid in Pilot
  0.63.1. Insert targeted `private import` declarations and test each library separately.
  Ambiguous `min` requires contextual disambiguation or abstention.
* Preserve both historical and same-runtime before/after diagnostics for probes.
  New errors are compared with a multiset of location-independent diagnostic signatures.
* Silent and GCR pools can overlap. Store one annotation per trajectory, with pool
  memberships and multiple S-axis labels, and report overlaps explicitly.
* The final codebook is available to Coder 2; Coder 1 case labels, notes, batch order,
  model and original identifiers are hidden. A private map permits later joining.
* Existing test_dataset_integrity.py contains four tests that read Split 2. RQ1-safe
  verification must skip them and guard against accidental access. Do not describe
  these skipped tests as passed or relax the no-blind-data constraint to satisfy pytest.
* No second rater is simulated. Kappa is only computed on genuine completed input.
* Unit tests, actual Pilot runs, source hashes, sampled identifiers, probe records,
  sequential coding decisions and repair evidence provide acceptance evidence.

The predeclared C/S skeleton is a sensitizing framework; category discovery and
saturation claims must distinguish observed labels from predefined categories.
An agent-only first coding pass is not a substitute for human independent review.
