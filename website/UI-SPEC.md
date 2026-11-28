# Benchmark Microscope design contract

The user authorized an expressive, distinct research application with real evidence, concise explanations, finite animation, accessible controls and full browser QA. Routine design decisions are assumed under that authorization.

## Direction

- Product: inspect what a smaller set of real model responses misses when evaluation priorities change.
- Character: precise, tactile, curious.
- World: the ruled tray and measurement scale of a laboratory instrument.
- Moments: the real selected-question field, then a budget/error plot with the extension and strongest control in focus.
- Signature: a fine reference notch beside every estimated measurement, distinguishing estimate from complete-bank reference.

Use plain HTML/CSS/JavaScript and authored inline SVG. No frontend framework, chart dependency, generated photograph or decorative scene is needed. The data and controls form the product view. The shared source/edit toolbar remains outside `main#ui-content`; all style extraction targets the owned `#ui-page-styles` only.

## Layout and type

The opening is asymmetric: concise text beside a generous four-task sampling instrument. The application follows as a full-width work surface, with model search/provider choices, method buttons, task-mixture tabs and three measured budget stops. The main question matrix and estimate/reference display lead; comparative charts and expandable methods follow. Avoid repeated metric cards, badges, large empty bands and paper-like paragraphs above the tool.

Self-host OFL-licensed Azeret Mono for display/figures and Karla for body/interface. Headline56px at desktop,36px at phone, weight500, line-height1.15; section32/28px, weight500; body18px, line-height1.6; controls16px/600; captions14px/400. Every text size responds to `--font-scale`. SVG text must not become tiny through viewBox shrinking; put chart legends/axis labels in HTML where practical. At200%, simplify dense figures and retain captions, count tables and source evidence.

Use spacing4,8,12,16,24,32,48,64px. Hairline borders and focus rings are explicit exceptions. Desktop maximum1280px with32px side space; phone20px; no document overflow. Controls at least44px high, with visible labels and an outline independent of color. Surfaces use4/12px corner hierarchy; controls8px; no pill-shaped page shell.

## Color

The neutral ramp is warm limestone: background`#f4f1e8`, surface`#fbf9f2`, secondary`#e9e5db`, ink`#29262b`, secondary text`#5e585c`, muted text`#68615f`, control border`#827970`. Reserve rust`#8f3b27` for the primary action, selected policy and extension curve, with warm-white on-accent text. Focus uses`#275f7c`. The selected-question field may distinguish four real task series in subdued blue, rust, olive and plum, with labels and shapes so hue is supplementary. No hue gradients, glass, glows, animated decorative backgrounds or tiny uppercase tracked labels.

Dark mode uses neutral charcoal`#242226`, surface`#2e2b2f`, text`#eee9df`, secondary`#c8bfb8`, borders`#9d938d`, and warm pale-orange accent`#ebbc70` with dark text. Theme/foreground colors switch immediately; do not animate low-contrast intermediate semantic colors.

## Interaction and motion

Model search has a visible empty state and Reset search action that clears the term and returns focus. Provider filters and all six methods use native buttons/radios with pressed/checked state. Mixture controls state the exact70/10/10/10 or25/25/25/25 weights. The budget slider has exactly three measured stops and an accurate accessible value. A seed selector is labelled as repeated orderings, not independent subjects.

Sampling motion replays an actual saved sequence and stops. Replay and Pause controls are keyboard operable; replay status distinguishes a moving visualization from the saved terminal estimate. There is no live inference. Reduced motion shows a static completed sequence. One short opening entrance and transitions of opacity/transform are enough; no looping pulse, layout-property animation or forced scroll. Cancel timers on control changes and page visibility loss. Never hide semantic content until a reveal fires.

The shared utility includes the complete formatter/source editor, native full-viewport dialog, actual owned stylesheet,44px nonshrinking SVG icons and both header/action-group wrapping fixes at390px/200%. Dynamic inline root font scale drives figure simplification without synchronous computed-style reads.

## Copy and states

Primary CTA: “Inspect the saved runs”. Secondary: “Read the findings”. Opening result copy is written only after the frozen real run; the local build must fail rather than fill missing results with plausible numbers.

Empty: “No model matches this search” / “Reset search to return to all nine held-out models”. Error: “The saved runs could not load” / offer Reload and the repository evidence link. Loading reserves the instrument's space and announces one status. No destructive user action exists; editing is local with Cancel. Long model names and question-ID prefixes wrap; full identifiers remain in downloads. A download preserves actual numeric evidence and source identity.

Show finite-bank limits beside results: four selected tasks, nine historical held-out model IDs, three provider clusters, the73-item common IMDB pool, approximate intervals and unchanged native numerical saturation. The footer credits Codex assistance. No professor-contact button or invented application/SOP claim is present.

## Verification

Read current UI, standalone pinned Unslop, Clean Slop and Humanizer guidance, then the relevant npxui-skills accessibility/motion guides. Review the six UI pillars against this contract. Inspect actual390/768/1440 screenshots,390 at200%, all controls, keyboard and empty/error paths. Run whole-document axe without exclusions in light/dark and source dialog, inspect contrast incompletes manually and disclose remaining limits. Source Styles must edit the actual app stylesheet; Cancel must restore it. Spoken screen-reader and print checks are separate evidence states. After parent-approved publication, verify final Git/CI/Pages and official mobile/desktop PSI; retain the latest measured report and exact implementation commit.
