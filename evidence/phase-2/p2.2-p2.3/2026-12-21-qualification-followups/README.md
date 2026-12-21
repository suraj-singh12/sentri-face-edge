# Phase 2 qualification follow-up · 21 December 2026

Issues [#177](https://github.com/suraj-singh12/sentri-face-edge/issues/177), [#197](https://github.com/suraj-singh12/sentri-face-edge/issues/197), [#198](https://github.com/suraj-singh12/sentri-face-edge/issues/198), [#199](https://github.com/suraj-singh12/sentri-face-edge/issues/199), [#200](https://github.com/suraj-singh12/sentri-face-edge/issues/200), [#211](https://github.com/suraj-singh12/sentri-face-edge/issues/211), [#212](https://github.com/suraj-singh12/sentri-face-edge/issues/212), [#218](https://github.com/suraj-singh12/sentri-face-edge/issues/218). Source branch `feature/phase2-qualification-followups`, tool revision `98f2f48`, stacked on #213 head `ad92de732b88e4ee497f2cbb85117b436a826efe`.

**Recommendation A · continue independent qualification.** Commercial adoption stays on hold. [Standalone report](report.html).

## What this is

A re-analysis of the archived consolidated aggregates in [`2026-12-21-windows-consolidated`](../2026-12-21-windows-consolidated/) at evidence commit `92d08667d4daba8fb6ef6cafdc8ffaa2cb8299dd`. No photograph, identity, embedding, individual score, private manifest or model weight was available or used. No new photographic inference was run. The environment was Linux x86-64 with GitHub access only: no package index, no OpenCV, NumPy or ONNX Runtime, no Windows host and no Apple silicon.

Every number in `audit.json` is copied from the archive or derived from it. Derived values are bounds, labelled as such, and never replace the frozen results.

## Findings

| ID | Issue | Finding | Basis |
|---|---|---|---|
| P2Q-01 | #218 | The benchmark cancels every reference not rated GOOD. The app's Reference Only flow confirms WARN as GOOD and lets the operator keep BAD for recognition. "15/94 rejected by the enrollment quality gate" is a protocol outcome. At the 0.90 detector setting one quality reason always gives WARN, never BAD. The WARN/BAD split was not archived. | `compare.enroll`, `engine.prepare_reference_review`, `components/quality.py`, `RecognitionReferences.jsx` |
| P2Q-02 | #218 | PICS validation G=77: at least 53 and at most 56 detected known searches belong to people with no confirmed reference. Unavailable references explain 53–89 of the 99 missed identifications (23.25–39.04 of 43.42 points). Detection explains 0–33, recognition 10–13. Among detected searches of enrolled people 129 of 139–142 were correct (90.85–92.81%). 25–30 of 36 known people were enrolled. Calibration G=23 resolves exactly: 5 detected searches of the one unenrolled person, 34/41 correct. | Rank, decision and genuine-pair counts |
| P2Q-03 | #197 | PICS labels are Haar frontal-face boxes with 25 centred fallbacks. At 0.90, 49 of 58 missed labels coincide with unmatched boxes in the same pose group (tilted 40, extreme 9). At least 9 had no box. Acquisition lies between 86.73% and 97.94% (0.90) or 100% (0.80). The frozen 379/437 stands. The box generator is not in the repository. | Per-condition labels and unmatched boxes |
| P2Q-04 | #197, #211 | Adding 27 gallery-only people (31 references, 11,749 new pairs) between G=50 and G=77 produced exactly 10 pairs at or above Possible, each a Strong false unknown suggestion in the moderate group, and one new index-search error. Known outcomes did not change. Consistent with one person under two labels, not proven. Quarantined G=77 FPIR 1/199; label-robust G=50 FPIR 1/209. | Nested-gallery differences |
| P2Q-05 | #211 | `SHA256SUMS` in `2026-12-21-windows-muct` and `2026-12-21-windows-consolidated` match only after converting LF to CRLF. Git stores LF. Contents are unaltered. LF blob digests are recorded below. This directory carries `.gitattributes` with `-text`. | Blob bytes |
| P2Q-06 | #211 | MUCT and PICS authorization is recorded only in automation-agent comments. No first-party owner record, custodian receipt or prior-participant exclusion record exists in GitHub. MUCT's README forbids reproducing images and has no licence file. PICS states "free for research use". The private plan generators are not committed. | #211 comments, MUCT README, INDEPENDENT.md I5–I7 |
| P2Q-07 | #199 | The staged upload hard link `uploads/batches/<32 hex>/<64 hex>-<32 hex>.jpg` exceeds MAX_PATH once the data directory reaches 109 characters. The default pytest directory for the parametrized browser test is about 118 (computed), giving 269. `_stage_upload_object`, the upload handler's `stat`, `_canonical_source_path` and cleanup use plain paths. Folder uploads in installed copies reach the limit too: a 61-character relative folder under a 47-character data directory. | `scripts/windows_path_depth_probe.py` |
| P2Q-08 | #218 | Reference Only tells the operator "One face detected · good quality" for a WARN face. | `RecognitionReferences.jsx` |

Ambiguity policy (#198), from archived tiers: on MUCT validation G=97 the 0.21 gap prevented 6 false suggestions relative to the Queue Possible proxy and 0 relative to Check a photo, deferred no correct suggestion and left 261 operator reviews unchanged. Identical twins (6/6) cleared every policy. On PICS G=77 it prevented 1 and deferred 1 correct suggestion.

## Supplementary digests for the 21 December Windows archives

LF blob bytes as stored by Git. The original CRLF digests in each `SHA256SUMS` remain valid for the CRLF form.

```
7db74da51aa60b1d3f99fc806b4317d25e4569587bdad8a98d2e006c2a2c99fb  2026-12-21-windows-consolidated/summary.json
91e45938cecea03400efdf46b5a7a406c5e179a9ad588d2e9eb535c5561b83a7  2026-12-21-windows-consolidated/report.html
9e33d01861d862f7acceb198c153ecfd65347997999f81790607c16954409412  2026-12-21-windows-muct/summary.json
eb1df4f177bb050ddd5b4c74eb660ba729c47b9f607ec8f3be52a793673b897b  2026-12-21-windows-muct/report.html
```

## Reproduce

From the source branch root with any Python 3.12:

```sh
git fetch origin evidence/model-neutrality
git show 92d08667:evidence/phase-2/p2.2-p2.3/2026-12-21-windows-consolidated/summary.json > summary.json
python qa-evidence/phase2/archive_audit.py summary.json > audit.json
python qa-evidence/phase2/followup_report.py audit.json --revision "feature/phase2-qualification-followups @ 98f2f48" > report.html
SENTRIFACE_PHASE2_SUMMARY=summary.json python -m pytest -q --noconftest \
  tests/test_phase2_archive_audit.py tests/test_phase2_funnel.py tests/test_phase2_followup_report.py \
  tests/test_windows_path_depth_probe.py tests/test_verify_baseline_bundle.py
```

The archived `audit.json` adds a `checksums` block produced with `--checksums` pointing at local copies of the two Windows directories.

Local result: 26 passed, 1 skipped (Windows-only exercise). Ruff and compileall passed on every changed file. `tests/test_phase2_validation.py` and `tests/test_phase2_comparison.py` gained assertions for the new funnel and quality counters but could not be collected here without OpenCV and NumPy. No hosted CI applies to this stacked research branch.

## Next private replay

On the Windows host that holds the private MUCT and PICS inputs, a diagnostic replay with the new funnel needs a **new** lock, because the evaluator code digest changed. Label it exploratory. Keep the original locks and results as the frozen record.

```powershell
$M = "$PRIVATE\manifest.json"
python qa-evidence\phase2\validate.py $M $PRIVATE\protocol-diagnostic.lock --freeze
python qa-evidence\phase2\validate.py $M $PRIVATE\protocol-diagnostic.lock --split validation --config candidate_090 --gallery-size 77 --bundle $PRIVATE\candidate --scratch $PRIVATE\scratch > $PRIVATE\diagnostic-validation-77-090.json
```

Archive only the `enrollment` counters and the `funnel` block after small-cell review.

## Files

| File | Content |
|---|---|
| `audit.json` | Derived aggregates and bounds, and checksum status of the two Windows directories |
| `report.html` | Standalone report, no scripts or external resources |
| `README.md` | This record |
| `SHA256SUMS` | Digests of the three files above |
