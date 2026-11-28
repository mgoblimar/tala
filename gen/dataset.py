"""Clean and export training rows: de-duplicate, drop anything close to the
frozen test set, and shape rows for Adaption (instruction / response).

The test set is read here only to *filter* training rows; nothing from it is
ever copied into training data.
"""

from __future__ import annotations

import difflib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from coder.prompt import SYSTEM_PROMPT  # noqa: E402

LEAK_THRESHOLD = 0.8  # similarity ratio at or above which a row counts as a test leak
JACCARD_LEAK = 0.7       # same words, any order
CONTAINMENT_LEAK = 0.9   # one note's words almost all inside the other
MIN_CONTAINMENT_WORDS = 6  # short notes ("Imp: tetanus") are too generic to call a leak
_NON_WORD = re.compile(r"[^\w]+")


def normalize_note(text: str) -> str:
    """Lowercase, drop punctuation, collapse spaces: the key for duplicates."""
    return " ".join(_NON_WORD.sub(" ", text.lower()).split())


def dedupe(rows: list[dict]) -> tuple[list[dict], int]:
    seen: set[str] = set()
    kept = []
    for row in rows:
        key = normalize_note(row["note"])
        if key in seen:
            continue
        seen.add(key)
        kept.append(row)
    return kept, len(rows) - len(kept)


def _token_overlap(a: set[str], b: set[str]) -> tuple[float, float]:
    """(Jaccard, containment of the smaller set in the larger)."""
    if not a or not b:
        return 0.0, 0.0
    shared = len(a & b)
    return shared / len(a | b), shared / min(len(a), len(b))


def drop_test_leaks(rows: list[dict], test_texts: list[str],
                    threshold: float = LEAK_THRESHOLD) -> tuple[list[dict], list[dict]]:
    """Drop rows too similar to any test note: same characters in order
    (difflib ratio), the same words reordered (Jaccard), or a test note
    embedded in a longer note (containment)."""
    tests = [(normalize_note(t), set(normalize_note(t).split())) for t in test_texts]
    kept, dropped = [], []
    for row in rows:
        note = normalize_note(row["note"])
        words = set(note.split())
        matcher = difflib.SequenceMatcher(None, autojunk=False)
        matcher.set_seq2(note)  # difflib caches the second sequence
        leak = False
        for test, test_words in tests:
            jaccard, containment = _token_overlap(words, test_words)
            long_enough = min(len(words), len(test_words)) >= MIN_CONTAINMENT_WORDS
            if jaccard >= JACCARD_LEAK or (long_enough and containment >= CONTAINMENT_LEAK):
                leak = True
                break
            matcher.set_seq1(test)
            if matcher.real_quick_ratio() >= threshold and matcher.quick_ratio() >= threshold \
                    and matcher.ratio() >= threshold:
                leak = True
                break
        (dropped if leak else kept).append(row)
    return kept, dropped


CHILD_AGE_LIMIT = 15
# Adult chronic-disease and substance codes that shouldn't appear in a child's note.
ADULT_ONLY_CODES = ("I10", "E11", "E78", "N18", "I25", "F17", "F10", "M10", "I50", "I64",
                    "J44", "E66", "M19")
# Codes and words that mean the patient is a child even without an age line.
CHILD_SIGNAL_CODES = ("E43", "E44", "R56.0", "Z23")
CHILD_SIGNAL_WORDS = ("usog",)
AGE_SEARCH_CHARS = 80
_AGE = re.compile(r"\b(\d{1,3})\s*(?:y/?o\b|yo\b|years? old|(?:na\s+)?taong gulang|anyos|ka tuig)",
                  re.I)
_INFANT_AGE = re.compile(r"\b\d{1,2}\s*(?:mos?\b|months? old|buwan)", re.I)

# Symptoms a diagnosis explains beyond gen.generate.SYMPTOMS_OF. The generator can
# negate these ("Imp: frozen shoulder. Walang joint pain."), which contradicts the
# diagnosis; such rows are dropped instead of regenerated so the reword cache stays valid.
EXTRA_EXPLAINS = {
    "frozen shoulder": ("joint pain",), "gout": ("joint pain",),
    "plantar fasciitis": ("joint pain",), "sciatica": ("joint pain",),
    "osteoarthritis": ("joint pain",), "low back pain": ("joint pain",),
    "vaginitis": ("itchiness",), "conjunctivitis": ("itchiness",),
    "fracture of lower leg": ("swelling of legs",), "fracture of forearm": ("joint pain",),
    "schistosomiasis": ("fever",),
}


def note_age(note: str) -> int | None:
    """Age in years from "34 y/o" / "7 na taong gulang" / "60 anyos" near the start
    (0 for an age in months), or None."""
    head = note[:AGE_SEARCH_CHARS]
    if _INFANT_AGE.search(head):
        return 0
    match = _AGE.search(head)
    return int(match.group(1)) if match else None


def _is_child(note: str, findings: list[dict]) -> bool:
    age = note_age(note)
    if age is not None:
        return age < CHILD_AGE_LIMIT
    codes = [f["icd10"] for f in findings]
    mentions = " ".join(f["mention"].lower() for f in findings)
    return (any(c.startswith(CHILD_SIGNAL_CODES) for c in codes)
            or any(word in mentions for word in CHILD_SIGNAL_WORDS))


def drop_child_adult(rows: list[dict]) -> tuple[list[dict], int]:
    """Drop notes about a child (age < 15, or a child-only code/word when there is
    no age) that code an adult chronic disease or substance use."""
    kept = []
    for row in rows:
        findings = json.loads(row["completion"])["findings"]
        adult = any(f["icd10"].startswith(ADULT_ONLY_CODES) for f in findings)
        if adult and _is_child(row["note"], findings):
            continue
        kept.append(row)
    return kept, len(rows) - len(kept)


def drop_contradictions(rows: list[dict], lexicon: dict[str, str],
                        code_to_concept: dict[str, str]) -> tuple[list[dict], int]:
    """Drop notes that negate a symptom their own coded diagnosis explains."""
    from gen.reword import _occurrences  # local: reword imports nothing from here

    kept = []
    for row in rows:
        coded = {code_to_concept.get(f["icd10"]) for f in json.loads(row["completion"])["findings"]}
        explains = {s for dx in coded for s in EXTRA_EXPLAINS.get(dx or "", ())}
        negated = {concept for _, concept, is_neg in _occurrences(row["note"], lexicon) if is_neg}
        if explains & negated:
            continue
        kept.append(row)
    return kept, len(rows) - len(kept)


def to_instruction_row(row: dict) -> dict:
    """Adaption raw SFT row. Gemma 3 folds the system prompt into the first user
    turn as "<system>\\n\\n<user>", so this matches how the model is evaluated."""
    return {
        "instruction": f"{SYSTEM_PROMPT}\n\n{row['note']}",
        "response": row["completion"],
    }
