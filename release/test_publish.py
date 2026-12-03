"""Tests for the release checks (run: python -m unittest release.test_publish)."""

from __future__ import annotations

import unittest

from coder.prompt import SYSTEM_PROMPT
from release.publish import (KAGGLE_PATTERN, PROMPT_FILE, REPO_PATTERN, card_payload, check_target,
                             codes_in, hf_token, release_problems, strip_header)

READY_CARD = "---\nlicense: gemma\n---\n# Tala\nAll filled in."


class ReleaseProblemsTest(unittest.TestCase):
    def test_ready_card_has_no_problems(self) -> None:
        self.assertEqual(release_problems(READY_CARD, "Full terms text."), [])

    def test_counts_tbd_in_each_file(self) -> None:
        problems = release_problems(READY_CARD + " TBD TBD", "TBD")
        self.assertIn("README.md has 2 TBD left", problems)
        self.assertIn("GEMMA_TERMS.md has 1 TBD left", problems)

    def test_draft_comment_blocks_release(self) -> None:
        self.assertIn("README.md still has the DRAFT comment",
                      release_problems("<!-- DRAFT x -->\n" + READY_CARD, ""))

    def test_placeholders_block_release(self) -> None:
        problems = release_problems(READY_CARD + ' repo = "<hf-user>/Tala"', "<!-- PLACEHOLDER -->")
        self.assertIn("GEMMA_TERMS.md still has the PLACEHOLDER comment", problems)
        self.assertIn("README.md snippet still says <hf-user>", problems)

    def test_licence_must_be_gemma(self) -> None:
        self.assertTrue(release_problems("# no front matter", ""))


class TargetTest(unittest.TestCase):
    def test_accepts_normal_ids(self) -> None:
        check_target("someone/Tala-ICD10-gemma-3-4b-pt", REPO_PATTERN, "HF repo")
        check_target("someone/tala-icd10/transformers/gemma-3-4b-pt", KAGGLE_PATTERN, "Kaggle")

    def test_rejects_paths_and_urls(self) -> None:
        for bad in ("../etc", "https://huggingface.co/a/b", "a/b/c", "a b/c", "/a"):
            with self.assertRaises(ValueError):
                check_target(bad, REPO_PATTERN, "HF repo")


class PromptFileTest(unittest.TestCase):
    def test_shipped_prompt_is_the_training_prompt(self) -> None:
        self.assertEqual(strip_header(card_payload()[PROMPT_FILE]), SYSTEM_PROMPT)

    def test_payload_has_card_files(self) -> None:
        self.assertEqual(set(card_payload()), {"README.md", "NOTICE", "GEMMA_TERMS.md", PROMPT_FILE})


class HfTokenTest(unittest.TestCase):
    def test_reads_either_key(self) -> None:
        self.assertEqual(hf_token({"HF_TOKEN": "a"}), "a")
        self.assertEqual(hf_token({"HF_UPLOAD": "b"}), "b")

    def test_missing_token_fails_without_showing_values(self) -> None:
        with self.assertRaises(RuntimeError) as caught:
            hf_token({"OTHER": "secret-value"})
        self.assertNotIn("secret-value", str(caught.exception))


class CodesInTest(unittest.TestCase):
    def test_reads_categories_and_unmappable(self) -> None:
        answer = '{"findings": [{"mention": "AF", "icd10": "I48.9"}, {"mention": "usog", "icd10": "UNMAPPABLE"}]}'
        self.assertEqual(codes_in(answer), {"I48", "UNMAPPABLE"})

    def test_bad_json_gives_nothing(self) -> None:
        self.assertEqual(codes_in("I48.9"), set())
        self.assertEqual(codes_in('{"findings": "x"}'), set())


if __name__ == "__main__":
    unittest.main()
