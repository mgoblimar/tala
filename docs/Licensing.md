---
tags: [reference, legal]
updated: 2026-11-28
---

# Licensing

Back to [[00 Home]] · Plain-English notes, not legal advice.

## Gemma (default base model)
Source: gemma.ai/resources/terms (Terms last modified 2026-04-01; ai.google.dev/gemma/terms now redirects there) and gemma.ai/resources/prohibited-use (Policy last modified 2024-02-21). Fine-tuned weights are a "Model Derivative". Read 2026-11-27.

When publishing (Terms §3.1):
Drafts in `release/` (2026-11-28): `README.md` (model card), `NOTICE`, `GEMMA_TERMS.md` (placeholder: paste the official text on release day).
- [ ] Include the use restrictions (§3.2, Prohibited Use Policy) as an **enforceable provision** in our licence text, and tell users the model is subject to them
- [ ] Give recipients a **copy of the Gemma Terms of Use** (put the text in the repo/HF upload)
- [ ] Mark modified files with a prominent "modified" notice
- [ ] Add a `NOTICE` file: "Gemma is provided under and subject to the Gemma Terms of Use found at gemma.ai/resources/terms"
- [ ] Our own terms (e.g. dataset CC BY 4.0) must not conflict with the Gemma Terms
- [ ] No Google branding or implied endorsement

Medical use (Prohibited Use Policy, checked):
- Prohibits unlicensed practice of medicine, **misleading claims of expertise in health**, and **automated decisions that affect healthcare**.
- A research/hackathon coding assistant is not obviously prohibited, **if** we frame it as decision support: outputs are suggestions a trained coder/clinician must review; not for diagnosis or automated claims; not validated on real patients. Put this in the model card's intended use and limitations. (Our reading, not legal advice.)

Watch out:
- Using Gemma to **generate synthetic data** that trains a *non-Gemma* model makes that model a Gemma derivative too. Our fine-tune is already Gemma-based, so this doesn't change anything for us.
- Google claims no rights in outputs; we are responsible for them.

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
