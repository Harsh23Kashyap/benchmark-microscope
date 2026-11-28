"""Independent scalar reconstruction of source bindings and replay trajectories."""

import argparse
import ast
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path
from typing import List
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
METHODS = [
    "random",
    "stratified",
    "pooled-cat",
    "task-cat",
    "weighted-cat",
    "coverage-cat",
]
SEEDS = [20261128, 20261129, 20261130]
BUDGETS = [26, 52, 103]
MIXTURES = {
    "uniform": [0.25] * 4,
    **{
        f"focus-{task}": [0.7 if i == task else 0.1 for i in range(4)]
        for task in range(4)
    },
}


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def close(actual, expected):
    if isinstance(expected, (list, tuple)):
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            close(a, b)
    elif expected is None:
        assert actual is None
    else:
        assert type(actual) in (int, float) and math.isfinite(actual)
        assert math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9), (
            actual,
            expected,
        )


def sigmoid(value):
    if value >= 0:
        return 1 / (1 + math.exp(-value))
    e = math.exp(value)
    return e / (1 + e)


def components(y, tasks, asked, ease, abilities, pooled):
    selected = set(asked)
    points, derivatives, information = [], [], []
    for task in range(4):
        group = [i for i, t in enumerate(tasks) if t == task]
        ability = abilities[0 if pooled else task]
        unseen = [i for i in group if i not in selected]
        observed = [i for i in group if i in selected]
        probabilities = {i: sigmoid(ability + ease[i]) for i in group}
        points.append(
            (sum(y[i] for i in observed) + math.fsum(probabilities[i] for i in unseen))
            / len(group)
        )
        derivatives.append(
            math.fsum(probabilities[i] * (1 - probabilities[i]) for i in unseen)
            / len(group)
        )
        information.append(
            math.fsum(probabilities[i] * (1 - probabilities[i]) for i in observed)
        )
    return points, derivatives, information


def expected_item(method, step, asked, order, tasks, ease, abilities, weights):
    remaining = [i for i in order if i not in set(asked)]
    rank = {i: n for n, i in enumerate(order)}
    if method == "random":
        return remaining[0]
    if method == "pooled-cat":
        return min(remaining, key=lambda i: (abs(abilities[0] + ease[i]), rank[i]))
    counts = Counter(tasks[i] for i in asked)
    if method in ("stratified", "task-cat"):
        task = step % 4
    elif method == "weighted-cat":
        task = min(
            set(tasks[i] for i in remaining),
            key=lambda t: (-(weights[t] * (step + 1) - counts[t]), t),
        )
    else:
        next_budget = next(b for b in BUDGETS if b > step)
        quota = math.ceil(next_budget / 10)
        _, gradients, information = components(
            [0] * len(tasks), tasks, asked, ease, abilities, False
        )
        choices = []
        for t in range(4):
            candidates = [i for i in remaining if tasks[i] == t]
            if not candidates:
                continue
            candidate = min(
                candidates, key=lambda i: (abs(abilities[t] + ease[i]), rank[i])
            )
            p = sigmoid(abilities[t] + ease[candidate])
            gain = (
                weights[t] ** 2
                * gradients[t] ** 2
                * (
                    1 / max(information[t], 1e-6)
                    - 1 / (max(information[t], 1e-6) + p * (1 - p))
                )
            )
            after = counts.copy()
            after[t] += 1
            deficit = sum(max(0, quota - after[s]) for s in range(4))
            if deficit <= next_budget - step - 1:
                choices.append((t, gain))
        assert choices
        task = min(choices, key=lambda pair: (-round(pair[1], 10), pair[0]))[0]
    candidates = [i for i in remaining if tasks[i] == task]
    return (
        candidates[0]
        if method == "stratified"
        else min(candidates, key=lambda i: (abs(abilities[task] + ease[i]), rank[i]))
    )


