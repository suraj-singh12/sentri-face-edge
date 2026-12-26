# Phase 2 engineering closure and photographic readiness · 26 December 2026

**A · Continue independent qualification.** [Standalone offline report](SentriFace-Phase2-Engineering-Closure.html) · [Aggregate record](summary.json) · [Report renderer](render.py) · [Checksums](SHA256SUMS)

Research branch `feature/issue-200-hosted-qualification` (draft #244), continuing the
[hosted qualification archive](../2026-12-26-hosted-qualification/README.md) at
004d1e8a4a0db1bc801525b3a514643e0bb74aec. This archive adds records only. Earlier
directories are unchanged.

## Final consolidated matrix

[Run 51880615247](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51880615247)
tested 66d978ffa35f788e80082d692979389ae5f15e7a in the workflow's full scope on
`ubuntu-24.04`, `macos-15` (ARM64) and `windows-2025`, each as one job.

| Host | Result | Passed | Skipped | Other |
|---|---|---:|---:|---|
| Linux x64 | PASS | 1,977 | 232 | Node 263/263; rebuilt UI bundle equals committed assets |
| macOS 15 ARM64 | PASS | 1,805 | 264 | |
| Windows x64 | PASS | 1,818 | 258 | Includes four cases on the dev comparison tree |

The earlier [run 51877355204](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51877355204)
on cefcc29e7478362adf881f015a999226529834a7 also passed on all hosts, with one fewer
case per host. Later research-branch commits change documentation only. Passed counts
do not overlap between lanes. Skipped counts include opt-in browser cases that the
browser lane then ran. `summary.json` records per-host lanes, platform versions and the
aggregate artifact digests. The artifacts themselves expire on 9 January 2027 UTC.

The full scope now runs the complete default pytest collection instead of selected
modules, and adds to Windows the original-byte checkout comparison and both Edge
legacy batches. The `[focused]`, `[edge-batch]` and `[windows-pins]` prefixes keep
their subsets; `[focused]` also runs the new reset regression. A future full verification uses a regular commit that touches
the hosted driver, a Phase 2 test or the workflow itself.

## Findings

- **P2Q-19 · #177, fixed in cefcc29e.** The Phase 2 reset change on the candidate line
  reworded the default source-development refusal and broke an existing Linux test.
  Restored the original message, gave the Phase 2 path its own and added regression tests.
- **P2Q-20 · #212, fixed in b394bf02.** The baseline verifier accepted a copy of the
  tracked development record `models/model-usage.json` as the operator declaration.
  It now refuses that record.

## Readiness records

The [photographic readiness record](https://github.com/suraj-singh12/sentri-face-edge/blob/f5903d00fe630e5368e7992d4c19c1df3e2a09fb/docs/model-neutrality/PHOTOGRAPHIC_READINESS.md)
covers cohort recovery, the acquisition shortlist, the InsightFace checklist and the
private evaluation procedure. The [recognition-policy package](https://github.com/suraj-singh12/sentri-face-edge/blob/f5903d00fe630e5368e7992d4c19c1df3e2a09fb/docs/model-neutrality/RECOGNITION_POLICY.md)
is the owner decision proposal. Neither changes product behavior.

## Reproduce

Regenerate the report from the archived record, then verify the bytes:

```sh
python render.py summary.json > /tmp/report.html
cmp /tmp/report.html SentriFace-Phase2-Engineering-Closure.html
sha256sum -c SHA256SUMS
```

Rerun the matrix with the commands in the [hosted qualification README](../2026-12-26-hosted-qualification/README.md#how-to-reproduce-the-hosted-checks)
at the tested revision. Do not rerun to refresh dates.

## Not covered

No photographs, real model weights, identities or private declarations were used. These
are synthetic engineering results. They do not establish recognition accuracy,
photographic or commercial qualification, physical Apple silicon acceptance (#200) or a
model-backed Windows owner workflow.
