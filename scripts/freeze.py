"""Bind the prospective protocol and selected inputs before any fitting."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import numpy as np
import scipy
import torch

ROOT = Path(__file__).resolve().parents[1]


def main():
    destination = ROOT / "results/freeze.json"
    if destination.exists() or any(
        (ROOT / "results" / name).exists()
        for name in [
            "calibration.npz",
            "calibration.json",
            "dev-runs.jsonl.gz",
            "test-runs.jsonl.gz",
            "control-choice.json",
        ]
    ):
        raise ValueError("Refuse a new pre-score freeze after fitting or outcomes")
    paths = [
        "PROTOCOL.md",
        "SOURCES.md",
        "requirements.txt",
        "requirements.lock",
        "data/study.npz",
        "results/cohort.json",
        "results/source-validation.json",
        "results/bootstrap-plan.json",
        "vendor/helm/LICENSE",
        "vendor/helm/reeval_runner.py",
    ]
    paths += [
        str(path.relative_to(ROOT))
        for directory in ["src", "scripts", "tests"]
        for path in sorted((ROOT / directory).glob("*.py"))
    ]
    files = {}
    for relative in paths:
        path = ROOT / relative
        assert path.is_file() and not path.is_symlink()
        with path.open("rb") as stream:
            files[relative] = hashlib.file_digest(stream, "sha256").hexdigest()
    assert (
        files["vendor/helm/reeval_runner.py"]
        == "6c93e5ed754e5702b67d403bbe8395418c1514439f2959eb4f6b5b486433418f"
    )
    cohort = json.loads((ROOT / "results/cohort.json").read_text())
    assert files["data/study.npz"] == cohort["study_sha256"]
    source = json.loads((ROOT / "results/source-validation.json").read_text())
    assert source["passed"] and source["source_cells_checked"] == 7680
    torch.set_num_threads(1)
    report = {
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "before_any_real_calibration_or_dev_test_score": True,
        "source_parquet_sha256": cohort["source_sha256"],
        "files": files,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "logical_cpus": os.cpu_count(),
            "memory_bytes": int(
                subprocess.check_output(["sysctl", "-n", "hw.memsize"])
            ),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "torch": torch.__version__,
            "torch_threads": torch.get_num_threads(),
            "cuda_available": torch.cuda.is_available(),
            "model_inference_or_mps_used": False,
        },
        "source_scope": "unchanged Apache2 HELM numerical component on saved MIT-labelled responses; no model/provider calls",
    }
    destination.write_text(json.dumps(report, indent=2) + "\n")
    print(
        json.dumps(
            {
                "frozen_files": len(files),
                "study_sha256": files["data/study.npz"],
                "frozen_at_utc": report["frozen_at_utc"],
            }
        )
    )


if __name__ == "__main__":
    main()
