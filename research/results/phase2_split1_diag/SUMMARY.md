# Phase 2 Baseline Evaluation Summary

- Config: `{"split": "research/data/processed/split1_dev_diag.jsonl", "sample_count": 75, "models": ["dashscope/deepseek-v4.1-flash", "qwen4-max", "zhipu/glm-5.4", "dashscope/kimi-k3.1-pro", "doubao-seed-2.1-pro", "MiniMax-M3.1-Flash"], "baselines": ["zero_shot", "few_shot", "cot", "vanilla_gcr"], "temperature": 0.0, "max_tokens": 65536, "timeout_seconds": 900.0, "tpm_limit": 500000, "seed": 42, "max_repair_rounds": 3, "stream": true, "thinking_mode": "default_enabled"}`

| Model | Baseline | N | Ext% | 1stTrunc% | AnyTrunc% | FinalTrunc% | CSR@1 | CSR@4 | Regress% | Del2Pass% | Kind-F1 | Ent-P | Ent-R | Ent-F1 | Rel-F1 | Val-N | Val-Ent-F1 | ReasonTok | OutTok | Latency(ms) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `dashscope/deepseek-v4.1-flash` | `zero_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 16.0% | 16.0% | 0.0% | 0.0% | 0.134 | 0.121 | 0.134 | 0.126 | 0.104 | 12 | 0.787 | 10610 | 613 | 57588 |
| `dashscope/deepseek-v4.1-flash` | `few_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 41.3% | 41.3% | 0.0% | 0.0% | 0.314 | 0.276 | 0.317 | 0.290 | 0.240 | 31 | 0.702 | 10381 | 497 | 65513 |
| `dashscope/deepseek-v4.1-flash` | `cot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 14.7% | 14.7% | 0.0% | 0.0% | 0.130 | 0.119 | 0.126 | 0.122 | 0.102 | 11 | 0.833 | 14234 | 765 | 83949 |
| `dashscope/deepseek-v4.1-flash` | `vanilla_gcr` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 16.0% | 69.3% | 25.3% | 4.0% | 0.500 | 0.436 | 0.531 | 0.468 | 0.364 | 52 | 0.675 | 37936 | 2047 | 229765 |
| `qwen4-max` | `zero_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 21.3% | 21.3% | 0.0% | 0.0% | 0.174 | 0.153 | 0.183 | 0.164 | 0.143 | 16 | 0.767 | 10425 | 2125 | 130136 |
| `qwen4-max` | `few_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 37.3% | 37.3% | 0.0% | 0.0% | 0.268 | 0.211 | 0.305 | 0.243 | 0.190 | 28 | 0.650 | 7944 | 1314 | 95728 |
| `qwen4-max` | `cot` | 75 | 100.0% | 1.3% | 1.3% | 1.3% | 22.7% | 22.7% | 0.0% | 0.0% | 0.188 | 0.167 | 0.197 | 0.177 | 0.158 | 17 | 0.783 | 15965 | 3447 | 187340 |
| `qwen4-max` | `vanilla_gcr` | 75 | 100.0% | 0.0% | 4.0% | 0.0% | 21.3% | 80.0% | 12.0% | 13.3% | 0.520 | 0.433 | 0.647 | 0.487 | 0.391 | 60 | 0.609 | 33152 | 5738 | 392335 |
| `zhipu/glm-5.4` | `zero_shot` | 75 | 97.3% | 4.0% | 4.0% | 4.0% | 6.7% | 6.7% | 0.0% | 0.0% | 0.060 | 0.053 | 0.064 | 0.057 | 0.049 | 5 | 0.860 | 22675 | 906 | 231103 |
| `zhipu/glm-5.4` | `few_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 18.7% | 18.7% | 0.0% | 0.0% | 0.157 | 0.144 | 0.159 | 0.150 | 0.121 | 14 | 0.802 | 17141 | 604 | 192724 |
| `zhipu/glm-5.4` | `cot` | 75 | 98.7% | 4.0% | 4.0% | 4.0% | 10.7% | 10.7% | 0.0% | 0.0% | 0.079 | 0.075 | 0.087 | 0.078 | 0.070 | 8 | 0.728 | 26217 | 1038 | 277847 |
| `zhipu/glm-5.4` | `vanilla_gcr` | 75 | 97.3% | 4.0% | 6.7% | 4.0% | 6.7% | 64.0% | 25.3% | 14.7% | 0.438 | 0.396 | 0.481 | 0.413 | 0.325 | 48 | 0.645 | 77686 | 3243 | 896867 |
| `dashscope/kimi-k3.1-pro` | `zero_shot` | 75 | 97.3% | 0.0% | 0.0% | 0.0% | 16.0% | 16.0% | 0.0% | 0.0% | 0.150 | 0.148 | 0.144 | 0.146 | 0.123 | 12 | 0.910 | 9772 | 532 | 221018 |
| `dashscope/kimi-k3.1-pro` | `few_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 34.7% | 34.7% | 0.0% | 0.0% | 0.276 | 0.260 | 0.271 | 0.259 | 0.210 | 26 | 0.746 | 9614 | 499 | 234545 |
| `dashscope/kimi-k3.1-pro` | `cot` | 75 | 98.7% | 1.3% | 1.3% | 1.3% | 26.7% | 26.7% | 0.0% | 0.0% | 0.228 | 0.222 | 0.215 | 0.217 | 0.172 | 20 | 0.815 | 11969 | 633 | 289981 |
| `dashscope/kimi-k3.1-pro` | `vanilla_gcr` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 16.0% | 70.7% | 17.3% | 12.0% | 0.564 | 0.538 | 0.552 | 0.540 | 0.433 | 53 | 0.765 | 31404 | 1798 | 754927 |
| `doubao-seed-2.1-pro` | `zero_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 6.7% | 6.7% | 0.0% | 0.0% | 0.061 | 0.055 | 0.061 | 0.058 | 0.045 | 5 | 0.866 | 17200 | 716 | 477014 |
| `doubao-seed-2.1-pro` | `few_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 16.0% | 16.0% | 0.0% | 0.0% | 0.141 | 0.127 | 0.137 | 0.132 | 0.107 | 12 | 0.822 | 16860 | 734 | 489451 |
| `doubao-seed-2.1-pro` | `cot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 8.0% | 8.0% | 0.0% | 0.0% | 0.073 | 0.066 | 0.072 | 0.069 | 0.053 | 6 | 0.858 | 18148 | 864 | 507457 |
| `doubao-seed-2.1-pro` | `vanilla_gcr` | 75 | 97.3% | 0.0% | 0.0% | 0.0% | 6.7% | 32.0% | 38.7% | 8.0% | 0.250 | 0.222 | 0.261 | 0.235 | 0.187 | 24 | 0.736 | 67162 | 2745 | 1923145 |
| `MiniMax-M3.1-Flash` | `zero_shot` | 75 | 97.3% | 1.3% | 1.3% | 1.3% | 1.3% | 1.3% | 0.0% | 0.0% | 0.012 | 0.013 | 0.011 | 0.012 | 0.008 | 1 | 0.923 | 5110 | 19464 | 221283 |
| `MiniMax-M3.1-Flash` | `few_shot` | 75 | 100.0% | 1.3% | 1.3% | 1.3% | 13.3% | 13.3% | 0.0% | 0.0% | 0.116 | 0.112 | 0.114 | 0.112 | 0.093 | 10 | 0.843 | 24356 | 692 | 246971 |
| `MiniMax-M3.1-Flash` | `cot` | 75 | 97.3% | 5.3% | 5.3% | 5.3% | 4.0% | 4.0% | 0.0% | 0.0% | 0.028 | 0.024 | 0.035 | 0.028 | 0.022 | 3 | 0.697 | 12051 | 20547 | 284099 |
| `MiniMax-M3.1-Flash` | `vanilla_gcr` | 75 | 100.0% | 1.3% | 2.7% | 0.0% | 1.3% | 28.0% | 37.3% | 8.0% | 0.193 | 0.174 | 0.209 | 0.186 | 0.147 | 21 | 0.665 | 66458 | 21581 | 896996 |

