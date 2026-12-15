# N45 GFM renderer and exact local verification · 2026-12-15

[PR #158](https://github.com/suraj-singh12/sentri-face-edge/pull/158) · [#156](https://github.com/suraj-singh12/sentri-face-edge/issues/156)

[Fourth-source run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49521694937) on `744cd9e672499b7f4bf494cc6220cd1ae3304ecb` was cancelled after review reproduced [a hidden broken link behind a mixed-case footnote reference](https://github.com/suraj-singh12/sentri-face-edge/pull/158#discussion_r4928081177) and [an unchecked directory README fragment](https://github.com/suraj-singh12/sentri-face-edge/pull/158#discussion_r4928081421). Scope and frontend passed. The Windows producer ran 3m32s and was cancelled without a qualified installer. Four superseded attempts together used 11m17s of Windows producer time and no archived qualified installer.

Exact candidate `cb914f74da3758a4fdfe58b66b4b74c74c41bdff`, tested merge `f399b82e8c8a5c76406d76be8f8a432e9ac406d9`, shared tree `146466ca235458d573f8c94f71860f1c6399abfd`. The dev scope job now renders Markdown through cmark-gfm, with footnotes and explicit HTML anchors treated as data. A directory fragment resolves through that directory's README.md, and bare directory links remain valid. The GitHub-specific cases and previous fixtures pass. The CI tool manifest pins hash-verified wheels for Ubuntu x64 and Python 3.12, independently of the product and release dependency sets.

All nine campaign paths and links validated in the scope environment. Actionlint 1.7.7, the route matrix and committed whitespace passed. Exact focused test output, with the same command as the initial local qualification record:

```text
........................................................................ [ 22%]
........................................................................ [ 44%]
........................................................................ [ 66%]
.....................................................................s.. [ 88%]
.....................................                                    [100%]
324 passed, 1 skipped in 10.81s
```

Both review threads were resolved. [Current hosted run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49522679432) and [label workflow](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49522679573) are recorded separately. This entry does not attest hosted acceptance or a landing.
