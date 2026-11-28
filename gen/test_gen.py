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


if __name__ == "__main__":
    unittest.main()
