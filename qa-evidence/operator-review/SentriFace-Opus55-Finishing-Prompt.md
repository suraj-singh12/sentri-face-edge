# SentriFace Edge — reviewer corrections, then bounded Pass 2

You are the implementation owner for this assignment, running as Opus 5.5 High. You have no assumed knowledge of earlier conversations. Deliver a coherent, production-quality SentriFace interface that follows the approved r4 design and works through the existing production services.

The previous Pass 1 was delivered with green CI, but the owner rejected significant visual results. Its “addressed” labels are not visual acceptance. Inspect the real application and the supplied screenshots yourself.

## 1. Authorized sequence and boundaries

1. **Stage A — reviewer corrections:** fix every reported finding below, including the necessary existing-flow behavior. Structural corrections to the specifically identified screens are authorized.
2. Verify Stage A in the running application and make a **distinct checkpoint commit**.
3. **Continue directly into Pass 2:** conduct a fresh, whole-product inspection and make only bounded design-consistency and finishing changes. This assignment explicitly authorizes Pass 2 and supersedes the earlier instruction to wait for permission before starting it.
4. Commit the finishing changes separately, deliver through the existing M8 branch/PR workflow, and provide complete final comparison evidence. Leave the PR open for owner review.

Routine r4 implementation, necessary small refactoring, verification, commits and publication to the existing feature branch are authorized. Do not repeatedly ask permission to proceed. If a material product, security, schema, architecture or design decision is genuinely unresolved, complete the unaffected work and present one concise batch of questions with evidence, options and a recommended choice. Do not silently invent the answer or mark blocked work complete.

Use one accountable implementation owner. Do not launch additional paid agents, buy infrastructure or open a parallel redesign. Existing configured automated review may run. Do not merge PRs, change `main` or release branches, release/tag the product, issue production entitlements, or close acceptance gates.

## 2. Repository and authoritative references

Repository: https://github.com/suraj-singh12/sentri-face-edge

| Item | Reference |
| --- | --- |
| Existing work branch | `feature/issue-6-m8-integrated-acceptance` |
| Existing PR | https://github.com/suraj-singh12/sentri-face-edge/pull/120 |
| Integration target | `v2-hardening-followups` |
| UI/UX issue | https://github.com/suraj-singh12/sentri-face-edge/issues/6 |
| Last verified head, 8 December 2026 | `9cbaa75043a27ef01e371de87c5c69f9dcd44b56` |
| Last verified full tree | `2349da609fcc3a5ee09db3339f0b258b7dc4d1f0` |
| Integration baseline recorded for that head | `e7d22d2207ec77ae4c2efce9fcf82df0c949f6ad` |
| Frozen approved r4 commit | `8bd4c8bcff903d5f40540825d64faa7582e4356a` |
| r4 root at that commit | `audit-results/issue-6/2026-11-30-design-final-amendments-r4/` |

Verify the live branch, PR, working tree and any concurrent changes before editing. These identities are orientation, not permission to reset or overwrite later work. Continue the existing branch; use a separate worktree if needed to preserve unrelated changes.

Open the frozen r4 `prototype/index.html` and read its `INDEX.md`, `design/decisions-r4.md` and relevant implementation files. The r4 root is:
https://github.com/suraj-singh12/sentri-face-edge/tree/8bd4c8bcff903d5f40540825d64faa7582e4356a/audit-results/issue-6/2026-11-30-design-final-amendments-r4

The prototype is simulated design evidence. **Keep it frozen; do not merge prototype PR #100 or modify the reference to make the product appear closer.** `core.js` covers shell/Find, `settings.js` Settings/admission/recovery, `identify.js` intake/review, `library.js` People/profiles/Events/reference photos, and `world.js` World/Connections. Locate these within the frozen prototype rather than assuming production paths.

Read current `AGENTS.md`, `docs/README.md`, `docs/UI_UX_DESIGN.md`, the relevant feature/domain/architecture guidance, and the existing M8/Pass 1 checkpoints. Follow their reading requirements, but avoid redoing unrelated historical investigations. `PASS1-EXECUTION-STATE.md` contains stale interim statements: reconcile it with the live branch and later checkpoint rather than treating every line as current.

