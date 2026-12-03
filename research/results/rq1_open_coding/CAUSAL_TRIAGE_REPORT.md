# RQ1 causal triage

Pilot 0.63.1; local compiler only; Split 1 only.

Cluster ratios are diagnostic compression proxies; import effects are actual counterfactuals.

## independent_single_round

| Metric | Value |
| --- | ---: |
| units | 1350 |
| failed_units | 1113 |
| raw_errors | 34425 |
| post_import_errors | 33609 |
| distinct_diagnostic_clusters | 14917 |
| raw_to_post_import_cluster_ratio | 2.3077696587785748 |
| mean_post_import_error_to_cluster_ratio | 2.2652123395018124 |
| tier0_flagged | 20 |
| syntax_blocked | 915 |
| probed_units | 112 |
| probe_errors_before | 3182 |
| probe_errors_after | 2366 |
| net_errors_eliminated | 816 |
| net_error_elimination_fraction | 0.25644248900062855 |
| net_elimination_fraction_of_all_raw_errors | 0.023703703703703703 |
| instant_fixes | 5 |
| instant_fix_rate_among_probed | 0.044642857142857144 |
| instant_fix_rate_among_failures | 0.004492362982929021 |
| historical_replay_mismatches | 0 |
| syntax_free_probed_units | 18 |
| syntax_free_net_errors_eliminated | 157 |
| probes_introducing_new_errors | 0 |

## all_failed_rounds

| Metric | Value |
| --- | ---: |
| units | 2217 |
| failed_units | 2217 |
| raw_errors | 63514 |
| post_import_errors | 61247 |
| distinct_diagnostic_clusters | 28212 |
| raw_to_post_import_cluster_ratio | 2.2513114986530556 |
| mean_post_import_error_to_cluster_ratio | 2.3532293413221397 |
| tier0_flagged | 42 |
| syntax_blocked | 1764 |
| probed_units | 261 |
| probe_errors_before | 9861 |
| probe_errors_after | 7594 |
| net_errors_eliminated | 2267 |
| net_error_elimination_fraction | 0.22989554811885204 |
| net_elimination_fraction_of_all_raw_errors | 0.03569291809679755 |
| instant_fixes | 11 |
| instant_fix_rate_among_probed | 0.0421455938697318 |
| instant_fix_rate_among_failures | 0.004961659900766802 |
| historical_replay_mismatches | 0 |
| syntax_free_probed_units | 38 |
| syntax_free_net_errors_eliminated | 361 |
| probes_introducing_new_errors | 0 |

Cluster compression is not validated causal-root counting.
All-round numbers include dependent GCR repetitions; use single-round for prevalence.
Syntax-blocked import probes may be uninterpretable; new errors are disclosed.
Ambiguous min abstained; mapped symbol list is a preregistered conservative subset.
Four unavailable handoff symbols were excluded after local pinned-library membership checks; see LIBRARY_SYMBOL_MAP_AUDIT.json.
