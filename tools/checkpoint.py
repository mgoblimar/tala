"""Unpack and inspect a trained checkpoint downloaded from Adaption.

The .tgz layout isn't documented, so this finds out what it is:
  - LoRA adapter  (adapter_config.json + adapter weights) -> served on top of the base model
  - full weights  (config.json + *.safetensors)          -> served on its own
and whether it carries a chat template (base Gemma PT doesn't).

The archive is untrusted input: members with absolute paths, "..", ":" (drives,
NTFS streams), Windows reserved names, links or device files are refused, and
extraction uses Python's "data" filter.

Usage (from the project root):
    .venv\\Scripts\\python tools/checkpoint.py checkpoints/<run_id>.tgz
    -> unpacks into checkpoints/<run_id>/ and prints the next commands
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path, PurePosixPath

BASE_MODEL = "google/gemma-3-4b-pt"
SERVED_NAME = "Tala-ICD10-gemma-3-4b-pt"
VOLUME = "tala-checkpoints"
WEIGHT_SUFFIXES = (".safetensors", ".bin")
DEFAULT_LORA_RANK = 16
VLLM_LORA_RANKS = (8, 16, 32, 64, 128, 256, 320, 512)
ZSTD_MAGIC = bytes.fromhex("28b52ffd")
SAFE_NAME = re.compile(r"^[A-Za-z0-9_-]+$")
WINDOWS_RESERVED = re.compile(r"^(con|prn|aux|nul|com\d|lpt\d)(\..*)?$", re.IGNORECASE)
NON_TEXT_MODULE_HINTS = ("vision", "multi_modal", "projector")
PROCESSOR_FILES = ("preprocessor_config.json", "processor_config.json")
SERVE_VARS = ("SERVE_MODEL", "SERVE_CHAT_TEMPLATE", "SERVE_CHECKPOINT",
              "SERVE_CHECKPOINT_FULL", "SERVE_LORA_RANK", "SERVE_GPU", "SERVE_VLLM_IMAGE")


class UnsafeArchive(ValueError):
    """The archive contains a member that could write outside the target folder."""


def _unsafe_part(part: str) -> bool:
    return (":" in part or WINDOWS_RESERVED.match(part) is not None
            or (part not in (".", "") and part != part.rstrip(". ")))


def check_members(members: list[tarfile.TarInfo]) -> None:
    """Raise UnsafeArchive for any member that isn't a plain file or folder inside the target."""
    for member in members:
        path = PurePosixPath(member.name.replace("\\", "/"))
        if path.is_absolute() or ".." in path.parts or any(_unsafe_part(p) for p in path.parts):
            raise UnsafeArchive(f"unsafe path in archive: {member.name}")
        if not (member.isfile() or member.isdir()):
            raise UnsafeArchive(f"links and special files are not allowed: {member.name}")


def is_zstd(archive: Path) -> bool:
    """Adaption's download is a zstd-compressed tar despite the .tgz name."""
    with open(archive, "rb") as handle:
        return handle.read(4) == ZSTD_MAGIC


def system_tar() -> Path:
    """Windows' built-in bsdtar (it reads zstd; Python 3.12's tarfile doesn't)."""
    tar = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "tar.exe"
    if not tar.exists():
        raise UnsafeArchive("zstd archive, and Windows tar.exe wasn't found to read it")
    return tar


def zstd_to_plain_tar(archive: Path, plain: Path) -> None:
    """Re-pack a .tar.zst into an uncompressed .tar without extracting any file."""
    result = subprocess.run([str(system_tar()), "-cf", str(plain), f"@{archive}"],
                            capture_output=True, text=True, check=False)
    if result.returncode != 0:
        plain.unlink(missing_ok=True)
        raise tarfile.TarError(f"tar.exe couldn't read the zstd archive: {result.stderr.strip()}")


def extract(archive: Path, target: Path) -> None:
    """Unpack archive into a new target folder after checking every member."""
    if target.exists():
        raise FileExistsError(f"{target} already exists; delete it first so old files don't mix in")
    plain = None
    if is_zstd(archive):
        plain = archive.with_name(archive.name + ".plain.tar")
        zstd_to_plain_tar(archive, plain)
    try:
        with tarfile.open(plain or archive, "r:*") as tar:
            members = tar.getmembers()
            check_members(members)
            target.mkdir(parents=True)
            tar.extractall(target, members=members, filter="data")
    finally:
        if plain is not None:
            plain.unlink(missing_ok=True)


