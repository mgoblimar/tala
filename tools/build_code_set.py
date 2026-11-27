"""Build the Philippine ICD-10 code set from PhilHealth case-rate lists.

Input: text extracted with `pdftotext -layout` from PhilHealth's
"Annex A - List of Medical Case Rates". Only the code column is used; WHO code
titles are not copied (see docs/Licensing.md).

Usage:
    python -I tools/build_code_set.py sources/text/08_AnnexA_MedicalCaseRates_2024.txt data/codes/ph_case_rates_2024.txt
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from coder.icd10 import normalize_code  # noqa: E402

# Codes at the start of a row, including dual codes such as "A01.0+ J17.0*".
_CODE = r"[A-Z]\d{2}(?:\.[0-9A-Z]{1,2})?"
_ROW_CODES = re.compile(
    rf"^\s*({_CODE}\s?[+*†]?)(?=\s|$)(?:\s+({_CODE}\s?[+*†])(?=\s|$))?"
)


def extract_codes(text: str) -> list[str]:
    """Return sorted unique normalized codes found at the start of rows."""
    found: set[str] = set()
    for line in text.splitlines():
        match = _ROW_CODES.match(line)
        if not match:
            continue
        for raw in match.groups():
            code = normalize_code(raw) if raw else None
            if code:
                found.add(code)
    return sorted(found)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    source, target = Path(argv[1]), Path(argv[2])
    codes = extract_codes(source.read_text(encoding="utf-8", errors="replace"))
    target.parent.mkdir(parents=True, exist_ok=True)
    header = f"# ICD-10 codes from {source.name} (PhilHealth case rates); codes only, no titles\n"
    target.write_text(header + "\n".join(codes) + "\n", encoding="utf-8")
    print(f"{len(codes)} codes, {len({c[:3] for c in codes})} categories -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
