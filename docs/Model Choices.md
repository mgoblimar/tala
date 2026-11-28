---
tags: [plan, models, open-question]
updated: 2026-11-27
---

# Model Choices

Back to [[00 Home]] · Related: [[Regional Languages]], [[Licensing]], [[Modal Serving]], [[Adaption Platform]]

Two different jobs need a model:
1. **Teacher** — rewords our plain template notes into natural Taglish / Tagalog / Bisaya (training data only, runs on Modal).
2. **Student** — the small model we fine-tune on Adaption and release (**Gemma 3 4B PT** — Adaption has no 4B IT; see [[Decision Log]] 2026-11-28).

## Teacher for the rewording step (checked 2026-11-27)
**Pick: `aisingapore/Gemma-SEA-LION-v4-27B-IT`**
- Gemma 3 27B post-trained on SEA languages incl. Tagalog. AI Singapore lists it #1 for Filipino on SEA-HELM; margin over plain Gemma 3 27B is small (Filipino 74.53 vs 74.09 — from a news summary; the card's results are an image, not verified).
- Cost: likely a few dollars for ~2,000 short notes — confirm with a 50-row pilot. Ask before spending Modal credits.

**Model card check (2026-11-27, card last updated 2025-08-25):**
| Item | Finding |
|---|---|
| Licence | Card says **MIT**. But it is built on Gemma 3 (`gemma-3-27b-pt` → `-it` → SEA-LION), so **treat it as Gemma Terms too** (derivatives carry them). Same terms as our student → no new duties. |
| Access | Not gated; no login needed to download |
| Languages | Burmese, English, Indonesian, Khmer, Lao, Malay, Mandarin, **Tagalog**, Tamil, Thai, Vietnamese. **No Cebuano or Ilocano** |
| Serving | vLLM (`vllm serve aisingapore/Gemma-SEA-LION-v4-27B-IT`), SGLang or transformers; no version pinned; BF16 |
| Context | 128k |
| Safety | "Not aligned for safety"; can hallucinate → validator must reject rows that drop or change terms |
| Training use | No clause against using outputs to train another model |

**Memory and speed (from the NVFP4 card; vLLM, one request at a time — batching is much faster):**
| Build | Memory | H100 | A100 | L40S (48 GB) |
|---|---|---|---|---|
| BF16 (full) | 51.4 GB | 28.6 tok/s | 25.6 tok/s | — |
| FP8-Dynamic | 27.6 GB | 46.9 tok/s | 41.8 tok/s | 21.3 tok/s |
| NVFP4 | 17.3 GB | 62.4 tok/s | 56.3 tok/s | 35.8 tok/s |

Plan for Modal: **FP8-Dynamic on one L40S** (cheapest GPU that fits) or BF16 on A100-80GB. NVFP4 claims <0.5% loss vs BF16; check vLLM supports it on the chosen GPU (native FP4 is a Blackwell feature). FP8 repo not linked from the card — find it under "Quantizations".

Bisaya rewording: SEA-LION isn't trained on Cebuano, so Cebuano rows are riskier → native-speaker spot check (see [[Regional Languages]]).

| Alternative | Upside | Downside |
|---|---|---|
| Gemma 4 31B | Newest, **Apache 2.0**, 140+ languages | No Filipino score found yet |
| `aisingapore/Qwen-SEA-LION-v4.5-27B-IT` (May 2026) | Newer; beats plain Qwen on Filipino (PACUTE); card says MIT, fine-tuned incl. **Filipino**; 262k context; ~51 GiB VRAM | Built on Qwen3.6-27B — **Qwen's licence not checked**; thinking model (set `enable_thinking=False`); adds a second licence family to the release |
| Qwen2.5 72B | Best open model on FilBench 2025 (63.08%) | Bigger GPUs, older |
| Llama (any) | Strong | **Avoid**: models trained on Llama outputs must put "Llama" in their name |

Claude is not used to write training rows (Anthropic terms restrict using outputs to train other models).

## Rewording pilot (2026-11-27)
Same 50 non-English template notes (seed 101), same prompt v1, temperature 0.7, each teacher on one Modal A100-80GB with vLLM 0.33.0 (`gen/reword_pilot.py`). "Changed" = how different the rewrite is from the template.

| Teacher | Passed validator | Changed | Added plan/advice lines | Tagalog words per note |
|---|---|---|---|---|
| **Gemma-SEA-LION v4 27B** | 41/50 | **48%** | 16 | **3.2** |
| Gemma 4 31B | 50/50 | 11% | 0 | 1.1 |
| Qwen-SEA-LION v4.5 27B | 50/50 | 4% | 1 | 1.7 |

- **SEA-LION v4 is the only one that actually rewrites**, and it keeps the most Tagalog. All 9 rejections were invented extra symptoms (e.g. adding "walang lagnat"), which the validator caught. It also adds "Plan/Advised…" lines.
- **Gemma 4 and Qwen-SEA-LION mostly copy the template.** Gemma 4 also swaps Tagalog for English ("sakit ng tiyan" → "abdominal pain").
- Partly the prompt's fault: one-line templates are almost all "keep these words", so there is little left to vary.

**Decision (pending):** use SEA-LION v4 with a tighter prompt (no plans, no new findings) and richer templates (age/sex, vitals, onset) so there's more to reword. Invented symptoms outside the lexicon can't be caught, so symptom-only and folk notes need stricter handling.

### Pilot 2 — SEA-LION v4 with fixes (2026-11-28)
Fixes: templates open with age/sex (70%); prompt bans plans, advice, wounds, markdown and apologies; validator allows *negated* new symptoms ("walang lagnat"), strips `**`, rejects chatbot talk.

| | Passed | Changed | Plan/advice lines | Tagalog words/note |
|---|---|---|---|---|
| Pilot 1 | 41/50 | 48% | 16 | 3.2 |
| **Pilot 2** | **48/50** | 37% | 5 | 2.0 |

Still sloppy in ways that don't change codes: invented ages ("Pt is 2y/o"), changed durations ("x3 days" for 1 day), odd sections ("Imp: Alcohol drinker", "Imp: No sakit ng tiyan noted"). Added a rule after the run: **any number not in the template → reject**. On pilot 2 that leaves **32/50 fully clean** (64% yield) — fine, generate extra and keep only clean rows. Cebuano still mixes in Tagalog → native-speaker check.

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
