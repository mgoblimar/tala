"""Run the scope-B test set (Slice A + B) against an OpenAI-compatible endpoint.

Uses the same PROBE_BASE_URL / PROBE_API_KEY / PROBE_MODEL settings as the
probe (probe/.env; variables set in the shell win). For a free local run:

    PROBE_BASE_URL=http://localhost:11434/v1 PROBE_API_KEY=ollama PROBE_MODEL=gemma3:4b \
        python coder/run_eval.py --limit 3

Usage (from the project root):
    python coder/run_eval.py                 # both slices
    python coder/run_eval.py --slice B --limit 5
    python coder/run_eval.py --dry-run       # load and check the test set only
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "probe"))

from coder.icd10 import is_valid, load_code_set, normalize_code  # noqa: E402
from coder.output import parse_findings  # noqa: E402
from coder.prompt import PROMPT_VERSION, SYSTEM_PROMPT  # noqa: E402
from coder.scoring import score_dataset  # noqa: E402
from coder.testset import load_slice_a, load_slice_b  # noqa: E402
from run_probe import chat, complete, read_config  # noqa: E402

SLICE_FILES = {
    "A": ROOT / "data/test/slice_a_draft.jsonl",
    "B": ROOT / "data/test/slice_b_notes.csv",
}
CODE_FILES = [
    ROOT / "data/codes/icd10cm_2027.txt",
    ROOT / "data/codes/ph_case_rates_2024.txt",
    ROOT / "data/codes/ph_case_rates_2017.txt",
    ROOT / "data/codes/supplement.txt",
]
MAX_REPLY_TOKENS = 600
# How the instruction reaches the model:
#   chat   - system message + user note (Gemma templates fold them into one turn)
#   single - one user message "<instruction>\n\n<note>", exactly the training row
#   raw    - the training row as plain text, no chat template (/completions)
PROMPT_STYLES = ("chat", "single", "raw")
RESULTS_DIR = ROOT / "coder/results"


def load_rows(slices: list[str], limit: int | None) -> list[dict]:
    """Load the chosen slices; --limit applies to each slice separately."""
    loaders = {"A": load_slice_a, "B": load_slice_b}
    return [row for name in slices for row in loaders[name](SLICE_FILES[name])[:limit]]


def check_gold(rows: list[dict], codes: frozenset[str]) -> list[str]:
    """Problems that would make a score meaningless: duplicate ids, findings
    with no valid accepted code."""
    problems = []
    seen: set[str] = set()
    for row in rows:
        if row["id"] in seen:
            problems.append(f"{row['id']}: duplicate id")
        seen.add(row["id"])
        for finding in row["gold"]:
            if not any(is_valid(normalize_code(code), codes) for code in finding):
                problems.append(f"{row['id']}: no valid code in {finding}")
    return problems


def _run_path(model: str, style: str = "chat") -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    safe_model = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in model)
    suffix = "" if style == "chat" else f"_{style}"
    return RESULTS_DIR / f"scopeB_{safe_model}_{PROMPT_VERSION}{suffix}_{stamp}"


def ask(config: dict, text: str, style: str = "chat") -> tuple[str | None, str | None]:
    """Send one note in the chosen prompt style; return (reply, request_error)."""
    if style == "chat":
        return chat(config, SYSTEM_PROMPT, text, max_tokens=MAX_REPLY_TOKENS)
    row_text = f"{SYSTEM_PROMPT}\n\n{text}"
    if style == "single":
        return chat(config, None, row_text, max_tokens=MAX_REPLY_TOKENS)
    if style == "raw":
        return complete(config, row_text, max_tokens=MAX_REPLY_TOKENS)
    raise ValueError(f"unknown prompt style {style}")


def run(rows: list[dict], config: dict, rows_path: Path, style: str = "chat") -> list[dict]:
    """Call the model per note; each result is appended to rows_path at once,
    so a crash mid-run keeps everything already paid for."""
    results = []
    with open(rows_path, "a", encoding="utf-8") as sink:
        for row in rows:
            reply, request_error = ask(config, row["text"], style)
            predicted, parse_error = parse_findings(reply) if reply else (None, None)
            result = {**row, "reply": reply, "request_error": request_error,
                      "parse_error": parse_error, "predicted": predicted}
            results.append(result)
            sink.write(json.dumps(result, ensure_ascii=False) + "\n")
            sink.flush()
            status = "NET" if request_error else ("ERR" if predicted is None else "ok ")
            print(f"  [{status}] {row['id']} ({row['language']}): "
                  f"{predicted if predicted is not None else request_error or parse_error}")
    return results


def report(results: list[dict], codes: frozenset[str]) -> dict:
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in results:
        groups["all"].append(row)
        groups[f"slice {row['slice']}"].append(row)
        groups[f"lang {row['language']}"].append(row)
    summary = {}
    for name, rows in sorted(groups.items()):
        request_errors = sum(1 for row in rows if row["request_error"])
        summary[name] = {**score_dataset(rows, codes),
                         "request_error_rate": request_errors / len(rows)}
    print(f"\n{'group':12s} {'notes':>5s} {'cat F1':>7s} {'code F1':>8s} {'invalid':>8s} "
          f"{'bad JSON':>8s} {'net err':>7s}")
    for name, s in summary.items():
        bad_json = s["parse_failure_rate"] - s["request_error_rate"]
        print(f"{name:12s} {s['notes']:5d} {s['category']['f1']:7.2f} {s['code']['f1']:8.2f} "
              f"{s['invalid_code_rate']:8.2f} {bad_json:8.2f} {s['request_error_rate']:7.2f}")
    if summary["all"]["request_error_rate"]:
        print("\nWARNING: some requests failed; this run is not a valid baseline. Re-run.")
    return summary


def save_summary(summary: dict, model: str, run_path: Path, style: str = "chat") -> None:
    payload = {"model": model, "prompt_version": PROMPT_VERSION, "prompt_style": style,
               "summary": summary}
    path = run_path.with_suffix(".summary.json")
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nsaved {path.relative_to(ROOT)} and {run_path.with_suffix('.rows.jsonl').name}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--slice", choices=["A", "B", "all"], default="all")
    parser.add_argument("--limit", type=int, default=None, help="first N notes only")
    parser.add_argument("--dry-run", action="store_true", help="load the test set, call nothing")
    parser.add_argument("--prompt-style", choices=PROMPT_STYLES, default="chat",
                        help="chat (baselines), single or raw (match a fine-tune's training format)")
    args = parser.parse_args()

    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be 1 or more")
    slices = ["A", "B"] if args.slice == "all" else [args.slice]
    rows = load_rows(slices, args.limit)
    codes = load_code_set(*CODE_FILES)
    problems = check_gold(rows, codes)
    findings = sum(len(row["gold"]) for row in rows)
    print(f"{len(rows)} notes, {findings} findings, {len(codes)} valid codes")
    if problems:
        print("Test-set problems:\n  " + "\n  ".join(problems))
        return 1
    if args.dry_run:
        return 0

    config = read_config()
    style = args.prompt_style
    print(f"== scope B, {config['PROBE_MODEL']}, prompt {PROMPT_VERSION}, style {style} ==")
    RESULTS_DIR.mkdir(exist_ok=True)
    run_path = _run_path(config["PROBE_MODEL"], style)
    results = run(rows, config, run_path.with_suffix(".rows.jsonl"), style)
    save_summary(report(results, codes), config["PROBE_MODEL"], run_path, style)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
