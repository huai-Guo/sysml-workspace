# Phase 2 Empirical Error & Conformance Illusion Analysis (Split 1 Dev Diag)

- Total error diagnostics across all rounds: **75384** (unique normalized patterns: **117**)
- Conformance Illusion cases (valid model with `Entity-R < 0.60` or `Rel-F1 < 0.40`): **195**
- Vanilla GCR transitions: `{'r1_fail__final_pass': 236, 'r1_fail__final_fail': 208, 'r1_pass__final_pass': 81}`
- Vanilla GCR `cross_block_regression` cases: **124**; `delete_to_pass` cases: **51**

## Top 20 Normalized OMG Pilot 0.63.1 Diagnostic Patterns

| Rank | Kind | Count | Engineering | StressTest | Normalized Message |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `syntax` | 16496 | 12350 | 4146 | `no viable alternative at input '<ID>'` |
| 2 | `semantic` | 11728 | 10787 | 941 | `Couldn't resolve reference to Type '<ID>'.` |
| 3 | `semantic` | 10854 | 10401 | 453 | `An attribute must be typed by attribute definitions.` |
| 4 | `semantic` | 5597 | 4943 | 654 | `Couldn't resolve reference to Feature '<ID>'.` |
| 5 | `semantic` | 5357 | 5037 | 320 | `Couldn't resolve reference to Element '<ID>'.` |
| 6 | `semantic` | 5341 | 4786 | 555 | `A usage must be typed by definitions.` |
| 7 | `semantic` | 3571 | 3539 | 32 | `Cannot override a binding feature value` |
| 8 | `semantic` | 2090 | 1524 | 566 | `Must have at least two related elements` |
| 9 | `syntax` | 1814 | 1205 | 609 | `mismatched input '<ID>' expecting '<ID>'` |
| 10 | `semantic` | 1450 | 1295 | 155 | `An occurrence, item or part must be typed by occurrence definitions.` |
| 11 | `semantic` | 981 | 848 | 133 | `Cannot identify flow end (use dot notation)` |
| 12 | `syntax` | 874 | 541 | 333 | `missing EOF at '<ID>'` |
| 13 | `semantic` | 639 | 618 | 21 | `A flow usage must be typed by flow definitions.` |
| 14 | `semantic` | 590 | 517 | 73 | `Must invoke a behavior or a behavioral feature` |
| 15 | `semantic` | 560 | 379 | 181 | `Must be an accessible feature (use dot notation for nesting)` |
| 16 | `semantic` | 513 | 496 | 17 | `Couldn't resolve reference to Classifier '<ID>'.` |
| 17 | `syntax` | 466 | 293 | 173 | `extraneous input '<ID>' expecting EOF` |
| 18 | `syntax` | 417 | 235 | 182 | `missing '<ID>' at '<ID>'` |
| 19 | `semantic` | 382 | 362 | 20 | `Must be a valid feature` |
| 20 | `syntax` | 347 | 308 | 39 | `no viable alternative at character '<ID>'` |

## Reasoning Token & Latency Percentiles (at `max_tokens=65536`, `timeout=900s`)

