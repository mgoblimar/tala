"""Load the frozen test set (Slice A jsonl, Slice B csv) into one row shape.

Row: {"id", "slice", "language", "text", "gold"} where gold is a list of
findings and each finding is a list of accepted codes.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

FINDING_SEP = ";"
ALTERNATIVE_SEP = "|"


def parse_findings_cell(cell: str) -> list[list[str]]:
    """Parse "A97.0; J18.9|J18.92" into [["A97.0"], ["J18.9", "J18.92"]]."""
    findings = []
    for part in cell.split(FINDING_SEP):
        alternatives = [code.strip() for code in part.split(ALTERNATIVE_SEP) if code.strip()]
        if not alternatives:
            raise ValueError(f"empty finding in {cell!r}")
        findings.append(alternatives)
    return findings


def load_slice_a(path: Path) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            item = json.loads(line)
            rows.append({
                "id": item["id"],
                "slice": "A",
                "language": item["language"],
                "text": item["text"],
                "gold": item["gold"],
            })
    return rows


REQUIRED_B_COLUMNS = ("id", "language", "findings")


def load_slice_b(path: Path) -> list[dict]:
    rows = []
    # utf-8-sig: Excel saves CSVs with a byte-order mark.
    with open(path, encoding="utf-8-sig", newline="") as handle:
        for line_no, item in enumerate(csv.DictReader(handle), start=2):
            cells = {key: (value or "").strip() for key, value in item.items() if key}
            if not cells.get("note"):
                continue  # unfilled template row
            missing = [col for col in REQUIRED_B_COLUMNS if not cells.get(col)]
            if missing:
                raise ValueError(f"{path.name} line {line_no}: missing {', '.join(missing)}")
            try:
                gold = parse_findings_cell(cells["findings"])
            except ValueError as error:
                raise ValueError(f"{path.name} {cells['id']}: {error}") from error
            rows.append({
                "id": cells["id"],
                "slice": "B",
                "language": cells["language"],
                "text": cells["note"],
                "gold": gold,
            })
    return rows
