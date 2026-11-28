import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
import torch

from src.microscope import (
    NativeMemo,
    calibrate,
    choose_task,
    estimate,
    native_estimator,
    replay,
)
from scripts.check_results import (
    calibration_check,
    check_control_choice,
    check_signatures,
    check_trajectory,
    selected_control,
)
from scripts import run

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "vendor/helm/reeval_runner.py"


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)
        cls.tasks = np.repeat(np.arange(4), 64)
        cls.ids = np.array([f"authored-{i}" for i in range(256)])
        cls.y = np.array([i % 2 for i in range(256)])
        cls.bank = {
            "answers": cls.y[:, None],
            "tasks": cls.tasks,
            "item_ids": cls.ids,
            "models": np.array(["authored/example"]),
            "splits": np.array(["test"]),
        }
        cls.fitted = {"pooled": np.zeros(256), "task": np.zeros(256)}

    def row(self, method="task-cat", focus=0):
        weights = [0.7 if i == focus else 0.1 for i in range(4)]
        value = replay(
            self.y,
            self.tasks,
            self.ids,
            np.zeros(256),
            method,
            20261128,
            [26, 52, 103],
            np.array(weights),
            lambda *args: 0.0,
        )
        value.update(
            {
                "model": "authored/example",
                "split": "test",
                "seed": 20261128,
                "method": method,
                "mixture": f"focus-{focus}",
                "weights": weights,
                "reference_tasks": [0.5] * 4,
            }
        )
        return value

    def test_native_sign_and_exact_input_memoization(self):
        native = native_estimator(NATIVE)
        self.assertAlmostEqual(
            native(None, 0.0, [0.0, 1.0], [-1.0, -1.0]), 1.0, places=3
        )
        memo = NativeMemo(NATIVE)
        first = memo(None, 0.0, [0.0, 1.0], [0.0, 0.0])
        self.assertEqual(first, memo(None, 0.0, [0.0, 1.0], [0.0, 0.0]))
        self.assertEqual((memo.calls, memo.hits), (1, 1))

    def test_independent_calibration_failure_blocks_both_stages_before_any_query(self):
        for split in ["dev", "test"]:
            with (
                patch("scripts.run.verify_freeze"),
                patch(
                    "scripts.run.validate_current_calibration",
                    side_effect=AssertionError("authored KKT failure"),
                ),
                patch("scripts.run.replay") as scoring,
                patch("scripts.run.NativeMemo") as native,
            ):
                with self.subTest(split=split), self.assertRaises(AssertionError):
                    run.evaluate(split)
                scoring.assert_not_called()
                native.assert_not_called()

    def test_symmetric_calibration_has_zero_ease(self):
        ease, info = calibrate(np.array([[0, 1], [1, 0]]))
        np.testing.assert_allclose(ease, 0, atol=1e-12)
        self.assertTrue(info["success"])

    def test_imputation_uses_known_response_and_only_unasked_predictions(self):
        y = np.ones(256)
        points, gradients, information = estimate(
            y, self.tasks, [0], np.zeros(256), np.zeros(4)
        )
        self.assertEqual(points.tolist(), [32.5 / 64, 0.5, 0.5, 0.5])
        self.assertEqual(gradients[0], 63 * 0.25 / 64)
        self.assertEqual(information.tolist(), [0.25, 0, 0, 0])
        points, gradients, _ = estimate(
            y, self.tasks, list(range(64)), np.zeros(256), np.zeros(4)
        )
        self.assertEqual((points[0], gradients[0]), (1, 0))

    def test_focused_mixture_exhaustion_and_all_checkpoint_quotas(self):
        for method in ["coverage-cat", "weighted-cat"]:
            for focus in range(4):
                row = self.row(method, focus)
                check_trajectory(row, self.bank, self.fitted, {})
                self.assertEqual(len({event["item"] for event in row["events"]}), 103)
                if method == "coverage-cat":
                    for cp in row["checkpoints"]:
                        counts = np.bincount(self.tasks[cp["asked"]], minlength=4)
                        self.assertGreaterEqual(
                            int(counts.min()), int(np.ceil(cp["budget"] * 0.1))
                        )
                else:
                    counts = np.bincount(
                        self.tasks[row["checkpoints"][-1]["asked"]], minlength=4
                    )
                    self.assertEqual(int(counts[focus]), 64)

    def test_infeasible_quota_rejects_and_exhausted_task_is_ineligible(self):
        with self.assertRaises(ValueError):
            choose_task(
                np.array([], dtype=int), np.array([1, 1, 1, 1]), [1, 1, 1, 1], 3
            )
        self.assertEqual(
            choose_task(
                np.array([], dtype=int), np.zeros(4), [float("-inf"), 1, 2, 3], 10
            ),
            3,
        )

    def test_empty_random_task_uses_flagged_half_fallback(self):
        all_in_first_task = np.r_[np.arange(64), np.arange(64, 256)]
        with patch("src.microscope.order_for", return_value=all_in_first_task):
            value = replay(
                self.y,
                self.tasks,
                self.ids,
                np.zeros(256),
                "random",
                1,
                [26, 52, 103],
                np.full(4, 0.25),
                lambda *args: 0,
            )
        self.assertEqual(value["checkpoints"][0]["task_estimates"][1:], [None] * 3)

    def test_independent_checker_rejects_corrupted_replay_fields(self):
        row = self.row()
        check_trajectory(row, self.bank, self.fitted, {})
        for change in ["label", "item", "ability", "interval", "missing_event"]:
            altered = copy.deepcopy(row)
            if change == "label":
                altered["events"][0]["response"] ^= 1
            elif change == "item":
                altered["events"][0]["item"] = (altered["events"][0]["item"] + 1) % 256
            elif change == "ability":
                altered["events"][0]["abilities_after"][0] = 0.1
            elif change == "interval":
                altered["checkpoints"][0]["interval"][0] += 0.01
            else:
                altered["events"].pop()
            with self.subTest(change=change), self.assertRaises(AssertionError):
                check_trajectory(altered, self.bank, self.fitted, {})

    def test_exact_signatures_reject_missing_extra_and_reordered_runs(self):
        expected = [("a", 1), ("b", 2)]
        check_signatures(expected, expected)
        for observed in [expected[:-1], expected + expected[:1], expected[::-1]]:
            with self.assertRaises(AssertionError):
                check_signatures(observed, expected)

    def test_control_choice_is_provider_balanced_and_corruption_rejected(self):
        cases = []
        for method in [
            "random",
            "stratified",
            "pooled-cat",
            "task-cat",
            "weighted-cat",
        ]:
            for provider, n in [("meta", 3), ("anthropic", 1)]:
                error = (
                    (0 if provider == "meta" else 0.5)
                    if method == "random"
                    else 0.15
                    if method == "stratified"
                    else 0.3
                )
                for _ in range(n):
                    cases.append(
                        {
                            "method": method,
                            "provider": provider,
                            "budget": 103,
                            "mixture": "focus-0",
                            "absolute_error": error,
                            "worst_task_error": error,
                        }
                    )
        selected, summary = selected_control(cases)
        self.assertEqual(selected, "stratified")
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / "results").mkdir()
            for name in ["dev-runs.jsonl.gz", "calibration.npz"]:
                (folder / "results" / name).write_bytes(b"authored")
            sha = hashlib.sha256(b"authored").hexdigest()
            choice = {
                "selected": selected,
                "development": summary,
                "held_out_outcomes_opened": False,
                "dev_file_sha256": sha,
                "calibration_sha256": sha,
            }
            with patch("scripts.check_results.ROOT", folder):
                check_control_choice(cases, choice)
                choice["selected"] = "random"
                with self.assertRaises(AssertionError):
                    check_control_choice(cases, choice)

    def test_calibration_checker_uses_only_train_and_rejects_sign_or_label_change(self):
        tasks = self.tasks
        y = np.fromfunction(lambda i, j: (i + j) % 2, (256, 30), dtype=int).astype(
            np.uint8
        )
        bank = {
            "answers": y,
            "tasks": tasks,
            "models": np.array([f"authored/{i}" for i in range(30)]),
            "splits": np.array(["train"] * 17 + ["dev"] * 4 + ["test"] * 9),
        }
        pooled, global_info = calibrate(y[:, :17])
        task_ease, info = np.zeros(256), []
        for task in range(4):
            task_ease[tasks == task], d = calibrate(y[tasks == task, :17])
            info.append(d)
        fitted = {"pooled": pooled, "task": task_ease}
        diagnostic = {
            "calibration_models": bank["models"][:17].tolist(),
            "test_or_dev_columns_used": False,
            "pooled": global_info,
            "tasks": info,
        }
        calibration_check(bank, fitted, diagnostic)
        y[:, 17:] ^= 1
        calibration_check(bank, fitted, diagnostic)
        y[0, 0] ^= 1
        with self.assertRaises(AssertionError):
            calibration_check(bank, fitted, diagnostic)


if __name__ == "__main__":
    unittest.main()
