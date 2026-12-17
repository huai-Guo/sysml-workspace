# H2b 38-Pair Lossless V2 Dual-Blind Review Report (ChatGPT vs Gemini)

## 1. Delivery-Chain & Blinding Integrity

- **Completed pairs**: `38 / 38` for both independent closed-book raters (`ChatGPT` & `Gemini`), each using independently randomized pair order and A/B orientation.
- **Canary verification**: ChatGPT `38 / 38` strict PASS; Gemini `37 / 38` strict PASS (`H2BV2_034` repeated twice with identical labels `B / mixed / A / NA` and `saw_wildcard_import_intact=true` + literal `0..*` present; a single pair of `*` was italicized by chat-input Markdown rendering).

## 2. Inter-Rater Reliability (Canonicalized to `before` vs `candidate`)

| Scope | N | Exact Agree | Agreement | Cohen's κ | Gwet's AC1 |
|---|---:|---:|---:|---:|---:|
| **All 4 dimensions (152 cells)** | 152 | 107 | 0.7039 | 0.5669 | 0.6436 |
| Non-NA cells (either rater ≠ NA) | 131 | 86 | 0.6565 | 0.4342 | 0.5960 |
| Both-applicable cells (both ≠ NA) | 125 | 86 | 0.6880 | 0.4734 | 0.6124 |
| **Pair-level overall verdict (38 pairs)** | 38 | 22 | 0.5789 | 0.4381 | 0.4425 |

- **Strict opposite-direction conflicts (`candidate_better` vs `before_better`)**: `11 / 152` cells (`5 / 38` pairs).

### Per-Dimension Reliability

| Dimension | N | Exact Agree | Agreement | Cohen's κ | Gwet's AC1 |
|---|---:|---:|---:|---:|---:|
| `elements` | 38 | 24 | 0.6316 | 0.2791 | 0.5600 |
| `relations` | 38 | 25 | 0.6579 | 0.5070 | 0.5568 |
| `constraints` | 38 | 28 | 0.7368 | 0.5833 | 0.6672 |
| `behavior` | 38 | 30 | 0.7895 | 0.7074 | 0.7436 |

## 3. Per-Stratum Pair-Level Directional Verdicts

| Stratum | N | Exact Agree | ChatGPT Verdicts | Gemini Verdicts | Unanimous Verdicts |
|---|---:|---:|---|---|---|
| `decrease` | 12 | 7/12 | `{'before_better': 2, 'candidate_better': 3, 'equal': 6, 'mixed': 1}` | `{'candidate_better': 4, 'equal': 8}` | `{'candidate_better': 2, 'equal': 5}` |
| `masked` | 12 | 7/12 | `{'before_better': 6, 'candidate_better': 2, 'equal': 2, 'mixed': 2}` | `{'before_better': 3, 'candidate_better': 4, 'equal': 2, 'mixed': 3}` | `{'before_better': 3, 'candidate_better': 1, 'equal': 2, 'mixed': 1}` |
| `no_count_warning` | 12 | 6/12 | `{'before_better': 5, 'candidate_better': 2, 'equal': 3, 'mixed': 2}` | `{'before_better': 3, 'candidate_better': 5, 'equal': 1, 'mixed': 3}` | `{'before_better': 2, 'candidate_better': 2, 'equal': 1, 'mixed': 1}` |
| `trigger` | 2 | 2/2 | `{'before_better': 2}` | `{'before_better': 2}` | `{'before_better': 2}` |

## 4. Pair-Level Disagreements (Priority Targets for 3rd-Rater Claude Blind Adjudication)

