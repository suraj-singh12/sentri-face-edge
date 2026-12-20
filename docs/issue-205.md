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
