# Tala: Philippine clinical notes to ICD-10 codes

**Tala** (Tagalog for "note" or "record") reads a short Philippine clinical note, written in English, Tagalog,
Taglish, Cebuano or another Philippine language, and suggests WHO ICD-10 codes for its findings as JSON. It is
**decision support only**: a trained coder, nurse or physician checks every code.

Gemma 3 4B PT, fine-tuned with **AutoScientist by [Adaption](https://adaptionlabs.ai)** on synthetic notes built for
Philippine primary care.

| | |
|---|---|
| Model | Hugging Face: [`xenix278/Tala-ICD10-gemma-3-4b-pt`](https://huggingface.co/xenix278/Tala-ICD10-gemma-3-4b-pt) · Kaggle: [`macxenixoblimar/tala-icd10`](https://www.kaggle.com/models/macxenixoblimar/tala-icd10) |
| Model card | [release/README.md](release/README.md): use, training, evaluation, limitations |
| Charts | Adaption Visualize dashboard of the training set: [tala.adaptionlabs.app](https://tala.adaptionlabs.app) |
| Notes | [docs/](docs/00%20Home.md): plan, decisions, data sources, licensing, logs |

```
45 y/o M. CC: may lagnat x 3 days, masakit ang ulo. Walang ubo.
Imp: Dengue fever w/o warning signs. HPN, maintained on amlodipine.
```
→
```json
{"findings": [{"mention": "Dengue fever w/o warning signs", "icd10": "A97.0"}, {"mention": "HPN", "icd10": "I10"}]}
```

## Results

83 test notes, 125 coded findings, never used in training: 33 English excerpts from ACI-Bench (Slice A) and 50
Philippine notes in Tagalog, Taglish, English, Cebuano, Ilocano, Waray and Hiligaynon (Slice B). Per-finding F1 at the
ICD-10 category level.

| Model | Category F1 | Slice A (EN) | Slice B (PH) | Exact-code F1 | Invalid codes |
|---|---|---|---|---|---|
| Gemma 3 4B PT, untrained | 0.00 | 0.00 | 0.00 | 0.00 | 100% |
| Gemma 3 4B IT (Google's instruction-tuned, reference) | 0.33 | 0.42 | 0.27 | 0.23 | 21% |
| Tala pilot (1,200 rows, 1 epoch) | 0.58 | 0.60 | 0.56 | 0.30 | 14% |
| **Tala** (6,864 rows, 5 epochs) | **0.66** | **0.64** | **0.67** | **0.52** | **8%** |

The Slice B notes were AI-written (no open Philippine clinical notes exist) and not yet reviewed by a clinician; see
the limitations in the model card.

## How it was built

1. **Code set** (`tools/build_code_set.py`, `data/codes/`): PhilHealth 2024 case-rate codes (the 2016 Philippine
   ICD-10 update, e.g. dengue A97) plus a small checked supplement.
2. **Lexicon** (`data/lexicon/`, `tools/ground_lexicon.py`): 440 clinical and lay terms for 146 conditions.
3. **Notes** (`gen/`): a template generator writes each note from known conditions, so the right codes are known
   first; about 70% were reworded into Taglish, Tagalog or Cebuano by Gemma-SEA-LION-v4-27B-IT on Modal
   (`serve/`), and a validator rejects any rewrite that drops or adds a condition, loses a negation or invents numbers.
   Near-duplicates of test notes were removed.
4. **Training** (`tools/adaption_run.py`): Adaption AutoScientist, pilot run `8fa0c847` (1,200 rows) and full run
   `3c7fc206` (6,864 rows; LoRA r32, 5 epochs, lr 5e-5; win rate 0.87). The LoRA was merged into Gemma 3 4B PT
   (`tools/checkpoint.py`).
5. **Evaluation** (`coder/`, `probe/`): the same prompt, greedy decoding and scorer for every model, against any
   OpenAI-style endpoint.
6. **Release** (`release/publish.py`): smoke test, then upload to Hugging Face and Kaggle from Modal.

## Run it

```bash
python -m unittest discover -s . -p "test_*.py"     # 163 tests; the scorer and generator need only the standard library
```

Score any OpenAI-style endpoint on the test set: `PROBE_BASE_URL=... PROBE_API_KEY=... PROBE_MODEL=... python
coder/run_eval.py`. Try the released model with the transformers snippet in [release/README.md](release/README.md),
or deploy it with `serve/vllm_server.py` and run `TALA_URL=<server>/v1 python tools/try_tala.py "Imp: Dengue fever"`.

## Licence

- Code: MIT ([LICENSE](LICENSE)).
- Model weights: Gemma Terms of Use ([release/GEMMA_TERMS.md](release/GEMMA_TERMS.md), [release/NOTICE](release/NOTICE)).
- Training and test notes we made: CC BY 4.0. ACI-Bench excerpts: CC BY 4.0. ICD-10: WHO.
