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
