"""Clean and export training rows: de-duplicate, drop anything close to the
frozen test set, and shape rows for Adaption (instruction / response).

The test set is read here only to *filter* training rows; nothing from it is
ever copied into training data.
"""

from __future__ import annotations

import difflib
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


def to_instruction_row(row: dict) -> dict:
    """Adaption raw SFT row. Gemma 3 folds the system prompt into the first user
    turn as "<system>\\n\\n<user>", so this matches how the model is evaluated."""
    return {
        "instruction": f"{SYSTEM_PROMPT}\n\n{row['note']}",
        "response": row["completion"],
    }
