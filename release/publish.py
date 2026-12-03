"""Publish Tala's merged weights to Hugging Face and Kaggle, straight from the Modal volume.

The weights (~8 GB) never pass through the laptop. Every upload goes to a PRIVATE
repo/model; you make it public yourself after checking the page.

Steps (project root, PowerShell). Each Modal step costs a little; ask before running.
    1. Check the release files (free, local):
        .venv\\Scripts\\python -m release.publish
    2. Smoke test: load the weights with transformers and code two notes (L4 GPU, ~5 min):
        .venv\\Scripts\\modal.exe run release/publish.py::smoke
    3. Upload to Hugging Face (CPU; needs Modal secret "HF_UPLOAD" with a write token):
        .venv\\Scripts\\modal.exe run release/publish.py::hf --repo <hf-user>/Tala-ICD10-gemma-3-4b-pt
    3b. Check the HF repo (read-only, CPU, under a cent):
        .venv\\Scripts\\modal.exe run release/publish.py::check --repo <hf-user>/Tala-ICD10-gemma-3-4b-pt
    4. Upload to Kaggle (CPU; needs Modal secret "kaggle" with KAGGLE_API_TOKEN):
        .venv\\Scripts\\modal.exe run release/publish.py::kaggle --handle <kaggle-user>/tala-icd10/transformers/gemma-3-4b-pt
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RUN_ID = "3c7fc206-fce9-4a38-9d74-37cd1433c3c0"
VOLUME_DIR = "/checkpoints"
MERGED_DIR = f"{VOLUME_DIR}/{RUN_ID}-merged"
STAGE_DIR = "/stage"
TRANSFORMERS_VERSION = "5.13.0"  # the version that wrote config.json

WEIGHT_FILES = ("config.json", "generation_config.json", "model.safetensors.index.json",
                "model-00001-of-00002.safetensors", "model-00002-of-00002.safetensors",
                "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json",
                "chat_template.jinja")
CARD_FILES = {"README.md": "release/README.md", "NOTICE": "release/NOTICE",
              "GEMMA_TERMS.md": "release/GEMMA_TERMS.md"}
PROMPT_FILE = "tala_prompt.txt"
HF_SECRET = "HF_UPLOAD"  # Modal secret holding a Hugging Face WRITE token
HF_TOKEN_KEYS = ("HF_TOKEN", "HF_UPLOAD")
DRAFT_MARK = "<!-- DRAFT"
PLACEHOLDER_MARK = "PLACEHOLDER"
REPO_PATTERN = re.compile(r"^[A-Za-z0-9][\w.-]*/[A-Za-z0-9][\w.-]*$")
KAGGLE_PATTERN = re.compile(r"^[\w-]+/[\w-]+/[\w-]+/[\w.-]+$")

# Two fresh notes (not in the test set) for the smoke test, with codes Tala got right in hand tests.
SMOKE_NOTES = (
    ("58F, known HPN and DM2. Hirap huminga x 2 days, may irregular na pulso.\n"
     "Imp: Atrial fibrillation. T2DM. Hypertension.", {"I48", "E11", "I10"}),
    ("Bata, 6 y/o. Nagsusuka simula kagabi, sabi ng lola nausog daw.\n"
     "Walang ubo, walang sipon. Temp 38.1.", {"UNMAPPABLE", "R11"}),
)


def release_problems(card: str, terms: str) -> list[str]:
    """Everything that must be fixed in the card files before an upload."""
    problems = []
    if DRAFT_MARK in card:
        problems.append("README.md still has the DRAFT comment")
    if PLACEHOLDER_MARK in terms:
        problems.append("GEMMA_TERMS.md still has the PLACEHOLDER comment")
    if "<hf-user>" in card:
        problems.append("README.md snippet still says <hf-user>")
    for name, text in (("README.md", card), ("GEMMA_TERMS.md", terms)):
        count = text.count("TBD")
        if count:
            problems.append(f"{name} has {count} TBD left")
    if "license: gemma" not in card:
        problems.append("README.md front matter must say 'license: gemma'")
    return problems


def check_target(value: str, pattern: re.Pattern, what: str) -> str:
    if not pattern.fullmatch(value):
        raise ValueError(f"{what} looks wrong: {value!r}")
    return value


def card_payload() -> dict[str, str]:
    """Release file name -> text, read locally and shipped to Modal as data."""
    from coder.prompt import PROMPT_VERSION, SYSTEM_PROMPT

    payload = {name: (ROOT / source).read_text(encoding="utf-8") for name, source in CARD_FILES.items()}
    payload[PROMPT_FILE] = f"# Tala instruction, prompt version {PROMPT_VERSION}\n{SYSTEM_PROMPT}\n"
    return payload


def strip_header(prompt_file_text: str) -> str:
    return prompt_file_text.split("\n", 1)[1].rstrip("\n")


def codes_in(answer: str) -> set[str]:
    """ICD-10 categories (or UNMAPPABLE) in a JSON answer; empty if it isn't JSON."""
    import json

    try:
        findings = json.loads(answer)["findings"]
    except (ValueError, KeyError, TypeError):
        return set()
    return {str(f.get("icd10") or "")[:3] if f.get("icd10") != "UNMAPPABLE" else "UNMAPPABLE"
            for f in findings if isinstance(f, dict)}


