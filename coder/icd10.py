"""ICD-10 code normalization and validation against a Philippine code set."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

UNMAPPABLE = "UNMAPPABLE"

# A letter, two digits, then an optional subdivision of 1-2 characters.
_CODE = re.compile(r"^([A-Z])(\d{2})(?:\.?([0-9A-Z]{1,2}))?$")
# Dagger/asterisk markers used in dual coding (e.g. "A01.0+ J17.0*").
_MARKERS = str.maketrans("", "", "+*†")


def normalize_code(code: object) -> str | None:
    """Return a code in dotted form ("A97.0", "I10"), UNMAPPABLE, or None."""
    if not isinstance(code, str):
        return None
    cleaned = code.strip().upper().translate(_MARKERS).replace(" ", "")
    if cleaned == UNMAPPABLE:
        return UNMAPPABLE
    match = _CODE.match(cleaned)
    if not match:
        return None
    letter, digits, sub = match.groups()
    return f"{letter}{digits}.{sub}" if sub else f"{letter}{digits}"


def category(code: str) -> str:
    """Three-character category of a normalized code ("A97.0" -> "A97")."""
    return code if code == UNMAPPABLE else code[:3]


def load_code_set(*paths: Path) -> frozenset[str]:
    """Load one code per line from each file; '#' starts a comment."""
    codes: set[str] = set()
    for path in paths:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            normalized = normalize_code(line.split("#", 1)[0])
            if normalized:
                codes.add(normalized)
    return frozenset(codes)


@lru_cache(maxsize=8)
def _categories(codes: frozenset[str]) -> frozenset[str]:
    return frozenset(category(code) for code in codes)


def is_valid(code: str | None, codes: frozenset[str]) -> bool:
    """A code is valid if listed, or if it is a 3-character category in the list.

    A bare category ("A97") is accepted as a valid but less specific code; it
    scores at category level and misses at exact-code level.
    """
    if code is None:
        return False
    if code == UNMAPPABLE or code in codes:
        return True
    return len(code) == 3 and code in _categories(codes)