| Model::Baseline | N | Trunc | ExtFail | Reason P50 | Reason P90 | Reason Max | Latency P50 (ms) | Latency P90 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `MiniMax-M3.1-Flash::cot` | 75 | 4 | 2 | 0.0 | 41559.0 | 51266.0 | 259474.51 | 567537.52 |
| `MiniMax-M3.1-Flash::few_shot` | 75 | 1 | 0 | 23637.0 | 41090.0 | 54413.0 | 208635.57 | 419779.65 |
| `MiniMax-M3.1-Flash::vanilla_gcr` | 75 | 2 | 0 | 66949.0 | 120417.0 | 153572.0 | 782322.88 | 1797539.99 |
| `MiniMax-M3.1-Flash::zero_shot` | 75 | 1 | 2 | 0.0 | 23124.0 | 42244.0 | 194425.56 | 385308.36 |
| `dashscope__deepseek-v4.1-flash::cot` | 75 | 0 | 0 | 14413.0 | 22227.0 | 25379.0 | 95950.4 | 150056.14 |
| `dashscope__deepseek-v4.1-flash::few_shot` | 75 | 0 | 0 | 9794.0 | 16457.0 | 25959.0 | 61187.64 | 109065.29 |
| `dashscope__deepseek-v4.1-flash::vanilla_gcr` | 75 | 0 | 0 | 37031.0 | 78706.0 | 103166.0 | 217677.07 | 489379.38 |
| `dashscope__deepseek-v4.1-flash::zero_shot` | 75 | 0 | 0 | 9975.0 | 18387.0 | 22597.0 | 61568.1 | 116275.35 |
| `doubao-seed-2.1-pro::cot` | 75 | 0 | 0 | 18886.0 | 27949.0 | 36843.0 | 531816.85 | 796349.79 |
| `doubao-seed-2.1-pro::few_shot` | 75 | 0 | 0 | 17921.0 | 28433.0 | 32074.0 | 493916.89 | 794654.4 |
| `doubao-seed-2.1-pro::vanilla_gcr` | 75 | 0 | 2 | 68962.0 | 112770.0 | 141461.0 | 1871829.06 | 3191029.67 |
| `doubao-seed-2.1-pro::zero_shot` | 75 | 0 | 0 | 17920.0 | 26931.0 | 29351.0 | 498060.63 | 748460.36 |
| `hy4::cot` | 75 | 4 | 6 | 36687.0 | 56291.0 | 65536.0 | 614740.8 | 989452.93 |
| `hy4::few_shot` | 75 | 2 | 1 | 37920.0 | 50107.0 | 61996.0 | 562499.89 | 735365.51 |
| `hy4::vanilla_gcr` | 75 | 17 | 3 | 114791.0 | 205304.0 | 237903.0 | 2378644.4 | 4000866.51 |
| `hy4::zero_shot` | 75 | 3 | 1 | 39605.0 | 50807.0 | 65536.0 | 548456.18 | 739613.17 |
| `moonshot__kimi-k3.1-pro::cot` | 75 | 0 | 0 | 8438.0 | 20641.0 | 28708.0 | 174682.7 | 470462.92 |
| `moonshot__kimi-k3.1-pro::few_shot` | 75 | 0 | 0 | 7458.0 | 19249.0 | 25209.0 | 161388.57 | 417109.31 |
| `moonshot__kimi-k3.1-pro::vanilla_gcr` | 75 | 0 | 0 | 19089.0 | 51729.0 | 90240.0 | 481478.61 | 1197606.91 |
| `moonshot__kimi-k3.1-pro::zero_shot` | 75 | 0 | 0 | 7890.0 | 19023.0 | 26196.0 | 167426.94 | 431805.27 |
| `qwen4-max::cot` | 75 | 1 | 0 | 15560.0 | 34676.0 | 42985.0 | 198395.76 | 422524.14 |
| `qwen4-max::few_shot` | 75 | 0 | 0 | 5440.0 | 18014.0 | 28936.0 | 66293.46 | 215113.24 |
| `qwen4-max::vanilla_gcr` | 75 | 2 | 0 | 17974.0 | 84439.0 | 170509.0 | 224827.68 | 1001617.29 |
| `qwen4-max::zero_shot` | 75 | 0 | 0 | 7653.0 | 22676.0 | 30324.0 | 96658.76 | 282789.16 |
| `zhipu__glm-5.4::cot` | 75 | 5 | 3 | 31419.0 | 57187.0 | 63444.0 | 391961.35 | 603771.36 |
| `zhipu__glm-5.4::few_shot` | 75 | 0 | 0 | 20551.0 | 38869.0 | 58741.0 | 239550.59 | 513316.71 |
| `zhipu__glm-5.4::vanilla_gcr` | 75 | 11 | 5 | 75205.0 | 170222.0 | 220621.0 | 1067901.51 | 2306638.74 |
| `zhipu__glm-5.4::zero_shot` | 75 | 5 | 4 | 24697.0 | 49524.0 | 58748.0 | 312444.59 | 509291.27 |
