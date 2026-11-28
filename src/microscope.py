"""Rasch calibration and budgeted saved-response measurement."""

import ast
import hashlib
from pathlib import Path
from typing import List
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
import torch

ROOT = Path(__file__).resolve().parents[1]
METHODS = [
    "random",
    "stratified",
    "pooled-cat",
    "task-cat",
    "weighted-cat",
    "coverage-cat",
]


def native_estimator(path):
    tree = ast.parse(Path(path).read_text())
    cls = next(
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "REEvalRunner"
    )
    function = next(
        node
        for node in cls.body
        if isinstance(node, ast.FunctionDef) and node.name == "_estimate_model_ability"
    )
    scope = {"torch": torch, "List": List}
    exec(
        compile(ast.Module(body=[function], type_ignores=[]), str(path), "exec"), scope
    )
    return scope[function.name]


class NativeMemo:
    def __init__(self, path):
        self.raw = native_estimator(path)
        self.cache = {}
        self.calls = 0
        self.hits = 0

    def __call__(self, unused, old_ability, responses, eases):
        key = (old_ability, tuple(responses), tuple(eases))
        if key in self.cache:
            self.hits += 1
            return self.cache[key]
        value = self.raw(None, old_ability, responses, eases)
        self.calls += 1
        self.cache[key] = value
        return value


def calibrate(answers, ridge=0.5):
    values = np.asarray(answers, dtype=float)
    observed = values != 2
    n_items, n_models = values.shape
    y = np.where(observed, values, 0.0)

    def objective(parameters):
        theta, ease = parameters[:n_models], parameters[n_models:]
        logits = ease[:, None] + theta[None, :]
        residual = (expit(logits) - y) * observed
        loss = (
            np.sum((np.logaddexp(0, logits) - y * logits) * observed)
            + ridge * np.dot(parameters, parameters) / 2
        )
        gradient = (
            np.r_[residual.sum(axis=0), residual.sum(axis=1)] + ridge * parameters
        )
        return loss, gradient

    fitted = minimize(
        objective,
        np.zeros(n_items + n_models),
        jac=True,
        method="L-BFGS-B",
        bounds=[(-6, 6)] * (n_items + n_models),
        options={"maxiter": 500, "ftol": 1e-11, "gtol": 1e-7},
    )
    if not fitted.success or not np.isfinite(fitted.x).all():
        raise ValueError(f"Calibration did not converge: {fitted.message}")
    return fitted.x[n_models:], {
        "iterations": int(fitted.nit),
        "loss": float(fitted.fun),
        "success": bool(fitted.success),
        "max_abs_gradient": float(np.max(np.abs(fitted.jac))),
        "calibration_abilities": list(map(float, fitted.x[:n_models])),
    }


def order_for(item_ids, seed):
    return np.array(
        sorted(
            range(len(item_ids)),
            key=lambda i: hashlib.sha256(
                f"microscope-v1:{seed}:{item_ids[i]}".encode()
            ).digest(),
        )
    )


def estimate(answers, tasks, asked, ease, theta, pooled=False):
    selected = np.zeros(len(answers), dtype=bool)
    selected[asked] = True
    points, gradients, information = [], [], []
    for task in range(int(tasks.max()) + 1):
        mask = tasks == task
        observed = mask & selected
        unasked = mask & ~selected
        current = theta[0] if pooled else theta[task]
        probabilities = expit(current + ease)
        points.append(
            float((answers[observed].sum() + probabilities[unasked].sum()) / mask.sum())
        )
        gradients.append(
            float(
                np.sum(probabilities[unasked] * (1 - probabilities[unasked]))
                / mask.sum()
            )
        )
        information.append(
            float(np.sum(probabilities[observed] * (1 - probabilities[observed])))
        )
    return np.array(points), np.array(gradients), np.array(information)


def choose_task(asked_tasks, quotas, gains, remaining):
    counts = np.bincount(asked_tasks, minlength=len(quotas))
    deficit = np.maximum(quotas - counts, 0)
    feasible = []
    for task in range(len(quotas)):
        after = deficit.copy()
        after[task] = max(0, after[task] - 1)
        if np.isfinite(gains[task]) and after.sum() <= remaining - 1:
            feasible.append(task)
    if not feasible:
        raise ValueError("Coverage quota is infeasible")
    return min(feasible, key=lambda task: (-round(gains[task], 10), task))


