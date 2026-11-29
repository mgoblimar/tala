---
tags: [reference, platform]
source: https://docs.adaptionlabs.ai/
updated: 2026-11-26
---

# Adaption Platform

Back to [[00 Home]]

## Pipeline
1. **Adaptive Data** — upload, adapt, augment, expand (242 languages), or invent a dataset from a description
2. **Visualize** — plain-language questions about the data, linked to rows
3. **AutoScientist** — loops train → evaluate → adjust toward `target_win_rate` or `max_iterations`
4. **Download** best iteration as `.tgz` (LoRA adapter or full weights)
5. **Release** — manual upload to Hugging Face and Kaggle

## Training methods
- `training_method="instruction"` → SFT
- `training_method="alignment"` → SFT then DPO (options `dpo_beta`, `rpo_alpha`, `simpo_gamma`)
- LoRA: `lora_r` 1–64, `lora_alpha` = 1× or 2× `lora_r`

## Small models of interest
| Model | Full fine-tune | LoRA |
|---|---|---|
Checked with `list_models()` on 2026-11-28 (the earlier list from the docs was wrong — **no Gemma 3 4B IT, no Llama 3.2 3B**):

| Model | Methods | Full | LoRA |
|---|---|---|---|
| **google/gemma-3-4b-pt** (our pick) | SFT | ✓ | ✓ |
| Qwen/Qwen3.5-2B | SFT, DPO | ✓ | ✓ |
| Qwen/Qwen3.5-4B (fallback) | SFT, DPO | ✓ | ✓ |
| Qwen/Qwen3-4B-Base | SFT, DPO | ✓ | ✓ |
| Qwen/Qwen3.5-9B | SFT, DPO | | ✓ |
| google/gemma-4-31B-it | SFT, DPO | ✓ | ✓ |

Also listed: Gemma 4 31B VLM, gpt-oss 20B/120B, Llama 3.3 70B, Llama 4 Scout, Mixtral 8x7B, Nemotron 3 Nano/Super, Qwen3.5 122B, Qwen3.6 35B.
Authoritative list: `client.autoscientist.list_models()`.

## SDK
```python
from adaption import Adaption  # needs ADAPTION_API_KEY
```
Datasets: `upload`, `create`, `adapt`, `augment`, `invent`, `get_evaluation`, `get_export_links`
AutoScientist: `create`, `recommend_hyperparams`, `get`, `list`, `cancel`, `download`, `list_models`

## Unknowns
Credit cost per run, training time, win-rate definition, where Forge and Blueprint live. Tracked in [[Risks and Open Questions]].

## Credits and dataset tools (checked 2026-11-29)
- **1 credit = $1** (shown on the billing page); credits never expire. Balance 1,500 on 2026-11-29. AutoScientist training (pilot + full run) has not reduced it.
- Dataset tools, all billed in credits on output rows (~1 credit per 100 rows), each with a free `estimate=true` quote:
  - `augment` — adds rows from matching (`domain_rows`) and other topics (`general_rows`), or `similar_rows` generated in our style. Recommended fill for train_v2: 13,136 rows = 132 credits. **Not for Tala:** generic rows dilute the coding task; generated rows have AI-written, unverified codes.
  - `adapt` — rewrites rows (prompt rephrase, dedup, reasoning traces) and can translate/localize/expand. **Not for Tala:** rephrasing breaks the fixed instruction; rewriting completions risks labels. Even an estimate saves settings on the dataset.
  - `localize` — translates a sample to country/language pairs. PH + Tagalog (`tl` or `fil`) supported; **PH + Cebuano not**. 10% of v2 = 687 rows ≈ 7 credits. Only option worth a trial — and only with our validator re-checking codes and mentions.
  - `invent` — generates a whole dataset from a description. Not for Tala (unverified labels).
  - `get_evaluation` — dataset quality grade; empty for our raw uploads.

