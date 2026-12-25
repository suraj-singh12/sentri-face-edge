# Experimental handoff · 25 December 2026 UTC

> **W0 continuation** • See the [current qualification record](w0/README.md), [offline W0 report](w0/SentriFace-Desktop-W0-Qualification.html) and [updated handoff](w0/HANDOFF.md). The original feasibility assessment below is historical.

**Status B.** One-agent feasibility pass complete. The decision is a recommendation, with no authority to integrate, publish or alter product behavior. This file is the experimental tracker. The [product tracker](../PROJECT_STATE.md), campaign, owner guides, installer and release procedures remain unchanged because no shipping contract changed.

| Checkpoint | Evidence and remaining question |
|---|---|
| D0 | [Current source](CURRENT_ARCHITECTURE.md) reconciled to GitHub main `cf8aec1ba137341b304b7fa53b152ae52c637d8f` and dev `c00984fead5d4dbcacf1b29b383813fab08b44bc`. Identical trees, different ancestry. PR #234 landed after #226. #214 is separate. |
| D1–D4 | [Decision](TECHNOLOGY_DECISION.md), [boundaries](SECURITY_AND_IPC.md), [lifecycle](IMPLEMENTATION_ROADMAP.md), [distribution](PACKAGING_AND_DISTRIBUTION.md). Electron leads for private runtime ownership and cross-platform parity. Windows containment and ongoing source delivery are decisive. |
| D5–D6 | [Prototype commit](https://github.com/suraj-singh12/sentri-face-edge/commit/e241b8aa94ca84811749e661beaf49503a42ba5d), [commands and tests](PROTOTYPE_RESULTS.md), [raw pairs](evidence/pairs.jsonl), [picker](evidence/gtk.jsonl), [synthetic window](evidence/synthetic.png). Measured source workflows only. No production admission, performance or legal qualification. |
| D7 | [Owner report](SentriFace-Standalone-Feasibility.html), [W0–W4](IMPLEMENTATION_ROADMAP.md#smallest-safe-sequence). Follow-up requires its own scope. No Phase 2, release or Live work. |

## Resume checklist

- [ ] Read [AGENTS](../../AGENTS.md), [stable handoff](../HANDOFF.md), [state](../PROJECT_STATE.md), [SOP](../SOP.md) and [release index](../RELEASES.md). Refresh main, dev, issues, checks and the exact review baseline. Review agent instructions and applicable current evidence. Do not merge this research branch.
- [ ] If implementation is authorized, the owner and desktop engineer should scope a new W0 issue on current dev. Reuse the experimental adapter as a reference only. Keep release approval and actual integration independent.
- [ ] Windows engineer first runs [the Windows commands](PROTOTYPE_RESULTS.md#windows-x64-validation-commands--prepared-only) on an isolated Windows 11 x64 standard-user test profile. Record exact runtime, OS build, file chooser and cancellation, launch, secondary activation, shutdown, login after restart and worker cleanup. Require a genuine dedicated window without loosening sandbox or existing gates.
- [ ] Desktop and security engineers inventory every executable and helper, validate permitted loopback plus blocked non-loopback with effective OS policy, inspect crash/profile residues, and time the physical 8 GB trial. Test background polling during inactivity. Stop if protection or continuity cannot be demonstrated.
- [ ] Release engineer and rights reviewer reconcile Electron runtime, Chromium, Node and FFmpeg sources, notices and replacement rights. Establish a patch rehearsal before committing to the host. Determine whether native fallback removes any actual blocker.
- [ ] Before rollout, document browser-only draft continuity, real export and recovery behavior, both edition receipts and operator acceptance. No owner decision or Windows result is inferred from the Linux prototype.

## Branch and CI handling

The requested [experiment branch](https://github.com/suraj-singh12/sentri-face-edge/tree/experiment/standalone-desktop-feasibility) starts on main. [ci.yml](../../.github/workflows/ci.yml) excludes its topic push but includes PRs targeting dev without a draft exclusion. [ci_plan.py](../../scripts/ci_plan.py) treats the experimental launcher paths and HTML as unknown. Reproducing the planner on the dev-to-experiment tree delta gives `('full', 'dual', False)`. The ordinary commercial-candidate job would build Windows artifacts. [PR validation](../../.github/workflows/pr-release-validation.yml) is label-driven and [release candidates](../../.github/workflows/release-candidates.yml) dispatch manually. No labels, workflow edits or packaging requests. Per the assignment the branch is the review surface and no PR should be opened for this diff while that route applies.

```bash
git fetch --no-tags origin dev
python - <<'PY'
import subprocess
from scripts.ci_plan import DEV, plan
def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()
base = git("rev-parse", "FETCH_HEAD")
print(plan(git("diff", "--name-only", base, "HEAD").splitlines(), DEV, base, "pull_request"))
PY
```

Review the exact branch with `git diff cf8aec1ba137341b304b7fa53b152ae52c637d8f HEAD`. If using an exported series, apply it in a clean new checkout at that base with `git switch -c experiment/standalone-desktop-feasibility cf8aec1ba137341b304b7fa53b152ae52c637d8f` then `git am /path/to/SentriFace-Standalone-Feasibility.patch`. Check for an existing local and remote branch first. Never overwrite it. A mail patch can produce different commit IDs.

## Proposed draft PR description · base dev

**[Experimental · do not merge] Evaluate standalone SentriFace Edge on Windows**

This research branch compares five hosts and tests one synthetic Electron window around the unchanged React build and Python service. It recommends a controlled Windows feasibility gate, with direct WebView2 as fallback. No production migration or integration is approved.

- Read the [decision and evidence](README.md) and download the [offline report](SentriFace-Standalone-Feasibility.html).
- Linux Xvfb trials exercised startup, real authentication, restart, synthetic upload, secondary launch, navigation restrictions and close. Focused backend, frontend and lab tests passed. Residual defunct process entries and native chooser automation limits are recorded.
- Windows, macOS, OS-level traffic, offline installers, production licences, model activation, field memory and recovery under failure remain unqualified. Do not ship the lab or its automation.
- Only the experimental source and records change. No release, campaign, algorithm, workflow or customer-state changes. Review only. No merge, promotion, packaging or publication request.

## Record validation

- All eight Markdown records passed the repository's local link and heading validation with cmarkgfm. All four diagrams rendered with Mermaid 11.17.2.
- The HTML report rendered from its saved bytes in an offline Chromium context at 390, 800 and 1350 pixels. The embedded screenshot decoded, the navigation anchors resolved and no network request occurred. The managed browser blocked direct file-scheme navigation by policy, so double-click launch in a customer browser remains unverified.
- Compare the final diff to the stable parent. Only `docs/desktop-feasibility/` and `experiments/standalone/` belong to this investigation. No product dependency, workflow or customer material is part of the branch.
