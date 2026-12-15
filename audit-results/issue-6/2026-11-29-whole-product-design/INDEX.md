# Issue #6 — Whole-product design proposal (DESIGN EVIDENCE ONLY — DO NOT MERGE)

Master tracker and work-status authority: [Issue #6](https://github.com/suraj-singh12/sentri-face-edge/issues/6). This index provides evidence navigation only.

| Item | Value |
| --- | --- |
| Audited product revision | `v2-hardening-followups` @ `868f8046ad26614b6b7ac6c60009eb2f67cd6d75` (verified against remote on 2026-11-29) |
| Evidence branch | `design/issue-6-whole-product-design` (based on the audited revision; adds files only under this directory) |
| Authorization | Research, investigation, design, interactive prototype and design validation. **Production implementation (D7) is not authorized.** |
| Platform used | macOS source checkout, `--runtime dev` (synthetic detector and embedder), disposable data directory, headless Chromium |

## Work-package status

| Package | Status | Evidence |
| --- | --- | --- |
| D1 — Product understanding and fresh audit | Complete | [Audit report](audit/audit-report.md) · [Coverage register](audit/coverage-register.md) · [Reconciliation of F01–F40 and A-01–A-24](audit/findings-reconciliation.md) · [baseline note](baseline.md) · baseline images in [`baseline/`](baseline/) |
| D2 — Research and design strategy | Complete | [Research synthesis](research/research-synthesis.md) · [Sources](research/sources.md) |
| D3 — Whole-application design | Proposed, awaiting approval | [Decision register](design/decision-register.md) (includes open decisions for the operator) |
| D4 — Interactive HTML prototype | Complete (simulated) | [`prototype/index.html`](prototype/index.html) — see "Running the prototype" |
| D5 — Validation and refinement | Complete — expert review and automated checks only; **no human usability testing** | [Validation report](validation/validation-report.md) |
| D6 — Video and review package | Complete | [Walkthrough video](video/sentriface-edge-design-walkthrough.mp4) · [chapters](video/README.md) · [captions](video/captions.vtt) · [Before/after gallery](gallery/README.md) · [Implementation handoff](handoff/implementation-handoff.md) |
| D7 — Production implementation | **Not authorized. Stops here for operator review.** | |

## Running the prototype

Download the branch (or the `prototype/` folder) and open `prototype/index.html` in Chrome, Edge or Safari. No server, install or network is needed. The amber "Prototype" pill in the toolbar switches role and special states; the moon icon switches appearance. Everything is simulated: nothing is recognised, saved or sent, and reloading the page resets it. All people, places and Events are fictional and all portraits are generated.

## Evidence map

| Category | Location | Contents |
| --- | --- | --- |
| Baseline, Administrator | `baseline/admin-{1440x900,1280x800}-{light,dark}/` | 4 × ~100 states of the running app |
| Baseline, other roles | `baseline/role-{viewer,operator,custodian,technician}/` | Sign-in, forced password change, each destination, profile, Event |
| Baseline, extra | `baseline/correction/`, `baseline/gaps/` | Real Event correction before/after; archived profile; World Connections clusters |
| Audit | `audit/` | Findings N01–N19, role paths, coverage register, reconciliation |
| Research | `research/` | Synthesis, trade-offs T1–T8, sources |
| Design | `design/decision-register.md` | Every proposed decision with finding, preserved behaviour, reuse and prototype location |
| Prototype | `prototype/` | HTML, CSS, JS and fictional image data |
| Gallery | `gallery/` | Before/after pairs linked to decisions |
| Validation | `validation/` | Journeys, discipline reviews, refinement pass, known weaknesses |
| Video | `video/` | MP4, captions, chapter list |
| Handoff | `handoff/` | Boundaries, reuse, work packages, risks |

## Limits of this package

- Audit ran on macOS with a development detector seam; recognition quality, Windows packaging and licensed-build behaviour were not evaluated.
- Fault-recovery states were not re-run; earlier evidence is cited where used.
- Validation is by expert review and scripts. No operator or other person has used the prototype yet.
- The package contains no database, backup, credential, model weight or real biometric data.

## Earlier evidence (reference only, not design authority)

- Draft PR #34 (audit evidence, never merge), branch `audit/issue-6-current-experience`, latest commit `dbb553b`:
  - [Historical audit index](https://github.com/suraj-singh12/sentri-face-edge/blob/dbb553b/audit-results/issue-6/INDEX.md) and [findings F01–F40](https://github.com/suraj-singh12/sentri-face-edge/blob/dbb553b/audit-results/issue-6/findings.md)
  - [Runtime pass 2 (A01–A24)](https://github.com/suraj-singh12/sentri-face-edge/blob/dbb553b/audit-results/issue-6/2026-11-26-runtime-pass-2/audit-report.md) and [operator decisions](https://github.com/suraj-singh12/sentri-face-edge/blob/dbb553b/audit-results/issue-6/2026-11-26-runtime-pass-2/operator-decisions.md)
  - [Visual design review P01–P09](https://github.com/suraj-singh12/sentri-face-edge/blob/dbb553b/audit-results/issue-6/2026-11-27-visual-design-review/README.md)
  - [Final visual craftsmanship D01–D14](https://github.com/suraj-singh12/sentri-face-edge/blob/dbb553b/audit-results/issue-6/2026-11-27-final-visual-craftsmanship/docs/DESIGN_SPECIFICATION.md)

## Next step

Operator review of the decision register (especially its open decisions), the prototype and the video. Production work starts only after explicit approval, one work package at a time, as described in the handoff.
