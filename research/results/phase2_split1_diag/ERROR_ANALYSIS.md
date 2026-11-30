# Phase 2 Empirical Error & Conformance Illusion Analysis (Split 1 Dev Diag)

- Total error diagnostics across all rounds: **21406** (unique normalized patterns: **92**)
- Conformance Illusion cases (valid model with `Entity-R < 0.60` or `Rel-F1 < 0.40`): **92**
- Vanilla GCR transitions: `{'r1_fail__final_pass': 116, 'r1_fail__final_fail': 76, 'r1_pass__final_pass': 33}`
- Vanilla GCR `cross_block_regression` cases: **30**; `delete_to_pass` cases: **28**

## Top 20 Normalized OMG Pilot 0.63.1 Diagnostic Patterns

| Rank | Kind | Count | Engineering | StressTest | Normalized Message |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `syntax` | 3947 | 2808 | 1139 | `no viable alternative at input '<ID>'` |
| 2 | `semantic` | 3274 | 2973 | 301 | `Couldn't resolve reference to Type '<ID>'.` |
| 3 | `semantic` | 2869 | 2731 | 138 | `An attribute must be typed by attribute definitions.` |
| 4 | `semantic` | 2286 | 2096 | 190 | `Couldn't resolve reference to Feature '<ID>'.` |
| 5 | `semantic` | 1761 | 1684 | 77 | `Couldn't resolve reference to Element '<ID>'.` |
| 6 | `semantic` | 1055 | 1045 | 10 | `Cannot override a binding feature value` |
| 7 | `semantic` | 775 | 590 | 185 | `A usage must be typed by definitions.` |
| 8 | `semantic` | 722 | 549 | 173 | `Must have at least two related elements` |
| 9 | `semantic` | 630 | 580 | 50 | `An occurrence, item or part must be typed by occurrence definitions.` |
| 10 | `syntax` | 562 | 374 | 188 | `mismatched input '<ID>' expecting '<ID>'` |
| 11 | `semantic` | 329 | 276 | 53 | `Cannot identify flow end (use dot notation)` |
| 12 | `syntax` | 252 | 157 | 95 | `missing EOF at '<ID>'` |
| 13 | `semantic` | 236 | 189 | 47 | `Must be an accessible feature (use dot notation for nesting)` |
| 14 | `syntax` | 180 | 130 | 50 | `missing '<ID>' at '<ID>'` |
| 15 | `syntax` | 175 | 124 | 51 | `Empty extracted SysML source.` |
| 16 | `semantic` | 174 | 172 | 2 | `Couldn't resolve reference to Classifier '<ID>'.` |
| 17 | `syntax` | 161 | 91 | 70 | `extraneous input '<ID>' expecting EOF` |
| 18 | `semantic` | 133 | 113 | 20 | `Must invoke a behavior or a behavioral feature` |
| 19 | `semantic` | 131 | 122 | 9 | `A flow usage must be typed by flow definitions.` |
| 20 | `semantic` | 112 | 104 | 8 | `Redefining feature must have a compatible direction` |

## Reasoning Token & Latency Percentiles (at `max_tokens=32768`, `timeout=600s`)

| Model::Baseline | N | Trunc | ExtFail | Reason P50 | Reason P90 | Reason Max | Latency P50 (ms) | Latency P90 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `dashscope__deepseek-v4.1-flash::cot` | 75 | 0 | 0 | 13852.0 | 21504.0 | 24676.0 | 81928.07 | 128862.63 |
| `dashscope__deepseek-v4.1-flash::few_shot` | 75 | 0 | 0 | 10334.0 | 17387.0 | 23078.0 | 66292.51 | 108186.2 |
| `dashscope__deepseek-v4.1-flash::vanilla_gcr` | 75 | 6 | 2 | 29901.0 | 81485.0 | 102999.0 | 181629.11 | 491558.53 |
| `dashscope__deepseek-v4.1-flash::zero_shot` | 75 | 0 | 0 | 10745.0 | 17177.0 | 20529.0 | 59041.3 | 88477.48 |
| `qwen4-max::cot` | 75 | 16 | 4 | 15102.0 | 30323.0 | 32768.0 | 173925.62 | 322462.3 |
| `qwen4-max::few_shot` | 75 | 1 | 0 | 5141.0 | 18550.0 | 29423.0 | 60836.67 | 227663.3 |
| `qwen4-max::vanilla_gcr` | 75 | 15 | 1 | 21284.0 | 91399.0 | 113521.0 | 248520.77 | 977765.66 |
| `qwen4-max::zero_shot` | 75 | 7 | 0 | 9762.0 | 23007.0 | 31647.0 | 121910.75 | 278797.57 |
| `zhipu__glm-5.4::cot` | 75 | 29 | 27 | 23941.0 | 32767.0 | 32767.0 | 255625.87 | 396283.77 |
| `zhipu__glm-5.4::few_shot` | 75 | 14 | 13 | 17357.0 | 32767.0 | 32768.0 | 177378.38 | 450532.93 |
| `zhipu__glm-5.4::vanilla_gcr` | 75 | 35 | 18 | 77602.0 | 130957.0 | 131069.0 | 802214.98 | 1369131.92 |
| `zhipu__glm-5.4::zero_shot` | 75 | 22 | 21 | 20114.0 | 32767.0 | 32768.0 | 211541.5 | 364148.39 |
