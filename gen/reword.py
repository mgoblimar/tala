"""Rewording step: a teacher model makes template notes sound natural; the
validator keeps only rewrites whose labels are still correct.

A rewrite is rejected when it:
  - drops a coded term (every finding's mention must still appear);
  - drops a negation ("walang lagnat" -> "may lagnat" would change the label);
  - adds a condition that wasn't in the note (a lexicon term of a new concept).
The completion (codes) is never changed; only mention casing follows the text.
"""

from __future__ import annotations

import json
import re

NEGATION_CUES = ("walang", "wala", "walay", "wala'y", "no", "not", "denies", "denied",
                 "without", "hindi", "negative for", "di")
NEGATION_WINDOW = 30  # characters before the term that may hold the cue
SHORT_TERM = 4        # all-caps terms up to this length match case-sensitively
NUMBER = re.compile(r"\d+")
# Chatbot talk that must never end up in a training note.
CHATBOT_PATTERNS = re.compile(
    r"pasensya|paumanhin|sorry|here is|here's|rewritten|as an ai|i cannot|i can't"
    r"|narito ang|^sure|^okay|^note:",
    re.IGNORECASE | re.MULTILINE)

LANGUAGE_NAMES = {
    "en": "English",
    "taglish": "Taglish (Tagalog-English code-switching, as Filipino clinicians chart)",
    "tl": "Tagalog",
    "ceb": "Cebuano (Bisaya)",
}

REWORD_INSTRUCTIONS = """You rewrite short clinical notes so they sound like a real Philippine nurse or \
doctor charting in an RHU, Konsulta clinic or hospital.

Rewrite the note below in {language}. Rules:
- Keep these exact words unchanged (same spelling): {keep}
- Keep every negation exactly negated: {negations}
- Do not add any new symptom, diagnosis, medicine, test result, wound, history, plan or advice.
- Keep the patient's age and sex if given; never add an age, duration or any other number.
- Keep it short (1-4 lines). You may reorder, use common abbreviations (CC, HPI, Imp, PMH, \
x3 days, y/o) and vary the wording of everything else.
- Plain text only: no markdown, no quotes, no apologies, no comments.
- Output only the rewritten note, nothing else.

Note:
{note}"""


def _mentions(row: dict) -> list[str]:
    return [f["mention"] for f in json.loads(row["completion"])["findings"]]


def build_reword_prompt(row: dict) -> str:
    keep = ", ".join(f'"{m}"' for m in _mentions(row)) or "(none)"
    negations = ", ".join(f'"walang/no {t}"' if row["language"] != "ceb" else f'"walay {t}"'
                          for t in row.get("negated_terms", [])) or "(none)"
    return REWORD_INSTRUCTIONS.format(
        language=LANGUAGE_NAMES.get(row["language"], row["language"]),
        keep=keep, negations=negations, note=row["note"])


def _term_pattern(term: str) -> re.Pattern:
    short_caps = term.isupper() and len(term) <= SHORT_TERM
    return re.compile(rf"(?<![\w-]){re.escape(term)}(?![\w-])", 0 if short_caps else re.IGNORECASE)


def _is_negated(text: str, match: re.Match) -> bool:
    before = text[max(0, match.start() - NEGATION_WINDOW):match.start()].lower()
    before = re.split(r"[.;:,\n]", before)[-1]  # a negation only reaches within its clause
    after = text[match.end():match.end() + 6]
    has_cue = any(re.search(rf"(?<!\w){re.escape(cue)}(?!\w)", before) for cue in NEGATION_CUES)
    return has_cue or "(-)" in after


def _concepts_in(text: str, lexicon: dict[str, str]) -> dict[str, str]:
    """concept -> first lexicon term found in text."""
    found: dict[str, str] = {}
    for term, concept in lexicon.items():
        if concept not in found and _term_pattern(term).search(text):
            found[concept] = term
    return found


def validate_reword(row: dict, new_text: str, lexicon: dict[str, str]) -> dict:
    """Return {"row": updated row, "problems": [...]}; empty problems = keep it."""
    new_text = new_text.replace("**", "").replace("__", "").strip().strip('"').strip()
    problems = []
    if CHATBOT_PATTERNS.search(new_text):
        problems.append("chatbot talk in the note")
    findings = json.loads(row["completion"])["findings"]
    fixed = []
    for finding in findings:
        match = _term_pattern(finding["mention"]).search(new_text)
        if not match:
            problems.append(f"missing coded term {finding['mention']!r}")
            fixed.append(finding)
            continue
        if _is_negated(new_text, match):
            problems.append(f"coded term {finding['mention']!r} now looks negated")
        fixed.append({**finding, "mention": match.group(0)})

    for term in row.get("negated_terms", []):
        matches = list(_term_pattern(term).finditer(new_text))
        if matches and not all(_is_negated(new_text, m) for m in matches):
            problems.append(f"negation lost for {term!r}")

    # A new condition is only acceptable when every mention of it is negated
    # ("walang lagnat"): it adds realism without changing the codes.
    allowed = set(_concepts_in(row["note"], lexicon))
    for concept, term in _concepts_in(new_text, lexicon).items():
        if concept in allowed:
            continue
        occurrences = list(_term_pattern(term).finditer(new_text))
        if not all(_is_negated(new_text, m) for m in occurrences):
            problems.append(f"new condition {term!r} ({concept})")

    invented = sorted(set(NUMBER.findall(new_text)) - set(NUMBER.findall(row["note"])))
    if invented:
        problems.append(f"invented number(s) {', '.join(invented)} (age, duration or vitals)")

    if not new_text or len(new_text) > 3 * len(row["note"]) + 200:
        problems.append("empty or far too long")

    completion = json.dumps({"findings": fixed}, ensure_ascii=False)
    return {"row": {**row, "note": new_text, "completion": completion,
                    "template_note": row["note"]},
            "problems": problems}
