"""Tests for the vllm serve command (run: python -m unittest serve.test_vllm_server)."""

from __future__ import annotations

import unittest

from serve.vllm_server import TALA_NAME, vllm_command

BASE_ENV = {"SERVE_MODEL": "google/gemma-3-4b-pt", "VLLM_API_KEY": "k"}


def _value(command: list[str], flag: str) -> str | None:
    return command[command.index(flag) + 1] if flag in command else None


class VllmCommandTest(unittest.TestCase):
    def test_base_model_unchanged(self) -> None:
        command = vllm_command(BASE_ENV, exists=lambda _: False)
        self.assertEqual(command[2], "google/gemma-3-4b-pt")
        self.assertNotIn("--enable-lora", command)
        self.assertNotIn("--chat-template", command)

    def test_lora_checkpoint(self) -> None:
        env = {**BASE_ENV, "SERVE_CHECKPOINT": "8fa0c847", "SERVE_LORA_RANK": "32",
               "SERVE_CHAT_TEMPLATE_PATH": "/root/chat_template.jinja"}
        command = vllm_command(env, exists=lambda _: False)
        self.assertEqual(command[2], "google/gemma-3-4b-pt")
        self.assertEqual(_value(command, "--lora-modules"), f"{TALA_NAME}=/checkpoints/8fa0c847")
        self.assertEqual(_value(command, "--max-lora-rank"), "32")
        self.assertEqual(_value(command, "--chat-template"), "/root/chat_template.jinja")

    def test_full_checkpoint_without_tokenizer_uses_base_tokenizer(self) -> None:
        env = {**BASE_ENV, "SERVE_CHECKPOINT": "r1", "SERVE_CHECKPOINT_FULL": "1"}
        command = vllm_command(env, exists=lambda _: False)
        self.assertEqual(command[2], "/checkpoints/r1")
        self.assertEqual(_value(command, "--served-model-name"), TALA_NAME)
        self.assertEqual(_value(command, "--tokenizer"), "google/gemma-3-4b-pt")
        self.assertNotIn("--enable-lora", command)

    def test_full_flag_must_be_one(self) -> None:
        env = {**BASE_ENV, "SERVE_CHECKPOINT": "r1", "SERVE_CHECKPOINT_FULL": "0"}
        self.assertIn("--enable-lora", vllm_command(env, exists=lambda _: False))

    def test_shipped_template_wins(self) -> None:
        env = {**BASE_ENV, "SERVE_CHECKPOINT": "r1", "SERVE_CHECKPOINT_FULL": "1",
               "SERVE_CHAT_TEMPLATE_PATH": "/root/chat_template.jinja"}
        command = vllm_command(env, exists=lambda _: True)
        self.assertEqual(_value(command, "--chat-template"), "/checkpoints/r1/chat_template.jinja")
        self.assertNotIn("--tokenizer", command)


if __name__ == "__main__":
    unittest.main()
