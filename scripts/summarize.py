"""Summarize independently checked finite-bank measurements."""

from collections import defaultdict
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
METHODS = [
    "random",
    "stratified",
    "pooled-cat",
    "task-cat",
    "weighted-cat",
    "coverage-cat",
]


def assess_target(baseline, extension, worst_delta):
    informative = baseline >= 1e-6
    margins = [0.9 * baseline - extension, 0.01 - worst_delta]
    if not informative:
        status = "uninformative_baseline"
    elif min(margins) > 1e-9:
        status = "met"
    elif min(margins) < -1e-9:
        status = "missed"
    else:
        status = "numerical_boundary"
    return {
        "baseline_informative": informative,
        "baseline_mae_floor": 1e-6,
        "target_arithmetic_tolerance": 1e-9,
        "relative_mae_reduction": (baseline - extension) / baseline
        if informative
        else None,
        "advancement_target_status": status,
        "advancement_target_met": status == "met",
    }


def primary(cases, control, plan):
    rows = [r for r in cases if r["budget"] == 103 and r["mixture"] != "uniform"]
    providers = plan["providers"]
    by_provider = {}
    for method in [control, "coverage-cat"]:
        by_provider[method] = {
            p: {
                field: float(
                    np.mean(
                        [
                            r[field]
                            for r in rows
                            if r["method"] == method and r["provider"] == p
                        ]
                    )
                )
                for field in ["absolute_error", "worst_task_error"]
            }
            for p in providers
        }
    control_errors = np.array(
        [by_provider[control][p]["absolute_error"] for p in providers]
    )
    extension_errors = np.array(
        [by_provider["coverage-cat"][p]["absolute_error"] for p in providers]
    )
    control_worst = np.array(
        [by_provider[control][p]["worst_task_error"] for p in providers]
    )
    extension_worst = np.array(
        [by_provider["coverage-cat"][p]["worst_task_error"] for p in providers]
    )
    indices = np.array(plan["resampled_provider_indices"])
    differences = (extension_errors - control_errors)[indices].mean(axis=1)
    worst_differences = (extension_worst - control_worst)[indices].mean(axis=1)
    baseline, extension = float(control_errors.mean()), float(extension_errors.mean())
    worst_delta = float((extension_worst - control_worst).mean())
    return {
        "control": control,
        "budget": 103,
        "models": 9,
        "provider_clusters": 3,
        "focused_mixtures": 4,
        "seeds": 3,
        "control_mae": baseline,
        "extension_mae": extension,
        "delta_mae": extension - baseline,
        "delta_mae_95pct_cluster_bootstrap": np.quantile(
            differences, [0.025, 0.975]
        ).tolist(),
        "control_worst_task_error": float(control_worst.mean()),
        "extension_worst_task_error": float(extension_worst.mean()),
        "delta_worst_task_error": worst_delta,
        "delta_worst_task_95pct_cluster_bootstrap": np.quantile(
            worst_differences, [0.025, 0.975]
        ).tolist(),
        **assess_target(baseline, extension, worst_delta),
        "provider_means": by_provider,
        "uncertainty_scope": "descriptive paired bootstrap over only three provider clusters",
    }


def aggregate(cases):
    groups = defaultdict(list)
    for row in cases:
        groups[(row["method"], row["budget"], row["mixture"])].append(row)
    output = []
    for (method, budget, mixture), rows in groups.items():
        correlations = []
        for seed in [20261128, 20261129, 20261130]:
            group = [r for r in rows if r["seed"] == seed]
            estimates = [r["estimate"] for r in group]
            references = [r["reference"] for r in group]
            correlation = (
                None
                if len(set(estimates)) < 2 or len(set(references)) < 2
                else float(spearmanr(estimates, references).statistic)
            )
            correlations.append(correlation)
        intervals = [r for r in rows if r["covered"] is not None]
        output.append(
            {
                "method": method,
                "budget": budget,
                "mixture": mixture,
                "rows": len(rows),
                "mae": float(np.mean([r["absolute_error"] for r in rows])),
                "mean_worst_task_error": float(
                    np.mean([r["worst_task_error"] for r in rows])
                ),
                "task_mae": np.mean([r["task_errors"] for r in rows], axis=0).tolist(),
                "mean_task_queries": np.mean(
                    [r["task_counts"] for r in rows], axis=0
                ).tolist(),
                "spearman_by_seed": correlations,
                "mean_spearman": float(
                    np.mean([x for x in correlations if x is not None])
                )
                if any(x is not None for x in correlations)
                else None,
                "interval_coverage": float(np.mean([r["covered"] for r in intervals]))
                if intervals
                else None,
                "mean_interval_width": float(
                    np.mean([r["interval_width"] for r in intervals])
                )
                if intervals
                else None,
                "empty_task_events": sum(r["empty_tasks"] for r in rows),
            }
        )
    return output


def main():
    choice = json.loads((ROOT / "results/control-choice.json").read_text())
    cases = json.loads((ROOT / "results/test-cases.json").read_text())
    plan_path = ROOT / "results/bootstrap-plan.json"
    frozen = json.loads((ROOT / "results/freeze.json").read_text())
    with plan_path.open("rb") as stream:
        assert (
            hashlib.file_digest(stream, "sha256").hexdigest()
            == frozen["files"]["results/bootstrap-plan.json"]
        )
    plan = json.loads(plan_path.read_text())
    summary = {
        "primary": primary(cases, choice["selected"], plan),
        "comparisons": aggregate(cases),
        "dev_control_choice": choice,
        "validation": {
            split: json.loads((ROOT / f"results/{split}-validation.json").read_text())
            for split in ["dev", "test"]
        },
        "source_validation": json.loads(
            (ROOT / "results/source-validation.json").read_text()
        ),
    }
    (ROOT / "results/summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n"
    )
    print(json.dumps(summary["primary"], indent=2))


if __name__ == "__main__":
    main()
