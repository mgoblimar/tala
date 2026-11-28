"""Tests for the note generator: labels must follow the coding rules by construction.

Run from the project root:
    python -m unittest discover -s gen -t .
"""

import json
import random
import unittest
from pathlib import Path

from coder.output import parse_findings
from gen.generate import Concept, build_note, choose_patient, generate, load_concepts
from gen.reword import build_reword_prompt, validate_reword
from gen.dataset import dedupe, drop_test_leaks, normalize_note, to_instruction_row

ROOT = Path(__file__).resolve().parent.parent


def _concepts() -> dict[str, Concept]:
    def concept(name, code, group, lay=None):
        by_lang = {"en": {"name": [name]}}
        if lay:
            by_lang["tl"] = {"lay": [lay]}
        return Concept(name=name, code=code, group=group, terms=by_lang)

    return {
        "fever": concept("fever", "R50.9", "symptom", "lagnat"),
        "cough": concept("cough", "R05", "symptom", "ubo"),
        "headache": concept("headache", "R51", "symptom", "sakit ng ulo"),
        "community-acquired pneumonia": concept("community-acquired pneumonia", "J18.9", "common"),
        "hypertension": concept("hypertension", "I10", "common", "alta presyon"),
        "tobacco use / smoker": concept("tobacco use / smoker", "F17.2", "status", "naninigarilyo"),
        "pasma": concept("pasma", "UNMAPPABLE", "folk"),
    }


class BuildNoteTests(unittest.TestCase):
    def test_symptoms_explained_by_diagnosis_are_not_coded(self):
        concepts = _concepts()
        note = build_note(random.Random(1), concepts, kind="diagnosis", language="taglish",
                          diagnoses=["community-acquired pneumonia"], negated=[])
        codes = [f["icd10"] for f in note["findings"]]
        self.assertEqual(codes, ["J18.9"])
        self.assertIn("pneumonia", note["text"].lower())

    def test_negated_symptom_appears_in_text_but_not_in_findings(self):
        concepts = _concepts()
        note = build_note(random.Random(2), concepts, kind="symptoms", language="tl",
                          symptoms=["cough"], negated=["fever"])
        self.assertIn("walang lagnat", note["text"].lower())
        self.assertEqual([f["icd10"] for f in note["findings"]], ["R05"])

    def test_folk_illness_is_unmappable_plus_its_symptoms(self):
        concepts = _concepts()
        note = build_note(random.Random(3), concepts, kind="folk", language="tl",
                          folk="pasma", symptoms=["headache"], negated=[])
        codes = sorted(f["icd10"] for f in note["findings"])
        self.assertEqual(codes, ["R51", "UNMAPPABLE"])
        self.assertIn("pasma", note["text"].lower())

    def test_status_and_comorbidity_are_coded(self):
        concepts = _concepts()
        note = build_note(random.Random(4), concepts, kind="diagnosis", language="en",
                          diagnoses=["community-acquired pneumonia"], comorbid=["hypertension"],
                          status=["tobacco use / smoker"], negated=[])
        self.assertEqual(sorted(f["icd10"] for f in note["findings"]), ["F17.2", "I10", "J18.9"])

    def test_every_mention_appears_in_the_note(self):
        concepts = _concepts()
        note = build_note(random.Random(5), concepts, kind="diagnosis", language="taglish",
                          diagnoses=["community-acquired pneumonia"], comorbid=["hypertension"],
                          negated=["headache"])
        for finding in note["findings"]:
            self.assertIn(finding["mention"], note["text"])


class GenerateTests(unittest.TestCase):
    def test_real_lexicon_rows_parse_and_are_deterministic(self):
        concepts = load_concepts(ROOT / "data/lexicon/target_conditions.csv",
                                 ROOT / "data/lexicon/terms.csv")
        first = generate(concepts, n=40, seed=7)
        again = generate(concepts, n=40, seed=7)
        self.assertEqual(first, again)
        self.assertEqual(len({row["id"] for row in first}), 40)
        for row in first:
            codes, error = parse_findings(row["completion"])
            self.assertIsNone(error, row)
            self.assertEqual(codes, [f["icd10"] for f in json.loads(row["completion"])["findings"]])
            self.assertTrue(codes, row)


