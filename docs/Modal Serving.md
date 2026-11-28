---
tags: [build, infra]
path: serve/
updated: 2026-11-27
---

# Modal Serving

Back to [[00 Home]] · Code in `serve/vllm_server.py` · Used by [[Baseline Probe]]

Runs a base model with vLLM on a Modal **L4** GPU behind an OpenAI-compatible API. Full precision (bf16), matching what Adaption fine-tunes. Shuts down after 5 idle minutes.

## Secrets (Modal → Secrets)
| Secret name | Key | Value |
|---|---|---|
| `huggingface` | `HF_TOKEN` | Hugging Face read token |
| `vllm-api-key` | `VLLM_API_KEY` | Random string; same as `PROBE_API_KEY` |

Accept each model's license on Hugging Face first. Gemma: usually instant. Llama: reviewed by Meta (pending as of 2026-11-27).

## Cost guardrails
- Usage limit set below the **$100** free credits (recommended $95); spend limit **$0**. Confirm in Settings → Usage & Billing.
- L4 ≈ $0.000222/s ≈ $0.80/hour (Modal pricing page, 2026-11-27).
- Stop after each session: `modal app stop probe-vllm-gemma-3-4b-it`

## Deploy
```powershell
.\.venv\Scripts\Activate.ps1
modal deploy serve/vllm_server.py
```
Another model:
```powershell
$env:SERVE_MODEL = "meta-llama/Llama-3.2-3B-Instruct"; modal deploy serve/vllm_server.py; Remove-Item Env:SERVE_MODEL
```
Base (PT) models have no chat template; add Gemma 3's:
```powershell
$env:SERVE_MODEL = "google/gemma-3-4b-pt"; $env:SERVE_CHAT_TEMPLATE = "gemma3"; modal deploy serve/vllm_server.py
```
After a redeploy, warm containers keep the old settings: `modal app stop -y <app>` first, then deploy.

## Warm up, then probe
```powershell
Invoke-WebRequest "<url>/health" -TimeoutSec 900
python probe/run_probe.py --suite all
```

## Known risks
- vLLM `0.10.1.1` is pinned; if the Gemma 3 build fails, try a newer release.
- First start downloads weights (several minutes); later starts use the `huggingface-cache` volume.
