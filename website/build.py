"""Build the static instrument from checked measurements, without fitting models."""

import gzip
import hashlib
import html
import importlib.util
import json
import math
from pathlib import Path
import shutil
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
WEB = Path(__file__).resolve().parent
METHODS = {
    "random": "Uniform random",
    "stratified": "Balanced random",
    "pooled-cat": "Pooled CAT",
    "task-cat": "Balanced task CAT",
    "weighted-cat": "Mixture-quota CAT",
    "coverage-cat": "Coverage CAT",
}
DESCRIPTIONS = {
    "random": "Questions sampled without replacement across the whole bank",
    "stratified": "Random questions, with a turn for each task",
    "pooled-cat": "Adaptive questions using one shared ability estimate",
    "task-cat": "Adaptive questions with equal turns and separate task abilities",
    "weighted-cat": "Adaptive questions with task turns proportional to the target score",
    "coverage-cat": "Adaptive allocation with a per-task floor and a conditional variance heuristic",
}
TASKS = ["BoolQ", "IMDB", "TruthfulQA", "Wikifact"]
ESC = html.escape


def file_sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_build_inputs(summary, cases):
    frozen = json.loads((ROOT / "results/freeze.json").read_text())
    for name, expected in frozen["files"].items():
        if file_sha256(ROOT / name) != expected:
            raise ValueError(f"Frozen scientific input changed: {name}")
    for split, expected in [("dev", 360), ("test", 810)]:
        execution = json.loads((ROOT / f"results/{split}-execution.json").read_text())
        validation = json.loads((ROOT / f"results/{split}-validation.json").read_text())
        if (
            execution["trajectories"] != expected
            or execution["checkpoint_rows"] != expected * 3
            or validation.get("passed") is not True
            or summary["validation"][split] != validation
        ):
            raise ValueError(f"Incomplete or mismatched checked {split} evidence")
        if (
            file_sha256(ROOT / f"results/{split}-runs.jsonl.gz")
            != execution["raw_sha256"]
            or file_sha256(ROOT / "results/calibration.npz")
            != execution["calibration_sha256"]
        ):
            raise ValueError(f"Checked {split} raw outputs or calibration changed")
    spec = importlib.util.spec_from_file_location(
        "independent_summary", ROOT / "scripts/check_summary.py"
    )
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    plan = checker.bind_bootstrap_plan(
        ROOT / "results/bootstrap-plan.json",
        frozen["files"]["results/bootstrap-plan.json"],
    )
    choice = json.loads((ROOT / "results/control-choice.json").read_text())
    checker.check(cases, summary, plan, choice["selected"])
    names = [
        "data/study.npz",
        "PROTOCOL.md",
        "results/freeze.json",
        "results/calibration.json",
        "results/calibration.npz",
        "results/control-choice.json",
        "results/dev-execution.json",
        "results/dev-runs.jsonl.gz",
        "results/dev-validation.json",
        "results/test-execution.json",
        "results/test-runs.jsonl.gz",
        "results/test-validation.json",
        "results/test-cases.json",
        "results/summary.json",
        "results/summary-validation.json",
    ]
    return {
        "scope": "Website input identities after fresh independent scalar summary recount; native numerical replay was independently validated separately",
        "files": {name: file_sha256(ROOT / name) for name in names},
        "frozen_scientific_commit": "2a556dffa102198f2635de5772331ddbe03abf90",
        "development_control_commit": "9a1c0f6ab16344d12c0a99a8f379d024ed4ae2b9",
    }


def percent(value):
    return f"{100 * value:.1f}%"


def points(value):
    return f"{100 * value:.2f} pp"


