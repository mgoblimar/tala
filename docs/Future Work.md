---
tags: [plan, future]
updated: 2026-11-27
---

# Future Work

Back to [[00 Home]] · Items deliberately left out of the hackathon release. Copy the relevant ones into the model card.

## SNOMED CT output
**Why not now:** no access to licensed SNOMED CT release files or NTHC's terminology server, and open-weight redistribution of SNOMED content is unconfirmed. See [[Licensing]].

**Path to add it:**
- [ ] Apply for a SNOMED CT affiliate license via SNOMED International's MLDS (Philippines as member country)
- [ ] Email NTHC (PH National Release Center): terminology server access + whether open-weight release is allowed
- [ ] If yes before ~Dec 8: add a `snomed` field to the lexicon and output JSON, retrain
- [ ] If not: ship ICD-10 + LOINC only

**Model card line:** "Designed to map to SNOMED CT via NTHC's terminology server; SNOMED CT codes are not included in this release due to licensing."

## Other future directions
- **Top-k candidates with human selection** — output 3–5 ranked codes, like the Korean hospital workflow in [[Talk Notes - NTHC UP Manila]]
- **ICD-11** — listed alongside ICD-10 in the NHDR terminology service
- **Real-note validation** — evaluate on de-identified RHU notes with ethics approval (synthetic-only so far)
- **More languages** — Hiligaynon, Waray, Bikol, Kapampangan
- **FHIR submission** — post validated `Condition` / `Observation` resources to a PH Core test server (NTHC connectathons)
- **[[IMCI Classifier]]** — backup idea, possible second model
- **calamanCy comparison** — separate extractor vs one end-to-end model
