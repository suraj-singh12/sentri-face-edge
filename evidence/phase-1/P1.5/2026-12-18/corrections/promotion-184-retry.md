# Phase 1 promotion · second attempts · 18 December 2026

The [original checkpoint](promotion-184.md) still identifies the landed revision and promotion preview. Both workflows report Failure on attempt 2. The shared commit summary classifies cancelled jobs as skipped. The individual workflow results govern promotion.

| Run | Browser smoke | Hosted macOS backend |
| --- | --- | --- |
| [Landed dev](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50292027404/attempts/2) | [151 passed on retry](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50292027404/job/155177739932) | [Runner unavailable](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50292027404/job/155177740747) |
| [Promotion](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50295253770/attempts/2) | [151 passed, reused](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50295253770/job/155177778134) | [Runner unavailable](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50295253770/job/155177709549) |

GitHub reported macOS arm64 capacity constraints and repeated hosted runner acquisition failure. Retry the two macOS jobs before promotion. The earlier focus failure remains unexplained. After the guest restart all three firewall profiles required re-enabling. ActiveStore confirmed all enabled and the installed executable's outbound block applied to every profile. Recheck before installed testing.
