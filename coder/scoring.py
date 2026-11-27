"""Per-finding scoring for note -> coded JSON.

Each gold finding lists the codes a clinician accepts for it. A predicted code
matches a gold finding if it is in that finding's accepted list, compared either
exactly ("code") or by 3-character category ("category"). Each predicted code
can match at most one finding.
"""

from __future__ import annotations

from dataclasses import dataclass

from coder.icd10 import category, is_valid, normalize_code

LEVELS = ("code", "category")


@dataclass(frozen=True)
class Counts:
    tp: int = 0
    fp: int = 0
    fn: int = 0

    def __add__(self, other: "Counts") -> "Counts":
        return Counts(self.tp + other.tp, self.fp + other.fp, self.fn + other.fn)


def _key(code: str | None, level: str) -> str | None:
    """Comparison key; None (malformed code) never matches anything."""
    if code is None:
        return None
    return category(code) if level == "category" else code


def unique_predictions(predicted: list[str]) -> list[str | None]:
    """Normalize and de-duplicate predictions, keeping each malformed one separately.

    Policy: a code repeated in one note counts once; every malformed code counts
    as its own (wrong) prediction.
    """
    seen: set[str] = set()
    result: list[str | None] = []
    for raw in predicted:
        code = normalize_code(raw)
        if code is None:
            result.append(None)
        elif code not in seen:
            seen.add(code)
            result.append(code)
    return result


def _max_matching(options: list[set[int]], n_predicted: int) -> int:
    """Size of a maximum bipartite matching (gold findings -> predictions)."""
    owner: list[int | None] = [None] * n_predicted

    def assign(finding: int, visited: set[int]) -> bool:
        for pred in options[finding]:
            if pred in visited:
                continue
            visited.add(pred)
            current = owner[pred]
            if current is None or assign(current, visited):
                owner[pred] = finding
                return True
        return False

    return sum(assign(finding, set()) for finding in range(len(options)))


def match_note(predicted: list[str], gold: list[list[str]], level: str) -> Counts:
    """Count TP/FP/FN for one note. `gold` is a list of accepted-code lists.

    Uses a maximum matching, so the result does not depend on prediction order.
    """
    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}")
    pred_keys = [_key(code, level) for code in unique_predictions(predicted)]
    options = []
    for accepted in gold:
        keys = {_key(normalize_code(code), level) for code in accepted} - {None}
        options.append({i for i, key in enumerate(pred_keys) if key in keys})
    tp = _max_matching(options, len(pred_keys))
    return Counts(tp=tp, fp=len(pred_keys) - tp, fn=len(gold) - tp)


def prf(counts: Counts) -> dict[str, float]:
    """Precision, recall and F1; 0.0 when undefined."""
    precision = counts.tp / (counts.tp + counts.fp) if counts.tp + counts.fp else 0.0
    recall = counts.tp / (counts.tp + counts.fn) if counts.tp + counts.fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}


def score_dataset(rows: list[dict], codes: frozenset[str]) -> dict:
    """Score rows of {"predicted": list[str] | None, "gold": list[list[str]]}.

    A row whose prediction is None (unparseable answer) counts every gold
    finding as missed; always report parse_failure_rate next to F1.
    invalid_code_rate is over unique predictions, the same set used for FP.
    """
    totals = {level: Counts() for level in LEVELS}
    predicted_total = invalid = parse_failures = 0
    for row in rows:
        predicted = row["predicted"]
        if predicted is None:
            parse_failures += 1
            predicted = []
        unique = unique_predictions(predicted)
        predicted_total += len(unique)
        invalid += sum(not is_valid(code, codes) for code in unique)
        totals = {
            level: totals[level] + match_note(predicted, row["gold"], level)
            for level in LEVELS
        }
    return {
        "notes": len(rows),
        "parse_failure_rate": parse_failures / len(rows) if rows else 0.0,
        "invalid_code_rate": invalid / predicted_total if predicted_total else 0.0,
        **{level: {**prf(totals[level]), **vars(totals[level])} for level in LEVELS},
    }
