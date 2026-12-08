# RQ1 causal triage

Pilot 0.63.1; local compiler only; Split 1 only.

Cluster ratios are diagnostic compression proxies; import effects are actual counterfactuals.

## independent_single_round

| Metric | Value |
| --- | ---: |
| units | 1575 |
| failed_units | 1278 |
| raw_errors | 39266 |
| post_import_errors | 38199 |
| distinct_diagnostic_clusters | 17412 |
| raw_to_post_import_cluster_ratio | 2.255111417413278 |
| mean_post_import_error_to_cluster_ratio | 2.179015291560392 |
| tier0_flagged | 35 |
| syntax_blocked | 1045 |
| probed_units | 131 |
| probe_errors_before | 4640 |
| probe_errors_after | 3573 |
| net_errors_eliminated | 1067 |
| net_error_elimination_fraction | 0.22995689655172413 |
| net_elimination_fraction_of_all_raw_errors | 0.027173636224723678 |
| instant_fixes | 12 |
| instant_fix_rate_among_probed | 0.0916030534351145 |
| instant_fix_rate_among_failures | 0.009389671361502348 |
| historical_replay_mismatches | 0 |
| syntax_free_probed_units | 28 |
| syntax_free_net_errors_eliminated | 229 |
| probes_introducing_new_errors | 3 |

## all_failed_rounds

| Metric | Value |
| --- | ---: |
| units | 2504 |
| failed_units | 2504 |
| raw_errors | 71871 |
| post_import_errors | 69335 |
| distinct_diagnostic_clusters | 32065 |
| raw_to_post_import_cluster_ratio | 2.2414158740059253 |
| mean_post_import_error_to_cluster_ratio | 2.203683470579525 |
| tier0_flagged | 102 |
| syntax_blocked | 2006 |
| probed_units | 290 |
| probe_errors_before | 12242 |
| probe_errors_after | 9706 |
| net_errors_eliminated | 2536 |
| net_error_elimination_fraction | 0.20715569351413168 |
| net_elimination_fraction_of_all_raw_errors | 0.03528544197242281 |
| instant_fixes | 24 |
| instant_fix_rate_among_probed | 0.08275862068965517 |
| instant_fix_rate_among_failures | 0.009584664536741214 |
| historical_replay_mismatches | 0 |
| syntax_free_probed_units | 57 |
| syntax_free_net_errors_eliminated | 478 |
| probes_introducing_new_errors | 6 |

Cluster compression is not validated causal-root counting.
All-round numbers include dependent GCR repetitions; use single-round for prevalence.
Syntax-blocked import probes may be uninterpretable; new errors are disclosed.
Ambiguous min abstained; mapped symbol list is a preregistered conservative subset.
Four unavailable handoff symbols were excluded after local pinned-library membership checks; see LIBRARY_SYMBOL_MAP_AUDIT.json.
