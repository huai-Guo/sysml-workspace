# Phase 2 Baseline Evaluation Summary

- Config: `{"split": "research/data/processed/split1_dev_diag.jsonl", "sample_count": 75, "models": ["dashscope/deepseek-v4.1-flash", "qwen4-max", "zhipu/glm-5.4", "moonshot/kimi-k3.1-pro", "doubao-seed-2.1-pro", "MiniMax-M3.1-Flash", "hy4"], "baselines": ["zero_shot", "few_shot", "cot", "vanilla_gcr"], "temperature": 0.0, "observed_temperatures_by_model": {"dashscope/deepseek-v4.1-flash": [0.0], "qwen4-max": [0.0], "zhipu/glm-5.4": [0.0], "moonshot/kimi-k3.1-pro": [1.0], "doubao-seed-2.1-pro": [0.0], "MiniMax-M3.1-Flash": [0.0], "hy4": [1.0]}, "max_tokens": 65536, "observed_max_tokens_by_model": {"dashscope/deepseek-v4.1-flash": [65536], "qwen4-max": [65536], "zhipu/glm-5.4": [65536], "moonshot/kimi-k3.1-pro": [65536], "doubao-seed-2.1-pro": [65536], "MiniMax-M3.1-Flash": [65536], "hy4": [65536]}, "timeout_seconds": 900.0, "tpm_limit": 500000, "seed": 42, "max_repair_rounds": 3, "stream": true, "thinking_mode": "default_enabled"}`

