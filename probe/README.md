# Baseline probe

A quick check of how an un-fine-tuned small model handles two candidate tasks, before spending Adaption credits.

| Suite | Cases | Task | Scored on |
| --- | --- | --- | --- |
| `coding` | 32 | Taglish / Cebuano / Ilocano clinical phrase → WHO ICD-10 code | 3-character category match; `UNMAPPABLE` for folk illnesses |
| `imci` | 30 | Child's symptoms → IMCI colour (PINK / YELLOW / GREEN) | Colour match; `OUT_OF_SCOPE` outside 2 months to 5 years |

The idea with the lower baseline score has more room for a measurable fine-tuning gain.

## Before trusting the answers

- **Expected labels are a first draft.** Have a clinician check `coding_cases.jsonl` and check `imci_cases.jsonl` against the current DOH IMCI chart booklet.
- **Cebuano and Ilocano rows** need a native speaker to check the wording.
- These are hand-written test cases. Never add them to training data.

## Run it

Works with any OpenAI-compatible endpoint: a vLLM server on Modal, Fireworks, the Hugging Face router, and others. Check the provider's model list for the exact model id (for example a Gemma 3 4B instruct model).

Copy `.env.example` to `.env`, fill in the three values, then run:

```powershell
Copy-Item .env.example .env
```

```powershell
python run_probe.py --suite all --limit 3
```

`.env` is git-ignored. Variables already set in your shell take priority over the file.

Drop `--limit 3` once the first few look sensible. Results land in `results/` with each reply, so you can read why it failed.

```powershell
python run_probe.py --dry-run
python -m unittest -v
```

The first validates the case files without calling anything; the second runs the scoring tests. Standard library only, no installs needed.
