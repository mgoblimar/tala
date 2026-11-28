---
tags: [build, eval]
path: probe/
updated: 2026-11-27
---

# Baseline Probe

Back to [[00 Home]] · Code in `probe/` · Runs on [[Modal Serving]] or [[Local Ollama]]

## What it does
Sends hand-written test cases to an **untrained** model through any OpenAI-compatible chat API, scores the answers, and saves every reply. Later, the same probe runs on the fine-tuned model for the before/after comparison.

| Suite | File | Cases | Scored on |
|---|---|---|---|
| coding | `coding_cases.jsonl` | 32 | ICD-10 3-character category; `UNMAPPABLE` for folk illnesses |
| imci | `imci_cases.jsonl` | 30 | Colour; `OUT_OF_SCOPE` outside 2 months–5 years |

Languages: English, Tagalog, Taglish, Cebuano, Ilocano.

## Files
- `run_probe.py` — runner; reads `probe/.env`, shell variables win
- `scoring.py` — prompts, JSON parsing, scoring
- `test_probe.py` — 17 unit tests (`python -m unittest -v`)
- `.env.example` — copy to `.env`
- `results/` — one JSONL per run (git-ignored)

## Configure
```
PROBE_BASE_URL=<endpoint>/v1
PROBE_API_KEY=<key>
PROBE_MODEL=<model id>
```

## Run
```powershell
python probe/run_probe.py --dry-run
python probe/run_probe.py --suite all --limit 3
python probe/run_probe.py --suite all
```

> [!warning] Before trusting scores
> - Expected labels are a first draft: clinician check for codes, DOH IMCI booklet check for IMCI.
> - Cebuano and Ilocano wording needs a native speaker.
> - These cases are test data. **Never train on them.**

> [!note] Scouting, not the official baseline
> The runs below used **scope A** single phrases (plus IMCI) written by AI, to choose the idea. The **official baseline** is the untrained model on the frozen, **human-written scope-B** test set (note → coded JSON) — not measured yet. See [[Roadmap]].

## Run log (scouting)
| Date | Model | Where | Suite | Score | Results file |
|---|---|---|---|---|---|
| 2026-11-27 | gemma3:4b (4-bit) | Ollama | coding (3) | 3/3 | `results/coding_gemma3_4b_20261127-094119.jsonl` |
| 2026-11-27 | gemma3:4b (4-bit) | Ollama | imci (3) | 2/3 | `results/imci_gemma3_4b_20261127-094132.jsonl` |
| 2026-11-27 | google/gemma-3-4b-it (bf16) | Modal L4 | coding (32) | **20/32 (63%)** | `results/coding_google_gemma-3-4b-it_20261127-105618.jsonl` |
| 2026-11-27 | google/gemma-3-4b-it (bf16) | Modal L4 | imci (30) | **13/30 (43%)** | `results/imci_google_gemma-3-4b-it_20261127-105706.jsonl` |

## Official scope-B baseline (test set A + B)
Runner: `coder/run_eval.py` (prompt `coder/prompt.py` v1, temperature 0, max 600 tokens). Results are git-ignored in `coder/results/`; the numbers are recorded here.

| Date | Model | Where | Notes | Category F1 | Exact-code F1 | Invalid codes | Bad JSON |
|---|---|---|---|---|---|---|---|
| 2026-11-27 | google/gemma-3-4b-it (bf16) | Modal L4 | 83 | **0.33** | 0.23 | 21% | 0% |
| 2026-11-28 | **google/gemma-3-4b-pt** (bf16, Gemma 3 chat template) — **the model Tala trains from** | Modal L4 | 83 | **0.00** | 0.00 | 100% | 0% |
| 2026-11-28 | **Tala pilot** (run `8fa0c847`, 1,200 rows, LoRA r16, 1 epoch; merged, bf16; prompt style `single`) | Modal L4 | 83 | **0.58** | 0.30 | 14% | 2% |
| 2026-11-28 | **Tala full run** (run `3c7fc206`, train_v2 6,864 rows, LoRA r32, 5 epochs, lr 5e-5; merged; `single`) | Modal L4 | 83 | **0.66** | **0.52** | 8% | 0% |

By slice and language (category F1): Slice A English 0.42 · **Slice B PH 0.27** · Tagalog 0.24 · Taglish 0.25 (ceb/ilo/hil/war have 1–2 notes each, too few to read).
File: `scopeB_google_gemma-3-4b-it_v1_20261127-224212.summary.json`.

**Why two Gemma rows:** Adaption only offers `gemma-3-4b-pt` (pre-trained, not instruction-tuned), so Tala trains from PT. PT is the true before-score; IT (0.33) is the stronger reference — Tala should beat both. PT has no chat template, so it's served with `serve/chat_templates/gemma3.jinja` (`SERVE_CHAT_TEMPLATE=gemma3`). On every note PT echoes the prompt and copies the schema placeholder (`<ICD-10 CODE OR UNMAPPABLE>`) as its code. File: `scopeB_google_gemma-3-4b-pt_v1_20261128-170857.summary.json`.

**Tala pilot by slice/language** (category F1): Slice A 0.60 · **Slice B 0.56** (IT 0.27) · Tagalog 0.54 · Taglish 0.54. Errors: 2 notes loop (repeat one finding until the token limit: b13 tl, b32 hil); invalid codes are mostly invented `.9` endings (B95.9, A01.9); a few are real WHO codes missing from our list (E14.9, K35.9), so the invalid rate is slightly overstated. **Format:** Adaption/Together trained with an `[INST] … [/INST]` template (shipped `chat_template.jinja`), one user turn = the training row; `--prompt-style single` sends exactly that. Raw text (no template) gave no JSON. For Gemma templates `single` and `chat` produce the same text, so the IT/PT baselines are comparable. File: `scopeB_Tala-ICD10-gemma-3-4b-pt_v1_single_20261128-185353.summary.json`.

**Tala full run by slice/language** (category F1): Slice A 0.64 · **Slice B 0.67** · Tagalog 0.78 · Taglish 0.61; exact-code F1 0.52 (pilot 0.30); no broken JSON (pilot looped on 2 notes). Recall on conditions in train_v2: Slice A 78% (38/49), Slice B 85% (52/61); on conditions never trained: 20% (3/15). Test findings outside training fell from 43 (v1) to 15 (v2). **Caveat:** v2's new conditions were added after the pilot's test-set error analysis (see [[Decision Log]]); part of the gain on Slice A and on b13 (pasma with tremor/numbness) comes from that overlap. Regression: a01 lost URI (J06.9). File: `scopeB_Tala-ICD10-gemma-3-4b-pt_v1_single_20261128-224543.summary.json`.

What goes wrong (IT baseline): it codes symptoms (fever R50.9, headache R51) instead of the diagnosis (dengue, typhoid, leptospirosis), and invents US-only or non-existent codes. Test set codes are still AI-drafted, so re-run after the human review.
