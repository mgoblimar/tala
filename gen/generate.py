"""Template note generator: lexicon terms -> short PH clinical note + coded JSON.

Labels are correct by construction, following the coding rules in
docs/Slice B Writing Guide.md:
  1. diagnoses, comorbidities and relevant status are coded;
  2. symptoms explained by a diagnosis are written but not coded;
  3. negated symptoms are written ("walang lagnat") but never coded;
  4. folk illness -> UNMAPPABLE plus its symptoms.
Wording is deliberately plain; a later paraphrase step makes it natural.
This module never reads data/test/ (the frozen test set).

Usage (from the project root):
    python -I gen/generate.py --n 2000 --seed 1 --out data/train/generated_v0.jsonl
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGETS = ROOT / "data/lexicon/target_conditions.csv"
TERMS = ROOT / "data/lexicon/terms.csv"

DIAGNOSIS_GROUPS = frozenset({"PIDSR", "NTP", "common", "maternal", "child", "injury", "visit"})
CHRONIC = ("hypertension", "type 2 diabetes", "bronchial asthma", "dyslipidemia", "COPD",
           "chronic kidney disease", "ischemic heart disease", "gout", "obesity")

# Symptoms a diagnosis explains (written in the note, not coded).
SYMPTOMS_OF = {
    "dengue without warning signs": ("fever", "headache"),
    "dengue with warning signs": ("fever", "abdominal pain", "nausea and vomiting"),
    "typhoid fever": ("fever", "abdominal pain", "headache"),
    "cholera": ("nausea and vomiting",),
    "acute gastroenteritis / diarrhea": ("nausea and vomiting", "abdominal pain"),
    "leptospirosis": ("fever", "headache"),
    "measles": ("fever", "cough"),
    "chickenpox": ("fever",),
    "hand foot and mouth disease": ("fever",),
    "pertussis": ("cough",),
    "influenza-like illness": ("fever", "cough", "headache"),
    "COVID-19": ("fever", "cough", "shortness of breath"),
    "pulmonary tuberculosis (bacteriologically confirmed)": ("cough", "fever"),
    "pulmonary tuberculosis (clinically diagnosed)": ("cough", "fever"),
    "community-acquired pneumonia": ("cough", "fever", "shortness of breath"),
    "upper respiratory tract infection": ("cough", "fever"),
    "acute bronchitis": ("cough",),
    "bronchial asthma": ("shortness of breath", "cough"),
    "COPD": ("shortness of breath", "cough"),
    "acute pharyngitis": ("fever",),
    "acute tonsillitis": ("fever",),
    "acute sinusitis": ("headache",),
    "hypertension": ("headache", "dizziness"),
    "ischemic heart disease": ("chest pain", "shortness of breath"),
    "heart failure": ("shortness of breath",),
    "stroke": ("dizziness", "headache"),
    "gastritis": ("abdominal pain", "nausea and vomiting"),
    "GERD": ("chest pain",),
    "peptic ulcer disease": ("abdominal pain",),
    "acute appendicitis": ("abdominal pain", "fever", "nausea and vomiting"),
    "urinary tract infection": ("fever", "abdominal pain"),
    "anemia": ("dizziness",),
    "iron deficiency anemia": ("dizziness",),
    "pre-eclampsia": ("headache",),
    "dehydration": ("nausea and vomiting",),
    "febrile seizure": ("fever",),
    # v2 additions (2026-11-28)
    "ankle sprain": ("joint pain",),
    "wrist sprain": ("joint pain",),
    "concussion": ("headache", "dizziness"),
    "sciatica": ("numbness",),
    "lumbar disc herniation": ("numbness",),
    "knee osteoarthritis": ("joint pain",),
    "rheumatoid arthritis": ("joint pain",),
    "myalgia": ("body weakness / fatigue",),
    "carpal tunnel syndrome": ("numbness",),
    "atopic dermatitis / eczema": ("itchiness", "rash"),
    "contact dermatitis": ("itchiness", "rash"),
    "urticaria / hives": ("itchiness", "rash"),
    "psoriasis": ("rash", "itchiness"),
    "scabies": ("itchiness", "rash"),
    "hypothyroidism": ("body weakness / fatigue",),
    "hyperthyroidism": ("palpitations", "weight loss", "tremor"),
    "diabetic neuropathy": ("numbness",),
    "migraine": ("headache", "nausea and vomiting"),
    "tension-type headache": ("headache",),
    "peripheral neuropathy": ("numbness",),
    "benign paroxysmal positional vertigo": ("dizziness", "nausea and vomiting"),
    "atrial fibrillation": ("palpitations",),
    "varicose veins": ("swelling of legs",),
    "constipation": ("abdominal pain",),
    "irritable bowel syndrome": ("abdominal pain",),
    "gallstones": ("abdominal pain", "nausea and vomiting"),
    "kidney stone": ("abdominal pain",),
    "vaginitis": ("itchiness",),
    "dysmenorrhea": ("abdominal pain",),
    "insomnia": ("body weakness / fatigue",),
}
# v2: symptoms v1 conditions also explain, now that these symptoms exist.
for _name, _extra in {"pulmonary tuberculosis (bacteriologically confirmed)": ("weight loss",),
                      "pulmonary tuberculosis (clinically diagnosed)": ("weight loss",),
                      "anemia": ("body weakness / fatigue",),
                      "iron deficiency anemia": ("body weakness / fatigue",),
                      "heart failure": ("swelling of legs",)}.items():
    SYMPTOMS_OF[_name] = SYMPTOMS_OF[_name] + _extra

# Symptoms people usually report with each folk illness (coded, since no diagnosis explains them).
FOLK_SYMPTOMS = {
    # Pasma is classically described with trembling and numb hands (Tan 2008).
    "pasma": ("headache", "dizziness", "abdominal pain", "numbness", "tremor"),
    "binat": ("fever", "headache", "dizziness"),
    "usog": ("fever", "abdominal pain", "nausea and vomiting"),
}

PHRASES = {
    "en": {"cc": "CC: {items} x{n} days.", "neg": "No {item}.", "known": "Known {item}.",
           "folk": "Patient believes it is {item}.", "imp": "Imp: {items}",
           "workup": "Imp: for work-up", "and": " and "},
    "taglish": {"cc": "CC: {items} x{n} days.", "neg": "Walang {item}.", "known": "Known {item}.",
                "folk": "{item} daw.", "imp": "Imp: {items}", "workup": "Imp: for work-up",
                "and": " at "},
    "tl": {"cc": "{items}, {n} araw na.", "neg": "Walang {item}.", "known": "May {item}.",
           "folk": "{item} daw.", "imp": "Imp: {items}", "workup": "Imp: obserbahan muna",
           "and": " at "},
    "ceb": {"cc": "{items} sulod sa {n} ka adlaw.", "neg": "Walay {item}.",
            "known": "Naa siyay {item}.", "folk": "{item} kuno.", "imp": "Imp: {items}",
            "workup": "Imp: for work-up", "and": " ug "},
}
# Which lexicon languages a note language draws lay terms from, in order.
LAY_SOURCES = {"en": (), "taglish": ("taglish", "tl"), "tl": ("tl",), "ceb": ("ceb",)}
LANGUAGE_WEIGHTS = {"taglish": 0.4, "tl": 0.3, "en": 0.2, "ceb": 0.1}
KIND_WEIGHTS = {"diagnosis": 0.7, "symptoms": 0.15, "folk": 0.15}
MAX_DAYS = 7

# Opening line with age and sex, as charts usually start.
PATIENT_LINE = {
    "en": "{age} y/o {sex}.",
    "taglish": "{age} y/o {sex}.",
    "tl": "{age} taong gulang, {sex_word}.",
    "ceb": "{age} anyos, {sex_word}.",
}
SEX_WORDS = {"tl": {"M": "lalaki", "F": "babae"}, "ceb": {"M": "lalaki", "F": "babaye"}}
AGE_RANGES = {"child": (1, 12), "maternal": (16, 42), "injury": (5, 75), "default": (18, 80)}
FOLK_AGE_RANGES = {"usog": (0, 4)}  # usog is said to affect babies and small children
# Conditions tied to one sex or an age band.
SEX_OF = {"benign prostatic hyperplasia": "M", "dysmenorrhea": "F", "vaginitis": "F"}
CONCEPT_AGE_RANGES = {
    "benign prostatic hyperplasia": (50, 85), "osteoporosis": (50, 85),
    "knee osteoarthritis": (45, 85), "dysmenorrhea": (13, 35), "acne": (13, 30),
    "prediabetes": (30, 75), "diabetic neuropathy": (40, 80), "atrial fibrillation": (50, 85),
}
PATIENT_LINE_RATE = 0.7


@dataclass(frozen=True)
class Concept:
    name: str
    code: str
    group: str
    terms: dict  # language -> kind -> list of terms


def load_concepts(targets: Path = TARGETS, terms: Path = TERMS) -> dict[str, Concept]:
    with open(terms, encoding="utf-8-sig", newline="") as handle:
        term_rows = list(csv.DictReader(handle))
    by_concept: dict[str, dict] = {}
    for row in term_rows:
        langs = by_concept.setdefault(row["concept"], {})
        langs.setdefault(row["language"], {}).setdefault(row["kind"], []).append(row["term"])
    with open(targets, encoding="utf-8-sig", newline="") as handle:
        return {row["concept"]: Concept(row["concept"], row["icd10"], row["group"],
                                        by_concept.get(row["concept"], {}))
                for row in csv.DictReader(handle)}


def _pick(rng: random.Random, options: list[str]) -> str:
    return options[rng.randrange(len(options))]


def _formal_term(rng: random.Random, concept: Concept) -> str:
    english = concept.terms.get("en", {})
    options = english.get("name", []) + english.get("abbrev", [])
    return _pick(rng, options) if options else concept.name


def _lay_term(rng: random.Random, concept: Concept, language: str) -> str:
    for source in LAY_SOURCES[language]:
        lay = concept.terms.get(source, {}).get("lay", [])
        if lay:
            return _pick(rng, lay)
    return _formal_term(rng, concept)


def _symptom_term(concept: Concept, language: str) -> str:
    """First listed lay term (listed as a noun) so negations read well."""
    for source in LAY_SOURCES[language]:
        lay = concept.terms.get(source, {}).get("lay", [])
        if lay:
            return lay[0]
    return concept.terms.get("en", {}).get("name", [concept.name])[0]


def _folk_term(rng: random.Random, concept: Concept) -> str:
    options = [t for kinds in concept.terms.values() for t in kinds.get("folk", [])]
    return _pick(rng, options) if options else concept.name


def _finding(mention: str, code: str) -> dict:
    return {"mention": mention, "icd10": code}


def build_note(rng: random.Random, concepts: dict[str, Concept], *, kind: str, language: str,
               diagnoses=(), symptoms=(), negated=(), comorbid=(), status=(),
               folk: str | None = None, patient: tuple[int, str] | None = None) -> dict:
    """Render one note and its findings. Callers choose the concepts."""
    words = PHRASES[language]
    lines, findings = [], []
    if patient:
        age, sex = patient
        sex_word = SEX_WORDS.get(language, {}).get(sex, sex)
        lines.append(PATIENT_LINE[language].format(age=age, sex=sex, sex_word=sex_word))

    if kind == "diagnosis":
        shown = [s for d in diagnoses for s in SYMPTOMS_OF.get(d, ())
                 if s in concepts and s not in negated]
        symptoms = list(dict.fromkeys(shown))[:2]
    symptom_terms = [_symptom_term(concepts[s], language) for s in symptoms]

    if kind == "folk":
        mention = _folk_term(rng, concepts[folk])
        lines.append(words["folk"].format(item=mention[0].upper() + mention[1:]))
        findings.append(_finding(mention, "UNMAPPABLE"))
    if symptom_terms:
        lines.append(words["cc"].format(items=words["and"].join(symptom_terms),
                                        n=rng.randint(1, MAX_DAYS)))
    negated_terms = [_symptom_term(concepts[name], language) for name in negated]
    for term in negated_terms:
        lines.append(words["neg"].format(item=term))
    if kind in ("symptoms", "folk"):
        findings += [_finding(t, concepts[s].code) for s, t in zip(symptoms, symptom_terms)]

    for name in comorbid:
        term = _lay_term(rng, concepts[name], language) if rng.random() < 0.5 \
            else _formal_term(rng, concepts[name])
        lines.append(words["known"].format(item=term))
        findings.append(_finding(term, concepts[name].code))
    for name in status:
        term = _lay_term(rng, concepts[name], language)
        lines.append(term[0].upper() + term[1:] + ".")
        findings.append(_finding(term, concepts[name].code))

    if kind == "diagnosis":
        dx_terms = [_formal_term(rng, concepts[d]) for d in diagnoses]
        lines.append(words["imp"].format(items="; ".join(dx_terms)))
        findings += [_finding(t, concepts[d].code) for d, t in zip(diagnoses, dx_terms)]
    elif kind == "symptoms":
        lines.append(words["workup"])
    text = " ".join(_capitalize(line) for line in lines)
    # A mention that opens a sentence was capitalized in the text; keep it verbatim.
    findings = [f if f["mention"] in text else {**f, "mention": _capitalize(f["mention"])}
                for f in findings]
    return {"text": text, "findings": findings, "negated_terms": negated_terms}


def _capitalize(text: str) -> str:
    return text[0].upper() + text[1:] if text else text


def choose_patient(rng: random.Random, group: str, folk: str | None = None,
                   concept: str | None = None) -> tuple[int, str]:
    """Plausible age and sex for the note's main condition."""
    low, high = (FOLK_AGE_RANGES.get(folk or "")
                 or CONCEPT_AGE_RANGES.get(concept or "")
                 or AGE_RANGES.get(group, AGE_RANGES["default"]))
    sex = SEX_OF.get(concept or "") or ("F" if group == "maternal" else rng.choice("MF"))
    return rng.randint(max(low, 1), high), sex


