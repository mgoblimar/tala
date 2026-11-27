---
tags: [risks]
updated: 2026-11-27
---

# Risks and Open Questions

Back to [[00 Home]]

## Risks
| Risk | Impact | Mitigation | Status |
|---|---|---|---|
| Base model already good at the task | No measurable gain | Probe first; pick the weaker task; focus on Cebuano/Ilocano | Open |
| Synthetic test set inflates gains | Judges doubt results | Hand-written test set, frozen first | Open |
| Wrong medical labels | Undermines everything | Clinician review of lexicon / rules | Open — need a reviewer |
| Unknown credit cost per run | Run out mid-project | Small pilot run first; ask at AMA | Open |
| SNOMED licensing | Can't release | Use ICD-10 + LOINC | Decided ([[Decision Log]]) |
| Gemma Prohibited Use Policy (medical) | Release blocked or reframed | Read policy; frame as health-worker decision support | Open |
| Scope creep (full FHIR) | Miss deadline | 1–2 resource types, 50–100 concepts | Open |
| Solo workload | Late submission | Cut demo before eval; submit Dec 16 | Open |
| Eligibility ("aimed at working professionals") | Disqualification | Confirm with support@hackculture.in | Open |
| Card charges on Modal | Personal cost | Usage limit < credits, spend limit $0, stop apps | Mitigated |

## Questions for AMA 1 (Dec 3)
- [ ] How many credits does an AutoScientist run cost, by model size and row count?
- [ ] How long does one training iteration take?
- [ ] How is win rate defined, and which judge model scores it? Can it optimize exact-match or valid JSON?
- [ ] Where are Forge and Blueprint? (Named on the challenge page, missing from docs.)
- [ ] Preferred way to publish to Kaggle? Merge the LoRA first?
- [ ] Does using Modal/Ollama for evaluation affect the technical-use score?
- [ ] Is **Gemma 4** (E4B / 12B, Apache 2.0) available as a base model? (see [[Model Choices]])
- [ ] Does Adaption's augment keep the answer column consistent when it rewrites the prompt?
