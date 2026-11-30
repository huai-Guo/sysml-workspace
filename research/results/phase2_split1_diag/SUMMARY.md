# Phase 2 Baseline Evaluation Summary

- Config: `{"split": "research/data/processed/split1_dev_diag.jsonl", "sample_count": 75, "models": ["dashscope/deepseek-v4.1-flash", "qwen4-max", "zhipu/glm-5.4"], "baselines": ["zero_shot", "few_shot", "cot", "vanilla_gcr"], "temperature": 0.0, "max_tokens": 32768, "timeout_seconds": 600.0, "tpm_limit": 500000, "seed": 42, "max_repair_rounds": 3, "thinking_mode": "default_enabled"}`

| Model | Baseline | N | Ext% | 1stTrunc% | AnyTrunc% | FinalTrunc% | CSR@1 | CSR@4 | Regress% | Del2Pass% | Kind-F1 | Ent-P | Ent-R | Ent-F1 | Rel-F1 | Val-N | Val-Ent-F1 | ReasonTok | OutTok | Latency(ms) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `dashscope/deepseek-v4.1-flash` | `zero_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 16.0% | 16.0% | 0.0% | 0.0% | 0.134 | 0.121 | 0.134 | 0.126 | 0.104 | 12 | 0.787 | 10610 | 613 | 57588 |
| `dashscope/deepseek-v4.1-flash` | `few_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 41.3% | 41.3% | 0.0% | 0.0% | 0.314 | 0.276 | 0.317 | 0.290 | 0.240 | 31 | 0.702 | 10381 | 497 | 65513 |
| `dashscope/deepseek-v4.1-flash` | `cot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 14.7% | 14.7% | 0.0% | 0.0% | 0.130 | 0.119 | 0.126 | 0.122 | 0.102 | 11 | 0.833 | 14234 | 765 | 83949 |
| `dashscope/deepseek-v4.1-flash` | `vanilla_gcr` | 75 | 97.3% | 0.0% | 8.0% | 2.7% | 16.0% | 66.7% | 21.3% | 4.0% | 0.483 | 0.422 | 0.512 | 0.452 | 0.354 | 50 | 0.677 | 39111 | 1775 | 234919 |
| `qwen4-max` | `zero_shot` | 75 | 100.0% | 9.3% | 9.3% | 9.3% | 21.3% | 21.3% | 0.0% | 0.0% | 0.174 | 0.153 | 0.183 | 0.164 | 0.143 | 16 | 0.767 | 10834 | 1601 | 129542 |
| `qwen4-max` | `few_shot` | 75 | 100.0% | 1.3% | 1.3% | 1.3% | 37.3% | 37.3% | 0.0% | 0.0% | 0.268 | 0.211 | 0.305 | 0.243 | 0.190 | 28 | 0.650 | 7951 | 1105 | 94472 |
| `qwen4-max` | `cot` | 75 | 94.7% | 21.3% | 21.3% | 21.3% | 22.7% | 22.7% | 0.0% | 0.0% | 0.188 | 0.167 | 0.197 | 0.177 | 0.158 | 17 | 0.783 | 15583 | 1990 | 171415 |
| `qwen4-max` | `vanilla_gcr` | 75 | 98.7% | 9.3% | 20.0% | 2.7% | 21.3% | 80.0% | 5.3% | 22.7% | 0.541 | 0.455 | 0.634 | 0.506 | 0.397 | 60 | 0.633 | 33748 | 3798 | 386353 |
| `zhipu/glm-5.4` | `zero_shot` | 75 | 72.0% | 29.3% | 29.3% | 29.3% | 6.7% | 6.7% | 0.0% | 0.0% | 0.060 | 0.053 | 0.064 | 0.057 | 0.049 | 5 | 0.860 | 20000 | 424 | 221012 |
| `zhipu/glm-5.4` | `few_shot` | 75 | 82.7% | 18.7% | 18.7% | 18.7% | 18.7% | 18.7% | 0.0% | 0.0% | 0.157 | 0.144 | 0.159 | 0.150 | 0.121 | 14 | 0.802 | 17620 | 414 | 209228 |
| `zhipu/glm-5.4` | `cot` | 75 | 64.0% | 38.7% | 38.7% | 38.7% | 9.3% | 9.3% | 0.0% | 0.0% | 0.072 | 0.071 | 0.078 | 0.072 | 0.067 | 7 | 0.773 | 21621 | 350 | 223949 |
| `zhipu/glm-5.4` | `vanilla_gcr` | 75 | 76.0% | 29.3% | 46.7% | 26.7% | 6.7% | 52.0% | 13.3% | 10.7% | 0.377 | 0.341 | 0.405 | 0.364 | 0.293 | 39 | 0.700 | 73627 | 1415 | 785943 |

## Observed Response Models (All Rounds)

| Model | Baseline | Observed Snapshots (All-Round Call Counts) |
| :--- | :--- | :--- |
| `dashscope/deepseek-v4.1-flash` | `zero_shot` | `{"deepseek-v4.1-flash-1017": 75}` |
| `dashscope/deepseek-v4.1-flash` | `few_shot` | `{"deepseek-v4.1-flash-1017": 75}` |
| `dashscope/deepseek-v4.1-flash` | `cot` | `{"deepseek-v4.1-flash-1017": 75}` |
| `dashscope/deepseek-v4.1-flash` | `vanilla_gcr` | `{"deepseek-v4.1-flash-1017": 208}` |
| `qwen4-max` | `zero_shot` | `{"qwen4-max": 75}` |
| `qwen4-max` | `few_shot` | `{"qwen4-max": 75}` |
| `qwen4-max` | `cot` | `{"qwen4-max": 75}` |
| `qwen4-max` | `vanilla_gcr` | `{"qwen4-max": 186}` |
| `zhipu/glm-5.4` | `zero_shot` | `{"glm-5.4": 75}` |
| `zhipu/glm-5.4` | `few_shot` | `{"glm-5.4": 75}` |
| `zhipu/glm-5.4` | `cot` | `{"glm-5.4": 75}` |
| `zhipu/glm-5.4` | `vanilla_gcr` | `{"glm-5.4": 246}` |
