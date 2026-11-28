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

The [public repository](https://github.com/Harsh23Kashyap/benchmark-microscope) and [hosted application](https://harsh23kashyap.github.io/benchmark-microscope/) are live. The measured implementation is `c1686ddfa33c7bb6bcfa9fce7d5330872f4683e8`; [Actions run 46157577994](https://github.com/Harsh23Kashyap/benchmark-microscope/actions/runs/46157577994) passed its build and separate deployment. All 13 served runtime/error-page assets match the local build byte for byte, including HTML, application code/data, numeric summary, provenance, fonts/licences, icon and custom 404 page. The additional `.nojekyll` deployment marker is not served: its URL returns the custom 404 page. The original complete probe and this distinction are preserved privately.

The hosted native spot check changed Uniform random to the 26-question budget and observed the saved 59.5% estimate, 51.6% reference, 7.96 pp error and absent interval. This is a functioning hosted replay check, separate from the complete local control audit.

Official PageSpeed Insights ran on 28 November 2026 at 20:34:34 IST with Lighthouse 13.6.0. These are one-run laboratory measurements of the implementation above; CrUX field data were unavailable. The report's accessibility score does not replace the wider state audit or spoken screen-reader testing.

| Measurement | Mobile | Desktop |
| --- | ---: | ---: |
| Performance | 98 | 100 |
| Automated accessibility | 100 | 100 |
| Best practices | 100 | 100 |
| SEO | 100 | 100 |
| First contentful paint | 0.974 s | 0.298 s |
| Largest contentful paint | 0.974 s | 0.298 s |
| Total blocking time | 0 ms | 0 ms |
| Cumulative layout shift | 0 | 0.002 displayed |
| Speed Index | 3.922 s | 0.399 s |

The desktop calculator rounded layout shift to zero; the visible metric displayed 0.002, which is retained here. See the [official mobile report](https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-benchmark-microscope/d7s8b3ejju9s3wp2k1z1dn?form_factor=mobile) and [desktop report](https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-benchmark-microscope/d7s8b3ejju9s3wp2k1z1dn?form_factor=desktop). The deployed runtime remains the measured implementation. Subsequent documentation-only commits preserve these measured application bytes; final remote CI is tracked by their exact commit.

The privacy-reviewed publication scope contains the selected numeric bank, licensed HELM component, authored code, measured outputs, documentation, interface and font licences. Raw source clones, paper PDFs, private browser evidence and correspondence are excluded. This project sends no professor email.
