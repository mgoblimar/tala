---
tags: [reference, talk]
source: UP Manila NIH National Telehealth Center (NTHC) talk, slide photos and livestream screenshots
updated: 2026-11-27
---

# Talk Notes — NTHC UP Manila

Back to [[00 Home]] · Shaped [[Taglish to ICD-10 Coder]] · See also [[Related Work]]

**Thesis:** AI in public health only works when it has standard references to look up. Standards first; then AI has something to count, learn from and look up. AI drafts, experts approve.

## 1 · Why AI needs references

**AI in public health today**
- Literature promises: surveillance, disease forecasting, risk prediction, epidemic modeling, spatial modeling, misinformation control.
- Reality from their review: **5,400** records screened → **155** read in full → **8 AI systems in actual use**.

**When AI looks it up — 9 Korean hospitals**
1. A local hospital term comes in (e.g., a local diagnosis name).
2. AI searches SNOMED CT and lists its **5 best matches**.
3. A coding expert picks the right code from the 5.

Results: up to **98.7%** right concept in the top 5 · about **75%** less time to map terms · up to **90%** less manual work · **83%** fewer duplicate codes.

> [!tip] Design lesson
> Retrieve candidates + human picks. This is the same pattern as the strongest systems in [[Related Work]]. A coder can be scored on **top-k accuracy**, not just exact match.

## 2 · Words AI does not know

**Lost in translation:** Aling Nena's breakfast, "Kanin, tuyo, tapos 3-in-1 coffee." The AI asks: which tuyo, how much kanin, which 3-in-1 and how many cups?
- Tagalog is low-resource: few AI tools and datasets (Miranda, 2023).
- Answers change by language: same question, different answers (Schlicht et al., 2025).
- The PH has the Food Exchange List (FEL) and PhilFCT, but machines could not read them.

**Built overseas, tested locally** — UK-built COVID-19 screening model, AUROC (0.5 = coin toss):

| Setting | AUROC |
|---|---|
| UK hospitals, where it was built | 0.76–0.82 |
| Vietnam hospital 1, used as is | 0.58 |
| Vietnam hospital 2, used as is | 0.52 |
| Vietnam hospital 1, fine-tuned with local data | 0.71 |
| Vietnam hospital 2, fine-tuned with local data | 0.65 |

Fine-tuning with local data helped — the core argument for this project.

## 3 · Why our data does not add up

**Same patient, different records:** Facility A "smoker: Y", Facility B "Naninigarilyo: Oo", national policies as rules in a scanned PDF → "How many smokers with diabetes?" We cannot say for sure yet.
- Without shared standards: US states reported COVID-19 counts that could not be compared (US GAO, 2022).
- With shared standards: a city hub merged hospital and lab data and filled the gaps (Hota et al., 2022).

**Read it, or count it?** Free text: we can read it, we cannot count it. Standard code: we can read it, and Aling Nena is counted.

## 4 · NTHC's part in the AI ecosystem

| Level | Meaning | NTHC work |
|---|---|---|
| Foundational | Systems can connect and send data | Authoritative registries, HIEs, national architecture |
| Structural | Data comes in one format | PH Core, Yakap and eReferral FHIR guides |
| Semantic | Data means the same thing everywhere | SNOMED CT National Release Center, terminology server |
| Organizational | Shared rules, governance, trust | Connectathons, conformance testing, policy support to DOH and PhilHealth |

**Foundational — registries:** Who (client registry, one ID) · Where (facility registry) · By whom (health worker registry) · With what (product catalogue, medicines) · When/what happened (shared health record). Connected through HIEs and one national architecture.

**Structural — form to FHIR:** a smoking-status checkbox becomes a FHIR `Observation` with LOINC `72166-2` (Tobacco smoking status) and SNOMED CT `77176002` (Smoker). AI drafts the mappings; experts approve each one.

**Semantic — one meaning:** "HPN", "High blood", "Altapresyon" → SNOMED CT `38341003` (Hypertensive disorder, systemic arterial). Any system can ask the terminology server "What is the code for HPN?"

**Organizational:** Connectathons (developers test real exchange), conformance testing (EMRs checked against PH Core), policy support (DOH and PhilHealth standards and governance).

