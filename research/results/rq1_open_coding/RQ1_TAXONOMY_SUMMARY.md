# RQ1 first-rater empirical summary

**Status: Coder 1 source review exported; compiler counterfactuals and semantic screen adjudication are recorded separately. Exhaustive causal claims are withheld.**

120 explicit + 30 low-topology cases + 66 GCR-screen trajectories; 209 unique annotations after overlap removal.

## Explicit failure categories

Raw columns are error load in primary-coded cases. They are not per-diagnostic cause assignments.
All-root labels are first-rater candidate sets; do not present them as fully verified independent causal prevalence.

| Code | Primary cases | All-label cases | Case prevalence | Raw error load | Raw load share |
| --- | ---: | ---: | ---: | ---: | ---: |
| C1.1 | 12 | 12 | 10.0% | 279 | 9.8% |
| C1.2 | 93 | 95 | 79.2% | 2425 | 85.2% |
| C2.1 | 2 | 14 | 11.7% | 31 | 1.1% |
| C2.2 | 5 | 23 | 19.2% | 32 | 1.1% |
| C2.3 | 2 | 14 | 11.7% | 9 | 0.3% |
| C3.1 | 2 | 25 | 20.8% | 32 | 1.1% |
| C3.2 | 1 | 16 | 13.3% | 25 | 0.9% |
| C3.3 | 1 | 17 | 14.2% | 3 | 0.1% |
| C3.4 | 1 | 2 | 1.7% | 1 | 0.0% |
| C4.1 | 0 | 11 | 9.2% | 0 | 0.0% |
| C4.2 | 0 | 16 | 13.3% | 0 | 0.0% |
| C4.3 | 1 | 16 | 13.3% | 8 | 0.3% |

## By model

| Group | N | Primary counts | All-label counts |
| --- | ---: | --- | --- |
| deepseek-v4-flash | 44 | {"C1.1": 1, "C1.2": 39, "C2.1": 1, "C2.2": 1, "C3.1": 1, "C3.4": 1} | {"C1.1": 1, "C1.2": 39, "C2.1": 11, "C2.2": 7, "C2.3": 3, "C3.1": 11, "C3.2": 3, "C3.3": 3, "C3.4": 2, "C4.1": 8, "C4.2": 6, "C4.3": 6} |
| qwen4-max | 34 | {"C1.1": 3, "C1.2": 24, "C2.2": 2, "C2.3": 1, "C3.1": 1, "C3.2": 1, "C3.3": 1, "C4.3": 1} | {"C1.1": 3, "C1.2": 26, "C2.2": 9, "C2.3": 5, "C3.1": 4, "C3.2": 10, "C3.3": 9, "C4.1": 2, "C4.2": 7, "C4.3": 5} |
| zhipu/glm-5.4 | 42 | {"C1.1": 8, "C1.2": 30, "C2.1": 1, "C2.2": 2, "C2.3": 1} | {"C1.1": 8, "C1.2": 30, "C2.1": 3, "C2.2": 7, "C2.3": 6, "C3.1": 10, "C3.2": 3, "C3.3": 5, "C4.1": 1, "C4.2": 3, "C4.3": 5} |

## By baseline

| Group | N | Primary counts | All-label counts |
| --- | ---: | --- | --- |
| cot | 42 | {"C1.1": 6, "C1.2": 35, "C3.2": 1} | {"C1.1": 6, "C1.2": 36, "C2.1": 5, "C2.2": 8, "C2.3": 6, "C3.1": 8, "C3.2": 11, "C3.3": 9, "C4.1": 6, "C4.2": 9, "C4.3": 8} |
| few_shot | 37 | {"C1.1": 3, "C1.2": 28, "C2.1": 1, "C2.2": 2, "C2.3": 1, "C3.1": 2} | {"C1.1": 3, "C1.2": 29, "C2.1": 4, "C2.2": 7, "C2.3": 3, "C3.1": 9, "C3.2": 3, "C3.3": 3, "C3.4": 1, "C4.1": 1, "C4.2": 4, "C4.3": 5} |
| zero_shot | 41 | {"C1.1": 3, "C1.2": 30, "C2.1": 1, "C2.2": 3, "C2.3": 1, "C3.3": 1, "C3.4": 1, "C4.3": 1} | {"C1.1": 3, "C1.2": 30, "C2.1": 5, "C2.2": 8, "C2.3": 5, "C3.1": 8, "C3.2": 2, "C3.3": 5, "C3.4": 1, "C4.1": 4, "C4.2": 3, "C4.3": 3} |

