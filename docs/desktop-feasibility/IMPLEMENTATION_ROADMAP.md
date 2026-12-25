# D3 and D7 · Product lifecycle and implementation gates

**Decision proposed for the first release.** Open one standard framed window per user/library. Closing the last window exits after safe drain. No invisible tray service. Minimize keeps the application running and eligible for scheduled work. Explain this distinction beside Safety Copy status. Nothing in this research authorizes rollout.

## Proposed process lifecycle

```mermaid
stateDiagram-v2
    [*] --> Activate
    Activate --> FocusExisting: secondary launch
    FocusExisting --> [*]
    Activate --> Starting: elected owner
    Starting --> Locked: child ready and policy verified
    Starting --> Unavailable: readiness failure
    Locked --> Working: authenticated and admitted
    Working --> Locked: lock, suspend or inactivity
    Working --> Recover: renderer lost
    Recover --> Locked: server state reconciled
    Recover --> Unavailable: cannot prove safe state
    Working --> Unavailable: backend or policy lost
    Working --> Drain: close or installer request
    Locked --> Drain: close
    Drain --> Working: cancel before drain
    Drain --> Waiting: active critical work
    Waiting --> Drain: durable outcome confirmed
    Drain --> [*]: workers stopped and lock released
    Unavailable --> [*]: protected exit
```

### Release essentials

- Show immediate local startup feedback in the native frame. No terminal, tabs, URL, developer tools or online fonts. Start as the logged-in user. Show the existing owner/account screen only after authenticated readiness. Keep React layout, keyboard patterns, tokens, attribution and role-aware navigation. Show an edition-appropriate taskbar icon, title and stable app identity. A bounded startup timeout leads to Retry, Close and a redacted support reference. Example copy is “SentriFace could not open the library safely. Your files have been kept.” Never include stack traces, paths or secrets.
- Use Windows minimize, maximize, restore, Snap, Alt+Tab and Alt+F4. Persist non-sensitive bounds in logical units, clamp to visible work area after monitor removal, handle DPI changes, and restore a minimized instance on the active desktop. Ignore command-line URLs and filenames on secondary activation. Focus the current modal or lock screen. During startup coalesce activations. During drain report closing and wait for full exit. Keep the backend lock as final arbiter.
- Test 100/125/150/200% DPI, high contrast, screen reader, reduced motion, keyboard-only focus order, native zoom, long translated text and mixed monitors. Preserve Ctrl+Space Find, Escape and tab/shift-tab focus return after modals and choosers. Respect shortcuts in text fields. Suppress browser navigation, reload and inspector accelerators. A native frame preserves OS accessibility and resizing. Defer custom chrome, tray, printing and dedicated fullscreen. If fullscreen is enabled later require explicit entry, visible escape and reliable restoration. No silent print or unattended exports.
- Verify files, directories, drop areas and nested folders with Unicode, long paths, duplicates, cancellation and invalid types. Prevent dropped URLs from navigating. Preserve bulk progress, cancellation and review. Exercise Blob export, encrypted backup, import, support report, recovery code handling and clipboard policy. Native Save As requires deliberate user choice and clear overwrite handling. Keep mandatory confirmation and Review → Complete Review. Exports are blocked in the lab and must work safely before customer use.
- On idle, lock, sleep or session switch, cover content immediately, cancel view-only work, revoke access through the backend, and protect taskbar previews. On wake check policy, elapsed idle, storage, drive identity and session before showing data. Minimize alone must not log out or authorize extended access. Keep existing manual lock semantics. Test stale session handoff and inactive background polling with a clock-controlled test and an actual unattended session.
- Before close, distinguish unsaved local edits from durable review state. Offer Stay or explicit discard where needed. On confirmed exit stop admission, cancel only cancellable work, wait for durable database/journal writes, backup publication, restore and model activation. Show “Finishing your safety copy” or equivalent with progress. A timeout keeps the user informed and blocks upgrade. Never equate process exit with a committed change. Release session/lease, close the engine and socket, reap helpers and clear private state. During OS shutdown use bounded deferral and durable recovery intent. Test loss of power at each boundary.
- Safety Copy runs while open, including minimized. At startup and resume recheck due work and disconnected media. If overdue at exit offer to finish before quitting and display the last verified coverage. Do not claim a backup happened when the drive is missing or the app was closed. Preserve the existing recovery gate and retention proofs. Revisit a separate scheduled agent only if closed-app coverage becomes a requirement with approved key custody, locking and audit.
- On renderer failure freeze inputs, revoke access and replace the renderer once behind sign-in after checking server health. Restore only confirmed state or explicitly recoverable drafts. On backend death, policy loss or ambiguous restore, hide the UI, discard its credentials and stop. Retry through ordinary startup and recovery checks with a new child and port. No automatic resubmission, fallback to synthetic recognition or browser launch.

## Smallest safe sequence

Planning estimates in focused engineer-weeks for one experienced engineer with Windows lab access, not elapsed commitments. Includes implementation and targeted verification. External review, release queue, owner decisions, redesign, other operating systems and unresolved legacy qualification are excluded.

