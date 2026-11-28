# Coverage improved task balance but missed the score-error target

The held-out primary result is negative. At 103 queries under four focused task mixtures, Coverage CAT increased provider-balanced aggregate score error by **0.4621 percentage points** relative to the development-selected Mixture-quota CAT control. The extension's lower mean worst-task error is a secondary trade-off, not a successful primary result.

## Prespecified comparison

The control was selected using four development model IDs before the nine held-out IDs were replayed. The comparison averages within each of the three provider clusters, then gives providers equal weight. It includes three fixed question orderings and four mixtures that give one task 70% weight and each other task 10%.

| Outcome | Mixture-quota CAT | Coverage CAT | Coverage minus control |
| --- | ---: | ---: | ---: |
| Mean absolute score error | 0.8133 pp | 1.2754 pp | +0.4621 pp |
| Mean worst-task error | 7.5456 pp | 5.6491 pp | −1.8965 pp |

The declared target required at least a 10% reduction in aggregate mean absolute error, with no more than a one-point increase in mean worst-task error. Coverage CAT instead had **56.8% higher aggregate error**. It passed the worst-task guardrail but failed the aggregate-error requirement. The target status is `missed`; no selector, floor, cohort or threshold was changed after this result.

The paired provider-cluster bootstrap interval for the aggregate-error difference is **+0.2810 to +0.7995 pp**. For the worst-task-error difference it is **−2.9631 to −0.7195 pp**. These are descriptive intervals from just three clusters, not strong population-level significance evidence or an interval over independent model versions.

Each provider had higher aggregate error under Coverage CAT:

| Provider cluster | Mixture-quota CAT error | Coverage CAT error |
| --- | ---: | ---: |
| Aleph Alpha | 0.6420 pp | 1.4415 pp |
| AI21 | 1.0615 pp | 1.3675 pp |
| Cohere | 0.7362 pp | 1.0173 pp |

## A useful secondary contrast: equal task priorities

The application opens with the equal-task mixture, which was specified before results. The following table uses an ordinary mean over the same nine held-out model IDs and three orderings at 103 queries; it is distinct from the focused, provider-balanced primary comparison above.

| Selector | Aggregate score error | Mean worst-task error | Approximate interval coverage |
| --- | ---: | ---: | ---: |
| Uniform random | 1.8835 pp | 7.3133 pp | Not supplied |
| Balanced random | 1.9240 pp | 7.3255 pp | Not supplied |
| Pooled CAT | 2.0767 pp | 9.5966 pp | 66.7% |
| Balanced task CAT | 2.1665 pp | 6.8209 pp | 51.9% |
| Mixture-quota CAT | 2.1665 pp | 6.8209 pp | 51.9% |
| Coverage CAT | 1.2968 pp | 4.4551 pp | 63.0% |

Coverage CAT performs better on this equal-weight diagnostic, while losing the focused-mixture primary comparison. That contrast motivates the application: inspect the task priorities and question allocation rather than treating one score as universal evidence for a selector. The coverage floor is a plausible contributor to the focused-mixture trade-off, but this experiment does not separately identify its causal contribution from the allocation heuristic.

All 90 method/mixture/budget comparison rows remain in `results/summary.json`. The website shows the complete choices and tables, including controls that outperform the extension.

## Data and implementation

The official safe-format source contains 5,689,576 long-format rows. This study selects 256 complete-case questions, 64 in each of BoolQ, IMDB, TruthfulQA and Wikifact, and 30 historical model IDs. The complete-case IMDB pool has only 73 items. The result is about this selected shared bank, not the complete benchmarks or current versions of the named models.

Seventeen calibration model columns fit one pooled and four task-specific regularized Rasch parameter banks. Four development IDs select the control; nine held-out IDs supply the final replay. Held-out responses are queried only by the frozen selector trajectory and used as the complete-bank evaluation reference after the run. There is no new-item generalization test.

Six selectors share the same saved responses and, for adaptive arms, the same unchanged native float32 HELM numerical ability estimator. A task-weighted score has either equal task weights or one 70%-weight task. Task exhaustion remains part of the policy: a 64-item task cannot supply all 72.1 queries implied by a naive 70% share of a 103-query budget.

Coverage CAT reserves a floor for every task and allocates remaining questions with a conditional variance-reduction heuristic. Mixture-quota CAT is a stronger, target-aware comparison than pooled CAT. Both balanced-task and mixture-quota controls remain available even though they coincide under equal task weights.

## Numerical limits

The unchanged native helper can return saturated values on an all-correct or all-incorrect prefix. Those numerical outputs are not finite unregularized maximum-likelihood optima. On mixed prefixes, the implementation can stop with a nonzero gradient. These are retained diagnostics, not reasons to remove runs or adjust the native estimator.

The held-out checker reports 53,610 conceptual mixed-prefix events, of which 37,494 have mean-gradient magnitude above `1e-4`; the maximum is 0.0010473762. There are 2,010 all-same-prefix events. These counts include repeated and memoized counterfactual events and must not be called independent optimizer failures. All 100 fixed uncached numerical reproductions agree with the stored native values to the declared tolerance, with observed maximum difference zero.

The approximate intervals condition on calibrated item parameters and queried-prefix information. They omit calibration uncertainty and are not a 95% guarantee. Their measured equal-mixture coverage, shown above, is far below 95%; the application labels them approximate and exposes their empirical coverage.

## Independent checks

- All 810 held-out trajectories, 2,430 checkpoints and 83,430 query events were reconstructed from the selected source bank and frozen schedules.
- Exact cohort, policy order, per-task counts, query uniqueness, response values, fallback rules, imputation and interval arithmetic passed.
- The five calibration banks independently passed the frozen objective/projected-gradient checks using only the 17 calibration columns.
- One hundred uncached native numerical inputs reproduced with maximum difference zero.
- The scalar summary checker recounted the primary outcome, all 90 comparison rows, all 2,000 saved bootstrap draws and 270 rank correlations.

Validation reports are in `results/test-validation.json` and `results/summary-validation.json`. The original 22 scientific file hashes remain unchanged. The interruption and recovery are documented in [EXECUTION.md](EXECUTION.md); the incomplete attempt was not analyzed as a primary result.

## What the application adds

The application exposes actual saved question sequences, per-task correctness marks, estimated versus reference scores, approximate intervals and complete control comparisons. Changing task priority or budget chooses a checked run rather than inventing a live estimate. The finite sampling replay explains the saved sequence; the displayed score remains the saved terminal estimate throughout the animation.

An evaluation engineer can use this prototype to inspect which tasks a small test covered and how much its estimate missed the selected-bank reference. Better human decisions, reduced review time, new-model performance, API savings and production latency have not been measured. A broader bank, unequal question costs and a new-item holdout are future work.
