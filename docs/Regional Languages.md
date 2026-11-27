---
tags: [data, languages, open-question]
updated: 2026-11-27
---

# Regional Languages (Cebuano, Ilocano, Waray, Hiligaynon)

Back to [[00 Home]] · Related: [[Data Plan]], [[Data Sources PH]], [[Future Work]]

## How models learn languages
- Languages are learned in **pretraining** from web text. Little online text exists for Cebuano, Ilocano, Waray and Hiligaynon, so base models only half-know them. Tagalog has a moderate amount.
- **Fine-tuning teaches the task, not the language.** A few thousand rows teach "note → ICD-10 JSON" and our lexicon words, but can't teach grammar. The fine-tune can only use whatever Bisaya/Ilocano the base model already has.

## Models and benchmarks (checked 2026-11-27)
| Name | What | Philippine languages |
|---|---|---|
| SEA-LION (AI Singapore) | LLM family, 11 SEA languages | Filipino only, **no Cebuano/Ilocano** ([paper](https://arxiv.org/html/2504.05747v4)) |
| FilBench (EMNLP 2025) | Benchmark, 12 subtasks | Filipino, Tagalog, **Cebuano**. Best: GPT-4o 72%; SEA-LION v3 70B 61% ([paper](https://arxiv.org/html/2508.03523v1)) |
| Batayan | Filipino NLP benchmark | Filipino ([paper](https://arxiv.org/html/2502.14911v2)) |
| NLLB-200 (Meta) | Translation model, 200 languages | Cebuano, Ilocano, Waray likely included (**unverified, from memory**); licence non-commercial |

No chat model with confirmed good Ilocano support was found.

## Possible data
| Source | What | Catch |
|---|---|---|
| FLORES-200 | Same sentences in 200 languages (ceb, ilo likely — verify) | General text, not medical |
| TICO-19 (have it) | COVID medical terms | Cebuano only, small |
| Tatoeba / OPUS | Sentence pairs | Very little Ilocano |
| Cebuano Wikipedia | Large | Mostly bot-generated |
| UP SLIS thesauri, KWF | Regional medical terms | Need to request |
| Native speakers | Best source | Need to find people |

## What it means for this project
- **Not a separate fine-tune.** Cebuano/Ilocano rows go into the same training run.
- Current test set has only 2 ceb, 1 ilo, 1 war, 1 hil notes → **too few to report**. The model card leads with Tagalog/Taglish; regional languages are "early, small sample".
- To show real Bisaya results: ~15–20 Cebuano test notes + a Cebuano speaker to check them.

## Open decisions (later)
- [ ] Measure base Gemma's Cebuano with FilBench's Cebuano tasks?
- [ ] Cebuano as a stretch goal or just a bonus? Depends on finding a Bisaya speaker (user is asking around).
