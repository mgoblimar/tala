"""Pure helpers for the baseline probe: prompts, answer parsing and scoring."""

import json
import re

UNMAPPABLE = "UNMAPPABLE"
OUT_OF_SCOPE = "OUT_OF_SCOPE"
IMCI_COLORS = ("PINK", "YELLOW", "GREEN", OUT_OF_SCOPE)

CODING_SYSTEM_PROMPT = (
    "You are a clinical coder in the Philippines. The user gives a short clinical "
    "phrase that may be in English, Tagalog, Taglish, Cebuano or Ilocano, and may "
    "use local abbreviations. Return the single best WHO ICD-10 code for the main "
    "condition. If the phrase names a folk illness or has no ICD-10 equivalent, "
    f'return "{UNMAPPABLE}". Reply with JSON only: {{"icd10": "<code>"}}'
)

IMCI_SYSTEM_PROMPT = (
    "You apply the WHO/DOH IMCI (Integrated Management of Childhood Illness) chart "
    "for sick children aged 2 months up to 5 years. The user describes a child in "
    "English, Tagalog, Taglish or Cebuano. Give the single most severe "
    "classification and its colour: PINK (urgent referral), YELLOW (specific "
    "treatment) or GREEN (home care). If the patient is outside 2 months to 5 "
    f'years, return "{OUT_OF_SCOPE}" for both. Reply with JSON only: '
    '{"color": "<PINK|YELLOW|GREEN|OUT_OF_SCOPE>", "classification": "<name>"}'
)

_JSON_OBJECT = re.compile(r"\{.*?\}", re.DOTALL)


def parse_json_answer(text: str | None) -> dict | None:
    """Return the first JSON object found in a model reply, or None."""
    if not text:
        return None
    for match in _JSON_OBJECT.finditer(text):
        try:
            value = json.loads(match.group(0))
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    return None


def normalize_icd10(code: object) -> str | None:
    """Uppercase, drop dots and spaces, keep the 3-character category."""
    if not isinstance(code, str):
        return None
    cleaned = code.upper().replace(".", "").replace(" ", "").strip()
    if not cleaned:
        return None
    if cleaned == UNMAPPABLE:
        return UNMAPPABLE
    return cleaned[:3]


def score_coding(reply_text: str | None, accepted: list[str]) -> tuple[str | None, bool]:
    """Return (predicted_category, is_correct) for one coding case."""
    answer = parse_json_answer(reply_text)
    predicted = normalize_icd10(answer.get("icd10")) if answer else None
    return predicted, predicted in accepted


def normalize_color(color: object) -> str | None:
    if not isinstance(color, str):
        return None
    cleaned = color.upper().strip().replace(" ", "_").replace("-", "_")
    return cleaned if cleaned in IMCI_COLORS else None


def score_imci(reply_text: str | None, expected_color: str) -> tuple[str | None, bool]:
    """Return (predicted_color, is_correct) for one IMCI case."""
    answer = parse_json_answer(reply_text)
    predicted = normalize_color(answer.get("color")) if answer else None
    return predicted, predicted == expected_color
