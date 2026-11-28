"""Merge Tala's LoRA adapter into Gemma 3 4B PT as a standalone text-only model (Modal, CPU).

Adaption trains through Together on a text-only copy of Gemma 3 4B PT
("togethercomputer/gemma-3-4b-pt", not public). Google's public PT checkpoint is
the image+text model with the same language weights under a "language_model"
prefix. This job:
  1. reads the language-model weights from google/gemma-3-4b-pt (vision tower dropped),
  2. adds the LoRA update  W += (lora_alpha / r) * B @ A  to every targeted layer,
  3. saves a Gemma3ForCausalLM checkpoint with the adapter's config and tokenizer files.

Input:  tala-checkpoints volume /<run_id>/          (uploaded adapter folder)
Output: tala-checkpoints volume /<run_id>-merged/   (served with SERVE_CHECKPOINT_FULL=1)

Run (project root):
    .venv\\Scripts\\modal.exe run serve/merge_lora.py --run-id <run_id>
"""

from __future__ import annotations

import modal

BASE_MODEL = "google/gemma-3-4b-pt"
VOLUME_DIR = "/checkpoints"
COPY_FILES = ("config.json", "tokenizer.json", "tokenizer_config.json",
              "special_tokens_map.json", "chat_template.jinja")
LORA_PREFIX = "base_model.model."
SHARD_BYTES = 4 * 1024**3
SAME_BASE_KEYS = ("hidden_size", "num_hidden_layers", "num_attention_heads",
                  "num_key_value_heads", "head_dim", "intermediate_size", "sliding_window")
# Tala was trained to end its answer with <eos> (id 1); <end_of_turn> (106) is
# kept as a stop token too, like Google's Gemma 3 generation config.
GENERATION_CONFIG = {"bos_token_id": 2, "eos_token_id": [1, 106], "pad_token_id": 0}

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("torch==2.8.0", "safetensors==0.6.2", "numpy==2.3.3", "huggingface_hub[hf_transfer]==0.34.4")
    .env({"HF_HUB_ENABLE_HF_TRANSFER": "1"})
)
app = modal.App("tala-merge-lora")
checkpoints = modal.Volume.from_name("tala-checkpoints")
hf_cache = modal.Volume.from_name("huggingface-cache", create_if_missing=True)


def text_key(key: str) -> str | None:
    """Map a multimodal checkpoint key to its text-only name, or None to drop it."""
    if "language_model." not in key:
        return None  # vision tower, projector
    rest = key.split("language_model.", 1)[1]
    if rest.startswith("lm_head."):
        return rest
    return rest if rest.startswith("model.") else "model." + rest


def check_adapter_config(config: dict) -> None:
    """Refuse adapter features this plain  W += (alpha/r) B@A  merge would get wrong."""
    for key in ("use_rslora", "use_dora", "fan_in_fan_out", "modules_to_save",
                "rank_pattern", "alpha_pattern"):
        if config.get(key):
            raise ValueError(f"adapter uses {key}; this merge doesn't support it")


def check_same_base(text_config: dict, base_text_config: dict) -> None:
    """The adapter's (Together) text config must match Google's PT language model.

    Google's multimodal config lists only non-default text settings, so a key
    missing there is skipped; hidden size and layer count must always match.
    """
    for key in SAME_BASE_KEYS:
        required = key in ("hidden_size", "num_hidden_layers")
        if not required and key not in base_text_config:
            continue
        if text_config.get(key) != base_text_config.get(key):
            raise ValueError(f"{key}: adapter base {text_config.get(key)} "
                             f"vs {BASE_MODEL} {base_text_config.get(key)}")


