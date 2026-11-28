---
tags: [ideas, chosen]
status: chosen
scope: B
updated: 2026-11-28
---

# Taglish to ICD-10 Coder

**Release name: Tala** — `Tala-ICD10-gemma-3-4b-it` (*tala* = note/record in Tagalog). See [[Decision Log]].

Part of [[Candidate Ideas]] · Inspired by [[Talk Notes - NTHC UP Manila]] · Prior art in [[Related Work]]

> [!success] Chosen project — scope B (2026-11-27)
> One fine-tuned model reads a Philippine clinical note and returns every finding as coded JSON. See [[Decision Log]].

## System (scope B + OCR demo)
| # | Component | Trained? |
|---|---|---|
| 1 | OCR (off-the-shelf) — form photo → text | No |
| 2 | **Fine-tuned Gemma** — note → coded JSON (extract + code in one pass) | **Yes, on Adaption** |
| 3 | Validator (Python) — JSON schema, code exists in ICD-10/LOINC lists, display names, FHIR `Condition` / `Observation` | No |
| 4 | Demo page — upload or paste, review, approve/edit | No |

Example row:
```
prompt:     62F, HPN on amlodipine, DM2 uncontrolled, nanigarilyo dati 20 yrs, ubo 2 wks
completion: {"conditions":[{"text":"HPN","icd10":"I10"},{"text":"DM2 uncontrolled","icd10":"E11"},
             {"text":"ubo 2 wks","icd10":"R05"}],
             "observations":[{"text":"nanigarilyo dati 20 yrs","loinc":"72166-2","value":"Ex-smoker"}]}
```

Scoring: per-finding precision / recall / F1, code accuracy on matched findings, invalid-code rate, by language.

## Problem
The same condition is written differently at every facility: "HPN", "high blood", "altapresyon". Records can't be counted or exchanged until they share codes. Global models don't know local words.

## Model
- **Input:** a short clinical phrase in English, Tagalog, Taglish, Cebuano or Ilocano, often abbreviated.
- **Output:** JSON `{"icd10": "I10"}`, or `UNMAPPABLE` for folk illnesses (pasma, binat).
- **Stretch:** wrap the code in a FHIR `Condition` / `Observation` resource, validated against the schema.

## Why ICD-10, not SNOMED CT
SNOMED CT is licensed; releasing open weights trained to emit it is uncertain. ICD-10 is what PhilHealth uses anyway. See [[Licensing]] and [[Decision Log]].

## Data plan
1. Lexicon: ~50–100 concepts × local synonyms, abbreviations, misspellings, language variants.
2. Generate realistic phrases and short notes from the lexicon (labels known by construction).
3. Clinician checks the lexicon; native speakers check Cebuano/Ilocano.
Details in [[Data Plan]].

## Metrics
- Category exact-match accuracy, overall and by language
- `UNMAPPABLE` precision (does it refuse instead of inventing?)
- Stretch: FHIR schema validity rate

## Risks
- Base model may already know common terms (smoke test: 3/3 correct). Gains may come mainly from Cebuano/Ilocano and rarer abbreviations.
- Needs a clinician to verify codes.

## Results
| Date | Model | Cases | Score | Note |
|---|---|---|---|---|
| 2026-11-27 | gemma3:4b (Ollama, 4-bit) | 3 | 3/3 | Smoke test only |
| 2026-11-27 | gemma-3-4b-it (Modal, bf16) | 32 | 20/32 (63%) | See failure analysis |

### Failure analysis (2026-11-27, Gemma 3 4B)
- **Common conditions fine:** hypertension and diabetes right in every language, including Cebuano and Ilocano.
- **PH clinical abbreviations fail:** PTB → A66 (yaws), CAP-MR → R39, AGE → R63, LBM → R17 (jaundice).
- **Status codes fail:** smoker → J40/J45 instead of F17/Z72; "buntis, pitong buwan" → O00 (ectopic pregnancy).
- **Invents codes for folk illness:** pasma → M77, binat → O30 (twin pregnancy). Never answered `UNMAPPABLE`.
- Fewest failures by language were Cebuano/Ilocano (only 3 cases); most were English abbreviations.
