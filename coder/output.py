"""Parse the model's coded-JSON answer for one clinical note.

Expected shape (draft schema):
    {"findings": [{"mention": "<words from the note>", "icd10": "<code or UNMAPPABLE>"}]}
Only findings that are present in the patient are listed; negated ones
("walang lagnat") are left out.
"""

from __future__ import annotations

import json
import re

from coder.icd10 import normalize_code

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def _extract_json(text: str) -> object | None:
    """Return the first JSON object in the text, ignoring code fences and chatter."""
    stripped = _FENCE.sub("", text.strip())
    decoder = json.JSONDecoder()
    for start, char in enumerate(stripped):
        if char != "{":
            continue
        try:
            value, _ = decoder.raw_decode(stripped[start:])
        except json.JSONDecodeError:
            continue
        return value
    return None


def parse_findings(text: str | None) -> tuple[list[str] | None, str | None]:
    """Return (normalized codes, error). Codes are None when the answer is unusable.

    Unparseable or missing codes are kept (raw upper-cased string, or "" when
    missing) so the scorer counts them as invalid instead of dropping them.
    """
    if not text:
        return None, "empty reply"
    value = _extract_json(text)
    if not isinstance(value, dict):
        return None, "no JSON object"
    findings = value.get("findings")
    if not isinstance(findings, list):
        return None, "missing 'findings' list"
    codes: list[str] = []
    for item in findings:
        raw = item.get("icd10") if isinstance(item, dict) else None
        if not isinstance(raw, str):
            codes.append("")
            continue
        codes.append(normalize_code(raw) or raw.strip().upper())
    return codes, None
