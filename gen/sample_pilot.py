"""Take a stratified sample of a training set for the Adaption pilot run.

Keeps the language x kind mix of the full set, so the pilot's cost and
behaviour are representative. Adaption needs at least 1,000 rows for SFT.

Usage (from the project root):
    python gen/sample_pilot.py data/train/train_v1 --n 1200
    -> data/train/train_v1_pilot.csv (+ .meta.jsonl)
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

MIN_ROWS = 1000  # Adaption's SFT minimum


def stratified_sample(rows: list[dict], n: int, seed: int) -> list[int]:
    """Indices of a sample keeping each (language, kind) group's share."""
    groups: dict[tuple, list[int]] = defaultdict(list)
    for index, row in enumerate(rows):
        groups[(row["language"], row["kind"])].append(index)
    rng = random.Random(seed)
    picked = []
    for members in groups.values():
        take = round(n * len(members) / len(rows))
        picked += rng.sample(members, min(take, len(members)))
    chosen = set(picked)
    leftover = [i for i in range(len(rows)) if i not in chosen]
    picked += rng.sample(leftover, max(0, n - len(picked)))
    return sorted(picked[:n])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("base", type=Path, help="path without extension, e.g. data/train/train_v1")
    parser.add_argument("--n", type=int, default=1200)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    if args.n < MIN_ROWS:
        parser.error(f"Adaption needs at least {MIN_ROWS} rows")

    csv_in, meta_in = args.base.with_suffix(".csv"), args.base.with_suffix(".meta.jsonl")
    with open(meta_in, encoding="utf-8") as handle:
        meta = [json.loads(line) for line in handle if line.strip()]
    with open(csv_in, encoding="utf-8", newline="") as handle:
        table = list(csv.DictReader(handle))
    if len(meta) != len(table):
        sys.exit(f"{csv_in.name} and {meta_in.name} have different row counts")

    keep = stratified_sample(meta, args.n, args.seed)
    out = args.base.with_name(args.base.name + "_pilot")
    with open(out.with_suffix(".csv"), "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["instruction", "response"])
        writer.writeheader()
        writer.writerows(table[i] for i in keep)
    with open(out.with_suffix(".meta.jsonl"), "w", encoding="utf-8") as handle:
        for i in keep:
            handle.write(json.dumps(meta[i], ensure_ascii=False) + "\n")
    print(f"{len(keep)} rows -> {out.with_suffix('.csv')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