def calibration_check(bank, fitted, diagnostic):
    train_names = bank["models"][bank["splits"] == "train"].tolist()
    assert diagnostic["calibration_models"] == train_names and len(train_names) == 17
    assert diagnostic["test_or_dev_columns_used"] is False
    results = []
    for task in [None, 0, 1, 2, 3]:
        rows = (
            list(range(256))
            if task is None
            else [i for i, t in enumerate(bank["tasks"]) if t == task]
        )
        model_columns = np.flatnonzero(bank["splits"] == "train")
        info = diagnostic["pooled"] if task is None else diagnostic["tasks"][task]
        theta = info["calibration_abilities"]
        ease = fitted["pooled" if task is None else "task"][rows].tolist()
        assert len(theta) == 17 and len(ease) == len(rows)
        parameters = theta + ease
        assert all(math.isfinite(x) and -6 <= x <= 6 for x in parameters)
        gradient_theta, gradient_ease = (
            [0.5 * x for x in theta],
            [0.5 * x for x in ease],
        )
        loss = 0.25 * math.fsum(x * x for x in parameters)
        for j, row in enumerate(rows):
            for m, column in enumerate(model_columns):
                label = int(bank["answers"][row, column])
                value = theta[m] + ease[j]
                loss += (
                    max(value, 0) + math.log1p(math.exp(-abs(value))) - label * value
                )
                residual = sigmoid(value) - label
                gradient_theta[m] += residual
                gradient_ease[j] += residual
        assert math.isclose(loss, info["loss"], abs_tol=1e-8, rel_tol=1e-10)
        gradient = gradient_theta + gradient_ease
        projected = [
            max(0, -g) if x <= -6 + 1e-8 else max(0, g) if x >= 6 - 1e-8 else abs(g)
            for x, g in zip(parameters, gradient)
        ]
        assert max(projected) <= 1e-3, max(projected)
        close(max(map(abs, gradient)), info["max_abs_gradient"])
        assert info["success"] is True
        results.append(
            {
                "bank": "pooled" if task is None else f"task-{task}",
                "loss": loss,
                "max_projected_gradient": max(projected),
            }
        )
    return results


