---
tags: [guide, training, adaption]
updated: 2026-11-28
---

# Adaption Pilot Guide

Back to [[00 Home]] · Related: [[Adaption Platform]], [[Data Plan]], [[Model Choices]]

**Goal of the pilot:** train once on a small sample to learn (1) how many credits a run costs and (2) that the whole flow works, before spending on the full run.

| | Pilot | Full run (after the pilot) |
|---|---|---|
| File | `data/train/train_v1_pilot.csv` — 1,200 rows, same language/type mix as the full set | `data/train/train_v2.csv` — 6,864 rows (v1 + 66 more conditions) |
| Model | `google/gemma-3-4b-pt` (Adaption has no 4B IT) | same |
| Iterations | 1 | 3 (default) |
| Augmentation | none | none (decide after pilot) |

Adaption's docs don't give a credit estimate before training, so **the pilot is how we measure cost**.

> [!warning] Your key stays with you
> Never paste the Adaption API key into chat, a file in this project, or a commit. It only goes into the PowerShell window as shown below, and disappears when you close that window.

## Steps

### 1. Note your credit balance
Sign in at **adaptionlabs.ai/app** and write down your current credit balance (or take a screenshot). After the pilot, the difference is the cost.

### 2. Create an API key
In the app: **Settings → API keys** → create a key → copy it. It's shown only once.

### 3. Install Adaption's Python library (once)
Open PowerShell in the project folder (`D:\Projects\UPM\Hackathon\Adaptive Intelligence Challenge`).

```powershell
.venv\Scripts\pip install adaption==0.19.0
```

### 4. Put the key in this PowerShell window
Replace the text in quotes with your key. Nothing is saved to disk.

```powershell
$env:ADAPTION_API_KEY = "paste-your-key-here"
```
Then clear the screen so the key isn't left showing (masked input with `Read-Host -MaskInput` didn't paste reliably):

```powershell
Clear-Host
```
Use a PowerShell window from the Start menu, not the Terminal panel inside the Claude app.

### 5. Check the model is available
```powershell
.venv\Scripts\python tools/adaption_run.py models
```
Look for `google/gemma-3-4b-pt` in the list. (Adaption doesn't offer `gemma-3-4b-it`.)

### 6. Upload the pilot file
It asks you to type `yes`, then uploads and waits until Adaption has processed it.

```powershell
.venv\Scripts\python tools/adaption_run.py upload data/train/train_v1_pilot.csv
```
It prints a **dataset_id**. It's also saved in `adaption_runs.log`.

### 7. Start the pilot training (spends credits)
Replace `<dataset_id>` with the id from step 6. It asks you to type `yes`.

```powershell
.venv\Scripts\python tools/adaption_run.py start <dataset_id> --iterations 1
```
It prints a **run id** (also in `adaption_runs.log`).

### 8. Check progress
Run this now and then. Training time isn't documented; expect tens of minutes to a few hours.

```powershell
.venv\Scripts\python tools/adaption_run.py status <run_id>
```
You can also watch it in the app on the **AutoScientist** tab.

### 9. When it says `succeeded`
1. Note the new credit balance → cost of the pilot.
2. Download the trained model:
```powershell
.venv\Scripts\python tools/adaption_run.py download <run_id>
```
It saves to `checkpoints/<run_id>.tgz` (not committed to git).

### 10. Unpack and check the download
The file is named `.tgz` but is zstd-compressed; the script opens it with Windows' built-in `tar.exe`.
```powershell
.\.venv\Scripts\python.exe tools/checkpoint.py checkpoints/<run_id>.tgz
```
It safely unpacks into `checkpoints/<run_id>/` and prints what it found: **LoRA adapter** or **full weights**, the base model, whether a chat template is included, and the Modal commands for the next step. Warnings in capitals mean: stop and send Claude the output. If it says the folder already exists, delete `checkpoints/<run_id>/` and run it again.

### 11. Tell Claude
Send: the **best win rate** from step 8, the **credits used**, and the output of step 10. Don't send the key. Claude then:
- uploads the checkpoint to Modal (`tala-checkpoints` volume), merges the LoRA into Google's Gemma 3 4B PT (`serve/merge_lora.py`), and serves the merged model as `Tala-ICD10-gemma-3-4b-pt` (`serve/vllm_server.py`, `SERVE_CHECKPOINT=<run_id>-merged`, `SERVE_CHECKPOINT_FULL=1`);
- scores it with `--prompt-style single` (the `[INST]` format Adaption trained with);
- runs the same 83-note test (`coder/run_eval.py` with `PROBE_MODEL` = `Tala-ICD10-gemma-3-4b-pt`) against the baselines (PT 0.00, IT 0.33);
- estimates the full run's cost from the pilot and prepares the full-run command.

## Full run (after the pilot)

The pilot (1,200 rows, 1 epoch) scored **0.58** vs Google's IT **0.33**, with training loss still falling. The pilot's error analysis showed v1 covers only 78 codes, so the full run uses **training set v2: 6,864 rows, 144 codes** (see [[Data Plan]]) and up to **3 iterations**.

Same PowerShell window rules as above: Start-menu window, set the key, `Clear-Host`.

### F1. Note your credit balance
The pilot left it at 1,250. Write it down again now.

### F2. Upload the full set
```powershell
.\.venv\Scripts\python.exe tools/adaption_run.py upload data/train/train_v2.csv
```
Note the new **dataset_id**.

### F3. See the settings AutoScientist would pick (free, launches nothing)
```powershell
.\.venv\Scripts\python.exe tools/adaption_run.py recommend <dataset_id>
```
Send Claude what it prints, mainly `n_epochs`.

### F4. Start (spends credits)
- If F3 says **`n_epochs: 1.0`** → one pass looked too short in the pilot, so ask for 2:
```powershell
.\.venv\Scripts\python.exe tools/adaption_run.py start <dataset_id> --iterations 3 --epochs 2
```
- If F3 says **2 or more** → let AutoScientist choose:
```powershell
.\.venv\Scripts\python.exe tools/adaption_run.py start <dataset_id> --iterations 3
```
It stops early if it reaches the 0.70 win-rate target. Running the same start command twice returns the same run instead of paying twice.

### F5. Then as before
`status` → when `succeeded`, note credits used → `download` → `tools/checkpoint.py` → send Claude the output. Claude merges, serves and scores it against the pilot (0.58).

## If something goes wrong
- **"Set ADAPTION_API_KEY first"** → redo step 4 in the same window.
- **"Install the SDK first"** → redo step 3.
- **Any other error** → copy the error text (it never contains your key) and send it. The helper was written from Adaption's docs but couldn't be tested without your account, so a renamed field is possible.
- **Wrong file or settings after starting** → in the app, cancel the run on the AutoScientist tab.

## Notes for the AMA (Dec 3)
- What does one AutoScientist iteration cost for ~1,000 / ~4,500 rows on Gemma 3 4B?
- How is the win rate judged, and can we supply our own scorer (JSON validity + ICD-10 match)?
- `data_format="instruction"` vs `"chat"` for instruction/response data — which do they recommend?
