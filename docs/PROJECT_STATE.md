# SentriFace Edge project state

## Live tracker · 24 December 2026

**Ledger** · [PR #231](https://github.com/suraj-singh12/sentri-face-edge/pull/231) merged the owner reference at `295b1290` after the prior fixes below. [Main CI](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51517644169) covers documentation routing. It does not qualify a Windows build.

**Decisions and ownership** · Keep [approved campaign decisions](model-neutrality/DECISIONS.md), [findings](model-neutrality/FINDINGS.md), [evidence custody](model-neutrality/EVIDENCE.md) and the [roadmap](model-neutrality/ROADMAP.md) authoritative. The two editions share a source but require separate installed evidence. Keep recognition files outside source and preserve human review of suggestions. Proposals in open branches remain independent.

**Next** · Release owner and reviewer, reconcile [#214](https://github.com/suraj-singh12/sentri-face-edge/issues/214) against the exact candidate and [release process](RELEASE_PROCESS.md). Resolve the failed packaging evidence, verify both edition identities, refusal tests, installed lifecycle and archive digests before any publication claim. Keep promotion, release authorization and physical acceptance separate. No retry is implied. See [handoff](HANDOFF.md) and [system map](../user-docs/SYSTEM_MAP.md).

## 26 December 2026 · desktop W2 closed, W3 experimental Windows installers built and qualified

**Owner-approved integration branch `integration/standalone-desktop`** (created from dev `94a7eca0`; [AGENTS.md](../AGENTS.md#standalone-desktop-integration-owner-approved-2026-12-26)). PR [#240](https://github.com/suraj-singh12/sentri-face-edge/pull/240) was retargeted to it. Sub-issues [#248](https://github.com/suraj-singh12/sentri-face-edge/issues/248) (W2 closure), [#249](https://github.com/suraj-singh12/sentri-face-edge/issues/249) (W3 packaging), [#250](https://github.com/suraj-singh12/sentri-face-edge/issues/250) (installer lifecycle), [#251](https://github.com/suraj-singh12/sentri-face-edge/issues/251) (redistribution) and [#252](https://github.com/suraj-singh12/sentri-face-edge/issues/252) (W4, not started) are linked under #236. See [desktop acceptance](desktop/ACCEPTANCE.md#26-december-2026--w2-closure-and-w3-experimental-installers) and [packaging](desktop/PACKAGING.md).

| State | Boundary |
|---|---|
| Implemented, hosted-runner verified | W2 at `8242db3a`: Windows 42/42, Ubuntu 22.04 and 24.04 42/42, macOS 40/40; idle trial 4/4 at `2e10cc86`. W3 at `58e4cc60`: Edge Desktop and Edge Flex Desktop installers 68 of 71 checks each (install, refusals, fail-closed rules, shutdown, reinstall, uninstall). The licence screen after the owner account was not reached because of a harness click defect |
| Integrated | W2 (PR #240) into `integration/standalone-desktop` once its PR checks pass, as recorded in the acceptance record. W3 is open as a PR to the integration branch, not merged. Nothing on dev or main |
| Not released, signed, published or delivered | No release, tag, version change, signing or upload of any installer. Installers were built and discarded on hosted runners. The private installer repository is not reachable from this automation; the owner builds locally ([procedure](desktop/PACKAGING.md#on-the-owners-windows-pc-private-delivery)) |
| Pending | Owner Windows 11 checklist with real licence and models, FFmpeg corresponding-source companion, redistribution review, signing, physical 8 GB PC, W4 approval |

**Next** · Desktop engineer: fix the qualification's **Create account** click and the two should-fix review items (mid-session rule loss explained; host rule in the 30-second check), rerun `desktop-packaging.yml` for both editions, then merge the W3 PR into the integration branch. Acceptance: 71 of 71 per edition. Owner: run the [Windows 11 checklist](desktop/PACKAGING.md#windows-11-owner-checklist) on a locally built installer and record it in #250. Promotion of the integration branch to dev needs a separate owner decision.

## 26 December 2026 · desktop W2 completed and reconciled with #242

**Unreleased, opt-in engineering work on `feature/236-standalone-desktop`, PR [#240](https://github.com/suraj-singh12/sentri-face-edge/pull/240).** Merged dev `94a7eca0` (#242 development profiles) in `62b27d93`, keeping both implementations and regenerating the interface assets. Desktop mode now accepts `--profile civilian|defence` with the same eligibility checks. The remaining W2 workflows ran in the real desktop window on Windows Server, Ubuntu 22.04 and 24.04, and a 30-minute real-time idle trial on Windows locked despite polling. See the [W2 completion record](desktop/ACCEPTANCE.md#26-december-2026--w2-completion-after-the-242-merge).

| State | Boundary |
|---|---|
| Implemented, hosted-runner verified | 41 of 41 desktop checks on Ubuntu 22.04 and 24.04 and on Windows Server at `19223254`; macOS 38 of 39. Two Windows runs at `13c27dda` missed the native chooser within 10 s; the macOS backup export journey timed out at a menu. Review fixes: sealed Defence draft fields under Civilian, spurious restore offers, licence and checkpoint requests extending idle sessions, pointless retries |
| Not merged, released, packaged or installed | No installer, signing, version change, licence-service change or customer download. No Phase 2 change |
| Pending | Owner review of the exact PR head, W3 packaging, Windows 11 VM and disconnected trials, physical 8 GB PC, redistribution clearance, W4 pilot |

**Next** · Owner reviews PR #240 at its recorded head and decides on the merge into dev and on authorizing W3.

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
