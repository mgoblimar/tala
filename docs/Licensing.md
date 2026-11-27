---
tags: [reference, legal]
updated: 2026-11-27
---

# Licensing

Back to [[00 Home]] · Plain-English notes, not legal advice.

## Gemma (default base model)
Source: ai.google.dev/gemma/terms. Fine-tuned weights are a "Model Derivative".

When publishing:
- [ ] Pass on the use restrictions (Prohibited Use Policy) in the model's license / model card
- [ ] Include a copy of the Gemma Terms of Use
- [ ] Mark that files were modified
- [ ] Add a `NOTICE` file: "Gemma is provided under and subject to the Gemma Terms of Use found at ai.google.dev/gemma/terms"
- [ ] No Google branding or implied endorsement

Watch out:
- Using Gemma to **generate synthetic data** that trains another model makes that model a Gemma derivative too.
- [ ] Read the **Prohibited Use Policy** for limits on medical use.

## Llama 3.2 (comparison model)
Community license: pass-along terms, "Built with Llama" attribution, naming rules. Access reviewed by Meta.

## Qwen / Mistral
Mostly Apache 2.0 — check each model card.

## Codes and data
- **SNOMED CT** — licensed; PH is a member country (NTHC runs the National Release Center). Open-weight release unclear → avoided.
- **ICD-10** (WHO copyright; WHO publishes no ICD-10 reuse terms) → we release **codes only, no WHO titles**, and credit WHO. Ask icd@who.int if titles are ever needed.
- **LOINC** → out of scope (PH doesn't use it yet; decided 2026-11-27).
- **PhilHealth / DOH documents** → RA 8293 s.176: no copyright in government works, but profit use needs agency approval. Forms say "may be reproduced and is NOT FOR SALE". Our release is free and non-commercial, with credit.
- **Our dataset** → CC BY 4.0. Compatible inputs: CC0 (TICO-19), CC BY (Tatoeba, ACI-Bench), government works. Avoid CC BY-SA (Wiktionary) and unlicensed data (dengue_filipino).
- Every data source: record its license in [[Data Sources PH]].
- No real patient data (RA 10173).
