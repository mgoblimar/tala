---
tags: [reference, glossary]
updated: 2026-11-26
---

# Concepts

Back to [[00 Home]]. Fuller primer: the "Adaptive Intelligence Challenge Primer" doc on claude.ai.

| Term | Meaning |
|---|---|
| Fine-tuning | Further training an existing model on your own data for one narrow job |
| SFT | Supervised fine-tuning: prompt → ideal completion pairs |
| DPO | Preference learning: prompt + chosen + rejected answer |
| LoRA | Train small adapter matrices on a frozen model; cheap |
| Full fine-tune | Update every weight |
| Base vs instruct | Base continues text; instruct (`-it`) follows instructions |
| Token | Text chunk (~¾ English word); Tagalog uses more per word |
| Context window | Max text seen at once |
| Baseline | Untrained model's score on your test set |
| Win rate | Share of prompts where your model beats the baseline (LLM-judged) |
| Overfitting | Memorizes training rows, fails on new ones |
| Data leakage | Test items end up in training; inflates scores |
| Catastrophic forgetting | Better at your task, worse at general skills |
| Quantization | Compressing weights (e.g. 4-bit) to run on small hardware |
| GGUF | File format for quantized models (Ollama, llama.cpp) |
| Open weights | Publishing the trained model files |
| Model card | README describing purpose, data, evals, limits, license |
| ICD-10 | WHO disease classification; used by PhilHealth claims |
| SNOMED CT | Detailed clinical terminology (licensed) |
| LOINC | Codes for observations and lab tests |
| FHIR | HL7 standard for exchanging health records |
| FHSIS | DOH routine public-health reporting system |
| IMCI | Integrated Management of Childhood Illness chart |
