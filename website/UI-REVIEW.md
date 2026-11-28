# UI review

Audited 28 November 2026 against [UI-SPEC.md](UI-SPEC.md), the current UI skill, standalone Unslop, Clean Slop, Humanizer and the selected `npx --yes ui-skills@0.2.4` accessibility/motion guides. Native Chrome screenshots and actual-data controls were inspected. A separate native fixed-width iframe supplied 390, 768 and 1,440 px geometry and the whole-document accessibility reports. Screenshots and raw reports remain private under the ignored QA directory.

## Six pillars

| Pillar | Score | Finding |
| --- | ---: | --- |
| Copywriting | 3/4 | The negative primary result precedes the workbench; controls name actual methods and budgets. Technical CAT terminology still asks readers to open the short method explanation. |
| Visuals | 4/4 | Allocation columns, the real question field and an estimate/reference ruler express the measurement task. They use actual records and form one coherent instrument rather than stock decoration. |
| Color | 3/4 | Rust is reserved for the main action and extension; four subdued task hues are confined to the allocation figure. Main light/dark scans pass, while several utility contrast checks remain incomplete. |
| Typography | 3/4 | Karla carries prose and controls; Azeret Mono distinguishes measurements. Long technical headings wrap at large text sizes, so dense SVG marks simplify while HTML counts remain readable. |
| Spacing | 3/4 | The work surface uses a consistent four-pixel rhythm and aligns the reference notches. The shared formatting utility is denser than the research interface and requires internal scrolling at large text sizes. |
| Experience design | 3/4 | Native controls, recovery, finite replay and exact large-text widths were checked. Spoken screen-reader, physical-device and OS-motion behavior remain outside the completed audit. |

Overall: **19/24**. This is a craft assessment of the observed interface, not an accessibility or usability certification.

## Repairs completed during review

1. **Definition semantics and names.** In `template.html`, `build.py` and `app.js`, explanatory captions now sit inside valid `dd` elements. The measurement panel has a group role for its accessible label. Fresh whole-document scans have no violations.
2. **Large-text layout.** In `style.css`, methods-grid children allow shrinking and long-word wrapping; the phone column uses `minmax(0, 1fr)`. The earlier 426 px overflow is repaired: both light and dark 390 px / 250% expanded states have a 390 px document width.
3. **Formatting utility contrast.** Native selects now have explicit dark text on a white background across themes. The two measured contrast failures disappeared in the fresh visible-edit scan. Remaining incomplete utility checks are disclosed in [QUALITY.md](../QUALITY.md).

The native control pass also found a rounding ambiguity: a displayed one-decimal interval boundary could look equal to the reference while the exact coverage flag was false. Both static and dynamic measurement copy now explain that boundary rounding when it occurs. No measured value or coverage predicate changed.

## Design and writing checks

The opening is asymmetric, with one data-driven figure and two explicit actions. The application exposes real saved-run controls; it contains no invented benchmark improvement, generated testimonials, contact badges, stock scene or copied paper figure. The primary failure and the approximate interval limits stay visible beside the relevant measurements. Detailed source and method prose is available on demand.

The inspected screens have no hue gradients, glows, decorative loops, emoji labels, repeated metric-card grid or generic marketing promise. The muted surface and rust accent belong to the measurement-instrument direction; monospaced readouts and reference brackets supply its identity. The four task colors identify actual categories, not arbitrary bar decoration. The page visibly credits Codex assistance.

Motion replays the saved queried sequence and stops. Pause and Resume were exercised natively, with a clear terminal-score explanation. The code cancels timers on control changes, visibility loss and offscreen movement. Reduced-motion branches exist in CSS and JavaScript; an OS-level reduced-motion check has not been performed. Semantic text/theme colors change immediately to avoid low-contrast transition frames.

Clean Slop and Humanizer review removed filler and tightened the published copy while preserving numerical limits, negative findings and source credit. Code uses ordinary formatting and meaningful names. No irregular spacing or concealment of AI assistance was added.

## Remaining refinements and limits

- Verify the unresolved utility contrast nodes with a spoken screen-reader and additional native focus checks. Automated zero-violation reports do not establish spoken behavior.
- The actual hosted payload measured 98 mobile and 100 desktop performance in the dated official report. No additional loading strategy is justified by file size alone; repeat the measurement if runtime behavior changes.
- Keep new studies out of this explorer until they have independently checked outputs. The current application demonstrates saved-budget inspection and task-priority changes; human review-time benefits have not been measured.

Files audited: `template.html`, `style.css`, `app.js`, `build.py`, `editor.html`, `copy.json`, `UI-SPEC.md`, asset records, actual built HTML/data and the research findings. Final deployment/performance evidence is recorded separately in [QUALITY.md](../QUALITY.md).

Standalone Unslop credit: Damir Sokolovsky (@heydamir), [original source](https://github.com/heydamir/unslop), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), pinned revision `620163eedb3529d9cd23a3994ed8d287d06f760d`. No skill source or private voice profile is redistributed.
