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