| Gate | Depends on | Work and primary locations | Estimate | Go only when |
|---|---|---|---:|---|
| W0 · Prove constraints | Separate implementation scope | Use [lab](../../experiments/standalone/) on isolated Windows x64. Inventory binaries, prototype installed-path containment on an authorized disposable host, review redistribution and test an 8 GB station. | 1–2 | Launch, native chooser, second launch, close, reboot and crash evidence. Demonstrated non-loopback denial without breaking loopback or sandbox. Viable patch/source plan. |
| W1 · Production ownership | W0 | New desktop host and child adapter. [ui.py](../../src/sentriface/ui.py), [api_server.py](../../src/sentriface/api_server.py), [runtime_hardening.py](../../src/sentriface/runtime_hardening.py), [os_network_policy.py](../../src/sentriface/os_network_policy.py). | 2–3 | Authenticated startup and request filters, install policy, helper compatibility, no unauthenticated entry, no orphan or blind restart. Backend, browser and security regressions pass. |
| W2 · Operator continuity | W1 | [AuthGate](../../frontend/src/components/AuthGate.jsx), [API client](../../frontend/src/hooks/useApiClient.js), persistence hooks, [useAppData](../../frontend/src/hooks/useAppData.js), recovery and shell events. | 2–4 | Verified drafts, inactivity, role transitions, export, folder upload, lock/wake, accessible focus, blocked external links, no secret residue and durable close. Operator review and graph evidence unchanged. |
| W3 · Offline distribution | W1 and W2 | [Build](../../build_release.ps1), [installer](../../installer/SentriFaceEdge.iss), [policy scripts](../../packaging/windows/), [release scripts](../../scripts/), CI and compliance manifests. | 2–3 | Same-revision paired offline installs, exact new/old file lists, clean standard-user launch, repair/uninstall, firewalls, wrong-edition refusal, recovery and complete notices/source. |
| W4 · Controlled transition | W3 | Extend [installed acceptance](../../scripts/windows_release_acceptance.py), [release procedure](../RELEASE_PROCESS.md), [pilot guide](../PILOT.md) and rollback drill. | 1–2 | Independent review of exact artifacts and limitations, passing field workload and recovery checks, prior configuration preserved, owner-approved private pilot first. Separate customer release decision. |

**Total estimate 8–14 engineer-weeks.** Re-estimate after W0. Linux, macOS, port removal, automatic updates, tray mode, full native controls and signing are outside this sequence. A new schema or material design change needs independent scope.

### Test environments and stop rules

1. Disposable current Windows 11 x64 VM with no dev tools, no reliance on a system webview, firewall active, network disconnected. Repeat on a monitored connected lab network to distinguish lack of internet from actual denial. Test a non-admin operator after admin install, additional user logon, repair, missing policy, blocked executable, missing profile space and different installation directories. Reject surprise traffic, exposed URLs, console flashes, fallback server access, silent data loss or stale grants.
2. Physical 8 GB x64 field-class machine, integrated graphics, mixed DPI monitors and removable recovery drive. Run paired browser/desktop trials on the same fixture and power profile. Measure true reboot cold, warm, fresh and existing profile distributions. Capture per-process CPU, private working set, commit, paging, disk peak, UI stalls, cancellation and clean exit during representative imports, gallery reads and backup. Agree workload and acceptable regression envelope before trial. Stop for memory exhaustion, sustained paging that obstructs review, unresponsive cancellation or recovery failure. No arbitrary performance SLA is asserted.
3. Separate disposable same-edition upgrade and restore copies, legacy configurable → Flex, Edge protection and Flex change/return, wrong edition and downgrade, licence refusal, recovery-kit fresh directory, interrupted restore, failed patch and offline patch rehearsal. Never use a live library. Any claims about real recognition require separately authorized files and testing. Current [#214](https://github.com/suraj-singh12/sentri-face-edge/issues/214) exclusions stand for their scope. A second host is not a prerequisite.
4. Keep cross-platform backend CI and browser smoke on the original UI. Run shell automation separately on Windows and Linux with sandbox enabled. Add macOS arm64 development smoke when available. Release checks must test the actual installed bytes without QA scripts, debugger switches or relaxed policy.

### Rollback and choice reversal

Keep browser development unchanged throughout. Start from reviewed dev work in subsequent authorized issues. Ship no dual public control surfaces. Until approved, withhold the desktop package and keep the prior qualified distribution unchanged. During a pilot preserve pre-upgrade Safety Copy and original assets, record the last durable operation, stop distribution on failure and retain newer work. Use a same-edition, same-or-higher version forward repair with the previously qualified behavior, compatible schema, validated policy and fresh manifests. Never bypass downgrade protection, restore over newer work automatically or promote the historical private pilot to customer slots.

Abandon Electron for direct WebView2 only if Electron-specific egress, memory, policy, sandbox, dependency licensing or patch cadence cannot be resolved economically **and** the alternative passes identical gates. A port ban calls for the streamed IPC design regardless of window host. Failed data recovery, model protection, human confirmation or legal distribution blocks every host. If neither qualifies, keep the existing product and revisit the constraint.
