---
tags: [ideas]
updated: 2026-11-27
---

# Candidate Ideas

Back to [[00 Home]]. Decision recorded in [[Decision Log]].

**Filter that matters most:** can the right answer be generated automatically? That gives free labels and a credible "baseline X% → fine-tuned Y%" (judging criterion 1).

## Shortlist
| Idea | Input → output | Metric | Label source | Status |
|---|---|---|---|---|
| [[Taglish to ICD-10 Coder]] | Local clinical phrase → ICD-10 code (optionally wrapped in FHIR) | Exact-match category accuracy | Term → code lexicon | **Probing** |
| [[IMCI Classifier]] | Child's symptoms → IMCI colour + classification | Colour accuracy | IMCI chart rules | **Probing** |
| RHU note → FHSIS fields | Consult note → JSON fields | Field-level F1 | Synthetic notes from known values | Folded into coder idea |
| PhilHealth benefits navigator | Coverage question → answer | Accuracy vs reference | PhilHealth circulars | Backup |
| Meal log → PhilFCT items | "kanin, tuyo, 3-in-1" → food items + portions | Item/portion accuracy | FNRI tables | Backup; NTHC already building (see [[Talk Notes - NTHC UP Manila]]) |

## Dropped
- **Advisory translator** — only an LLM judge can score it; hard to prove correctness without native reviewers.
- **Medicine label explainer** — vague metric, high safety risk.

## How to choose
After the [[Baseline Probe]]:
1. Base model scores **30–70%** on the idea → room to show a gain, still learnable.
2. Failures cluster somewhere meaningful (Cebuano, abbreviations, edge thresholds) → a good story.
3. Licensing is workable (see [[Licensing]]).