def _weighted(rng: random.Random, weights: dict[str, float]) -> str:
    return rng.choices(list(weights), weights=list(weights.values()))[0]


def _sample_note(rng: random.Random, concepts: dict[str, Concept]) -> tuple[dict, dict]:
    groups: dict[str, list[str]] = {}
    for concept in concepts.values():
        groups.setdefault(concept.group, []).append(concept.name)
    diagnoses_pool = [c.name for c in concepts.values() if c.group in DIAGNOSIS_GROUPS]
    symptom_pool = groups.get("symptom", [])

    kind = _weighted(rng, KIND_WEIGHTS)
    language = _weighted(rng, LANGUAGE_WEIGHTS)
    choice: dict = {"kind": kind, "language": language}
    if kind == "diagnosis":
        # One main diagnosis; any second condition comes in as a chronic comorbidity.
        choice["diagnoses"] = rng.sample([d for d in diagnoses_pool if d not in CHRONIC]
                                         or diagnoses_pool, 1)
        chronic = [c for c in CHRONIC if c in concepts and c not in choice["diagnoses"]]
        choice["comorbid"] = rng.sample(chronic, 1) if rng.random() < 0.35 else []
        explained = {s for d in choice["diagnoses"] + choice["comorbid"]
                     for s in SYMPTOMS_OF.get(d, ())}
        free = [s for s in symptom_pool if s not in explained]
    else:
        pool = symptom_pool
        if kind == "folk":
            choice["folk"] = _pick(rng, groups.get("folk", []))
            pool = [s for s in FOLK_SYMPTOMS.get(choice["folk"], ()) if s in concepts] or pool
        choice["symptoms"] = rng.sample(pool, min(len(pool), rng.randint(1, 2)))
        free = [s for s in symptom_pool if s not in choice["symptoms"]]
    choice["negated"] = rng.sample(free, 1) if free and rng.random() < 0.4 else []
    choice["status"] = rng.sample(groups.get("status", []), 1) \
        if groups.get("status") and rng.random() < 0.15 else []
    main = choice["diagnoses"][0] if kind == "diagnosis" else None
    if main in SEX_OF or rng.random() < PATIENT_LINE_RATE:
        group = concepts[main].group if main else "default"
        choice["patient"] = choose_patient(rng, group, choice.get("folk"), main)
        if choice["patient"][0] < 15:
            choice["status"] = []    # no smoking/drinking status for children
            choice["comorbid"] = []  # no adult chronic diseases in children
    return build_note(rng, concepts, **choice), choice


