"""Serve a base model on Modal as an OpenAI-compatible endpoint (vLLM).

The model is chosen at deploy time with SERVE_MODEL (default: Gemma 3 4B IT)
and baked into the image, so each model gets its own Modal app and URL.

Needs two Modal secrets:
    huggingface   -> HF_TOKEN (read token; accept the model's license on HF first)
    vllm-api-key  -> VLLM_API_KEY (any long random string; same as PROBE_API_KEY)

Deploy:
    modal deploy serve/vllm_server.py
    $env:SERVE_MODEL = "meta-llama/Llama-3.2-3B-Instruct"; modal deploy serve/vllm_server.py

Bigger or newer models (rewording teachers) need a larger GPU and a newer vLLM:
    $env:SERVE_MODEL = "google/gemma-4-31B-it"; $env:SERVE_GPU = "A100-80GB";
    $env:SERVE_VLLM_IMAGE = "vllm/vllm-openai:v0.33.0"; modal deploy serve/vllm_server.py
Without SERVE_VLLM_IMAGE the original pinned setup (vLLM 0.10.1.1) is used, so the
Gemma 3 4B baseline stays reproducible.

Base (pre-trained) models ship no chat template. Give them one from serve/chat_templates:
    $env:SERVE_MODEL = "google/gemma-3-4b-pt"; $env:SERVE_CHAT_TEMPLATE = "gemma3";
    modal deploy serve/vllm_server.py

A trained Tala checkpoint (uploaded to the "tala-checkpoints" Modal volume by the
commands tools/checkpoint.py prints) is served with SERVE_CHECKPOINT=<folder>:
    LoRA adapter  -> on top of google/gemma-3-4b-pt; set SERVE_LORA_RANK
    full weights  -> set SERVE_CHECKPOINT_FULL=1
Either way the API model name is Tala-ICD10-gemma-3-4b-pt. A chat template shipped
in the checkpoint wins over SERVE_CHAT_TEMPLATE.
"""

import os
import subprocess

import modal

DEFAULT_MODEL = "google/gemma-3-4b-it"
TALA_BASE_MODEL = "google/gemma-3-4b-pt"
TALA_NAME = "Tala-ICD10-gemma-3-4b-pt"
CHECKPOINT = os.environ.get("SERVE_CHECKPOINT", "")
CHECKPOINT_DIR = "/checkpoints"
# A Tala checkpoint is always trained from Gemma 3 4B PT, so a leftover SERVE_MODEL
# (e.g. from an IT baseline deploy) must not swap the base under the adapter.
MODEL_NAME = TALA_BASE_MODEL if CHECKPOINT else os.environ.get("SERVE_MODEL", DEFAULT_MODEL)
if CHECKPOINT:
    APP_SLUG = "tala-" + CHECKPOINT.lower()
else:
    APP_SLUG = MODEL_NAME.split("/")[-1].lower().replace(".", "-").replace("_", "-")

VLLM_PORT = 8000
MAX_MODEL_LEN = 8192          # probe prompts are short; keeps GPU memory low
GPU_TYPE = os.environ.get("SERVE_GPU", "L4")  # L4 24 GB fits 3-4B in bf16; 27-31B needs A100-80GB
VLLM_IMAGE = os.environ.get("SERVE_VLLM_IMAGE")  # e.g. "vllm/vllm-openai:v0.33.0"
CHAT_TEMPLATE = os.environ.get("SERVE_CHAT_TEMPLATE")  # e.g. "gemma3" -> chat_templates/gemma3.jinja
TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chat_templates")
REMOTE_TEMPLATE = "/root/chat_template.jinja"
IDLE_SHUTDOWN_SECONDS = 5 * 60
STARTUP_TIMEOUT_SECONDS = 20 * 60
MINUTES = 60

