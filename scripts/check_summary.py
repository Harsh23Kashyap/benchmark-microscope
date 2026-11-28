"""Recount published summaries with scalar arithmetic and average-rank correlation."""

import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check_bootstrap_plan(plan):
    from numpy.random import default_rng

    assert set(plan) == {
        "unit",
        "providers",
        "seed",
        "resamples",
        "resampled_provider_indices",
    }
    assert plan["unit"] == "provider cluster"
    assert plan["providers"] == ["AlephAlpha", "ai21", "cohere"]
    assert type(plan["seed"]) is int and plan["seed"] == 20261128
    assert type(plan["resamples"]) is int and plan["resamples"] == 2000
    draws = plan["resampled_provider_indices"]
    assert len(draws) == 2000
    assert all(
        len(row) == 3 and all(type(i) is int and 0 <= i < 3 for i in row)
        for row in draws
    )
    assert draws == default_rng(20261128).integers(0, 3, size=(2000, 3)).tolist()


def bind_bootstrap_plan(path, expected_sha256):
    raw = Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == expected_sha256
    plan = json.loads(raw)
    check_bootstrap_plan(plan)
    return plan


def mean(values):
    return math.fsum(values) / len(values)


def close(actual, expected):
    assert math.isfinite(actual) and math.isclose(
        actual, expected, abs_tol=1e-9, rel_tol=1e-9
    )


def quantile(values, q):
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    low = math.floor(position)
    high = math.ceil(position)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def ranks(values):
    return [
        (1 + sum(v < x for v in values) + sum(v <= x for v in values)) / 2
        for x in values
    ]


def correlation(a, b):
    if len(set(a)) < 2 or len(set(b)) < 2:
        return None
    x, y = ranks(a), ranks(b)
    mx, my = mean(x), mean(y)
    return math.fsum((u - mx) * (v - my) for u, v in zip(x, y)) / math.sqrt(
        math.fsum((u - mx) ** 2 for u in x) * math.fsum((v - my) ** 2 for v in y)
    )