## AI-PDC (in the clinic)

AI-assisted precision dietary counselling, built on references. Architecture slide, as far as it is readable:

| Objective | Component | Role |
|---|---|---|
| 0 | EMR / PHR (web and mobile app, SMART forms) | Where data is entered |
| 1 | Reference database (terminology server) | Food tables, code lists |
| — | NLP (calamanCy) | Reads Taglish meal logs |
| 2 | Inference engine | Uses Philippine dietary reference intakes and a food–drug interaction database |
| 3 | Precision nutrition intake analysis | Computes what was eaten |
| — | Meal recommendation | Drafts a plan |
| 4 | Feedback loop | Registered nutritionist-dietitian (RND) and MD review |
| 5 | Patient inputs | Height, weight, BMI |

The small labels in the middle of the diagram are unreadable in the photos; this table is a best reading.

References: **1,542** foods (Food Composition Table) · **865** foods (Food Exchange List) · **929** Filipino recipes (with site consent). An AI diff tool checked 11 of 17 FCT chapters; people checked every flag.

**Workflow (HAIN — Human-Approved Intelligent Nutrition app):** Aling Nena logs meals → AI reads and checks (calamanCy, FEL, FCT, recipes, PDRI) → dietitian approves or edits → she gets an approved plan.

**calamanCy:** open-source Filipino NLP toolkit (Miranda, NLP-OSS 2023) that splits Tagalog into words and tags them. AI-PDC uses it to pick foods and drinks out of Taglish logs ("Tuyo" FOOD, "sinangag" FOOD, "tapos" link word, "kape na 3-in-1" DRINK). Every Taglish meal log collected helps it learn local food words.

## 5 · A peek at the future — the NHDR

National Health Data Repository, required under the UHC Act. Today records stay inside each facility; future is one national layer and one repository; then clean data for public health research and AI. (Architecture shown as a PhilHealth future-state draft.)

1. **Connect:** facility EHRs and HIEs → national interoperability layer (speaks FHIR; checks data, controls access, links records, routes data) → national registries (shared health record, facility, client, health worker).
2. **Share references:** terminology service (SNOMED CT, LOINC, ICD-10, ICD-11) and PSA codes (PSGC places, PSOC occupations). The interoperability layer checks codes as data arrives; Yakap and claims use the same codes; the NHDR cleans data against them. This is where NTHC supports DOH and PhilHealth.
3. **Store, clean, analyze:** raw FHIR data → warehouse (clean, standardize, dedupe) → analysis-ready (SQL on FHIR, open data) → public health AI (surveillance, forecasting, research).

**The data engine AI needs:** shared references · one format (FHIR) · one national store (NHDR) · shared rules (governance, privacy, documentation). One piece is not enough.

**Shared rules: know your data**
- **If you build a dataset:** write down what is in it, who is missing, and its limits.
- **If you use a dataset:** check how the AI performs for each group, and report the limits.
- This applies to references too: food tables, code lists, registries, NHDR datasets. Technologies built from them "will inherit their limitations and assumptions."
- Source: **STANDING Together** — 29 recommendations, 350+ contributors, 58 countries.

> [!important] Apply to our model card
> - Datasheet: what the dataset contains, how it was generated, which languages/ages/conditions are missing, known limits (synthetic, chart edition).
> - Report scores **per group** (language, age band, condition), not just overall. The [[Baseline Probe]] already breaks down by language.

## Takeaways
1. AI is only as good as what it can look up.
2. Global AI does not know our words, our food or our context.
3. Without shared standards, Aling Nena looks different in every facility, and the country cannot count her.
4. NTHC helps build the data ecosystem at four levels, with AI support.
5. The NHDR, required under the UHC Act, is coming: a national data engine where public health AI can work.

## What this means for our project
- Our models are **built on references**: the IMCI chart or ICD-10 is the ground truth the dataset is generated from. That matches the talk's thesis, not against it.
- **Human-in-the-loop framing:** the model drafts (a classification or top-k codes); a health worker or coder approves.
- **Fine-tuning on local language** is exactly the "built overseas, tested locally" fix.
- ICD-10 sits in the national terminology service next to SNOMED CT, so an ICD-10 coder fits Step 2 of the NHDR.
