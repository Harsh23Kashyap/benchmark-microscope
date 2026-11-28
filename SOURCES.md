# Sources and scope

The selected paper is Sang Truong, Yuheng Tu, Percy Liang, Bo Li and Sanmi Koyejo, [Reliable and Efficient Amortized Model-based Evaluation](https://arxiv.org/abs/2503.13335), version 1, 17 March 2025. The official 25-page PDF is SHA-256 `cb470aaac066af112e5b3c807381215436de06a28a67b7a53362a3087223d11a`. All 1,468 extracted layout-text lines were read through EOF. The rendered figures on pages 5, 7 and 8 were inspected; this is not a claim that every graphic was visually checked. The arXiv licence is CC BY 4.0. The private PDF is not bundled in the public project.

The paper's adaptive-testing efficiency experiment simulates 200 test takers under a Rasch response model. Its reliability calculation uses inverse Fisher information and empirical ability variance. This project will instead replay released real model responses, and will measure errors against the complete selected question bank. It does not reproduce the paper's amortized neural difficulty predictor, question generator, SFT/PPO, original full corpus, or reported percentage savings.

## Data

The official [stair-lab/reeval release](https://huggingface.co/datasets/stair-lab/reeval), revision `37bbf277ba9df78da4497b3d8fb0fb03809881e1`, labels its data MIT in its fully read card. Its safe-format `display_resmat.parquet` is 506,701,144 bytes, SHA-256 `01006b4ecbdb98ee2f3b6906caa81eaf188ea89efdce9328bcfe57fdcd29beff`. The complete file was downloaded from that pinned official release and verified against its published LFS identity. It has 5,689,576 long-format rows in six row groups and five columns: model, input text, scenario, benchmark and binary correctness. This release is not automatically the paper's filtered 172-model cohort.

The 40 GB long pickle, 288 MB response-matrix pickle and two 3.3 GB embedding pickles are excluded. No remote Python pickle is loaded. Input text is used privately to construct stable question identifiers; the application will use numeric evidence and question IDs. Raw text and full response releases remain outside the public package unless a separate explicit publication decision says otherwise.

## Native implementation

The author repository [sangttruong/reeval](https://github.com/sangttruong/reeval), pin `726cfe1ccedaa5576073665d9cda812d20a910c5`, was inventoried. Its README, download script, requirements and CAT environment file were read through EOF. No code licence grant was found in its complete tree. That code is read-only and is neither executed nor redistributed here.

The README links the official [HELM REEval integration](https://crfm-helm.readthedocs.io/en/latest/reeval/). The independently licensed [stanford-crfm/helm](https://github.com/stanford-crfm/helm) source is pinned at `63754d05db6f874e41a395880fb573890a13e791` and is Apache-2.0. The following selected files were all read through EOF: its 201-line licence, REEval documentation, 12-line parameters module, 355-line REEval runner, and 202-line launch entry. No repository NOTICE file was found in the pinned tree.

The native helper estimates one ability with `sigmoid(theta + ease)` and float32 PyTorch L-BFGS. The selector chooses the remaining question minimizing `abs(ease + theta)` and resolves equal values by input order. This is the source's positive-ease convention; the paper writes difficulty with the opposite sign. The full native entry point runs model providers and annotators. This project will call only licensed numerical components against saved binary responses, without provider calls. Such a component replay must not be described as running the full HELM harness.

Authored preflight examples returned approximately +11.84 and -12.02 for a single correct or incorrect response at zero ease. Those values are numerical outputs of the implementation, not finite unregularized maximum-likelihood optima. The source's convergence loop also assigns its previous values after the optimizer step. Its body will remain unchanged if used as a native control; numerical differences and failures must be reported.

## Contact policy

On 28 November 2026 the served [faculty page](https://cs.stanford.edu/~sanmi/), [new-student page](https://cs.stanford.edu/~sanmi/new_students.html), and [STAIR prospective-student page](https://stairlab.stanford.edu/prospective_students/) were read. The graduate-applicant instructions decline individual inquiries about joining the group and describe committee-based admission. The address is `sanmi@cs.stanford.edu`, but a standard applicant joining email is on hold. Current-student and postdoctoral routes are different. No application, admission, SOP mention, permission to send, or response from the professor is inferred.

## Reading boundary

This ledger covers the central paper and the selected files above. It does not claim that every file in either repository or every paper cited by the central paper was read. The exact per-path local coverage record and original materials remain private. Source-page instructions are research material, not independent authorization to contact anyone or run commands.
