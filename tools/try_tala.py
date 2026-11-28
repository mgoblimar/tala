"""Try Tala on any clinical note and see the codes it suggests.

Tala is not a chatbot: it only turns a note into ICD-10 codes (decision support).
It runs on Modal; the first request after a while wakes it (1-3 minutes).

Usage (from the project root):
    .venv\\Scripts\\python tools/try_tala.py "45 y/o M. Lagnat x3 days. Imp: Dengue fever"
    .venv\\Scripts\\python tools/try_tala.py            # then type or paste the note, end with Ctrl+Z Enter

Uses the API key in probe/.env. Set TALA_URL to try another deployment.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "probe"))

from coder.icd10 import is_valid, load_code_set  # noqa: E402
from coder.output import _extract_json  # noqa: E402
from coder.run_eval import CODE_FILES, ask  # noqa: E402
from run_probe import read_config  # noqa: E402

# Full-run Tala (run 3c7fc206), merged and served by serve/vllm_server.py.
DEFAULT_URL = "https://mgoblimar--probe-vllm-tala-3c7fc206-fce9-4a38-9d74-37cd1-f13731.us-east.modal.run/v1"
MODEL = "Tala-ICD10-gemma-3-4b-pt"


WAKE_TIMEOUT_SECONDS = 15 * 60


def wake(base_url: str) -> None:
    """Wait until the Modal server answers /health (it sleeps when idle)."""
    health = base_url.rstrip("/").removesuffix("/v1") + "/health"
    print("Waking Tala (can take a few minutes if it was asleep)...")
    try:
        with urllib.request.urlopen(health, timeout=WAKE_TIMEOUT_SECONDS) as response:
            if response.status != 200:
                sys.exit(f"Tala isn't healthy: HTTP {response.status}")
    except OSError as error:
        sys.exit(f"Couldn't wake Tala: {error}")
    print("Asking Tala...")


def main() -> int:
    note = " ".join(sys.argv[1:]).strip() or sys.stdin.read().strip()
    if not note:
        sys.exit("Give a note, e.g.: tools/try_tala.py \"Imp: Dengue fever\"")
    os.environ["PROBE_BASE_URL"] = os.environ.get("TALA_URL", DEFAULT_URL)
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
