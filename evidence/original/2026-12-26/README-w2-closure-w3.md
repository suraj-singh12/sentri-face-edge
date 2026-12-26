# W2 closure and W3 experimental packaging · 26 December 2026 (#236, #248-#251)

Sanitized outputs of hosted runs. Synthetic images, generated credentials, disposable libraries.
No installer, executable, archive or credential is stored here. Installers were built and discarded on the runners.

| Folder | Run | Revision | Content |
|---|---|---|---|
| `windows-2e10cc86`, `ubuntu-22.04-2e10cc86`, `ubuntu-24.04-2e10cc86`, `macos-2e10cc86`, `idle-windows-2e10cc86` | [51931338069](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51931338069) | `2e10cc86` | W2 timing correction. Windows 41/42 (busy-close assertion), Ubuntu 42/42 twice, macOS 40/40, idle 4/4 |
| `windows-531efd7d`, `ubuntu-22.04-531efd7d`, `ubuntu-24.04-531efd7d` | [51933137802](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51933137802) | `531efd7d` | First W3 head. 42/42 each. macOS never got a runner |
| `windows-8242db3a`, `ubuntu-22.04-8242db3a`, `ubuntu-24.04-8242db3a`, `macos-8242db3a` | [51935124766](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51935124766) | `8242db3a` | PR #240 head for W2 closure. 42/42, 42/42, 42/42, 40/40 (macOS attempt 2) |
| `w3-packaging-531efd7d-edge`, `w3-packaging-531efd7d-flex` | [51933137890](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51933137890) | `531efd7d` | Experimental installer build records, hashes, inspection, Inno logs, qualification JSON and screenshots. 65/71 each; the six misses were harness defects corrected in `58e4cc60` |

Later runs are added beside these. `SHA256SUMS-w2-closure-w3` lists every file added here.

| `w3-packaging-58e4cc60-edge`, `w3-packaging-58e4cc60-flex` | [51940050947](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51940050947) | `58e4cc60` | 68/71 each. Licence screen not reached: the harness click on Create account missed a button below the visible window |
| `SentriFace-Desktop-W2-Closure-W3.html` | — | `8242db3a`, `58e4cc60` | Offline report with embedded screenshots |
