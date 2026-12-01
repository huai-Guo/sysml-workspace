# RQ1 first-rater empirical summary

**Status: Coder 1 source review exported; compiler counterfactuals and semantic screen adjudication are recorded separately. Exhaustive causal claims are withheld.**

120 explicit + 30 low-topology cases + 54 GCR-screen trajectories; 196 unique annotations after overlap removal.

## Explicit failure categories

Raw columns are error load in primary-coded cases. They are not per-diagnostic cause assignments.
All-root labels are first-rater candidate sets; do not present them as fully verified independent causal prevalence.

| Code | Primary cases | All-label cases | Case prevalence | Raw error load | Raw load share |
| --- | ---: | ---: | ---: | ---: | ---: |
| C1.1 | 18 | 18 | 15.0% | 835 | 27.7% |
| C1.2 | 84 | 84 | 70.0% | 1839 | 61.0% |
| C2.1 | 6 | 9 | 7.5% | 66 | 2.2% |
| C2.2 | 4 | 6 | 5.0% | 13 | 0.4% |
| C2.3 | 1 | 8 | 6.7% | 225 | 7.5% |
| C3.1 | 2 | 11 | 9.2% | 14 | 0.5% |
| C3.2 | 0 | 4 | 3.3% | 0 | 0.0% |
| C3.3 | 2 | 8 | 6.7% | 5 | 0.2% |
| C3.4 | 1 | 1 | 0.8% | 1 | 0.0% |
| C4.1 | 1 | 8 | 6.7% | 2 | 0.1% |
| C4.2 | 1 | 6 | 5.0% | 16 | 0.5% |
| C4.3 | 0 | 4 | 3.3% | 0 | 0.0% |

## By model

| Group | N | Primary counts | All-label counts |
| --- | ---: | --- | --- |
| dashscope/deepseek-v4.1-flash | 37 | {"C1.2": 29, "C2.1": 4, "C2.2": 1, "C2.3": 1, "C3.1": 1, "C3.4": 1} | {"C1.2": 29, "C2.1": 6, "C2.2": 1, "C2.3": 4, "C3.1": 4, "C3.3": 2, "C3.4": 1, "C4.1": 2, "C4.3": 1} |
| qwen4-max | 38 | {"C1.1": 5, "C1.2": 27, "C2.1": 1, "C2.2": 1, "C3.1": 1, "C3.3": 1, "C4.1": 1, "C4.2": 1} | {"C1.1": 5, "C1.2": 27, "C2.1": 1, "C2.2": 3, "C2.3": 1, "C3.1": 3, "C3.2": 3, "C3.3": 4, "C4.1": 4, "C4.2": 5, "C4.3": 2} |
| zhipu/glm-5.4 | 45 | {"C1.1": 13, "C1.2": 28, "C2.1": 1, "C2.2": 2, "C3.3": 1} | {"C1.1": 13, "C1.2": 28, "C2.1": 2, "C2.2": 2, "C2.3": 3, "C3.1": 4, "C3.2": 1, "C3.3": 2, "C4.1": 2, "C4.2": 1, "C4.3": 1} |

## By baseline

| Group | N | Primary counts | All-label counts |
| --- | ---: | --- | --- |
| cot | 43 | {"C1.1": 10, "C1.2": 29, "C2.1": 1, "C2.2": 2, "C3.1": 1} | {"C1.1": 10, "C1.2": 29, "C2.1": 1, "C2.2": 3, "C2.3": 3, "C3.1": 3, "C3.2": 1, "C3.3": 2, "C4.1": 3, "C4.2": 2, "C4.3": 1} |
| few_shot | 34 | {"C1.1": 2, "C1.2": 26, "C2.1": 3, "C2.2": 1, "C2.3": 1, "C3.3": 1} | {"C1.1": 2, "C1.2": 26, "C2.1": 4, "C2.2": 2, "C2.3": 2, "C3.1": 2, "C3.2": 3, "C3.3": 4, "C4.1": 1, "C4.2": 3, "C4.3": 1} |
| zero_shot | 43 | {"C1.1": 6, "C1.2": 29, "C2.1": 2, "C2.2": 1, "C3.1": 1, "C3.3": 1, "C3.4": 1, "C4.1": 1, "C4.2": 1} | {"C1.1": 6, "C1.2": 29, "C2.1": 4, "C2.2": 1, "C2.3": 3, "C3.1": 6, "C3.3": 2, "C3.4": 1, "C4.1": 4, "C4.2": 1, "C4.3": 2} |

## By subset