def check_trajectory(row, bank, fitted, native_inputs):
    model = bank["models"].tolist().index(row["model"])
    assert row["split"] == str(bank["splits"][model])
    method, weights = row["method"], MIXTURES[row["mixture"]]
    assert row["weights"] == weights
    y = bank["answers"][:, model].tolist()
    tasks = bank["tasks"].tolist()
    ids = bank["item_ids"].tolist()
    ease = fitted["pooled" if method == "pooled-cat" else "task"].tolist()
    order = sorted(
        range(256),
        key=lambda i: hashlib.sha256(
            f"microscope-v1:{row['seed']}:{ids[i]}".encode()
        ).digest(),
    )
    reference = [sum(y[i] for i in range(256) if tasks[i] == t) / 64 for t in range(4)]
    close(row["reference_tasks"], reference)
    assert (
        len(row["events"]) == 103
        and [x["budget"] for x in row["checkpoints"]] == BUDGETS
    )
    asked, theta, checkpoints = [], [0.0] * (1 if method == "pooled-cat" else 4), []
    diagnostics = {
        "mixed_prefixes": 0,
        "mixed_gradient_above_1e_minus4": 0,
        "all_same_prefixes": 0,
        "max_mean_gradient": 0.0,
    }
    for step, event in enumerate(row["events"]):
        close(event["abilities_before"], theta)
        selected = expected_item(
            method, step, asked, order, tasks, ease, theta, weights
        )
        assert type(event["item"]) is int and event["item"] == selected
        assert event["response"] == y[selected] and type(event["response"]) is int
        asked.append(selected)
        updated = event["abilities_after"]
        assert len(updated) == len(theta) and all(
            type(x) in (int, float) and math.isfinite(x) for x in updated
        )
        if method in ("random", "stratified"):
            close(updated, theta)
        else:
            task = 0 if method == "pooled-cat" else tasks[selected]
            close(
                [v for i, v in enumerate(updated) if i != task],
                [v for i, v in enumerate(theta) if i != task],
            )
            group = (
                asked
                if method == "pooled-cat"
                else [i for i in asked if tasks[i] == task]
            )
            key = (
                float(theta[task]),
                tuple(float(y[i]) for i in group),
                tuple(ease[i] for i in group),
            )
            if key in native_inputs:
                close(native_inputs[key], updated[task])
            native_inputs[key] = updated[task]
            gradient = abs(
                math.fsum(sigmoid(updated[task] + ease[i]) - y[i] for i in group)
                / len(group)
            )
            if len(set(y[i] for i in group)) > 1:
                diagnostics["mixed_prefixes"] += 1
                diagnostics["mixed_gradient_above_1e_minus4"] += int(gradient > 1e-4)
                diagnostics["max_mean_gradient"] = max(
                    diagnostics["max_mean_gradient"], gradient
                )
            else:
                diagnostics["all_same_prefixes"] += 1
        theta = updated
        if step + 1 not in BUDGETS:
            continue
        cp = row["checkpoints"][BUDGETS.index(step + 1)]
        assert cp["asked"] == asked
        close(cp["abilities"], theta)
        assert cp["native_calls"] == (
            0 if method in ("random", "stratified") else step + 1
        )
        if method in ("random", "stratified"):
            points = []
            for t in range(4):
                group = [i for i in asked if tasks[i] == t]
                points.append(sum(y[i] for i in group) / len(group) if group else None)
            interval = None
        else:
            points, gradients, information = components(
                y, tasks, asked, ease, theta, method == "pooled-cat"
            )
            variance = (
                (
                    math.fsum(w * g for w, g in zip(weights, gradients)) ** 2
                    / max(sum(information), 1e-6)
                )
                if method == "pooled-cat"
                else math.fsum(
                    w * w * g * g / max(info, 1e-6)
                    for w, g, info in zip(weights, gradients, information)
                )
            )
            center = math.fsum(w * p for w, p in zip(weights, points))
            interval = [
                max(0, center - 1.96 * math.sqrt(variance)),
                min(1, center + 1.96 * math.sqrt(variance)),
            ]
        close(cp["task_estimates"], points)
        estimate = math.fsum(
            w * (0.5 if p is None else p) for w, p in zip(weights, points)
        )
        close(cp["estimate"], estimate)
        close(cp["interval"], interval)
        counts = [sum(tasks[i] == t for i in asked) for t in range(4)]
        if method == "coverage-cat":
            assert min(counts) >= math.ceil((step + 1) / 10)
        exact = math.fsum(w * p for w, p in zip(weights, reference))
        task_errors = [
            abs((0.5 if p is None else p) - truth)
            for p, truth in zip(points, reference)
        ]
        checkpoints.append(
            {
                "model": row["model"],
                "provider": row["model"].split("/")[0],
                "split": row["split"],
                "seed": row["seed"],
                "method": method,
                "mixture": row["mixture"],
                "budget": step + 1,
                "estimate": estimate,
                "reference": exact,
                "absolute_error": abs(estimate - exact),
                "worst_task_error": max(task_errors),
                "task_errors": task_errors,
                "task_estimates": points,
                "task_reference": reference,
                "task_counts": counts,
                "interval": interval,
                "covered": interval[0] <= exact <= interval[1] if interval else None,
                "interval_width": interval[1] - interval[0] if interval else None,
                "empty_tasks": sum(p is None for p in points),
            }
        )
    return checkpoints, diagnostics


def native_parity(inputs, count=100):
    import torch

    torch.set_num_threads(1)
    path = ROOT / "vendor/helm/reeval_runner.py"
    tree = ast.parse(path.read_text())
    cls = next(
        n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "REEvalRunner"
    )
    function = next(
        n
        for n in cls.body
        if isinstance(n, ast.FunctionDef) and n.name == "_estimate_model_ability"
    )
    scope = {"torch": torch, "List": List}
    exec(
        compile(ast.Module(body=[function], type_ignores=[]), str(path), "exec"), scope
    )
    ordered = sorted(
        inputs, key=lambda key: hashlib.sha256(repr(key).encode()).digest()
    )[:count]
    maximum = 0.0
    for old, labels, ease in ordered:
        value = scope[function.name](None, old, list(labels), list(ease))
        error = abs(value - inputs[(old, labels, ease)])
        assert math.isfinite(value) and error <= 1e-6
        maximum = max(maximum, error)
    return {
        "uncached_native_inputs_checked": len(ordered),
        "maximum_absolute_difference": maximum,
        "absolute_tolerance": 1e-6,
    }


