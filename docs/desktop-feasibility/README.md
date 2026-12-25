# SentriFace Edge · Standalone desktop feasibility

> **W0 continuation** • See the [current qualification record](w0/README.md), [offline W0 report](w0/SentriFace-Desktop-W0-Qualification.html) and [updated handoff](w0/HANDOFF.md). The original feasibility assessment below is historical.

**B — Promising, subject to specific platform validation.** Adopt a small, sandboxed Electron shell for a controlled Windows trial. Keep the React UI, compiled Python service and installer. The fallback is a direct Windows WebView2 host with a private Fixed Version runtime. This branch is research only. No integration, release, licence change or deployment is approved.

[Open the offline owner report](SentriFace-Standalone-Feasibility.html) · [Linux measurements](PROTOTYPE_RESULTS.md) · [Next steps](HANDOFF.md)

The existing product is close to a desktop application. The shortcut starts the local service but does not supply a dedicated window. A new host can own that window and process lifetime without changing the recognition engine, binding, data format or operator decisions. The unresolved work is protecting the entire application on Windows and preserving browser-held drafts.

```mermaid
flowchart LR
  I[One offline Setup] --> S[Start or desktop shortcut]
  S --> H[Electron main process]
  H --> W[Native frame with sandboxed React]
  H <-->|private startup and close pipes| P[Compiled Python service]
  W <-->|controlled same-origin HTTP| P
  P --> A[Sessions, roles, licence and model policy]
  A --> R[CPU comparison and human review]
  A --> D[(Existing encrypted library)]
  D --> B[Verified recovery copies]
```

## Owner decisions

| Question | Recommendation |
|---|---|
| 1–2 · Feasibility and architecture | Yes. Bundle the engine, control its requests and supervise one Python child. No customer-managed server. |
| 3–4 · pywebview or Tauri | Neither leads. pywebview needs platform-specific controls. Tauri adds Rust and different web engines. Electron gives Chromium parity and private, known executable paths. Reconsider native if Windows constraints dominate. |
| 5–6 · Reuse and browser removal | Keep React, endpoints, engine, database, authentication, licensing, recovery and release foundations. Remove the external browser from normal customer use. Retain browser-based source development. |
| 7 · Port | Technically removable. Initially use an ephemeral, tightly authenticated loopback listener. A strict no-listener site requires a separate streamed IPC stage. |
| 8–9 · Offline and dependencies | Yes by design. Ship the host, Chromium/Node runtime, frozen Python stack, static UI, policies, notices and required redistributables. Bring the offline licence and authorized model pair separately. |
| 10–12 · Change and risk | Customers get one window, reliable focus and explicit close. Engineers own engine updates, extra process containment, safe exports, draft continuity, lock behavior and new CI and installer coverage. |
| 13 · Editions | Share the host. Preserve protected Edge and private configurable Flex builds, admission, backup and separate qualification. |
| 14 · Portability | Linux x64 source GUI demonstrated. macOS arm64 development is plausible. Both require platform-specific licensing, offline and installer work. No Intel commitment. |
| 15 · Commercial | Unsigned Windows remains possible. Verify exact runtime rights, third-party notices, FFmpeg and corresponding-source obligations and maintain a disconnected patch path. |
| 16–18 · Uncertainty, sequence and reversal | Start with W0 Windows containment, file handling, 8 GB profiling and licensing review. Follow with ownership, continuity, paired packaging and restricted pilot. Switch to native only if it resolves a demonstrated limitation. |

## Evidence map

| Record | Use |
|---|---|
| [D0 · Current architecture](CURRENT_ARCHITECTURE.md) | Trace the latest verified source, installer, storage, auth and recovery. |
| [D1 · Technology decision](TECHNOLOGY_DECISION.md) | Recalculate the weighted comparison and review upstream sources. |
| [D2 · Security and IPC](SECURITY_AND_IPC.md) | Review trust boundaries, threats, transport and future Live constraints. |
| [D3/D7 · Lifecycle and roadmap](IMPLEMENTATION_ROADMAP.md) | Set product behavior, gates, estimates and rollback strategy. |
| [D4 · Packaging and distribution](PACKAGING_AND_DISTRIBUTION.md) | Review measured archive sizes, policy, licensing, CI and editions. |
| [D5/D6 · Prototype results](PROTOTYPE_RESULTS.md) | Reproduce source trials and Windows validation. |
| [Handoff](HANDOFF.md) | Resume checklist, dated evidence and draft PR text. |

[Experimental source](../../experiments/standalone/) · [Current product tracker](../PROJECT_STATE.md) · [Release authority](../RELEASES.md)