if VLLM_IMAGE:
    image = (
        modal.Image.from_registry(
            VLLM_IMAGE,
            # The vLLM image only ships python3; Modal looks for python.
            setup_dockerfile_commands=["RUN ln -sf /usr/bin/python3 /usr/bin/python"],
        )
        .entrypoint([])
        .env({"SERVE_MODEL": MODEL_NAME})
    )
else:
    image = (
        modal.Image.from_registry("nvidia/cuda:12.8.0-devel-ubuntu22.04", add_python="3.12")
        .entrypoint([])
        .pip_install("vllm==0.10.1.1", "huggingface_hub[hf_transfer]==0.34.4")
        .env({"HF_HUB_ENABLE_HF_TRANSFER": "1", "SERVE_MODEL": MODEL_NAME})
    )

if CHAT_TEMPLATE:
    local_template = os.path.join(TEMPLATE_DIR, f"{CHAT_TEMPLATE}.jinja")
    if not os.path.exists(local_template):
        raise SystemExit(f"No chat template {local_template}")
    image = image.env({"SERVE_CHAT_TEMPLATE_PATH": REMOTE_TEMPLATE}).add_local_file(
        local_template, REMOTE_TEMPLATE)

if CHECKPOINT:
    image = image.env({
        "SERVE_CHECKPOINT": CHECKPOINT,
        "SERVE_CHECKPOINT_FULL": os.environ.get("SERVE_CHECKPOINT_FULL", ""),
        "SERVE_LORA_RANK": os.environ.get("SERVE_LORA_RANK", "16"),
    })

hf_cache = modal.Volume.from_name("huggingface-cache", create_if_missing=True)
vllm_cache = modal.Volume.from_name("vllm-cache", create_if_missing=True)
volumes = {"/root/.cache/huggingface": hf_cache, "/root/.cache/vllm": vllm_cache}
if CHECKPOINT:
    volumes[CHECKPOINT_DIR] = modal.Volume.from_name("tala-checkpoints")

app = modal.App(f"probe-vllm-{APP_SLUG}")


@app.function(
    image=image,
    gpu=GPU_TYPE,
    secrets=[modal.Secret.from_name("huggingface"), modal.Secret.from_name("vllm-api-key")],
    volumes=volumes,
    scaledown_window=IDLE_SHUTDOWN_SECONDS,
    timeout=60 * MINUTES,
)
@modal.concurrent(max_inputs=16)
@modal.web_server(port=VLLM_PORT, startup_timeout=STARTUP_TIMEOUT_SECONDS)
def serve() -> None:
    subprocess.Popen(vllm_command(dict(os.environ)))


def vllm_command(env: dict, exists=os.path.exists) -> list[str]:
    """The vllm serve command for a base model, a LoRA checkpoint or full weights."""
    base = env["SERVE_MODEL"]
    checkpoint = env.get("SERVE_CHECKPOINT")
    folder = f"{CHECKPOINT_DIR}/{checkpoint}" if checkpoint else None
    if folder and env.get("SERVE_CHECKPOINT_FULL") == "1":
        command = ["vllm", "serve", folder, "--served-model-name", TALA_NAME]
        if not exists(f"{folder}/tokenizer_config.json"):
            command += ["--tokenizer", base]
    elif folder:
        command = ["vllm", "serve", base, "--served-model-name", base,
                   "--enable-lora", "--lora-modules", f"{TALA_NAME}={folder}",
                   "--max-lora-rank", env.get("SERVE_LORA_RANK", "16")]
    else:
        command = ["vllm", "serve", base, "--served-model-name", base]
    command += [
        "--host", "0.0.0.0",
        "--port", str(VLLM_PORT),
        "--max-model-len", str(MAX_MODEL_LEN),
        "--api-key", env["VLLM_API_KEY"],
    ]
    shipped = f"{folder}/chat_template.jinja" if folder else None
    template = shipped if shipped and exists(shipped) else env.get("SERVE_CHAT_TEMPLATE_PATH")
    if template:
        command += ["--chat-template", template]
    return command
