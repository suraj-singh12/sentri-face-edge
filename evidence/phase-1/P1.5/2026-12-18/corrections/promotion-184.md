# Phase 1 promotion checkpoint · 18 December 2026

[Correction #184](https://github.com/suraj-singh12/sentri-face-edge/pull/184) passed nine applicable checks on 0ed4fbc8f7b108c62e0f3650791a6ace5ccf000a. The owner approved integration and conditional promotion. The approved tree 6d5a023d6b5cb71b6fabecc7045a8fe699b03821 matches the reviewed head, integration preview 57344a21e3a64f1f7c4d4965966fc864bda1b913, landed dev ec0dd186d381d2fcf38b0b8ae96d8423c0b425a6 and promotion preview da55e3ee36e868eda34d9526836e95cc6f95449b against main 41198707d80dd9c66609b264a49402e012b10446. Version-only 3.1.0 tree simulation yields 10bc40960c5d69bfd7e19b16ef267a8b3484b3b5.

Both [rollback](https://github.com/suraj-singh12/sentri-face-edge/pull/183#discussion_r4977370315) and [crop](https://github.com/suraj-singh12/sentri-face-edge/pull/183#discussion_r4977370773) threads were resolved. Windows source regressions passed for retained files, incompatible library refusal, compatible rollback, dynamic and fixed crop axes and the authorized pair setup and activation. Review found no further issues. Carry forward [prior acceptance](accepted.md) and [pilot gates](../landing.md).

## First attempts

- [Landed dev](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50292027404) failed. Browser smoke passed 150 of 151. After Escape dismissed Discard Event, More review actions failed the focus assertion in test_issue122_faces_step_follows_r4_states. This repeats the earlier landed symptom. Cause unconfirmed.
- [Promotion](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/50295253770) failed despite passing browser smoke and Commercial packaging. Both runs reported macOS hosted runner acquisition failure and capacity constraints. Check each run separately before promotion.
- Branded GET checks with curl returned HTTP 200 holding text at root, verify-checksum and both SHA256SUMS.txt slots. Verification mode remains pending. Keep customer access disabled.

Retry affected jobs, verify both runs, then squash through #183 and verify the approved tree and main checks. Formal private draft, installed acceptance, publication and customer access remain pending.
