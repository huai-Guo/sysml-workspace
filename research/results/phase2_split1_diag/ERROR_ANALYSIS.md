# Phase 2 Empirical Error & Conformance Illusion Analysis (Split 1 Dev Diag)

- Total error diagnostics across all rounds: **63514** (unique normalized patterns: **111**)
- Conformance Illusion cases (valid model with `Entity-R < 0.60` or `Rel-F1 < 0.40`): **152**
- Vanilla GCR transitions: `{'r1_fail__final_pass': 207, 'r1_fail__final_fail': 192, 'r1_pass__final_pass': 51}`
- Vanilla GCR `cross_block_regression` cases: **117**; `delete_to_pass` cases: **45**

## Top 20 Normalized OMG Pilot 0.63.1 Diagnostic Patterns

| Rank | Kind | Count | Engineering | StressTest | Normalized Message |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `syntax` | 14454 | 10880 | 3574 | `no viable alternative at input '<ID>'` |
| 2 | `semantic` | 8777 | 7966 | 811 | `Couldn't resolve reference to Type '<ID>'.` |
| 3 | `semantic` | 8030 | 7687 | 343 | `An attribute must be typed by attribute definitions.` |
| 4 | `semantic` | 5917 | 5306 | 611 | `Couldn't resolve reference to Feature '<ID>'.` |
| 5 | `semantic` | 4815 | 4563 | 252 | `Couldn't resolve reference to Element '<ID>'.` |
| 6 | `semantic` | 4364 | 3886 | 478 | `A usage must be typed by definitions.` |
| 7 | `semantic` | 3045 | 3029 | 16 | `Cannot override a binding feature value` |
| 8 | `semantic` | 1857 | 1368 | 489 | `Must have at least two related elements` |
| 9 | `syntax` | 1577 | 1042 | 535 | `mismatched input '<ID>' expecting '<ID>'` |
| 10 | `semantic` | 1307 | 1183 | 124 | `An occurrence, item or part must be typed by occurrence definitions.` |
| 11 | `semantic` | 792 | 701 | 91 | `Cannot identify flow end (use dot notation)` |
| 12 | `syntax` | 772 | 474 | 298 | `missing EOF at '<ID>'` |
| 13 | `semantic` | 510 | 364 | 146 | `Must be an accessible feature (use dot notation for nesting)` |
| 14 | `syntax` | 439 | 289 | 150 | `missing '<ID>' at '<ID>'` |
| 15 | `semantic` | 416 | 362 | 54 | `Must invoke a behavior or a behavioral feature` |
| 16 | `semantic` | 410 | 399 | 11 | `Couldn't resolve reference to Classifier '<ID>'.` |
| 17 | `syntax` | 405 | 266 | 139 | `extraneous input '<ID>' expecting EOF` |
| 18 | `semantic` | 373 | 355 | 18 | `A flow usage must be typed by flow definitions.` |
| 19 | `syntax` | 349 | 310 | 39 | `no viable alternative at character '<ID>'` |
| 20 | `semantic` | 344 | 326 | 18 | `Must be a valid feature` |

## Reasoning Token & Latency Percentiles (at `max_tokens=65536`, `timeout=900s`)

| Model::Baseline | N | Trunc | ExtFail | Reason P50 | Reason P90 | Reason Max | Latency P50 (ms) | Latency P90 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `MiniMax-M3.1-Flash::cot` | 75 | 4 | 2 | 0.0 | 41559.0 | 51266.0 | 259474.51 | 567537.52 |
| `MiniMax-M3.1-Flash::few_shot` | 75 | 1 | 0 | 23637.0 | 41090.0 | 54413.0 | 208635.57 | 419779.65 |
| `MiniMax-M3.1-Flash::vanilla_gcr` | 75 | 2 | 0 | 66949.0 | 120417.0 | 153572.0 | 782322.88 | 1797539.99 |
| `MiniMax-M3.1-Flash::zero_shot` | 75 | 1 | 2 | 0.0 | 23124.0 | 42244.0 | 194425.56 | 385308.36 |
| `dashscope__deepseek-v4.1-flash::cot` | 75 | 0 | 0 | 13852.0 | 21504.0 | 24676.0 | 81928.07 | 128862.63 |
| `dashscope__deepseek-v4.1-flash::few_shot` | 75 | 0 | 0 | 10334.0 | 17387.0 | 23078.0 | 66292.51 | 108186.2 |
| `dashscope__deepseek-v4.1-flash::vanilla_gcr` | 75 | 0 | 0 | 29901.0 | 75139.0 | 97447.0 | 181629.11 | 461820.57 |
| `dashscope__deepseek-v4.1-flash::zero_shot` | 75 | 0 | 0 | 10745.0 | 17177.0 | 20529.0 | 59041.3 | 88477.48 |
| `dashscope__kimi-k3.1-pro::cot` | 75 | 1 | 1 | 9150.0 | 24570.0 | 65536.0 | 218087.96 | 594538.83 |
| `dashscope__kimi-k3.1-pro::few_shot` | 75 | 0 | 0 | 7534.0 | 18652.0 | 37818.0 | 179286.01 | 467082.03 |
| `dashscope__kimi-k3.1-pro::vanilla_gcr` | 75 | 0 | 0 | 26004.0 | 70438.0 | 98488.0 | 607965.24 | 1562460.57 |
| `dashscope__kimi-k3.1-pro::zero_shot` | 75 | 0 | 2 | 7852.0 | 18718.0 | 39743.0 | 176834.62 | 446705.3 |
| `doubao-seed-2.1-pro::cot` | 75 | 0 | 0 | 18886.0 | 27949.0 | 36843.0 | 531816.85 | 796349.79 |
| `doubao-seed-2.1-pro::few_shot` | 75 | 0 | 0 | 17921.0 | 28433.0 | 32074.0 | 493916.89 | 794654.4 |
| `doubao-seed-2.1-pro::vanilla_gcr` | 75 | 0 | 2 | 68962.0 | 112770.0 | 141461.0 | 1871829.06 | 3191029.67 |
| `doubao-seed-2.1-pro::zero_shot` | 75 | 0 | 0 | 17920.0 | 26931.0 | 29351.0 | 498060.63 | 748460.36 |
| `qwen4-max::cot` | 75 | 1 | 0 | 15102.0 | 33981.0 | 42985.0 | 173925.62 | 419307.45 |
| `qwen4-max::few_shot` | 75 | 0 | 0 | 5141.0 | 18550.0 | 29228.0 | 60836.67 | 227663.3 |
| `qwen4-max::vanilla_gcr` | 75 | 3 | 0 | 21284.0 | 86502.0 | 122021.0 | 248520.77 | 1045751.85 |
| `qwen4-max::zero_shot` | 75 | 0 | 0 | 9762.0 | 21284.0 | 30324.0 | 121910.75 | 260294.72 |
| `zhipu__glm-5.4::cot` | 75 | 3 | 1 | 20462.0 | 55225.0 | 63444.0 | 229501.8 | 566141.01 |
| `zhipu__glm-5.4::few_shot` | 75 | 0 | 0 | 17276.0 | 31586.0 | 45712.0 | 172115.45 | 417116.1 |
| `zhipu__glm-5.4::vanilla_gcr` | 75 | 5 | 2 | 65431.0 | 166428.0 | 202323.0 | 665324.55 | 1732931.86 |
| `zhipu__glm-5.4::zero_shot` | 75 | 3 | 2 | 19321.0 | 47214.0 | 58748.0 | 202438.93 | 446182.5 |
