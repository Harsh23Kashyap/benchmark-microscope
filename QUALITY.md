# Validation and delivery record

Recorded 28 November 2026. Scientific results, interface checks, deployment and performance measurements are separate evidence states.

## Research and local build

The 22 original scientific inputs remain unchanged. The complete held-out attempt has 810 trajectories, 2,430 checkpoints and 83,430 query events. Independent reconstruction, 100 uncached native numerical checks and the scalar summary recount passed. The primary target was missed; see [FINDINGS.md](FINDINGS.md). The interrupted attempt and validation setup correction remain documented in [EXECUTION.md](EXECUTION.md).

The 15 authored tests passed locally. Ruff passed for the scientific code and website builder. The static builder independently recounts the summary and verifies the frozen inputs, complete raw-run hashes, calibration and exact saved-run coverage. It generated 2,430 application cases and 810 trajectories from the actual checked results. The uncompressed application JSON is 1,986,999 bytes. No browser interaction makes a model request.

## Native browser checks

Native Google Chrome Guest checks exercised all six method radios, five task priorities, three budgets, three saved orderings, nine model choices and all provider filters. Empty search recovered to nine models and returned focus to search. Replay paused at 2 of 103 marks, resumed and completed; the displayed estimate remained the saved terminal estimate. A rounded interval boundary that appeared equal to the reference now explains that the coverage decision uses full precision.

A separate native browser checked the actual built application inside a same-origin fixed-width iframe. The frame's client width, inner width, application document width, body font size, text scale and current state were recorded with each whole-document axe scan. The audit scanned the complete application document without exclusions; the private outer harness is not part of the product. The iframe approach avoids an unreliable browser viewport override. It is responsive browser evidence, not a physical-device test.

| Actual application state | Inner width / document width | Body text | Axe violations | Passed rules | Remaining incomplete checks |
| --- | --- | --- | ---: | ---: | --- |
| Desktop, light, default | 1,440 / 1,440 px | 18 px | 0 | 46 | 0 |
| Tablet, dark, default | 768 / 768 px | 18 px | 0 | 46 | Contrast, 1 node |
| Phone, light, all six details expanded | 390 / 390 px | 45 px, 250% | 0 | 53 | 0 |
| Phone, dark, all six details expanded | 390 / 390 px | 45 px, 250% | 0 | 53 | 0 |
| Phone, dark, visible edit controls | 390 / 390 px | 45 px, 250% | 0 | 45 | Contrast, 8 nodes |
| Phone, dark, source dialog | 390 / 390 px | 45 px, 250% | 0 | 20 | Contrast, 1 node |

The source and formatting utility is included in the tested document. Initial failures are preserved privately: invalid definition-list children, an unsupported label on a generic element, a methods-column overflow at 250%, and two low-contrast native selects. The code repairs moved captions inside their definitions, supplied a group role, constrained the methods grid and gave formatting selects explicit foreground/background colors. Fresh scans after those changes produced the table above. An earlier 200% phone scan had a 390 px document width but preceded those repairs; the final 250% scans are the stronger completed check.

Incomplete checks are not passes. The tablet text-size label contains an SVG; the source gutter overlaps another element; edit controls include very short glyphs and overlapping backgrounds that axe could not resolve. Known CSS text/background pairs were calculated separately: light body 13.22:1, light secondary 6.14:1, light muted on paper 5.76:1, primary action 7.10:1, dark body 13.03:1, dark secondary 8.71:1, dark muted on paper 6.89:1, dark primary action 8.98:1, formatting select 16.40:1. Those calculations do not erase the unresolved rendered checks.

Spoken screen-reader output, physical phones, OS-level reduced-motion settings, print output and clipboard behavior have not been tested. Accessibility-tree inspection and automated checks do not certify full WCAG compliance. Source Download exports an HTML snapshot; its separately loaded application data is not a fully offline bundle.

## Delivery and performance

The delivery workflow is prepared for Ubuntu 24.04 and Python 3.11.14, with reviewed action revisions pinned by SHA. It runs tests, lint, the independent scalar recount and the hash-bound build before a separate Pages deployment job.

Public repository creation, successful remote CI, hosted artifact hash checks and official mobile/desktop PageSpeed Insights measurements are pending at this record's initial commit. Their actual results will be added after deployment. No local or hypothetical performance score is presented as a hosted measurement.

The privacy-reviewed publication scope contains the selected numeric bank, licensed HELM component, authored code, measured outputs, documentation, interface and font licences. Raw source clones, paper PDFs, private browser evidence and correspondence are excluded. This project sends no professor email.
