---
tags: [moc]
updated: 2026-11-28
---

# Adaptive Intelligence Challenge — Home

Fine-tune a small open model on Adaption for a Philippine healthcare task, prove it beats its baseline, and release open weights on Hugging Face and Kaggle by **Dec 17, 2026, 11:59 PM** (aim for Dec 16).

> [!info] Current stage
> **Project chosen:** **Tala** ([[Taglish to ICD-10 Coder]]), scope B — one fine-tuned model turns Philippine clinical notes into coded JSON, plus an OCR demo. [[IMCI Classifier]] is the backup.
> **Model name:** Tala (`Tala-ICD10-gemma-3-4b-pt`), trained from Gemma 3 4B PT (Adaption has no 4B IT).
> **Done:** test set (83 notes), baselines (IT 0.33, PT 0.00), training set v1 (4,460 rows).
> **Next:** Adaption pilot (1,200 rows, 1 iteration) → score Tala on the 83 notes. Story so far: [[2026-11-28]].

## Plan
- [[Roadmap]] — stages, dates, checklist
- [[Challenge Brief]] — rules, judging, deliverables
- [[Decision Log]] — what was decided and why
- [[Risks and Open Questions]]
- [[Future Work]] — SNOMED CT and other deferred items

## Ideas
- [[Candidate Ideas]] — the shortlist and how they were scored
- [[Taglish to ICD-10 Coder]]
- [[IMCI Classifier]]

## Data
- [[Data Plan]] — size, splits, cleaning checklist
- [[Data Sources PH]]
- [[Slice B Writing Guide]] — how to hand-write the PH test notes
- [[Regional Languages]] — Cebuano/Ilocano: models, data, what's realistic

## Build
- [[Model Choices]] — rewording teacher (SEA-LION v4 27B) and whether to switch to Gemma 4
- [[Baseline Probe]] — `probe/`
- [[Modal Serving]] — `serve/`
- [[Local Ollama]]
- [[Adaption Platform]]
- [[Adaption Pilot Guide]] — your step-by-step upload and pilot training

## Reference
- [[Concepts]] — glossary
- [[Licensing]]
- [[Talk Notes - NTHC UP Manila]]
- [[Related Work]]

## Logs
- [[2026-11-27]]
- [[2026-11-28]] — includes the "how we got here" story
- Templates: [[Daily Log Template]], [[Experiment Template]]
