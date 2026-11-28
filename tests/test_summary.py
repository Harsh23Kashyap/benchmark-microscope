import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np

from scripts.summarize import aggregate, primary, assess_target
from scripts.check_summary import (
    check,
    correlation,
    bind_bootstrap_plan,
    check_bootstrap_plan,
)


class SummaryTests(unittest.TestCase):
    def cases(self):
        rows = []
        methods = [
            "random",
            "stratified",
            "pooled-cat",
            "task-cat",
            "weighted-cat",
            "coverage-cat",
        ]
        for provider in ["AlephAlpha", "ai21", "cohere"]:
            for model in range(3):
                for seed in [20261128, 20261129, 20261130]:
                    for method in methods:
                        for mixture in [
                            "uniform",
                            "focus-0",
                            "focus-1",
                            "focus-2",
                            "focus-3",
                        ]:
                            for budget in [26, 52, 103]:
                                error = (
                                    0.01
                                    if method == "stratified"
                                    else 0.03
                                    if method == "coverage-cat"
                                    else 0.1
                                )
                                reference = 0.25 + model * 0.1
                                interval = (
                                    None
                                    if method in ["random", "stratified"]
                                    else [
                                        reference + error - 0.005,
                                        reference + error + 0.005,
                                    ]
                                )
                                counts = [budget // 4] * 4
                                for i in range(budget % 4):
                                    counts[i] += 1
                                rows.append(
                                    {
                                        "model": f"{provider}/authored-{model}",
                                        "provider": provider,
                                        "seed": seed,
                                        "method": method,
                                        "mixture": mixture,
                                        "budget": budget,
                                        "estimate": reference + error,
                                        "reference": reference,
                                        "absolute_error": error,
                                        "worst_task_error": error,
                                        "task_errors": [error] * 4,
                                        "task_counts": counts,
                                        "covered": False if interval else None,
                                        "interval_width": 0.01 if interval else None,
                                        "empty_tasks": 0,
                                    }
                                )
        return rows

    def test_negative_primary_and_all_scalar_recounts(self):
        cases = self.cases()
        plan = {
            "unit": "provider cluster",
            "providers": ["AlephAlpha", "ai21", "cohere"],
            "seed": 20261128,
            "resamples": 2000,
            "resampled_provider_indices": np.random.default_rng(20261128)
            .integers(0, 3, size=(2000, 3))
            .tolist(),
        }
        summary = {
            "primary": primary(cases, "stratified", plan),
            "comparisons": aggregate(cases),
        }
        self.assertFalse(summary["primary"]["advancement_target_met"])
        self.assertAlmostEqual(summary["primary"]["delta_mae"], 0.02)
        check(cases, summary, plan, "stratified")
        for mutation in ["mean", "interval", "target"]:
            altered = copy.deepcopy(summary)
            if mutation == "mean":
                altered["comparisons"][0]["mae"] += 0.01
            elif mutation == "interval":
                altered["primary"]["delta_mae_95pct_cluster_bootstrap"][0] -= 0.01
            else:
                altered["primary"]["advancement_target_met"] = True
            with self.subTest(mutation=mutation), self.assertRaises(AssertionError):
                check(cases, altered, plan, "stratified")

    def test_tied_rank_and_constant_rank_boundaries(self):
        self.assertAlmostEqual(correlation([1, 1, 2], [2, 2, 1]), -1)
        self.assertIsNone(correlation([1, 1, 1], [2, 3, 4]))

    def test_fixed_baseline_floor_and_numerical_target_boundaries(self):
        for baseline in [0, 1e-15, 0.999e-6]:
            assessment = assess_target(baseline, 0, 0)
            self.assertEqual(
                assessment["advancement_target_status"], "uninformative_baseline"
            )
            self.assertIsNone(assessment["relative_mae_reduction"])
            self.assertFalse(assessment["advancement_target_met"])
        self.assertTrue(assess_target(1e-6, 0.8e-6, 0)["advancement_target_met"])
        self.assertEqual(
            assess_target(0.1, 0.09, 0)["advancement_target_status"],
            "numerical_boundary",
        )
        self.assertEqual(
            assess_target(0.1, 0.0899999995, 0)["advancement_target_status"],
            "numerical_boundary",
        )
        self.assertTrue(
            assess_target(0.1, 0.089999998, 0.009999998)["advancement_target_met"]
        )
        self.assertEqual(
            assess_target(0.1, 0.08, 0.01)["advancement_target_status"],
            "numerical_boundary",
        )
        self.assertEqual(
            assess_target(0.1, 0.08, 0.010000002)["advancement_target_status"], "missed"
        )

    def test_bootstrap_contract_and_frozen_hash_reject_all_plan_changes(self):
        plan = {
            "unit": "provider cluster",
            "providers": ["AlephAlpha", "ai21", "cohere"],
            "seed": 20261128,
            "resamples": 2000,
            "resampled_provider_indices": np.random.default_rng(20261128)
            .integers(0, 3, size=(2000, 3))
            .tolist(),
        }
        check_bootstrap_plan(plan)
        for mutation in [
            "providers",
            "seed",
            "length",
            "shape",
            "range",
            "boolean",
            "draw",
            "field",
        ]:
            altered = copy.deepcopy(plan)
            if mutation == "providers":
                altered["providers"].reverse()
            elif mutation == "seed":
                altered["seed"] += 1
            elif mutation == "length":
                altered["resampled_provider_indices"].pop()
            elif mutation == "shape":
                altered["resampled_provider_indices"][0].pop()
            elif mutation == "range":
                altered["resampled_provider_indices"][0][0] = 3
            elif mutation == "boolean":
                altered["resampled_provider_indices"][0][0] = False
            elif mutation == "draw":
                altered["resampled_provider_indices"][0][0] = (
                    altered["resampled_provider_indices"][0][0] + 1
                ) % 3
            else:
                altered["unexpected"] = 1
            with self.subTest(mutation=mutation), self.assertRaises(AssertionError):
                check_bootstrap_plan(altered)
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bootstrap.json"
            original = json.dumps(plan).encode()
            path.write_bytes(original)
            expected = hashlib.sha256(original).hexdigest()
            bind_bootstrap_plan(path, expected)
            path.write_bytes(original + b" ")
            with self.assertRaises(AssertionError):
                bind_bootstrap_plan(path, expected)


if __name__ == "__main__":
    unittest.main()
