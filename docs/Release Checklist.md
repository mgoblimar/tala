---
tags: [plan, release]
updated: 2026-12-03
---

# Release Checklist

Back to [[00 Home]] · [[Roadmap]] · [[Licensing]]

Goal: Tala's weights and model card on Hugging Face and Kaggle, then the challenge submission, by **Dec 16** (deadline Dec 17, 11:59 PM).
Release files: `release/` (card `README.md`, `NOTICE`, `GEMMA_TERMS.md`; the prompt ships as `tala_prompt.txt`). Upload job: `release/publish.py`. Uploads go from the Modal volume straight to the sites; nothing goes through the laptop.

## You (accounts and keys; Claude never touches these)
- [ ] **Hugging Face:** have an account; create a **write** token at huggingface.co → Settings → Access Tokens.
- [ ] **Kaggle:** have an account; Settings → API → *Generate New Token* (one `KGAT_…` token, shown once; no `kaggle.json` any more).
- [ ] **Modal secrets** (modal.com → Secrets → Create): `HF_UPLOAD` with a **write** token under key `HF_TOKEN` or `HF_UPLOAD`; `kaggle` with `KAGGLE_API_TOKEN`. Type the values there yourself, not in chat or the terminal panel.
- [ ] **Gemma terms:** paste the full text of gemma.ai/resources/terms and gemma.ai/resources/prohibited-use into `release/GEMMA_TERMS.md` with each "last modified" date, and delete the PLACEHOLDER comment. (Licence text meant to be passed on; copy it unmodified.)
- [ ] Tell Claude your **HF username** and **Kaggle username** (they go in the card's snippet and the upload commands).

## Claude (with your OK for each Modal step)
- [ ] `python -m release.publish` says **Ready to upload** (free; checks TBDs, placeholders, licence line).
- [ ] **Smoke test** — load with plain transformers 5.13.0 and code two fresh notes (L4, ~5 min, about $0.10):
  ```powershell
  .\.venv\Scripts\modal.exe run release/publish.py::smoke
  ```
- [ ] **Upload to Hugging Face** (private; CPU, ~10–20 min, cents):
  ```powershell
  .\.venv\Scripts\modal.exe run release/publish.py::hf --repo xenix278/Tala-ICD10-gemma-3-4b-pt
  ```
- [ ] **Upload to Kaggle** (private; CPU, ~10–20 min, cents):
  ```powershell
  .\.venv\Scripts\modal.exe run release/publish.py::kaggle --handle macxenixoblimar/tala-icd10/transformers/gemma-3-4b-pt
  ```

## You (after the uploads)
- [ ] Open both pages and read them as a stranger would: card renders, licence shows "gemma", files listed (2 safetensors shards, tokenizer, `chat_template.jinja`, `tala_prompt.txt`, `NOTICE`, `GEMMA_TERMS.md`).
- [ ] On Kaggle, check the model is **private** before anything else (the script can't verify it), then set the licence (`--licence` defaults to "Other"; use "Gemma" if Kaggle lists it).
- [ ] **Make both public** (HF: Settings → Change visibility; Kaggle: Settings → Public).
- [ ] Submit to the challenge with both links, the results table and the limitations.

## Optional, if time allows
- [ ] Data release (training v2 + test set, CC BY 4.0) as a HF dataset.
- [ ] Code on GitHub (then link it from the card).
- [ ] If NTHC or a reviewer replies before ~Dec 10: re-score with reviewed answers and update the card.
