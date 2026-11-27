---
tags: [data, eval]
updated: 2026-11-27
---

# Slice B Writing Guide

Back to [[Data Plan]] · File: `data/test/slice_b_notes.csv` (opens in Excel)

Slice B is the **Philippine** half of the frozen test set: short notes charted the way a nurse, midwife or doctor would in an RHU, Konsulta clinic or hospital. Slice A (English ACI-Bench excerpts) covers the rest.

> [!important] Change (2026-11-27): Slice B is AI-written
> The user can't hand-write notes, so Claude wrote the 50 notes in `slice_b_notes.csv` (writer `AI-C1`), **before any training data exists**. The training generator must never see this file. Before freezing:
> - a med/nursing student checks every code (~1 hour);
> - a native speaker checks the `ceb`, `ilo`, `war`, `hil` notes (b12, b19, b31, b32, b49);
> - the model card says Slice B is AI-written.
>
> The rules below now apply to any **human-written notes (Slice C)**, which are reported separately.

> [!warning] Rules
> - **No AI tools** while writing or coding. Not for ideas, translation, or checking.
> - **Fictional patients only.** No real names, dates of birth, addresses, or anything copied from a real chart (RA 10173).
> - **Don't look at the training data** or generator output before writing.
> - Once frozen, notes are never edited and never used for training.

## Columns
| Column | What to put |
|---|---|
| `id` | b01, b02, … (keep the order) |
| `setting` | `primary` (RHU, BHS, Konsulta) or `hospital` (OPD, ER, ward) |
| `form_style` | `FPE` (chief complaint + review-of-systems lines) or `CF4` (CC, HPI, PE, impression/course) |
| `language` | `tl`, `taglish`, `en`, `ceb`, `ilo`, `hil`, `war`, or other code |
| `note` | 1–5 lines, written the way you would really chart |
| `findings` | Expected codes, separated by `;` → e.g. `I10; E11.9; F17.2` |
| `writer` | Your writer code (e.g. W1), not your name |

## How to code `findings`
Use `data/lexicon/target_conditions.csv` as the menu. You may use any other ICD-10 code if the note needs it.
1. **Code diagnoses and impressions** written or clearly stated (HPN, PTB, CAP-MR, AGE).
2. **Code status** that matters: smoker (`F17.2`), pregnancy (`Z34.9`).
3. **Code a symptom only if no diagnosis in the note explains it.** "Ubo, lagnat x3 days. Imp: CAP-MR" → only `J18.9` (or the PH `J18.92`).
4. **Never code negated findings.** "Walang lagnat" → no fever code.
5. **Folk illness** (pasma, binat, usog) → `UNMAPPABLE`, then code any real symptoms it came with.
6. Several acceptable codes for one finding? Separate them with `|`: `A15.0|A16.2`.
7. The 3-character code is enough if unsure (`J18`); scoring gives credit at that level.

## Mix to aim for (about 50 notes)
| What | Target |
|---|---|
| Setting | ~30 primary, ~20 hospital |
| Language | Mostly Tagalog/Taglish; a few English; any Cebuano, Ilocano or other you can write well |
| Content | At least 10 PIDSR diseases (dengue, typhoid, leptospirosis, measles…), 10 chronic (HPN, DM, asthma, TB), 5 maternal/child, 5 with negation, 5 with folk illness, 5 with PH abbreviations (PTB, CAP-MR, AGE, LBM, BA, HPN, DM2) |
| Length | Mix of one-liners and 3–5 line notes |

## What the model will see
Only the `note` text. It must return `{"findings": [{"mention": "...", "icd10": "..."}]}`. Scoring is per finding: precision, recall, F1 at 3-character and exact level, plus invalid-code rate (see `coder/scoring.py`).
