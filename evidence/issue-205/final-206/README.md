# Issue #205 final exact-tree Windows qualification (PR #206)

Public-safe evidence for [PR #206](https://github.com/suraj-singh12/sentri-face-edge/pull/206) / [issue #205](https://github.com/suraj-singh12/sentri-face-edge/issues/205).

| Item | Value |
| --- | --- |
| Source revision (both editions) | `faf6488f8205a9b4a88fb8b678a0388843ae1da3` (tree `fed1ab5d39164b91845e9a8f8f7a3971bf9b95e8`) |
| Base `dev` | `11e534b21c02eb6394514c533ff8a736906692c4` (after #210, #203, #204) |
| Host | One disposable Windows Server 2022 VM, firewall profiles enabled, offline loopback only |
| Version | 2.0.0 unsigned Commercial BYOM, no recognition weights shipped |
| Edge installer | `SentriFaceEdge-2.0.0-x64.exe` SHA-256 `410714590842bee69deeac24f9501f9dee932c431751980dc7796902e305fe11` |
| Flex installer | `SentriFaceEdgeFlex-2.0.0-x64.exe` SHA-256 `783f43add3da7f83c685797af84b7e5a937f63f8ffb6fb0032de29d043aef073` |
| Installed Edge app | `SentriFaceEdge.exe` SHA-256 `629cb60cb6eb67430584e3537a3f3455875fe683c67a0eaf4e8327bdbc2c7c95` |
| Installed Flex app | `SentriFaceEdge.exe` SHA-256 `e2074c9f92c5aacd261f57d0a90b03825c51f85e0077f91dab6250f3974e8908` |
| LGPL companion | Edge `255abfdbe64b22dba9217bedab055d1baafe4fa98cdbe438d5a600befa1c9e8e`; Flex in `flex/SHA256SUMS.txt` |

## Results

| Check | Edge | Flex | Log |
| --- | --- | --- | --- |
| Clean install, payload inspection, uninstall/reinstall | PASS | PASS | `*/lifecycle.log`, `*/installed-inspection.json`, `*/installer-lifecycle-rehearsal.json` |
| Installed keyboard flow: setup, invalid activation and retry, mandatory declaration + confirmation, ready Settings, compact layout | PASS | PASS | `*/browser.log` |
| Edge: different files refused, renamed originals repair, no replacement/rollback | PASS | n/a | `edge/installed.log`, `edge/browser.log` |
| Flex: authorized replacement and confirmed Switch back | n/a | PASS | `flex/installed.log`, `flex/browser.log` |
| Activation, restart, same-version repair, populated reinstall | PASS | PASS | `*/installed.log` |
| Pre-activation restore; fresh-directory import, restore, repair, restart | PASS | PASS | `*/installed.log` |
| Compatible (unmarked) library upgrade keeps replacement rights | n/a | PASS | `flex/installed.log` |
| Prior-version registry fixture upgrade | PASS | PASS | `*/installed.log` |
| Opposite-edition installer refused before changes | PASS | PASS | `*/installed.log` |
| Cross-edition library reopen refused, own library reconnects, policy preserved | PASS | PASS | `*/reopen.log` |
| Missing encrypted protection record refuses startup | PASS | PASS | `*/damaged.log` |
| Native sessions in installed bundles | PASS | PASS | `*/sessions.log` |
| Recognition parity (identical detection and 512-d embedding hash) | PASS | PASS | `parity.log` |
| Offline formal-rehearsal assembly, archive inventory readback | PASS | PASS | `*/assembly.log`, `archive.log` |
| Simulated download slots serve Edge only | PASS | excluded | `routes.log`, `worker.log` |
| Source checks: frontend 267/267, focused backend/release/packaging 681 passed 16 skipped 88 subtests, edition browser 2 passed 1 skipped, Worker 7/7 | PASS | PASS | `frontend.log`, `focused.log`, `edition-source.log`, `worker.log` |

Screenshots in `installed-screens/` come from the installed executables built above: setup, confirmation, ready Settings, Edge protected repair, Flex replacement, Flex Switch back, compact layouts and Backups & restore with a verified encrypted backup (`*-recovery.png`, produced by `../recovery_shot.py`). The installed run driver is `installed`.

## Not performed (release-only, carried forward)

- Genuine pilot upgrade: the published 3.1.0 pilot is newer than this 2.0.0 development build; registry-fixture upgrade only.
- Second-host restore: one Windows host available; recovery used a fresh data directory on the same host.
- Licensed in-app matching and operator finalization: no authorized licensed photo input; synthetic graphs only.
- Signed paired formal release, private archive readback and controlled Cloudflare verification: release-only gates, not executed.
