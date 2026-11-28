"""Build the training set: templates -> teacher rewording -> validation ->
de-duplication -> test-leak filter -> Adaption CSV.

Each template note is kept as its validated rewrite when one exists, otherwise
as the plain template (terse notes are realistic too). English notes are not
reworded. Teacher replies are cached per row id, so a stopped run resumes
without paying for the same rows twice. Cached rewrites are always re-checked
against the current template and the current validator, so a stricter
validator never trusts an old verdict.

Usage (from the project root):
    python gen/pipeline.py --dry-run                       # templates only, no teacher
    python gen/pipeline.py --base-url https://...modal.run/v1 \
        --model aisingapore/Gemma-SEA-LION-v4-27B-IT
    python gen/pipeline.py --offline --model ...           # rebuild from the cache only
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "probe"))

from coder.testset import load_slice_a, load_slice_b  # noqa: E402
from gen.dataset import (dedupe, drop_child_adult, drop_contradictions,  # noqa: E402
                         drop_test_leaks, to_instruction_row)
from gen.generate import batch_concepts, generate, load_concepts  # noqa: E402
from gen.reword import validate_reword  # noqa: E402
from gen.reword_pilot import load_lexicon, reword_one  # noqa: E402
from run_probe import load_env_file  # noqa: E402

TRAIN_DIR = ROOT / "data/train"
CACHE_DIR = ROOT / "gen/results"
TEST_FILES = (ROOT / "data/test/slice_a_draft.jsonl", ROOT / "data/test/slice_b_notes.csv")
WORKERS = 16
MAX_FAILED_SHARE = 0.05  # warn loudly when more requests than this fail


def cache_path_for(name: str, model: str, seed: int) -> Path:
    slug = model.split("/")[-1]
    return CACHE_DIR / f"cache_{name}_{slug}_s{seed}.jsonl"


def load_cache(path: Path) -> dict[str, dict]:
    """id -> cached item. Skips lines a crash left half-written."""
    if not path.exists():
        return {}
    cache, bad = {}, 0
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                item = json.loads(line)
                cache[item["id"]] = item
            except (json.JSONDecodeError, KeyError):
                bad += 1
    if bad:
        print(f"warning: skipped {bad} unreadable cache line(s) in {path.name}")
    return cache


def _ensure_newline(path: Path) -> None:
    """So an append never glues onto a half-written last line."""
    if path.exists() and path.stat().st_size:
        with open(path, "rb") as handle:
            handle.seek(-1, os.SEEK_END)
            last = handle.read(1)
        if last != b"\n":
            with open(path, "ab") as handle:
                handle.write(b"\n")


def revalidate(row: dict, cached: dict | None, lexicon: dict[str, str]) -> dict | None:
    """Re-check a cached rewrite against today's template and validator."""
    if not cached:
        return None
    if cached["row"].get("template_note") != row["note"]:
        return None  # the template changed since this was cached; ignore it
    return validate_reword(row, cached["row"]["note"], lexicon)


def reword_missing(rows: list[dict], config: dict, cache_path: Path,
                   cache: dict[str, dict]) -> tuple[int, int]:
    """Send rows without a usable cached rewrite to the teacher. Returns
    (sent, failed). Interrupting cancels queued requests instead of paying
    for replies that would be thrown away."""
    todo = [r for r in rows if cache.get(r["id"], {}).get("row", {}).get("template_note")
            != r["note"]]
    print(f"teacher: {len(rows) - len(todo)} cached, {len(todo)} to reword")
    if not todo:
        return 0, 0
    extra = {"chat_template_kwargs": {"enable_thinking": False}} \
        if "qwen" in config["PROBE_MODEL"].lower() else None
    lexicon = load_lexicon()
    _ensure_newline(cache_path)
    failed = 0
    pool = ThreadPoolExecutor(WORKERS)
    try:
        with open(cache_path, "a", encoding="utf-8") as sink:
            futures = {pool.submit(reword_one, r, config, extra, lexicon): r["id"] for r in todo}
            for done, future in enumerate(as_completed(futures), start=1):
                try:
                    result = future.result()
                except Exception as error:  # a bad reply must not lose the whole run
                    print(f"  {futures[future]}: {type(error).__name__}: {error}")
                    failed += 1
                    continue
                if any(p.startswith("request failed") for p in result["problems"]):
                    failed += 1  # not cached, so a re-run retries it
                    continue
                item = {"id": futures[future], "row": result["row"],
                        "problems": result["problems"]}
                cache[item["id"]] = item
                sink.write(json.dumps(item, ensure_ascii=False) + "\n")
                sink.flush()
                if done % 200 == 0:
                    print(f"  {done}/{len(todo)}")
    except BaseException:
        pool.shutdown(wait=False, cancel_futures=True)
        raise
    pool.shutdown(wait=True)
    return len(todo), failed


def assemble(rows: list[dict], checked: dict[str, dict]) -> list[dict]:
    final = []
    for row in rows:
        result = checked.get(row["id"])
        if result and not result["problems"]:
            final.append({**result["row"], "source": "rewrite"})
        else:
            final.append({**row, "source": "template"})
    return final


