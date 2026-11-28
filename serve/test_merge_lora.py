"""Tests for the LoRA merge key mapping (run: python -m unittest serve.test_merge_lora)."""

from __future__ import annotations

import unittest

from serve.merge_lora import check_adapter_config, check_same_base, lora_pairs, text_key


class TextKeyTest(unittest.TestCase):
    def test_old_multimodal_layout(self) -> None:
        self.assertEqual(text_key("language_model.model.layers.0.mlp.up_proj.weight"),
                         "model.layers.0.mlp.up_proj.weight")
        self.assertEqual(text_key("language_model.model.embed_tokens.weight"),
                         "model.embed_tokens.weight")

    def test_new_multimodal_layout(self) -> None:
        self.assertEqual(text_key("model.language_model.layers.3.self_attn.q_proj.weight"),
                         "model.layers.3.self_attn.q_proj.weight")

    def test_lm_head_kept(self) -> None:
        self.assertEqual(text_key("language_model.lm_head.weight"), "lm_head.weight")

    def test_vision_dropped(self) -> None:
        self.assertIsNone(text_key("vision_tower.vision_model.encoder.layers.0.mlp.fc1.weight"))
        self.assertIsNone(text_key("multi_modal_projector.mm_input_projection_weight"))


class LoraPairsTest(unittest.TestCase):
    def test_pairs_by_base_weight(self) -> None:
        adapter = {
            "base_model.model.model.layers.0.mlp.up_proj.lora_A.weight": "a",
            "base_model.model.model.layers.0.mlp.up_proj.lora_B.weight": "b",
        }
        self.assertEqual(lora_pairs(adapter), {"model.layers.0.mlp.up_proj.weight": ("a", "b")})

    def test_incomplete_pair_fails(self) -> None:
        with self.assertRaises(ValueError):
            lora_pairs({"base_model.model.model.layers.0.mlp.up_proj.lora_A.weight": "a"})

    def test_unexpected_key_fails(self) -> None:
        with self.assertRaises(ValueError):
            lora_pairs({"something.else": "x"})


class ChecksTest(unittest.TestCase):
    def test_plain_lora_accepted(self) -> None:
        check_adapter_config({"r": 16, "lora_alpha": 32, "use_rslora": False, "rank_pattern": {}})

    def test_rslora_refused(self) -> None:
        with self.assertRaises(ValueError):
            check_adapter_config({"use_rslora": True})

    def test_same_base_skips_keys_missing_in_google_config(self) -> None:
        check_same_base({"hidden_size": 2560, "num_hidden_layers": 34, "head_dim": 256},
                        {"hidden_size": 2560, "num_hidden_layers": 34})

    def test_different_base_refused(self) -> None:
        with self.assertRaises(ValueError):
            check_same_base({"hidden_size": 2560, "num_hidden_layers": 34},
                            {"hidden_size": 2560, "num_hidden_layers": 26})

    def test_missing_layer_count_refused(self) -> None:
        with self.assertRaises(ValueError):
            check_same_base({"hidden_size": 2560, "num_hidden_layers": 34}, {"hidden_size": 2560})


if __name__ == "__main__":
    unittest.main()