| Group | N | Primary counts | All-label counts |
| --- | ---: | --- | --- |
| engineering_system | 79 | {"C1.1": 17, "C1.2": 50, "C2.1": 3, "C2.2": 3, "C2.3": 1, "C3.1": 2, "C3.3": 2, "C4.2": 1} | {"C1.1": 17, "C1.2": 50, "C2.1": 4, "C2.2": 4, "C2.3": 6, "C3.1": 5, "C3.2": 2, "C3.3": 5, "C4.1": 4, "C4.2": 3, "C4.3": 2} |
| grammar_stress_test | 41 | {"C1.1": 1, "C1.2": 34, "C2.1": 3, "C2.2": 1, "C3.4": 1, "C4.1": 1} | {"C1.1": 1, "C1.2": 34, "C2.1": 5, "C2.2": 2, "C2.3": 2, "C3.1": 6, "C3.2": 2, "C3.3": 3, "C3.4": 1, "C4.1": 4, "C4.2": 3, "C4.3": 2} |

## By difficulty

| Group | N | Primary counts | All-label counts |
| --- | ---: | --- | --- |
| complex | 52 | {"C1.1": 12, "C1.2": 30, "C2.1": 4, "C2.2": 1, "C2.3": 1, "C3.1": 1, "C3.3": 2, "C4.2": 1} | {"C1.1": 12, "C1.2": 30, "C2.1": 5, "C2.2": 2, "C2.3": 2, "C3.1": 5, "C3.2": 3, "C3.3": 7, "C4.1": 2, "C4.2": 5, "C4.3": 1} |
| medium | 53 | {"C1.1": 5, "C1.2": 41, "C2.1": 2, "C2.2": 2, "C3.1": 1, "C3.4": 1, "C4.1": 1} | {"C1.1": 5, "C1.2": 41, "C2.1": 2, "C2.2": 3, "C2.3": 6, "C3.1": 6, "C3.2": 1, "C3.3": 1, "C3.4": 1, "C4.1": 6, "C4.2": 1, "C4.3": 3} |
| simple | 15 | {"C1.1": 1, "C1.2": 13, "C2.2": 1} | {"C1.1": 1, "C1.2": 13, "C2.1": 2, "C2.2": 1} |

## Semantic/repair screens

Silent-case labels: {"S1.1": 1, "S1.2": 3, "S1.3": 7, "S1.4": 1}.
All 30 low-topology cases received clause-level Coder 1 review: 10 confirmed requirement gaps; 20 source-covered screen negatives (S0.1).
S1.5 cases have no established omission; low F1 alone is not semantic failure evidence.
GCR: 30/225 regression screens; 28/225 deletion screens; 4 overlap; 30/30 regression screens reproduced in the current scope replay.
Saved flags and replay discrepancies remain visible in GCR_SOURCE_AUDIT.json.

## Label coverage (not a theoretical saturation claim)

| Coded cases | Cumulative observed codes | New codes in last 10 |
| ---: | ---: | --- |
| 0 | 0 |  |
| 10 | 10 | C1.1, C1.2, C2.1, C2.2, C2.3, C3.1, C3.2, C3.3, C4.2, C4.3 |
| 20 | 12 | C3.4, C4.1 |
| 30 | 12 |  |
| 40 | 12 |  |
| 50 | 12 |  |
| 60 | 12 |  |
| 70 | 12 |  |
| 80 | 12 |  |
| 90 | 12 |  |
| 100 | 12 |  |
| 110 | 12 |  |
| 120 | 12 |  |

Descriptive label-coverage curve only; no theoretical saturation claimed while candidate roots and semantic equivalence remain unadjudicated.

## Validation and pending work

53/120 scoped counterfactuals compile; 102 cases have replayed interventions.
The 53 compiler passes include 0 truncated-prefix pass, which is excluded from full local repairs. There are 14 empty and 4 nonempty truncated outputs; no missing continuation was generated.
The codebooks were prospectively sealed after 60 and 90 coded cases before opening the next batch; the final snapshot follows case 120. See BATCH_n_OPEN/SEAL.json for timestamps and byte hashes.
A separate post-seal library-membership audit corrects three candidate assignments from C2.3 to C2.1 (size/forAll). Original sealed reviews remain intact; final tables use the corrected labels. No codebook definitions or observed category-coverage sets changed.
49 nontruncated source interventions remain unresolved; these are not counted as complete repairs. Every failed intermediate attempt is retained.
Source coverage is not formal behavioral equivalence. Compiler success alone does not prove a unique minimal causal set. Have an independent human annotate the blind packet before claiming inter-rater agreement.
Give Coder 2 only blind_annotation_packet/. Keep BLIND_KEY_PRIVATE.json and all Coder 1 outputs private.
No kappa is reported until real independent annotations are returned.
