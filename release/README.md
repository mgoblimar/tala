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

Send the coding instruction and the note as **one user turn** (`<instruction>\n\n<note>`), using the chat template shipped with the model (`<bos>[INST] … [/INST]`, the format Adaption trained with). The exact instruction text ships with the model as `tala_prompt.txt` (prompt version `v1`; skip its first line, which is a comment). Use greedy decoding (temperature 0).

```python
import torch
from huggingface_hub import hf_hub_download
from transformers import AutoModelForCausalLM, AutoTokenizer

repo = "<hf-user>/Tala-ICD10-gemma-3-4b-pt"
instruction = open(hf_hub_download(repo, "tala_prompt.txt"), encoding="utf-8").read().split("\n", 1)[1].strip()
tokenizer = AutoTokenizer.from_pretrained(repo)
model = AutoModelForCausalLM.from_pretrained(repo, dtype=torch.bfloat16, device_map="auto")

note = "45 y/o M. CC: may lagnat x 3 days, masakit ang ulo. Walang ubo.\nImp: Dengue fever w/o warning signs. HPN, maintained on amlodipine."
messages = [{"role": "user", "content": f"{instruction}\n\n{note}"}]
inputs = tokenizer.apply_chat_template(messages, return_tensors="pt", return_dict=True).to(model.device)
output = model.generate(**inputs, max_new_tokens=256, do_sample=False)
print(tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```

The weights are a text-only `Gemma3ForCausalLM` (the LoRA from Adaption merged into Gemma 3 4B PT; vision tower removed). Its `config.json` uses the newer per-layer rope format: tested with `transformers` 5.13.0 (older 4.x versions may not read it) and served with vLLM 0.10.1.1. About 8 GB in bfloat16; runs on one 16 GB GPU.

Always validate the output: parse the JSON, and check every code against an ICD-10 list.

## Training

