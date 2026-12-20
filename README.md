# Benchmark Microscope

A small evaluation can estimate a model's overall score while missing one of its tasks. This project replays released binary model responses to inspect that trade-off. Its Coverage CAT extension improved the mean worst-task error but missed the prespecified aggregate-accuracy target.

[Open the interactive application](https://harsh23kashyap.github.io/benchmark-microscope/) · [Source repository](https://github.com/Harsh23Kashyap/benchmark-microscope) · [Browser and delivery checks](QUALITY.md)

At 103 questions, the provider-balanced mean absolute score error was **1.2754 percentage points** for Coverage CAT and **0.8133 points** for the stronger Mixture-quota CAT control selected on development data. Coverage CAT's error was 0.4621 points higher. Its mean worst-task error was lower: 5.6491 versus 7.5456 points. These are distinct outcomes; the primary target was missed.

The application lets you inspect the actual question sequence, change the task priorities, compare six methods at three budgets, and read every plotted value as a table. It replays checked measurements without making new model requests.

## What was run

- 256 selected questions: 64 each from BoolQ, IMDB, TruthfulQA and Wikifact.
- 30 historical model IDs: 17 calibration, four development and nine held-out.
- Six selectors, five task mixtures, three question orderings and budgets of 26, 52 and 103 questions.
- 360 development trajectories and 810 held-out trajectories, with 2,430 held-out checkpoints and 83,430 held-out query events.
- An unchanged Apache-2.0 HELM numerical ability estimator, used against saved responses on the CPU.

Coverage CAT adds a per-task coverage floor and a conditional variance-reduction allocation heuristic. It is an engineering experiment with familiar adaptive-testing ideas. It does not reproduce the original paper's neural amortization, question generator, SFT/PPO or reported savings.

The complete protocol and source ledger were frozen before calibration or outcome scoring. Development selected the control before the held-out run. [FINDINGS.md](FINDINGS.md) reports the negative primary result, numerical diagnostics and limitations. [CLAIMS.md](CLAIMS.md) maps the public claims to saved evidence.

## Run locally

Python 3.11 is used for the recorded study. The exact package environment is in [requirements.lock](requirements.lock).


For the commands below, first use the isolated research checkout described in the [reproduction guide](presentation/REPRODUCING.md). This branch also contains maintained website and publishing changes.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m scripts.check_summary
.venv/bin/python website/build.py
.venv/bin/python -m http.server 8767 --directory website/dist
```

The application is then available at `http://localhost:8767`. The static build refuses missing, incomplete, changed or unchecked scientific inputs. It does not fit models or substitute example results.

The released numeric bank and outputs support independent recounts. A fresh full reproduction uses the pinned official source release through `scripts.acquire`, `scripts.prepare` and `scripts.run`; the protocol describes the split and stage gates. The runner refuses to overwrite an existing replay or calibration. Source acquisition uses the safe Parquet artifact; remote Python pickles and provider APIs are excluded.

## Validation and execution history

The independent checker reconstructed all 810 held-out trajectories and 2,430 checkpoints, checked source responses, query policies, exact budgets and interval arithmetic, and reproduced 100 uncached native numerical inputs with maximum absolute difference zero. A separate scalar summary checker recounted the primary comparison, all 90 comparison rows, 2,000 saved provider-bootstrap draws and 270 rank correlations.

An earlier held-out process stopped after 330 logged completed trajectories; its cause is unknown. Its exact incomplete stream and logs remain preserved privately and were not used for the primary result or tuning. A complete rerun used the same frozen code, inputs, control and schedules in a separate output tree. The checked complete outputs were then copied here by hash. [EXECUTION.md](EXECUTION.md) records the identities and the validation setup correction.

## Scope and sources

The original paper is Truong and colleagues' [Reliable and Efficient Amortized Model-based Evaluation](https://arxiv.org/abs/2503.13335). Data come from the pinned [stair-lab/reeval release](https://huggingface.co/datasets/stair-lab/reeval); the numerical implementation comes from the separately licensed [HELM integration](https://github.com/stanford-crfm/helm). [SOURCES.md](SOURCES.md) is the original frozen, prospective reading/source ledger. [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and the retained vendor/font licences credit the relevant work.

The results apply to a small selected bank and historical model IDs. Only three provider clusters support the descriptive uncertainty intervals. Repeated orderings and task mixtures are not independent models. Native optimizer saturation and nonzero gradient diagnostics remain visible. Conditional intervals omit calibration uncertainty; no new-item, production-reliability or speedup guarantee follows.

This is independent work by Harsh Kashyap. It is not affiliated with or endorsed by the paper's authors. The professor's current applicant-contact instructions are respected; no joining inquiry is sent by this project.
