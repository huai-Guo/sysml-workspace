# Qwen (`qwen4-max`) 323-Sample Blind Semantic Prescreen Report (`split1_dev_diag`)

- **Prescreen model**: `qwen4-max` (`temperature=0.0`, generator model & Kimi verdict hidden)
- **Scope**: `323` compiled-valid `vanilla_gcr` outputs (`parsed_ok=323`, `errors=0`)
- **Overall defect outputs**: `30 / 323` (high-severity: `17`, needs_review: `95`)
- **Cross-model subset (excl. Qwen-on-Qwen)**: `27 / 261` (high-severity: `15`)
- **Qwen self-review subset (marked separately)**: `3 / 62` (high-severity: `2`)

## Per-Generator-Model Breakdown

| Generator Model | Self-Review? | Audited | Clean | Any Defect | High Defect | Elem Def | Rel Def | Cons Def | Needs Review |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `MiniMax-M3.1-Flash` | no | 27 | 14 | 8 | 6 | 18 | 12 | 3 | 9 |
| `dashscope/deepseek-v4.1-flash` | no | 54 | 27 | 8 | 3 | 2 | 8 | 3 | 24 |
| `doubao-seed-2.1-pro` | no | 24 | 21 | 1 | 0 | 0 | 1 | 0 | 3 |
| `hy4` | no | 49 | 31 | 3 | 3 | 6 | 8 | 1 | 15 |
| `moonshot/kimi-k3.1-pro` | no | 64 | 51 | 0 | 0 | 0 | 0 | 0 | 13 |
| `qwen4-max` | YES (Qwen->Qwen) | 62 | 43 | 3 | 2 | 1 | 2 | 1 | 18 |
| `zhipu/glm-5.4` | no | 43 | 25 | 7 | 3 | 6 | 6 | 5 | 13 |
