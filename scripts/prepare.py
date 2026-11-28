"""Select complete cases using response availability, never correctness rates."""

import hashlib
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TASKS = ["boolq/classic", "imdb/classic", "truthful_qa/classic", "wikifact/classic"]
PROVIDERS = {
    "train": [
        "openai",
        "google",
        "microsoft",
        "together",
        "eleutherai",
        "tiiuae",
        "mistralai",
    ],
    "dev": ["meta", "anthropic"],
    "test": ["ai21", "AlephAlpha", "cohere"],
}


def key(value):
    return hashlib.sha256(f"microscope-cohort-v1:{value}".encode()).hexdigest()


def main():
    source = np.load(ROOT / "data/availability.npz")
    matrix, tasks, models, ids = (
        source[name] for name in ["answers", "tasks", "models", "item_ids"]
    )
    eligibility = {}
    selected = {}
    for split, providers in PROVIDERS.items():
        selected[split] = []
        for provider in providers:
            eligible = [
                int(i)
                for i, name in enumerate(models)
                if name.split("/")[0] == provider
                and all(np.sum(matrix[tasks == task, i] != 2) >= 64 for task in TASKS)
            ]
            eligibility[provider] = [str(models[i]) for i in eligible]
            selected[split].extend(
                sorted(eligible, key=lambda i: key(str(models[i])))[
                    : 4 if split == "train" else 3
                ]
            )
    if any(
        len(selected[split]) < minimum
        for split, minimum in [("train", 12), ("dev", 4), ("test", 9)]
    ):
        raise ValueError(
            f"Pre-score availability gate failed: { {k: len(v) for k, v in selected.items()} }"
        )
    columns = selected["train"] + selected["dev"] + selected["test"]
    rows, complete = [], {}
    for task in TASKS:
        available = np.flatnonzero(
            (tasks == task) & np.all(matrix[:, columns] != 2, axis=1)
        )
        complete[task] = len(available)
        if len(available) < 64:
            raise ValueError(
                f"Pre-score complete-bank gate failed: {task}, {len(available)}"
            )
        rows.extend(sorted(map(int, available), key=lambda i: key(str(ids[i])))[:64])
    splits = [split for split in ["train", "dev", "test"] for _ in selected[split]]
    destination = ROOT / "data/study.npz"
    if destination.exists():
        raise ValueError("Refuse to silently replace the selected bank")
    np.savez_compressed(
        destination,
        answers=matrix[np.ix_(rows, columns)],
        tasks=np.repeat(np.arange(4), 64),
        task_names=np.array(TASKS),
        item_ids=ids[rows],
        models=models[columns],
        splits=np.array(splits),
    )
    output = ROOT / "results"
    output.mkdir(exist_ok=True)
    manifest = {
        "namespace": "microscope-cohort-v1",
        "selection_uses": "provider IDs, task IDs, response availability, SHA256 order only",
        "selection_uses_correctness_rates": False,
        "providers": PROVIDERS,
        "eligible_models_by_provider": eligibility,
        "models_by_split": {
            split: [str(models[i]) for i in selected[split]] for split in selected
        },
        "complete_items_before_hash_selection": complete,
        "tasks": TASKS,
        "items_per_task": 64,
        "items": 256,
        "budgets": [26, 52, 103],
        "study_sha256": hashlib.file_digest(
            destination.open("rb"), "sha256"
        ).hexdigest(),
        "source_sha256": "01006b4ecbdb98ee2f3b6906caa81eaf188ea89efdce9328bcfe57fdcd29beff",
        "item_ids": list(map(str, ids[rows])),
    }
    (output / "cohort.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(
        json.dumps(
            {
                "models_by_split": manifest["models_by_split"],
                "complete_items": complete,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
