# RQ1 causal triage

Pilot 0.63.1; local compiler only; Split 1 only.

Cluster ratios are diagnostic compression proxies; import effects are actual counterfactuals.

## independent_single_round

| Metric | Value |
| --- | ---: |
| units | 675 |
| failed_units | 566 |
| raw_errors | 12895 |
| post_import_errors | 12696 |
| distinct_diagnostic_clusters | 6673 |
| raw_to_post_import_cluster_ratio | 1.9324142065038215 |
| mean_post_import_error_to_cluster_ratio | 1.9555356439319789 |
| tier0_flagged | 94 |
| syntax_blocked | 479 |
| probed_units | 42 |
| probe_errors_before | 951 |
| probe_errors_after | 752 |
| net_errors_eliminated | 199 |
| net_error_elimination_fraction | 0.2092534174553102 |
| net_elimination_fraction_of_all_raw_errors | 0.015432338115548663 |
| instant_fixes | 3 |
| instant_fix_rate_among_probed | 0.07142857142857142 |
| instant_fix_rate_among_failures | 0.00530035335689046 |
| historical_replay_mismatches | 0 |
| syntax_free_probed_units | 8 |
| syntax_free_net_errors_eliminated | 56 |
| probes_introducing_new_errors | 0 |

## all_failed_rounds

| Metric | Value |
| --- | ---: |
| units | 1126 |
| failed_units | 1126 |
| raw_errors | 23498 |
| post_import_errors | 22883 |
| distinct_diagnostic_clusters | 12061 |
| raw_to_post_import_cluster_ratio | 1.9482629964347897 |
| mean_post_import_error_to_cluster_ratio | 1.9161902196862834 |
| tier0_flagged | 224 |
| syntax_blocked | 931 |
| probed_units | 99 |
| probe_errors_before | 2495 |
| probe_errors_after | 1880 |
| net_errors_eliminated | 615 |
| net_error_elimination_fraction | 0.24649298597194388 |
| net_elimination_fraction_of_all_raw_errors | 0.02617244020767725 |
| instant_fixes | 8 |
| instant_fix_rate_among_probed | 0.08080808080808081 |
| instant_fix_rate_among_failures | 0.007104795737122558 |
| historical_replay_mismatches | 0 |
| syntax_free_probed_units | 19 |
| syntax_free_net_errors_eliminated | 230 |
| probes_introducing_new_errors | 2 |

Cluster compression is not validated causal-root counting.
All-round numbers include dependent GCR repetitions; use single-round for prevalence.
Syntax-blocked import probes may be uninterpretable; new errors are disclosed.
Ambiguous min abstained; mapped symbol list is a preregistered conservative subset.
Four unavailable handoff symbols were excluded after local pinned-library membership checks; see LIBRARY_SYMBOL_MAP_AUDIT.json.
