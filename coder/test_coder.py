"""Tests for code normalization, output parsing, scoring and code-set extraction."""

import tempfile
import unittest
from pathlib import Path

from coder.icd10 import UNMAPPABLE, category, is_valid, load_code_set, normalize_code
from coder.output import parse_findings
from coder.scoring import Counts, match_note, prf, score_dataset
from coder.testset import load_slice_a, load_slice_b, parse_findings_cell
from tools.build_code_set import extract_codes
from tools.ground_lexicon import find_term
from tools.build_cm_code_set import extract_cm_codes

CODES = frozenset({"A97.0", "A97.1", "I10", "E11.9", "J18.9", "A15.0"})


class NormalizeTests(unittest.TestCase):
    def test_adds_dot_and_uppercases(self):
        self.assertEqual(normalize_code(" a970 "), "A97.0")

    def test_keeps_three_character_code(self):
        self.assertEqual(normalize_code("I10"), "I10")

    def test_strips_dagger_and_asterisk(self):
        self.assertEqual(normalize_code("J17.0*"), "J17.0")
        self.assertEqual(normalize_code("A01.0+"), "A01.0")

    def test_unmappable_is_kept(self):
        self.assertEqual(normalize_code("unmappable"), UNMAPPABLE)

    def test_rejects_garbage(self):
        for bad in ("", "hypertension", "1A0", "A9", None, 10):
            self.assertIsNone(normalize_code(bad))

    def test_category(self):
        self.assertEqual(category("A97.0"), "A97")
        self.assertEqual(category(UNMAPPABLE), UNMAPPABLE)


