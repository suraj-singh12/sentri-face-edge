# P1.5 owner corrections accepted · 18 December 2026 UTC

[PR #182](https://github.com/suraj-singh12/sentri-face-edge/pull/182) satisfies the approved unsigned Windows x64 Commercial BYOM engineering scope. Closed [#179](https://github.com/suraj-singh12/sentri-face-edge/issues/179) and [#181](https://github.com/suraj-singh12/sentri-face-edge/issues/181) after the hosted retry. This resolves the [landed check hold](landed.md). Retain the original 149/150 result and local reproduction record. The intermittent focus failure's cause remains unconfirmed.

## Exact commit check readback

[dev 07c8450b8995c851d6a0041b97c517bc2216f229](https://github.com/suraj-singh12/sentri-face-edge/commit/07c8450b8995c851d6a0041b97c517bc2216f229/checks) returned eight passes, zero failed or pending and one skip. [Browser retry](https://github.com/suraj-singh12/sentri-face-edge/runs/155037430390) logged 150 passed in 1051.85 seconds at 09:46:02 UTC. Reused the [focused verification](README.md), [review and screenshots](qualified.md) and prior integration results.

| Check | GitHub job | Result |
|---|---:|---|
| lint-and-browser-smoke | 155037430390 | pass |
| packaging-scope | 155037506642 | pass |
| backend Ubuntu | 155037432278 | pass |
| backend macOS | 155037503189 | pass |
| backend Windows | 155037433470 | pass |
| frontend | 155037432939 | pass |
| commercial-candidate | 155037433413 | pass |
| windows-package | 155047412023 | pass |
| formal-commercial-release | 155047414076 | skipped |

## Promotion and qualification handoff

Remote refs still match the [preflight](landed.md#promotion-preparation). Request separate approval to promote exactly 07c8450b8995c851d6a0041b97c517bc2216f229 from dev onto main 41198707d80dd9c66609b264a49402e012b10446. Require resulting tree dcc203aafffc1cbbb4622a55d838a8439d7ed8d9 and successful main checks. Reviewed head 834b13db661c98ed740a3dea8a80a1028e9c3be9. Phase 2 and [#180](https://github.com/suraj-singh12/sentri-face-edge/pull/180) excluded. Preserve [pilot carryover](https://github.com/suraj-singh12/sentri-face-edge/blob/07c8450b8995c851d6a0041b97c517bc2216f229/docs/model-neutrality/ROADMAP.md#pilot-carryover).

Source release-3.1.0 and v3.1.0 absent at readback. Expected version-only tree 203b631accbe6a50a4cfe05ff05e15afa3a351ba. Follow the [release procedure](https://github.com/suraj-singh12/sentri-face-edge/blob/07c8450b8995c851d6a0041b97c517bc2216f229/docs/RELEASE_PROCESS.md) and [release controls](../landing.md#release-controls). Before installed testing verify evaluation validity and restore active firewall enforcement on the resumed guest. Verify private write access and probe cleanup. Qualify one private draft against exact installed bytes including folder selection, whole-area photo picker, skip, face versus photo discard, reimport and retained duplicate protection, Settings layout, recovery and activation wording. Verify payload, model binding, backup, licensing, offline operation, operator guidance, privacy, legal and LGPL materials. Record private provenance and exact installer and manifest digests for separate publication approval. Customer access requires its own decision.
