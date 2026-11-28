"""Run calibration, development selection and held-out saved-response replay."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import time
import numpy as np
import torch
from src.microscope import METHODS, NativeMemo, calibrate, replay
from scripts.check_results import calibration_check

ROOT = Path(__file__).resolve().parents[1]

SEEDS = [20261128, 20261129, 20261130]
BUDGETS = [26, 52, 103]
MIXTURES = {
    "uniform": [0.25] * 4,
    **{
        f"focus-{task}": [0.7 if i == task else 0.1 for i in range(4)]
        for task in range(4)
    },
}
NATIVE = ROOT / "vendor/helm/reeval_runner.py"


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_freeze():
    frozen = json.loads((ROOT / "results/freeze.json").read_text())
    for path, expected in frozen["files"].items():
        if digest(ROOT / path) != expected:
            raise ValueError(f"Frozen input changed: {path}")


def validate_current_calibration():
    with np.load(ROOT / "data/study.npz") as archive:
        bank = {key: archive[key] for key in archive.files}
    with np.load(ROOT / "results/calibration.npz") as archive:
        fitted = {key: archive[key] for key in archive.files}
    diagnostic = json.loads((ROOT / "results/calibration.json").read_text())
    if diagnostic["file_sha256"] != digest(ROOT / "results/calibration.npz"):
        raise ValueError("The calibrated parameter bank changed")
    checks = calibration_check(bank, fitted, diagnostic)
    report = {
        "calibration_sha256": digest(ROOT / "results/calibration.npz"),
        "metadata_sha256": digest(ROOT / "results/calibration.json"),
        "study_sha256": digest(ROOT / "data/study.npz"),
        "banks": checks,
        "passed": True,
    }
    target = ROOT / "results/calibration-validation.json"
    if target.exists() and json.loads(target.read_text()) != report:
        raise ValueError("The independent calibration validation changed")
    if not target.exists():
        target.write_text(json.dumps(report, indent=2) + "\n")
    return report


def fit():
    verify_freeze()
    destination = ROOT / "results/calibration.npz"
    if destination.exists():
        raise ValueError("Calibration already exists")
    data = np.load(ROOT / "data/study.npz")
    train = data["answers"][:, data["splits"] == "train"]
    pooled, global_diagnostic = calibrate(train)
    task_ease = np.zeros(len(data["tasks"]))
    diagnostics = []
    for task in range(4):
        mask = data["tasks"] == task
        task_ease[mask], diagnostic = calibrate(train[mask])
        diagnostics.append(diagnostic)
    np.savez_compressed(destination, pooled=pooled, task=task_ease)
    report = {
        "calibration_models": list(map(str, data["models"][data["splits"] == "train"])),
        "test_or_dev_columns_used": False,
        "pooled": global_diagnostic,
        "tasks": diagnostics,
        "file_sha256": digest(destination),
    }
    (ROOT / "results/calibration.json").write_text(json.dumps(report, indent=2) + "\n")
    validate_current_calibration()
    print(json.dumps(report), flush=True)


def evaluate(split):
    verify_freeze()
    validate_current_calibration()
    if split == "test":
        choice = json.loads((ROOT / "results/control-choice.json").read_text())
        if choice["dev_file_sha256"] != digest(ROOT / "results/dev-runs.jsonl.gz"):
            raise ValueError("Development outputs changed after control selection")
        committed = subprocess.check_output(
            ["git", "show", "HEAD:results/control-choice.json"], cwd=ROOT
        )
        if committed != (ROOT / "results/control-choice.json").read_bytes():
            raise ValueError(
                "Commit the frozen development control before held-out scoring"
            )
    target = ROOT / f"results/{split}-runs.jsonl.gz"
    if target.exists():
        raise ValueError("Refuse to replace replay outcomes")
    bank = np.load(ROOT / "data/study.npz")
    calibration_metadata = json.loads((ROOT / "results/calibration.json").read_text())
    if calibration_metadata["file_sha256"] != digest(ROOT / "results/calibration.npz"):
        raise ValueError("The calibrated parameter bank changed")
    calibrated = np.load(ROOT / "results/calibration.npz")
    native = NativeMemo(NATIVE)
    torch.set_num_threads(1)
    if torch.cuda.is_available():
        raise ValueError("Frozen native replay requires the Mac CPU path")
    began = time.monotonic()
    count = 0
    with (
        target.open("wb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as compressed,
    ):
        for model in np.flatnonzero(bank["splits"] == split):
            answers = bank["answers"][:, model]
            reference = [
                float(answers[bank["tasks"] == task].mean()) for task in range(4)
            ]
            for seed in SEEDS:
                for method in METHODS:
                    for mixture, weights in MIXTURES.items():
                        ease = calibrated[
                            "pooled" if method == "pooled-cat" else "task"
                        ]
                        result = replay(
                            answers,
                            bank["tasks"],
                            bank["item_ids"],
                            ease,
                            method,
                            seed,
                            BUDGETS,
                            np.array(weights),
                            native,
                        )
                        result.update(
                            {
                                "model": str(bank["models"][model]),
                                "split": split,
                                "seed": seed,
                                "method": method,
                                "mixture": mixture,
                                "weights": weights,
                                "reference_tasks": reference,
                            }
                        )
                        compressed.write(
                            (
                                json.dumps(
                                    result, separators=(",", ":"), allow_nan=False
                                )
                                + "\n"
                            ).encode()
                        )
                        count += 1
                print(
                    json.dumps(
                        {
                            "split": split,
                            "model": str(bank["models"][model]),
                            "seed": seed,
                            "trajectories": count,
                            "seconds": round(time.monotonic() - began, 1),
                            "native_executions": native.calls,
                            "native_cache_hits": native.hits,
                        }
                    ),
                    flush=True,
                )
    report = {
        "split": split,
        "trajectories": count,
        "checkpoint_rows": count * len(BUDGETS),
        "native_executions": native.calls,
        "native_cache_hits": native.hits,
        "seconds": time.monotonic() - began,
        "raw_sha256": digest(target),
        "calibration_sha256": digest(ROOT / "results/calibration.npz"),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "torch": torch.__version__,
        "torch_threads": torch.get_num_threads(),
        "native_device": "cpu",
        "cache_changes_counterfactual_query_budget": False,
    }
    (ROOT / f"results/{split}-execution.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report), flush=True)


def choose():
    verify_freeze()
    target = ROOT / "results/control-choice.json"
    if target.exists():
        raise ValueError("Control choice already exists")
    by_method = {method: {} for method in METHODS[:-1]}
    with gzip.open(ROOT / "results/dev-runs.jsonl.gz", "rt") as stream:
        for line in stream:
            row = json.loads(line)
            if row["method"] == "coverage-cat" or row["mixture"] == "uniform":
                continue
            checkpoint = row["checkpoints"][-1]
            truth = float(np.dot(row["weights"], row["reference_tasks"]))
            error = abs(checkpoint["estimate"] - truth)
            worst = max(
                abs((0.5 if estimate is None else estimate) - actual)
                for estimate, actual in zip(
                    checkpoint["task_estimates"], row["reference_tasks"]
                )
            )
            by_method[row["method"]].setdefault(row["model"].split("/")[0], []).append(
                (error, worst)
            )
    summaries = {}
    for method, providers in by_method.items():
        summaries[method] = {
            "mae": float(
                np.mean(
                    [np.mean([x[0] for x in values]) for values in providers.values()]
                )
            ),
            "worst_task": float(
                np.mean(
                    [np.mean([x[1] for x in values]) for values in providers.values()]
                )
            ),
        }
    selected = min(
        METHODS[:-1],
        key=lambda method: (
            summaries[method]["mae"],
            summaries[method]["worst_task"],
            METHODS.index(method),
        ),
    )
    report = {
        "selected": selected,
        "development": summaries,
        "provider_weighting": "equal provider, then models/seeds/focused mixtures",
        "dev_file_sha256": digest(ROOT / "results/dev-runs.jsonl.gz"),
        "calibration_sha256": digest(ROOT / "results/calibration.npz"),
        "held_out_outcomes_opened": False,
    }
    target.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["fit", "dev", "choose", "test"])
    stage = parser.parse_args().stage
    if stage == "fit":
        fit()
    elif stage == "choose":
        choose()
    else:
        evaluate(stage)