def check(cases, summary, plan, control):
    check_bootstrap_plan(plan)
    primary = summary["primary"]
    assert primary["control"] == control
    providers = plan["providers"]
    selected = [r for r in cases if r["budget"] == 103 and r["mixture"] != "uniform"]
    assert len(selected) == 9 * 3 * 4 * 6
    means = {
        method: {
            p: {
                field: mean(
                    [
                        r[field]
                        for r in selected
                        if r["method"] == method and r["provider"] == p
                    ]
                )
                for field in ["absolute_error", "worst_task_error"]
            }
            for p in providers
        }
        for method in [control, "coverage-cat"]
    }
    for method in means:
        for provider in means[method]:
            for field, value in means[method][provider].items():
                close(primary["provider_means"][method][provider][field], value)
    baseline = mean([means[control][p]["absolute_error"] for p in providers])
    extension = mean([means["coverage-cat"][p]["absolute_error"] for p in providers])
    worst_control = mean([means[control][p]["worst_task_error"] for p in providers])
    worst_extension = mean(
        [means["coverage-cat"][p]["worst_task_error"] for p in providers]
    )
    for key, value in {
        "control_mae": baseline,
        "extension_mae": extension,
        "delta_mae": extension - baseline,
        "control_worst_task_error": worst_control,
        "extension_worst_task_error": worst_extension,
        "delta_worst_task_error": worst_extension - worst_control,
    }.items():
        close(primary[key], value)
    informative = baseline >= 1e-6
    assert primary["baseline_informative"] == informative
    assert (
        primary["baseline_mae_floor"] == 1e-6
        and primary["target_arithmetic_tolerance"] == 1e-9
    )
    if informative:
        close(primary["relative_mae_reduction"], (baseline - extension) / baseline)
    else:
        assert primary["relative_mae_reduction"] is None
    reduction_margin = baseline * 0.9 - extension
    guard_margin = 0.01 - (worst_extension - worst_control)
    status = (
        "uninformative_baseline"
        if not informative
        else "missed"
        if reduction_margin < -1e-9 or guard_margin < -1e-9
        else "met"
        if reduction_margin > 1e-9 and guard_margin > 1e-9
        else "numerical_boundary"
    )
    assert primary["advancement_target_status"] == status
    assert primary["advancement_target_met"] == (status == "met")
    for field, destination in [
        ("absolute_error", "delta_mae_95pct_cluster_bootstrap"),
        ("worst_task_error", "delta_worst_task_95pct_cluster_bootstrap"),
    ]:
        draws = [
            mean(
                [
                    means["coverage-cat"][providers[i]][field]
                    - means[control][providers[i]][field]
                    for i in sample
                ]
            )
            for sample in plan["resampled_provider_indices"]
        ]
        for actual, q in zip(primary[destination], [0.025, 0.975]):
            close(actual, quantile(draws, q))
    signatures = {(r["method"], r["budget"], r["mixture"]) for r in cases}
    assert [
        (r["method"], r["budget"], r["mixture"]) for r in summary["comparisons"]
    ] == list(dict.fromkeys((r["method"], r["budget"], r["mixture"]) for r in cases))
    assert len(signatures) == 6 * 3 * 5
    for result in summary["comparisons"]:
        rows = [
            r
            for r in cases
            if (r["method"], r["budget"], r["mixture"])
            == (result["method"], result["budget"], result["mixture"])
        ]
        assert result["rows"] == len(rows) == 27
        close(result["mae"], mean([r["absolute_error"] for r in rows]))
        close(
            result["mean_worst_task_error"], mean([r["worst_task_error"] for r in rows])
        )
        for t in range(4):
            close(result["task_mae"][t], mean([r["task_errors"][t] for r in rows]))
            close(
                result["mean_task_queries"][t],
                mean([r["task_counts"][t] for r in rows]),
            )
        correlations = []
        for seed in [20261128, 20261129, 20261130]:
            group = [r for r in rows if r["seed"] == seed]
            correlations.append(
                correlation(
                    [r["estimate"] for r in group], [r["reference"] for r in group]
                )
            )
        for actual, expected in zip(result["spearman_by_seed"], correlations):
            assert (
                actual is None
                if expected is None
                else math.isclose(actual, expected, abs_tol=1e-9)
            )
        nonempty = [x for x in correlations if x is not None]
        assert (
            result["mean_spearman"] is None
            if not nonempty
            else math.isclose(result["mean_spearman"], mean(nonempty), abs_tol=1e-9)
        )
        intervals = [r for r in rows if r["covered"] is not None]
        if intervals:
            close(result["interval_coverage"], mean([r["covered"] for r in intervals]))
            close(
                result["mean_interval_width"],
                mean([r["interval_width"] for r in intervals]),
            )
        else:
            assert (
                result["interval_coverage"] is None
                and result["mean_interval_width"] is None
            )
        assert result["empty_task_events"] == sum(r["empty_tasks"] for r in rows)
    return {
        "primary_and_all_90_comparisons_checked": True,
        "paired_bootstrap_draws": len(plan["resampled_provider_indices"]),
        "scalar_rank_correlation_recounts": 270,
        "passed": True,
    }


if __name__ == "__main__":
    cases = json.loads((ROOT / "results/test-cases.json").read_text())
    summary = json.loads((ROOT / "results/summary.json").read_text())
    frozen = json.loads((ROOT / "results/freeze.json").read_text())
    plan = bind_bootstrap_plan(
        ROOT / "results/bootstrap-plan.json",
        frozen["files"]["results/bootstrap-plan.json"],
    )
    choice = json.loads((ROOT / "results/control-choice.json").read_text())
    report = check(cases, summary, plan, choice["selected"])
    (ROOT / "results/summary-validation.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report))