## By subset

| Group | N | Primary counts | All-label counts |
| --- | ---: | --- | --- |
| engineering_system | 78 | {"C1.1": 9, "C1.2": 58, "C2.1": 1, "C2.2": 4, "C2.3": 2, "C3.1": 1, "C3.2": 1, "C3.3": 1, "C4.3": 1} | {"C1.1": 9, "C1.2": 60, "C2.1": 10, "C2.2": 18, "C2.3": 12, "C3.1": 17, "C3.2": 13, "C3.3": 13, "C3.4": 1, "C4.1": 8, "C4.2": 11, "C4.3": 8} |
| grammar_stress_test | 42 | {"C1.1": 3, "C1.2": 35, "C2.1": 1, "C2.2": 1, "C3.1": 1, "C3.4": 1} | {"C1.1": 3, "C1.2": 35, "C2.1": 4, "C2.2": 5, "C2.3": 2, "C3.1": 8, "C3.2": 3, "C3.3": 4, "C3.4": 1, "C4.1": 3, "C4.2": 5, "C4.3": 8} |

## By difficulty

| Group | N | Primary counts | All-label counts |
| --- | ---: | --- | --- |
| complex | 52 | {"C1.1": 6, "C1.2": 40, "C2.1": 1, "C2.2": 2, "C2.3": 1, "C3.1": 1, "C3.3": 1} | {"C1.1": 6, "C1.2": 41, "C2.1": 7, "C2.2": 16, "C2.3": 8, "C3.1": 13, "C3.2": 9, "C3.3": 14, "C4.1": 7, "C4.2": 12, "C4.3": 6} |
| medium | 51 | {"C1.1": 5, "C1.2": 39, "C2.1": 1, "C2.2": 1, "C2.3": 1, "C3.1": 1, "C3.2": 1, "C3.4": 1, "C4.3": 1} | {"C1.1": 5, "C1.2": 40, "C2.1": 6, "C2.2": 4, "C2.3": 5, "C3.1": 12, "C3.2": 6, "C3.3": 3, "C3.4": 2, "C4.1": 4, "C4.2": 4, "C4.3": 10} |
| simple | 17 | {"C1.1": 1, "C1.2": 14, "C2.2": 2} | {"C1.1": 1, "C1.2": 14, "C2.1": 1, "C2.2": 3, "C2.3": 1, "C3.2": 1} |

## Semantic/repair screens

Silent-case labels: {"S0.1": 21, "S1.1": 2, "S1.3": 4, "S1.4": 3, "S2": 6, "S3": 2}.
All 30 low-topology cases received clause-level Coder 1 review: 9 confirmed requirement gaps; 21 source-covered screen negatives (S0.1).
S1.5 cases have no established omission; low F1 alone is not semantic failure evidence.
GCR: 38/225 regression screens; 33/225 deletion screens; 5 overlap; 38/38 regression screens reproduced in the current scope replay.
Saved flags and replay discrepancies remain visible in GCR_SOURCE_AUDIT.json.

## Label coverage (not a theoretical saturation claim)

| Coded cases | Cumulative observed codes | New codes in last 10 |
| ---: | ---: | --- |
| 0 | 0 |  |
| 10 | 9 | C1.2, C2.1, C2.2, C2.3, C3.1, C3.2, C3.3, C4.1, C4.3 |
| 20 | 11 | C1.1, C4.2 |
| 30 | 11 |  |
| 40 | 11 |  |
| 50 | 11 |  |
| 60 | 11 |  |
| 70 | 11 |  |
| 80 | 12 | C3.4 |
| 90 | 12 |  |
| 100 | 12 |  |
| 110 | 12 |  |
| 120 | 12 |  |

Descriptive label-coverage curve only; no theoretical saturation claimed while candidate roots and semantic equivalence remain unadjudicated.

## Validation and pending work

108/120 scoped counterfactuals compile; 111 cases have replayed interventions.
The 109 compiler passes include 1 truncated-prefix pass, which is excluded from full local repairs. There are 9 empty and 3 nonempty truncated outputs; no missing continuation was generated.
The three codebook snapshots are retrospective batch-restricted exports, not prospectively sealed coding rounds.
Source coverage is not formal behavioral equivalence. Compiler success alone does not prove a unique minimal causal set. Have an independent human annotate the blind packet before claiming inter-rater agreement.
Give Coder 2 only blind_annotation_packet/. Keep BLIND_KEY_PRIVATE.json and all Coder 1 outputs private.
No kappa is reported until real independent annotations are returned.