class ValidityTests(unittest.TestCase):
    def test_listed_code_is_valid(self):
        self.assertTrue(is_valid("A97.0", CODES))

    def test_category_of_listed_code_is_valid(self):
        self.assertTrue(is_valid("A97", CODES))

    def test_unlisted_code_is_invalid(self):
        self.assertFalse(is_valid("A90", CODES))
        self.assertFalse(is_valid("A97.9", CODES))

    def test_none_is_invalid_and_unmappable_valid(self):
        self.assertFalse(is_valid(None, CODES))
        self.assertTrue(is_valid(UNMAPPABLE, CODES))

    def test_load_code_set_skips_comments(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "codes.txt"
            path.write_text("# header\nA970\nI10  # hypertension\n\nnot a code\n", encoding="utf-8")
            self.assertEqual(load_code_set(path), frozenset({"A97.0", "I10"}))


class ParseFindingsTests(unittest.TestCase):
    def test_parses_plain_json(self):
        reply = '{"findings": [{"mention": "HPN", "icd10": "I10"}, {"mention": "dengue", "icd10": "a97.0"}]}'
        self.assertEqual(parse_findings(reply), (["I10", "A97.0"], None))

    def test_parses_fenced_json_with_chatter(self):
        reply = 'Here you go:\n```json\n{"findings": [{"icd10": "J18.9"}]}\n```'
        self.assertEqual(parse_findings(reply), (["J18.9"], None))

    def test_empty_findings_is_valid(self):
        self.assertEqual(parse_findings('{"findings": []}'), ([], None))

    def test_keeps_unparseable_code_for_invalid_count(self):
        self.assertEqual(parse_findings('{"findings": [{"icd10": "fever"}]}'), (["FEVER"], None))

    def test_errors(self):
        self.assertEqual(parse_findings(None), (None, "empty reply"))
        self.assertEqual(parse_findings("no json"), (None, "no JSON object"))
        self.assertEqual(parse_findings('{"codes": []}'), (None, "missing 'findings' list"))

    def test_finding_without_code_is_kept_as_invalid(self):
        reply = '{"findings": [{"mention": "x"}, "oops", {"icd10": ["I10"]}, {"icd10": "I10"}]}'
        self.assertEqual(parse_findings(reply), (["", "", "", "I10"], None))


class MatchNoteTests(unittest.TestCase):
    def test_exact_match(self):
        self.assertEqual(match_note(["I10", "A97.0"], [["I10"], ["A97.0"]], "code"), Counts(2, 0, 0))

    def test_category_level_forgives_subdivision(self):
        self.assertEqual(match_note(["A97.1"], [["A97.0"]], "code"), Counts(0, 1, 1))
        self.assertEqual(match_note(["A97.1"], [["A97.0"]], "category"), Counts(1, 0, 0))

    def test_alternatives_and_extra_prediction(self):
        gold = [["A15.0", "A16.2"]]
        self.assertEqual(match_note(["A16.2", "I10"], gold, "code"), Counts(1, 1, 0))

    def test_one_prediction_matches_one_finding(self):
        self.assertEqual(match_note(["I10"], [["I10"], ["I10"]], "code"), Counts(1, 0, 1))

    def test_duplicate_predictions_count_once(self):
        self.assertEqual(match_note(["I10", "I10"], [["I10"]], "code"), Counts(1, 0, 0))

    def test_unmappable_matches(self):
        self.assertEqual(match_note([UNMAPPABLE], [[UNMAPPABLE]], "category"), Counts(1, 0, 0))

    def test_matching_does_not_depend_on_order(self):
        gold = [["A15.0", "A16.2"], ["A16.2"]]
        self.assertEqual(match_note(["A16.2", "A15.0"], gold, "code"), Counts(2, 0, 0))
        self.assertEqual(match_note(["A15.0", "A16.2"], gold, "code"), Counts(2, 0, 0))

    def test_malformed_code_never_matches(self):
        for bad in ("J18.9 (pneumonia)", "A97.0.1", "I10 J18", ""):
            self.assertEqual(match_note([bad], [["J18.9"], ["I10"], ["A97.0"]], "category"), Counts(0, 1, 3))

    def test_each_malformed_code_counts_separately(self):
        self.assertEqual(match_note(["", "FEVER", "I10"], [["I10"]], "code"), Counts(1, 2, 0))

    def test_predictions_and_gold_are_normalized(self):
        self.assertEqual(match_note(["a970"], [["A97.0"]], "code"), Counts(1, 0, 0))
        self.assertEqual(match_note(["A97.0"], [["A970"]], "code"), Counts(1, 0, 0))

    def test_unmappable_does_not_match_real_code(self):
        self.assertEqual(match_note([UNMAPPABLE], [["R50.9"]], "category"), Counts(0, 1, 1))
        self.assertEqual(match_note([UNMAPPABLE], [["R50.9", UNMAPPABLE]], "code"), Counts(1, 0, 0))

    def test_bare_category_scores_only_at_category_level(self):
        self.assertEqual(match_note(["A97"], [["A97.0"]], "code"), Counts(0, 1, 1))
        self.assertEqual(match_note(["A97"], [["A97.0"]], "category"), Counts(1, 0, 0))

    def test_bad_level_raises(self):
        with self.assertRaises(ValueError):
            match_note([], [], "chapter")


class ScoreDatasetTests(unittest.TestCase):
    def test_prf(self):
        self.assertEqual(prf(Counts(1, 1, 0)), {"precision": 0.5, "recall": 1.0, "f1": 2 / 3})
        self.assertEqual(prf(Counts()), {"precision": 0.0, "recall": 0.0, "f1": 0.0})

    def test_score_dataset(self):
        rows = [
            {"predicted": ["I10", "A90"], "gold": [["I10"], ["A97.0"]]},
            {"predicted": None, "gold": [["J18.9"]]},
        ]
        result = score_dataset(rows, CODES)
        self.assertEqual(result["notes"], 2)
        self.assertEqual(result["parse_failure_rate"], 0.5)
        self.assertEqual(result["invalid_code_rate"], 0.5)
        self.assertEqual((result["code"]["tp"], result["code"]["fp"], result["code"]["fn"]), (1, 1, 2))

    def test_duplicates_do_not_inflate_invalid_rate(self):
        rows = [{"predicted": ["A90", "A90", "I10"], "gold": [["I10"]]}]
        self.assertEqual(score_dataset(rows, CODES)["invalid_code_rate"], 0.5)

    def test_empty_dataset(self):
        self.assertEqual(score_dataset([], CODES)["notes"], 0)


class ExtractCodesTests(unittest.TestCase):
    def test_extracts_row_codes_and_dual_codes(self):
        text = (
            "   ICD Code      Description     Case Rate\n"
            "     A00.0     CHOLERA DUE TO VIBRIO CHOLERAE   7,800.00\n"
            "A01.0+ J17.0*  TYPHOID FEVER                   7,800.00\n"
            "   K20    SIALOLITHIASIS\n"
            "               SALMONELLA INFECTION, UNSPECIFIED  19,500.00\n"
        )
        self.assertEqual(extract_codes(text), ["A00.0", "A01.0", "J17.0", "K20"])

    def test_ignores_ranges_and_malformed_tokens(self):
        text = "A00-A09  Intestinal infectious diseases\nA001 foo\nA01.0 †  TYPHOID\n"
        self.assertEqual(extract_codes(text), ["A01.0"])


class ExtractCmCodesTests(unittest.TestCase):
    def test_keeps_who_depth_codes_and_drops_us_extensions(self):
        lines = [
            "00001 A00     0 Cholera                 Cholera",
            "00002 A000    1 Cholera due to Vibrio   Cholera due to Vibrio",
            "00500 I4891   1 Unspecified atrial fib  Unspecified atrial fibrillation",
            "09000 S72001A 1 Fracture of femur       Fracture of femur",
            "",
        ]
        self.assertEqual(extract_cm_codes(lines), ["A00", "A00.0", "I48.91"])

    def test_skips_malformed_rows(self):
        self.assertEqual(extract_cm_codes(["junk", "00001 1234    0 x"]), [])


class TestSetTests(unittest.TestCase):
    def test_parse_findings_cell_splits_findings_and_alternatives(self):
        self.assertEqual(
            parse_findings_cell(" A97.0 ; J18.9|J18.92 ;UNMAPPABLE"),
            [["A97.0"], ["J18.9", "J18.92"], ["UNMAPPABLE"]],
        )

    def test_parse_findings_cell_rejects_empty_finding(self):
        with self.assertRaises(ValueError):
            parse_findings_cell("I10; ;E11.9")

    def test_load_slice_b_reads_csv_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "b.csv"
            path.write_text(
                "id,setting,form_style,language,note,findings,writer\n"
                'b01,primary,FPE,tl,"Lagnat, ubo. Imp: CAP",J18.9|J18.92,AI\n'
                "b02,,,,,,\n",
                encoding="utf-8",
            )
            rows = load_slice_b(path)
        self.assertEqual(len(rows), 1)  # empty template rows are skipped
        self.assertEqual(rows[0]["id"], "b01")
        self.assertEqual(rows[0]["text"], "Lagnat, ubo. Imp: CAP")
        self.assertEqual(rows[0]["gold"], [["J18.9", "J18.92"]])
        self.assertEqual(rows[0]["slice"], "B")

    def test_load_slice_b_handles_bom_and_missing_columns(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "b.csv"
            header = "id,setting,form_style,language,note,findings,writer\n"
            bom = chr(0xFEFF)
            path.write_bytes((bom + header + 'b01,,,tl,"Ubo",J06.9,AI\n').encode("utf-8"))
            self.assertEqual(load_slice_b(path)[0]["id"], "b01")
            path.write_text(header + 'b02,,,tl,"Ubo",,AI\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "missing findings"):
                load_slice_b(path)

    def test_load_slice_a_reads_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.jsonl"
            path.write_text(
                '{"id": "a01", "language": "en", "text": "x", "gold": [["I10"]]}\n\n',
                encoding="utf-8",
            )
            rows = load_slice_a(path)
        self.assertEqual(rows, [{"id": "a01", "slice": "A", "language": "en",
                                 "text": "x", "gold": [["I10"]]}])


class GroundLexiconTests(unittest.TestCase):
    def test_finds_whole_word_case_insensitive_with_line(self):
        docs = {"doc": ["Intro", "Signs: Lagnat at ubo"]}
        self.assertEqual(find_term("lagnat", "lay", docs), ("doc", 2))

    def test_does_not_match_inside_other_words(self):
        docs = {"doc": ["pagtatae", "a cough"]}
        self.assertIsNone(find_term("tae", "lay", docs))

    def test_short_abbreviations_must_match_case(self):
        docs = {"doc": ["patient age 45", "Imp: AGE"]}
        self.assertEqual(find_term("AGE", "abbrev", docs), ("doc", 2))


class PromptStyleTest(unittest.TestCase):
    """run_eval.ask must send exactly the training row for fine-tunes."""

    def setUp(self) -> None:
        from unittest import mock

        import coder.run_eval as run_eval
        self.run_eval = run_eval
        self.chat = mock.patch.object(run_eval, "chat", return_value=("r", None)).start()
        self.complete = mock.patch.object(run_eval, "complete", return_value=("r", None)).start()
        self.addCleanup(mock.patch.stopall)

    def test_chat_style_sends_system_and_note(self) -> None:
        self.run_eval.ask({}, "NOTE", "chat")
        self.assertEqual(self.chat.call_args[0][1:3], (self.run_eval.SYSTEM_PROMPT, "NOTE"))

    def test_single_style_matches_training_row(self) -> None:
        from gen.dataset import to_instruction_row
        self.run_eval.ask({}, "NOTE", "single")
        expected = to_instruction_row({"note": "NOTE", "completion": "{}"})["instruction"]
        self.assertIsNone(self.chat.call_args[0][1])
        self.assertEqual(self.chat.call_args[0][2], expected)

    def test_raw_style_uses_completions(self) -> None:
        self.run_eval.ask({}, "NOTE", "raw")
        self.assertTrue(self.complete.call_args[0][1].endswith(chr(10) * 2 + "NOTE"))
        self.chat.assert_not_called()

    def test_unknown_style_fails(self) -> None:
        with self.assertRaises(ValueError):
            self.run_eval.ask({}, "NOTE", "other")


if __name__ == "__main__":
    unittest.main()
