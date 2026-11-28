"""Run the baseline probe against any OpenAI-compatible chat endpoint.

Environment variables:
    PROBE_BASE_URL  e.g. https://<your-modal-app>.modal.run/v1
    PROBE_API_KEY   the provider's key (never commit it)
    PROBE_MODEL     the model id as the provider names it

Usage:
    python run_probe.py --suite all
    python run_probe.py --suite coding --limit 5
    python run_probe.py --dry-run
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from scoring import (
    CODING_SYSTEM_PROMPT,
    IMCI_SYSTEM_PROMPT,
    score_coding,
    score_imci,
)

HERE = Path(__file__).resolve().parent
REQUEST_TIMEOUT_SECONDS = 90
MAX_REPLY_TOKENS = 200

SUITES = {
    "coding": {
        "file": HERE / "coding_cases.jsonl",
        "system": CODING_SYSTEM_PROMPT,
        "score": lambda reply, case: score_coding(reply, case["accepted"]),
    },
    "imci": {
        "file": HERE / "imci_cases.jsonl",
        "system": IMCI_SYSTEM_PROMPT,
        "score": lambda reply, case: score_imci(reply, case["expected_color"]),
    },
}


def load_cases(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def parse_env_file(text: str) -> dict[str, str]:
    """Parse KEY=VALUE lines; skip blanks, comments and empty values."""
    values = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip('"').strip("'")
        if key.strip() and value:
            values[key.strip()] = value
    return values


def load_env_file(path: Path = HERE / ".env") -> None:
    """Load probe/.env if present; variables already set in the shell win."""
    if not path.exists():
        return
    for key, value in parse_env_file(path.read_text(encoding="utf-8")).items():
        os.environ.setdefault(key, value)


def read_config():
    load_env_file()
    names = ("PROBE_BASE_URL", "PROBE_API_KEY", "PROBE_MODEL")
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        sys.exit(f"Missing environment variables: {', '.join(missing)}")
    return {name: os.environ[name] for name in names}


def _post(config, path, body, read_text):
    """POST a JSON body to the endpoint; return (text, error_message)."""
    url = config["PROBE_BASE_URL"].rstrip("/") + path
    request = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                     headers={
                                         "Content-Type": "application/json",
                                         "Authorization": f"Bearer {config['PROBE_API_KEY']}",
                                     })
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read().decode("utf-8"))
        content = read_text(payload)
        return (content, None) if content else (None, "empty content")
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:300]
        return None, f"HTTP {error.code}: {detail}"
    except (OSError, KeyError, IndexError, TypeError, ValueError) as error:
        # OSError covers URLError, timeouts and dropped connections.
        return None, f"{type(error).__name__}: {error}"


def chat(config, system_prompt, user_text, max_tokens=MAX_REPLY_TOKENS, temperature=0,
         extra=None):
    """Call /chat/completions once; return (reply_text, error_message).

    With system_prompt None or "", only the user message is sent.
    """
    messages = [{"role": "system", "content": system_prompt}] if system_prompt else []
    messages.append({"role": "user", "content": user_text})
    body = {"model": config["PROBE_MODEL"], "messages": messages,
            "temperature": temperature, "max_tokens": max_tokens, **(extra or {})}
    return _post(config, "/chat/completions", body,
                 lambda payload: payload["choices"][0]["message"]["content"])


def complete(config, prompt, max_tokens=MAX_REPLY_TOKENS, temperature=0):
    """Call /completions once with raw text (no chat template); return (text, error)."""
    body = {"model": config["PROBE_MODEL"], "prompt": prompt,
            "temperature": temperature, "max_tokens": max_tokens}
    return _post(config, "/completions", body, lambda payload: payload["choices"][0]["text"])


def run_suite(name, config, limit):
    suite = SUITES[name]
    cases = load_cases(suite["file"])[:limit]
    rows = []
    for case in cases:
        reply, error = chat(config, suite["system"], case["text"])
        predicted, correct = suite["score"](reply, case) if reply else (None, False)
        rows.append({**case, "reply": reply, "error": error,
                     "predicted": predicted, "correct": correct})
        mark = "ok " if correct else ("ERR" if error else "no ")
        print(f"  [{mark}] {case['id']} ({case['language']}): {predicted}")
    return rows


def summarize(name, rows):
    by_language = defaultdict(lambda: [0, 0])
    for row in rows:
        by_language[row["language"]][0] += int(row["correct"])
        by_language[row["language"]][1] += 1
    total = sum(int(row["correct"]) for row in rows)
    errors = sum(1 for row in rows if row["error"])
    print(f"\n{name}: {total}/{len(rows)} correct ({errors} request errors)")
    for language, (right, count) in sorted(by_language.items()):
        print(f"  {language:8s} {right}/{count}")


def save(name, rows, model):
    out_dir = HERE / "results"
    out_dir.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    safe_model = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in model)
    path = out_dir / f"{name}_{safe_model}_{stamp}.jsonl"
    with open(path, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"  saved {path.relative_to(HERE)}")


def dry_run(suite_names):
    for name in suite_names:
        cases = load_cases(SUITES[name]["file"])
        languages = sorted({case["language"] for case in cases})
        print(f"{name}: {len(cases)} cases, languages: {', '.join(languages)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--suite", choices=["coding", "imci", "all"], default="all")
    parser.add_argument("--limit", type=int, default=None, help="run only the first N cases")
    parser.add_argument("--dry-run", action="store_true", help="validate cases, call nothing")
    args = parser.parse_args()

    suite_names = list(SUITES) if args.suite == "all" else [args.suite]
    if args.dry_run:
        dry_run(suite_names)
        return

    config = read_config()
    for name in suite_names:
        print(f"\n== {name} ({config['PROBE_MODEL']}) ==")
        rows = run_suite(name, config, args.limit)
        summarize(name, rows)
        save(name, rows, config["PROBE_MODEL"])


if __name__ == "__main__":
    main()