class InvariantTests(unittest.TestCase):
    """Property checks over many generated rows on the real lexicon."""

    def test_labels_follow_the_coding_rules(self):
        from gen.generate import SYMPTOMS_OF

        concepts = load_concepts(ROOT / "data/lexicon/target_conditions.csv",
                                 ROOT / "data/lexicon/terms.csv")
        self.assertTrue(set(SYMPTOMS_OF) <= set(concepts))
        for row in generate(concepts, n=600, seed=11):
            findings = json.loads(row["completion"])["findings"]
            codes = [f["icd10"] for f in findings]
            self.assertEqual(len(codes), len(set(codes)), row)
            for finding in findings:
                self.assertIn(finding["mention"], row["note"], row)
            folk = "UNMAPPABLE" in codes
            self.assertEqual(folk, row["kind"] == "folk", row)
            symptom_codes = {c.code for c in concepts.values() if c.group == "symptom"}
            if row["kind"] == "diagnosis":
                self.assertFalse(symptom_codes & set(codes), row)
            else:
                self.assertTrue(symptom_codes & set(codes), row)

    def test_terms_are_unique_across_concepts(self):
        import csv

        seen = {}
        with open(ROOT / "data/lexicon/terms.csv", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                key = (row["term"].lower(), row["language"])
                self.assertEqual(seen.setdefault(key, row["concept"]), row["concept"], key)


class RewordValidatorTests(unittest.TestCase):
    ROW = {
        "note": "CC: ubo x3 days. Walang lagnat. Imp: CAP",
        "completion": json.dumps({"findings": [{"mention": "CAP", "icd10": "J18.9"}]}),
        "negated_terms": ["lagnat"],
        "language": "taglish",
    }
    OTHER_TERMS = {"hika": "bronchial asthma", "lagnat": "fever", "ubo": "cough", "cap": "pneumonia"}

    def test_good_rewrite_passes_and_keeps_completion(self):
        new = "3 araw nang inuubo, walang lagnat. Imp: CAP"
        result = validate_reword(self.ROW, new, self.OTHER_TERMS)
        self.assertEqual(result["problems"], [])
        self.assertEqual(result["row"]["note"], new)
        self.assertEqual(result["row"]["completion"], self.ROW["completion"])

    def test_missing_coded_term_is_rejected(self):
        result = validate_reword(self.ROW, "Inuubo, walang lagnat. Imp: pneumonia", self.OTHER_TERMS)
        self.assertTrue(any("CAP" in p for p in result["problems"]))

    def test_dropped_negation_is_rejected(self):
        result = validate_reword(self.ROW, "Inuubo at may lagnat. Imp: CAP", self.OTHER_TERMS)
        self.assertTrue(any("negation" in p for p in result["problems"]))

    def test_new_condition_is_rejected(self):
        result = validate_reword(self.ROW, "Inuubo, walang lagnat, may hika. Imp: CAP",
                                 self.OTHER_TERMS)
        self.assertTrue(any("hika" in p for p in result["problems"]))

    def test_mention_case_follows_the_new_text(self):
        row = {**self.ROW, "completion": json.dumps(
            {"findings": [{"mention": "lagnat", "icd10": "R50.9"}]}), "negated_terms": []}
        result = validate_reword(row, "Lagnat, 3 araw na.", self.OTHER_TERMS)
        self.assertEqual(result["problems"], [])
        self.assertIn('"Lagnat"', result["row"]["completion"])

    def test_prompt_lists_terms_to_keep(self):
        prompt = build_reword_prompt(self.ROW)
        self.assertIn("CAP", prompt)
        self.assertIn("walang lagnat", prompt.lower())


class PatientLineTests(unittest.TestCase):
    def test_patient_line_opens_the_note_in_each_language(self):
        concepts = _concepts()
        cases = {"en": "45 y/o M.", "taglish": "45 y/o M.", "tl": "45 taong gulang, lalaki."}
        for language, expected in cases.items():
            note = build_note(random.Random(1), concepts, kind="symptoms", language=language,
                              symptoms=["cough"], negated=[], patient=(45, "M"))
            self.assertTrue(note["text"].startswith(expected), note["text"])

    def test_maternal_patients_are_adult_women_and_children_are_young(self):
        rng = random.Random(3)
        for _ in range(200):
            age, sex = choose_patient(rng, "maternal")
            self.assertEqual(sex, "F")
            self.assertTrue(15 <= age <= 45)
            age, _ = choose_patient(rng, "child")
            self.assertTrue(age <= 12)


class RewordGuardrailTests(unittest.TestCase):
    ROW = RewordValidatorTests.ROW
    LEX = RewordValidatorTests.OTHER_TERMS

    def test_new_symptom_is_allowed_when_negated(self):
        result = validate_reword(self.ROW, "Inuubo x3 days. Walang lagnat, walang hika. Imp: CAP",
                                 self.LEX)
        self.assertEqual(result["problems"], [])

    def test_chatbot_phrases_are_rejected(self):
        for text in ("Pasensya na. Inuubo, walang lagnat. Imp: CAP",
                     "Sure! Here is the note: Inuubo, walang lagnat. Imp: CAP"):
            result = validate_reword(self.ROW, text, self.LEX)
            self.assertTrue(any("chatbot" in p for p in result["problems"]), text)

    def test_invented_numbers_are_rejected(self):
        for text in ("40 y/o M. Inuubo x3 days, walang lagnat. Imp: CAP",
                     "Inuubo x5 days, walang lagnat. Imp: CAP"):
            result = validate_reword(self.ROW, text, self.LEX)
            self.assertTrue(any("number" in p for p in result["problems"]), text)

    def test_markdown_bold_is_stripped(self):
        result = validate_reword(self.ROW, "Inuubo, walang lagnat. Imp: **CAP**", self.LEX)
        self.assertEqual(result["problems"], [])
        self.assertNotIn("*", result["row"]["note"])


class DatasetTests(unittest.TestCase):
    def _row(self, note, rid="r"):
        return {"id": rid, "note": note, "completion": '{"findings": []}', "language": "tl"}

    def test_normalize_ignores_case_punctuation_and_spacing(self):
        self.assertEqual(normalize_note("CC:  Ubo, x3 days."), normalize_note("cc ubo x3 days"))

    def test_dedupe_keeps_first_of_each_normalized_note(self):
        rows = [self._row("Imp: tetanus", "a"), self._row("imp tetanus.", "b"),
                self._row("Imp: malaria", "c")]
        kept, dropped = dedupe(rows)
        self.assertEqual([r["id"] for r in kept], ["a", "c"])
        self.assertEqual(dropped, 1)

    def test_rows_close_to_a_test_note_are_dropped(self):
        tests = ["CC: lagnat x4 days, sakit ng ulo. Imp: Dengue without warning signs"]
        rows = [self._row("CC: lagnat x4 days, sakit ng ulo. Imp: dengue without warning signs", "a"),
                self._row("65 y/o F. CC: ubo x2 days. Imp: URTI", "b")]
        kept, dropped = drop_test_leaks(rows, tests, threshold=0.8)
        self.assertEqual([r["id"] for r in kept], ["b"])
        self.assertEqual([d["id"] for d in dropped], ["a"])

    def test_reordered_or_embedded_test_notes_are_dropped(self):
        tests = ["CC: lagnat x4 days, sakit ng ulo. Imp: Dengue without warning signs"]
        rows = [self._row("Imp: Dengue without warning signs. CC: sakit ng ulo, lagnat x4 days", "a"),
                self._row("45 y/o M. CC: lagnat x4 days, sakit ng ulo. Imp: Dengue without "
                          "warning signs. Walang ubo.", "b"),
                self._row("45 y/o M. CC: ubo x2 days. Imp: URTI", "c")]
        kept, dropped = drop_test_leaks(rows, tests, threshold=0.8)
        self.assertEqual([r["id"] for r in kept], ["c"])
        self.assertEqual(sorted(d["id"] for d in dropped), ["a", "b"])

    def test_short_generic_notes_are_not_called_leaks(self):
        tests = ["35 y/o F. CC: ubo x2 days, walang lagnat. Imp: URTI, for follow-up"]
        kept, dropped = drop_test_leaks([self._row("Imp: URTI", "a")], tests)
        self.assertEqual([r["id"] for r in kept], ["a"])

    def test_instruction_row_puts_the_coding_prompt_before_the_note(self):
        from coder.prompt import SYSTEM_PROMPT
        row = to_instruction_row(self._row("Imp: tetanus"))
        self.assertTrue(row["instruction"].startswith(SYSTEM_PROMPT))
        self.assertTrue(row["instruction"].endswith("Imp: tetanus"))
        self.assertEqual(row["response"], '{"findings": []}')


class RewordReviewHoleTests(unittest.TestCase):
    """Label-corrupting rewrites found in code review must be rejected."""

    LEX = {"lagnat": "fever", "fever": "fever", "febrile": "fever", "ubo": "cough",
           "sipon": "upper respiratory tract infection", "CAP": "community-acquired pneumonia"}

    def _row(self, note, codes=(("ubo", "R05"),), negated=("lagnat",)):
        findings = [{"mention": m, "icd10": c} for m, c in codes]
        return {"note": note, "completion": json.dumps({"findings": findings}),
                "negated_terms": list(negated), "language": "taglish"}

    def assert_rejected(self, row, text):
        result = validate_reword(row, text, self.LEX)
        self.assertTrue(result["problems"], text)

    def test_negated_concept_back_as_positive_synonym(self):
        self.assert_rejected(self._row("Ubo x3 days. Walang lagnat."), "Ubo x3 days. Fever.")

    def test_every_term_of_a_negated_concept_is_checked(self):
        self.assert_rejected(self._row("Ubo x3 days. Walang lagnat."),
                             "Ubo x3 days. Walang lagnat. Febrile pa rin.")

    def test_negation_stops_at_but_and_may(self):
        row = self._row("Ubo x3 days. Walang lagnat.", negated=("lagnat",))
        self.assert_rejected(row, "Ubo x3 days. Walang sipon pero may lagnat.")

    def test_coded_term_also_negated_elsewhere_is_rejected(self):
        self.assert_rejected(self._row("Ubo x3 days. Walang lagnat."),
                             "Ubo x3 days, walang ubo kahapon. Walang lagnat.")

    def test_coded_term_only_in_negated_form_is_rejected(self):
        self.assert_rejected(self._row("Ubo x3 days. Walang lagnat."),
                             "Walang ubo x3 days. Walang lagnat.")

    def test_teacher_formatting_leaks_are_rejected(self):
        row = self._row("Ubo x3 days. Walang lagnat.")
        for text in ("<think>ok</think> Ubo x3 days. Walang lagnat.",
                     "- Ubo x3 days\n- Walang lagnat",
                     "Ubo x3 days.\nA\nB\nC\nWalang lagnat."):
            self.assert_rejected(row, text)

    def test_swapped_numbers_are_rejected(self):
        row = self._row("34 y/o M. Ubo x3 days. Walang lagnat.")
        self.assert_rejected(row, "3 y/o M. Ubo x34 days. Walang lagnat.")

    def test_clean_rewrite_still_passes(self):
        row = self._row("34 y/o M. Ubo x3 days. Walang lagnat.")
        result = validate_reword(row, "34 y/o male. CC: Ubo for 3 days, walang lagnat.", self.LEX)
        self.assertEqual(result["problems"], [])


class V2Tests(unittest.TestCase):
    """Lexicon batch v2 (2026-11-28): wider condition coverage and patient realism."""

    @classmethod
    def setUpClass(cls):
        cls.concepts = load_concepts(ROOT / "data/lexicon/target_conditions.csv",
                                     ROOT / "data/lexicon/terms.csv")
        cls.rows = generate(cls.concepts, n=1500, seed=29)

    def test_v2_batch_is_loaded_and_has_terms(self):
        from gen.generate import batch_concepts
        v2 = batch_concepts("v2")
        self.assertGreaterEqual(len(v2), 60)
        self.assertTrue(v2 <= set(self.concepts))
        for name in v2:
            self.assertTrue(self.concepts[name].terms.get("en"), name)

    def test_v2_codes_are_valid(self):
        from coder.icd10 import is_valid, load_code_set
        from gen.generate import batch_concepts
        codes = load_code_set(*(ROOT / f"data/codes/{n}" for n in (
            "icd10cm_2027.txt", "ph_case_rates_2024.txt", "ph_case_rates_2017.txt",
            "supplement.txt")))
        for name in batch_concepts("v2"):
            self.assertTrue(is_valid(self.concepts[name].code, codes), name)

    def test_children_never_get_adult_chronic_codes(self):
        from gen.dataset import ADULT_ONLY_CODES, note_age
        for row in self.rows:
            age = note_age(row["note"])
            if age is not None and age < 15:
                codes = [f["icd10"] for f in json.loads(row["completion"])["findings"]]
                self.assertFalse([c for c in codes if c.startswith(ADULT_ONLY_CODES)], row)

    def test_sex_specific_conditions_get_the_right_sex(self):
        male = ("M.", "M ", "male", "lalaki")
        for row in self.rows:
            codes = [f["icd10"] for f in json.loads(row["completion"])["findings"]]
            first_line = row["note"].split(".")[0] + "."
            if "N40" in codes:
                self.assertTrue(any(m in first_line for m in male), row["note"])
            if "N94.6" in codes or "N76.0" in codes:
                self.assertFalse(" M." in first_line or "lalaki" in first_line, row["note"])

    def test_concepts_used_lists_explained_symptoms(self):
        from gen.generate import concepts_used
        names = concepts_used({"kind": "diagnosis", "diagnoses": ["atrial fibrillation"],
                               "negated": ["fever"]})
        self.assertEqual(names, ["atrial fibrillation", "fever", "palpitations"])


class ChildAdultFilterTests(unittest.TestCase):
    def _row(self, note, codes):
        findings = [{"mention": "x", "icd10": c} for c in codes]
        return {"note": note, "completion": json.dumps({"findings": findings})}

    def test_drops_child_with_adult_disease_only(self):
        from gen.dataset import drop_child_adult
        rows = [self._row("10 y/o babae, may alta presyon. Imp: MAM", ["I10", "E44.0"]),
                self._row("10 taong gulang, lalaki. Imp: AGE", ["A09"]),
                self._row("45 y/o M. Known HPN. Imp: AGE", ["I10", "A09"]),
                self._row("Imp: HPN", ["I10"])]
        kept, dropped = drop_child_adult(rows)
        self.assertEqual(dropped, 1)
        self.assertEqual(len(kept), 3)

    def test_note_age_reads_each_language(self):
        from gen.dataset import note_age
        self.assertEqual(note_age("34 y/o M. CC: ubo"), 34)
        self.assertEqual(note_age("7 taong gulang, babae."), 7)
        self.assertEqual(note_age("60 anyos, lalaki."), 60)
        self.assertIsNone(note_age("Imp: dengue"))

    def test_note_age_after_a_preamble_and_in_months(self):
        from gen.dataset import note_age
        self.assertEqual(note_age("Pasyente, 61 y/o babae. CC: hilo"), 61)
        self.assertEqual(note_age("Bata, 7 na taong gulang."), 7)
        self.assertEqual(note_age("8 months old, male. Usog daw."), 0)
        self.assertIsNone(note_age("Ubo x3 days. Imp: URTI. Advised 500 mg paracetamol"))

    def test_child_signals_without_age_line(self):
        from gen.dataset import drop_child_adult
        usog = self._row("Usog daw. Umiinom ng alak.", ["UNMAPPABLE", "F10.1"])
        usog = {**usog, "completion": json.dumps({"findings": [
            {"mention": "Usog", "icd10": "UNMAPPABLE"},
            {"mention": "Umiinom ng alak", "icd10": "F10.1"}]})}
        mam = self._row("Known hypertension. Imp: MAM", ["I10", "E44.0"])
        adult = self._row("Known hypertension. Imp: AGE", ["I10", "A09"])
        kept, dropped = drop_child_adult([usog, mam, adult])
        self.assertEqual(dropped, 2)
        self.assertEqual(kept, [adult])


class ContradictionFilterTests(unittest.TestCase):
    LEX = {"joint pain": "joint pain", "pananakit ng kasukasuan": "joint pain",
           "frozen shoulder": "frozen shoulder", "lagnat": "fever"}
    CODES = {"M75.0": "frozen shoulder", "M25.5": "joint pain", "R50.9": "fever"}

    def _row(self, note, codes):
        return {"note": note, "completion": json.dumps(
            {"findings": [{"mention": "x", "icd10": c} for c in codes]})}

    def test_negated_explained_symptom_is_dropped(self):
        from gen.dataset import drop_contradictions
        rows = [self._row("Walang pananakit ng kasukasuan. Imp: frozen shoulder", ["M75.0"]),
                self._row("Walang lagnat. Imp: frozen shoulder", ["M75.0"]),
                self._row("CC: joint pain. Imp: frozen shoulder", ["M75.0"])]
        kept, dropped = drop_contradictions(rows, self.LEX, self.CODES)
        self.assertEqual(dropped, 1)
        self.assertEqual(len(kept), 2)

    def test_explained_symptoms_are_all_symptom_concepts(self):
        from gen.dataset import EXTRA_EXPLAINS
        from gen.generate import SYMPTOMS_OF
        concepts = load_concepts(ROOT / "data/lexicon/target_conditions.csv",
                                 ROOT / "data/lexicon/terms.csv")
        for table in (SYMPTOMS_OF, EXTRA_EXPLAINS):
            for diagnosis, symptoms in table.items():
                self.assertIn(diagnosis, concepts)
                for symptom in symptoms:
                    self.assertEqual(concepts[symptom].group, "symptom", (diagnosis, symptom))


if __name__ == "__main__":
    unittest.main()
