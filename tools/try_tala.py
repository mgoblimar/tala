"""Try Tala on any clinical note and see the codes it suggests.

Tala is not a chatbot: it only turns a note into ICD-10 codes (decision support).
It runs on Modal; the first request after a while wakes it (1-3 minutes).

Usage (from the project root):
    .venv\\Scripts\\python tools/try_tala.py "45 y/o M. Lagnat x3 days. Imp: Dengue fever"
    .venv\\Scripts\\python tools/try_tala.py            # then type or paste the note, end with Ctrl+Z Enter

Set TALA_URL to the server's address; uses the API key in probe/.env.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "probe"))

from coder.icd10 import is_valid, load_code_set  # noqa: E402
from coder.output import _extract_json  # noqa: E402
from coder.run_eval import CODE_FILES, ask  # noqa: E402
from run_probe import read_config  # noqa: E402

# Full-run Tala (run 3c7fc206), merged and served by serve/vllm_server.py; TALA_URL is that server's /v1 address.
MODEL = "Tala-ICD10-gemma-3-4b-pt"


WAKE_TIMEOUT_SECONDS = 15 * 60
REQUEST_TIMEOUT_SECONDS = 120
RETRY_PAUSE_SECONDS = 5
RETRY_CODES = (303, 502, 503, 504)


def wake(base_url: str) -> None:
    """Wait until the Modal server answers /health (it sleeps when idle).

    While a sleeping app starts, Modal answers with repeated "303 See Other"
    redirects to the same URL; urllib gives up after 10 of them, so keep
    asking until it answers 200 or the deadline passes.
    """
    health = base_url.rstrip("/").removesuffix("/v1") + "/health"
    print("Waking Tala (can take a few minutes if it was asleep)...")
    deadline = time.monotonic() + WAKE_TIMEOUT_SECONDS
    while True:
        try:
            with urllib.request.urlopen(health, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                if response.status == 200:
                    print("Asking Tala...")
                    return
        except urllib.error.HTTPError as error:
            if error.code not in RETRY_CODES:
                sys.exit(f"Couldn't wake Tala: HTTP {error.code}")
        except OSError:
            pass  # timeouts and dropped connections while the container starts
        if time.monotonic() > deadline:
            sys.exit("Tala didn't wake up within 15 minutes; check the app on modal.com")
        print("  still starting...")
        time.sleep(RETRY_PAUSE_SECONDS)


def main() -> int:
    note = " ".join(sys.argv[1:]).strip() or sys.stdin.read().strip()
    if not note:
        sys.exit("Give a note, e.g.: tools/try_tala.py \"Imp: Dengue fever\"")
    if not os.environ.get("TALA_URL"):
        sys.exit("Set TALA_URL to your Tala server's address, ending in /v1 (deploy it with serve/vllm_server.py).")
    os.environ["PROBE_BASE_URL"] = os.environ["TALA_URL"]
    os.environ["PROBE_MODEL"] = MODEL
    config = read_config()
    wake(config["PROBE_BASE_URL"])
    reply, error = ask(config, note, "single")
    if error:
        sys.exit(f"Request failed: {error}")
    value = _extract_json(reply)
    findings = value.get("findings") if isinstance(value, dict) else None
    if not isinstance(findings, list):
        print(f"Tala's reply wasn't valid JSON:\n{reply}")
        return 1
    codes = load_code_set(*CODE_FILES)
    if not findings:
        print("No codable findings.")
    for item in findings:
        code = str(item.get("icd10", ""))
        mark = "" if code == "UNMAPPABLE" or is_valid(code, codes) else "   <- not a valid ICD-10 code"
        print(f"  {item.get('mention', '')!s:40} {code}{mark}")
    print("\nRaw reply:", json.dumps(value, ensure_ascii=False))
    print("Decision support only: check every code before using it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