def hf_token(env: dict[str, str]) -> str:
    """The write token from the HF_UPLOAD Modal secret, under whichever key name it was saved."""
    for key in HF_TOKEN_KEYS:
        if env.get(key):
            return env[key]
    raise RuntimeError(f"Modal secret {HF_SECRET!r} has none of the keys {HF_TOKEN_KEYS}")


def require_ready() -> dict[str, str]:
    payload = card_payload()
    problems = release_problems(payload["README.md"], payload["GEMMA_TERMS.md"])
    if problems:
        raise SystemExit("Not ready to upload:\n  - " + "\n  - ".join(problems))
    return payload


app = modal.App("tala-release")
checkpoints = modal.Volume.from_name("tala-checkpoints")
upload_image = modal.Image.debian_slim(python_version="3.12").pip_install(
    "huggingface_hub[hf_transfer]==0.34.4", "kagglehub==1.0.3"
).env({"HF_HUB_ENABLE_HF_TRANSFER": "1"})
smoke_image = modal.Image.debian_slim(python_version="3.12").pip_install(
    "torch==2.8.0", f"transformers=={TRANSFORMERS_VERSION}", "accelerate", "safetensors"
)


def stage(payload: dict[str, str]) -> str:
    """Copy weights + card files into one folder inside the container."""
    import shutil

    stage_dir = Path(STAGE_DIR)
    stage_dir.mkdir(parents=True, exist_ok=True)
    for name in WEIGHT_FILES:
        source = Path(MERGED_DIR) / name
        if not source.exists():
            raise FileNotFoundError(f"missing in the merged model: {name}")
        shutil.copy(source, stage_dir / name)
    for name, text in payload.items():
        (stage_dir / name).write_text(text, encoding="utf-8")
    return str(stage_dir)