def replay(answers, tasks, item_ids, ease, method, seed, budgets, weights, native):
    answers = np.asarray(answers, dtype=float)
    tasks = np.asarray(tasks, dtype=int)
    n_tasks = int(tasks.max()) + 1
    order = order_for(item_ids, seed)
    rank = np.empty(len(order), dtype=int)
    rank[order] = np.arange(len(order))
    asked, records, events = [], [], []
    theta = np.zeros(1 if method == "pooled-cat" else n_tasks)
    numerical_calls = 0
    for step in range(max(budgets)):
        remaining = [int(i) for i in order if i not in asked]
        if method == "random":
            item = remaining[0]
        elif method in ("stratified", "task-cat"):
            task = step % n_tasks
            candidates = [i for i in remaining if tasks[i] == task]
            item = (
                candidates[0]
                if method == "stratified"
                else min(
                    candidates, key=lambda i: (abs(theta[task] + ease[i]), rank[i])
                )
            )
        elif method == "pooled-cat":
            item = min(remaining, key=lambda i: (abs(theta[0] + ease[i]), rank[i]))
        elif method == "weighted-cat":
            counts = np.bincount(tasks[asked], minlength=n_tasks)
            eligible = sorted(set(tasks[remaining]))
            task = min(
                eligible, key=lambda t: (-(weights[t] * (step + 1) - counts[t]), t)
            )
            candidates = [i for i in remaining if tasks[i] == task]
            item = min(candidates, key=lambda i: (abs(theta[task] + ease[i]), rank[i]))
        elif method == "coverage-cat":
            next_budget = min(budget for budget in budgets if budget > step)
            points, gradients, information = estimate(
                answers, tasks, asked, ease, theta
            )
            gains = []
            for task in range(n_tasks):
                candidates = [i for i in remaining if tasks[i] == task]
                if not candidates:
                    gains.append(float("-inf"))
                    continue
                candidate = min(
                    candidates, key=lambda i: (abs(theta[task] + ease[i]), rank[i])
                )
                probability = expit(theta[task] + ease[candidate])
                added_information = probability * (1 - probability)
                current_information = max(information[task], 1e-6)
                gains.append(
                    weights[task] ** 2
                    * gradients[task] ** 2
                    * (
                        1 / current_information
                        - 1 / (current_information + added_information)
                    )
                )
            task = choose_task(
                np.array(tasks[asked], dtype=int),
                np.full(n_tasks, int(np.ceil(next_budget * 0.1))),
                gains,
                next_budget - step,
            )
            candidates = [i for i in remaining if tasks[i] == task]
            item = min(candidates, key=lambda i: (abs(theta[task] + ease[i]), rank[i]))
        else:
            raise ValueError(method)
        before = list(map(float, theta))
        asked.append(item)
        if method in ("pooled-cat", "task-cat", "weighted-cat", "coverage-cat"):
            task = 0 if method == "pooled-cat" else tasks[item]
            group = (
                asked
                if method == "pooled-cat"
                else [i for i in asked if tasks[i] == task]
            )
            updated = native(
                None,
                float(theta[task]),
                [float(answers[i]) for i in group],
                [float(ease[i]) for i in group],
            )
            numerical_calls += 1
            if not np.isfinite(updated):
                raise ValueError("Native estimator returned a nonfinite ability")
            theta[task] = updated
        events.append(
            {
                "item": int(item),
                "response": int(answers[item]),
                "abilities_before": before,
                "abilities_after": list(map(float, theta)),
            }
        )
        if step + 1 in budgets:
            if method in ("random", "stratified"):
                task_points = []
                for task in range(n_tasks):
                    group = [i for i in asked if tasks[i] == task]
                    task_points.append(
                        float(np.mean(answers[group])) if group else None
                    )
                points = np.array([0.5 if x is None else x for x in task_points])
                interval = None
            else:
                points, gradients, information = estimate(
                    answers, tasks, asked, ease, theta, method == "pooled-cat"
                )
                variance = float(
                    (np.dot(weights, gradients) ** 2 / max(information.sum(), 1e-6))
                    if method == "pooled-cat"
                    else np.sum(
                        weights**2 * gradients**2 / np.maximum(information, 1e-6)
                    )
                )
                center = float(np.dot(weights, points))
                half_width = 1.96 * np.sqrt(variance)
                interval = [
                    float(max(0.0, center - half_width)),
                    float(min(1.0, center + half_width)),
                ]
                task_points = list(map(float, points))
            records.append(
                {
                    "budget": step + 1,
                    "asked": asked.copy(),
                    "task_estimates": task_points,
                    "estimate": float(np.dot(weights, points)),
                    "interval": interval,
                    "abilities": list(map(float, theta)),
                    "native_calls": numerical_calls,
                }
            )
    return {"checkpoints": records, "events": events}
