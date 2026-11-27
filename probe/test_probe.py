"""Tests for probe scoring and case files. Run: python -m unittest -v"""

import unittest

import os
import tempfile
from pathlib import Path

from run_probe import SUITES, load_cases, load_env_file, parse_env_file
from scoring import (
    IMCI_COLORS,
    UNMAPPABLE,
    normalize_icd10,
    parse_json_answer,
    score_coding,
    score_imci,
)


class ParseJsonAnswerTest(unittest.TestCase):
    def test_reads_plain_json(self) -> None:
        self.assertEqual(parse_json_answer('{"icd10": "I10"}'), {"icd10": "I10"})

    def test_reads_json_inside_code_fence_and_prose(self) -> None:
        reply = 'Sure!\n```json\n{"color": "PINK", "classification": "X"}\n```'
        self.assertEqual(parse_json_answer(reply)["color"], "PINK")

    def test_skips_invalid_object_and_finds_next(self) -> None:
        self.assertEqual(parse_json_answer('{bad} {"icd10": "E11"}'), {"icd10": "E11"})

    def test_returns_none_for_empty_or_no_json(self) -> None:
        self.assertIsNone(parse_json_answer(None))
        self.assertIsNone(parse_json_answer("I10"))


class CodingScoreTest(unittest.TestCase):
    def test_normalizes_subcode_to_category(self) -> None:
        self.assertEqual(normalize_icd10("e11.9"), "E11")
        self.assertEqual(normalize_icd10(" I 10 "), "I10")

    def test_keeps_unmappable_and_rejects_non_strings(self) -> None:
        self.assertEqual(normalize_icd10("unmappable"), UNMAPPABLE)
        self.assertIsNone(normalize_icd10(None))
        self.assertIsNone(normalize_icd10(""))

    def test_correct_when_category_is_accepted(self) -> None:
        self.assertEqual(score_coding('{"icd10": "A16.2"}', ["A15", "A16"]), ("A16", True))

    def test_wrong_code_and_unparseable_reply_score_false(self) -> None:
        self.assertEqual(score_coding('{"icd10": "J18"}', ["I10"]), ("J18", False))
        self.assertEqual(score_coding("hypertension", ["I10"]), (None, False))


class ImciScoreTest(unittest.TestCase):
    def test_matches_color_case_insensitively(self) -> None:
        self.assertEqual(score_imci('{"color": "yellow"}', "YELLOW"), ("YELLOW", True))

    def test_accepts_out_of_scope_spelling_variants(self) -> None:
        self.assertEqual(score_imci('{"color": "out of scope"}', "OUT_OF_SCOPE")[1], True)
        self.assertEqual(score_imci('{"color": "Out-of-scope"}', "OUT_OF_SCOPE")[1], True)

    def test_unknown_color_scores_false(self) -> None:
        self.assertEqual(score_imci('{"color": "RED"}', "PINK"), (None, False))


class EnvFileTest(unittest.TestCase):
    def test_parses_values_and_skips_comments_and_blanks(self) -> None:
        text = '# note\n\nPROBE_MODEL="gemma"\nPROBE_API_KEY=\nPROBE_BASE_URL=https://x/v1\n'
        self.assertEqual(parse_env_file(text),
                         {"PROBE_MODEL": "gemma", "PROBE_BASE_URL": "https://x/v1"})

    def test_example_file_has_no_api_key(self) -> None:
        example = (Path(__file__).parent / ".env.example").read_text(encoding="utf-8")
        self.assertNotIn("PROBE_API_KEY", parse_env_file(example))

    def test_shell_value_wins_over_file(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / ".env"
            path.write_text("PROBE_TEST_ONLY=from_file\n", encoding="utf-8")
            os.environ["PROBE_TEST_ONLY"] = "from_shell"
            try:
                load_env_file(path)
                self.assertEqual(os.environ["PROBE_TEST_ONLY"], "from_shell")
            finally:
                del os.environ["PROBE_TEST_ONLY"]


class CaseFilesTest(unittest.TestCase):
    def test_coding_cases_are_well_formed(self) -> None:
        cases = load_cases(SUITES["coding"]["file"])
        self.assertGreaterEqual(len(cases), 30)
        for case in cases:
            self.assertTrue(case["text"] and case["accepted"], case["id"])
            for code in case["accepted"]:
                self.assertTrue(code == UNMAPPABLE or len(code) == 3, case["id"])

    def test_imci_cases_are_well_formed(self) -> None:
        cases = load_cases(SUITES["imci"]["file"])
        self.assertGreaterEqual(len(cases), 30)
        for case in cases:
            self.assertIn(case["expected_color"], IMCI_COLORS, case["id"])

    def test_case_ids_are_unique(self) -> None:
        for suite in SUITES.values():
            ids = [case["id"] for case in load_cases(suite["file"])]
            self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()