## Observed Response Models (All Rounds)

| Model | Baseline | Observed Snapshots (All-Round Call Counts) |
| :--- | :--- | :--- |
| `dashscope/deepseek-v4.1-flash` | `zero_shot` | `{"deepseek-v4.1-flash-1017": 75}` |
| `dashscope/deepseek-v4.1-flash` | `few_shot` | `{"deepseek-v4.1-flash-1017": 75}` |
| `dashscope/deepseek-v4.1-flash` | `cot` | `{"deepseek-v4.1-flash-1017": 75}` |
| `dashscope/deepseek-v4.1-flash` | `vanilla_gcr` | `{"deepseek-v4.1-flash-1017": 206}` |
| `qwen4-max` | `zero_shot` | `{"qwen4-max": 75}` |
| `qwen4-max` | `few_shot` | `{"qwen4-max": 75}` |
| `qwen4-max` | `cot` | `{"qwen4-max": 75}` |
| `qwen4-max` | `vanilla_gcr` | `{"qwen4-max": 182}` |
| `zhipu/glm-5.4` | `zero_shot` | `{"glm-5.4": 75}` |
| `zhipu/glm-5.4` | `few_shot` | `{"glm-5.4": 75}` |
| `zhipu/glm-5.4` | `cot` | `{"glm-5.4": 75}` |
| `zhipu/glm-5.4` | `vanilla_gcr` | `{"glm-5.4": 239}` |
| `dashscope/kimi-k3.1-pro` | `zero_shot` | `{"kimi-k3.1-pro": 75}` |
| `dashscope/kimi-k3.1-pro` | `few_shot` | `{"kimi-k3.1-pro": 75}` |
| `dashscope/kimi-k3.1-pro` | `cot` | `{"kimi-k3.1-pro": 75}` |
| `dashscope/kimi-k3.1-pro` | `vanilla_gcr` | `{"kimi-k3.1-pro": 200}` |
| `doubao-seed-2.1-pro` | `zero_shot` | `{"doubao-seed-2-1-pro-260915": 75}` |
| `doubao-seed-2.1-pro` | `few_shot` | `{"doubao-seed-2-1-pro-260915": 75}` |
| `doubao-seed-2.1-pro` | `cot` | `{"doubao-seed-2-1-pro-260915": 75}` |
| `doubao-seed-2.1-pro` | `vanilla_gcr` | `{"doubao-seed-2-1-pro-260915": 263}` |
| `MiniMax-M3.1-Flash` | `zero_shot` | `{"MiniMax-M3.1-Flash": 75}` |
| `MiniMax-M3.1-Flash` | `few_shot` | `{"MiniMax-M3.1-Flash": 75}` |
| `MiniMax-M3.1-Flash` | `cot` | `{"MiniMax-M3.1-Flash": 75}` |
| `MiniMax-M3.1-Flash` | `vanilla_gcr` | `{"MiniMax-M3.1-Flash": 272}` |
