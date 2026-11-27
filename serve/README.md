# Serving a base model on Modal

`vllm_server.py` runs a base model with vLLM on a Modal L4 GPU and exposes an OpenAI-compatible API that `probe/run_probe.py` can call. It shuts down after 5 idle minutes, so you only pay while probing.

## One-time setup

1. In Modal, create two secrets:
   - `huggingface` (Hugging Face template): `HF_TOKEN` = a read token
   - `vllm-api-key` (Custom): `VLLM_API_KEY` = a long random string
2. On huggingface.co, accept the license for each model you will serve (Gemma is usually instant; Llama is reviewed by Meta).
3. Install the Modal client and log in (opens your browser):

```powershell
pip install modal
```

```powershell
modal setup
```

## Deploy

Gemma 3 4B (the default):

```powershell
modal deploy serve/vllm_server.py
```

Llama 3.2 3B, as a separate app with its own URL:

```powershell
$env:SERVE_MODEL = "meta-llama/Llama-3.2-3B-Instruct"; modal deploy serve/vllm_server.py; Remove-Item Env:SERVE_MODEL
```

Each deploy prints a URL like `https://<workspace>--probe-vllm-gemma-3-4b-it-serve.modal.run`.

## Point the probe at it

In `probe/.env`:

```
PROBE_BASE_URL=https://<workspace>--probe-vllm-gemma-3-4b-it-serve.modal.run/v1
PROBE_API_KEY=<same value as VLLM_API_KEY>
PROBE_MODEL=google/gemma-3-4b-it
```

## Warm it up first

The first request after a deploy or idle shutdown downloads and loads the model, which can take several minutes, longer than the probe's 90-second request timeout. Wake it with a health check that waits up to 15 minutes:

```powershell
Invoke-WebRequest "https://<your-url>/health" -TimeoutSec 900
```

When that returns 200, run the probe:

```powershell
python probe/run_probe.py --suite all --limit 3
```

## Notes

- vLLM 0.10.1.1 and the CUDA 12.8 base image are pinned. If the build fails on Gemma 3, try a newer vLLM release.
- Weights are cached in the `huggingface-cache` Modal volume, so later cold starts skip the download.
- Check spend in the Modal dashboard. Stop an app with `modal app stop probe-vllm-<slug>`.
