# RQ1 causal triage

Pilot 0.63.1; local compiler only; Split 1 only.

Cluster ratios are diagnostic compression proxies; import effects are actual counterfactuals.

## independent_single_round

| Metric | Value |
| --- | ---: |
| units | 1575 |
| failed_units | 1287 |
| raw_errors | 41622 |
| post_import_errors | 40583 |
| distinct_diagnostic_clusters | 17586 |
| raw_to_post_import_cluster_ratio | 2.3667690208120096 |
| mean_post_import_error_to_cluster_ratio | 2.3195281565047194 |
| tier0_flagged | 35 |
| syntax_blocked | 1067 |
| probed_units | 120 |
| probe_errors_before | 4324 |
| probe_errors_after | 3285 |
| net_errors_eliminated | 1039 |
| net_error_elimination_fraction | 0.2402867715078631 |
| net_elimination_fraction_of_all_raw_errors | 0.024962760078804477 |
| instant_fixes | 10 |
| instant_fix_rate_among_probed | 0.08333333333333333 |
| instant_fix_rate_among_failures | 0.00777000777000777 |
| historical_replay_mismatches | 0 |
| syntax_free_probed_units | 23 |
| syntax_free_net_errors_eliminated | 252 |
| probes_introducing_new_errors | 1 |

## all_failed_rounds

| Metric | Value |
| --- | ---: |
| units | 2526 |
| failed_units | 2526 |
| raw_errors | 75384 |
| post_import_errors | 72590 |
| distinct_diagnostic_clusters | 32354 |
| raw_to_post_import_cluster_ratio | 2.329974655374915 |
| mean_post_import_error_to_cluster_ratio | 2.3523164229802327 |
| tier0_flagged | 96 |
| syntax_blocked | 2035 |
| probed_units | 270 |
| probe_errors_before | 11739 |
| probe_errors_after | 8945 |
| net_errors_eliminated | 2794 |
| net_error_elimination_fraction | 0.23801005196354033 |
| net_elimination_fraction_of_all_raw_errors | 0.03706356786586013 |
| instant_fixes | 20 |
| instant_fix_rate_among_probed | 0.07407407407407407 |
| instant_fix_rate_among_failures | 0.00791765637371338 |
| historical_replay_mismatches | 0 |
| syntax_free_probed_units | 48 |
| syntax_free_net_errors_eliminated | 560 |
| probes_introducing_new_errors | 2 |

Cluster compression is not validated causal-root counting.
All-round numbers include dependent GCR repetitions; use single-round for prevalence.
Syntax-blocked import probes may be uninterpretable; new errors are disclosed.
Ambiguous min abstained; mapped symbol list is a preregistered conservative subset.
Four unavailable handoff symbols were excluded after local pinned-library membership checks; see LIBRARY_SYMBOL_MAP_AUDIT.json.