def measurement(row):
    interval = row["interval"]
    interval_markup = (
        ""
        if interval is None
        else f'<span class="interval-line" style="--from:{100 * interval[0]:.8f}%;--to:{100 * interval[1]:.8f}%"></span>'
    )
    interval_note = (
        "No interval is supplied for this random control"
        if interval is None
        else f"Approximate interval {percent(interval[0])}–{percent(interval[1])}. The 256-item reference {'falls inside' if row['covered'] else 'falls outside'} it."
    )
    if interval and not row["covered"] and any(
        percent(bound) == percent(row["reference"]) for bound in interval
    ):
        interval_note += " Rounded boundary values can look equal; coverage uses the full saved precision."
    return f'<dl class="measurement-values"><div><dt>Saved {row["budget"]}-query estimate</dt><dd class="estimate">{percent(row["estimate"])}</dd></div><div><dt><span class="reference-mark" aria-hidden="true"></span>256-item reference</dt><dd>{percent(row["reference"])}</dd></div></dl><div class="score-ruler" role="img" aria-label="Estimated score {percent(row["estimate"])} and 256-item reference {percent(row["reference"])}">{interval_markup}<span class="reference-tick" style="--at:{100 * row["reference"]:.8f}%"></span><span class="estimate-dot" style="--at:{100 * row["estimate"]:.8f}%"></span></div><div class="ruler-ends" aria-hidden="true"><span>0%</span><span>100%</span></div><div class="measurement-foot"><span>Absolute score error</span><strong>{points(row["absolute_error"])}</strong></div><p class="interval-note">{interval_note}</p>'