@app.function(image=smoke_image, gpu="L4", timeout=20 * 60, volumes={VOLUME_DIR: checkpoints})
def smoke_remote(instruction: str) -> list[dict]:
    """Load with plain transformers (the card's snippet) and code the smoke notes."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(MERGED_DIR)
    model = AutoModelForCausalLM.from_pretrained(MERGED_DIR, dtype=torch.bfloat16, device_map="cuda")
    results = []
    for note, expected in SMOKE_NOTES:
        messages = [{"role": "user", "content": f"{instruction}\n\n{note}"}]
        inputs = tokenizer.apply_chat_template(messages, return_tensors="pt",
                                               return_dict=True).to(model.device)
        ids = inputs["input_ids"][0].tolist()
        bos_count = ids[:3].count(tokenizer.bos_token_id)
        output = model.generate(**inputs, max_new_tokens=256, do_sample=False)
        answer = tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
        results.append({"note": note, "answer": answer.strip(), "expected": sorted(expected),
                        "bos_count": bos_count})
    return results


@app.function(image=upload_image, cpu=4, memory=16 * 1024, timeout=60 * 60,
              volumes={VOLUME_DIR: checkpoints}, secrets=[modal.Secret.from_name(HF_SECRET)])
def hf_remote(repo: str, payload: dict[str, str]) -> str:
    import os

    from huggingface_hub import HfApi

    token = hf_token(os.environ)
    folder = stage(payload)
    api = HfApi(token=token)
    api.create_repo(repo, repo_type="model", private=True, exist_ok=True)
    if not api.repo_info(repo, repo_type="model").private:
        raise RuntimeError(f"{repo} already exists and is PUBLIC; nothing uploaded. Make it private first.")
    api.upload_folder(repo_id=repo, folder_path=folder, repo_type="model",
                      commit_message="Tala-ICD10-gemma-3-4b-pt release")
    return f"https://huggingface.co/{repo}"


@app.function(image=upload_image, timeout=5 * 60, secrets=[modal.Secret.from_name(HF_SECRET)])
def hf_check_remote(repo: str) -> dict:
    """Read-only look at the uploaded repo: visibility, files, card metadata, local vs remote card."""
    import os

    from huggingface_hub import HfApi, hf_hub_download

    api = HfApi(token=hf_token(os.environ))
    info = api.model_info(repo, files_metadata=True)
    card_path = hf_hub_download(repo, "README.md", token=api.token)
    return {
        "private": info.private,
        "files": {s.rfilename: s.size for s in info.siblings},
        "card_data": info.card_data.to_dict() if info.card_data else {},
        "card": Path(card_path).read_text(encoding="utf-8"),
    }


@app.function(image=upload_image, timeout=5 * 60, secrets=[modal.Secret.from_name(HF_SECRET)])
def hf_publish_remote(repo: str) -> bool:
    """Make the HF repo public. Returns the visibility read back afterwards (False = public)."""
    import os

    from huggingface_hub import HfApi

    api = HfApi(token=hf_token(os.environ))
    api.update_repo_settings(repo, private=False, repo_type="model")
    return api.model_info(repo).private


@app.function(image=upload_image, cpu=4, memory=16 * 1024, timeout=60 * 60,
              volumes={VOLUME_DIR: checkpoints}, secrets=[modal.Secret.from_name("kaggle")])
def kaggle_remote(handle: str, licence: str, payload: dict[str, str]) -> str:
    import kagglehub

    folder = stage(payload)
    # The Gemma Terms travel inside the files whatever licence name Kaggle shows.
    kagglehub.model_upload(handle, folder, license_name=licence,
                           version_notes="Tala-ICD10-gemma-3-4b-pt release")
    owner, model = handle.split("/")[:2]
    return f"https://www.kaggle.com/models/{owner}/{model}"


@app.local_entrypoint()
def smoke() -> None:
    instruction = strip_header(card_payload()[PROMPT_FILE])
    passed = 0
    for result in smoke_remote.remote(instruction):
        got = codes_in(result["answer"])
        ok = set(result["expected"]) <= got and result["bos_count"] == 1
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  expected {result['expected']}  got {sorted(got)}"
              f"  (BOS tokens at start: {result['bos_count']}, want 1)")
        print(f"      {result['answer'][:300]}")
    print(f"{passed}/{len(SMOKE_NOTES)} smoke notes passed with transformers {TRANSFORMERS_VERSION}")


@app.local_entrypoint()
def hf(repo: str) -> None:
    payload = require_ready()
    print("Uploaded (private):", hf_remote.remote(check_target(repo, REPO_PATTERN, "HF repo"), payload))


@app.local_entrypoint()
def check(repo: str) -> None:
    """Read-only: is the HF repo private, are all files there, does the card match the local one?"""
    result = hf_check_remote.remote(check_target(repo, REPO_PATTERN, "HF repo"))
    expected = set(WEIGHT_FILES) | set(CARD_FILES) | {PROMPT_FILE}
    print("private:", result["private"])
    for name, size in sorted(result["files"].items()):
        print(f"  {name:40s} {size or 0:>14,} bytes")
    print("missing:", sorted(expected - set(result["files"])) or "none")
    print("card metadata:", {k: result["card_data"].get(k) for k in ("license", "base_model", "pipeline_tag")})
    local_card = card_payload()["README.md"]
    print("card matches local release/README.md:", result["card"] == local_card)


@app.local_entrypoint()
def make_public(repo: str) -> None:
    """Flip the HF repo to public. Only after the owner has checked it."""
    still_private = hf_publish_remote.remote(check_target(repo, REPO_PATTERN, "HF repo"))
    print("private:", still_private, "->", "PUBLIC" if not still_private else "still private")


@app.local_entrypoint()
def kaggle(handle: str, licence: str = "Other") -> None:
    payload = require_ready()
    target = check_target(handle, KAGGLE_PATTERN, "Kaggle handle")
    print("Uploaded:", kaggle_remote.remote(target, licence, payload))
    print("Check the model page: Kaggle visibility is not verified by this script.")


if __name__ == "__main__":
    found = release_problems(*(card_payload()[n] for n in ("README.md", "GEMMA_TERMS.md")))
    print("Ready to upload." if not found else "Not ready:\n  - " + "\n  - ".join(found))
