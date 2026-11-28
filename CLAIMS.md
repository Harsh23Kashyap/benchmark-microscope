# Claims and evidence

| Claim | Evidence | Boundary |
| --- | --- | --- |
| The primary target was missed | `results/summary.json`, `results/summary-validation.json` | The aggregate-error requirement failed despite lower worst-task error. |
| Coverage CAT had 1.2754 pp aggregate error versus 0.8133 pp for the locked control | Primary section of `results/summary.json` | 103 queries, four focused mixtures, equal provider weights. |
| Mean worst-task error fell from 7.5456 to 5.6491 pp | Same primary section | A secondary trade-off; does not make the composite target positive. |
| The equal-task diagnostic differs from the focused primary result | All six uniform-mixture, 103-budget rows in `results/summary.json` | Ordinary model mean; do not conflate its aggregation with the primary result. |
| The control was chosen before the held-out run | `results/control-choice.json`; commit `9a1c0f6ab16344d12c0a99a8f379d024ed4ae2b9` | Uses four development IDs only. |
| The complete held-out run contains 810 trajectories and 2,430 checkpoints | `results/test-runs.jsonl.gz`, `results/test-execution.json`, `results/test-validation.json` | Fixed selected bank and historical model IDs. |
| Native numerical replay was independently checked | 100 uncached reproductions in `results/test-validation.json` | Maximum observed difference zero; this does not establish a theoretical optimum. |
| All 90 comparison rows and 2,000 bootstrap draws were independently recounted | `results/summary-validation.json` | Only three provider clusters; uncertainty is descriptive. |
| The site displays actual saved results | `website/build.py`; generated `provenance.json` | The builder verifies complete evidence and input hashes; no fabricated fallback dataset. |
| The extension is a coverage-aware allocation experiment | `PROTOCOL.md`, `src/microscope.py`, `FINDINGS.md` | Familiar allocation ideas; no new general adaptive-testing algorithm claim. |
| This is a bounded study related to the selected paper | `SOURCES.md` | It does not reproduce neural amortization, SFT/PPO, question generation or published savings. |
| The original attempt was interrupted and preserved | `EXECUTION.md`; private exact-byte recovery receipts | The incomplete stream was not used for the primary result or tuning. |
| The application is an inspection prototype | Actual saved sequence and comparison views | No measured human-usability, speedup, reliability or production-safety benefit. |
| Applicant contact instructions are respected | Frozen contact-policy section of `SOURCES.md` | No application/SOP claim or joining inquiry is inferred or sent. |
