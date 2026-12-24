# SentriFace Edge project state

## 24 December 2026 · stable documentation baseline

Reviewed [main at ac558b7d](https://github.com/suraj-singh12/sentri-face-edge/commit/ac558b7da3bd3bf9d605d07c317a0095c61c515e) against the committed implementation. [PR #228](https://github.com/suraj-singh12/sentri-face-edge/pull/228) brought the Windows staging-path and reference fixes to main. Dev `330a3769f6964935c160abf9f30f53eb8ee50583` had the same tree. [Main CI](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51022000497) passed. [Owner documentation #229](https://github.com/suraj-singh12/sentri-face-edge/issues/229) changes no release input under the packaging or release-notes directories.

| Evidence | Boundary |
|---|---|
| [3.1.0 private pilot](RELEASES.md#310) | The release record ties VM checks and publication to `588f04728b02132f08fb2aa68bef5ca03d01873e`. It does not qualify later installers. |
| [3.2.0 candidate run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51033870942) | Failed for `146719655f6b5df9e64e5f2ca234db93337bc68b` on `release-3.2.0`. The commercial and Windows packaging jobs failed. No new publication or download availability verified. |
| [Remaining acceptance #214](https://github.com/suraj-singh12/sentri-face-edge/issues/214) | Reconcile that run, both editions, installed evidence, archive and download decisions before any release claim. Keep Phase 2 studies separate. |

The [release index](RELEASES.md) and [campaign status](model-neutrality/STATUS.md) retain their own dates and evidence. No installer build, release retry or machine acceptance formed part of this review.

[Handoff](HANDOFF.md) · [Operating procedure](SOP.md) · [Owner guides](../user-docs/README.md)
