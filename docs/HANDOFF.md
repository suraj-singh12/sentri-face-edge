# SentriFace Edge handoff

[Owner guides](../user-docs/README.md) · [Instructions](../AGENTS.md) · [Operating procedure](SOP.md) · [Project state](PROJECT_STATE.md)

## Resume from a stable checkout

Start at [the documentation map](README.md). [AGENT_HANDOFF.md](AGENT_HANDOFF.md) preserves earlier milestones. Use [live campaign records](model-neutrality/README.md) for campaign work and the [release index](RELEASES.md) for actual publication. Inspect open issues, feature stacks, evidence and both main and dev before choosing a base. Never include unrelated pending work in a promotion.

| Change | Trace | Guard |
|---|---|---|
| Review and permissions | [React shell](../frontend/src/SentriFaceApp.jsx) → [local API](../src/sentriface/api_server.py) → [engine](../src/sentriface/engine.py) | Server checks identity and role. The operator confirms decisions. |
| Persistence | [SQLite store](../src/sentriface/storage/sqlite_store.py), [domain rules](DOMAIN_MODEL.md) | Journal changes atomically. Rebuild derived views from saved evidence. |
| Restore and upgrades | [Backup service](../src/sentriface/backup_service.py), [pilot guide](PILOT.md) | Preserve originals, edition compatibility, model rights and recovery material. Never test against a live library. |
| Packaging | [Release process](RELEASE_PROCESS.md), [CI routing](ci-efficiency/README.md) | Preserve unsigned pilot limits and separate published downloads from repository branches. |
| Development profiles | [Launchers](../run.sh) → [eligibility](../src/sentriface/development_profile.py) → [licence policy in the API](../src/sentriface/api_server.py) | Source checkout and unenforced licensing only. A verified licence always decides. Never write licence state. [Guide](DEVELOPMENT_MODE.md#civilian-and-defence-development-profiles) |
| Desktop host (opt-in, unreleased) | [Desktop record](desktop/README.md) → [host](../desktop/main.cjs) → [backend](../src/sentriface/desktop_service.py) | Keep sandbox, launch proof and browser default. Integrate on `integration/standalone-desktop`, never directly on dev. `--profile` reuses the #242 eligibility check before any data is opened. |
| Experimental desktop installers | [Packaging](desktop/PACKAGING.md) → [build](../build_release.ps1) `-DesktopExperimental` → [assembly](../scripts/package_desktop_windows.py) → [installer](../installer/SentriFaceEdgeDesktop.iss) → [qualification](../scripts/desktop_installer_qualification.py) | Unsigned, never a release, never uploaded. Own folder, AppId and firewall rules; never touch the browser rule. Installed host takes no argument; service fails closed without both rules. |
| Draft checkpoints | [operator_drafts.py](../src/sentriface/operator_drafts.py), [recovery gate](../frontend/src/components/DraftRecoveryGate.jsx) | Owner from session, capability per entry, encrypted in the library, never evidence. Civilian keeps sealed follow-up boxes. Checkpoints never count as activity. |

Use the [source setup](DEVELOPMENT_MODE.md) and only authorised fixtures. Before new qualification, check the exact revision and exclusions in the existing evidence. Record findings and next steps in the relevant issue.
