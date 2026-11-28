"""Tests for tools/adaption_run.py; no network, no key (run: python -m unittest tools.test_adaption_run)."""

from __future__ import annotations

import inspect
import subprocess
import sys
import unittest
from pathlib import Path

from tools.adaption_run import MODEL, start_options

ROOT = Path(__file__).resolve().parent.parent


class StartOptionsTest(unittest.TestCase):
    def test_auto_epochs_sends_no_hyperparams(self) -> None:
        options = start_options("ds1", 3, None)
        self.assertNotIn("hyperparams", options)
        self.assertEqual(options["max_iterations"], 3)
        self.assertEqual(options["model"], MODEL)
        self.assertEqual(options["augmentation_domain_rows"], 0)

    def test_epoch_override(self) -> None:
        self.assertEqual(start_options("ds1", 3, 3.0)["hyperparams"], {"n_epochs": 3.0})

    def test_idempotency_key_is_stable_and_distinct(self) -> None:
        self.assertEqual(start_options("ds1", 3, 3.0)["idempotency_key"],
                         start_options("ds1", 3, 3.0)["idempotency_key"])
        self.assertNotEqual(start_options("ds1", 3, 3.0)["idempotency_key"],
                            start_options("ds1", 3, None)["idempotency_key"])

    def test_options_match_sdk_signature(self) -> None:
        from adaption.resources.autoscientist import AutoscientistResource
        accepted = inspect.signature(AutoscientistResource.create).parameters
        for name in start_options("ds1", 3, 3.0):
            self.assertIn(name, accepted)


class CliTest(unittest.TestCase):
    def _run(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(ROOT / "tools/adaption_run.py"), *args],
                              capture_output=True, text=True, env={"SYSTEMROOT": "C:\Windows"})

    def test_rejects_too_many_epochs(self) -> None:
        result = self._run("start", "ds1", "--epochs", "50")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--epochs", result.stderr)

    def test_start_needs_key(self) -> None:
        result = self._run("recommend", "ds1")
        self.assertIn("ADAPTION_API_KEY", result.stderr + result.stdout)


if __name__ == "__main__":
    unittest.main()
