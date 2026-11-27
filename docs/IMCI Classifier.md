---
tags: [ideas, backup]
status: backup
updated: 2026-11-27
---

# IMCI Classifier

Part of [[Candidate Ideas]]

## Problem
Barangay health workers apply the IMCI (Integrated Management of Childhood Illness) chart to sick children aged 2 months to 5 years. Notes come in Tagalog, Taglish or Cebuano. A small offline model could check the classification at a health station without internet.

## Model
- **Input:** a child's age and symptoms in free text.
- **Output:** JSON `{"color": "PINK|YELLOW|GREEN|OUT_OF_SCOPE", "classification": "..."}`.
- PINK = urgent referral, YELLOW = specific treatment, GREEN = home care.

## Why it's attractive
The chart is a fixed decision table, so correct labels can be generated from its rules. Age-dependent thresholds (fast breathing ≥50/min under 12 months, ≥40/min from 12 months) make good hard cases.

## Data plan
1. Encode chart rules (cough/breathing, diarrhoea/dehydration, ear, danger signs) as a generator.
2. Sample symptom combinations → compute the correct classification.
3. Rewrite each case as realistic Taglish/Cebuano text with Adaption.
4. Verify rules against the **current DOH IMCI chart booklet**.

## Safety framing
Decision support for **trained health workers**, not patients. Include out-of-scope and escalation rows. Check the Gemma Prohibited Use Policy ([[Licensing]]).

## Results
| Date | Model | Cases | Score | Note |
|---|---|---|---|---|
| 2026-11-27 | gemma3:4b (Ollama, 4-bit) | 3 | 2/3 | Missed i01 (Tagalog, fast breathing → said PINK, expected YELLOW) |
| 2026-11-27 | gemma-3-4b-it (Modal, bf16) | 30 | 13/30 (43%) | See failure analysis |

### Failure analysis (2026-11-27, Gemma 3 4B)
- **Over-triage:** 10 cases called PINK that should be YELLOW/GREEN/OUT_OF_SCOPE (fast breathing, some dehydration, dysentery, ear infection, a simple cough).
- **Dangerous under-triage:** i07 lethargic, hard-to-wake child → GREEN. i03 fast breathing at 8 months → GREEN.
- **Age thresholds wrong:** i20–i22 (50/min under 12 months, 40/min from 12 months) mostly missed.
- **Never says OUT_OF_SCOPE:** a 45-year-old and a 3-week-old were both triaged as PINK.
- By language: Cebuano 1/4, Tagalog 3/8, Taglish 6/13, English 3/5.
