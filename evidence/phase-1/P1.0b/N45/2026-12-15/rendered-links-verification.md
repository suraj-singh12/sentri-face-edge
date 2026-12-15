# N45 rendered-link review and exact local verification · 2026-12-15

[PR #158](https://github.com/suraj-singh12/sentri-face-edge/pull/158) · [#156](https://github.com/suraj-singh12/sentri-face-edge/issues/156)

The second candidate's [run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49519851454) was cancelled after reproducing three new review findings. The text scanner missed [list paragraph links](https://github.com/suraj-singh12/sentri-face-edge/pull/158#discussion_r4927936503) and [reference links](https://github.com/suraj-singh12/sentri-face-edge/pull/158#discussion_r4927936934) and processed [literal code examples](https://github.com/suraj-singh12/sentri-face-edge/pull/158#discussion_r4927936707) as links. Scope and frontend passed before cancellation. The Commercial job ran for 2m34s and was cancelled without an installer artifact. The other cancelled jobs provided no qualification. Combined with the first attempt, the abandoned Commercial jobs consumed 4m43s.

Exact candidate `9ceacb47f64b07f8a9868a722a4eb8c018623a00` (tree `282a8a7025d812f584ba55ea09184a003535a30c`) uses the Markdown token parser for the dev scope job. Paths and heading IDs come from rendered Markdown, so reference definitions resolve and actual code samples remain literal. Fixtures cover relative links and images, references, list continuations, custom anchors, existing files with missing sections, URI-encoded fragments, repeated headings and code. The dependency consists of two hash-pinned universal wheels. It installs in the dev scope job and does not enter the application or release environment.

Installed the exact scope dependency manifest in a fresh Python 3.12.14 environment and validated all nine campaign files and links. A separate environment with only the locked application test dependencies passed 51 planner tests, with seven parser-only cases skipped there. All seven ran in the focused verification below. Actionlint 1.7.7, the route matrix and exact committed whitespace passed. Focused command as recorded in the local qualification entry, on the exact candidate:

```text
........................................................................ [ 22%]
........................................................................ [ 44%]
........................................................................ [ 67%]
..................................................................s..... [ 89%]
..................................                                       [100%]
321 passed, 1 skipped in 12.31s
```

The three review threads are resolved on the correction. [Current ordinary hosted PR run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49520834668) and [skipped standalone label workflow](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49520834687). Hosted acceptance and landing are pending as of this witness.
