---
tags: [data, reference]
updated: 2026-11-27
---

# Data Sources PH

Back to [[Data Plan]] · Used by [[Taglish to ICD-10 Coder]]

Catalog of real, public sources that **ground** the synthetic training data: what the forms look like, which codes the Philippines uses, and which words patients and health workers use. Searched and then link-checked on 2026-11-27. Nothing downloaded yet.

> [!info] Status key
> **✓** opened and confirmed (title, version, license line read) · **~** opened, but only partly readable (scan, cover page only) · **?** not opened (search result only) · **✗** blocked, broken, or not found
> Checking used normal web fetches with certificate checks on. Sites that refused (403) or had certificate errors were not bypassed.

> [!warning] How these sources may be used
> - **Government forms and circulars:** copy the *structure* and *vocabulary* (field names, tick-lists, abbreviations). Narratives stay synthetic. Forms say "may be reproduced and is NOT FOR SALE"; RA 8293 s.176 says no copyright in government works, but profit use needs agency approval. We release free and non-commercial, and credit the source.
> - **Copyrighted papers and books:** cite them as evidence for a lexicon entry. Never copy text.
> - **No real patient data**, ever (RA 10173).

## 1. Forms and clinician documents (structure of a note)

| Source | Publisher | Setting | What it gives | Language | Version | License line | Use | Status |
|---|---|---|---|---|---|---|---|---|
| [Konsulta FPE / Health Screening form, Annex G](https://www.philhealth.gov.ph/circulars/2024/0013/Annex_G_FPE_Form.pdf) | PhilHealth (PC 2024-0013) | Primary | Chief complaint; 8 review-of-systems questions each with an "if yes, explain" line; smoking/alcohol; past history; vitals, BMI | English | 2024-05-23 | "May be reproduced and is not for sale" | **High** | ✓ text |
| [Claim Form 4 (CF4)](https://www.philhealth.gov.ph/downloads/claim/PhilHealth_ClaimForm4.pdf) | PhilHealth | Hospital | Chief complaint, admitting/discharge diagnosis, HPI, past history, ~40-item symptom tick-list, PE by system, Course in the Ward | English | Feb 2020 | "May be reproduced and is NOT FOR SALE" | **High** | ~ scan with OCR layer; file may be page 1 only |
| [CF4 guidelines](https://www.philhealth.gov.ph/downloads/claim/PhilHealthClaim4_Guidelines.pdf) | PhilHealth | Hospital | How each CF4 section is filled; worked examples with ICD-10 (J46, C50.1, P36.9, I60.9) and RVS codes | English | 2020-10-23 | None seen | **High** | ✓ text |
| [Claim Form 2 (CF2)](https://www.philhealth.gov.ph/downloads/claim/ClaimForm2_092018.pdf) | PhilHealth | Hospital | Diagnosis with ICD-10 and RVS code fields | English | Rev. Sept 2018 | "May be reproduced and is NOT FOR SALE" | Med | ✓ text |
| [Sample CF2, chemotherapy](https://www.philhealth.gov.ph/downloads/zbenefits/BreastCancer/Annex_J.3_Sample_CF2_Cytotoxic_Chemotherapy.pdf) | PhilHealth | Hospital | Filled dummy example; package codes, not ICD-10 | English | 2024 sample | Same as CF2 | Low | ✓ |
| [Sample CF2, mental health](https://www.philhealth.gov.ph/downloads/mentalhealth/Annex_I.2_Sample%20CF2_GMHS_Tranche_2_1062023.pdf) | PhilHealth | OPD | Diagnosis written as words, no ICD-10 | English | 2024 sample | Same as CF2 | Low | ~ image only |
| [eKAS / ePresS, Annex H](https://www.philhealth.gov.ph/circulars/2024/0013/Annex_H_eKAS_ePresS.pdf) | PhilHealth | Primary | Konsulta availment and prescription slips | **English + Filipino labels** ("Pangalan ng Pasyente", "Oo / Hindi") | 2024-05-13 | None seen | Med | ✓ text |
| [Antenatal Care Record, MCP Annex C](https://www.philhealth.gov.ph/downloads/mcp/AnnexC_AntenatalCareRecord.pdf) | PhilHealth | Primary | Prenatal visit record, 2 pages | English | 2026-05-20 | None seen | Med | ✓ text |
| [Mother and Child Book](https://www.jica.go.jp/project/philippines/0600894/04/pdf/03_MCB01.pdf) | DOH (JICA-hosted) | Primary | 40-page home-based pregnancy and child record | English | Unknown | None on page 1 | Med | ✓ text |
| [NTP Manual of Procedures, 6th ed.](https://itis.doh.gov.ph/assets/img/downloads/mop/NTP_MOP_6th_Edition.pdf) | DOH NTP | Both | TB forms and vocabulary | English | 2020, "© DOH, All Rights Reserved" (per search) | Copyrighted | High (TB) | ✗ certificate error; 5th ed. at itis.doh.gov.ph/mop_2014.pdf (?) |
| [PhilPEN Manual](https://www.scribd.com/document/422838177/DOH-Manual-of-Operations-PhilPEN) | DOH (unofficial copy) | Primary | Hypertension/diabetes risk assessment | English | AO 2012-0029 | — | Med | ? |
| [Acta Medica Philippina](https://actamedicaphilippina.upm.edu.ph/) | UP Manila | Hospital | How PH clinicians write case reports | English | — | "Open Access", © UP Manila, no CC license | Style reference only | ✓ (no license) |
| PJIM, J. Pediatrics Philippines | PCP, PPS | Hospital | Case reports | English | — | Copyrighted | Low | ? |
| DOH ITR, FHSIS Target Client Lists, iClinicSys, IMCI recording form, DOH referral form, hospital clinical abstract | DOH | Both | — | — | — | — | — | ✗ not online |

## 2. Codes and standards (which codes, which version)

| Source | Publisher | What it gives | Version | License line | Use | Status |
|---|---|---|---|---|---|---|
| [PhilHealth Circular 2017-0019](https://www.philhealth.gov.ph/circulars/2017/circ2017-0019.pdf) | PhilHealth | "Updated List of ICD-10 codes for Selected Medical Case Rates": ~25 changed codes (e.g. A90 → A97.0, Zika U06.9), effective 2017-09-01; cites DOH DC 2016-0363 | 2017-08-09 | None | **High** | ~ scan, 6 pp. |
| [Annex A, Medical Case Rates (2017)](https://www.philhealth.gov.ph/circulars/2017/annexes/0019/AnnexA-MedicalCaseRates.pdf) | PhilHealth | The full ICD-10 → case-rate list after the 2016 update | Feb 2017, 127 pp. | None seen | **High** (PH code set) | ~ opened; rows not read |
| [Annex A, Medical Case Rates (2024)](https://www.philhealth.gov.ph/circulars/2024/0001/AnnexA_MedicalCaseRates.pdf) | PhilHealth | Current version of the same list | 2024 | — | **High** | ? |
| [Annex B, primary-care case rates (2017)](https://www.philhealth.gov.ph/circulars/2017/annexes/0019/AnnexB-MedicalCaseRatesforPrimaryCare.pdf) | PhilHealth | Primary-care code list | 2017 | — | High | ? |
| [Advisory 2017-0008](https://www.philhealth.gov.ph/advisories/2017/adv2017-0008.pdf) | PhilHealth | "Clarification on 2016 ICD-10 Updates" | 2017 | None | Context | ✓ |
| [Circular 2013-0035](https://www.philhealth.gov.ph/circulars/2013/circ35_2013.pdf) | PhilHealth | Base case-rate policy (ACR 2) | 2013, 4.5 MB | None | Context | ~ scan |
| [2014 primary-care case rates](https://www.philhealth.gov.ph/circulars/2014/annexes/circ09_2014/Annex1_ListOfMedicalCaseRates.pdf) | PhilHealth | ~500 rows: ICD code, description, fees (primary care only, despite the filename) | 2014, 22 pp. | None | Med (superseded) | ✓ text |
| [PhilHealth PC-2026-0012](https://www.philhealth.gov.ph/circulars/2026/PC-2026-0012.pdf) | PhilHealth | Shadow billing for the move to DRG; max 2 diagnoses per claim under case rates | 2026-07-28 | None | Context | ~ scan |
| [Philippine ICD-10 Modification, 2nd ed.](https://medbox.org/index.php/pdf/5e148832db60a2044c2d33e9) | DOH / PhilHealth / PSA | PH coding rules (2014, not the 2016 update) | May 2014 | None | High if full text found | ~ cover page only |
| DOH DC 2016-0363, "2016 ICD-10 Updates" | DOH | The PH 2016 code changes | 2016 | — | High | ✗ text not found; known only through PhilHealth citations |
| [PIDSR Manual of Procedures, 3rd ed., Vol 1](https://medbox.org/index.php/dl/5e148832db60a2044c2d3bf2) | DOH National Epidemiology Center | Notifiable diseases and case definitions | April 2014 | None seen | **High** | ✓ text (mirror); pidsr.doh.gov.ph and eb.doh.gov.ph refused (403) |
| [RA 11332 Revised IRR](https://law.upd.edu.ph/wp-content/uploads/2020/09/DOH-Revised-IRR-RA-11332.pdf) | DOH | Legal basis for the notifiable list | 2020, 31 pp. | Public law | Context | ~ scan, no text |
| [DOH-PHIC JAO 2021-0002](https://law.upd.edu.ph/wp-content/uploads/2021/06/DOH-PHIC-JAO-No-2021-002.pdf) | DOH / PhilHealth | Mandatory national health data standards | 2021-04-21, 115 pp. | Public | High | ~ scan, no text; needs OCR |
| [PHCDI / NHDR FHIR IG](https://build.fhir.org/ig/ph-ereferral-organization/ph-ereferral/index.html) | UP Manila NTHC SILab (with CSIRO) | Diagnoses ICD-10 only; lists "no LOINC for lab results" and no SNOMED CT as gaps | v0.1.0 draft, 2026-10-13 | Conflicting: "Creative Commons, no rights reserved" vs HL7 "all rights reserved" | **High** (standards) | ✓ |
| [PHCDI guide reference site](https://doh-hospital-manuals.vercel.app/docs/phcdi-fhir-guide/) | "PH Health Ref" (operator not named; unofficial) | Summary of the same IG | 2024 | None | Pointer only | ✓ |
| PH Core FHIR IG (build.fhir.org/ig/UP-Manila-SILab/ph-core) | UP Manila SILab | — | — | — | — | ✗ 404 (moved) |
| [WHO ICD-10 browser](https://icd.who.int/browse10/2019/en) | WHO | The base code list | 2019 | No ICD-10 reuse terms stated (only ICD-11 is CC BY-ND 3.0 IGO) | **High** | ✓ (license unresolved) |
| [LOINC](https://loinc.org/license/) | Regenstrief | Lab and vital codes | — | — | Out of scope? | ✗ 403 |
| [Philippine National Formulary, 8th ed., EML](https://www.philhealth.gov.ph/partners/providers/pdf/PNF-EML_11022022.pdf) | DOH Pharmaceutical Division | Generic drug names | 8th ed.; 2 MB | Not checked | Med | ~ cover only |
| [RA 8293 s.176.1](https://lawphil.net/statutes/repacts/ra1997/ra_8293_1997.html) | Congress | No copyright in government works; profit use needs agency approval, royalties possible | 1997 | Law | Licensing | ✓ |

## 3. Patient and health-worker language (words in each language)

| Source | Publisher | Language(s) | What it gives | License | Open dataset? | Status |
|---|---|---|---|---|---|---|
| [TICO-19](https://tico-19.github.io/) ([terminologies.zip](https://tico-19.github.io/data/terminologies.zip), ~0.8 MB) / [HF](https://huggingface.co/datasets/gmnlp/tico19) | TWB, CMU and partners | Tagalog (no other PH language) | ~3.07k COVID sentences + term lists | **CC0**; some English source sentences CC BY 4.0 | ✅ yes, with attribution | ✓ |
| [Tatoeba](https://tatoeba.org/en/downloads) | Community | Tagalog, Cebuano, others | Everyday sentences | CC BY 2.0 FR | ✅ yes, with credit (counts unchecked) | ~ search |
| [MedlinePlus Tagalog](https://medlineplus.gov/languages/tagalog.html) | US NLM (links ~136 partner files: CDC, FDA, ACS, Immunize.org, SF DPH…) | Tagalog | Lay disease and symptom wording | NLM's own text is public domain; **partner Tagalog files are not covered** | ⚠️ cite only, unless the file's publisher is a US federal agency | ✓ |
| [dengue_filipino](https://huggingface.co/datasets/jcblaise/dengue_filipino) | Livelo & Cheng 2018 | Filipino, Taglish | 5k informal tweets | **"unknown"** | ❌ reference only | ✓ |
| UP SLIS MeSH thesauri: [Cebuano diseases](https://tuklas.up.edu.ph/Record/UP-99796217609117162), [Waray](https://tuklas.up.edu.ph/Record/UP-99796217611761789), [Iluko anatomy](https://tuklas.up.edu.ph/Record/UP-99796217609117714), Cebuano/Hiligaynon anatomy, Kapampangan | UP Diliman theses | Cebuano, Waray, Iluko, Hiligaynon, Kapampangan | Disease, symptom, anatomy terms aligned to MeSH | Thesis; access unknown | ❌ cite only; request from UP Library | ✗ 403 |
| [NLM crowdsourced PH vocabulary](https://lhncbc.nlm.nih.gov/LHC-publications/pubs/ACrossLanguageMobileResourceforAccessingMEDLINEPubMedBasedonanOpenSourceCrowdsourcedControlledMedicalVocabularyforthePhilippines.html) | Sarmiento, Liu, Fontelo (NLM), 2012 | Filipino, Kapampangan, Bikol + more | 2,447 term translations mapped to MeSH | None stated; no download | ❌ cite only (could email authors) | ✓ |
| [Abad et al. 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4159471) | J. Community Genetics | Filipino terms | Folk causation (pasma, lihi, namamana, gaba, namaligno…) | © Springer | ❌ cite only | ✓ |
| M. L. Tan, *Usog, Kulam, Pasma* (UP Press 2008) | UP Press | Filipino + regional | Standard folk-illness reference | © | ❌ cite only | ? |
| [DLSU *Malay* paper on pasma](https://www.dlsu.edu.ph/wp-content/uploads/pdf/research/journals/malay/tomo-35/1/5-nibalvos.pdf) | DLSU | Filipino | Pasma symptoms | © | ❌ cite only | ✗ 403 |
| [UP JESCL doctor–patient discourse](https://journals.upd.edu.ph/index.php/jescl/article/download/6910/5996) | UP | Taglish | Code-switching in consultations | © | ❌ cite only | ✗ 404 |
| [Minnesota Dept of Health, Tagalog](https://www.health.mn.gov/communities/translation/tagalog.html) | MDH | Tagalog | Public-health handouts | Unknown | ? | ✗ 403 |
| Wiktionary (Category:tl:Medicine, tl:Pathology) | Community | Tagalog (no Cebuano category found) | Word entries | CC BY-SA | ⚠️ share-alike | ~ search |
| KWF + NNC nutrition translations | KWF, NNC | Hiligaynon, Bikol, Cebuano, Ilokano | Nutrition materials | — | — | ✗ not online; no KWF health glossary exists |
| ~~CebBERT (PACLIC 2024)~~ | — | Cebuano | No symptom dataset after all | — | — | dropped |

**Coverage by language:** Tagalog/Filipino **good** · Cebuano **fair** (theses + Tatoeba) · Ilocano, Hiligaynon, Waray, Kapampangan, Bikol **thin** · Taglish clinical text **none** (must come from human writers and our generator).

## Key findings (after checking)

1. **PH codes = WHO ICD-10 + PH changes.** The 2016 update (DOH DC 2016-0363) is known only through PhilHealth Circular 2017-0019 and its **Annex A** (127 pages, full case-rate list). Annex A is our best real "PH code set".
2. **LOINC is not in PH practice.** The PHCDI/NHDR guide itself lists "no LOINC" and "no SNOMED" as gaps. Supports going **ICD-10 only**.
3. **Forms are English**, except Filipino labels on the eKAS/ePresS slip. Structure comes from FPE (primary care) and CF4 + its guidelines (hospital).
4. **ICD-10 license is unresolved.** WHO states terms only for ICD-11. Release codes without WHO titles, or ask WHO.
5. **Only two language sources are clearly open:** TICO-19 (CC0) and Tatoeba (CC BY). Everything else is cite-only, so the lexicon records each term's source but the released data uses our own wording.
6. **Several scans need OCR** (CF4, Circular 2017-0019, JAO 2021-0002, RA 11332 IRR) before their text is usable.
7. **No published PH clinical abbreviation list** exists online. HPN, AGE, LBM, CAP-MR need a clinician to confirm.

## Gaps and requests
- [ ] Request UP SLIS regional-language theses from the UP Library
- [ ] Ask NTHC or an RHU contact for blank ITR, FHSIS and IMCI forms
- [ ] Find the NTP 6th edition from a working DOH host
- [ ] Email WHO (icd@who.int) about ICD-10 titles in an open dataset (optional)
- [ ] Find CC BY case reports on PubMed Central (style reference)

## Downloaded (2026-11-27)
All 12 below are in `sources/raw/` (git-ignored, 12.3 MB total; list in `sources/manifest.tsv`). Text extracted with `pdftotext -layout` into `sources/text/`. Readable as text: all except the scans (CF4 and Circular 2017-0019 have OCR layers). The PIDSR manual and Mother and Child Book have text; the case-rate lists give 4,620 (2024) and 4,688 (2017) codes → `data/codes/`.

| File | Size |
|---|---|
| 01 FPE form | 512 KB |
| 02 CF4 | 299 KB |
| 03 CF4 guidelines | 257 KB |
| 04 CF2 | 150 KB |
| 05 eKAS / ePresS | 327 KB |
| 06 Circular 2017-0019 | 207 KB |
| 07 Annex A case rates 2017 | 3.4 MB |
| 08 Annex A case rates 2024 | 1.7 MB |
| 09 PIDSR MoP 3rd ed. | 2.0 MB |
| 10 PNF / EML | 2.1 MB |
| 11 TICO-19 terminologies.zip | 829 KB (not extracted yet) |
| 12 Mother and Child Book | 528 KB |

## Download shortlist (approved and done)

| # | File | Source | Size | Why |
|---|---|---|---|---|
| 1 | FPE form, Annex G | philhealth.gov.ph | ~500 KB | Primary-care note template |
| 2 | Claim Form 4 (Feb 2020) | philhealth.gov.ph | ~290 KB | Hospital note template, symptom tick-list |
| 3 | CF4 guidelines (Oct 2020) | philhealth.gov.ph | unknown | How HPI and course are written, coded examples |
| 4 | Claim Form 2 (2018) | philhealth.gov.ph | unknown | Diagnosis and code fields |
| 5 | eKAS / ePresS, Annex H | philhealth.gov.ph | unknown | Bilingual labels |
| 6 | Circular 2017-0019 | philhealth.gov.ph | unknown (6 pp.) | The 2016 code changes |
| 7 | Annex A Medical Case Rates (2017) | philhealth.gov.ph | unknown (127 pp.) | PH code set |
| 8 | Annex A Medical Case Rates (2024) | philhealth.gov.ph | unknown | Current PH code set |
| 9 | PIDSR MoP 3rd ed. | medbox.org mirror | unknown | Notifiable diseases + case definitions |
| 10 | PNF / EML 8th ed. | philhealth.gov.ph | ~2 MB | Drug names |
| 11 | TICO-19 terminologies.zip | tico-19.github.io | ~0.8 MB | CC0 Tagalog terms |
| 12 | Mother and Child Book | jica.go.jp | unknown (40 pp.) | Maternal record structure |

Dropped from the list: NTP 6th ed. (certificate error), PH ICD-10 Modification (only a cover page available), JAO and IRR (scans; context only).

## Other sources (backup ideas)
| Area | Source | Use |
|---|---|---|
| Clinical rules | DOH IMCI chart booklet | [[IMCI Classifier]] |
| Clinical rules | DOH Clinical Practice Guidelines | Terminology, safety rows |
| Statistics | PSA, NDHS | Context |
| Open English notes | ACI-Bench (CC BY 4.0), MTSamples (license unverified) | Test-set Slice A |
| Baselines | MedQA, MedMCQA, PubMedQA | English comparison |
