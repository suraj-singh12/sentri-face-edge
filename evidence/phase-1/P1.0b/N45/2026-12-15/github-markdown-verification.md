# N45 GitHub Markdown review and exact local verification · 2026-12-15

[PR #158](https://github.com/suraj-singh12/sentri-face-edge/pull/158) · [#156](https://github.com/suraj-singh12/sentri-face-edge/issues/156)

[Third-source run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49520834668) on `9ceacb47f64b07f8a9868a722a4eb8c018623a00` was cancelled after review reproduced false failures for valid [footnote links](https://github.com/suraj-singh12/sentri-face-edge/pull/158#discussion_r4928017195) and [repository-root links](https://github.com/suraj-singh12/sentri-face-edge/pull/158#discussion_r4928017428). Scope and frontend passed. The Commercial job was cancelled after 3m02s and produced no qualified installer. The three superseded revisions used 7m45s of public Windows producer time in total. Their terminal cancelled jobs are excluded from acceptance.

Candidate `744cd9e672499b7f4bf494cc6220cd1ae3304ecb` and GitHub PR checkout `79b7c8869e39a2b2224f1e74374c6a748ad34533` share tree `d4e1abfa6051889f65a0adf8f7da8b99d9f84e99`. The pinned CI-only tool environment enables the footnote rule. Slash-prefixed destinations resolve from the repository root and still require containment. Regression tests accept a footnote link to an existing Markdown section, reject a footnote link to a missing section and accept both the repository root and a root-relative named section. Previous rendered links, images (separate exact-source local smoke), code, list, reference, branch, register and exact artifact tests remain applicable. Both new review threads were resolved.

All nine campaign documents passed path and section validation using the clean scope environment with the three wheels verified against pinned hashes. The workflow matrix, Actionlint 1.7.7 and repository whitespace passed. Exact focused test result, with the same eight test files and Linux CPython 3.12.14 as in prior evidence:

```text
........................................................................ [ 22%]
........................................................................ [ 44%]
........................................................................ [ 66%]
...................................................................s.... [ 89%]
...................................                                      [100%]
322 passed, 1 skipped in 11.98s
```

[Current ordinary hosted PR run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49521694937) started on synchronize. The [standalone label workflow](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49521694684) skipped. Hosted and landed scope results remain pending in this entry.