Latest prior checkpoints:
- https://github.com/suraj-singh12/sentri-face-edge/issues/6#issuecomment-7509371266
- https://github.com/suraj-singh12/sentri-face-edge/pull/120#issuecomment-7509371793

Previous review recordings and reproduction tools:
https://raw.githubusercontent.com/suraj-singh12/sentri-face-edge/c031408ad79c4fe1bf380cca9fe3be850ece55ed/qa-evidence/pass1-bundles/SentriFace-Edge-Pass-1-Review.zip

Published ZIP SHA-256: `9db172a3d4fd85fe529800b4f4cc0b41074c381f38250f0a4a4833c6c4278f6e`. Verify that digest if fetching this exact archive. A separately re-zipped local copy may have a different outer hash; use its internal manifest without claiming the archives are byte-identical. Reuse useful fixtures/capture tools after inspecting them. The previous package contains 19 recordings totaling 23:13; it is before evidence, not evidence for your final candidate.

### Recovery work remains separate

PR #121 addresses the P1 last-restorable-backup defect: https://github.com/suraj-singh12/sentri-face-edge/pull/121. Its last verified head is `64ef1b74d2f732b831dbcecaa845aefb8810a003`; see `docs/ISSUE_115_EXECUTION.md` there. Inspect the shared UI contracts read-only. Do not merge/cherry-pick it into this task, modify its branch or implement a competing retention mechanism. Preserve compatibility with its verified recovery proof, soft retention ceilings, retained credentials and interrupted-setup behavior. Record reconciliation needs for the later combined candidate.

## 3. Design and engineering rules

The owner's explicit corrections and approved production constraints govern; otherwise frozen r4 is the visual and interaction authority. Real production authority governs data, permissions and state. A simulated prototype value is never permission to fabricate product behavior.

