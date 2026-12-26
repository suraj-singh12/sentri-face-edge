# SentriFace Edge project state

## Live tracker · 24 December 2026

**Ledger** · [PR #231](https://github.com/suraj-singh12/sentri-face-edge/pull/231) merged the owner reference at `295b1290` after the prior fixes below. [Main CI](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51517644169) covers documentation routing. It does not qualify a Windows build.

**Decisions and ownership** · Keep [approved campaign decisions](model-neutrality/DECISIONS.md), [findings](model-neutrality/FINDINGS.md), [evidence custody](model-neutrality/EVIDENCE.md) and the [roadmap](model-neutrality/ROADMAP.md) authoritative. The two editions share a source but require separate installed evidence. Keep recognition files outside source and preserve human review of suggestions. Proposals in open branches remain independent.

**Next** · Release owner and reviewer, reconcile [#214](https://github.com/suraj-singh12/sentri-face-edge/issues/214) against the exact candidate and [release process](RELEASE_PROCESS.md). Resolve the failed packaging evidence, verify both edition identities, refusal tests, installed lifecycle and archive digests before any publication claim. Keep promotion, release authorization and physical acceptance separate. No retry is implied. See [handoff](HANDOFF.md) and [system map](../user-docs/SYSTEM_MAP.md).

## 25 December 2026 · standalone desktop W0.5, W1, W2 in review

**Unreleased, opt-in engineering work on `feature/236-standalone-desktop`.** Baseline dev `c00984fe`. [Master #236](https://github.com/suraj-singh12/sentri-face-edge/issues/236): [W0.5 #237](https://github.com/suraj-singh12/sentri-face-edge/issues/237) corrected polling-driven idle extension and traced draft loss, [W1 #239](https://github.com/suraj-singh12/sentri-face-edge/issues/239) added the sandboxed Electron host and launch-proof backend, [W2 #238](https://github.com/suraj-singh12/sentri-face-edge/issues/238) added encrypted per-account draft checkpoints. See the [desktop record](desktop/README.md), [findings](desktop/FINDINGS.md) and [acceptance](desktop/ACCEPTANCE.md).

| State | Boundary |
|---|---|
| Implemented, hosted-runner verified | Candidate `9dabb710`: every check passed on Windows Server (10 of 10 cycles, 7 paired rounds), Ubuntu 22.04, Ubuntu 24.04 and macOS arm64. [Acceptance](desktop/ACCEPTANCE.md), [evidence at be6ef205](https://github.com/suraj-singh12/sentri-face-edge/tree/be6ef205eca0621f6aebddb4ddba80aadc56d3f5/evidence/original/2026-12-25). Synthetic recognition only |
| Not merged, released, packaged or installed | One draft PR to dev. No installer, signing, version change or customer download |
| Pending | W3 packaging, Windows 11 VM and disconnected trials, physical 8 GB PC, redistribution clearance, W4 pilot |

Browser mode remains the default and unchanged apart from the idle-clock correction, account-scoped drafts and their checkpoints. **Next** · Owner reviews the PR and acceptance evidence, then decides on merge and on authorizing W3.

## 25 December 2026 · development profile selection (#242)

**Source development only. No release, installer, licence or version change.** [Issue #242](https://github.com/suraj-singh12/sentri-face-edge/issues/242) adds `--profile civilian|defence` to `./run.sh` and `.\run.ps1` for `dev` and `onnx`, from baseline dev `c00984fe`. The server applies the existing Civilian or Defence request policy only in an unpackaged Git checkout with licensing unenforced. See [development profiles](DEVELOPMENT_MODE.md#civilian-and-defence-development-profiles).

| State | Boundary |
|---|---|
| Implemented and tested | Backend, launcher, interface and browser tests listed in the [verification scope](DEVELOPMENT_MODE.md#verification-scope). Synthetic data only. ONNX coverage is startup wiring, not inference |
| Decisions | Omitted option keeps existing behaviour. Defence applies verified-Defence rules, including required Rank and Country. Activation is refused while a profile is simulated. A verified licence always decides |
| Not covered | Real-model inference, installed Windows acceptance and physical hardware. CI routing decides any Windows packaging check |

Integration, CI evidence and screenshots are recorded on #242 and its PRs. **Next** · After the dev merge and the separately approved main promotion, close #242 with the landed revisions.

## 24 December 2026 · stable documentation baseline

Reviewed [main at ac558b7d](https://github.com/suraj-singh12/sentri-face-edge/commit/ac558b7da3bd3bf9d605d07c317a0095c61c515e) against the committed implementation. [PR #228](https://github.com/suraj-singh12/sentri-face-edge/pull/228) brought the Windows staging-path and reference fixes to main. Dev `330a3769f6964935c160abf9f30f53eb8ee50583` had the same tree. [Main CI](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51022000497) passed. [Owner documentation #229](https://github.com/suraj-singh12/sentri-face-edge/issues/229) changes no release input under the packaging or release-notes directories.

| Evidence | Boundary |
|---|---|
| [3.1.0 private pilot](RELEASES.md#310) | The release record ties VM checks and publication to `588f04728b02132f08fb2aa68bef5ca03d01873e`. It does not qualify later installers. |
| [3.2.0 candidate run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51033870942) | Failed for `146719655f6b5df9e64e5f2ca234db93337bc68b` on `release-3.2.0`. The commercial and Windows packaging jobs failed. No new publication or download availability verified. |
| [Remaining acceptance #214](https://github.com/suraj-singh12/sentri-face-edge/issues/214) | Reconcile that run, both editions, installed evidence, archive and download decisions before any release claim. Keep Phase 2 studies separate. |

The [release index](RELEASES.md) and [campaign status](model-neutrality/STATUS.md) retain their own dates and evidence. No installer build, release retry or machine acceptance formed part of this review.

[Handoff](HANDOFF.md) · [Operating procedure](SOP.md) · [Owner guides](../user-docs/README.md)
