# Mac isolation and Check score bands · 26 December 2026

[Offline report](report.html) · [Aggregate output](bands.json) · [Analysis and controls](bands.cjs) · [Source at #241](https://github.com/suraj-singh12/sentri-face-edge/tree/054564b57baa412de86927d69d5d40ab5900ab73) · [Prior bounds](https://github.com/suraj-singh12/sentri-face-edge/tree/ed7e671b9d55ca993a8f83a57d55b737f38cfa24/evidence/phase-2/p2.2-p2.3/2026-12-26-mac-preflight/)

**A · Continue independent qualification.** All eight Phase 2 issues stay open. No production, commercial, release or redistribution decision.

## #200 · Native gate

The requested lab is now present. It was empty, owner-writable, mode 0755 and a real directory. The tool reported Darwin arm64. Reads were allowed beyond the workspace, and the write policy included extra roots. A deny-default OS sandbox probe failed at sandbox_apply with Operation not permitted. No elevation or personal-file probe. No local project code, downloads, browser, Python, database, credential use, telemetry or inference. Local inventory after the check consists solely of a static aggregate HTML report in a reports directory. Only short-lived OS preflight and inventory commands ran locally. No service to stop. No system-level write audit or native M3 claim.

Resume in a native session with enforced lab-only file access for every child, minimal read-only system/runtime exceptions, no access to personal credentials and an isolated disposable credential context. Test denial with operator-provided harmless fixtures. Redirect home, temp, caches, downloads and browser state inside the lab. Use one CPU thread. Keep the library and model cache outside tracked source. The standard launcher hard-codes checkout-relative state and reset expects a matching marker. Do not substitute a symlink. Verify the layout and scoped reset before launch. See [I9](https://github.com/suraj-singh12/sentri-face-edge/blob/054564b57baa412de86927d69d5d40ab5900ab73/docs/model-neutrality/INDEPENDENT.md#i9--mac-preflight-and-condition-bounds) for all six pending test modules and owner checks.

## #198 · Reproduce with public-safe aggregates only

Use the exact [Windows summary](https://github.com/suraj-singh12/sentri-face-edge/blob/92d08667d4daba8fb6ef6cafdc8ffaa2cb8299dd/evidence/phase-2/p2.2-p2.3/2026-12-21-windows-consolidated/summary.json) as summary.json beside these files. With Node available, run from this directory in an isolated environment.

```sh
node bands.cjs summary.json > observed.json
diff -u bands.json observed.json
```

The wrapper checks the previously recorded LF or CRLF SHA-256. The pure analysis and seven altered-input controls ran in the JavaScript tool on the GitHub aggregate. The Node file wrapper, checksum gate, diff command, browser rendering and Python regressions were not run. The report passed tag, column and active-content checks. No photo, label file, individual score, model, new search or operator outcome.

For each split and nested gallery compare [decision and counts](https://github.com/suraj-singh12/sentri-face-edge/blob/054564b57baa412de86927d69d5d40ab5900ab73/qa-evidence/phase2/operating_points.py), [ranking and Check cross-check](https://github.com/suraj-singh12/sentri-face-edge/blob/054564b57baa412de86927d69d5d40ab5900ab73/qa-evidence/phase2/validate.py) and [Check view](https://github.com/suraj-singh12/sentri-face-edge/blob/054564b57baa412de86927d69d5d40ab5900ab73/frontend/src/views/RecognizeView.jsx). Use matched labels only. Keep missed labels, spares and unscored calls outside this partition. No pooling.

- Weak = detected minus unguarded review, also known plus unknown rejections. Possible only = unguarded review minus Check primary. Weak rank one = rank one minus unguarded correct. The archive has zero unguarded wrong-known results and rank one equals rank five in every row.
- Deferred Possible = Possible only minus accepted Possible. Deferred primary = evaluator ambiguous minus deferred Possible. The margin can only remove suggestions at a fixed score. Review includes deferrals, so use FPIR errors for accepted unknown suggestions.
- G=77 PICS has 137 primary, five Possible only and 237 weaker top scores in 379 matched searches. Nine of the 65 weak known searches ranked the labeled person first. G=97 MUCT has 255 primary, six Possible only and 161 weak top scores, all weak searches labeled unknown. Both settings agree. Quarantine G=77 identity interpretations pending label review.
- All eight validation rows have zero primary deferrals. MUCT calibration G=47 has one at each setting. These are top-score projections. Actual browsing, choices, Queue group scores and final decisions remain unknown. Treat weak results separately from eligible prompts, retain mandatory confirmation and keep all settings frozen.

The earlier report provides the historical denominators, limitations, confidence intervals and enrollment bounds. New work comprises the lab check and score-band partition. The separate #227 Windows correction does not verify the #199 Phase 2 matrix.
