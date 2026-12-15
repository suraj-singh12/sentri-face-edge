# N45 landed qualification and acceptance · 2026-12-15

[Issue #156](https://github.com/suraj-singh12/sentri-face-edge/issues/156) · [PR #158](https://github.com/suraj-singh12/sentri-face-edge/pull/158) · [PR acceptance evidence](https://github.com/suraj-singh12/sentri-face-edge/blob/28b57cc7953c34359b6d11e51a0b7d06fa422b1f/evidence/phase-1/P1.0b/N45/2026-12-15/hosted-pr-acceptance.md)

The owner-authorized PR merge landed `0f9483db5dec6a110aacc54a2522e1348bb0a7aa` on dev. Its first parent is the reviewed base `8dcdc817c12b8453e0a162fb95c99a6e61fa797f` and its second parent is the exact source `802a41f66963c3eefa8f2a3d55a8acd84934302d`. Git tree `9f792ceb09594f5edfb2b198d9b94190ee7f7495` matches both the exact PR source and the hosted synthetic merge `8ae9c077200c50802e249b6cd71694ffcdb1eac3`.

The automatic push event on dev selected the landed SHA as the candidate, with lane full, mode dual, rehearsal false and formal false. The existing landed-reuse step skipped. Scope succeeded and Windows qualification used a fresh Commercial producer. The public route retains its existing exact installer, native and populated lifecycle gates and its Research acquisition prohibition. This is engineering qualification.

## Actual push jobs

[49531133391](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391) push, attempt 1, completed/success. SHA `0f9483db5dec6a110aacc54a2522e1348bb0a7aa`.

| Job | Conclusion | Runner-minutes |
|---|---|---:|
| [packaging-scope](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391/job/152495424222) | success | 0.43 |
| [commercial-candidate](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391/job/152495712707) | success | 51.17 |
| [lint-and-browser-smoke](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391/job/152495712725) | success | 17.80 |
| [backend (macos-latest)](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391/job/152495712734) | success | 6.22 |
| [frontend](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391/job/152495712737) | success | 0.80 |
| [backend (windows-latest)](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391/job/152495712781) | success | 17.37 |
| [backend (ubuntu-latest)](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391/job/152495712900) | success | 6.13 |
| [formal-commercial-release](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391/job/152506232473) | skipped | 0.00 |
| [windows-package](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391/job/152526812950) | success | 0.03 |

Elapsed: 51m48s. Total observed runner-minutes: 99.95.
[SentriFaceEdge-Windows-x64-Commercial-unsigned-engineering-candidate](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49531133391/artifacts/16878469335) 63132164 bytes, digest `sha256:a3d2a047cc02dc665ced98de071dad285865d81bd7749c6ca113f7a707299130`, expires `2026-12-22T12:28:58Z`.

The hosted logs show 1,648 Linux, 1,616 macOS and 1,623 Windows backend tests passing, with 168 passing subtests each. 263 frontend tests and the generated-assets check passed. Chromium passed 146. The Commercial job's locked Windows suite passed 1,623 tests with 168 passing subtests, and its populated installer lifecycle passed. GitHub lists a new archive ID and digest for the landed producer; it is not the PR archive. The package job and final Windows gate succeeded on attempt 1. The formal release job skipped.

## N45 acceptance

The original audit on `41198707d80dd9c66609b264a49402e012b10446` describes absent ordinary dev scheduling and warns against copying the historical trust boundary. The [N45 row](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/evidence/phase-1/original-audit/4119870/SENTRIFACE_MODEL_NEUTRALITY_FINDINGS.csv#L46) and [report section](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/evidence/phase-1/original-audit/4119870/SENTRIFACE_MODEL_NEUTRALITY_AUDIT.md#L596) were checked against cited source and coverage. #157's initial dev landing had no ordinary run. #158's exact head had ordinary PR CI and no topic push run. The exact landed SHA had successful automatic dev push CI. Evidence-only append revisions returned zero workflow runs and original ZIP and extracted files retain their original blob bytes.

The scoped local suite and workflow matrix exercised dev docs, mixed/unknown changes, path creation/deletion/type changes, invalid comparisons, both label scopes, checkout and parent verification, distinct trees, forks, merge queue, old integration, main, formal releases, exact artifact checks, approval-register protection and the public acquisition guard. No additional labeled, docs-only, merge-queue or formal release events were dispatched for this change. Hosted qualification covers the applicable full PR and push routes. The exact same-repository and same-tree label handoff is a local fixture result. The unlabelled standalone workflow skipped on the observed PR revisions.

Per accepted revision there was one public Commercial producer. Earlier review corrections caused five aborted attempts, which combined used 15m36s of public Windows producer time and produced no qualified installer artifact. No landed-reuse savings are claimed. Dev's effective rules remained empty and protection was disabled at inspection. A later reuse change would require verified enforcement, owner-only merge authority, trusted first-attempt producer and exact artifact lineage with an approved Windows environment. The historical integration policy and one-shot guard were retained. Main still points to `41198707d80dd9c66609b264a49402e012b10446`; release-3.0.0 points to `461759dbd62420e599a00ce7f2e028488594ec3f`.

## Handoff

#156 can close based on exact reviewed and landed hosted pass results. #155 stays open for P1.1. #150 independently closed for the unsigned Commercial pilot. Its [published reference metadata](https://github.com/suraj-singh12/sentri-face-edge/blob/5140d2d1a46530146f545baba982ac89464354bc/evidence/baseline-v3.0.0/2026-12-15/public-reference.md) links the accepted installer, manifest, VM and dual-public evidence. Next, record the controlled installed comparison setup and agree parity fixtures, permissions, numerical tolerances and performance budgets. Incorporate the [owner's new documentation gate](https://github.com/suraj-singh12/sentri-face-edge/issues/155#issuecomment-7732366107) in the next reviewed campaign PR. Application and release gate work remains in its approved milestones.
