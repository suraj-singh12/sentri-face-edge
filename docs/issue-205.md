## Owner scope correction · 2026-12-21

The owner removed second-host restore from the release obligations in [#214](https://github.com/suraj-singh12/sentri-face-edge/issues/214) and from the release acceptance checklist. Cross-machine recovery does not block release readiness, and no additional host or VM is provisioned for it. Same-machine backup and recovery remains required: Safety Copy restore, recovery kit into a fresh data directory, restart, populated reinstall and cross-edition refusal, as already recorded for both editions in final-206. Earlier records below that list second-host restore are historical.

## Landed on dev · 3c28b90827c83dedfd06b8fc375f8fb053a6a232

[PR #206](https://github.com/suraj-singh12/sentri-face-edge/pull/206) merged into `dev` as `3c28b90827c83dedfd06b8fc375f8fb053a6a232` (parents `11e534b21c02eb6394514c533ff8a736906692c4` and PR head `93749ed729b72c26ca626554ed05ddfbd85cb892`). The landed tree `3151a4f164491998734d5ac610aca57ab3799b3a` equals the qualified PR merge candidate. Post-merge CI on that commit passed backend on Ubuntu, macOS and Windows, frontend, lint-and-browser-smoke, packaging-scope, commercial-candidate and windows-package ([checks](https://github.com/suraj-singh12/sentri-face-edge/commit/3c28b90827c83dedfd06b8fc375f8fb053a6a232/checks)); release-tooling and formal-commercial-release were skipped by routing.

Development integration gates are complete. The editions remain unreleased. Release-only obligations — genuine pilot upgrade, licensed in-app matching with operator finalization, a signed paired formal cut, private archive readback and controlled Cloudflare verification — are tracked in [#214](https://github.com/suraj-singh12/sentri-face-edge/issues/214). #205 stays open for owner verification.

## Review fixes and Edge requalification for #206 · 6cb10b209454bb9b05552a66956fd01f9dd9d926

Devin Review raised five findings on `bff992ac` and `f5c7da31`. Each was fixed in its own commit with a focused regression test and resolved:

| Commit | Correction |
| --- | --- |
| `2ecd6863` | Manual publication requires and checks the owner-archived Flex manifest digest (`approved_flex_manifest_sha256`). |
| `60696bbd` | Protected readiness compares the verified binding instead of re-reading the model bundle on every request. |
| `bc027cc9` | Undecodable model metadata is reported as malformed, which leads to protected repair. |
| `f5c7da31` | An interrupted first Edge launch that left only an empty schema is admitted as new setup; populated unmarked libraries are still refused. |
| `6cb10b20` | Readiness also tracks the active pointer and sealed manifest, so deleting or changing either while running leads to repair. |

Focused Python checks passed: 194 (2 skipped, 3 subtests), 303 backend/support/backup/isolation (147 skipped, 65 subtests) and 99 for the final finding (1 skipped, 68 subtests). Devin Review on `6cb10b20` reported no findings.

These fixes change Edge startup, readiness and admission, so the Edge installer was rebuilt once from `6cb10b20` (tree `f457ee8579ba541a043df7b4782497b8b10c475b`). SHA-256 `65ab2fa42d348b50c4e049694475a3166676fd52e5743cb33f79f0d328cae18b`. It passed clean inspection, the installer lifecycle, installed activation failure and retry, rollback and upload refusal, mismatched repair refusal, renamed repair, restart and the installed keyboard browser flow. Flex keeps its `faf6488f` installed qualification below, because the fixes do not change its replacement and rollback path.

[Review-fix Edge evidence and screenshots](https://github.com/suraj-singh12/sentri-face-edge/tree/e54aa2d6476de3c594a1616ee5459acd9608b9a2/evidence/issue-205/review-fix-6cb10b20)

## Final installed qualification for #206 · faf6488f8205a9b4a88fb8b678a0388843ae1da3

Both unsigned Commercial BYOM 2.0.0 installers were built on one Windows Server 2022 host from `faf6488f8205a9b4a88fb8b678a0388843ae1da3` (tree `fed1ab5d39164b91845e9a8f8f7a3971bf9b95e8`), based on dev `11e534b21c02eb6394514c533ff8a736906692c4`. The runs included the restored declaration and the keyboard-focus correction. This record supersedes the installer results below. The earlier installers came from disposable combinations.

| Artifact | SHA-256 |
| --- | --- |
| `SentriFaceEdge-2.0.0-x64.exe` | `410714590842bee69deeac24f9501f9dee932c431751980dc7796902e305fe11` |
| `SentriFaceEdgeFlex-2.0.0-x64.exe` | `783f43add3da7f83c685797af84b7e5a937f63f8ffb6fb0032de29d043aef073` |
| Installed Edge `SentriFaceEdge.exe` | `629cb60cb6eb67430584e3537a3f3455875fe683c67a0eaf4e8327bdbc2c7c95` |
| Installed Flex `SentriFaceEdge.exe` | `e2074c9f92c5aacd261f57d0a90b03825c51f85e0077f91dab6250f3974e8908` |

Both editions passed these checks:
- clean install, payload inspection, uninstall and populated reinstall;
- keyboard setup with failed activation and retry, mandatory declaration and confirmation;
- ready Settings and compact layout;
- restart, pre-activation restore, and fresh-directory import, restore and repair;
- prior-version registry fixture upgrade;
- refusal of the opposite-edition installer and library;
- startup refusal when a protection record is missing;
- native sessions and recognition parity, with identical detection and embedding hashes;
- offline formal-rehearsal assembly and archive readback.

Edge refused different files and offered no replacement or rollback. It repaired from renamed originals. Flex passed replacement, confirmed Switch back and an unmarked-library upgrade. In the simulated download slots, only Edge was served.

Source checks: 267 frontend, 7 Worker, 681 focused Python (16 skipped, 88 subtests) and 2 edition-browser tests passed (1 skipped).

[Final evidence, logs and installed screenshots](https://github.com/suraj-singh12/sentri-face-edge/tree/29a70d522885d95a935421fbdad91d390087029e/evidence/issue-205/final-206)

These development gates are complete. The following release-only gates remain open and are not claimed:
- genuine pilot upgrade (published 3.1.0 is newer than 2.0.0);
- second-host restore (one host available);
- licensed in-app matching and operator finalization (no authorized licensed input);
- signed paired formal release, private archive readback and controlled Cloudflare verification.

## Integration checkpoint for #206 against dev 11e534b21c02eb6394514c533ff8a736906692c4

This supersedes the dependency list below. #210, #203 and #204 have landed.
The companion patch applies to that dev revision, incorporating draft 2c0ab2b44356406fa9ee401918e9182345c141f4.
Keep the merged chooser and CI routing. Preserve the full approved slot comparison on resume and verify any retained previous Edge distribution and its paired archive. Both edition manifests and both installed approvals are required.

Linux source checks with synthetic files passed. The frontend rebuilt with the same active assets.
267 frontend tests, 7 Worker tests, 418 focused Python tests and 75 subtests passed with two skips. The Python count includes 9 coordinator tests. Two Chromium 143 edition journeys passed. The attached screenshots show source runs, not installed Windows builds.

Reproduce with isolated Python 3.12 dependencies, Playwright, ONNX, Chromium and the repository frontend lockfile.
Run from the root with PYTHONPATH=src:. and set SENTRIFACE_QA_CHROMIUM to the browser executable.

    (cd frontend && npm run build && npm test)
    node --test tests/downloads.test.mjs
    python -m pytest -q tests/{test_recognition_policy,test_model_activation,test_backup_service,test_ci_installer,test_ci_packaging_acceptance,test_ci_reuse,test_release_pipeline,test_release_cut,test_p14_packaging,test_model_onboarding_api,test_model_bundle_authority,test_issue122_model_errors}.py
    SENTRIFACE_EDITION_SMOKE=1 python -m pytest -q tests/test_edition_browser.py -k issue205

Keep draft pending hosted qualification and installed checks on the combined revision. Repeat both installers, including restored declaration and keyboard focus, genuine pilot upgrade, second-host restore and licensed matching through operator confirmation. Formal paired workflow, private archive readback and controlled Cloudflare rehearsal remain pending. No publication or release authorization.

# #205 Windows editions · unreleased

## Resume · M0 · 2026-12-20 02:50 UTC

Branch feature/issue-205-editions, dev base 2c75ce7383e539ad48340a53df2e626d7b574d5e.
Check the issue resume comment for the latest pushed SHA. Recheck with
`git ls-remote origin refs/heads/dev refs/heads/feature/issue-205-editions refs/pull/203/head refs/pull/204/head`.
Open dependencies #201/#203 762447b2807831414526092f1a6e9ada4708bc9b (new release_cut.py and release instructions)
and #202/#204 eaaa1a487f7ca3e94086d49aafdae003b8f02a30 (operator wording, API errors, support projections, generated UI).
#185 archive and support work is in dev. Keep support@sentriface.in. Recheck dependencies before integration,
rehearse in a disposable worktree and keep draft until both land and the real combined revision qualifies.
One agent. No merges, production actions, Local CI or research changes. Leave issue open.

## M0 trace and decisions before implementation

| Entry | Existing authority | Change and acceptance |
|---|---|---|
| Setup | ModelGate uploads by role, API checks administer and responsibility, ModelBundleAuthority stages immutable files | Compare verified content independent of upload name. Preserve declarations and confirmation |
| Activation | ModelActivationService signs expiring runtime facts, checks active pointer, writes intent, pointer and receipt around runtime swap | Bind at commit. Test failure, competing preparation, interruption and replay |
| Settings | ModelStatusSection opens replacement and previous-pair dialogs | Hide entry points and dialogs for protected libraries. Preserve readiness and administrator recovery |
| Startup and CLI | API and CLI resolve active.json, adopt flat files, use calibrated ONNX factory and library space. Missing or corrupt pointer may fail before recovery | Check protected library before use, disable adoption and enforce during repair |
| Storage | SQLiteIdentityStore stores vector lineage in encrypted app_settings. Safety Copy stages the database and excludes weights | Use same encrypted store without schema change. Compare existing and incoming policy before restore swap |
| Installer | Shared AppId and program directory, checks version before shutdown and firewall. Existing releases allow replacement | Route historical registered installs to Flex. Refuse incompatible upgrade before changes. Preserve Commercial licence and BYOM |
| Release | build_release.ps1, ci_package_windows.ps1, release.yml, release_pipeline.py and #203 handle one checkpoint. downloads.mjs allows Commercial names | Two independently verified binaries, owner archive readback, strict Edge routing. Historical verification must remain available |

| State | Event | Required result |
|---|---|---|
| Fresh Edge | cancel, fail before commitment | retry |
| Fresh Edge | successful confirmation | protected, no replacement |
| Protected | missing or corrupt files, fresh restore | pause, identical-content repair only |
| Protected | rollback, different pair or calibration, conflicting restore | refuse |
| Flex | authorized setup, replacement or rollback | enforce existing lineage, rights and role restrictions |
| Legacy | registered upgrade | Flex preserves existing rights |

A legacy database has no edition evidence. An unmarked old copy alone cannot prove a past installation's edition.
Never infer Flex privileges from missing files. Local enforcement assumes trusted installed code and OS storage.
A machine administrator can replace software or erase all state.

Prior 3.1.0 formal run 50343601940 and #204 captures cover earlier code only. New policy, installer metadata and distribution
require new targeted tests and independent Windows runs. Reuse locked dependencies. Run focused Python and frontend suites,
offline release and Worker fixtures, then installed matrix and combined-tree verification. No #205 CI yet.
Initial commands git diff --stat origin/dev...origin/feature/issue-201-release-cut and git diff --name-only
origin/dev...origin/fix/issue-202-recognition-copy confirmed overlap. Windows VM initially lacked gh, rg, Python 3.12,
Inno Setup and MSVC. Use GitHub integration, git grep and verified Python 3.12.10.
Next run python -m pip install -r requirements-release.lock under Python 3.12 and implement M1–M2.

### M1 · 02:54 UTC

Added recognition_policy, encrypted app_settings compare-and-set, activation commitment after runtime swap,
restart reconciliation for interrupted first setup, staged restore protection and API readiness checks.
The digest covers detector, recognizer, calibration bytes, use details and recognition config. The new confirming
actor and timestamp may differ on repair. Existing vector lineage checks still apply. No schema change.
Python 3.12.10 pip install -r requirements-release.lock succeeded. pip check clean. npm ci --ignore-scripts
succeeded via node and npm-cli.js after the Git Bash npm shim failed.
PYTHONPATH=src python -m pytest -q tests/test_model_activation.py passed 13, including failed publication,
competing plans, encrypted reopen and config mismatch. See evidence/issue-205/activation.txt.
Next cover CLI, repair, old/fresh restore, startup and API. No CI yet.

### M2 · 02:58 UTC

#204 now fb35e964ee3b96e3b4ed35be747b11932c2880f6. CLI and setup commands check library policy.
Model mutations check action, administrator rights and commitment. Release self-test reports edition.
The portable commitment stores image sizing and index choice to survive hardware profile changes.
Before this last profile refinement, python -m pytest -q under Python 3.12 with PYTHONPATH=src passed
tests/test_{model_onboarding_api,backup_service,model_bundle_authority,model_setup}.py (64 + 68 subtests),
tests/test_model_activation.py and test_restore_pre_activation_copy_carries_live_protection (14),
tests/test_{recognition_policy,release_self_test}.py (5). Synthetic repair uses a runtime fixture.
[Logs](https://github.com/suraj-singh12/sentri-face-edge/tree/f743c2e1434f077361fa3478bd755f3489782a0d/evidence/issue-205).
Next rerun policy tests and implement the UI against dev and #204. Build stamping, installed upgrades,
real ONNX acceptance, archive, routing and delivery remain open. No #205 CI.

### M3 · 02:59 UTC

ModelGate explains permanence before confirmation and identical repair on failure. ModelStatusSection removes
change controls, dialogs and retention detail for Edge. Built static assets with npm --prefix frontend run build.
npm --prefix frontend test passed 264 on dev-based work and 266 on disposable #204 with #203 scripts/tests
and #205 changes applied to the equivalent plain-language controls. Both Vite builds passed with size warning.
Rechecked tests/test_recognition_policy.py tests/test_model_activation.py and the old copy test, 17 passed.
[Logs](https://github.com/suraj-singh12/sentri-face-edge/tree/a72ced1533c234ef79f3f893bd37619b834fed3d/evidence/issue-205).
Resolve overlapping copy with #204 wording, then rebuild static assets. Actual screens pending. No CI yet.
Next implement -Edition and installer checks then compile the combined application with MSVC and Inno 7.

### M4a · 03:00 UTC

build_release.ps1 -Edition edge|flex stamps one isolated compiler input and verifies the self-test edition,
installer and executable metadata. Shared Commercial channel, AppId, common install directory, firewall and data root.
Installer rejects mismatched edition before shutdown. Unmarked old registration follows the Flex upgrade path.
Missing policy on existing Edge data blocks startup. MSVC 2022 and SDK installed, Python verify_release_lock.py
--lock requirements-release.lock passed. Next compile both in the disposable #204 + #203 code tree with
powershell -File build_release.ps1 -UseExistingEnvironment -PythonExecutable <locked python> -Edition edge
then flex. No #205 CI. Archive, Worker, installed matrix and documents outstanding.

### M4b · 03:02 UTC

Detached a25906d367f1353e7f66667a9d6ad3c6223d6351 from #204 with #203 coordinator/tests
and #205 application + build code. Edge command above running backend regression on Windows.
ci_candidate, prepare_ci_installer, lifecycle and Windows acceptance now use separate output paths,
check edition, clean up before the other install and mark the populated synthetic fixture.
Ordinary PRs still build once. python -m pytest -q tests/test_{ci_installer,ci_packaging_acceptance,ci_reuse,p14_packaging}.py
first 171 passed, one failed because the edited wildcard assertion also rejected checksum-only uploads.
Restored the broad wildcard rejection and strengthened the executable suffix check. Rerun 172 passed.
No hosted runs. Next run the native stages of build_release.ps1 -Edition flex in a separate detached
worktree at the same SHA, reusing the combined UI build and shared regression run. Investigate native
inventory differences before installation. Formal release orchestration, readback and routing pending.

### M4c · 03:06 UTC

On top of e0f14b71fcbf518a82a63b4a900742a203bd709f. Formal release workflow qualifies
both Windows products sequentially from GITHUB_SHA. scripts/release_pipeline.py checks
the exact installer, native runtime, provenance, lifecycle, independent compliance and payload
for each. Edge uses the existing private release. The unpublished owner-VERSION draft holds
all Flex companions and binds both manifest digests and source revision. Checkout evidence
is retained by sidecar hash. Refuse partial remote sets and wrong bytes. Recovery reads both
sets before publication. Preserve the existing v3.0.0 Commercial filename.
python -m pytest -q tests/test_release_pipeline.py initially refused two Edge-only recovery
fixtures as intended, then 113 passed and one skipped after paired fixture coverage.
Detached Windows Edge regression and Flex native compilation still running. No hosted CI.
Next run node --test tests/downloads.test.mjs with an exact customer asset set and check #203
through recover_commercial. Neither installer nor the hosted workflow is qualified.

### M5 · 03:07 UTC

From f17a9856e15493525b55362cbc11c44d286d6138. Worker downloads.mjs now allows only
the Edge installer and eleven named metadata/companion files, requires an Edge manifest,
checks the complete upstream inventory and hashes metadata responses. The private 3.0.0
checksum probe remains isolated. Large binary downloads stream against GitHub digests.
The #203 coordinator hashes all response bytes and calls paired recovery on both sides of
publication. No deployment or pin changes. node --test tests/downloads.test.mjs passed 4.
An initial #203 test collection lacked the disposable scripts directory. With
PYTHONPATH='src;../sf205-combined' python -m pytest -q ../sf205-combined/tests/test_release_cut.py
passed 8 (fixture rollback included). Active local Windows runs only, no hosted CI.
Next run the opt-in browser regression with synthetic ONNX graphs against the combined
application. Check damaged-bundle repair, reinstall and paired artifact hashes after compilation.

### M2, M3 and M6 source acceptance · 03:13 UTC

From 98cb74d2e61789b4ac29c3f2b96316a3487ba6af. [Full Windows captures](https://github.com/suraj-singh12/sentri-face-edge/tree/4d9ea5acb8be25e30e67b033ed11b069baaeb748/evidence/issue-205/screens)
and [exact disposable diff from #204](https://github.com/suraj-singh12/sentri-face-edge/blob/4d9ea5acb8be25e30e67b033ed11b069baaeb748/evidence/issue-205/combined.patch).
Use Python 3.12 with the release lock and isolated onnx 1.19.1, Playwright 1.56 and Edge.
Set SENTRIFACE_EDITION_SMOKE=1, SENTRIFACE_QA_CHROMIUM to the browser executable and
SENTRIFACE_SMOKE_SHOTS to an empty directory. From the combined checkout run
python -m pytest -c pyproject.toml -q ../sentri-face-edge/tests/test_edition_browser.py.
Tests set the compiler constant in source. They exercise the real HTTP service, generated
ONNX graphs, encrypted storage, keyboard setup, invalid-file retry and restart.
An invalid synthetic account name was corrected. The first pytest config loaded the earlier
UI and the Flex selector failed. Explicit combined config served index-DWzSdYTQ.js. Flex
passed replacement and rollback. A wrong test path for the immutable bundle was corrected
to the authority root. Edge rerun passed missing-file recovery, refusal of different files,
renamed repair and restart. The browser disconnected during reload. Screens are source
acceptance. The installed matrix requires both installers.

Reconciled private 3.1.0 in RELEASES.md with the historical 3.0.0 probe. Both retain
Commercial filenames and are ineligible for new customer slots. Added policy propagation
to the export/import/fresh-target restore test and isolated each CI lifecycle program folder.
node --test tests/downloads.test.mjs passed 4. python -m pytest -q tests/test_release_pipeline.py
tests/test_ci_installer.py tests/test_backup_service.py -k 'not failure_injection and (release_pipeline or ci_installer or export_import_round_trip or pre_activation)'
passed 130, one skipped. No active hosted CI. Flex native self-test passed, installer packaging
in progress. Edge backend still running. Next run scripts/inspect_installed_variant.ps1
-Variant Commercial -ExactCleanCommercial against each installer and its own payload manifest.

### M4 metadata qualification · 03:14 UTC

On 63327dc75628a1277913d409705b979ec0a6b0c4 the isolated Flex build from
a25906d367f1353e7f66667a9d6ad3c6223d6351 passed native smoke, clean inventory and Inno
compilation. Inno 7 pads ProductName and FileVersion with trailing spaces. Fixed the
exact metadata gate to trim padding and verify ProductVersion too. Resumed the existing
bytes from the metadata check through AMD64 inspection and provenance. Flex 2.0.0
SHA256 bb9e1ffa4ab6a36d27e53717ffe02431163c09b906f44d0e6c869b832165c322.
Edge full test output showed a failure at 94%, pending terminal diagnostics. No hosted CI.
Next run clean installed inspection and populated lifecycle with -Edition flex -CleanAfter.
Both packaging runs use the same pinned detached tree with corrected external PowerShell
orchestration. Preserve this scope when interpreting installer evidence.

### M6 backend result · 03:15 UTC

a020ae7c2936cd819ad89a1adb190d825c97f296. Combined regression ended with 1766 passed,
258 skipped, 184 passing subtests and one failure. The isolated CLI test double lacked
the policy accessor. Added it to the test double. python -m pytest -q tests/test_test_isolation.py
passed all four. No application changes. Next resume Edge at source whitespace validation
on a25906d367f1353e7f66667a9d6ad3c6223d6351 with -UseExistingEnvironment -Edition edge.
Flex local inspection in progress. No hosted CI.

### Windows profile prerequisite · 03:16 UTC

81a73fd60285693d7d4f4b3988f70f0b624f2d06. Exact Flex clean inspection passed with
uninstaller exit 0. Populated repair comparison passed. First reinstalled startup failed
closed because all Windows Defender Firewall profiles on the VM were disabled. The exact
application rule was present but DisabledInProfile. Enable the profiles in the disposable VM
and resume at Invoke-AppBriefly with the existing 02 and 08 state. Edge compilation local.

### Flex installed · 03:18 UTC

dafe25aaaece5c780331c52b598b8d400c0fb069. After enabling all Windows Firewall
profiles, resumed the existing reinstall. Passed populated repair and reinstall comparisons,
offline rule binding, unlicensed HTTP 402, inert sibling preservation and downgrade refusal.
From the issue checkout with src, tests and isolated ONNX tools on PYTHONPATH, run the
evidence script installed.py flex INSTALL_DIR FRESH_DATA FLEX_INSTALLER. The exact installed
executable (796aed5232f64869f3b822a3a75f8523978e94fdaf710126f3498780926c5294) passed
invalid upload pair, retry, explicit confirmation, stale competing activation rejection,
replacement, rollback, restart and same-version repair. No genuine licence available.
Fixed formal companion instructions to survive native build cleanup by retaining the
collected file per distribution. Next exercise formal rehearsal on actual installed reports,
then cross-install Edge while Flex remains registered. Local Edge packaging only.

### Both compiled · 03:20 UTC

From 2bee3c691da75b577e20231ed19ddbd9d255f0b4. Edge 2.0.0 SHA256
10865048de3f624769870474cab38cc62af65f037bac81ac1089cf8fb8ac2ee9 passed metadata,
native runtime and inspection. On Flex run cross.py flex INSTALL_DIR ACTIVATED_DATA
FLEX_INSTALLER EDGE_INSTALLER. Inno refused Edge with both present and absent Flex
markers and preserved both application and DB digests. Actual Flex setup accepted the
synthetic unmarked 1.9.9 registry fixture. Run installed.py flex INSTALL_DIR NEW_DIR
FLEX_INSTALLER --legacy to exercise an unmarked encrypted DB. Historical 3.1.0 exceeds
the development 2.0.0 version, so historical installer upgrade still needs a newer formal cut.
Rehearsal requires updated issue packaging tools with the combined root and local Actions
metadata. The old runner expected Commercial filenames, then lacked GITHUB_REPOSITORY.
Next uninstall the disposable Flex application and run clean inspection and lifecycle for
Edge. No hosted jobs.

### M6 Windows acceptance · 03:23 UTC

From ed31b3a154efb36f739d15e5893e74bbb5de74db. [Original evidence and drivers](https://github.com/suraj-singh12/sentri-face-edge/tree/4ba2c6eeeaa63065a311de9b629390f3b2e75771/evidence/issue-205).
Reconstruct the exact disposable application by applying combined.patch with git apply --index
to fb35e964ee3b96e3b4ed35be747b11932c2880f6. git write-tree must be
e4f1b2dcba9dd118f8ce71f69bc80d94084ae64d. This includes #203 scripts and tests.
Use the later issue packaging scripts for inspection, assembly and metadata gates as recorded above.
Development 2.0.0 at a25906d367f1353e7f66667a9d6ad3c6223d6351, unsigned, synthetic data only.

| Expected | Edge observed | Flex observed |
|---|---|---|
| Exact clean payload, metadata and uninstall | PASS 67a6c48983b802723d101d25d80618f7675e3b325bec5c8edd98558a63b3bc61 app | PASS 796aed5232f64869f3b822a3a75f8523978e94fdaf710126f3498780926c5294 app |
| Invalid setup leaves retry, preparation requires confirmation, conflicting token refused | 422, ready after execute, 409 stale | Same |
| Recognition changes | Upload 409, rollback 409, deleted detector paused recognition, different detector 409, renamed original restored readiness | Replaced, previous pair available and original restored |
| Restart and same-version repair | Ready and protected | Ready and configurable |
| Populated repair, uninstall, reinstall, offline, licence, downgrade | Both state comparisons and firewall passed, unlicensed read 402, downgrade refused | Same after enabling firewall |
| Other installer refuses without changing program or database | PASS | PASS with and without edition marker |
| Earlier version registry simulation | 1.9.9 → 2.0.0 data preserved | Same, legacy library retained replacement |
| Matching source inference using activated bundles | Synthetic 640px noise, one box and 512D output | Identical box, vector, space ID and high threshold |
| Formal rehearsal, private storage fixture | 12 files, readback and private provenance passed | Independent 12 files, readback and private provenance passed |

From Windows PowerShell, set PYTHONPATH to src;tests plus the opt-in browser dependencies.
For each edition use a distinct directory. Substitute actual paths for uppercase arguments.

    powershell -File scripts/inspect_installed_variant.ps1 -Installer EXE -Variant Commercial -InstallDir CLEAN -ReportPath REPORT -PayloadManifest DIST/commercial-payload.json -ExactCleanCommercial
    powershell -File scripts/rehearse_windows_installer_lifecycle.ps1 -CommercialInstaller EXE -Edition EDITION -InstallDir APP -DataDir DATA -Workspace RESULTS -PythonExecutable PYTHON -CreateSyntheticFixture
    python installed.py EDITION APP NEW_DIR EXE
    python cross.py EDITION APP NEW_DIR EXE OTHER_EXE
    python parity.py EDGE_NEW_DIR FLEX_NEW_DIR
    python scripts/ci_candidate.py manifest --commit SHA --scope commercial --edition EDITION
    python scripts/release_pipeline.py assemble --formal --rehearsal --commit SHA --dist DIST --edition EDITION --out ASSETS
    python archive.py EDGE_ASSETS EDGE_PRIVATE_PROVENANCE FLEX_ASSETS FLEX_PRIVATE_PROVENANCE

Use the workflow's companion builder before assembly with installed replacement instructions,
the release lock and a shared source cache. Rehearsal used local Actions identifiers and in-memory
storage. Both receipts have publishable=false. The installer and source packages differ.
Licensed in-app recognition, genuine prior-release upgrade, separate Windows host recovery and
hosted formal publication remain outside the measured results. No active hosted run.
Next check #203 previous eligibility and paired approval against the disposable coordinator,
then run python -m pytest -q tests/test_release_pipeline.py and node --test tests/downloads.test.mjs.

### M4–5 publication guard · 03:26 UTC

From f5b62f6d6c733909a4976fa42932250728baf55a. Moved mandatory paired readback
to the publication function itself, distinguished release notes, fixed the PR rehearsal
companion path and made the historical checksum probe explicit. A release note argument
mismatch and a malformed newline initially broke the release fixture. The retry assertion
then counted equal companion names in different drafts as duplicates. Count by tag and
name. python -m pytest -q tests/test_release_pipeline.py tests/test_ci_release_checkpoints.py
tests/test_ci_installer.py passed 138 with one skip. node --test tests/downloads.test.mjs
passed five, including rejection of both historical releases as customer pins.
#203 owns the entire coordinator and its tests, absent on dev. In a disposable checkout
of 762447b2807831414526092f1a6e9ada4708bc9b use this branch's release_pipeline.py and
git apply after-203.patch from evidence/issue-205. It requires both installed results and
the Flex manifest digest, checks the product and rejects promoting 3.1.0. python -m pytest
-q tests/test_release_cut.py passed eight including rollback. Apply this reviewed delta to
the real combined tree before merge. No hosted CI. Next run the installed opposite-library
and reinstall checks, finish docs and apply the combined-tree focused regression.

### M6–7 · Windows reconnect and guides · 03:30 UTC

At 45eacf3c6a9e5b0ca88f246ae143a372ba9506c0 the live dev and both dependency heads still match.
After uninstalling and reinstalling each exact installer, python reopen.py ROOT EDITION
against ROOT/EDITION/lifecycle and both retained onboard directories gave 200 on the matching
library and exit 2 on the opposite library in both directions. All four encrypted policy
comparisons passed. Edge restored a pre-activation backup and restarted protected. Importing
a password-encrypted export on a new key returned 400. Repeat on a clean directory with
the matching recovery kit before first startup. [Logs](https://github.com/suraj-singh12/sentri-face-edge/tree/cad4694e12c45ef707746fd86eaf312fd360aacf/evidence/issue-205).

Updated README, release process and index, changelog, setup, upgrade, recovery, support,
architecture, model policy, feature and r4 design records. Fixed Windows encoding in five
campaign entries. With the Windows wheel for cmarkgfm 2025.10.22, python links205.py
from the repository with PYTHONPATH=. passed local targets and sections for 15 Markdown files.
Next run the installed --restore scenario with recovery kit on each edition, inspect crash
reconciliation, test the combined dependency tree and rehearse the full Worker asset set.
No hosted job active.

### M2, M6 · recovery and interruption · 03:34 UTC

On 3ace2a988292646add4dfcf9692fafa35ea0d89c both previously recorded installers passed
installed.py EDITION APP NEW_DIR EXE --restore using the matching recovery kit. Both
retained policy across pre-activation restore, imported an encrypted backup into a new
directory on the same host, started without weights, repaired and restarted. Edge refused
different files. Separate-host transfer is still open. Fixed an evidence harness stdin typo.
[Original output and failed regressions](https://github.com/suraj-singh12/sentri-face-edge/tree/05674e41e3876aa4b70ad88e6ce45bd2936db279/evidence/issue-205).

New tests reproduced five failures. One missing or changed policy row could look unmarked
or mutable, and a protected repair receipt could conflict with the rollback-free pointer.
Commit a consistency digest alongside the binding in one encrypted transaction, require both
on read and mirror the pointer in the receipt. Loss of both records with privileged storage
access is indistinguishable from legacy data. This check detects incomplete or inconsistent
records, with SQLCipher and trusted local storage as the integrity boundary.
PYTHONPATH=src python -m pytest -q tests/test_model_activation.py tests/test_recognition_policy.py
tests/test_test_isolation.py tests/test_backup_service.py -k 'model_activation or recognition_policy or test_isolation or export_import_round_trip or pre_activation'
passed 27, deselected 37. Next rebuild each edition once on the refreshed disposable
integration because both binaries read and write the changed policy. Repeat the installed
matrix on fresh data. No hosted CI. Earlier local candidate data is disposable.

### Distribution and command-line checks · 03:38 UTC

[Fixture, commands and logs](https://github.com/suraj-singh12/sentri-face-edge/tree/9622e0e2c6d3a6d99771a83bbc724ffa98d40d66/evidence/issue-205).
Node --test tests/downloads.test.mjs passed 6. Added rejection of private text including escaped JSON,
incorrect small binaries and absent streaming lengths. Node routes.mjs with earlier Edge assets rejected the
unmodified rehearsal receipt. For the positive local case only, set publishable in memory, recompute
the fixture pin, request and hash all twelve files in each slot. Both matched including streamed files.
No live calls. Python -m pytest -q tests/test_{release_pipeline,ci_release_checkpoints,ci_installer,model_activation,recognition_policy,edition_browser}.py
passed 162, skipped four including opt-in browser cases. Additional CLI regression passed for protected
runtime overrides and forced local setup. Combined UI passed 266. Installed browser harness added.
Native C compilation and combined backend running on disposable 6af119019b1d330358c9d2c93b9f46113d3b6742.
Next run bash final-check edge there after successful build, then final-browser, final-accept and final-assemble.
Repeat for Flex after uninstall. Keep unsigned and nonpublishable. No hosted run.

### Paired previous and transfer checks · 03:41 UTC

Use [this coordinator delta and rehearsal tools](https://github.com/suraj-singh12/sentri-face-edge/tree/c537ae11806873e13e4a901d80eef15fd527638d/evidence/issue-205)
in preference to earlier versions. After #203 lands apply after-203.patch to the coordinator and its tests.
The updated coordinator rereads the previous pair and checkout evidence before retaining that slot.
Nine offline coordinator tests passed with python -m pytest -q tests/test_release_cut.py against the
#203 checkout with the #205 pipeline and delta. Worker node --test tests/downloads.test.mjs passed seven,
including large corrupt and truncated binaries with valid upstream metadata. Node uses a DigestStream
stand-in. The native Worker runtime and production service remain outside this local rehearsal.

### Native Cloudflare runtime · 03:42 UTC

[Fixture and original outputs](https://github.com/suraj-singh12/sentri-face-edge/tree/e1b7586ccdb5e5ff29006fc37fc8d1e7b2e51ade/evidence/issue-205/workerd).
In this fixture directory copy packaging/release/downloads.mjs beside test.mjs, extract
npm pack @cloudflare/workerd-windows-64@1.20251202.0 --ignore-scripts, then run
`package/bin/workerd.exe test worker-test.capnp`. All outbound fetches go to an isolated service.
The initial run returned 502 because the runtime omitted Content-Length. Check the header when present
and always verify actual size and SHA-256. Valid 9 MiB transfer and corrupt stream abort passed in
workerd 2025-12-02. Node routing tests passed seven. Flex installer completed at
f8b0813dc8f3dd5b10d068795e77c799e2aeb22367263c88c7aaf31301dbb91b and Edge at
989b60dc8534944cae3f9f16c323c34300361813ee99f11c8fcbb42eea5973b9. Both on the disposable
combined revision. Windows acceptance running, next source final-browser edge from #205 checkout.

## Review handoff · 2026-12-20 03:51 UTC

**Draft for #205.** Application and distribution implementation through 03ae340afeb3a61cfb89ba42f5b92089043287f6
on feature/issue-205-editions from dev 2c75ce7383e539ad48340a53df2e626d7b574d5e.
[Issue checkpoint and current SHA](https://github.com/suraj-singh12/sentri-face-edge/issues/205) ·
[Original results](https://github.com/suraj-singh12/sentri-face-edge/tree/6fc7e7bdc3470a97b3674ae897529ec5338129fa/evidence/issue-205/refreshed) ·
[Installed screenshots](https://github.com/suraj-singh12/sentri-face-edge/tree/6fc7e7bdc3470a97b3674ae897529ec5338129fa/evidence/issue-205/installed-screens) ·
[Scripts and dependency reconciliation](https://github.com/suraj-singh12/sentri-face-edge/tree/6fc7e7bdc3470a97b3674ae897529ec5338129fa/evidence/issue-205).

| Gate | Evidence and remaining work |
| --- | --- |
| M0 | Audit and transitions above. Legacy Commercial retains change rights through Flex. |
| M1 | Build stamp, encrypted commitment, failure and interruption tests passed. |
| M2 | Both installed recovery flows passed on one host. Verify transfer to a separate machine and upgrade from a supported release. |
| M3 | Installed confirmation, Settings, keyboard, compact layout and recovery passed with #204 wording. Owner visual review and real integration pending. |
| M4 | Two unsigned 2.0.0 candidates, same disposable source and version. Formal paired workflow and private origin checks pending. |
| M5 | Edge allowlist, manifest, local readback and stream tests passed. Apply the coordinator delta after #203. |
| M6 | Engineering matrix below. Require licensed in-app comparison and the remaining installed cases before acceptance. |
| M7 | Product and engineering records updated. Keep the PR draft and issue open. Track hosted PR checks on the issue. |

### Refreshed engineering artifacts

Both builds used disposable commit 6af119019b1d330358c9d2c93b9f46113d3b6742,
tree 46293089f3c0acf690b15c5f8451d88b272cf7d8. The application includes the reconciled #204 screens.
Later #205 changes cover tests, release privacy validation, routing and documentation.
Use the retained reproduce.py from a clone containing parent 8ed5254ad58097326126db1b3335c02e4e3c0a80
to reconstruct the exact commit without updating a ref. The reconstruction verified both IDs.
The full Windows backend run there passed 1,776 tests and 184 subtests with 260 skips.
Nonpublishable manifests and original Windows reports are retained by edition.

| SHA-256 | SentriFace Edge | SentriFace Edge Flex |
| --- | --- | --- |
| Installer | 989b60dc8534944cae3f9f16c323c34300361813ee99f11c8fcbb42eea5973b9 | f8b0813dc8f3dd5b10d068795e77c799e2aeb22367263c88c7aaf31301dbb91b |
| Installed executable | 9b85fe5be9bfdd9c74760099fc5c3bb755158c5febe43aa57cadd5ed74ea10b0 | 3a70cd6f51703a3ebfcc416719c893739e8cbdd7fb70c6412ced28e3f2f5691e |
| Release manifest | 5f56262f23d08883cbc4b65bbc7defde39497b2f2dd35e8692af1f46f7b4041d | 69468a61db2998fdb32ab8008c1cc955685a8c7a7cbfc5848f4949b3cccb0250 |
| LGPL source | 0cd312eac31810d4cb57709940d01bef018720a7c3bf76d36e3c0f6bb25b0378 | 4229dc14ad636bc90e6058cf89eaf20210361b171cc484d3dd865c8e1190454d |

| Expected installed behavior | Edge observation | Flex observation |
| --- | --- | --- |
| Exact clean payload and metadata, no weights | Passed | Passed |
| Invalid files rejected, retry succeeds, stale activation refused | 422, activated, 409 | 422, activated, 409 |
| Confirm choice, then show authorized controls only | Protected, upload and rollback refused, no change controls | Replacement and confirmed rollback passed |
| Reopen, repair and reconnect after uninstall without data loss | Passed populated comparisons and protected reopen | Passed populated comparisons and configurable reopen |
| Missing either policy record blocks startup | Both cases exit 2 | Both cases exit 2 |
| Preserve rights on pre-activation restore and recovery kit import into empty directory | Protected after restart, refused different pair, accepted renamed originals | Remained configurable, repaired and restarted |
| Refuse opposite installer before executable or database changes | Both hashes preserved | Both hashes preserved, including unmarked registration |
| Reject other edition's library | Exit 2, policy preserved | Exit 2, policy preserved |
| Simulated 1.9.9 registration to 2.0.0, no downgrade | Data preserved, downgrade refused | Unmarked registration accepted, data preserved, downgrade refused |
| Unmarked encrypted library retains change rights via Flex | Existing unmarked library rejected by admission test | Installed replacement and rollback passed |
| Require Commercial licence and offline policy | Protected endpoint returned 402, offline checks passed | Same. Startup refused with firewall profiles disabled again. Enabled the three profiles on the isolated VM and repeated the affected cases successfully. |
| Identical external model sessions | Native CPU session checks passed | Same two input hashes and CPU session checks passed |

The packaged runtime build reports mark external inputs pending. Later installed sessions.py reports cover
those inputs. The installed browser and API runs cover onboarding. The shared source runtime read both
installed bundles and produced identical detection, embedding, space and threshold on a seeded synthetic
image. The vector digest was 79a71b6ec0f2a6bb2f6bf8a55f9834d88287e3c7240f5f5c98049162ef23641b.
Licensed end-to-end recognition and final operator review inside each executable remain open.
Also outstanding are a second Windows host, a genuine earlier release upgrade (3.1.0 exceeds 2.0.0),
interrupted setup of the installer itself and deliberately failed migration.

### Reproduction and landing

1. Fetch dev, both PR heads and the issue and evidence branches. Compare live heads with the references below.
   Run the retained Windows Git Bash scripts from the indicated checkouts on a disposable host.
   Adapt the checkout, CPython, cached dependencies and scratch locations in the scripts.
2. Use final-check, final-browser, final-assemble and final-accept with edge then flex, uninstalling
   Edge before Flex. Run final-browser from the issue branch, the other scripts from each combined
   build checkout. Keep the two onboard data directories. Run damaged.py ROOT EDITION while each
   product is installed, reopen.py ROOT flex, then source reconnect. Use compare.py for the contact sheet.
3. Use parity.py with both onboard directories. Run archive.py as above from the issue branch with
   both asset directories and private provenance inputs. Local fixture readback matched all 24 assets
   including separate LGPL archives. routes.mjs rejected the rehearsal receipt and verified all twelve
   files per simulated approved slot, then disabled routing. No private service participated.
4. Land [#203](https://github.com/suraj-singh12/sentri-face-edge/pull/203) at reviewed revision
   762447b2807831414526092f1a6e9ada4708bc9b first, then [#204](https://github.com/suraj-singh12/sentri-face-edge/pull/204)
   fb35e964ee3b96e3b4ed35be747b11932c2880f6 after separate approvals. Reconcile #205 with actual dev,
   apply the retained after-203.patch to the coordinator and tests, resolve wording in favor of #204,
   preserve both sets of living records and regenerate the frontend. The disposable patch records
   the tested combination. Verify the real source, installed cases and both archive digests before approval.
5. Hold release and customer activation. On failure keep the known working registration and library,
   restore the verified matching Safety Copy if needed and retry with the original edition and files.
   Disable affected download slots or restore only a verified approved Edge pin. Preserve every archive.
   An earlier configurable executable cannot enforce Edge protection. Avoid rolling it over protected data.

### Hosted test correction · 04:40 UTC

[PR #206](https://github.com/suraj-singh12/sentri-face-edge/pull/206) first ran
[50577785464](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50577785464) on
71d03ae6690037f2f818415bbc8d76404adbfa3a. Windows backend, frontend, browser and scope passed.
Ubuntu and macOS both failed to unlink the synthetic file inside the sealed test directory.
For both the policy and opt-in browser fixtures grant the owner write permission on the
test directory just long enough to remove the file. Restore mode 0555 before querying readiness.
The same application checks still run. With SENTRIFACE_EDITION_SMOKE=1 and the installed browser
selected, `python -m pytest -q tests/test_recognition_policy.py tests/test_edition_browser.py -k 'protected_repair or edge'`
passed six on Windows. [Failure excerpts and rerun](https://github.com/suraj-singh12/sentri-face-edge/tree/c1c7d2d5efd847cb7fe3adb3c2401baf74ffb6c9/evidence/issue-205/refreshed).
Check the issue for the updated hosted run and final status. The corrected push requires fresh PR CI.
