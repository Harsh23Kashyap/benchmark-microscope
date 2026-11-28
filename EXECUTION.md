# Execution and recovery record

The first held-out process stopped after 330 logged completed trajectories. The cause is unknown. At the next health check its original process and observer were absent, and there was no completed execution report. The exact incomplete stream and logs were preserved by hash; their case outcomes were not inspected or used to change the study.

A second, complete attempt copied the same 22 frozen files and bound calibration/development inputs into a separate output tree. It ran the unchanged frozen command from the beginning with the same environment, control, cohorts, seeds, policies and budgets. It did not append to or resume from the incomplete stream. The copied tree still used the existing committed development choice, `9a1c0f6ab16344d12c0a99a8f379d024ed4ae2b9`.

## Complete evidence identities

| Artifact | SHA-256 |
| --- | --- |
| Original scientific freeze | `924fe4a188645722f45d8d3a840e0df56ac78f3b141d593ecce1e6e22941ac4e` |
| Committed development choice | `8dfd885bb6d528764795c1a36f77ac6bccf91491bbd2c3bc4bef9878a6c80ab0` |
| Interrupted, incomplete held-out stream | `126863aead3229c32dc05097b21b6e0b482894cdb85ffb66068a371c26a44406` |
| Complete held-out stream | `7426c69f372f2c9f46dfc9d6748720c6748945b0761a2aa1e3cbddccabf08204` |
| Complete execution report | `0e9d32eceed0fa0ae8723141a45e3cc43f49bc8a5944b72444cd55a8445e8711` |
| Independent held-out validation | `e3fb180ab7ec02877294e50327dbecba5ffb8a40f4b8f887cd89ebb73d441ab1` |
| Final numeric summary | `ad787af91ce2d41dc00a09bc4b2ffb3e0401ada3a03ceca74dba63c8fae53adf` |
| Independent summary validation | `e3f07170206c95a2b3c3eeddcce8956940a16765ff0271fd6b1cf48adaf0cc5f` |

The incomplete stream contains 284,036 bytes. Its exact original file and a verified preservation copy remain private. The complete attempt contains 810 trajectories, 2,430 checkpoints and 83,430 query events. It records 8,314 unique native numerical inputs and 47,306 memoized native requests. Memoization preserves the counterfactual query budgets; it is not a measured deployment-speedup result.

The complete attempt recorded 577.7655 seconds on the shared Mac. The interrupted attempt's much longer partial runtime was recorded under different machine conditions. These observations support no selector runtime comparison or speedup claim.

## Validation setup and promotion

The first independent-validation invocation in the copied tree reached the development-choice binding after reconstructing all 810 trajectories, then found that the already-computed `dev-cases.json` input had not been copied. That setup-failure log was preserved. The exact existing development file was copied, SHA-256 `6f71521dbfa0b1044d2be05e04f12af57e4273cb2c910cc15ff2537db6a6e586`, and the unchanged validator was run to completion. There was no new calibration or study replay for this correction.

The completed independent check reproduced 100 uncached native numerical inputs with maximum difference zero, checked every held-out trajectory and checkpoint, and verified the frozen development decision. The separate scalar summary check passed every primary field, all 90 comparison rows, all 2,000 bootstrap draws and 270 rank-correlation recounts.

Only then were the complete outputs copied into the project's ordinary `results/` paths with exact hash checks. The original incomplete stream was moved to its preservation directory before the complete file occupied that path; it was not overwritten or discarded. The private promotion receipt maps every copied file to the complete attempt. No original frozen file changed.

The final primary status is `missed`. This recovery record describes execution provenance, not an additional statistical trial or a reason to discount the negative result.
