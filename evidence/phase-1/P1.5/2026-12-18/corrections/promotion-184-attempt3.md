# Phase 1 promotion · third attempts · 18 December 2026

At 14:53 UTC the separate GitHub Actions runs for ec0dd186d381d2fcf38b0b8ae96d8423c0b425a6 gave different results.

- [Landed dev attempt 3](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50292027404/attempts/3) succeeded, including [macOS](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50292027404/job/155209421468). Preserve all successful checks.
- [Promotion attempt 3](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50295253770/attempts/3) failed. GitHub could not allocate a hosted runner for [macOS](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50295253770/job/155209657366) and reported arm64 capacity constraints and internal error db6ee9bb-9ea9-4129-9641-80cfa195dfea. The combined commit summary counts the successful dev job. Promotion remains blocked. Retries stopped per owner instruction.

The [approved tree and merge preview](promotion-184.md) still match. Preserve the [intermittent focus finding and browser passes](promotion-184-retry.md) and [release preflight](preview-310.md). Main remains 41198707d80dd9c66609b264a49402e012b10446.