def _find(root: Path, name: str) -> Path | None:
    """Shallowest file called name under root (the archive may wrap everything in a folder)."""
    matches = sorted(root.rglob(name), key=lambda p: len(p.parts))
    return matches[0] if matches else None


def _read_json(path: Path | None) -> dict:
    if path is None:
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def chat_template_text(folder: Path) -> str | None:
    """The chat template shipped in folder, if any."""
    jinja = folder / "chat_template.jinja"
    if jinja.exists():
        return jinja.read_text(encoding="utf-8")
    template = _read_json(folder / "chat_template.json").get("chat_template")
    template = template or _read_json(folder / "tokenizer_config.json").get("chat_template")
    return template if isinstance(template, str) and template else None


def has_chat_template(folder: Path) -> bool:
    """True if the tokenizer files in folder define a chat template."""
    return chat_template_text(folder) is not None


def save_chat_template(folder: Path) -> bool:
    """Write the shipped template to folder/chat_template.jinja so the server can use it.

    Returns True if the template uses Gemma's turn markers, like ours.
    """
    text = chat_template_text(folder)
    if text is None:
        return False
    jinja = folder / "chat_template.jinja"
    if not jinja.exists():
        jinja.write_text(text, encoding="utf-8")
    return "<start_of_turn>" in text


def _as_int(value, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def lora_rank(config: dict) -> int:
    """Largest LoRA rank in the adapter, including per-layer overrides."""
    pattern = config.get("rank_pattern") or {}
    ranks = [_as_int(config.get("r"), DEFAULT_LORA_RANK)]
    ranks += [_as_int(v, 0) for v in pattern.values()] if isinstance(pattern, dict) else []
    return max(ranks)


def lora_problems(config: dict) -> list[str]:
    """Adapter features vLLM's Gemma 3 LoRA support can't load."""
    problems = []
    targets = config.get("target_modules") or []
    targets = [targets] if isinstance(targets, str) else list(targets)
    if any(hint in str(t) for t in targets for hint in NON_TEXT_MODULE_HINTS):
        problems.append("targets vision/projector modules")
    for key in ("modules_to_save", "use_dora", "alpha_pattern"):
        if config.get(key):
            problems.append(f"uses {key}")
    return problems


def _weights(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.iterdir() if p.suffix in WEIGHT_SUFFIXES)


def detect(root: Path) -> dict:
    """Describe what kind of checkpoint is under root."""
    adapter = _find(root, "adapter_config.json")
    if adapter is not None:
        config = _read_json(adapter)
        folder = adapter.parent
        return {
            "kind": "lora",
            "folder": folder,
            "base_model": config.get("base_model_name_or_path"),
            "lora_rank": lora_rank(config),
            "target_modules": config.get("target_modules"),
            "lora_problems": lora_problems(config),
            "weights": _weights(folder),
            "chat_template": has_chat_template(folder),
        }
    config_path = _find(root, "config.json")
    if config_path is not None and _weights(config_path.parent):
        folder = config_path.parent
        config = _read_json(config_path)
        return {
            "kind": "full",
            "folder": folder,
            "base_model": config.get("_name_or_path"),
            "architectures": config.get("architectures"),
            "weights": _weights(folder),
            "processor_files": [f for f in PROCESSOR_FILES if (folder / f).exists()],
            "chat_template": has_chat_template(folder),
        }
    return {"kind": "unknown", "folder": root,
            "files": sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())[:40]}


def vllm_lora_rank(rank: int) -> int:
    """vLLM only accepts certain max ranks; round up to the nearest allowed one."""
    for allowed in VLLM_LORA_RANKS:
        if rank <= allowed:
            return allowed
    raise ValueError(f"LoRA rank {rank} is larger than vLLM supports")


