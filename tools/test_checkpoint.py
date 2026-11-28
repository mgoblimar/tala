"""Tests for tools/checkpoint.py (run: python -m unittest tools.test_checkpoint)."""

from __future__ import annotations

import io
import subprocess
import json
import tarfile
import tempfile
import unittest
from pathlib import Path

from tools.checkpoint import (UnsafeArchive, system_tar, detect, extract, has_chat_template, lora_rank,
                              next_commands, report, save_chat_template, vllm_lora_rank)


def _make_archive(path: Path, files: dict[str, str], extra: list[tarfile.TarInfo] = ()) -> None:
    with tarfile.open(path, "w:gz") as tar:
        for name, text in files.items():
            data = text.encode("utf-8")
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        for info in extra:
            tar.addfile(info)


LORA_FILES = {
    "run/adapter/adapter_config.json": json.dumps(
        {"base_model_name_or_path": "google/gemma-3-4b-pt", "r": 24, "target_modules": ["q_proj"]}),
    "run/adapter/adapter_model.safetensors": "x",
    "run/adapter/tokenizer_config.json": json.dumps({"chat_template": "{{ x }}"}),
}
FULL_FILES = {
    "model/config.json": json.dumps({"_name_or_path": "google/gemma-3-4b-pt",
                                     "architectures": ["Gemma3ForConditionalGeneration"]}),
    "model/model-00001-of-00002.safetensors": "x",
    "model/tokenizer_config.json": json.dumps({}),
}


class ArchiveSafetyTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _refuses(self, files: dict[str, str], extra: list[tarfile.TarInfo] = ()) -> None:
        archive = self.dir / "bad.tgz"
        _make_archive(archive, files, extra)
        with self.assertRaises(UnsafeArchive):
            extract(archive, self.dir / "out")
        self.assertFalse((self.dir / "out").exists())

    def test_refuses_parent_paths(self) -> None:
        self._refuses({"../evil.txt": "x"})

    def test_refuses_absolute_paths(self) -> None:
        self._refuses({"/etc/evil.txt": "x"})

    def test_refuses_windows_drive_paths(self) -> None:
        self._refuses({"C:/evil.txt": "x"})

    def test_refuses_ntfs_streams_in_any_part(self) -> None:
        self._refuses({"dir/file.txt:hidden": "x"})

    def test_refuses_windows_reserved_names(self) -> None:
        self._refuses({"dir/NUL.txt": "x"})

    def test_refuses_trailing_dots(self) -> None:
        self._refuses({"dir./file.txt": "x"})

    def test_refuses_existing_target(self) -> None:
        archive = self.dir / "ok.tgz"
        _make_archive(archive, LORA_FILES)
        (self.dir / "out").mkdir()
        with self.assertRaises(FileExistsError):
            extract(archive, self.dir / "out")

    def test_extracts_zstd_archive(self) -> None:
        try:
            tar = system_tar()
        except UnsafeArchive:
            self.skipTest("no Windows tar.exe")
        plain = self.dir / "plain.tgz"
        _make_archive(plain, LORA_FILES)
        zst = self.dir / "run.tgz"
        subprocess.run([str(tar), "--zstd", "-cf", str(zst), f"@{plain}"], check=True)
        extract(zst, self.dir / "out")
        self.assertTrue((self.dir / "out/run/adapter/adapter_config.json").exists())
        self.assertFalse((self.dir / "run.tgz.plain.tar").exists())

    def test_refuses_symlinks(self) -> None:
        link = tarfile.TarInfo("link")
        link.type = tarfile.SYMTYPE
        link.linkname = "/etc/passwd"
        self._refuses({}, [link])

    def test_extracts_safe_archive(self) -> None:
        archive = self.dir / "ok.tgz"
        _make_archive(archive, LORA_FILES)
        extract(archive, self.dir / "out")
        self.assertTrue((self.dir / "out/run/adapter/adapter_config.json").exists())


class DetectTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _unpack(self, files: dict[str, str]) -> Path:
        archive = self.dir / "a.tgz"
        _make_archive(archive, files)
        extract(archive, self.dir / "out")
        return self.dir / "out"

    def test_detects_nested_lora(self) -> None:
        info = detect(self._unpack(LORA_FILES))
        self.assertEqual(info["kind"], "lora")
        self.assertEqual(info["lora_rank"], 24)
        self.assertEqual(info["folder"].name, "adapter")
        self.assertTrue(info["chat_template"])

    def test_detects_full_weights_without_template(self) -> None:
        info = detect(self._unpack(FULL_FILES))
        self.assertEqual(info["kind"], "full")
        self.assertFalse(info["chat_template"])
        self.assertIn("gemma3.jinja", "\n".join(report(info)))

    def test_unknown_layout_lists_files(self) -> None:
        info = detect(self._unpack({"weird/thing.pt": "x"}))
        self.assertEqual(info["kind"], "unknown")
        self.assertIn("weird/thing.pt", [f.replace("\\", "/") for f in info["files"]])

    def test_config_without_weights_is_unknown(self) -> None:
        info = detect(self._unpack({"m/config.json": "{}"}))
        self.assertEqual(info["kind"], "unknown")

    def test_chat_template_file_counts(self) -> None:
        folder = self.dir / "f"
        folder.mkdir()
        (folder / "chat_template.jinja").write_text("x", encoding="utf-8")
        self.assertTrue(has_chat_template(folder))

    def test_warns_on_it_base_model(self) -> None:
        files = dict(LORA_FILES)
        files["run/adapter/adapter_config.json"] = json.dumps(
            {"base_model_name_or_path": "google/gemma-3-4b-it", "r": 8})
        self.assertIn("WARNING", " ".join(report(detect(self._unpack(files)))))

    def test_warns_on_vision_targets_and_modules_to_save(self) -> None:
        files = dict(LORA_FILES)
        files["run/adapter/adapter_config.json"] = json.dumps(
            {"base_model_name_or_path": "google/gemma-3-4b-pt", "r": 8,
             "target_modules": ["q_proj", "vision_tower.x"], "modules_to_save": ["lm_head"]})
        text = " ".join(report(detect(self._unpack(files))))
        self.assertIn("vision", text)
        self.assertIn("modules_to_save", text)

    def test_pt_lora_has_no_warnings(self) -> None:
        info = detect(self._unpack(LORA_FILES))
        info["gemma_turns"] = True
        self.assertNotIn("WARNING", " ".join(report(info)))

    def test_warns_on_unexpected_base_model(self) -> None:
        files = dict(LORA_FILES)
        files["run/adapter/adapter_config.json"] = json.dumps(
            {"base_model_name_or_path": "Qwen/Qwen3.5-4B", "r": 8})
        self.assertIn("WARNING", "\n".join(report(detect(self._unpack(files)))))


class ChatTemplateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_saves_embedded_gemma_template(self) -> None:
        (self.dir / "tokenizer_config.json").write_text(
            json.dumps({"chat_template": "<start_of_turn>user"}), encoding="utf-8")
        self.assertTrue(save_chat_template(self.dir))
        self.assertTrue((self.dir / "chat_template.jinja").exists())

    def test_flags_non_gemma_template(self) -> None:
        (self.dir / "tokenizer_config.json").write_text(
            json.dumps({"chat_template": "<|im_start|>user"}), encoding="utf-8")
        self.assertFalse(save_chat_template(self.dir))
        info = {"kind": "lora", "folder": self.dir, "chat_template": True, "gemma_turns": False,
                "lora_rank": 16}
        text = " ".join(report(info))
        self.assertIn("--prompt-style single", text)
        self.assertNotIn("WARNING", text)

    def test_no_template_writes_nothing(self) -> None:
        self.assertFalse(save_chat_template(self.dir))
        self.assertFalse((self.dir / "chat_template.jinja").exists())


class RankTest(unittest.TestCase):
    def test_rank_pattern_raises_rank(self) -> None:
        self.assertEqual(lora_rank({"r": 16, "rank_pattern": {"layers.0": 64}}), 64)

    def test_bad_rank_falls_back(self) -> None:
        self.assertEqual(lora_rank({"r": "auto"}), 16)


class CommandsTest(unittest.TestCase):
    def test_commands_reset_old_settings(self) -> None:
        info = {"kind": "lora", "folder": Path("c/r1"), "lora_rank": 8, "chat_template": True}
        deploy = next_commands(info, "r1")[-1]
        self.assertTrue(deploy.startswith("Remove-Item "))
        self.assertIn("Env:SERVE_MODEL", deploy)
        self.assertIn("Env:SERVE_CHECKPOINT_FULL", deploy)

    def test_refuses_odd_names(self) -> None:
        info = {"kind": "lora", "folder": Path("c/r1"), "lora_rank": 8, "chat_template": True}
        with self.assertRaises(ValueError):
            next_commands(info, "r$x")

    def test_lora_rank_rounds_up(self) -> None:
        self.assertEqual(vllm_lora_rank(24), 32)
        self.assertEqual(vllm_lora_rank(16), 16)
        with self.assertRaises(ValueError):
            vllm_lora_rank(1000)

    def test_lora_commands_merge_then_serve_full(self) -> None:
        info = {"kind": "lora", "folder": Path("checkpoints/r1/adapter"), "lora_rank": 24,
                "chat_template": False}
        commands = next_commands(info, "r1")
        deploy = commands[-1]
        self.assertIn("merge_lora.py --run-id r1", commands[-2])
        self.assertIn('SERVE_CHAT_TEMPLATE = "gemma3"', deploy)
        self.assertIn('$env:SERVE_CHECKPOINT = "r1-merged"', deploy)
        self.assertIn('$env:SERVE_CHECKPOINT_FULL = "1"', deploy)

    def test_full_commands_mark_full(self) -> None:
        info = {"kind": "full", "folder": Path("checkpoints/r1/model"), "chat_template": True}
        commands = next_commands(info, "r1")
        self.assertNotIn("$env:SERVE_CHAT_TEMPLATE", commands[-1])
        self.assertIn("SERVE_CHECKPOINT_FULL", commands[-1])
        self.assertIn("volume put tala-checkpoints", commands[1])


if __name__ == "__main__":
    unittest.main()
