"""Inspect availability and identifiers without fitting or scoring an evaluator."""

import hashlib
import json
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]


def main():
    path = ROOT / "data/display_resmat.parquet"
    parquet = pq.ParquetFile(path)
    models = sorted(
        parquet.read(columns=["request.model"]).column(0).unique().to_pylist()
    )
    model_id = {name: i for i, name in enumerate(models)}
    items, keys, tasks, values, conflicts = {}, [], [], [], set()
    rows, duplicates, nulls = 0, 0, 0
    for batch in parquet.iter_batches(batch_size=8192):
        columns = batch.to_pydict()
        for model, text, scenario, benchmark, score in zip(
            *(
                columns[key]
                for key in [
                    "request.model",
                    "input.text",
                    "scenario",
                    "benchmark",
                    "dicho_score",
                ]
            )
        ):
            rows += 1
            if any(
                value is None for value in (model, text, scenario, benchmark, score)
            ):
                nulls += 1
                continue
            if type(score) is not bool:
                raise ValueError("The response must be a released boolean")
            digest = hashlib.sha256(
                json.dumps(
                    [scenario, benchmark, text],
                    ensure_ascii=False,
                    separators=(",", ":"),
                ).encode()
            ).hexdigest()
            if digest not in items:
                items[digest] = len(keys)
                keys.append(digest)
                tasks.append(scenario + "/" + benchmark)
                values.append(np.full(len(models), 2, dtype=np.uint8))
            item = items[digest]
            column = model_id[model]
            before = values[item][column]
            if before != 2:
                duplicates += 1
                if before != int(score):
                    conflicts.add(item)
            values[item][column] = int(score)
        print(json.dumps({"rows_inspected": rows, "item_keys": len(keys)}), flush=True)
    matrix = np.array(values, dtype=np.uint8)
    keep = np.array([i not in conflicts for i in range(len(keys))])
    matrix, keys, tasks = matrix[keep], np.array(keys)[keep], np.array(tasks)[keep]
    np.savez_compressed(
        ROOT / "data/availability.npz",
        answers=matrix,
        item_ids=keys,
        tasks=tasks,
        models=np.array(models),
    )
    summary = {
        "rows": rows,
        "models": models,
        "unique_items_before_conflict_exclusion": len(keep),
        "items": len(keys),
        "duplicate_model_item_rows": duplicates,
        "conflicting_items_excluded": len(conflicts),
        "null_rows_excluded": nulls,
        "task_availability": {
            task: {
                "items": int(np.sum(tasks == task)),
                "models_with_at_least_64_observed_items": [
                    models[i]
                    for i in range(len(models))
                    if np.sum(matrix[tasks == task, i] != 2) >= 64
                ],
            }
            for task in sorted(set(tasks))
        },
        "preflight_only": True,
        "label_distribution_or_performance_computed": False,
    }
    (ROOT / "analysis/structure.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(
        json.dumps(
            {
                k: v
                for k, v in summary.items()
                if k not in ["models", "task_availability"]
            }
        )
    )


if __name__ == "__main__":
    main()