def next_commands(info: dict, name: str) -> list[str]:
    """PowerShell commands to upload, (for a LoRA) merge, and serve this checkpoint on Modal.

    Adaption's LoRA targets text-only Gemma, so it is merged into Google's PT
    weights (serve/merge_lora.py) and served as full weights. Every SERVE_*
    variable is cleared first, so settings left from an earlier deploy in the
    same window can't change what gets served.
    """
    if not SAFE_NAME.match(name):
        raise ValueError(f"unexpected checkpoint name {name!r}")
    folder = info["folder"].as_posix()
    upload = f".venv\\Scripts\\modal.exe volume put {VOLUME} \"{folder}\" /{name}"
    reset = "Remove-Item " + ",".join(f"Env:{v}" for v in SERVE_VARS) + " -ErrorAction SilentlyContinue"
    served = f"{name}-merged" if info["kind"] == "lora" else name
    env = [reset, f'$env:SERVE_CHECKPOINT = "{served}"', '$env:SERVE_CHECKPOINT_FULL = "1"']
    if not info["chat_template"]:
        env.append('$env:SERVE_CHAT_TEMPLATE = "gemma3"')
    deploy = "; ".join(env) + "; .venv\\Scripts\\modal.exe deploy serve/vllm_server.py"
    commands = [f".venv\\Scripts\\modal.exe volume create {VOLUME}   # once; an error saying it exists is fine",
                upload]
    if info["kind"] == "lora":
        commands.append(f".venv\\Scripts\\modal.exe run serve/merge_lora.py --run-id {name}")
    return commands + [deploy]


def _warnings(info: dict) -> list[str]:
    warnings = []
    base = info.get("base_model") or ""
    if base and base.rstrip("/").split("/")[-1] != BASE_MODEL.split("/")[-1]:
        warnings.append(f"base model is {base}, expected {BASE_MODEL}")
    if info["kind"] == "lora":
        warnings += [f"adapter {p}; vLLM may refuse it" for p in info.get("lora_problems", [])]
        if info.get("lora_rank", 0) > VLLM_LORA_RANKS[-1]:
            warnings.append(f"LoRA rank {info['lora_rank']} is larger than vLLM supports")
    if info["kind"] == "full" and not info.get("processor_files"):
        warnings.append("no processor config; the server may need the base model's processor files")
    return warnings


def report(info: dict) -> list[str]:
    """Human-readable lines about the checkpoint, with warnings."""
    lines = [f"kind: {info['kind']}", f"folder: {info['folder']}"]
    for key in ("base_model", "lora_rank", "target_modules", "architectures", "weights",
                "processor_files", "files"):
        if key in info:
            lines.append(f"{key}: {info[key]}")
    if info["kind"] == "unknown":
        lines.append("WARNING: no adapter_config.json or config.json + weights found. Send Claude this list.")
        return lines
    lines.append(f"chat template included: {info['chat_template']}")
    if not info["chat_template"]:
        lines.append("note: no chat template, so it will be served with serve/chat_templates/gemma3.jinja")
    elif not info.get("gemma_turns"):
        lines.append("note: its chat template isn't Gemma's (Adaption ships an [INST] one); score with "
                     "coder/run_eval.py --prompt-style single")
    lines += [f"WARNING: {w}. Send Claude this output before serving." for w in _warnings(info)]
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("archive", type=Path, help="checkpoints/<run_id>.tgz")
    args = parser.parse_args()
    if not args.archive.exists():
        sys.exit(f"No such file: {args.archive}")
    name = args.archive.name.split(".")[0]
    if not SAFE_NAME.match(name):
        sys.exit(f"Rename the file to <run_id>.tgz (letters, digits, - and _ only): {args.archive.name}")
    target = args.archive.with_name(name)
    try:
        extract(args.archive, target)
    except (UnsafeArchive, tarfile.TarError, FileExistsError) as error:
        sys.exit(f"Refused to unpack: {error}")
    info = detect(target)
    if info["kind"] != "unknown":
        info["gemma_turns"] = save_chat_template(info["folder"])
    print("\n".join(report(info)))
    if info["kind"] != "unknown" and not (info["kind"] == "lora"
                                          and info["lora_rank"] > VLLM_LORA_RANKS[-1]):
        print("\nNext (PowerShell, project root):")
        print("\n".join(next_commands(info, name)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
