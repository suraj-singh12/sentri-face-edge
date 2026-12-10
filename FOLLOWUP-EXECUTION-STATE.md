# M8 follow-up execution ledger (#115 integration, A10–A14, B1, B2)

Branch `feature/issue-6-m8-integrated-acceptance` (PR #120), starting head
`46c4cae826296e32894f6b3d48fa56e2dedb0ddb`. Design authority: frozen r4
`8bd4c8bc…` prototype. Coverage inventory: the reconstructed 92-group register
in `qa-evidence/m8/operation-register.md`. The original 152-operation register
is unavailable and is not claimed.

| Requirement | Implementation | Commit | Verification | Evidence | Outstanding limitation |
|---|---|---|---|---|---|
| Stage 1: integrate #115 | `--no-ff` merge of `64ef1b7`. M8 admission, tokens and held directory carry #115 staging, no-clobber publication, read-back proof, anchors and owned-only deletion. Single lock order. Code kept on drive change. r4 UI carries recoverability, background check and Show recovery code. | integration merge (see `git log --merges`) | Focused backend 192 passed / 1 skipped; frontend 255/255; Chromium recovery flows 9 passed; new `test_selected_drive_proof_survives_device_change_and_drive_switch` | `docs/ISSUE_115_EXECUTION.md` § Integration outcome | Native Windows qualification of the integrated tree is separate from hosted CI |
