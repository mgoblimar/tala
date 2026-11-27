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
| Gemma 3 4B IT | ✓ | ✓ |
| Llama 3.2 3B Instruct | ✓ | ✓ |
| Qwen 3.5 0.8B | | ✓ |
| Mistral 7B Instruct v0.2 | | ✓ |
Authoritative list: `client.autoscientist.list_models()`.

## SDK
```python
from adaption import Adaption  # needs ADAPTION_API_KEY
```
Datasets: `upload`, `create`, `adapt`, `augment`, `invent`, `get_evaluation`, `get_export_links`
AutoScientist: `create`, `recommend_hyperparams`, `get`, `list`, `cancel`, `download`, `list_models`

## Unknowns
Credit cost per run, training time, win-rate definition, where Forge and Blueprint live. Tracked in [[Risks and Open Questions]].