def selected_control(cases):
    summaries = {}
    for method in METHODS[:-1]:
        providers = {}
        for row in cases:
            if (
                row["method"] == method
                and row["budget"] == 103
                and row["mixture"] != "uniform"
            ):
                providers.setdefault(row["provider"], []).append(row)
        assert set(providers) == {"meta", "anthropic"}
        summaries[method] = {
            name: math.fsum(
                math.fsum(r[field] for r in group) / len(group)
                for group in providers.values()
            )
            / len(providers)
            for name, field in [
                ("mae", "absolute_error"),
                ("worst_task", "worst_task_error"),
            ]
        }
    selected = min(
        METHODS[:-1],
        key=lambda m: (
            summaries[m]["mae"],
            summaries[m]["worst_task"],
            METHODS.index(m),
        ),
    )
    return selected, summaries


def check_control_choice(cases, choice):
    selected, summaries = selected_control(cases)
    for method in METHODS[:-1]:
        close(choice["development"][method]["mae"], summaries[method]["mae"])
        close(
            choice["development"][method]["worst_task"], summaries[method]["worst_task"]
        )
    assert (
        selected == choice["selected"] and choice["held_out_outcomes_opened"] is False
    )
    assert choice["dev_file_sha256"] == digest(ROOT / "results/dev-runs.jsonl.gz")
    assert choice["calibration_sha256"] == digest(ROOT / "results/calibration.npz")
    return selected


def check_signatures(observed, expected):
    assert observed == expected


def main(split):
    bank, fitted = (
        np.load(ROOT / "data/study.npz"),
        np.load(ROOT / "results/calibration.npz"),
    )
    calibration_metadata = json.loads((ROOT / "results/calibration.json").read_text())
    assert calibration_metadata["file_sha256"] == digest(
        ROOT / "results/calibration.npz"
    )
    calibration = calibration_check(bank, fitted, calibration_metadata)
    models = bank["models"][bank["splits"] == split].tolist()
    expected = [
        (m, s, method, mix)
        for m in models
        for s in SEEDS
        for method in METHODS
        for mix in MIXTURES
    ]
    native_inputs, flattened, observed, diagnostics = {}, [], [], []
    with gzip.open(ROOT / f"results/{split}-runs.jsonl.gz", "rt") as stream:
        for line in stream:
            row = json.loads(line)
            observed.append((row["model"], row["seed"], row["method"], row["mixture"]))
            output, diagnostic = check_trajectory(row, bank, fitted, native_inputs)
            flattened.extend(output)
            diagnostics.append(diagnostic)
    check_signatures(observed, expected)
    if split == "test":
        choice = json.loads((ROOT / "results/control-choice.json").read_text())
        check_control_choice(
            json.loads((ROOT / "results/dev-cases.json").read_text()), choice
        )
    parity = native_parity(native_inputs)
    report = {
        "split": split,
        "trajectories": len(observed),
        "checkpoint_rows": len(flattened),
        "query_events": len(observed) * 103,
        "unique_native_inputs": len(native_inputs),
        "native_gradient_diagnostics": {
            key: max(d[key] for d in diagnostics)
            if key == "max_mean_gradient"
            else sum(d[key] for d in diagnostics)
            for key in diagnostics[0]
        },
        "calibration_checks": calibration,
        **parity,
        "all_source_policy_budget_imputation_interval_checks_passed": True,
        "passed": True,
    }
    (ROOT / f"results/{split}-cases.json").write_text(
        json.dumps(flattened, separators=(",", ":"), allow_nan=False) + "\n"
    )
    (ROOT / f"results/{split}-validation.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=["dev", "test"])
    main(parser.parse_args().split)
