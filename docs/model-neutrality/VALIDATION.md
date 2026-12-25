# Isolated Phase 2 validation · #197 and #198

## M0 · 20 December 2026

Work on `feature/phase2-197-198-validation` only. Parent and draft target
`feature/issue-177-empirical-calibration` at ec93a0000450244a4503c508d89dc893316d71fc
(open #195, base 1591852b0b72a3576ece02ec69e34350cd0793cd). Audited #177 including
the memory correction, #197, #198, PR review and N41. No competing validation branch
or follow-up PR found. Newer dev 2c75ce7383e539ad48340a53df2e626d7b574d5e
and evidence 55d6c0975bafbfc07585bea2f91f9d68fcfaf787 have separate work.
[Revision 2](https://github.com/suraj-singh12/sentri-face-edge/tree/e895ae7a866cd6ac2b267407d912be1f54763059/evidence/phase-2/p2.2-p2.3/2026-12-20-r2)
verified 7/7. Retain its separate-process measurements and engine disposal.
No fresh authorized multi-session inventory or local baseline quartet supplied.
Existing MAPIR participants are ineligible for independent validation.

1. M1 trace engine, API, primary suggestion, browse, queue and finalization.
   Check neighboring scores, ties, distinct owners, duplicates and restart.
2. M2 decompose historical .90 and .80 at the same conservative policy.
   Check geometry and preprocessing with pinned weights and existing fictional r4
   inputs only. Stop after isolating confidence, without another photographic sweep.
3. M3 freeze a reproducible paired protocol, screening and reporting procedure.
   No fitting or final access without authority and independently held subjects.
4. M4 run focused Linux regressions and browser checks. Archive safe aggregates,
   decision table and offline report separately. Keep human confirmation, product
   settings, InsightFace and all release paths unchanged. Roll back by discarding
   the isolated experiment and disposable libraries.

Provisional goals awaiting owner decision are detection ≥99%, FNIR ≤5%,
one-sided 95% FPIR upper bound ≤0.1% and mandatory review. Commercial use
and redistribution remain on hold. No product instructions or README change.

## M1 · Which suggestion reaches the operator?

[Regression](../../tests/test_phase2_parity.py) · [Evaluator](../../qa-evidence/phase2/operating_points.py)
· [Engine](../../src/sentriface/engine.py) · [API](../../src/sentriface/api_server.py)
· [Check](../../frontend/src/views/RecognizeView.jsx) · [Queue](../../frontend/src/views/QueueView.jsx)

The expected app contract has two levels. `_search_unique_people` expands retrieval,
checks eligible current owners and ranks their maximum cosine. A second sample
from the winner cannot set the gap. `_decide` returns unknown below Likely,
ambiguous up to Strong, then strong. Separately, `_match_policy` marks each
candidate known from Possible, with duplicate precedence at ≥.9999. Check
requires both gates for the initial comparison. A secondary list can include
even very weak matches. Queue uses the known flag on group scores, which may
include drafts and exclusions. Neither screen applies the evaluator margin.
Default top-k is three, compared with five in the benchmark.

| Synthetic input (conservative unless marked) | Expected API tier | Check primary / Queue eligibility | Evaluator | Difference |
|---|---|---|---|---|
| No candidate | none | none / no | unscored | keep acquisition failures separate |
| .469, .10 | unknown | none / no | reject | secondary browse still available |
| .47, .10 | possible | none / yes | possible | Check is secondary only |
| .52, missing second | likely | yes / yes | defer | single-person gallery |
| .57, .57 | strong | yes / yes | defer | tied people |
| .72 and .71 same owner, other .70 | strong | yes / yes | defer | gap .02, not .01 |
| .60, computed gap just below .21 | strong | yes / yes | defer | research safeguard only |
| .60, gap exactly .21 or just above | strong | yes / yes | strong | same prompt |
| .9999, .91 | duplicate | yes / yes | defer | no duplicate bypass of research guard |
| 1.00, .50 | duplicate | yes / yes | duplicate | R2 evaluator used Strong |
| InsightFace .40 / .50 / .60, no second | possible / likely / strong | no / yes / yes respectively, all Queue eligible | same tiers | Check suppresses Possible |

The API and engine tests use adjacent binary floats on both sides of every
tier and the evaluator margin. Use the actual unrounded difference. The
Chromium test injects only ranked scores for the .469, .47, .52, tied .57
and .9999 cases. Other Check outcomes follow the same tested gates. Queue
eligibility is traced in source, without assuming identical group scores.
An extra test stages a close pair in encrypted SQLite, confirms the first or
chooses the second, or cancels. Only Complete Review creates an occurrence.
Reopening checks the selected person, status and sample count.

Keep the gap evaluator-only. It could suppress every suggestion in a
one-person gallery and conflict with duplicate review. An app change needs
owner direction on weak suggestions, duplicates and missing runners, plus
independent error and workload measurements. Preserve confirmation even for
duplicates. Correct only the research tier label after deferral, reject
repeated owners in benchmark ranks and split dispositions by role. R2 stays
immutable. The duplicate label correction does not change acceptance.

## M2 · Pipeline and failure attribution

* The API decodes with OpenCV color mode, like the plain and protected paths
  in image_ops. Boxes must refer to the decoded orientation. Above 1,000,000
  bytes upload reduction can rescale to 1600 and recompress as JPEG. R2
  bypassed that HTTP path. Use upload-equivalent bytes for a new comparison.
* Verified the [OpenCV decoder](https://github.com/opencv/opencv/blob/9377671a817f85bc1217da0ef66047ede9f47445/modules/objdetect/src/face_detect.cpp#L138-L265).
  YuNet uses BGR, aspect fit within 640 (no enlargement), INTER_AREA,
  right/bottom zero padding to multiples of 32, square root of clamped
  class × object scores, NMS .30. The adapter restores each axis after
  rounding, clips boxes, retains eye/nose/mouth order and checks the
  float32 threshold. NMS can filter before the adapter sees a row.
* The [template](https://github.com/deepinsight/insightface/blob/c183a873e3c9e049d384ecb4c819da0da9b3084b/python-package/insightface/utils/face_align.py)
  and [ArcFace reference](https://github.com/deepinsight/insightface/blob/c183a873e3c9e049d384ecb4c819da0da9b3084b/python-package/insightface/model_zoo/arcface_onnx.py)
  agree with a five-point similarity fit, 112-square RGB NCHW float32,
  (x−127.5)/127.5 for this Conv-first graph. Checked the actual pinned
  export and OpenCV blob contract. Graph data → 1333, 512 finite nonzero
  coordinates normalized to unit length. This corroborates the implementation,
  without a separate fal golden output. Never transfer vectors between spaces.
* [Geometry check](../../qa-evidence/phase2/geometry_check.py) on five fictional
  r4 scenes/portraits found ten boxes at each cut. All ten high-cut boxes,
  landmarks and scores survived exactly. Independent least squares yielded
  identical warped pixels. Median template RMS 3.01 px, maximum padding
  fraction 3.27%. Residual measures fit, not anatomical landmark accuracy.
  No independently annotated points or failed-probe crops were available.
* [Reconciliation](../../qa-evidence/phase2/reconcile.py) requires exact R2
  blobs. Validation known losses (detection + threshold + gap + wrong)
  were 0+3+0+0, 16+5+0+0 and 0+13+0+0 for baseline, .90 and .80.
  All acquired known probes ranked first. At .90 detection missed 0/17
  central, 2/16 tilted, 7/26 moderate and 9/30 extreme. At .80 those
  losses vanished but best-reference similarity still missed the cutoff
  13 times. All 12 candidate GOOD references were confirmed at both cuts.
  Net gain eight prompts. The aggregates cannot pair individual recoveries
  or separate pose, alignment and recognizer causes. No confirmed transform
  defect or basis for relaxing thresholds. Pair failures at .47 increased
  from 20/98 to 40/130 genuine reference comparisons. No within-person
  averaging, no gap loss. New recognition-by-pose data are needed.
* Holding input scores fixed, the Check primary gate would show 57, 43
  and 50 correct primary suggestions versus 62, 44 and 52 evaluator
  prompts. These are inferred counts excluding extra boxes, not observed
  browser replays. R2 supplies no .90 successful-only total quantiles.
  Preserve that missing value rather than adding stage quantiles.

Next freeze a separate prospective protocol using identical authorized
inputs, independent subjects, encrypted galleries and no fit on validation.

## M3 · Prospective freeze and blocked independent validation

**No qualifying dataset supplied.** No new participant data downloaded.
The only documented photographic authority covers the already-explored
MAPIR pose study. R4 fictional assets verify execution only. Its derived
positive is specifically ineligible for qualification. The local baseline
weights and rights declaration also remain prerequisites. Do not promote
either operating point.

The [prospective runner](../../qa-evidence/phase2/validate.py) fixes the
R2 SCRFD baseline at .55 and .40/.50/.60, YuNet at .90 and exploratory
.80 with .47/.52/.57, evaluator margin .21 on both candidate configurations.
Exact space IDs, calibration digests, program bytes, runtime and manifest
are frozen. No fitting. The .80 worker rebinds the QA profile and detector
in process only. The original candidate bundle still requires evaluation
v1. Keep CPU, single-thread linear index, top five and machine fixed.
Each command creates a fresh encrypted library and runs one configuration
and partition. The lock stays private and must be held read-only by the
data custodian together with immutable inputs. It detects drift, not forgery.

1. Obtain documented biometric permission, independent participant and
   capture labels, non-overlap with prior studies and separately controlled
   calibration and validation subjects. Predeclare gallery size and sampling.
   Include longitudinal changes, hard negatives, vetted lookalikes and
   real groups with all faces labelled. No unknown person in the gallery.
   Require operator acceptance of targets and handling before final evaluation.
2. Use the [existing manifest](PHASE2.md#p22--evaluation-and-custody) with
   one global capture ID per image, a session string per face and distinct
   gallery/probe sessions for each person. Single-person gallery images,
   up to four per person. Use gallery, known and unknown only. Supply reviewed
   upload-equivalent bytes ≤1,000,000 and boxes in decoded coordinates.
   Add top-level independent_review with absent_from_prior_studies,
   labels_verified, sessions_verified and derivatives_excluded true only
   after independent checks. Use one predeclared condition per image from
   CONDITIONS. Check all derivatives manually. The whole-image and crop
   DCT screen (including mirrors, distance ≤6) is an additional heuristic.
3. Use the pinned local quartets and dependencies in the R2 reproduction
   record. Run in an isolated checkout with a private scratch directory.
   Custodian screens both partitions before any inference. Release final
   scoring only after calibration checks pass. Do not change the freeze
   based on results or inspect intermediate validation scores.

~~~sh
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
V=qa-evidence/phase2/validate.py
M="$PRIVATE/manifest.json"
L="$PRIVATE/protocol.lock"
python "$V" "$M" "$L" --freeze
# Set SPLIT=calibration first. Run separately with SPLIT=validation once authorized.
for config in baseline candidate_090 exploratory_080; do
  bundle="$PRIVATE/candidate"
  if [ "$config" = baseline ]; then bundle="$PRIVATE/base"; fi
  python "$V" "$M" "$L" --config "$config" --bundle "$bundle" \
    --scratch "$PRIVATE" --split "${SPLIT:?}" > "$PRIVATE/$SPLIT-$config.json" || exit 1
done
~~~

Assign detections once, in descending confidence, at IoU ≥.50. Count extras
separately. Report reference-level pair errors, person-level retrieval,
Check primary opportunities, evaluator workload including deferrals, and
input failures separately from misses. End-to-end engine calls include
early exits. Successful calls require all labelled faces scored. Exclude
enrollment and report actual denominators. Use the fixed-gallery identity
bootstrap for identification rates. Zero-event intervals require separate
bounds and independent sampling. Manually review small cells for disclosure
before archiving. Never upload local inventories or private output wholesale.

## M4 · Handoff and recommendation

**A · Candidate warrants further independent qualification.** Take .80
forward as a research arm with the conservative cuts. It recovered all
detections on the studied poses, with eight additional correct prompts.
FNIR is still 20% versus 4.62% for InsightFace. No safety claim from two
unknown identities. Do not promote or redistribute. Keep N41, owner
thresholds, gap and weak-suggestion decisions, independent sampling, Mac
acceptance and Windows path depth open.

[Permanent evidence, report and commands](https://github.com/suraj-singh12/sentri-face-edge/tree/5c4d5d790b5332c25e8fd15c07bac57b3ec43a71/evidence/phase-2/p2.2-p2.3/2026-12-20-validation)
for source 3188d142386f4a2d7800a8021be9deb892539f01. M0 8cdbc86,
M1 4cbd0df, M2 cc0a6f1, M3 916bab0. Linux checks passed in focused
batches, including 121 backend cases and 15 subtests, 26 comparison and
parity cases, 16 screening, measurement and orientation cases, two fictional
worker configurations and both real-model Chromium profiles. Ruff, compileall
and dependency checks passed. No hosted qualification claimed. Only QA
code, tests and engineering records changed. No product README, operator
instructions, production configuration or activation changes are needed.

Next obtain a custodian-reviewed cohort and authorized local research quartet.
Have the owner approve operating targets and review dispositions, then freeze
and run M3. Preserve isolated libraries and evidence separation.

## #197 and #198 · Independent study checkpoint

Continue with the [independent study](INDEPENDENT.md) and its versioned registration. The prior checks remain historical controls.

## Phase 2 qualification follow-up · 21 December 2026

Policy comparisons for MUCT and PICS are in [I8](INDEPENDENT.md#i8--qualification-follow-up-21-december-2026). The #209 synthetic parity checks remain the app-behavior record.

## Phase 2 Mac preflight · 26 December 2026

[Mac preflight and condition bounds](INDEPENDENT.md#i9--mac-preflight-and-condition-bounds) · Group probes can now pass the enrollment loop. Pending regression verification, the secondary diagnostic uses each spare detection at most once. Existing evaluator, app projections and primary IoU rule are unchanged.

## Mac lab and Check score bands · 26 December 2026

[I10](INDEPENDENT.md#i10--mac-lab-and-check-score-bands) · The 0.21 gap deferred no primary opportunity in eight validation rows but one per setting in MUCT calibration G=47. Keep actual secondary views and Queue decisions separate from top-score eligibility.

## Phase 2 hosted qualification · 26 December 2026

[I11 handoff](INDEPENDENT.md#i11--hosted-qualification-handoff) · The scored fixture now reaches both Check and encounter Queue ranking. Weak and Possible tiers differ, and the research deferral is never a product decision. Verify LF calibration pins on fresh Windows checkouts.
