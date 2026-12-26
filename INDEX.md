# Standalone desktop evidence (#236) · do not merge

Sanitized, public-safe outputs of the opt-in desktop acceptance for [#236](https://github.com/suraj-singh12/sentri-face-edge/issues/236), [#237](https://github.com/suraj-singh12/sentri-face-edge/issues/237), [#239](https://github.com/suraj-singh12/sentri-face-edge/issues/239) and [#238](https://github.com/suraj-singh12/sentri-face-edge/issues/238). This branch has no product history and must never be merged into a product branch.

| Item | Value |
|---|---|
| Candidate | `9dabb710` on `feature/236-standalone-desktop` |
| Runs | [51826883617](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51826883617) Windows Server, Ubuntu 22.04, Ubuntu 24.04 · [51827822249](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51827822249) macOS arm64 |
| Producer | `scripts/desktop_acceptance.py` at the candidate, from the `desktop-<runner>-1` artifacts |
| Inputs | Synthetic recognition, a generated image, a generated password and a random draft canary. No customer data, model files, licences or real photographs |
| Contents | `summary.json` checks and statistics, `records.jsonl` per launch, PNG captures of the synthetic interface, the offline HTML report. The password never appears. The canary appears only as text typed into the synthetic Event field in two captures |
| Integrity | `evidence/original/2026-12-25/SHA256SUMS` |

Interpretation lives in the product records: [acceptance](https://github.com/suraj-singh12/sentri-face-edge/blob/feature/236-standalone-desktop/docs/desktop/ACCEPTANCE.md) and [findings](https://github.com/suraj-singh12/sentri-face-edge/blob/feature/236-standalone-desktop/docs/desktop/FINDINGS.md). Hosted-runner results are not Windows 11, physical-hardware or disconnected-machine acceptance.

## 26 December 2026 · W2 completion after the #242 merge

`evidence/original/2026-12-26/`, sums in `SHA256SUMS`. Product code is identical across these revisions; later commits changed only the acceptance harness.

| Folder | Revision and run | Result |
|---|---|---|
| `windows-19223254` | `19223254`, [51903734925](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51903734925) | 41 of 41 checks, 10 of 10 cycles |
| `windows-13c27dda-push`, `windows-13c27dda-retry` | `13c27dda`, [51904356633](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51904356633) and [51905119297](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51905119297) | 39 of 41. The OS file dialog did not appear within the 10-second automation window, so both chooser checks failed. Everything else passed |
| `ubuntu-22.04-13c27dda`, `ubuntu-24.04-13c27dda` | `13c27dda`, [51904356633](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51904356633) | 41 of 41 each |
| `macos-13c27dda` | `13c27dda`, [51905119297](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51905119297) | 38 of 39 (no chooser automation). The backup export journey timed out opening the backup row menu |
| `idle-windows-bd55b7da` | `bd55b7da`, [51900372654](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51900372654) | Signed in at 28 min, locked at 30.2 min, all 138 requests automatic |
| `idle-windows-79846098` | `79846098`, [51896252340](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51896252340) | Locked at 30.2 min. One checkpoint counted as activity, fixed in `606cd465` |
| `SentriFace-Desktop-W2-Completion.html` | Generated from the folders above | Offline supplementary report |
