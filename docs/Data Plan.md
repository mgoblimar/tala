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

## Test set (frozen before any training data is made)
| Slice | Source | Status |
|---|---|---|
| A | 33 ACI-Bench excerpts (English, CC BY 4.0), 59 findings → `data/test/slice_a_draft.jsonl` | Codes AI-drafted (`slice_a_code_map.json`), **need human review** |
| B | 50 PH notes, **AI-written** before training data, 66 findings → `data/test/slice_b_notes.csv`, see [[Slice B Writing Guide]] | Written 2026-11-27; **needs code review + native-speaker check** for 5 regional notes |
| (C) | Human-written notes (writer brief), if any arrive | Optional, reported separately |

> [!warning] Leakage rule
> The training generator and paraphrase prompts must never read `data/test/`. Check every training row for near-duplicates of Slice A/B notes before upload.

Official baseline = A + B, scored at 3-character category level (main) and exact code (secondary). Coding rules: diagnoses and relevant status; symptoms only when no diagnosis explains them; no negated findings; folk illness → `UNMAPPABLE`.

> [!note] PhilHealth adds its own digits
> CAP risk is a 5th character (CAP-MR → `J18.92`), asthma has `J45.00`. Category-level scoring keeps WHO and PH forms comparable.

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

Each lexicon entry records its source and line, so the datasheet can show where every term came from.

> [!note] Lexicon status (2026-11-27)
> `data/lexicon/terms.csv` (259 terms, drafted by Claude) → `tools/ground_lexicon.py` → `terms_grounded.csv`. 90 terms were found in a downloaded source (PhilHealth/DOH texts, TICO-19); the other 169 are marked **needs check**. Most Tagalog/Cebuano lay terms aren't in any downloaded document, so they need a native speaker. A term found in a source shows the word is used, not that it maps to our concept.

Pipeline: lexicon → template generator (labels known by construction) → LLM paraphrase into Taglish/Tagalog/regional language → validator (codes kept, JSON valid) → de-duplicate and leakage check against the test set → human spot check → Adaption.

## Training set v2 (2026-11-28) — for the full run
Why: the pilot (v1) only knew 78 codes; a third of test findings were conditions never trained, where Tala's recall was 25–35% (vs 65–89% on trained conditions). See [[Decision Log]] for the disclosure.

`gen/pipeline.py --name train_v2 --seed 3031 --n 4000 --focus-batch v2 --merge-with data/train/train_v1` → `data/train/train_v2.csv`

| Step | Result |
|---|---|
| New concepts (lexicon batch `v2`) | 66 common primary-care conditions: injuries, musculoskeletal, skin, eye/ear, thyroid, nervous system, digestive/urinary, visit codes (Z00.0, Z23, Z30.0), symptoms (weakness, numbness, tremor, joint pain, rash, itch, palpitations, leg swelling, weight loss); rule = cover each ICD-10 chapter seen in PH primary care, 28 also on PhilHealth case-rate lists; 181 new terms (40 English names found in sources, lay terms "needs check") |
| New codes outside our list | J30.4, T14.1 (WHO-only) → `supplement.txt`, checked in WHO 2019 browser |
| Generator fixes | no adult chronic comorbidity under age 15; sex/age for BPH, dysmenorrhea, vaginitis, osteoporosis…; pasma adds numbness/tremor (Tan 2008) |
| New notes | 2,503 of 4,000 generated mention a v2 concept; 2,018 non-English sent to SEA-LION |
| Rewrites clean | 1,825 / 2,018 (90%); rejected: 127 invented numbers · 48 chatbot talk · 24 new condition/lost negation · 8 missing term · 5 other |
| v1 rows reused | 4,390 (70 child notes with adult diseases dropped: age line < 15, or no age but usog / malnutrition / febrile seizure / immunization) |
| Other filters | 5 new child notes with adult diseases; 9 notes negating a symptom their diagnosis explains (`gen/dataset.py` `EXTRA_EXPLAINS`) |
| Duplicates / test near-copies removed | 15 / 0 |
| **Final rows** | **6,864** — 4,919 rewrites + 1,945 templates; **144 distinct codes** (v1: 78) |
| Languages | Taglish 2,809 · Tagalog 2,031 · English 1,335 · Cebuano 689 |

Code conventions chosen (review 2026-11-28): numbness R20.2 (paraesthesia), prediabetes R73.0, immunization visit Z23 (ICD-10-CM sense; WHO splits Z23–Z27), dog bite T14.1 (wound, not W54/Z20.3), insomnia G47.0, psoriasis L40.9.
Filters, not generator changes: the child and contradiction fixes are filters so the seed-3031 templates — and their cached rewrites — stay identical; `--offline` rebuilds v2 for free. Fix the generator itself (force an age line for child/usog notes; add `EXTRA_EXPLAINS` to `SYMPTOMS_OF`) before generating any new seed.
Still true: some taglish rewrites come out fully English; Cebuano/Tagalog lay terms need a native-speaker check.

## Training set v1 (2026-11-28)
`gen/pipeline.py` → `data/train/train_v1.csv` (Adaption raw SFT: `instruction` = coding prompt + note, `response` = JSON) and `train_v1.meta.jsonl` (language, kind, source, template).

| Step | Result |
|---|---|
| Templates generated (seed 2026) | 4,500 (3,614 non-English sent to the teacher) |
| Teacher | Gemma-SEA-LION v4 27B on Modal A100-80GB, vLLM 0.33.0 |
| Rewrites clean after re-validation (stricter validator) | 3,166 / 3,614 (88%) |
| Rejected | 318 invented numbers · 97 chatbot talk ("pasensya") · 31 new condition / lost negation · 27 missing coded term · 13 other |
| Duplicates removed / test near-copies removed | 40 / 0 |
| **Final rows** | **4,460** — 3,159 rewrites + 1,301 templates |
| Languages | Taglish 1,824 · Tagalog 1,315 · English 871 · Cebuano 450 |
| Kinds | diagnosis 3,160 · symptoms 674 · folk 626 |

Known gaps: Cebuano rewrites mix in Tagalog (native check pending); some "Advised…/Plan" lines remain (harmless to codes); child notes can carry an adult chronic comorbidity; lexicon terms marked "needs check" are used. Rebuild without new teacher calls: `python gen/pipeline.py --offline --model aisingapore/Gemma-SEA-LION-v4-27B-IT`.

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
