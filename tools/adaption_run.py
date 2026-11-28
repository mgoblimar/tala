"""Small helper around the Adaption SDK for uploading data and running AutoScientist.

You run this yourself with your own key; it never prints the key.
Setup (once):
    .venv\\Scripts\\pip install adaption==0.19.0
    $env:ADAPTION_API_KEY = "<paste your key>"     # PowerShell, this window only

Commands (from the project root, with the project's Python):
    .venv\\Scripts\\python tools/adaption_run.py models
    .venv\\Scripts\\python tools/adaption_run.py upload data/train/train_v1_pilot.csv
    .venv\\Scripts\\python tools/adaption_run.py recommend <dataset_id>      # free; shows epochs etc.
    .venv\\Scripts\\python tools/adaption_run.py start <dataset_id> --iterations 1
    .venv\\Scripts\\python tools/adaption_run.py start <dataset_id> --iterations 3 --epochs 3
    .venv\\Scripts\\python tools/adaption_run.py status <run_id>
    .venv\\Scripts\\python tools/adaption_run.py download <run_id>

Every command that creates something asks you to type "yes" first.
Ids and results are appended to adaption_runs.log (no secrets in it).
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "adaption_runs.log"
MODEL = "google/gemma-3-4b-pt"  # Adaption offers only the PT (pre-trained) Gemma 3 4B
DOWNLOAD_DIR = ROOT / "checkpoints"
MAX_EPOCHS = 10
# Outside the project, so it can't be committed. Created by the user, not by this script.
KEY_FILE = Path.home() / ".adaption" / "api_key"


def _api_key() -> str | None:
    """The key from $env:ADAPTION_API_KEY, else from the private key file (never printed)."""
    key = os.environ.get("ADAPTION_API_KEY")
    if key:
        return key.strip()
    try:
        return KEY_FILE.read_text(encoding="utf-8-sig").strip() or None
    except OSError:
        return None


def _client():
    key = _api_key()
    if not key:
        sys.exit(f"Set ADAPTION_API_KEY first, or save the key to {KEY_FILE} (see the guide).")
    try:
        from adaption import Adaption
    except ImportError:
        sys.exit("Install the SDK first: .venv\\Scripts\\pip install adaption==0.19.0")
    return Adaption(api_key=key)


def _log(line: str) -> None:
    with open(LOG, "a", encoding="utf-8") as handle:
        handle.write(f"{datetime.now():%Y-%m-%d %H:%M}  {line}\n")
    print(line)


def _confirm(what: str) -> None:
    answer = input(f"{what}\nType yes to continue: ").strip().lower()
    if answer != "yes":
        sys.exit("Cancelled.")


def cmd_models(_args) -> None:
    client = _client()
    for model in client.autoscientist.list_models():
        print(model)


def cmd_upload(args) -> None:
    path = Path(args.csv)
    if not path.exists():
        sys.exit(f"No such file: {path}")
    _confirm(f"Upload {path} ({path.stat().st_size // 1024} KB) to Adaption as a raw SFT dataset?")
    client = _client()
    dataset = client.datasets.upload_file(
        str(path),
        processing_mode="raw",
        column_mapping={"prompt": "instruction", "completion": "response"},
    )
    client.datasets.wait_for_completion(dataset.dataset_id)
    _log(f"uploaded {path.name} -> dataset_id {dataset.dataset_id}")


def cmd_recommend(args) -> None:
    """Show the settings AutoScientist would derive for this dataset. Launches nothing."""
    client = _client()
    result = client.autoscientist.recommend_hyperparams(
        dataset_id=args.dataset_id, model=MODEL,
        augmentation_domain_rows=0, augmentation_general_rows=0)
    print(f"model {result.model}")
    for name, value in result.hyperparams.model_dump(exclude_none=True).items():
        print(f"  {name}: {value}")


def start_options(dataset_id: str, iterations: int, epochs: float | None) -> dict:
    """Arguments for autoscientist.create. The idempotency key makes a retried
    start return the run already in progress instead of paying for a second one."""
    options = {
        "dataset_id": dataset_id,
        "model": MODEL,
        "training_method": "instruction",
        "data_format": "instruction",
        "max_iterations": iterations,
        "augmentation_domain_rows": 0,
        "augmentation_general_rows": 0,
        "idempotency_key": f"tala-{dataset_id}-i{iterations}-e{epochs or 'auto'}",
    }
    if epochs is not None:
        options["hyperparams"] = {"n_epochs": epochs}
    return options


def cmd_start(args) -> None:
    epochs = f"{args.epochs:g} epoch(s)" if args.epochs else "epochs chosen by AutoScientist"
    _confirm(f"Start AutoScientist on dataset {args.dataset_id} with {MODEL}, "
             f"{args.iterations} iteration(s), {epochs}, no augmentation? "
             f"This spends Adaption credits.")
    client = _client()
    run = client.autoscientist.create(**start_options(args.dataset_id, args.iterations, args.epochs))
    _log(f"started run {run.id} on {args.dataset_id} (model {run.model}, "
         f"{run.max_iterations} iteration(s), {epochs}, status {run.status})")


def cmd_status(args) -> None:
    client = _client()
    run = client.autoscientist.get(args.run_id)
    end = run.completed_at or datetime.now(run.created_at.tzinfo)
    minutes = int((end - run.created_at).total_seconds() // 60)
    print(f"{datetime.now():%H:%M} | running for {minutes // 60}h {minutes % 60:02d}m")
    print(f"status {run.status} | iterations {run.iterations_completed}/{run.max_iterations} | "
          f"best win rate {run.best_win_rate} (target {run.target_win_rate}) | "
          f"download ready {run.download_available}")
    if run.error:
        print(f"error: {run.error}")
    if run.status in ("succeeded", "failed", "cancelled"):
        _log(f"run {run.id}: {run.status}, best win rate {run.best_win_rate}, "
             f"hyperparams {run.best_hyperparams}")


def cmd_download(args) -> None:
    client = _client()
    run = client.autoscientist.get(args.run_id)
    if run.status != "succeeded" or not run.download_available:
        sys.exit(f"Not ready: status {run.status}, download available {run.download_available}")
    DOWNLOAD_DIR.mkdir(exist_ok=True)
    target = DOWNLOAD_DIR / f"{run.id}.tgz"
    with client.autoscientist.with_streaming_response.download(run.id) as response:
        response.stream_to_file(str(target))
    _log(f"downloaded run {run.id} -> {target.relative_to(ROOT)} "
         f"({target.stat().st_size // (1024 * 1024)} MB)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("models").set_defaults(func=cmd_models)
    upload = sub.add_parser("upload")
    upload.add_argument("csv")
    upload.set_defaults(func=cmd_upload)
    start = sub.add_parser("start")
    start.add_argument("dataset_id")
    start.add_argument("--iterations", type=int, default=1, choices=range(1, 6))
    start.add_argument("--epochs", type=float, default=None,
                       help="override AutoScientist's epoch count (1-10); omit to let it choose")
    start.set_defaults(func=cmd_start)
    recommend = sub.add_parser("recommend")
    recommend.add_argument("dataset_id")
    recommend.set_defaults(func=cmd_recommend)
    for name, func in (("status", cmd_status), ("download", cmd_download)):
        command = sub.add_parser(name)
        command.add_argument("run_id")
        command.set_defaults(func=func)
    args = parser.parse_args()
    if getattr(args, "epochs", None) is not None and not 1 <= args.epochs <= MAX_EPOCHS:
        parser.error(f"--epochs must be between 1 and {MAX_EPOCHS}")
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
