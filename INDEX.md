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