| Pair | Stratum | Sample | Model | ChatGPT Overall | Gemini Overall | Disagreeing Dimensions |
|---|---|---|---|---|---|---|
| `PAIR_001` | `masked` | `dev_src04_061` | `qwen4-max` | `mixed` | `mixed` | `elements:mixed/candidate_better; behavior:candidate_better/mixed` |
| `PAIR_002` | `masked` | `dev_src04_039` | `dashscope/deepseek-v4.1-flash` | `candidate_better` | `candidate_better` | `relations:candidate_better/equal; constraints:equal/NA` |
| `PAIR_003` | `no_count_warning` | `dev_src04_026` | `qwen4-max` | `mixed` | `before_better` | `constraints:candidate_better/equal` |
| `PAIR_004` | `decrease` | `dev_src04_029` | `qwen4-max` | `mixed` | `equal` | `elements:before_better/equal; constraints:candidate_better/equal` |
| `PAIR_005` | `no_count_warning` | `dev_src04_007` | `zhipu/glm-5.4` | `before_better` | `mixed` | `elements:before_better/candidate_better; relations:before_better/mixed` |
| `PAIR_007` | `decrease` | `dev_src04_086` | `dashscope/deepseek-v4.1-flash` | `candidate_better` | `equal` | `relations:candidate_better/equal; behavior:equal/NA` |
| `PAIR_008` | `trigger` | `dev_src04_010` | `zhipu/glm-5.4` | `before_better` | `before_better` | `behavior:before_better/equal` |
| `PAIR_010` | `masked` | `dev_src04_029` | `dashscope/deepseek-v4.1-flash` | `mixed` | `candidate_better` | `elements:before_better/candidate_better; constraints:equal/NA` |
| `PAIR_011` | `no_count_warning` | `dev_src04_007` | `zhipu/glm-5.4` | `before_better` | `candidate_better` | `elements:before_better/candidate_better; relations:before_better/candidate_better; constraints:before_better/candidate_better` |
| `PAIR_012` | `decrease` | `dev_src04_072` | `dashscope/deepseek-v4.1-flash` | `equal` | `candidate_better` | `elements:equal/candidate_better; relations:equal/candidate_better; behavior:equal/candidate_better` |
| `PAIR_013` | `masked` | `dev_src04_057` | `zhipu/glm-5.4` | `before_better` | `candidate_better` | `elements:before_better/candidate_better; relations:equal/candidate_better` |
| `PAIR_014` | `decrease` | `dev_src05_087` | `dashscope/deepseek-v4.1-flash` | `equal` | `equal` | `constraints:equal/NA` |
| `PAIR_015` | `no_count_warning` | `dev_src04_062` | `moonshot/kimi-k3.1-pro` | `equal` | `mixed` | `elements:equal/before_better; relations:equal/mixed` |
| `PAIR_017` | `no_count_warning` | `dev_src04_026` | `qwen4-max` | `equal` | `candidate_better` | `behavior:equal/candidate_better` |
| `PAIR_018` | `no_count_warning` | `dev_src04_003` | `zhipu/glm-5.4` | `before_better` | `candidate_better` | `elements:before_better/candidate_better; relations:before_better/candidate_better; behavior:equal/candidate_better` |
| `PAIR_019` | `masked` | `dev_src04_042` | `zhipu/glm-5.4` | `before_better` | `mixed` | `elements:equal/candidate_better; behavior:before_better/mixed` |
| `PAIR_022` | `masked` | `dev_src04_079` | `zhipu/glm-5.4` | `before_better` | `before_better` | `elements:before_better/equal; constraints:equal/before_better` |
| `PAIR_024` | `decrease` | `dev_src04_068` | `dashscope/deepseek-v4.1-flash` | `before_better` | `equal` | `relations:before_better/equal` |
| `PAIR_026` | `decrease` | `dev_src04_029` | `dashscope/deepseek-v4.1-flash` | `candidate_better` | `candidate_better` | `elements:equal/candidate_better; constraints:equal/NA` |
| `PAIR_027` | `masked` | `dev_src04_047` | `dashscope/deepseek-v4.1-flash` | `candidate_better` | `mixed` | `elements:candidate_better/mixed; relations:candidate_better/equal` |
| `PAIR_028` | `masked` | `dev_src04_001` | `qwen4-max` | `before_better` | `before_better` | `behavior:equal/before_better` |
| `PAIR_029` | `decrease` | `dev_src04_041` | `zhipu/glm-5.4` | `before_better` | `candidate_better` | `relations:before_better/candidate_better` |
| `PAIR_030` | `masked` | `dev_src04_067` | `qwen4-max` | `before_better` | `candidate_better` | `elements:before_better/candidate_better; relations:equal/candidate_better; constraints:NA/candidate_better` |
| `PAIR_038` | `no_count_warning` | `dev_src04_007` | `zhipu/glm-5.4` | `mixed` | `mixed` | `relations:before_better/mixed; constraints:before_better/candidate_better` |
