# RQ1 causal triage

Pilot 0.63.1; local compiler only; Split 1 only.

Cluster ratios are diagnostic compression proxies; import effects are actual counterfactuals.

## independent_single_round

| Metric | Value |
| --- | ---: |
| units | 675 |
| failed_units | 534 |
| raw_errors | 12539 |
| post_import_errors | 12254 |
| distinct_diagnostic_clusters | 6320 |
| raw_to_post_import_cluster_ratio | 1.9840189873417722 |
| mean_post_import_error_to_cluster_ratio | 1.9802023098273411 |
| tier0_flagged | 89 |
| syntax_blocked | 424 |
| probed_units | 39 |
| probe_errors_before | 1026 |
| probe_errors_after | 741 |
| net_errors_eliminated | 285 |
| net_error_elimination_fraction | 0.2777777777777778 |
| net_elimination_fraction_of_all_raw_errors | 0.022729085254007495 |
| instant_fixes | 2 |
| instant_fix_rate_among_probed | 0.05128205128205128 |
| instant_fix_rate_among_failures | 0.003745318352059925 |
| historical_replay_mismatches | 0 |
| syntax_free_probed_units | 9 |
| syntax_free_net_errors_eliminated | 75 |
| probes_introducing_new_errors | 0 |

## all_failed_rounds

| Metric | Value |
| --- | ---: |
| units | 1025 |
| failed_units | 1025 |
| raw_errors | 21406 |
| post_import_errors | 20712 |
| distinct_diagnostic_clusters | 10672 |
| raw_to_post_import_cluster_ratio | 2.0058095952023987 |
| mean_post_import_error_to_cluster_ratio | 2.005256791015906 |
| tier0_flagged | 218 |
| syntax_blocked | 807 |
| probed_units | 85 |
| probe_errors_before | 2464 |
| probe_errors_after | 1770 |
| net_errors_eliminated | 694 |
| net_error_elimination_fraction | 0.28165584415584416 |
| net_elimination_fraction_of_all_raw_errors | 0.032420816593478466 |
| instant_fixes | 4 |
| instant_fix_rate_among_probed | 0.047058823529411764 |
| instant_fix_rate_among_failures | 0.003902439024390244 |
| historical_replay_mismatches | 0 |
| syntax_free_probed_units | 19 |
| syntax_free_net_errors_eliminated | 167 |
| probes_introducing_new_errors | 0 |

Cluster compression is not validated causal-root counting.
All-round numbers include dependent GCR repetitions; use single-round for prevalence.
Syntax-blocked import probes may be uninterpretable; new errors are disclosed.
Ambiguous min abstained; mapped symbol list is a preregistered conservative subset.
Four unavailable handoff symbols were excluded after local pinned-library membership checks; see LIBRARY_SYMBOL_MAP_AUDIT.json.
