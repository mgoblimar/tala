---
tags: [plan]
updated: 2026-11-28
---

# Roadmap

Back to [[00 Home]]. Hard dates come from the [[Challenge Brief]].

```mermaid
gantt
    dateFormat YYYY-MM-DD
    axisFormat %b %d
    section Stage 1 Baseline
    Probe both ideas            :active, s1, 2026-11-27, 2026-11-30
    Decide idea + model         :milestone, m1, 2026-11-30, 0d
    section Stage 2 Data
    Build + clean dataset       :s2, 2026-12-01, 2026-12-05
    AMA 1                       :milestone, 2026-12-03, 0d
    section Stage 3 Train
    Pilot run (cost check)      :s3a, 2026-12-05, 2026-12-06
    Full AutoScientist runs     :s3b, 2026-12-06, 2026-12-11
    section Stage 4 Release
    Eval vs baseline            :s4a, 2026-12-10, 2026-12-12
    HF + Kaggle + model card    :s4b, 2026-12-12, 2026-12-15
    AMA 2                       :milestone, 2026-12-16, 0d
    section Stage 5 Submit
    Submission window           :crit, 2026-12-10, 2026-12-17
    Target submit               :milestone, 2026-12-16, 0d
```

## Stage 1 — Baseline check (Nov 27–30) ✓ mostly done
Goal: find the idea where the untrained model is clearly weak but not hopeless.
- [x] Register on HackCulture, claim Adaption credits
- [x] Build [[Baseline Probe]] (62 cases, scoring, tests)
- [x] Set up [[Modal Serving]] and Modal spend limits
- [x] Smoke test on [[Local Ollama]] (3 cases)
- [x] Full probe: Gemma 3 4B (coding 63%, IMCI 43%)
- [ ] Full probe: Llama 3.2 3B (after Meta approves access)
- [x] Read Gemma Prohibited Use Policy → allowed if framed as decision support, not automated diagnosis (see [[Licensing]])
- [x] **Decide idea** → [[Taglish to ICD-10 Coder]], scope B (note → coded JSON) + OCR demo
- [x] Writer brief for volunteer note writers: [Clinical Note Writer Brief](https://claude.ai/artifact/VFSLKdL8UTQbSHxopZP6UA) (share it before sending)
- [ ] Recruit 2–4 writers (nurses, midwives, BHWs, med students); notes due Nov 30
- [ ] Clinician adds expected codes to the human-written notes
- [x] Scope-B runner `coder/run_eval.py` (test set A+B, per-finding scorer, per-language report)
- [x] Scope-B baseline on Gemma (Modal): category F1 0.33 (PH notes 0.27) → see [[Baseline Probe]]
- [ ] Email NTHC about SNOMED (optional, don't wait on it)
- [x] Source search: forms, codes, patient language → [[Data Sources PH]] (2026-11-27)
- [x] Download the source shortlist into `sources/` (12 files, ~12 MB)
- [x] Decide: ICD-10 only, codes without WHO titles, dataset CC BY 4.0
- [x] PH code set from PhilHealth case rates → `data/codes/` (4,620 codes)
- [x] Code validator + per-finding scorer (`coder/`, 36 tests, reviewed)
- [x] Check `data/codes/supplement.txt` against the WHO 2019 browser (15 codes, 2026-11-27); clinician check still pending
- [x] Draft 80 target conditions → `data/lexicon/target_conditions.csv` (review)
- [x] Slice A drafted: 33 ACI-Bench excerpts, 59 findings, AI-drafted codes (review)
- [ ] Review Slice A codes
- [x] Slice B written: 50 PH notes, 66 findings, AI-written, all codes valid (2026-11-27)
- [ ] Slice B review: codes (med/nursing student) + native-speaker check of b12, b19, b31, b32, b49
- [x] Full code list for the validator: CDC ICD-10-CM 2027 + PhilHealth + supplement → 27,153 codes (`tools/build_cm_code_set.py`)
- [ ] Find one med/nursing student to review Slice A + B codes (~1 hour)
- [ ] Request UP SLIS regional-language thesauri; ask NTHC / an RHU contact for ITR, FHSIS and IMCI forms

## Stage 2 — Dataset (Dec 1–5) ✓ v1 built early (Nov 28); reviews pending
- [ ] Freeze the test set first (hand-written notes, never trained on)
- [x] Draft term lexicon: 259 terms for all 80 concepts → `data/lexicon/terms.csv` (2026-11-27)
- [x] Ground it against downloaded sources (`tools/ground_lexicon.py`): 90/259 found; only 5/79 lay terms found
- [ ] Native-speaker / clinician check of the 169 "needs check" terms (mostly Tagalog/Cebuano lay terms)
- [x] Note generator v0 `gen/generate.py` (template notes, labels correct by construction); rewording step still to do
- [ ] Validator: ICD-10/LOINC code lists, JSON schema, FHIR output
- [x] Training set v1: 4,460 rows (3,159 SEA-LION rewrites + 1,301 templates), validated, deduped, leak-checked → `data/train/train_v1.csv` (see [[Data Plan]])
- [ ] Clinician review of a sample; native-speaker check for Cebuano/Ilocano
- [ ] Upload to Adaption; augment/expand; screenshots from Visualize
- [ ] Attend AMA 1 (Dec 3) with questions from [[Risks and Open Questions]]

## Stage 3 — Training (Dec 5–11) ◀ now (started early)
- [x] Adaption key works; model list checked → no Gemma 3 4B IT, train from `google/gemma-3-4b-pt` (2026-11-28)
- [x] PT baseline on Modal: category F1 0.00 (IT reference 0.33)
- [x] Pilot run: 1,200 rows, Gemma 3 4B PT, 1 iteration → record credit cost ([[Adaption Pilot Guide]]) — started 2026-11-28, run `8fa0c847-ab99-4769-b6bf-9f00f57d1dd4` → succeeded in 27 min, win rate 0.68 (LoRA r16, 1 epoch); Adaption balance unchanged (1,250)
- [x] Checkpoint tools ready: `tools/checkpoint.py` (safe unpack + detect LoRA/full) and `SERVE_CHECKPOINT` mode in `serve/vllm_server.py` — untested until the real download
- [x] Score the pilot model on the 83 notes → **0.58** (IT 0.33, PT 0.00); PH notes 0.56 vs 0.27. Stay on Gemma PT
- [ ] Full run: 4,460 rows, more epochs (pilot loss still falling); fix looping and `.9` codes
  - [x] Helper: `recommend` (free settings preview), `--epochs`, duplicate-run protection; guide section "Full run"
  - [x] **Training set v2** (6,864 rows, 144 codes; 66 new conditions) → [[Data Plan]]
  - [x] Uploaded `train_v2.csv` → dataset `a243c922-f603-4f6b-98c2-e029d54a409c`; recommend: LoRA r16, 1 epoch, lr 1e-5
  - [x] **Full run 2026-11-28:** run `3c7fc206-fce9-4a38-9d74-37cd1433c3c0` stopped after 2 iterations (win rate 0.87); LoRA r32, 5 epochs → **category F1 0.66, exact 0.52, PH notes 0.67** (pilot 0.58 / IT 0.33); Adaption balance still 1,250 (checked 2026-11-29; may bill late)
- [ ] Full run(s) with AutoScientist; log each in an [[Experiment Template]] note
- [ ] Download best iteration (`.tgz`)

## Next session (planned 2026-11-29) — no training needed
- [ ] **Verify layer** for `tools/try_tala.py` and the FHIR converter: (1) title check — mention vs the code's public-domain ICD-10-CM title, flag no overlap; (2) confidence from vLLM token logprobs, flag low. Motivation: Kawasaki disease → B34.0 (valid code, wrong disease)
- [ ] **Filipino-impression test group**: notes whose diagnosis is written in Tagalog/Cebuano ("Imp: pilay sa bukung-bukong"); the generator always writes the impression in formal English, so this is untested
- [ ] **FHIR converter**: Tala JSON → FHIR Bundle of provisional `Condition` resources (ICD-10 system URL, UNMAPPABLE kept as text)
- [ ] Decide on a v3 training run only if the new test group shows a real weakness

## Stage 4 — Evaluate and release (Dec 10–15)
- [ ] Re-run [[Baseline Probe]] + held-out test set on the fine-tuned model, same settings
- [ ] Results table: baseline vs fine-tuned, by language
- [x] Model card + NOTICE drafted in `release/` (results and Gemma Terms copy still TBD)
- [ ] Hugging Face upload: weights, model card, `NOTICE`, license copy (see [[Licensing]])
- [ ] Kaggle upload
- [ ] GitHub repo: data scripts, eval scripts, README
- [ ] Short demo (optional — cut before eval)

## Stage 5 — Submit (by Dec 16)
- [ ] Idea description, Kaggle + HF links, repo link, supporting resources
- [ ] Submit on HackCulture (cannot edit after)
