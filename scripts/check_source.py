"""Independently bind each selected numeric cell to the pinned Parquet release."""

import hashlib
import json
from pathlib import Path
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]


def main():
    bank = np.load(ROOT / "data/study.npz")
    manifest = json.loads((ROOT / "results/cohort.json").read_text())
    path = ROOT / "data/display_resmat.parquet"
    actual_sha = hashlib.file_digest(path.open("rb"), "sha256").hexdigest()
    assert actual_sha == manifest["source_sha256"]
    assert (
        hashlib.file_digest((ROOT / "data/study.npz").open("rb"), "sha256").hexdigest()
        == manifest["study_sha256"]
    )
    rows = {key: i for i, key in enumerate(bank["item_ids"].tolist())}
    models = {name: i for i, name in enumerate(bank["models"].tolist())}
    expected = {(i, j) for i in range(len(rows)) for j in range(len(models))}
    seen = set()
    source_scenarios = pa.array(
        [name.split("/")[0] for name in bank["task_names"].tolist()]
    )
    source_models = pa.array(list(models))
    for batch in pq.ParquetFile(path).iter_batches(batch_size=16384):
        table = pa.Table.from_batches([batch])
        mask = pc.and_(
            pc.is_in(pc.cast(table["request.model"], pa.string()), source_models),
            pc.and_(
                pc.is_in(pc.cast(table["scenario"], pa.string()), source_scenarios),
                pc.equal(pc.cast(table["benchmark"], pa.string()), "classic"),
            ),
        )
        values = table.filter(mask).to_pydict()
        for name, text, scenario, benchmark, response in zip(
            *(
                values[k]
                for k in [
                    "request.model",
                    "input.text",
                    "scenario",
                    "benchmark",
                    "dicho_score",
                ]
            )
        ):
            key = hashlib.sha256(
                json.dumps(
                    [scenario, benchmark, text],
                    ensure_ascii=False,
                    separators=(",", ":"),
                ).encode()
            ).hexdigest()
            if key not in rows:
                continue
            i, j = rows[key], models[name]
            assert (i, j) not in seen
            assert scenario + "/" + benchmark == bank["task_names"][bank["tasks"][i]]
            assert type(response) is bool and int(response) == int(
                bank["answers"][i, j]
            )
            seen.add((i, j))
    assert seen == expected
    split_models = {
        split: bank["models"][bank["splits"] == split].tolist()
        for split in ["train", "dev", "test"]
    }
    assert split_models == manifest["models_by_split"]
    assert [len(split_models[k]) for k in ["train", "dev", "test"]] == [17, 4, 9]
    report = {
        "source_sha256": actual_sha,
        "selected_sha256": manifest["study_sha256"],
        "source_cells_checked": len(seen),
        "calibration_cells": 256 * 17,
        "all_selected_item_ids_and_labels_match": True,
        "split_models_match": True,
        "passed": True,
    }
    (ROOT / "results/source-validation.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report))


if __name__ == "__main__":
    main()
