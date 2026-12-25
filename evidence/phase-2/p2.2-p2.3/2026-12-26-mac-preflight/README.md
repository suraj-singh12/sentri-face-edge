# Mac preflight and PICS condition bounds · 26 December 2026

**A · Continue independent qualification.** [Standalone report](report.html) · [Research patch](https://github.com/suraj-singh12/sentri-face-edge/commit/f01add544ac6a665421991e8d392bf4de21d6e1d) · [Original #222 head](https://github.com/suraj-singh12/sentri-face-edge/commit/44c1edeb75758d35f8700ac8c159952a6ef7b29e). Research only. No approval, release or commercial decision.

## Scope and custody

The OS reported Darwin arm64. Read access was broader than the requested lab, and the requested lab path was absent. A deny-by-default sandbox probe targeting only an OS utility failed at sandbox_apply with Operation not permitted (exit 71). No denial was tested against personal files. No elevated attempt, local project writes, private inventory, setup, application, test suite, inference, browser or resource measurements. No claim of native hardware verification. There was no project service to shut down. No personal paths or identifiers are recorded.

The GitHub review used the [consolidated Windows summary](https://github.com/suraj-singh12/sentri-face-edge/blob/92d08667d4daba8fb6ef6cafdc8ffaa2cb8299dd/evidence/phase-2/p2.2-p2.3/2026-12-21-windows-consolidated/summary.json) and [follow-up audit](https://github.com/suraj-singh12/sentri-face-edge/blob/786f002dcbc61cd665a86061af5ee7638ab2ca1e/evidence/phase-2/p2.2-p2.3/2026-12-21-qualification-followups/audit.json). Original bytes were left unchanged. Verified SHA-256 in memory:

- Windows summary, LF `7db74da51aa60b1d3f99fc806b4317d25e4569587bdad8a98d2e006c2a2c99fb`
- Windows summary, CRLF `a3cf999b3a23b4f9d675c637409d9d88b4f76c5c622c98990a9420d696fb495e`
- Audit, LF `19fcb75451fa70c85a14a472c8740fff5d9923876d2abf47a397483c1ffb1ea0`

## Reproduce the aggregate arithmetic

From this directory on the evidence branch, with an existing Node runtime, the pinned LF summary in the adjacent archive, and no model or private data:

```sh
shasum -a 256 -c SHA256SUMS
node derive.cjs ../2026-12-21-windows-consolidated/summary.json | diff -u bounds.json -
```

The analysis function ran in an isolated JavaScript tool on the aggregate GitHub response. Four validation rows agreed. Five in-memory perturbations of rank, margin, low pair count, condition denominator and wrong-known count were rejected. The Node filesystem wrapper and shell commands are reproduction instructions, unexecuted here. The HTML received static tag, table and asset checks only.

For each row the unguarded policy recovered one correct deferred known search. Rank one minus correct without the guard gives 139 − 130 = 9 rejections at rank one. This leaves at most 12 − 9 = 3 low genuine pairs for enrolled probes outside the top five. For a condition with R detected searches outside the top five, between max(0, R − 3) and R lacked a reference. The total across conditions is 53–56. These are deterministic bounds under the archived exhaustive score and gallery assumptions, not confidence intervals. The same probes recur in both galleries and settings. Do not pool them. No subject-level reconstruction, new inference or source-specific accuracy is implied.

## Remaining gates

See [owner procedure](https://github.com/suraj-singh12/sentri-face-edge/blob/44c1edeb75758d35f8700ac8c159952a6ef7b29e/docs/model-neutrality/PHASE2.md#mac-owner-acceptance) and [prior handoff](https://github.com/suraj-singh12/sentri-face-edge/blob/44c1edeb75758d35f8700ac8c159952a6ef7b29e/docs/model-neutrality/INDEPENDENT.md#i8--qualification-follow-up-21-december-2026). Require enforced isolation before any Mac project command. The default launcher needs a disposable credential context and isolated checkout layout. Keep private inputs outside Git. Historical single-sitting data cannot become independent validation through a new lock. Never supply a review flag that a custodian cannot substantiate.
