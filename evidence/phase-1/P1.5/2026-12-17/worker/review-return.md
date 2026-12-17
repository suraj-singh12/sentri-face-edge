# Review follow-up for #160

PR #168 at bb3cf2e4046159ea4ab0cf0b10c6d47cad166ca8 has merge preview tree 9b060f167a9517fb2e7258cc1e934371eecf8504. Worker source SHA-256 with LF line endings is df7d400086794160da5fb4c4ed6e05f388fa60e4183e74cc72f0b826dcbcbcb1.

Three Node tests passed. Initial mode keeps both slots disabled with valid pins. A failed verification reserves a 60-second cooldown. An immediate retry and a second module using the same simulated edge cache returned 429 with zero extra GitHub calls. This is a best-effort per-location limit. Enabled index tests found the installer and corresponding source for each configured slot and omitted the absent slot. Production activation remains owner-gated.

Reproduce the [replay](replay.mjs) from the product checkout using Node 24.22.2 and the same retained assets. Simulate elapsed time only in the offline harness to keep the three independent checks outside the cooldown.

```sh
node --input-type=module - /path/to/accepted-assets <<'JS'
let time = Date.now();
Date.now = () => time += 61000;
await import("../p11-evidence/evidence/phase-1/P1.5/2026-12-17/worker/replay.mjs");
JS
```

The replay returned the same [200 and two 502 results](result.txt). The deployment and live credential check remain pending.

## Windows upgrade inventory follow-up

The retained repair and downgrade inventory logs list index-DoDpX1ty.js and index-qzeHcc_O.js as unexpected. Uninstall logged deletion of both alongside index-BnQ8yHzU.js. Git records the second filename in the [earlier product entry page](https://github.com/suraj-singh12/sentri-face-edge/blob/03e71d2a82d0f8ad7ae0a8ebf78e5a8d000a1fd4/src/sentriface/ui_static/index.html#L10). The bundle was added in 03e71d2 and deleted in fafc30f. Reproduce with `git log --all --name-status -- src/sentriface/ui_static/assets/index-qzeHcc_O.js`. Its source SHA-256 is 81cd4a482d2bbfa5a869d137e5bee61316898e9f41b7676b9c58e1cb8b0b154c. The installed residual hash and exact originating install remain unverified. Preserve the [original upgrade observation](../../2026-12-16/windows-engineering/runtime-comparison.md) and compare inventories before and after the next approved upgrade.
