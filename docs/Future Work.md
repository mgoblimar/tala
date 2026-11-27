---
tags: [plan, future]
updated: 2026-11-27
---

# Future Work

Back to [[00 Home]] · Items deliberately left out of the hackathon release. Copy the relevant ones into the model card.

## SNOMED CT output
**Why not now:** no licensed SNOMED CT release files, and open-weight redistribution of SNOMED content is unconfirmed. See [[Licensing]].

**What we checked (2026-11-27):**
- The **Philippines is not a SNOMED International member** (not on snomed.org/members; Malaysia, Singapore, Thailand, Brunei are). So there is no PH National Release Centre and no free in-country use.
- Non-member use needs an **Affiliate licence via MLDS** (mlds.ihtsdotools.org), renewed yearly. Fee by World Bank band; the PH is likely lower-middle income → Band C, **US$652/yr per institution** (band not confirmed).
- **Fee exemptions:** non-commercial research (signed letter on letterhead to the CEO via info@snomed.org; derivatives shared back), humanitarian/charitable use, low-income countries. No hackathon exemption.
- **Free option: Global Patient Set (GPS)** at snomed.org/gps — all concept IDs, fully specified names and English preferred terms, no hierarchy or synonyms. Free after a registration form, licence **CC BY-ND 4.0** (no derivatives without SNOMED's approval), so we can't remix it into a released dataset.
- No free SNOMED → ICD-10 map found.

**Path to add it:**
- [ ] Optional: ask info@snomed.org whether a fee waiver (research) covers an open-weight model trained with SNOMED IDs
- [ ] If yes before ~Dec 8: add a `snomed` field to the lexicon and output JSON, retrain
- [ ] If not: ship ICD-10 only

**Model card line:** "Designed to map to SNOMED CT via NTHC's terminology server; SNOMED CT codes are not included in this release due to licensing."

## Other future directions
- **Top-k candidates with human selection** — output 3–5 ranked codes, like the Korean hospital workflow in [[Talk Notes - NTHC UP Manila]]
- **ICD-11** — listed alongside ICD-10 in the NHDR terminology service
- **Real-note validation** — evaluate on de-identified RHU notes with ethics approval (synthetic-only so far)
- **More languages** — Hiligaynon, Waray, Bikol, Kapampangan
- **FHIR submission** — post validated `Condition` / `Observation` resources to a PH Core test server (NTHC connectathons)
- **[[IMCI Classifier]]** — backup idea, possible second model
- **calamanCy comparison** — separate extractor vs one end-to-end model
