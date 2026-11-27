---
tags: [data]
updated: 2026-11-27
---

# Data Plan

Back to [[00 Home]] · Sources in [[Data Sources PH]]

## Size targets (from Adaption docs)
| Method | Minimum effective rows | Target |
|---|---|---|
| SFT (prompt → completion) | 1,000 (incl. augmentation) | ~10,000–20,000 |
| DPO (chosen / rejected) | 12,000 (10,000 for some large models) | Skip unless data is naturally paired |

Plan: **1,500–3,000 seed rows**, augmented on Adaption, plus a **300–500-row test set** never trained on.

## Splits
1. Freeze the test set **first** — notes written by human health workers via the [Clinical Note Writer Brief](https://claude.ai/artifact/VFSLKdL8UTQbSHxopZP6UA), codes added by a clinician. AI-written scouting cases from the [[Baseline Probe]] are not part of it.
2. Generate training rows only after the split.
3. Never augment test items; check for near-duplicates across splits.

## Grounded synthetic training data
Training rows are synthetic, but every ingredient comes from a real source in [[Data Sources PH]]. The AI only rewrites wording; labels come from the lexicon.

| Ingredient | Grounded in |
|---|---|
| Note structure (where free text goes) | Konsulta FPE (chief complaint, review-of-systems "explain" lines); CF4 (HPI, Course in the Ward) |
| Code set | WHO ICD-10 + PH 2016 modifications (PhilHealth Circular 2017-0019 and its Annex A case-rate list) |
| Diseases to cover | PIDSR notifiable list, PhilHealth case rates, common primary-care conditions |
| Clinical vocabulary and abbreviations | CF4 tick-list, NTP manual, CPGs; clinician check for HPN, AGE, LBM, CAP-MR |
| Tagalog lay terms | TICO-19 (CC0) and Tatoeba (CC BY) for released text; MedlinePlus Tagalog handouts as cited evidence; human writers |
| Regional-language terms | UP SLIS MeSH thesauri (Cebuano, Waray, Iluko, Hiligaynon, Kapampangan), KWF materials, native speakers |
| Folk illnesses | Tan 2008, Abad 2014 (cited, not copied) → `UNMAPPABLE` + symptom codes |
| Drug names | Philippine National Formulary |

Each lexicon entry records its source and page, so the datasheet can show where every term came from.

Pipeline: lexicon → template generator (labels known by construction) → LLM paraphrase into Taglish/Tagalog/regional language → validator (codes kept, JSON valid) → de-duplicate and leakage check against the test set → human spot check → Adaption.

## Cleaning checklist
- [ ] Remove exact and near-duplicate rows
- [ ] No personal data, no real patients (Data Privacy Act of 2012, RA 10173)
- [ ] Clinician hand-reviews a sample
- [ ] One consistent prompt style and answer format
- [ ] Strip OCR junk from PDF sources
- [ ] Balance topics, languages and difficulty
- [ ] Safety rows: refuse / escalate / out of scope
- [ ] Rows within context length
- [ ] Record each source and its license for the model card

## Formats Adaption accepts
`.csv`, `.json`, `.jsonl`, `.parquet`, or a Hugging Face / Kaggle URL. PDFs need a paid extraction step — extract locally instead to save credits.