- **Base model:** `google/gemma-3-4b-pt`, fine-tuned with supervised fine-tuning on [Adaption](https://adaptionlabs.ai) AutoScientist. Settings chosen by AutoScientist: LoRA r=32, alpha=64, dropout 0.05 on all attention and MLP projections; 5 epochs; learning rate 5e-5 (cosine); weight decay 0.01; loss on completions only. The run stopped after 2 of 3 iterations once its internal judge's win rate reached 0.87 (target 0.70). The LoRA was then merged into Google's public Gemma 3 4B PT language weights; the vision tower is not included.
- **Data:** synthetic notes — pilot: 1,200 rows (v1, 78 codes); full run: training set v2, 6,864 rows covering 146 conditions / 144 codes. v2 widened coverage after the pilot's error analysis on the test set showed most misses were conditions never trained; the new conditions were chosen by a chapter-coverage rule for Philippine primary care, not from the test answers, and both v1 and v2 results are reported. No real patient data was used (Philippine Data Privacy Act, RA 10173).
  1. A lexicon of 440 clinical and lay terms for 146 conditions common in Philippine primary care (PhilHealth case rates, notifiable diseases, common outpatient conditions).
  2. A template generator builds each note from known conditions, so the correct codes are known before any text is written.
  3. About 70% of notes were reworded into natural Taglish, Tagalog or Cebuano by Gemma-SEA-LION-v4-27B-IT (AI Singapore). The rewording only changes wording: a validator rejects any rewrite that drops or adds a condition, loses a negation or invents numbers, and rejected rows keep the template text.
  4. Duplicates were removed, and any note too close to the test set was dropped.
- **Languages in training:** Taglish, Tagalog, English, Cebuano. Ilocano, Hiligaynon and Waray appear only in the test set.

## Evaluation

Test set: 83 notes, 125 coded findings, never used in training.
- **Slice A:** 33 English excerpts from ACI-Bench (CC BY 4.0).
- **Slice B:** 50 Philippine notes in Tagalog, Taglish, English, Cebuano, Ilocano, Waray and Hiligaynon. These were **AI-written** because no open Philippine clinical notes exist. **Not reviewed by a clinician** (see Limitations).

Metric: per-finding F1 at the ICD-10 category level (first 3 characters), plus exact-code F1 and the share of codes that don't exist. Same prompt, temperature 0, same scorer for every model.

| Model | Category F1 (all) | Slice A (EN) | Slice B (PH) | Exact-code F1 | Invalid codes |
|---|---|---|---|---|---|
| Gemma 3 4B PT (base, untrained) | 0.00 | 0.00 | 0.00 | 0.00 | 100% |
| Gemma 3 4B IT (Google's instruction-tuned, reference) | 0.33 | 0.42 | 0.27 | 0.23 | 21% |
| **Tala** (pilot: 1,200 rows, 1 epoch) | **0.58** | **0.60** | **0.56** | **0.30** | **14%** |
| **Tala** (full run: 6,864 rows, 5 epochs) | **0.66** | **0.64** | **0.67** | **0.52** | **8%** |

The untrained PT model only repeats the instruction, so the IT model is the meaningful bar.

## Limitations

Tala is a research prototype for **decision support only**. It must not assign codes without a person checking them, and it must not be used for diagnosis, billing or claims.

### Data limitations

The biggest limits come from the data, not the model. No open Philippine clinical notes exist, and no clinical data could be obtained before the deadline.

1. **No real clinical notes, in training or testing.** Every training note is synthetic: written from templates, then reworded by an AI model. Real notes are messier, with clinic-specific abbreviations, typos, missing context, copy-pasted history and forms. **The scores below say how Tala does on notes like ours, not how it would do in a clinic.**
2. **No human review of the answer key.** The 50 Philippine test notes and their ICD-10 codes were drafted with AI help and checked against the code list by script, not by a clinician or a certified coder. Review was requested from a telehealth center and a faculty member; none had been received at the time of release. Some "correct" answers may be wrong, so the scores may move after review.
3. **No native-speaker check of the terms.** The 440-term lexicon (Tagalog, Cebuano and lay terms) was built from public sources and model knowledge. Regional terms, especially Cebuano, may be wrong, rare or used differently by region.
4. **Small test set.** 83 notes and 125 coded findings. One note changes category F1 by about 1 point, so small differences between models are not meaningful. Ilocano, Hiligaynon and Waray have only 1–2 test notes each and were never trained, so results for them are anecdotal.
5. **Training and test share a style.** The Philippine test notes and the training notes were both produced with AI help, so they may resemble each other more than real notes would. Near-duplicates of test notes were removed from training, but shared style can still inflate the Slice B score.
6. **v2 coverage was widened after looking at test errors.** After the pilot, the training set grew from 78 to 144 codes. New conditions were chosen by a coverage rule for Philippine primary care, not copied from test answers, but the test set did influence the decision. Both pilot (v1) and full-run (v2) results are reported for that reason.
7. **Narrow condition list.** 146 conditions / 144 codes, chosen for Philippine primary care. Conditions outside it are often coded as a similar-looking wrong code: in hand tests, Kawasaki disease came out as B34.0 (viral infection), a real code for the wrong disease. Always check codes against an ICD-10 list.
8. **Impressions written in English dominate.** The generator always writes the doctor's impression line in English. When the impression is in English, Tala mostly codes that line; notes where the impression itself is in Tagalog or Cebuano are not covered by training and are barely tested.
9. **Code list is not the official Philippine edition.** WHO no longer offers ICD-10 downloads, so the code list is the public-domain US list cut to WHO depth, plus PhilHealth case-rate codes and a few WHO-checked additions. A few codes valid in the Philippine edition may be missing, and the reverse.
10. **Fine distinctions are fragile.** Small wording changes can flip a code: "w/o warning signs" was coded as dengue *with* warning signs (A97.1) once, while the spelled-out phrase was coded correctly (A97.0).

### Other limitations

- It reads typed text only. Photographed or handwritten forms need OCR first.
- Folk illnesses (pasma, usog, binat) map to `UNMAPPABLE` by design, because their meaning varies by region and they have no ICD-10 code.
- No confidence score yet: a wrong code looks exactly as sure as a right one.

### What would fix these

De-identified real notes for testing (under ethics approval and RA 10173), a clinician or certified coder reviewing the test answers, native speakers checking the regional terms, and blank local forms (ITR, FHSIS, iClinicSys) to make the training notes look real.

## Licence

- **Model weights:** subject to the [Gemma Terms of Use](https://gemma.ai/resources/terms) (copy included as `GEMMA_TERMS.md`) and the [Gemma Prohibited Use Policy](https://gemma.ai/resources/prohibited-use). By using Tala you agree to these terms. **The use restrictions in the Prohibited Use Policy apply to Tala and are an enforceable part of its licence**, including the bans on unlicensed medical practice, misleading health claims and automated decisions affecting healthcare. Pass these terms on to anyone you share Tala with. See `NOTICE`.
- **Training and test data** (released separately): CC BY 4.0.
- **ICD-10:** codes are from the WHO International Classification of Diseases, 10th revision (© WHO). Code titles are not redistributed.
- **Rewording model:** Gemma-SEA-LION-v4-27B-IT by AI Singapore, itself built on Gemma.

## Acknowledgements

Built for the Adaptive Intelligence Challenge (Adaption × HackCulture). Thanks to AI Singapore (SEA-LION), the ACI-Bench authors, TICO-19, PhilHealth and DOH for public documents, and WHO for ICD-10.

## Citation

```bibtex
@misc{oblimar2026tala,
  title  = {Tala-ICD10-gemma-3-4b-pt: ICD-10 coding of Philippine clinical notes},
  author = {Oblimar, Mac Xenix},
  year   = {2026},
  note   = {Fine-tuned from Gemma 3 4B PT on Adaption. Adaptive Intelligence Challenge.}
}
```