- Inspect actual r4 typography, dimensions, spacing, surfaces, icons, controls, wording and hierarchy. Derive shared tokens and components from the reference. “Looks cleaner” or “uses the same green” is insufficient.
- Fix root causes across equivalent components. Person names use r4 typography and neutral text treatment, not the current green styling. Replace unapproved orange action buttons and bright mint/light-green control variants with the corresponding r4 styles. Preserve legitimate brand, warning, danger and status semantics; do not blanket-replace every colored element.
- Match complete compositions: action placement, row structure, grouped content, modal dimensions, whitespace and information hierarchy. Several reported screens require more than CSS recoloring.
- Use plain, concise operator language. Keep required machine IDs, recovery codes and exact confirmation strings usable. Put technical provenance/diagnostics in appropriate authorized details; do not expose raw objects, long identifiers or internal event names as ordinary descriptions, and do not destroy diagnostic access.
- Implement through existing React components/controllers and backend services. Do not make a screen appear simpler by hiding required controls, deleting useful information or disabling a supported operation; preserve its reachable behavior in the approved presentation. Preserve the existing stack and lockfiles. Generate `src/sentriface/ui_static` through the real frontend build; never hand-edit generated assets. Avoid a giant override stylesheet, indiscriminate `!important`, duplicate parallel implementations or an unrelated refactor.
- Preserve offline/loopback enforcement, session authority, roles, licensing, encrypted storage/media, evidence provenance, atomic finalization and restore safeguards. Recognition proposals must not become accepted identity or graph evidence without the existing explicit decision/finalization.
- Preserve the approved `Ctrl+Space` Find shortcut. Preserve Administrator-only Safety Copy configuration, restricted local/removable-drive selection, explicit Save, destination/mount revalidation and current custody rules. Do not restore unrestricted path entry/network destinations just because the simulated r4 picker depicts more options.
- Keep supported lifecycle and deferred features distinct. Do not add Event split/merge (#4), deferred Event deletion/recovery (#89), Live or other prototype-only functionality to make a recording appear complete. Person merge/archive/Bin/restore are existing, separate operations and remain in scope.

## 4. Stage A — all reported corrections

The attached images are numbered **SS01–SS35**. SS01–20 are the owner's first batch; SS21–35 are the second batch's screenshots 1–15. `SCREENSHOT-INDEX.md` preserves original filenames and numbering. Inspect all 35 images. Some are product-only crops; some comparisons have different fixture states. Use frozen r4 to establish the actual target and reproduce equivalent product states before judging the result.

Every row needs its own disposition and final evidence even when one shared change resolves several rows.

| ID | Required correction |
| --- | --- |
| SS01 | Person names in Event participants, relationship rows and equivalent surfaces: remove green-name styling and match r4 font, weight and hierarchy. Check all occurrences. |
| SS02 | “Use this low-quality face?”: replace the unapproved orange CTA and align the whole confirmation with r4. Preserve explicit low-quality acceptance versus proof-only handling. |
| SS03 | Activity log: match r4 layout, filters, rows and wording. Replace the detached “Log Summary” presentation and technical event/detail dumps with the approved organization and understandable summaries, retaining authorized diagnostic detail and export. |
| SS04 | Events list: investigate missing thumbnails through fixture data, authorized media resolution and rendering; show real permitted photos where available. Match Clear styling. Enter in search must work; remove the redundant Search Events button if it is absent from the approved interaction. Preserve filters, latest-result handling and continuation. |
| SS05 | Backups & restore: implement r4's compact status strip, explanatory create/import/automatic-backup action rows and restrained catalog. Correct the structure, density, wording and actions, not only colors. |
| SS06 | Activation required: use the r4 admission composition in the actual activation-required flow. Keep the separate in-Settings license view appropriate to its context. Preserve real enforcement and validation. |
| SS07 | Create owner account: match r4 proportions, setup progress, field hierarchy, privacy notice and password guidance. Wire required existing setup behavior; reflect the actual password policy rather than adding unsupported rules for appearance. |
| SS08 | Safety Copy selector: match r4's visual organization and controls within the approved restricted-drive model. Remove bright mint buttons and raw temporary-path clutter from the normal view; keep usable destination identification and explicit selection/Save. |
| SS09 | Save recovery code: redesign the identified composition to fit r4, with restrained notices, readable/copyable code and a clear acknowledgment. Preserve actual recovery requirements and do not silently rotate or discard credentials. |
| SS10 | System details/Safety Copy: replace the oversized technical presentation with r4's compact grouping and hierarchy. Distinguish drive availability, stored copies and actual recoverability truthfully. |
| SS11 | Review Photos face-review/group-selection screen: restore r4's composition and useful hierarchy instead of the current oversized queue/card arrangement. Inspect the relevant Git history narrowly to identify a demonstrable regression; do not speculate about which agent caused it. |
| SS12 | Recently finished: match r4's compact divided rows, neutral titles, completion indicators, secondary metadata and navigation. |
| SS13 | Show “How many?” beside Multiple Events when selected, with aligned controls and a deliberate compact-layout arrangement. Keep count validation and grouping behavior. |
| SS14 | Merge duplicate person: replace the orange CTA and align the dialog with r4. Preserve survivor/field decisions, review, provenance and existing safeguards. This is People merge, not Event merge. |
| SS15 | Correct Participants → relation Include/Exclude: use r4's switch treatment instead of dropdowns. Preserve retained choices and the requirement for an explicit decision on a new pair; do not silently turn an undecided state into a saved choice. |
| SS16 | Delete backup dialog: match r4 typography, proportions, warning, input and footer. Retain exact `DELETE` confirmation and truthful protection/status semantics. |
| SS17 | Profile History: remove the unapproved Card view affordance. Preserve all history records, filters and any necessary continuation in the approved presentation. |
| SS18 | Archive person dialog: remove the orange CTA and match r4's action hierarchy while preserving archive/restore semantics. |
| SS19 | Reference photos management: match r4 heading, person context, compact explanation, active-use count, tiles and actions. Remove the cluttered banner/section treatment. Counts must remain real. |
| SS20 | Add a reference photo: use r4's dedicated add-photo dialog/composition instead of expanding the form inside a cluttered management dialog. Preserve acknowledgment, admission and cancellation. |
| SS21 | Add-reference selected-image state: match thumbnail/quality-result layout and footer. Use actual face/quality results; retain valid confirmation and cancellation behavior. |
| SS22 | Populated Reference photos: match photo proportions, captions, Retire/restore actions, section hierarchy and modal density. Preserve real counts and the existing active-reference cap. |
| SS23 | Recently finished, second example: resolve the shared row-design defect from SS12 and verify both states independently. |
| SS24 | Intermediate Review Queue: align the full screen with r4. The image shows queue content while the stepper highlights Event details; investigate and correct any step/content state mismatch without bypassing review. |
| SS25 | Zero-group intermediate screen: return to the default Review Photos landing screen when the current flow has no remaining work. Preserve other batches, uploads, drafts, failed operations and staged work; zero groups alone does not establish that nothing remains. |
| SS26 | Describe the Event: align Date and Time input baselines, labels and help text; stack intentionally when narrow. Preserve unknown-date/time semantics. |
| SS27 | User accounts: match r4 table/row geometry, identities, roles, statuses and controls. Keep role unions, password-reset state and Administrator safeguards. Fix notification obstruction. |
| SS28 | Backups & restore, second example: resolve SS05 structurally and compare equivalent empty, loading and populated states. Do not confuse an empty product catalog with a populated prototype. |
| SS29 | First Restore acknowledgment: match r4 header, explanation, grouped safeguards, checkbox and footer. Word the actual consequences accurately; preserve pre-restore protection and acknowledgment. |
| SS30 | Final Restore confirmation: match r4 modal/icon/input/danger-action styling. Exact `RESTORE` remains mandatory; lowercase `restore` must remain rejected. Record rejection and successful admission. |
| SS31 | User accounts, second example: resolve SS27 and verify current-Administrator/Viewer states and unobstructed success feedback. |
| SS32 | License success: implement and record the real activated state matching r4, using approved test entitlement inputs. The supplied product screenshot says licensing is not enforced in that source runtime; that exemption is not successful activation. Never fake the prototype's license values. |
| SS33 | System details: match r4's compact Safety Copy, system-profile, Machine and Security organization. Preserve truthful values and applicable credential-retention behavior; do not blindly copy outdated “new code” wording. |
| SS34 | About & support: match r4's compact product/support/shortcut organization and plain language. Preserve actual useful actions and privacy guarantees; show implemented shortcuts, including `Ctrl+Space`, not prototype simulation instructions. |
| SS35 | World → Connections → Clusters: replace squeezed vertical cards with r4's wide card proportions, grid behavior, portraits, metrics and spacing. Verify compact layouts and Inspector rows as well. |

### Earlier requirements still apply

These screenshots supplement the original review. Also verify and correct the following within Stage A where the original requested result is still missing:

- **Shell and Settings:** normal notifications use the approved bell, with unread/read/dismiss/contextual actions and correct focus. Avoid obstructive persistent panels or stacked success messages. Keep necessary blocking errors in context. Inspect all eight Settings sections, create/manage accounts, sign-in, password change/reset, forced change, expired session, takeover and secure Lock. Lock must use existing server authority and reject stale authenticated requests, not merely cover the UI.
- **Recovery and activation:** first-run Safety Copy, compact skip acknowledgment, unavailable/changed drives, code acknowledgment and status; license required/invalid/valid/expired; backup creation, encrypted export/import, wrong-passphrase retry, both restore stages, cancellation and pre-restore protection. Preserve necessary safety checks while matching r4.
- **Review Photos and Events:** one/multiple/suggest grouping, retry/cancel/resume and completion; opened Event header, photographs, metadata, attachments and corrections in sparse/populated states. Preserve pending work and finalization rules.
- **People:** r4 no-photo cards/initials; profile identity area and accurate counts; all five tabs—Overview, Photos, Sightings, Connections and History—empty and populated, including notes and long content. Reference Photos must preserve eligibility, quality, ownership and retire/restore rules.
- **Find:** match the r4 palette, result hierarchy, selection, keyboard navigation, retry, focus return and destination/back navigation. Keep `Ctrl+Space` and authorized bounded results.
- **World:** Explore, Connections and nested inspectors; consistent member-card dimensions for long names and archived people, including Margaret Whitfield and Piotr Zielinski examples. “Why this relation is listed” is expanded by default as in r4 while remaining toggleable. Evidence/media use understandable labels with authorized provenance detail.
- **Pagination:** inventory every collection and nested collection. Reach distinct later records, previous/next and final pages or equivalent continuation; verify filter/sort resets, return position, focus and errors. Include People, Events, profile tabs, Activity, World lists/inspectors, accounts, backups and review batches. Identify intentional previews and their full-list destination. Do not substitute an unbounded database fetch for missing controls.

Use representative synthetic records with actual permitted photos for visual evidence. Deliberate no-photo, no-face and poor-quality cases remain separate. Never insert stock photographs, another person's image, fake counts or fake success to make a screenshot attractive.

## 5. Stage A verification and commit

Before editing, establish one compact coverage ledger: **finding/screen ID → r4 reference/state → implementation → focused verification → final-video timestamp → status/blocker**. Reuse the canonical design/coverage records where practical rather than maintaining competing “done” reports.

Reproduce each report, inspect the final running state against r4 at comparable viewport/scale, and verify the relevant action. Add focused regressions where behavior or a meaningful repeated visual defect warrants them; do not write tests that merely repeat markup, weaken assertions to make CI green or replace browser inspection with source searches.

Once Stage A is actually verified, commit it separately and record commit/tree identity and remaining external qualification. A local checkpoint commit satisfies the stage boundary; do not push solely to trigger another full CI cycle. Then begin Pass 2 without asking for routine approval. If a material decision prevents a required correction, finish the other corrections and ask the consolidated question before declaring this stage complete.

## 6. Pass 2 — comprehensive inspection, minor changes only

Inspect the product afresh as a reviewer, using a screen/state inventory rather than your change list. Derive it from actual routes, conditional screens, tabs, dialogs, drawers, menus, role gates, r4 and existing operation coverage. Include all implemented supported screens and unique dialogs, not only those changed in Stage A.

The previous “87 of 92 reconstructed operation groups” is not a complete screen inventory or proof of the original 152 operations. The original register was previously inaccessible. Use it if now available; otherwise declare the reconstruction and its limits, and build a complete inventory of the current supported application without inventing reconciliation or repeatedly chasing inaccessible material.

**Allowed Pass 2 changes:** small typography/weight/line-height corrections; spacing/alignment/padding; borders/radii/surfaces; icon sizes; consistent control variants; concise copy; minor wrapping/responsive corrections; empty/loading/error/success presentation; focus visibility/order/return and other small accessibility defects; small presentation-component reuse needed to remove inconsistency.

**Outside Pass 2:** new visual direction, new navigation/information architecture, wholesale screen reconstruction, new workflows/features, schema/domain/security changes, dependency/framework replacement or broad refactoring. Reuse r4. If substantial correction is still needed for an original Stage A finding, fix and record it as Stage A corrective work, not as a reason to expand Pass 2. A newly found major issue needs a concrete decision proposal; continue unaffected polish and do not claim readiness while a material issue is unresolved.

Inspect empty and populated states, long names/labels, missing photos, loading, validation, failure/retry, success, disabled actions, hover/focus/selected states and narrow/short windows wherever relevant. Check every Settings section and role-specific surface, including Administrator, Viewer, Operator, Custodian, Technician and the supported combined roles. Cover shared behavior once plus actual role differences; avoid a wasteful Cartesian product.

Check desktop and the supported compact breakpoints, including previously problematic 390-pixel widths and 500×352/390×320 short views where applicable. Check supported light/dark themes, keyboard operation, dialog scrolling/escape/focus, readable contrast and accessible names. Do not reproduce an accessibility defect merely because a prototype happens to contain it. Any necessary visual deviation must be minimal and documented.

Completion means a consistent application across the inventory. It does not mean only the landing pages look finished.

## 7. Verification and optimized CI

Follow the repository's current toolchain and optimized CI policy, including issue #111: https://github.com/suraj-singh12/sentri-face-edge/issues/111.

- Use targeted local reproduction, focused affected tests and necessary production builds during implementation. Broad backend/platform/frontend/Chromium suites and installer qualification belong in GitHub Actions. Do not repeat full local suites already covered there without a concrete diagnostic need.
- Preserve the existing packaging classifier and required checks. Inspect its current `none`/`commercial`/`dual` policy; do not weaken it, edit CI to avoid required jobs or turn this task into a CI rewrite.
- Consolidate work before publication. Inspect active labels/runs before pushing so an optional labeled/manual packaging run does not duplicate an equivalent automatic run.
- The final candidate needs the applicable required engineering checks and the existing M8 packaging/lifecycle evidence for both unsigned Windows engineering variants. Reuse automatic evidence when it satisfies the same full tested tree, dependency/build inputs, scope and lifecycle requirement. Run only missing qualification. Cancel a redundant run only after equivalence is established and required coverage is protected.
- Record source head, full tree, generated-asset identity, actual tested checkout/merge tree, run/attempt and relevant artifact provenance. Head metadata alone is insufficient when CI builds a synthetic merge. Inspect downloadable manifests/checksums; distinguish inspected bytes from GitHub metadata if downloads are blocked.
- After a failure, diagnose and rerun the affected checks as needed. Freeze production code before final capture; if production code changes afterward, refresh affected footage and the assembled master. Evidence-only/test-only follow-ups require a verified source/asset equivalence statement, not an assumption.

Do not claim native Windows interaction, real removable-drive behavior, screen-reader audio, production model qualification or production entitlement qualification from Chromium/Linux or hosted installer checks. These existing release gates, independent acceptance and later #115 consolidation remain explicitly tracked until actually satisfied.

## 8. Mandatory final video and review package

Deliver **one complete chaptered master comparison video** of the supported application: **frozen approved r4 on the left, the running final React product on the right**. Optional individual chapter clips may accompany it. If a real delivery-size limit prevents one file, explain that limit and provide an ordered complete series with one continuous index; do not arbitrarily reduce coverage or produce only a highlights reel.

Requirements:

1. Every supported screen and unique dialog in the inventory has a timestamp. Show the interactions needed to verify the workflows, including the reported corrections, applicable empty/populated states, failures/recovery, role differences and distinct later pages. Reused components can share evidence; unique screens and materially different states cannot disappear under a broad group label.
2. Use readable resolution, comparable viewport/zoom/theme, deliberate pacing and equivalent state/data density. Use r4's existing scenario controls and equivalent product fixtures; do not edit frozen r4. Where exact data differs, explain it without concealing the visual comparison. Show the same context on both sides. If r4 has no corresponding screen, label that absence and cite the approved pattern used; do not pair an unrelated screen and call it a match.
3. Record actual application behavior through existing services. Test fixtures/entitlements must be isolated and explicitly identified. No mocked production success, injected runtime styling, hidden production patches or relabeled old footage. Do not distribute real credentials, personal data or model weights.
4. Include final paired screenshots and dispositions for **all 35 reviewer images**, plus the inherited findings and Pass 2 changes. A fix shared by several images may reuse an appropriate final capture, but every finding remains traceable.
5. Include the screen/operation index, r4 references, reproduction steps/fixture setup, role/pagination coverage, commit/tree/build identities, CI evidence, deviations and remaining gates. Keep one authoritative acceptance/coverage record, with supporting files linked from it.
6. Publish a durable review ZIP using the project's established evidence mechanism. Include file checksums and the outer ZIP SHA-256, verify that the delivered archive opens and its files match the manifest, and confirm the user can reach the download. Check the movie streams, chapter boundaries, readability and complete inventory coverage before delivery.

“All screens” is an acceptance requirement. Do not quietly replace it with a sample. Explicitly inventory genuinely unsupported/deferred capabilities and inaccessible native-only states; an approved required screen that is simply missing remains a gap, not an invented exemption.

## 9. Final completion and reporting

Provide the Stage A checkpoint and Pass 2/final commit identities, the existing PR link, the master video and ZIP download, a concise correction summary, the coverage ledger with timestamps, exact CI results and the remaining external qualification. Update the existing execution/design records so stale completion claims do not survive as current guidance. Prepare a clear current PR description and acceptance summary through the established authorized workflow; do not request independent approval from yourself.

Report visual conformity, functional verification, hosted CI and release qualification separately. A green run does not prove r4 fidelity, and polished screenshots do not prove recovery or authorization correctness. Do not label the product release-ready while #115 integration, required native qualification or independent acceptance remains outstanding.

Maintain a small durable checkpoint if interrupted: branch/head, stage, completed IDs, open IDs, decisions, tests/evidence and exact next action. Resume from it without redoing completed work.

Start with a short statement confirming the live baseline, that you can open frozen r4 and all 35 screenshots, the correction batches you will implement, and any truly blocking decision. Then perform the work through completion. Do not stop at a plan.
