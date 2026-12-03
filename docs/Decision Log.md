---
tags: [decisions]
updated: 2026-11-28
---

# Decision Log

Back to [[00 Home]]. Newest first.

| Date | Decision | Why | Revisit if |
|---|---|---|---|
| 2026-11-28 | **Build training set v2 before the full run:** keep v1 (minus 46 child notes with adult diseases), add 66 common primary-care conditions (injuries, musculoskeletal, skin, eye/ear, thyroid, nervous system, digestive/urinary, visit codes, common symptoms) and ~2,500 new notes | Pilot error analysis: training used only 78 codes; a third of test findings were conditions never trained (recall 25-35% vs 65-89% on trained ones). **Disclosure:** the decision to widen coverage came from that test-set analysis; the new conditions were chosen by a chapter-coverage rule, not from the test answers, and v1/v2 scores are both reported | v2 doesn't beat the pilot on the 83 notes |
| 2026-11-28 | **Train on `google/gemma-3-4b-pt`** (Adaption has no Gemma 3 4B IT; list checked 2026-11-28) | Keeps Gemma licence work, data format and Modal setup; SFT on ~4.5k rows of one fixed task suits a base model | PT pilot fails to learn the JSON format → Qwen3.5-4B |
| 2026-12-03 | **Don't wait for outside review: ship with the current data and disclose the gaps.** The model card now lists 10 data limitations (no real notes, no clinician review of the answer key, no native-speaker check, small test set, shared AI style, v2 chosen after test errors, narrow condition list, English impressions, non-official code list, fragile fine distinctions) | Review requests sent Dec 1 got no reply by Dec 3; the deadline is fixed, and honest limits beat waiting | A reply arrives before ~Dec 10 → use it for review or a retrain and update the card |
| 2026-11-28 | **Model name: Tala** — release as `Tala-ICD10-gemma-3-4b-pt` | *Tala* = note/record in Tagalog (also "star"); says what it does; base model named last, no hint Google made it (Gemma Terms) | Name taken on HF/Kaggle |
| 2026-11-27 | **ICD-10 only; LOINC dropped** | PH doesn't use LOINC yet (PHCDI/NHDR guide lists it as a gap); simpler model and scoring | NHDR adopts LOINC |
| 2026-11-27 | **Release ICD-10 codes only, no WHO titles**; credit WHO | WHO states no ICD-10 reuse terms | WHO grants permission |
| 2026-11-27 | **Dataset license CC BY 4.0** | Works with CC0, CC BY and PH government works | — |
| 2026-11-27 | **Validator code list = CDC ICD-10-CM 2027 (public domain, cut to WHO depth) + PhilHealth lists + WHO-checked supplement** (27,153 codes) | WHO no longer offers ICD-10 downloads (only the online browser); CM shares WHO's categories; WHO-only codes (B24, I64, A97, A16.2, J45.0) checked one by one in the WHO 2019 browser | WHO publishes a downloadable ICD-10 list |
| 2026-11-27 | **Slice B written by AI, kept separate from training, human-reviewed and disclosed** (user cannot hand-write notes) | No open PH clinical-note dataset exists; recruiting writers is uncertain | Human-written notes arrive → report as Slice C |
| 2026-11-27 | **No SNOMED CT** in this release | PH is not a SNOMED member; affiliate licence ~US$652/yr; free GPS is CC BY-ND | SNOMED grants a fee waiver allowing open release |
| 2026-11-27 | **PH code set = PhilHealth 2024 case-rate list** (4,620 codes) + a small checked supplement for symptom/status codes | Codes PH facilities actually use (2016 PH ICD-10 update, e.g. dengue A97) | DOH publishes a full PH ICD-10 list |
| 2026-11-27 | **Project chosen: [[Taglish to ICD-10 Coder]], scope B.** IMCI kept as backup | User decision after probe, talk and related-work review; ties directly to the NTHC semantic-interoperability problem | Dataset build falls badly behind by Dec 5 |
| 2026-11-27 | Coding scope: **B — note extractor + coder**, one fine-tuned model (note → coded JSON), with an **OCR demo** using an off-the-shelf OCR tool | Most useful real-world shape; one model keeps training and eval simple; OCR is a solved problem | Dataset build falls behind → fall back to scope A (term normalizer) |
| 2026-11-27 | Use [[Local Ollama]] as the no-cost fallback for probing | Already installed with `gemma3:4b` and `llama3.2`; no card needed | Final numbers need full precision |
| 2026-11-27 | Modal usage limit below credits, spend limit $0 | Never charge the card | Credits run out |
| 2026-11-27 | Serve base models with vLLM on Modal L4 | OpenAI-compatible, full precision, cheap, auto-shutdown | vLLM build fails |
| 2026-11-27 | Probe runner speaks the OpenAI chat API, stdlib only | Swap providers by changing 3 variables | — |
| 2026-11-27 | Use **ICD-10** (and LOINC) instead of SNOMED CT | SNOMED license may not allow open-weight release | NTHC / SNOMED confirms release is fine |
| 2026-11-27 | Default base model: **Gemma 3 4B IT**, compare with Llama 3.2 3B | Full fine-tune on Adaption, multilingual, offline-sized | Probe shows Llama clearly better |
| 2026-11-26 | Sector: **healthcare** | User priority; strong PH data-infrastructure story | — |
| 2026-11-26 | Method: **SFT first**, skip DPO | DPO needs 12,000+ preference pairs | Data is naturally paired |

## Pending
- [x] **Idea:** [[Taglish to ICD-10 Coder]] vs [[IMCI Classifier]] → coder, scope B (2026-11-27)
- [ ] SNOMED CT as a second output — only if NTHC confirms open release is allowed (tracked in [[Future Work]])
