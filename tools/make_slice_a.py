"""Build test-set Slice A drafts from ACI-Bench notes (CC BY 4.0).

Each excerpt keeps the chief complaint, the first paragraph of the history of
present illness, and the diagnosis lines from the assessment, so it reads like
a short PH chart entry. Names in the opening sentence become "Patient".
Expected codes are left empty for a human to fill in.

Usage:
    python -I tools/make_slice_a.py sources/aci-bench data/test/slice_a_draft.jsonl
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

SOURCE_FILES = ("clinicalnlp_taskB_test1.csv", "valid.csv")
MAX_HPI_CHARS = 700
_HEADER = re.compile(r"^[A-Z][A-Z /&]+$")
_NAME_OPENING = re.compile(r"^(?:Mr\.|Mrs\.|Ms\.)?\s*[A-Z][a-z]+(?:\s+[A-Z][a-z'-]+)+\s+is\s+an?\s")
_DIAGNOSIS_LINE = re.compile(r"^(?!.*:)[A-Z][^.\n]{2,80}\.$")
_NOT_DIAGNOSIS = re.compile(r"\byear-old\b|\bis an?\b|\bpresents?\b|\bI\b|\bwe\b|\bwill\b|\bpatient\b", re.IGNORECASE)
DIAGNOSIS_SECTIONS = ("ASSESSMENT AND PLAN", "ASSESSMENT", "IMPRESSION", "PLAN")


def split_sections(note: str) -> dict[str, list[str]]:
    """Map each upper-case header to its non-empty lines."""
    sections: dict[str, list[str]] = {}
    current = "PREAMBLE"
    for raw in note.splitlines():
        line = raw.strip()
        if _HEADER.match(line):
            current = line
            sections.setdefault(current, [])
        elif line:
            sections.setdefault(current, []).append(line)
    return sections


def anonymize(text: str) -> str:
    return _NAME_OPENING.sub("Patient is a ", text)


def first_paragraph(lines: list[str]) -> str:
    text = anonymize(lines[0]) if lines else ""
    return text if len(text) <= MAX_HPI_CHARS else text[:MAX_HPI_CHARS].rsplit(" ", 1)[0] + " ..."


def _is_diagnosis(line: str) -> bool:
    return bool(_DIAGNOSIS_LINE.match(line)) and not _NOT_DIAGNOSIS.search(line) and len(line.split()) <= 12


def diagnoses(sections: dict[str, list[str]]) -> list[str]:
    """Short sentence-like lines in the assessment/plan, e.g. 'Diabetes type 2.'"""
    found: list[str] = []
    for header in DIAGNOSIS_SECTIONS:
        for line in sections.get(header, []):
            dx = line.rstrip(".")
            if _is_diagnosis(line) and dx not in found:
                found.append(dx)
    return found


def build_excerpt(note: str) -> tuple[str, list[str]] | None:
    sections = split_sections(note.replace("�", ""))
    complaint = " ".join(sections.get("CHIEF COMPLAINT", []))
    hpi = first_paragraph(sections.get("HISTORY OF PRESENT ILLNESS") or sections.get("PREAMBLE", []))
    dx = diagnoses(sections)
    if not (complaint or hpi) or not dx:
        return None
    parts = [f"CC: {complaint}" if complaint else "", f"HPI: {hpi}" if hpi else "", "Assessment: " + "; ".join(dx)]
    return "\n".join(p for p in parts if p), dx


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    source_dir, target = Path(argv[1]), Path(argv[2])
    csv.field_size_limit(10**8)
    rows = []
    for name in SOURCE_FILES:
        with open(source_dir / name, encoding="utf-8", newline="") as handle:
            for record in csv.DictReader(handle):
                built = build_excerpt(record["note"])
                if built is None:
                    continue
                text, dx = built
                rows.append({
                    "id": f"a{len(rows) + 1:02d}",
                    "slice": "A",
                    "source": f"ACI-Bench {name} {record['encounter_id']} (CC BY 4.0)",
                    "language": "en",
                    "text": text,
                    "diagnoses_in_note": dx,
                    "gold": [],
                    "gold_status": "draft",
                })
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"{len(rows)} excerpts -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
