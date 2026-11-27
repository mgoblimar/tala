"""Record where each lexicon term appears in our downloaded sources.

Reads data/lexicon/terms.csv and searches:
  - sources/text/*.txt (PhilHealth / DOH documents, pdftotext output)
  - TICO-19 Google term lists en_fil and en_ceb (CC0) inside the zip
Writes data/lexicon/terms_grounded.csv with source, line and status.
A term not found stays "needs check" (drafted, must be confirmed by a
clinician or native speaker). Finding a term proves it is used, not that
it means our concept; the review still decides that.

Usage:
    python -I tools/ground_lexicon.py
"""

from __future__ import annotations

import csv
import io
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TERMS = ROOT / "data/lexicon/terms.csv"
OUTPUT = ROOT / "data/lexicon/terms_grounded.csv"
TEXT_DIR = ROOT / "sources/text"
TICO_ZIP = ROOT / "sources/raw/11_TICO19_terminologies.zip"
TICO_FILES = ("google_covid-19/en_fil.csv", "google_covid-19/en_ceb.csv")
SHORT_ABBREV = 4  # abbreviations up to this length must match case exactly


def find_term(term: str, kind: str, docs: dict[str, list[str]]) -> tuple[str, int] | None:
    """Return (document, 1-based line) of the first whole-word match."""
    flags = 0 if kind == "abbrev" and len(term) <= SHORT_ABBREV else re.IGNORECASE
    pattern = re.compile(rf"(?<![\w-]){re.escape(term)}(?![\w-])", flags)
    for name, lines in docs.items():
        for number, line in enumerate(lines, start=1):
            if pattern.search(line):
                return name, number
    return None


def _load_docs() -> dict[str, list[str]]:
    docs = {path.name: path.read_text(encoding="utf-8", errors="replace").splitlines()
            for path in sorted(TEXT_DIR.glob("*.txt"))}
    if TICO_ZIP.exists():
        with zipfile.ZipFile(TICO_ZIP) as archive:
            for member in TICO_FILES:
                text = archive.read(member).decode("utf-8-sig", errors="replace")
                # Keep only the translated column so English glosses don't count
                # as evidence for a Tagalog/Cebuano term.
                rows = list(csv.DictReader(io.StringIO(text)))
                docs[f"TICO-19 {Path(member).stem}"] = [row["targetString"] for row in rows]
    return docs


def main() -> int:
    docs = _load_docs()
    if not docs:
        print("No sources found under sources/; nothing to ground against.")
        return 1
    with open(TERMS, encoding="utf-8-sig", newline="") as handle:
        terms = list(csv.DictReader(handle))
    found = 0
    for row in terms:
        hit = find_term(row["term"], row["kind"], docs)
        row["source"], row["line"] = (hit[0], str(hit[1])) if hit else ("", "")
        row["status"] = "found in source" if hit else "needs check"
        found += bool(hit)
    with open(OUTPUT, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(terms[0]))
        writer.writeheader()
        writer.writerows(terms)
    print(f"{found}/{len(terms)} terms found in sources -> {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
