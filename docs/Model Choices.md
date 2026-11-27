---
tags: [plan, models, open-question]
updated: 2026-11-27
---

# Model Choices

Back to [[00 Home]] · Related: [[Regional Languages]], [[Licensing]], [[Modal Serving]], [[Adaption Platform]]

Two different jobs need a model:
1. **Teacher** — rewords our plain template notes into natural Taglish / Tagalog / Bisaya (training data only, runs on Modal).
2. **Student** — the small model we fine-tune on Adaption and release (currently Gemma 3 4B IT).

## Teacher for the rewording step (checked 2026-11-27)
**Pick: `aisingapore/Gemma-SEA-LION-v4-27B-IT`**
- Gemma 3 27B post-trained on SEA languages incl. Tagalog. AI Singapore lists it #1 for Filipino on SEA-HELM; margin over plain Gemma 3 27B is small (Filipino 74.53 vs 74.09).
- **Gemma Terms** — same as our student, so no new licence duties.
- Fits one 80 GB GPU in bf16; official NVFP4 / FP8 builds lose <0.5%.
- Cost: likely a few dollars for ~2,000 short notes — confirm with a 50-row pilot. Ask before spending Modal credits.

| Alternative | Upside | Downside |
|---|---|---|
| Gemma 4 31B | Newest, **Apache 2.0**, 140+ languages | No Filipino score found yet |
| SEA-LION-Qwen v4.5 27B | Beats plain Qwen on Filipino tasks (PACUTE, 2026) | Licence not checked |
| Qwen2.5 72B | Best open model on FilBench 2025 (63.08%) | Bigger GPUs, older |
| Llama (any) | Strong | **Avoid**: models trained on Llama outputs must put "Llama" in their name |

Claude is not used to write training rows (Anthropic terms restrict using outputs to train other models).

## Student: should we switch to Gemma 4?
- **Gemma 4** (Apache 2.0): E2B, E4B, 12B, 26B A4B (MoE), 31B; 140+ languages pre-trained, 35+ out of the box.
- Apache 2.0 = no use-restriction policy to pass on → simpler release than Gemma 3 (see [[Licensing]]).
- **E4B** is the same class as our current Gemma 3 4B, but newer.
- [ ] **Check whether Adaption supports Gemma 4** (ask at AMA Dec 3 if not in docs)
- [ ] If yes: re-run the scope-B baseline on Gemma 4 E4B (~10 min on Modal) and decide
- Current baseline (Gemma 3 4B): category F1 0.33, PH notes 0.27 → [[Baseline Probe]]

## Sources
- FilBench: [blog](https://ljvmiranda921.github.io/projects/2025/08/21/filbench/), [paper](https://arxiv.org/pdf/2508.03523)
- PACUTE (2026): https://arxiv.org/pdf/2606.15144
- Polyglot Teachers — choosing models for multilingual synthetic data: https://arxiv.org/html/2604.11290v2
- Gemma 4: [blog](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/), [model card](https://ai.google.dev/gemma/docs/core/model_card_4)
- SEA-LION v4: [collection](https://huggingface.co/collections/aisingapore/sea-lion-v4), [Gemmaverse page](https://deepmind.google/models/gemma/gemmaverse/sea-lion-v4/), [NVFP4 build](https://huggingface.co/aisingapore/Gemma-SEA-LION-v4-27B-IT-NVFP4)
