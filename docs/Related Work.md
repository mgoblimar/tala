---
tags: [reference, related-work]
updated: 2026-11-27
---

# Related Work

Back to [[00 Home]] · Context from [[Talk Notes - NTHC UP Manila]]

> [!warning] From search summaries
> Figures below come from search-result summaries, not full papers. Open and verify each before citing in the model card.

## SNOMED CT concept normalization
| Work | What | Takeaway |
|---|---|---|
| [SNOMED CT Entity Linking Challenge](https://arxiv.org/pdf/2405.16115) (SNOBERT) | Link spans in MIMIC-IV notes to SNOMED; BERT candidate selection + matching | Two-stage beats one-shot |
| [SNO-PI](https://arxiv.org/pdf/2610.26425) | Label-scarce linking: 272 notes cover ~6,600 of ~219,000 concepts | Most concepts have no examples; lean on terminology |
| [Univ. of Udine pipeline](https://air.uniud.it/retrieve/1970887a-0d65-4017-b843-b2c2b86430da/SHTI-336-SHTI260307.pdf) | Retrieve candidates, fine-tuned **Mistral 7B** picks | Same model family is on Adaption |
| [snomed-mapper-qwen25-7b](https://huggingface.co/AmareshHebbar/snomed-mapper-qwen25-7b) | Community fine-tune on Hugging Face | Published with a licensing caveat in its card |
| [MedCT](https://arxiv.org/html/2501.06465v3), [generative normalization](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11908301/) | Terminology graph; normalization via generation | Retrieval + LLM beats LLM alone |
| Korean hospitals (from the NTHC talk) | AI lists top-5 SNOMED matches; coder picks | Up to 98.7% right concept in top 5; ~75% less mapping time |

## ICD-10 coding with fine-tuned models
| Work | What | Takeaway |
|---|---|---|
| [Yuan et al., EMNLP 2025](https://arxiv.org/abs/2510.07629v1) | Outpatient ICD-10-CM benchmark; prompting, small fine-tunes, verification | Hierarchy-based **verification** is the most reliable gain |
| [Lenz et al.](https://www.arxiv.org/pdf/2510.13624) | 8 open models fine-tuned on ~518k German ICD-10/ICD-O pairs | Partial match ~31–74% → 73–83%; small models catch up |
| [Code–description fine-tuning](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12045799/) | ~74k ICD-10 pairs; incl. Llama-3.2-1B | 97% on synthetic tests, **69% on real notes** |
| [Reasoning LLM benchmark](https://arxiv.org/html/2507.03001v1) | Hierarchical ICD-10 from discharge summaries | Accuracy drops with code specificity |
| [Model selection + sampling](https://arxiv.org/pdf/2509.18846v1) | LLM-as-judge for base model choice | Useful for comparing Gemma vs Llama |

## Filipino clinical NLP
| Work | What | Takeaway |
|---|---|---|
| [Forgotten Words, BioNLP 2026](https://aclanthology.org/2026.bionlp-1.83/) ([preprint](https://arxiv.org/pdf/2605.26007)) | Dementia detection, 4,000 parallel Filipino/English transcripts | English model F1 0.455 on Filipino → ~0.97 with bilingual fine-tuning |
| calamanCy (Miranda, NLP-OSS 2023) | Open-source Tagalog NLP toolkit; used by NTHC AI-PDC | Possible preprocessing / tagging tool |
| [Non-English clinical NLP review](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5877394/) | Survey | Background |

## LLMs and IMCI / community health workers
| Work | What | Takeaway |
|---|---|---|
| [Tanzania IMCI chatbot](https://gcgh.grandchallenges.org/grant/improving-use-integrated-management-childhood-illness-protocols-tanzania) | Gates-funded, ChatGPT-4 | Large closed model, not offline |
| [Rwanda CHW LLM protocol](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12519661/) | Prospective study of LLM decision support | Evidence still emerging |
| [IyàwóBench](https://arxiv.org/pdf/2605.23465) | LLM triage of febrile illness, Nigerian primary care | Benchmark design reference |
| [Nigeria IMCI CDS](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11337650/) | Rule-based decision support on 42 IMCI data points | Rules work; no LLM |

## Our gap
No published small, open, fine-tuned model for **Filipino-language** clinical coding or IMCI triage found. Our angle: offline-sized, Tagalog/Taglish/Cebuano, built on references, human-approved.

## Techniques to borrow
- Coder: train on term–code pairs; output **top-k candidates**; score top-1 and top-5; optional hierarchy verification.
- IMCI: generate cases from chart rules; report per-age-band and per-language scores.
- Both: datasheet + per-group results (STANDING Together, via the NTHC talk).
