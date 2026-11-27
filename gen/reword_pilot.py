"""Pilot: reword the same template notes with one teacher model and validate them.

Uses PROBE_API_KEY from probe/.env (the shared vLLM key). The teacher's URL and
model id are given on the command line, so several teachers can be compared on
the identical rows (same --seed and --n).

Usage (from the project root):
    python gen/reword_pilot.py --base-url https://<ws>--probe-vllm-<slug>-serve.us-east.modal.run/v1 \
        --model aisingapore/Gemma-SEA-LION-v4-27B-IT --n 50
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "probe"))

from gen.generate import generate, load_concepts  # noqa: E402
from gen.reword import build_reword_prompt, validate_reword  # noqa: E402
from run_probe import chat, load_env_file  # noqa: E402

RESULTS_DIR = ROOT / "gen/results"
TERMS = ROOT / "data/lexicon/terms.csv"
SYSTEM = "You are a careful medical writing assistant. Follow the rules exactly."
TEMPERATURE = 0.7
MAX_TOKENS = 300
WORKERS = 8


def load_lexicon() -> dict[str, str]:
    with open(TERMS, encoding="utf-8-sig", newline="") as handle:
        return {row["term"]: row["concept"] for row in csv.DictReader(handle)}


def reword_one(row: dict, config: dict, extra: dict | None, lexicon: dict[str, str]) -> dict:
    reply, error = chat(config, SYSTEM, build_reword_prompt(row), max_tokens=MAX_TOKENS,
                        temperature=TEMPERATURE, extra=extra)
    if reply is None:
        return {"row": row, "problems": [f"request failed: {error}"], "reply": None}
    result = validate_reword(row, reply, lexicon)
    return {**result, "reply": reply}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--n", type=int, default=50)
    parser.add_argument("--seed", type=int, default=101)
    args = parser.parse_args()

    load_env_file()
    import os
    key = os.environ.get("PROBE_API_KEY")
    if not key:
        sys.exit("PROBE_API_KEY missing (probe/.env)")
    config = {"PROBE_BASE_URL": args.base_url, "PROBE_API_KEY": key, "PROBE_MODEL": args.model}
    # Qwen 3.x thinks out loud unless told not to.
    extra = {"chat_template_kwargs": {"enable_thinking": False}} if "qwen" in args.model.lower() \
        else None

    rows = [r for r in generate(load_concepts(), n=args.n * 2, seed=args.seed)
            if r["language"] != "en"][:args.n]  # English needs no rewording
    lexicon = load_lexicon()
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(lambda r: reword_one(r, config, extra, lexicon), rows))

    RESULTS_DIR.mkdir(exist_ok=True)
    slug = args.model.split("/")[-1]
    path = RESULTS_DIR / f"reword_{slug}_s{args.seed}_{datetime.now():%Y%m%d-%H%M%S}.jsonl"
    with open(path, "w", encoding="utf-8") as handle:
        for res in results:
            handle.write(json.dumps(res, ensure_ascii=False) + "\n")

    passed = [r for r in results if not r["problems"]]
    print(f"{args.model}: {len(passed)}/{len(results)} rewrites passed validation")
    reasons: dict[str, int] = {}
    for res in results:
        for problem in res["problems"]:
            key_ = problem.split("'")[0].strip()
            reasons[key_] = reasons.get(key_, 0) + 1
    for reason, count in sorted(reasons.items(), key=lambda kv: -kv[1]):
        print(f"  {count:3d}  {reason}")
    print(f"saved {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