def matrix(asked, answers):
    selected = set(asked)
    panels = []
    for task in range(4):
        marks = []
        for number in range(64):
            index = task * 64 + number
            x, y = 5 + (number % 16) * 11, 7 + (number // 16) * 12
            marks.append(
                f'<rect x="{x - 2.5}" y="{y - 2.5}" width="5" height="5" fill="none" stroke="var(--border)" stroke-width=".8"/>'
            )
            if index in selected:
                shape = (
                    f'<rect x="{x - 3}" y="{y - 3}" width="6" height="6" fill="var(--ink)"/>'
                    if answers[index]
                    else f'<path d="M{x - 3},{y - 3}l6,6m-6,0l6,-6" stroke="var(--ink)" stroke-width="1.4"/>'
                )
                marks.append(
                    f'<g class="question-mark" data-item="{index}">{shape}</g>'
                )
        count = sum(i // 64 == task for i in asked)
        panels.append(
            f'<div class="sampling-panel"><p class="sampling-panel-label"><span>{TASKS[task]}</span><span data-task-count="{task}">{count} / 64</span></p><svg class="sampling-svg" viewBox="0 0 176 50" role="img" aria-label="{TASKS[task]}: {count} of 64 questions queried">{"".join(marks)}</svg></div>'
        )
    return "".join(panels)


def task_counts(row):
    return "".join(
        f"<div><dt>{name}</dt><dd>{percent(row['task_estimates'][task]) if row['task_estimates'][task] is not None else '50% fallback'}<small>{percent(row['task_reference'][task])} reference</small></dd></div>"
        for task, name in enumerate(TASKS)
    )


def table_rows(row):
    return "".join(
        f'<tr><th scope="row">{name}</th><td>{row["task_counts"][task]} / 64</td><td>{percent(row["task_estimates"][task]) if row["task_estimates"][task] is not None else "50% fallback: no queried item"}</td><td>{percent(row["task_reference"][task])}</td><td>{points(row["task_errors"][task])}</td></tr>'
        for task, name in enumerate(TASKS)
    )


def comparison_rows(summary, mixture, budget):
    rows = [
        row
        for row in summary["comparisons"]
        if row["mixture"] == mixture and row["budget"] == budget
    ]
    return "".join(
        f'<tr><th scope="row">{METHODS[row["method"]]}</th><td>{points(row["mae"])}</td><td>{points(row["mean_worst_task_error"])}</td><td>{percent(row["interval_coverage"]) if row["interval_coverage"] is not None else "Not supplied"}</td><td>{row["mean_spearman"]:.3f}</td></tr>'
        if row["mean_spearman"] is not None
        else f'<tr><th scope="row">{METHODS[row["method"]]}</th><td>{points(row["mae"])}</td><td>{points(row["mean_worst_task_error"])}</td><td>{percent(row["interval_coverage"]) if row["interval_coverage"] is not None else "Not supplied"}</td><td>Undefined</td></tr>'
        for row in rows
    )


def comparison_svg(summary, mixture):
    rows = [row for row in summary["comparisons"] if row["mixture"] == mixture]
    maximum = max(5, math.ceil(max(row["mae"] * 100 for row in rows) / 5) * 5)
    control = summary["primary"]["control"]
    shapes = []
    for y in [0, 120, 240]:
        shapes.append(f'<path d="M0,{y}H600" stroke="var(--line)" stroke-width="1"/>')
    for number, method in enumerate(METHODS):
        values = sorted(
            [row for row in rows if row["method"] == method],
            key=lambda row: row["budget"],
        )
        coordinates = [
            (600 * (row["budget"] - 26) / 77, 240 * (1 - row["mae"] * 100 / maximum))
            for row in values
        ]
        color = (
            "var(--accent)"
            if method == "coverage-cat"
            else "var(--ink)"
            if method == control
            else "var(--muted)"
        )
        width = 3 if method in [control, "coverage-cat"] else 1.5
        dash = (
            ""
            if method in [control, "coverage-cat"]
            else ["3 4", "8 4", "2 3", "10 3 2 3", "6 3"][number % 5]
        )
        shapes.append(
            f'<polyline points="{" ".join(f"{x:.6f},{y:.6f}" for x, y in coordinates)}" fill="none" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>'
        )
        for x, y in coordinates:
            shapes.append(f'<circle cx="{x:.6f}" cy="{y:.6f}" r="3" fill="{color}"/>')
    return f'<div class="chart-y-labels" aria-hidden="true"><span>{maximum}</span><span>{maximum / 2:g}</span><span>0</span></div><svg viewBox="0 0 600 240" preserveAspectRatio="none" role="img" aria-label="Mean absolute score error for six methods at 26, 52 and 103 queries. Read the values in the comparison table.">{"".join(shapes)}</svg>'


def comparison_legend(control):
    labels = []
    for number, (method, label) in enumerate(METHODS.items()):
        color = (
            "var(--accent)"
            if method == "coverage-cat"
            else "var(--ink)"
            if method == control
            else "var(--muted)"
        )
        width = 3 if method in [control, "coverage-cat"] else 1.5
        dash = (
            ""
            if method in [control, "coverage-cat"]
            else ["3 4", "8 4", "2 3", "10 3 2 3", "6 3"][number % 5]
        )
        labels.append(
            f'<span><svg viewBox="0 0 24 10" aria-hidden="true"><path d="M0,5H24" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/></svg>{label}</span>'
        )
    return "".join(labels)


def hero_figure(row):
    shapes = []
    for task, count in enumerate(row["task_counts"]):
        x = 24 + task * 96
        height = count / 64 * 168
        color = [
            "var(--chart-one)",
            "var(--chart-two)",
            "var(--chart-three)",
            "var(--chart-four)",
        ][task]
        shapes.append(
            f'<rect x="{x}" y="16" width="56" height="168" fill="none" stroke="var(--border)"/><path d="M{x - 4},16h64" stroke="var(--ink)" stroke-width="2"/><rect class="hero-dot" style="--delay:{task * 80}ms" x="{x + 1}" y="{184 - height:.6f}" width="54" height="{height:.6f}" fill="{color}"/>'
        )
    labels = "".join(
        f"<div><dt>{name}</dt><dd>{row['task_counts'][task]}</dd></div>"
        for task, name in enumerate(TASKS)
    )
    accessible_counts = ", ".join(
        f"{name} {row['task_counts'][task]}" for task, name in enumerate(TASKS)
    )
    return f'<svg viewBox="0 0 400 200" role="img" aria-label="Actual uniform-mixture coverage CAT query counts: {accessible_counts}">{"".join(shapes)}</svg><dl class="hero-task-labels">{labels}</dl>'


def main():
    validation = json.loads((ROOT / "results/summary-validation.json").read_text())
    if validation.get("passed") is not True:
        raise ValueError("No independently checked summary is available")
    summary = json.loads((ROOT / "results/summary.json").read_text())
    cases = json.loads((ROOT / "results/test-cases.json").read_text())
    provenance = verify_build_inputs(summary, cases)
    copy = json.loads((WEB / "copy.json").read_text())
    bank = np.load(ROOT / "data/study.npz")
    models = bank["models"][bank["splits"] == "test"].tolist()
    answers = {
        model: bank["answers"][:, bank["models"].tolist().index(model)].tolist()
        for model in models
    }
    trajectories = []
    with gzip.open(ROOT / "results/test-runs.jsonl.gz", "rt") as stream:
        for line in stream:
            row = json.loads(line)
            if (
                len(row["events"]) != 103
                or len({event["item"] for event in row["events"]}) != 103
                or any(
                    event["response"] != answers[row["model"]][event["item"]]
                    for event in row["events"]
                )
            ):
                raise ValueError(
                    "Saved sequence disagrees with the selected source responses"
                )
            trajectories.append(
                {key: row[key] for key in ["model", "seed", "method", "mixture"]}
                | {"asked": [event["item"] for event in row["events"]]}
            )
    mixtures = ["uniform"] + [f"focus-{number}" for number in range(4)]
    expected_sequences = {
        (model, seed, method, mixture)
        for model in models
        for seed in [20261128, 20261129, 20261130]
        for method in METHODS
        for mixture in mixtures
    }
    if (
        len(trajectories) != 810
        or {
            tuple(row[key] for key in ["model", "seed", "method", "mixture"])
            for row in trajectories
        }
        != expected_sequences
    ):
        raise ValueError("Saved trajectory coverage is incomplete or duplicated")
    if len(cases) != 2430 or {
        tuple(row[key] for key in ["model", "seed", "method", "mixture"])
        + (row["budget"],)
        for row in cases
    } != {
        signature + (budget,)
        for signature in expected_sequences
        for budget in [26, 52, 103]
    }:
        raise ValueError("Saved checkpoint coverage is incomplete or duplicated")
    initial = next(
        row
        for row in cases
        if row["model"] == models[0]
        and row["seed"] == 20261128
        and row["method"] == "coverage-cat"
        and row["mixture"] == "uniform"
        and row["budget"] == 103
    )
    sequence = next(
        row["asked"]
        for row in trajectories
        if all(
            row[key] == initial[key] for key in ["model", "seed", "method", "mixture"]
        )
    )
    payload = {
        "models": models,
        "tasks": TASKS,
        "item_ids": bank["item_ids"].tolist(),
        "answers": answers,
        "cases": cases,
        "trajectories": trajectories,
        "comparisons": summary["comparisons"],
        "primary": summary["primary"],
        "method_labels": METHODS,
        "method_descriptions": DESCRIPTIONS,
        "source": {
            "bank_sha256": "684afdac9f902d5897be43877adcca4f968e509652babcaf895496415557bd30",
            "protocol_freeze_commit": "2a556dffa102198f2635de5772331ddbe03abf90",
        },
    }
    values = {
        "STYLES": (WEB / "style.css").read_text(),
        "EDITOR": (WEB / "editor.html").read_text(),
        "HERO_FIGURE": hero_figure(initial),
        "HERO_MODEL": ESC(models[0]),
        "EXTENSION_MAE": points(summary["primary"]["extension_mae"]),
        "CONTROL_MAE": points(summary["primary"]["control_mae"]),
        "CONTROL_LABEL": METHODS[summary["primary"]["control"]],
        "PRIMARY_DELTA": f"{summary['primary']['delta_mae'] * 100:+.2f} pp",
        "PRIMARY_INTERVAL": "Descriptive 95% cluster interval: "
        + " to ".join(
            f"{x * 100:+.2f} pp"
            for x in summary["primary"]["delta_mae_95pct_cluster_bootstrap"]
        ),
        "INITIAL_MODEL": ESC(models[0]),
        "INITIAL_METHOD_DESCRIPTION": DESCRIPTIONS["coverage-cat"],
        "INITIAL_MEASUREMENT": measurement(initial),
        "INITIAL_MATRIX": matrix(sequence, answers[models[0]]),
        "INITIAL_TASK_COUNTS": task_counts(initial),
        "INITIAL_RUN_ROWS": table_rows(initial),
        "INITIAL_COMPARISON": comparison_svg(summary, "uniform"),
        "INITIAL_COMPARISON_ROWS": comparison_rows(summary, "uniform", 103),
        "MODEL_BUTTONS": "".join(
            f'<li><button type="button" data-model="{ESC(model, quote=True)}" aria-pressed="{str(model == models[0]).lower()}">{ESC(model.split("/", 1)[1])}<small>{ESC(model.split("/", 1)[0])}</small></button></li>'
            for model in models
        ),
        "METHOD_CONTROLS": "".join(
            f'<label><input type="radio" name="method" value="{method}" {"checked" if method == "coverage-cat" else ""}>{label}</label>'
            for method, label in METHODS.items()
        ),
        "MIXTURE_CONTROLS": "".join(
            f'<button type="button" data-mixture="{key}" aria-pressed="{str(key == "uniform").lower()}">{name}</button>'
            for key, name in [("uniform", "Equal tasks")]
            + [(f"focus-{i}", f"{task} first") for i, task in enumerate(TASKS)]
        ),
        "COMPARISON_LEGEND": comparison_legend(summary["primary"]["control"]),
    }
    values.update({key.upper(): ESC(value) for key, value in copy.items()})
    rendered = (WEB / "template.html").read_text()
    for key, value in values.items():
        rendered = rendered.replace(f"@@{key}@@", value)
    if "@@" in rendered:
        raise ValueError("An unresolved page token remains")
    destination = WEB / "dist"
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir()
    (destination / "index.html").write_text(rendered)
    (destination / "data.json").write_text(
        json.dumps(payload, separators=(",", ":"), allow_nan=False) + "\n"
    )
    (destination / "summary.json").write_bytes(
        (ROOT / "results/summary.json").read_bytes()
    )
    (destination / "provenance.json").write_text(
        json.dumps(provenance, indent=2) + "\n"
    )
    for name in ["app.js", "icon.svg"]:
        shutil.copyfile(WEB / name, destination / name)
    for family in ["karla", "azeret-mono"]:
        target = destination / "fonts" / family
        target.mkdir(parents=True)
        for path in (WEB / "fonts" / family).iterdir():
            if path.name in ["OFL.txt", "SOURCE.txt"] or (
                "normal" in path.name and path.suffix == ".woff2"
            ):
                shutil.copyfile(path, target / path.name)
    (destination / ".nojekyll").touch()
    error_page = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><base href="/benchmark-microscope/"><meta name="robots" content="noindex"><title>Page not found · Benchmark Microscope</title><style id="ui-page-styles">{values["STYLES"]}</style></head><body><main id="ui-content" class="wrap error-page"><span class="eyebrow">Benchmark Microscope · page not found</span><h1>This page is outside the saved bank</h1><p>The measurement tool and source evidence are on the main page.</p><p><a class="primary" href="/benchmark-microscope/">Return to the instrument</a></p></main>{values["EDITOR"]}</body></html>'
    (destination / "404.html").write_text(error_page)
    print(
        json.dumps(
            {
                "cases": len(cases),
                "trajectories": len(trajectories),
                "application_data_bytes": (destination / "data.json").stat().st_size,
                "built_from_validated_results": True,
            }
        )
    )


if __name__ == "__main__":
    main()
