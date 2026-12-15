# N45 review correction · 2026-12-15

[PR #158](https://github.com/suraj-singh12/sentri-face-edge/pull/158) · [Review thread](https://github.com/suraj-singh12/sentri-face-edge/pull/158#discussion_r4927847765) · [#156](https://github.com/suraj-singh12/sentri-face-edge/issues/156)

The initial candidate `4219dd7df344a633f8eaceaaa369a6e8b53a8303` correctly started ordinary dev CI. Devin Review established that the local validator accepted a broken section when the destination file existed. Confirmed with a missing fragment in an existing Markdown file. Its [ordinary run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49518856894) was cancelled when the correction became necessary. Scope and frontend had passed. The Windows producer ran for 2m09s and was cancelled without a qualified installer artifact. Remaining cancelled jobs supplied no acceptance result.

Correction `177c98320b752cf411c407c27ef9ab1cfda437a6`, tree `311a71bc1d46a881426c3f20cbef873703d14632`, adds local Markdown heading and explicit-anchor checks to the dev lane. The regression tests cover nonexistent fragments, same-file and external-file links, duplicate heading IDs, percent escapes and fenced examples. All nine campaign documents passed fragment and local path verification. Actionlint 1.7.7, the unchanged event matrix and committed whitespace passed again.

On the exact corrected source, in the same Linux Python 3.12.14 environment with the same eight focused suites:

```text
........................................................................ [ 22%]
........................................................................ [ 45%]
........................................................................ [ 67%]
................................................................s....... [ 90%]
................................                                         [100%]
319 passed, 1 skipped in 11.39s
```

GitHub's tested merge is `7f204c02951b322427efc4c8ed6181728dd11c6d`, with the same tree and parents `8dcdc817c12b8453e0a162fb95c99a6e61fa797f` and `177c98320b752cf411c407c27ef9ab1cfda437a6`. [Corrected ordinary PR run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49519851454) started on synchronize. The [standalone label workflow](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49519851195) skipped. Exact hosted acceptance still pending at this checkpoint. The thread records the correction and was resolved.
