---
license: gemma
base_model: google/gemma-3-4b-pt
language:
  - en
  - tl
  - ceb
  - ilo
  - hil
  - war
pipeline_tag: text-generation
tags:
  - medical
  - icd-10
  - clinical-coding
  - philippines
  - taglish
  - decision-support
---

<!-- DRAFT 2026-11-28. Before release: fill every "TBD", re-check the numbers against
coder/results, and remove this comment. -->

# Tala-ICD10-gemma-3-4b-pt

**Tala** (Tagalog for "note" or "record") reads a short Philippine clinical note, written in English, Tagalog, Taglish, Cebuano or another Philippine language, and suggests WHO ICD-10 codes for its findings as JSON.

> **Modified model notice.** Tala is a fine-tuned (modified) version of Google's Gemma 3 4B PT. It is not made, endorsed or reviewed by Google. Gemma is provided under and subject to the Gemma Terms of Use found at gemma.ai/resources/terms.

> **Decision support only.** Tala suggests codes for a trained coder, nurse or physician to check. It does not diagnose, it is not a medical device, and it has not been validated on real patient records. Do not use its output for automated clinical, billing or insurance decisions.

## What it does

Input: a clinical note, for example

```
45 y/o M. CC: may lagnat x 3 days, masakit ang ulo. Walang ubo.
Imp: Dengue fever w/o warning signs. HPN, maintained on amlodipine.
```

Output (JSON only):

```json
{"findings": [
  {"mention": "Dengue fever w/o warning signs", "icd10": "A97.0"},
  {"mention": "HPN", "icd10": "I10"}
]}
```

It follows the rules it was trained on:
1. Code each diagnosis or impression, and relevant status (smoker, pregnancy).
2. Code a symptom only if no diagnosis in the note explains it (fever and headache above are explained by dengue).
3. Never code negated or ruled-out findings ("walang ubo", "no fever", "r/o").
4. For a folk illness (pasma, binat, usog, lamig), output `UNMAPPABLE` and code its real symptoms.

Codes are WHO ICD-10, including the Philippine 2016 updates used by PhilHealth (e.g. dengue `A97.x`). The model outputs **codes only, without WHO titles**.

## How to use

Send the coding instruction and the note as **one user turn** (`<instruction>\n\n<note>`), using the chat template shipped with the model (`<bos>[INST] … [/INST]`, the format Adaption trained with). The exact instruction text is `SYSTEM_PROMPT` in `coder/prompt.py` of the project repository (TBD: link), version `v1`. Use greedy decoding (temperature 0).

```python
# TBD: final snippet once the weight format (LoRA adapter or merged weights) is known.
```

The weights are a text-only `Gemma3ForCausalLM` (the LoRA from Adaption merged into Gemma 3 4B PT; vision tower removed). Its `config.json` uses the newer per-layer rope format: TBD minimum `transformers` version (written by 5.13; vLLM 0.10.1.1 loads it).

Always validate the output: parse the JSON, and check every code against an ICD-10 list (the repository's validator does both).

## Training

- **Base model:** `google/gemma-3-4b-pt`, fine-tuned with supervised fine-tuning on [Adaption](https://adaptionlabs.ai) AutoScientist (TBD: iterations, LoRA or full, hyperparameters from the run).
- **Data:** synthetic notes — pilot: 1,200 rows (v1, 78 codes); full run: training set v2, 6,864 rows covering 146 conditions / 144 codes. v2 widened coverage after the pilot's error analysis on the test set showed most misses were conditions never trained; the new conditions were chosen by a chapter-coverage rule for Philippine primary care, not from the test answers, and both v1 and v2 results are reported. No real patient data was used (Philippine Data Privacy Act, RA 10173).
  1. A lexicon of 440 clinical and lay terms for 146 conditions common in Philippine primary care (PhilHealth case rates, notifiable diseases, common outpatient conditions).
  2. A template generator builds each note from known conditions, so the correct codes are known before any text is written.
  3. About 70% of notes were reworded into natural Taglish, Tagalog or Cebuano by Gemma-SEA-LION-v4-27B-IT (AI Singapore). The rewording only changes wording: a validator rejects any rewrite that drops or adds a condition, loses a negation or invents numbers, and rejected rows keep the template text.
  4. Duplicates were removed, and any note too close to the test set was dropped.
- **Languages in training:** Taglish, Tagalog, English, Cebuano. Ilocano, Hiligaynon and Waray appear only in the test set.

## Evaluation

Test set: 83 notes, 125 coded findings, never used in training.
- **Slice A:** 33 English excerpts from ACI-Bench (CC BY 4.0).
- **Slice B:** 50 Philippine notes in Tagalog, Taglish, English, Cebuano, Ilocano, Waray and Hiligaynon. These were **AI-written** because no open Philippine clinical notes exist. TBD: human review status.

Metric: per-finding F1 at the ICD-10 category level (first 3 characters), plus exact-code F1 and the share of codes that don't exist. Same prompt, temperature 0, same scorer for every model.

| Model | Category F1 (all) | Slice A (EN) | Slice B (PH) | Exact-code F1 | Invalid codes |
|---|---|---|---|---|---|
| Gemma 3 4B PT (base, untrained) | 0.00 | 0.00 | 0.00 | 0.00 | 100% |
| Gemma 3 4B IT (Google's instruction-tuned, reference) | 0.33 | 0.42 | 0.27 | 0.23 | 21% |
| **Tala** (pilot: 1,200 rows, 1 epoch) | **0.58** | **0.60** | **0.56** | **0.30** | **14%** |
| **Tala** (full run: 6,864 rows, 5 epochs) | **0.66** | **0.64** | **0.67** | **0.52** | **8%** |

The untrained PT model only repeats the instruction, so the IT model is the meaningful bar.

## Limitations

- **The test answers are AI-drafted** until a clinician reviews them (TBD). Scores may change after review.
- **Regional languages are weak.** Cebuano training notes partly mix in Tagalog; Ilocano, Hiligaynon and Waray were not trained and each has only 1–2 test notes.
- **Synthetic training data** follows template structures. Real notes are messier: abbreviations, typos, mixed scripts, missing context.
- **80 conditions** were covered on purpose. Rarer conditions may get wrong or invented codes; always check codes against an ICD-10 list.
- It reads text only. Handwritten forms need OCR first.
- Folk illnesses map to `UNMAPPABLE` by design; their meaning varies by region.

## Licence

- **Model weights:** subject to the [Gemma Terms of Use](https://gemma.ai/resources/terms) (copy included as `GEMMA_TERMS.md`) and the [Gemma Prohibited Use Policy](https://gemma.ai/resources/prohibited-use). By using Tala you agree to these terms. **The use restrictions in the Prohibited Use Policy apply to Tala and are an enforceable part of its licence**, including the bans on unlicensed medical practice, misleading health claims and automated decisions affecting healthcare. Pass these terms on to anyone you share Tala with. See `NOTICE`.
- **Training and test data** (released separately): CC BY 4.0.
- **ICD-10:** codes are from the WHO International Classification of Diseases, 10th revision (© WHO). Code titles are not redistributed.
- **Rewording model:** Gemma-SEA-LION-v4-27B-IT by AI Singapore, itself built on Gemma.

## Acknowledgements

Built for the Adaptive Intelligence Challenge (Adaption × HackCulture). Thanks to AI Singapore (SEA-LION), the ACI-Bench authors, TICO-19, PhilHealth and DOH for public documents, and WHO for ICD-10. TBD: reviewers.

## Citation

TBD.