| Model | Baseline | N | Ext% | 1stTrunc% | AnyTrunc% | FinalTrunc% | CSR@1 | CSR@4 | Regress% | Del2Pass% | Kind-F1 | Ent-P | Ent-R | Ent-F1 | Rel-F1 | Val-N | Val-Ent-F1 | ReasonTok | OutTok | Latency(ms) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `dashscope/deepseek-v4.1-flash` | `zero_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 12.0% | 12.0% | 0.0% | 0.0% | 0.099 | 0.093 | 0.103 | 0.097 | 0.079 | 9 | 0.807 | 10454 | 577 | 66419 |
| `dashscope/deepseek-v4.1-flash` | `few_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 42.7% | 42.7% | 0.0% | 0.0% | 0.323 | 0.288 | 0.325 | 0.301 | 0.231 | 32 | 0.707 | 10029 | 525 | 67207 |
| `dashscope/deepseek-v4.1-flash` | `cot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 10.7% | 10.7% | 0.0% | 0.0% | 0.093 | 0.084 | 0.101 | 0.090 | 0.074 | 8 | 0.845 | 14236 | 780 | 92951 |
| `dashscope/deepseek-v4.1-flash` | `vanilla_gcr` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 12.0% | 72.0% | 18.7% | 10.7% | 0.515 | 0.444 | 0.545 | 0.478 | 0.354 | 54 | 0.664 | 41236 | 1971 | 250987 |
| `qwen4-max` | `zero_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 33.3% | 33.3% | 0.0% | 0.0% | 0.244 | 0.211 | 0.279 | 0.230 | 0.186 | 25 | 0.688 | 10269 | 2155 | 133945 |
| `qwen4-max` | `few_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 33.3% | 33.3% | 0.0% | 0.0% | 0.245 | 0.200 | 0.273 | 0.223 | 0.174 | 25 | 0.670 | 7255 | 1309 | 89274 |
| `qwen4-max` | `cot` | 75 | 100.0% | 1.3% | 1.3% | 1.3% | 21.3% | 21.3% | 0.0% | 0.0% | 0.161 | 0.138 | 0.183 | 0.154 | 0.130 | 16 | 0.721 | 16604 | 3606 | 205227 |
| `qwen4-max` | `vanilla_gcr` | 75 | 100.0% | 0.0% | 2.7% | 0.0% | 33.3% | 82.7% | 4.0% | 14.7% | 0.536 | 0.450 | 0.676 | 0.507 | 0.411 | 62 | 0.613 | 32177 | 5443 | 403512 |
| `zhipu/glm-5.4` | `zero_shot` | 75 | 94.7% | 6.7% | 6.7% | 6.7% | 13.3% | 13.3% | 0.0% | 0.0% | 0.113 | 0.105 | 0.113 | 0.108 | 0.082 | 10 | 0.813 | 26996 | 880 | 301843 |
| `zhipu/glm-5.4` | `few_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 24.0% | 24.0% | 0.0% | 0.0% | 0.198 | 0.188 | 0.211 | 0.194 | 0.161 | 18 | 0.809 | 21323 | 599 | 264743 |
| `zhipu/glm-5.4` | `cot` | 75 | 96.0% | 6.7% | 6.7% | 6.7% | 18.7% | 18.7% | 0.0% | 0.0% | 0.138 | 0.117 | 0.166 | 0.136 | 0.116 | 14 | 0.728 | 30845 | 1019 | 377193 |
| `zhipu/glm-5.4` | `vanilla_gcr` | 75 | 93.3% | 6.7% | 14.7% | 6.7% | 13.3% | 57.3% | 26.7% | 13.3% | 0.396 | 0.369 | 0.432 | 0.378 | 0.287 | 43 | 0.660 | 88725 | 3022 | 1171705 |
| `moonshot/kimi-k3.1-pro` | `zero_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 28.0% | 28.0% | 0.0% | 0.0% | 0.236 | 0.224 | 0.232 | 0.227 | 0.182 | 21 | 0.810 | 9520 | 608 | 202640 |
| `moonshot/kimi-k3.1-pro` | `few_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 40.0% | 40.0% | 0.0% | 0.0% | 0.327 | 0.311 | 0.318 | 0.311 | 0.244 | 30 | 0.778 | 9580 | 520 | 200293 |
| `moonshot/kimi-k3.1-pro` | `cot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 20.0% | 20.0% | 0.0% | 0.0% | 0.162 | 0.153 | 0.160 | 0.153 | 0.124 | 15 | 0.766 | 10161 | 649 | 218824 |
| `moonshot/kimi-k3.1-pro` | `vanilla_gcr` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 28.0% | 85.3% | 14.7% | 5.3% | 0.654 | 0.613 | 0.646 | 0.619 | 0.484 | 64 | 0.726 | 23971 | 1759 | 550591 |
| `doubao-seed-2.1-pro` | `zero_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 6.7% | 6.7% | 0.0% | 0.0% | 0.061 | 0.055 | 0.061 | 0.058 | 0.045 | 5 | 0.866 | 17200 | 716 | 477014 |
| `doubao-seed-2.1-pro` | `few_shot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 16.0% | 16.0% | 0.0% | 0.0% | 0.141 | 0.127 | 0.137 | 0.132 | 0.107 | 12 | 0.822 | 16860 | 734 | 489451 |
| `doubao-seed-2.1-pro` | `cot` | 75 | 100.0% | 0.0% | 0.0% | 0.0% | 8.0% | 8.0% | 0.0% | 0.0% | 0.073 | 0.066 | 0.072 | 0.069 | 0.053 | 6 | 0.858 | 18148 | 864 | 507457 |
| `doubao-seed-2.1-pro` | `vanilla_gcr` | 75 | 97.3% | 0.0% | 0.0% | 0.0% | 6.7% | 32.0% | 38.7% | 8.0% | 0.250 | 0.222 | 0.261 | 0.235 | 0.187 | 24 | 0.736 | 67162 | 2745 | 1923145 |
| `MiniMax-M3.1-Flash` | `zero_shot` | 75 | 97.3% | 1.3% | 1.3% | 1.3% | 1.3% | 1.3% | 0.0% | 0.0% | 0.012 | 0.013 | 0.011 | 0.012 | 0.008 | 1 | 0.923 | 5110 | 19464 | 221283 |
| `MiniMax-M3.1-Flash` | `few_shot` | 75 | 100.0% | 1.3% | 1.3% | 1.3% | 13.3% | 13.3% | 0.0% | 0.0% | 0.116 | 0.112 | 0.114 | 0.112 | 0.093 | 10 | 0.843 | 24356 | 692 | 246971 |
| `MiniMax-M3.1-Flash` | `cot` | 75 | 97.3% | 5.3% | 5.3% | 5.3% | 4.0% | 4.0% | 0.0% | 0.0% | 0.028 | 0.024 | 0.035 | 0.028 | 0.022 | 3 | 0.697 | 12051 | 20547 | 284099 |
| `MiniMax-M3.1-Flash` | `vanilla_gcr` | 75 | 100.0% | 1.3% | 2.7% | 0.0% | 1.3% | 28.0% | 37.3% | 8.0% | 0.193 | 0.174 | 0.209 | 0.186 | 0.147 | 21 | 0.665 | 66458 | 21581 | 896996 |
| `hy4` | `zero_shot` | 75 | 98.7% | 4.0% | 4.0% | 4.0% | 13.3% | 13.3% | 0.0% | 0.0% | 0.119 | 0.118 | 0.123 | 0.120 | 0.103 | 10 | 0.898 | 38664 | 1334 | 557062 |
| `hy4` | `few_shot` | 75 | 98.7% | 2.7% | 2.7% | 2.7% | 18.7% | 18.7% | 0.0% | 0.0% | 0.149 | 0.140 | 0.159 | 0.144 | 0.121 | 14 | 0.773 | 37232 | 952 | 543539 |
| `hy4` | `cot` | 75 | 92.0% | 5.3% | 5.3% | 5.3% | 5.3% | 5.3% | 0.0% | 0.0% | 0.050 | 0.049 | 0.051 | 0.050 | 0.044 | 4 | 0.938 | 36429 | 1189 | 654539 |
| `hy4` | `vanilla_gcr` | 75 | 96.0% | 4.0% | 22.7% | 4.0% | 13.3% | 65.3% | 25.3% | 8.0% | 0.438 | 0.382 | 0.497 | 0.413 | 0.332 | 49 | 0.632 | 122743 | 4255 | 2441908 |

## Observed Response Models (All Rounds)

| Model | Baseline | Observed Snapshots (All-Round Call Counts) |
| :--- | :--- | :--- |
| `dashscope/deepseek-v4.1-flash` | `zero_shot` | `{"deepseek-v4.1-flash-1017": 75}` |
| `dashscope/deepseek-v4.1-flash` | `few_shot` | `{"deepseek-v4.1-flash-1017": 75}` |
| `dashscope/deepseek-v4.1-flash` | `cot` | `{"deepseek-v4.1-flash-1017": 75}` |
| `dashscope/deepseek-v4.1-flash` | `vanilla_gcr` | `{"deepseek-v4.1-flash-1017": 219}` |
| `qwen4-max` | `zero_shot` | `{"qwen4-max": 75}` |
| `qwen4-max` | `few_shot` | `{"qwen4-max": 75}` |
| `qwen4-max` | `cot` | `{"qwen4-max": 75}` |
| `qwen4-max` | `vanilla_gcr` | `{"qwen4-max": 163}` |
| `zhipu/glm-5.4` | `zero_shot` | `{"glm-5.4": 75}` |
| `zhipu/glm-5.4` | `few_shot` | `{"glm-5.4": 75}` |
| `zhipu/glm-5.4` | `cot` | `{"glm-5.4": 75}` |
| `zhipu/glm-5.4` | `vanilla_gcr` | `{"glm-5.4": 237}` |
| `moonshot/kimi-k3.1-pro` | `zero_shot` | `{"kimi-k3.1-pro": 75}` |
| `moonshot/kimi-k3.1-pro` | `few_shot` | `{"kimi-k3.1-pro": 75}` |
| `moonshot/kimi-k3.1-pro` | `cot` | `{"kimi-k3.1-pro": 75}` |
| `moonshot/kimi-k3.1-pro` | `vanilla_gcr` | `{"kimi-k3.1-pro": 179}` |
| `doubao-seed-2.1-pro` | `zero_shot` | `{"doubao-seed-2-1-pro-260915": 75}` |
| `doubao-seed-2.1-pro` | `few_shot` | `{"doubao-seed-2-1-pro-260915": 75}` |
| `doubao-seed-2.1-pro` | `cot` | `{"doubao-seed-2-1-pro-260915": 75}` |
| `doubao-seed-2.1-pro` | `vanilla_gcr` | `{"doubao-seed-2-1-pro-260915": 263}` |
| `MiniMax-M3.1-Flash` | `zero_shot` | `{"MiniMax-M3.1-Flash": 75}` |
| `MiniMax-M3.1-Flash` | `few_shot` | `{"MiniMax-M3.1-Flash": 75}` |
| `MiniMax-M3.1-Flash` | `cot` | `{"MiniMax-M3.1-Flash": 75}` |
| `MiniMax-M3.1-Flash` | `vanilla_gcr` | `{"MiniMax-M3.1-Flash": 272}` |
| `hy4` | `zero_shot` | `{"hy4": 75}` |
| `hy4` | `few_shot` | `{"hy4": 75}` |
| `hy4` | `cot` | `{"hy4": 75}` |
| `hy4` | `vanilla_gcr` | `{"hy4": 223}` |