def generate(concepts: dict[str, Concept], n: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for index in range(n):
        note, choice = _sample_note(rng, concepts)
        rows.append({
            "id": f"g{seed}-{index:05d}",
            "note": note["text"],
            "completion": json.dumps({"findings": note["findings"]}, ensure_ascii=False),
            "negated_terms": note["negated_terms"],
            "language": choice["language"],
            "kind": choice["kind"],
            "concepts": concepts_used(choice),
        })
    return rows


def concepts_used(choice: dict) -> list[str]:
    """Every concept a note mentions (coded or not), for filtering by lexicon batch."""
    names = [n for key in ("diagnoses", "symptoms", "negated", "comorbid", "status")
             for n in choice.get(key, ())]
    if choice.get("folk"):
        names.append(choice["folk"])
    if choice["kind"] == "diagnosis":  # explained symptoms are written too
        names += [s for d in choice["diagnoses"] for s in SYMPTOMS_OF.get(d, ())]
    return sorted(set(names))


def batch_concepts(batch: str, targets: Path = TARGETS) -> frozenset[str]:
    """Names of the concepts added in one lexicon batch (e.g. "v2")."""
    with open(targets, encoding="utf-8-sig", newline="") as handle:
        return frozenset(r["concept"] for r in csv.DictReader(handle) if r.get("batch") == batch)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, default=20)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--out", type=Path, default=None, help="jsonl path; prints if omitted")
    args = parser.parse_args(argv)
    if args.n < 1:
        parser.error("--n must be 1 or more")
    rows = generate(load_concepts(), args.n, args.seed)
    if args.out is None:
        for row in rows:
            print(f"[{row['language']}/{row['kind']}] {row['note']}\n    -> {row['completion']}")
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(rows)} rows -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main(sys.argv[1:]))
