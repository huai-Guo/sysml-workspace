# Phase 2 Empirical Error & Conformance Illusion Analysis (Split 1 Dev Diag)

- Total error diagnostics across all rounds: **23498** (unique normalized patterns: **92**)
- Conformance Illusion cases (valid model with `Entity-R < 0.60` or `Rel-F1 < 0.40`): **76**
- Vanilla GCR transitions: `{'r1_fail__final_fail': 97, 'r1_fail__final_pass': 101, 'r1_pass__final_pass': 27}`
- Vanilla GCR `cross_block_regression` cases: **38**; `delete_to_pass` cases: **33**

## Top 20 Normalized OMG Pilot 0.63.1 Diagnostic Patterns

| Rank | Kind | Count | Engineering | StressTest | Normalized Message |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `syntax` | 5095 | 3457 | 1638 | `no viable alternative at input '<ID>'` |
| 2 | `semantic` | 3482 | 3116 | 366 | `Couldn't resolve reference to Type '<ID>'.` |
| 3 | `semantic` | 2670 | 2502 | 168 | `An attribute must be typed by attribute definitions.` |
| 4 | `semantic` | 2429 | 2212 | 217 | `Couldn't resolve reference to Feature '<ID>'.` |
| 5 | `semantic` | 1396 | 1313 | 83 | `Couldn't resolve reference to Element '<ID>'.` |
| 6 | `semantic` | 1053 | 821 | 232 | `A usage must be typed by definitions.` |
| 7 | `semantic` | 891 | 882 | 9 | `Cannot override a binding feature value` |
| 8 | `semantic` | 871 | 656 | 215 | `Must have at least two related elements` |
| 9 | `semantic` | 724 | 670 | 54 | `An occurrence, item or part must be typed by occurrence definitions.` |
| 10 | `syntax` | 659 | 432 | 227 | `mismatched input '<ID>' expecting '<ID>'` |
| 11 | `semantic` | 381 | 316 | 65 | `Cannot identify flow end (use dot notation)` |
| 12 | `syntax` | 318 | 190 | 128 | `missing EOF at '<ID>'` |
| 13 | `semantic` | 307 | 239 | 68 | `Must be an accessible feature (use dot notation for nesting)` |
| 14 | `syntax` | 201 | 138 | 63 | `missing '<ID>' at '<ID>'` |
| 15 | `semantic` | 196 | 189 | 7 | `Couldn't resolve reference to Classifier '<ID>'.` |
| 16 | `syntax` | 181 | 129 | 52 | `Empty extracted SysML source.` |
| 17 | `syntax` | 180 | 109 | 71 | `extraneous input '<ID>' expecting EOF` |
| 18 | `semantic` | 150 | 122 | 28 | `Must invoke a behavior or a behavioral feature` |
| 19 | `semantic` | 145 | 133 | 12 | `A port must be typed by port definitions.` |
| 20 | `semantic` | 138 | 124 | 14 | `A flow usage must be typed by flow definitions.` |

## Reasoning Token & Latency Percentiles (at `max_tokens=32768`, `timeout=600s`)

| Model::Baseline | N | Trunc | ExtFail | Reason P50 | Reason P90 | Reason Max | Latency P50 (ms) | Latency P90 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `deepseek-v4-flash::cot` | 75 | 2 | 2 | 25279.0 | 39692.0 | 54061.0 | 257778.64 | 408826.65 |
| `deepseek-v4-flash::few_shot` | 75 | 1 | 1 | 24118.0 | 38003.0 | 48897.0 | 274540.88 | 406679.71 |
| `deepseek-v4-flash::vanilla_gcr` | 75 | 8 | 0 | 90520.0 | 145219.0 | 171087.0 | 913958.77 | 1587576.12 |
| `deepseek-v4-flash::zero_shot` | 75 | 2 | 2 | 18458.0 | 34059.0 | 42840.0 | 190254.81 | 365658.88 |
| `qwen4-max::cot` | 75 | 16 | 4 | 15102.0 | 30323.0 | 32768.0 | 173925.62 | 322462.3 |
| `qwen4-max::few_shot` | 75 | 1 | 0 | 5141.0 | 18550.0 | 29423.0 | 60836.67 | 227663.3 |
| `qwen4-max::vanilla_gcr` | 75 | 15 | 1 | 21284.0 | 91399.0 | 113521.0 | 248520.77 | 977765.66 |
| `qwen4-max::zero_shot` | 75 | 7 | 0 | 9762.0 | 23007.0 | 31647.0 | 121910.75 | 278797.57 |
| `zhipu__glm-5.4::cot` | 75 | 29 | 27 | 23941.0 | 32767.0 | 32767.0 | 255625.87 | 396283.77 |
| `zhipu__glm-5.4::few_shot` | 75 | 14 | 13 | 17357.0 | 32767.0 | 32768.0 | 177378.38 | 450532.93 |
| `zhipu__glm-5.4::vanilla_gcr` | 75 | 35 | 18 | 77602.0 | 130957.0 | 131069.0 | 802214.98 | 1369131.92 |
| `zhipu__glm-5.4::zero_shot` | 75 | 22 | 21 | 20114.0 | 32767.0 | 32768.0 | 211541.5 | 364148.39 |