def lora_pairs(adapter: dict) -> dict[str, tuple]:
    """{base weight name: (A, B)} from PEFT adapter tensors."""
    pairs: dict[str, dict] = {}
    for key, tensor in adapter.items():
        if not key.startswith(LORA_PREFIX):
            raise ValueError(f"unexpected adapter key {key}")
        name, part = key[len(LORA_PREFIX):].rsplit(".lora_", 1)
        pairs.setdefault(name + ".weight", {})[part.split(".")[0]] = tensor
    missing = [name for name, p in pairs.items() if set(p) != {"A", "B"}]
    if missing:
        raise ValueError(f"incomplete LoRA pairs: {missing[:3]}")
    return {name: (p["A"], p["B"]) for name, p in pairs.items()}


@app.function(image=image, cpu=8, memory=40 * 1024, timeout=60 * 60,
              secrets=[modal.Secret.from_name("huggingface")],
              volumes={VOLUME_DIR: checkpoints, "/root/.cache/huggingface": hf_cache})
def merge(run_id: str) -> dict:
    import json
    import shutil
    from pathlib import Path

    import torch
    from huggingface_hub import snapshot_download
    from safetensors.torch import load_file, save_file

    source = Path(VOLUME_DIR) / run_id
    target = Path(VOLUME_DIR) / f"{run_id}-merged"
    config = json.loads((source / "adapter_config.json").read_text())
    check_adapter_config(config)
    scale = config["lora_alpha"] / config["r"]
    pairs = lora_pairs(load_file(str(source / "adapter_model.safetensors")))

    base_dir = Path(snapshot_download(BASE_MODEL, allow_patterns=["*.safetensors", "*.json"]))
    text_config = json.loads((source / "config.json").read_text())
    base_config = json.loads((base_dir / "config.json").read_text())
    check_same_base(text_config, base_config.get("text_config", base_config))
    weights: dict[str, torch.Tensor] = {}
    for shard in sorted(base_dir.glob("*.safetensors")):
        for key, tensor in load_file(str(shard)).items():
            name = text_key(key)
            if name is not None:
                weights[name] = tensor

    merged = 0
    for name, (lora_a, lora_b) in pairs.items():
        if name not in weights:
            raise KeyError(f"adapter targets {name}, not in the base model")
        base = weights[name]
        delta = (lora_b.float() @ lora_a.float()) * scale
        if delta.shape != base.shape:
            raise ValueError(f"shape mismatch for {name}: {delta.shape} vs {base.shape}")
        weights[name] = (base.float() + delta).to(base.dtype)
        merged += 1
    expected = text_config["num_hidden_layers"] * len(config["target_modules"])
    if merged != expected:
        raise ValueError(f"merged {merged} layers, expected {expected}")

    embed = weights["model.embed_tokens.weight"]
    if embed.shape[0] != text_config["vocab_size"]:
        raise ValueError(f"vocab {embed.shape[0]} vs config {text_config['vocab_size']}")

    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    shards, current, size = [], {}, 0
    for name in sorted(weights):
        tensor = weights[name].contiguous()
        nbytes = tensor.numel() * tensor.element_size()
        if current and size + nbytes > SHARD_BYTES:
            shards.append(current)
            current, size = {}, 0
        current[name], size = tensor, size + nbytes
    shards.append(current)
    index = {"metadata": {"total_size": sum(t.numel() * t.element_size() for t in weights.values())},
             "weight_map": {}}
    for i, shard in enumerate(shards, 1):
        filename = f"model-{i:05d}-of-{len(shards):05d}.safetensors"
        save_file(shard, str(target / filename), metadata={"format": "pt"})
        index["weight_map"].update({name: filename for name in shard})
    (target / "model.safetensors.index.json").write_text(json.dumps(index, indent=2))
    for name in COPY_FILES:
        if (source / name).exists():
            shutil.copy(source / name, target / name)
    (target / "generation_config.json").write_text(json.dumps(GENERATION_CONFIG, indent=2))
    checkpoints.commit()
    return {"merged_layers": merged, "tensors": len(weights), "shards": len(shards),
            "has_lm_head": "lm_head.weight" in weights, "output": str(target)}


@app.local_entrypoint()
def main(run_id: str) -> None:
    print(merge.remote(run_id))
