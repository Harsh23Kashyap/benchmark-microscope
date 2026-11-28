# Interface assets

All question fields, allocation bars, reference rulers and comparison curves are authored SVG/HTML driven by the project's saved numeric outputs. They are not reproduced paper figures, stock illustrations or model-generated images. The favicon and wordmark use the same authored measurement-bracket mark.

The two self-hosted font families were acquired with the current UI skill's licence-checking font helper on 28 November 2026:

| Family | Authors | Licence | Primary source |
|---|---|---|---|
| Azeret Mono | The Azeret Project Authors; Displaay, Martin Vácha | SIL Open Font License 1.1 | [Google Fonts](https://fonts.google.com/specimen/Azeret+Mono), [project](https://github.com/displaay/azeret) |
| Karla | The Karla Project Authors; Jonny Pinhorn | SIL Open Font License 1.1 | [Google Fonts](https://fonts.google.com/specimen/Karla), [project](https://github.com/googlefonts/karla) |

Both complete OFL files and generated provenance records were read. The deployed application uses the normal Latin variable WOFF2 files only and bundles their copyright/licence and source records. Original downloads also contain italic files; those are not requested or deployed by the build. No font binaries were modified or renamed internally.

The floating source/edit utility is the project's existing UI skill utility, including the owned-stylesheet selector, full-viewport native dialog, 44 px icon controls, keyboard source navigation and small-screen header wrapping repairs. It is shared infrastructure, separate from the scientific implementation. The page discloses Codex assistance.

Design review uses [Unslop](https://heydamir.design/unslop), created by Damir Sokolovsky (@heydamir), CC BY 4.0. The read standalone source is pinned at commit `620163eedb3529d9cd23a3994ed8d287d06f760d`. Its guidance informs the review; it does not supply the research, data or computed findings.
