"""Build a full ICD-10 code list from the US CDC ICD-10-CM order file.

ICD-10-CM is public domain (CDC/NCHS) and is built on WHO ICD-10. Only codes
down to two characters after the dot are kept (WHO depth plus PH-style 5th
characters); longer US-only extensions such as S72.001A are dropped. Codes
only, no descriptions.

Input: the zip from
https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Publications/ICD10CM/2027/icd10cm-code-descriptions-2027.zip

Usage:
    python -I tools/build_cm_code_set.py sources/cdc/icd10cm-code-descriptions-2027.zip data/codes/icd10cm_2027.txt
"""

from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from coder.icd10 import normalize_code  # noqa: E402

MAX_CODE_CHARS = 5  # category (3) + up to 2 characters after the dot
_ORDER_ROW = re.compile(r"^\d{5} ([A-Z0-9]{3,7})\s+[01] ")
_ORDER_FILE = re.compile(r"icd10cm-order-\d{4}\.txt$")


def extract_cm_codes(lines: list[str]) -> list[str]:
    """Return sorted unique normalized codes of at most WHO/PH depth."""
    found: set[str] = set()
    for line in lines:
        match = _ORDER_ROW.match(line)
        if not match or len(match.group(1)) > MAX_CODE_CHARS:
            continue
        code = normalize_code(match.group(1))
        if code:
            found.add(code)
    return sorted(found)


def _read_order_file(zip_path: Path) -> tuple[str, list[str]]:
    with zipfile.ZipFile(zip_path) as archive:
        names = [n for n in archive.namelist() if _ORDER_FILE.search(n)]
        if len(names) != 1:
            raise ValueError(f"expected one order file in {zip_path}, found {names}")
        text = archive.read(names[0]).decode("latin-1")
    return names[0], text.splitlines()


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    source, target = Path(argv[1]), Path(argv[2])
    name, lines = _read_order_file(source)
    codes = extract_cm_codes(lines)
    target.parent.mkdir(parents=True, exist_ok=True)
    header = (
        f"# ICD-10 codes from CDC ICD-10-CM ({Path(name).name}, public domain); "
        f"codes up to {MAX_CODE_CHARS} chars only, no descriptions\n"
    )
    target.write_text(header + "\n".join(codes) + "\n", encoding="utf-8")
    print(f"{len(codes)} codes, {len({c[:3] for c in codes})} categories -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