def load_meta_rows(base: Path) -> list[dict]:
    """Rows of an earlier set from its .meta.jsonl (note, completion, language, kind, source)."""
    path = base.with_suffix(".meta.jsonl")
    with open(path, encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    missing = [r.get("id") for r in rows if not {"note", "completion"} <= set(r)]
    if missing:
        sys.exit(f"{path.name}: rows without note/completion: {missing[:3]}")
    return rows


def _test_texts() -> list[str]:
    return [r["text"] for r in load_slice_a(TEST_FILES[0]) + load_slice_b(TEST_FILES[1])]


def write_outputs(rows: list[dict], name: str) -> tuple[Path, Path]:
    TRAIN_DIR.mkdir(parents=True, exist_ok=True)
    csv_path, meta_path = TRAIN_DIR / f"{name}.csv", TRAIN_DIR / f"{name}.meta.jsonl"
    tmp_csv, tmp_meta = csv_path.with_suffix(".csv.tmp"), meta_path.with_suffix(".jsonl.tmp")
    with open(tmp_csv, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["instruction", "response"])
        writer.writeheader()
        writer.writerows(to_instruction_row(r) for r in rows)
    keep = ("id", "language", "kind", "source", "note", "completion", "template_note")
    with open(tmp_meta, "w", encoding="utf-8") as handle:
        for r in rows:
            handle.write(json.dumps({k: r[k] for k in keep if k in r}, ensure_ascii=False) + "\n")
    tmp_csv.replace(csv_path)  # rename only after a complete write
    tmp_meta.replace(meta_path)
    return csv_path, meta_path


def _print_report(n: int, final: list[dict], duplicates: int, leaks: int,
                  checked: dict[str, dict], sent: int, failed: int) -> None:
    print(f"\n{n} templates -> {len(final)} rows "
          f"({duplicates} duplicates, {leaks} too close to the test set removed)")
    if checked:
        clean = sum(1 for r in checked.values() if not r["problems"])
        print(f"rewrites: {clean}/{len(checked)} clean after re-validation")
        reasons = Counter(p.split("'")[0].split("(")[0].strip()
                          for r in checked.values() for p in r["problems"])
        for reason, count in reasons.most_common():
            print(f"  {count:5d}  {reason}")
    if sent:
        print(f"requests this run: {sent} sent, {failed} failed")
        if failed > MAX_FAILED_SHARE * sent:
            print("WARNING: many requests failed; re-run to retry them (cached rows are kept).")
    for field in ("source", "language", "kind"):
        print(f"{field:9s}", dict(Counter(r[field] for r in final)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, default=4500, help="template notes to generate")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--base-url")
    parser.add_argument("--model")
    parser.add_argument("--name", default="train_v1")
    parser.add_argument("--dry-run", action="store_true", help="skip the teacher")
    parser.add_argument("--offline", action="store_true",
                        help="use cached rewrites only; send nothing to the teacher")
    parser.add_argument("--focus-batch", default=None,
                        help='keep only generated notes that mention a concept from this '
                             'lexicon batch (e.g. "v2")')
    parser.add_argument("--merge-with", type=Path, default=None,
                        help="earlier set to add these rows to, e.g. data/train/train_v1 "
                             "(its rows are reused as they are, minus child/adult-disease rows)")
    args = parser.parse_args()
    if not args.dry_run and not args.model:
        parser.error("--model is required unless --dry-run")
    if not (args.dry_run or args.offline) and not args.base_url:
        parser.error("--base-url is required unless --dry-run or --offline")

    rows = generate(load_concepts(), n=args.n, seed=args.seed)
    if args.focus_batch:
        focus = batch_concepts(args.focus_batch)
        if not focus:
            sys.exit(f"no concepts in lexicon batch {args.focus_batch!r}")
        rows = [r for r in rows if focus & set(r["concepts"])]
        print(f"{len(rows)} of {args.n} generated notes mention a {args.focus_batch} concept")
    to_reword = [r for r in rows if r["language"] != "en"]
    checked: dict[str, dict] = {}
    sent = failed = 0
    if not args.dry_run:
        CACHE_DIR.mkdir(exist_ok=True)
        cache_path = cache_path_for(args.name, args.model, args.seed)
        cache = load_cache(cache_path)
        if not args.offline:
            load_env_file()
            key = os.environ.get("PROBE_API_KEY")
            if not key:
                sys.exit("PROBE_API_KEY missing (probe/.env)")
            config = {"PROBE_BASE_URL": args.base_url, "PROBE_API_KEY": key,
                      "PROBE_MODEL": args.model}
            sent, failed = reword_missing(to_reword, config, cache_path, cache)
        lexicon = load_lexicon()
        for row in to_reword:
            result = revalidate(row, cache.get(row["id"]), lexicon)
            if result is not None:
                checked[row["id"]] = result

    final = assemble(rows, checked)
    if args.merge_with:
        base = load_meta_rows(args.merge_with)
        base, child_rows = drop_child_adult(base)
        print(f"merging {len(base)} rows from {args.merge_with.name} "
              f"({child_rows} child notes with adult diseases dropped)")
        final = base + final
        ids = [r["id"] for r in final]
        if len(ids) != len(set(ids)):
            sys.exit("merged rows share ids; use a different --seed than the merged set")
    final, child_rows = drop_child_adult(final)
    concepts = load_concepts()
    code_to_concept = {c.code: c.name for c in concepts.values() if c.code != "UNMAPPABLE"}
    final, contradictions = drop_contradictions(final, load_lexicon(), code_to_concept)
    print(f"dropped {child_rows} child notes with adult diseases and "
          f"{contradictions} notes negating a symptom their diagnosis explains")
    final, duplicates = dedupe(final)
    final, leaks = drop_test_leaks(final, _test_texts())
    csv_path, meta_path = write_outputs(final, args.name + ("_dryrun" if args.dry_run else ""))
    _print_report(args.n, final, duplicates, len(leaks), checked, sent, failed)
    print(f"saved {csv_path.relative_to(ROOT)} and {meta_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
