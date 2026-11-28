"""Rewording step: a teacher model makes template notes sound natural; the
validator keeps only rewrites whose labels are still correct.

A rewrite is rejected when it:
  - drops a coded term, or also mentions it negated;
  - turns a negated or new condition into a positive one (checked by concept,
    through the lexicon, so synonyms can't sneak it back: "walang lagnat" -> "Fever");
  - invents numbers or number words (age, duration), or changes their roles;
  - contains chatbot talk, markdown, lists, <think> blocks or too many lines.
The completion (codes) is never changed; only mention casing follows the text.
"""

from __future__ import annotations

import json
import re
from collections import Counter

NEGATION_CUES = ("walang", "wala", "walay", "wala'y", "no", "not", "denies", "denied",
                 "without", "hindi", "dili", "negative for", "r/o", "ruled out")
NEGATION_WORDS = 4    # a cue must be within this many words before the term
# Words that end a negation's reach: "walang sipon pero may lagnat" -> lagnat is present.
SCOPE_BREAK = re.compile(r"[.;:,\n]|\b(?:pero|but|however|subalit|apan|at|and|ug|may|mayroon"
                         r"|naa|with|plus)\b", re.IGNORECASE)
NEGATED_AFTER = re.compile(r"^\s*(?::|-)?\s*(?:\(-\)|wala\b|absent\b|none\b|negative\b|neg\b)",
                           re.IGNORECASE)
MAX_LINES = 4  # the prompt asks for 1-4 lines
FORMATTING = re.compile(r"<think|```|^\s*(?:[-*#>•]|\d+[.)])\s",
                        re.IGNORECASE | re.MULTILINE)
# Number words that would mean an invented age or duration.
NUMBER_WORDS = re.compile(r"\b(?:isang|dalawang|tatlong|apat na|limang|anim na|pitong|walong"
                          r"|siyam na|sampung|usa ka|duha ka|tulo ka|one|two|three|four|five|six"
                          r"|seven|week|weeks|linggo|buwan|bulan|month|months|semana)\b",
                          re.IGNORECASE)
AGE_UNIT = re.compile(r"^\s*(?:y/?o|yo|yrs?|years?|taong|taon|anyos)\b", re.IGNORECASE)
DAY_UNIT = re.compile(r"^\s*(?:days?|araw|adlaw|ka adlaw|hrs?|hours?)\b", re.IGNORECASE)
SHORT_TERM = 4        # all-caps terms up to this length match case-sensitively
NUMBER = re.compile(r"\d+")
# Chatbot talk that must never end up in a training note.
CHATBOT_PATTERNS = re.compile(
    r"pasensya|paumanhin|sorry|here is|here's|rewritten|as an ai|i cannot|i can't"
    r"|narito ang|^sure\b|^okay\b|^note:",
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


def _is_negated(text: str, start: int, end: int) -> bool:
    """True when a negation cue governs text[start:end] within its clause."""
    clause = SCOPE_BREAK.split(text[:start])[-1].lower()
    near = " ".join(clause.split()[-NEGATION_WORDS:])
    if any(re.search(rf"(?<![\w/]){re.escape(cue)}(?![\w/])", near) for cue in NEGATION_CUES):
        return True
    return bool(NEGATED_AFTER.match(text[end:end + 15]))


def _occurrences(text: str, lexicon: dict[str, str]) -> list[tuple[str, str, bool]]:
    """Every lexicon term found in text: (term, concept, negated)."""
    found = []
    for term, concept in lexicon.items():
        for match in _term_pattern(term).finditer(text):
            found.append((term, concept, _is_negated(text, match.start(), match.end())))
    return found


def _numbers(text: str) -> Counter:
    """Numbers tagged by role, so "34 y/o ... x3 days" != "3 y/o ... x34 days"."""
    tagged: Counter = Counter()
    for match in NUMBER.finditer(text):
        after, before = text[match.end():], text[:match.start()]
        if AGE_UNIT.match(after):
            role = "age"
        elif DAY_UNIT.match(after) or before.rstrip().lower().endswith("x"):
            role = "duration"
        else:
            role = "other"
        tagged[(match.group(0), role)] += 1
    return tagged


def _format_problems(text: str, template: str) -> list[str]:
    problems = []
    if CHATBOT_PATTERNS.search(text):
        problems.append("chatbot talk in the note")
    if FORMATTING.search(text):
        problems.append("markdown, list or <think> formatting")
    if len([line for line in text.splitlines() if line.strip()]) > MAX_LINES:
        problems.append("too many lines")
    if not text or len(text) > 3 * len(template) + 200:
        problems.append("empty or far too long")
    invented = _numbers(text) - _numbers(template)
    if invented:
        problems.append("invented number(s) " + ", ".join(sorted(n for n, _ in invented)))
    new_words = ({w.lower() for w in NUMBER_WORDS.findall(text)}
                 - {w.lower() for w in NUMBER_WORDS.findall(template)})
    if new_words:
        problems.append("invented number word(s) " + ", ".join(sorted(new_words)))
    return problems


def validate_reword(row: dict, new_text: str, lexicon: dict[str, str]) -> dict:
    """Return {"row": updated row, "problems": [...]}; empty problems = keep it."""
    new_text = new_text.replace("**", "").replace("__", "").strip().strip('"').strip()
    template = row["note"]
    problems = _format_problems(new_text, template)

    findings = json.loads(row["completion"])["findings"]
    lowered = {term.lower(): concept for term, concept in lexicon.items()}
    coded = {lowered.get(f["mention"].lower()) for f in findings} - {None}
    present_before = {c for _, c, negated in _occurrences(template, lexicon) if not negated}
    allowed_positive = present_before | coded

    fixed = []
    for finding in findings:
        matches = list(_term_pattern(finding["mention"]).finditer(new_text))
        positive = [m for m in matches if not _is_negated(new_text, m.start(), m.end())]
        if not positive:
            problems.append(f"missing coded term {finding['mention']!r}")
        elif len(positive) < len(matches):
            problems.append(f"coded term {finding['mention']!r} also appears negated")
        fixed.append({**finding, "mention": positive[0].group(0)} if positive else finding)

    reported: set[str] = set()
    for term, concept, negated in _occurrences(new_text, lexicon):
        if concept in reported:
            continue
        if negated and concept in coded:
            problems.append(f"coded condition {term!r} ({concept}) appears negated")
            reported.add(concept)
        elif not negated and concept not in allowed_positive:
            # Covers new conditions and negated findings coming back as positives.
            problems.append(f"new condition or lost negation {term!r} ({concept})")
            reported.add(concept)

    completion = json.dumps({"findings": fixed}, ensure_ascii=False)
    return {"row": {**row, "note": new_text, "completion": completion,
                    "template_note": template},
            "problems": problems}
