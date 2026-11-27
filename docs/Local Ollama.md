---
tags: [build, infra]
updated: 2026-11-27
---

# Local Ollama

Back to [[00 Home]] · Alternative to [[Modal Serving]]

Free, no card. Runs on the laptop (RTX 3050, 4 GB VRAM). Installed models: `gemma3:4b`, `llama3.2` (3B).

## Configure `probe/.env`
```
PROBE_BASE_URL=http://localhost:11434/v1
PROBE_API_KEY=ollama
PROBE_MODEL=gemma3:4b
```
Ollama ignores the key; the runner just needs one set.

## Trade-off
Ollama models are 4-bit quantized, so scores differ slightly from the full-precision model Adaption fine-tunes. Fine for **choosing the idea**. For final submission numbers, run baseline and fine-tuned the same way (both Modal, or both Ollama via GGUF).
