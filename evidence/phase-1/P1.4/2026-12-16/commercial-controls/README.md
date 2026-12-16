# P1.4 independent Commercial controls and private continuity hold

[Issue #165](https://github.com/suraj-singh12/sentri-face-edge/issues/165) · [N21–N40 original report](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/evidence/phase-1/original-audit/4119870/SENTRIFACE_MODEL_NEUTRALITY_AUDIT.md#n21--there-is-an-actual-acquisition-path) · [Verified v3.0.0 reference](https://github.com/suraj-singh12/sentri-face-edge/blob/5140d2d1a46530146f545baba982ac89464354bc/evidence/baseline-v3.0.0/2026-12-15/public-reference.md). Source `1664b94cdd99355116dd3cf326bf769714d19075`, tree `a17c703223e6bd52d5e9d0c44f47cb3c9b57842f`, parent dev `cdbb346a8e78cc9005a46b41fac06aec7a04ad48`. Candidate checkpoint. Withdrawal and P1.4 acceptance remain pending.

## Observed evidence

- Downloaded only the published weight-free manifests from [source v3.0.0](https://github.com/suraj-singh12/sentri-face-edge/releases/tag/v3.0.0) and [installer v3.0.0](https://github.com/suraj-singh12/sentriface-edge-installers/releases/tag/v3.0.0). They match byte for byte, SHA-256 `c8150c17c72d126ecf95dfbdcd528c93302ced13b69b96e5a7cc5b05483fce0b`. GitHub metadata reports both as prereleases and both installer SHA-256 values as `6d6a172f3cb424419f6a73de71f6d9a255097c0e93e0d766c2322c1a8cd9c687` (63,966,605 bytes). The historical manifest validates under the changed reader, with 148 payload entries. No native installer was executed for this comparison.
- Independently projected paths compressed into the qualified [P1.3 Windows candidate](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49743546392/job/153237864029) from the Inno compiler log. The [sanitized path list](pr166-compiler-paths.txt) includes 55 approved runtime paths, the compiled application, 12 tracked UI files and 80 compliance paths. The build path policy and landed UI account for all 68 non-compliance entries. This is a path comparison. New-candidate runtime and installer bytes remain subject to normal qualification.
- Authorized private repository metadata access returned HTTP 404. This leaves the deployed workflow identities, run history, rights grants and retention scope unknown. The owner's clarification establishes no customers or external imports. It leaves records covering internal dormant installations, retained archives and allowed future handling outstanding. No private settings, existing deployments, data or model content were changed.

## Scope and checks

- N28 and N38. Require an independent explicit runtime path inventory, selected exact locked platform dependency hashes, tracked UI bytes and custody of generated compliance files. Walk the full directory tree and reject unexpected file identities, unsupported resources, case aliases and links or reparse points. Confirm the two-way payload inventory from the newly built Commercial installer, then bind the installed inspection and authorized payload to the formal package. Legacy transfer retains exact regular-file hash verification of the shared payload.
- N29 and N35. Formal assembly still requires exact provenance, lifecycle, matching compliance receipts and approved publication. Historical public manifest readers and dual-public recovery tests pass. No release orchestration, public publication or trust-policy bypass is used.
- N32 and N37. Active public documentation describes BYOM and the actual continuity dependency. Dated instructions remain pinned at the original revision.
- Keep N21–27, N30, N33–34 and N39–40 disposition open where deployment, rights, historic archive or multi-user continuity evidence is required. Native qualification and expanded provenance for the complete transitive binary chain remain explicit. The controlled Windows reference stayed sealed.

```bash
python -m pytest -q tests/test_{release_pipeline,ci_packaging_acceptance,p14_packaging,ci_plan,offline_packaging,research_model_acquisition}.py
```

[Captured test results](test-results.txt). The existing dev packaging classifier emitted dual impact, which retains the authenticated private qualification dependency while public CI uses its established Commercial lane. No private actions or restricted downloads.
