# Phase 2.0–2.3 engineering candidate

[Tracking issue #177](https://github.com/suraj-singh12/sentri-face-edge/issues/177) · [Phase 1 status](STATUS.md) · [Evidence policy](EVIDENCE.md)

Base `3c5f521664fdd1db2ffc3bba73785528b6564de8` on `dev`, tree
`c62c252b68c0ed4f831d0c5e36ddbe0b69f78384`. This contains the landed P1.3
embedding-space, BYOM setup and backup authority required for the candidate.
[#168](https://github.com/suraj-singh12/sentri-face-edge/pull/168) was open at
`01aee24e87ab4a760c8904519ad6609855ae51cd` during inspection. The Phase 1
operator-copy and distribution changes in that PR are independent of this
source candidate. The [18 December pilot evidence](https://github.com/suraj-singh12/sentri-face-edge/blob/6f0ba27cd45df5ce7c0ab6274373b78d3cd5c590/evidence/phase-1/P1.5/2026-12-18/README.md)
retains pending Windows and distribution obligations. The owner authorized
this isolated engineering branch while Phase 1 remains active.

## MAPIR pose study

20 December 2026 · [#177](https://github.com/suraj-singh12/sentri-face-edge/issues/177) · [Protocol](https://github.com/suraj-singh12/sentri-face-edge/issues/177#issuecomment-7877964464) · [Report, reproduction commands, curves and aggregate data](https://github.com/suraj-singh12/sentri-face-edge/tree/e895ae7a866cd6ac2b267407d912be1f54763059/evidence/phase-2/p2.2-p2.3/2026-12-20-r2)

**Hold commercial adoption.** The isolated engine at `1591852b0b72a3576ece02ec69e34350cd0793cd`
was measured using the [paired runner](../../qa-evidence/phase2/compare.py)
and the accepted InsightFace research pairing. This entry supersedes the
original access gaps below for this trial. Direct retrieval confirmed the
pinned YuNet MIT and fal Apache-2.0 records, with no separate NOTICE listed at
the pinned fal revision. Review training provenance, downstream component
rights, attribution and redistribution obligations before release. N41 stays open.

The [MAPIR study](https://doi.org/10.3390/s21020659) reports informed consent
and participant submissions for pose research. The [manifest builder](../../qa-evidence/phase2/mapir.py)
uses curator folders and boxes from the [deposit](https://doi.org/10.5281/zenodo.4311765).
Record the local authorization and label review before running it. The same
202 selected captures served both models. Each partition had six gallery
people with two reference attempts apiece plus two distinct unknown people.
Separate encrypted stores, identical CPU settings and a frozen manifest
isolated recognition spaces. The baseline excluded one validation reference
on quality. The candidate confirmed all attempts. Both enrolled all 12 people.

| Held-out measure | InsightFace | YuNet + AuraFace conservative | Difference |
|---|---:|---:|---:|
| Located | 89/89 | 71/89 | −18 |
| Correct suggestions | 62/65 | 44/65 | −18 |
| FNIR | 4.62% | 32.31% | +27.69 pp |
| FPIR | 0/24 | 0/24 | 0 pp |
| End-to-end median | 224.29 ms | 142.51 ms | −81.77 ms |
| Peak process memory | 412.86 MiB | 577.75 MiB | +164.89 MiB |

Revision 2 supersedes the [initial performance measurements](https://github.com/suraj-singh12/sentri-face-edge/tree/2159b49c082b32ee721ab373da1972ccd309fc73/evidence/phase-2/p2.2-p2.3/2026-12-20/).
The first runner retained the calibration engine during validation startup.
After releasing each engine before the next load, we repeated the paired run
and 0.80 diagnostic. All non-performance fields matched the original results.

All detected known probes ranked first. Sixteen known faces and two unknowns
had no YuNet detection. Early exits lower the overall median. The baseline
had one extra box. Candidate median embedding cost was 116.30 ms versus
197.78 ms on the same single-thread CPU configuration. Deltas use unrounded inputs.

The [fitting rules](../../qa-evidence/phase2/operating_points.py) use calibration
negatives only, with the highest score 0.417628. Unknown gap percentiles
control abstention. Guard bands are hypotheses pending owner acceptance.
Freeze all three policies before validation. Reject below Possible. Defer
for review when the runner-up is missing or the gap falls below the floor.

| Policy | Possible / Likely / Strong | Gap | Correct calibration / 63 | Correct validation / 65 | False validation / 24 |
|---|---|---:|---:|---:|---:|
| Original candidate | .65 / .80 / 1.00 | — | 21 | 27 | 0 |
| Conservative | .47 / .52 / .57 | .21 | 41 | 44 | 0 |
| Balanced | .42 / .47 / .52 | .16 | 42 | 44 | 0 |
| Sensitive | .36 / .43 / .48 | .08 | 44 | 47 | 1 |

For isolated experiments use [mapir-conservative-v1](../../qa-evidence/phase2/mapir-conservative-v1.json).
It retains the larger safety buffer at equal held-out retrieval to Balanced.
The app reads only the three cutoffs. The margin is a research rule applied
by the evaluator, with zero pinned abstentions. Human confirmation is mandatory.
The [detector-only sweep](../../qa-evidence/phase2/detector_sweep.py) motivated a
[separate 0.80 experiment](../../qa-evidence/phase2/diagnostic.py) that regenerated
all vectors under a new fingerprint. It detected 89/89 and returned 52/65
correct conservative suggestions. Both splits had informed that experiment.
Require fresh identities to validate it.

Two unknown identities cannot support a low false-identification claim.
Proposed next gates pending owner approval are a one-sided 95% FPIR upper
bound ≤0.1%, FNIR ≤5% and detection ≥99%. Obtain independent sessions,
larger galleries, vetted lookalikes, real groups, varied devices, lighting,
expression and age. Check the Windows deep-path upload failure and run
Mac owner acceptance. To roll back, discard the isolated evaluation library
and return to the original checkout and matching library.

## P2.0 · Model files and rights

| Purpose | Publisher, file and revision | Bytes and SHA-256 | Redistribution finding |
| --- | --- | --- | --- |
| Detection | OpenCV Zoo / Shiqi Yu, `face_detection_yunet_2023mar.onnx`, `48b10fa505aeb51fbd127fc60a5c660040e823b7` | 232,589 · `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4` | The publisher explicitly applies MIT to all files in this directory. Include the complete MIT licence and `Copyright (c) 2020 Shiqi Yu <shiqi.yu@gmail.com>`. |
| Recognition | fal, AuraFace-v1 `glintr100.onnx`, `af6d057c9b0ec4071d4c49c80e3539258798b609` | 260,694,151 · `a7933ea5330113b01c9b60351d8f4c33003f145d8470ac5f0e52ee2effe25c60` | Exact-byte inventories attribute this export to fal under Apache-2.0. Direct verification of the publisher licence and any retained notices is open. |

YuNet's [pinned publisher folder](https://github.com/opencv/opencv_zoo/tree/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet)
contains the [MIT licence](https://github.com/opencv/opencv_zoo/blob/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet/LICENSE)
and [LFS pointer](https://raw.githubusercontent.com/opencv/opencv_zoo/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet/face_detection_yunet_2023mar.onnx).
The official pointer verified the bytes obtained for local tests from a
[redistributed Git blob](https://github.com/TomoyukiAota/photo-location-map/blob/7234fed4ffe2818475f2207e16863add113b87de/src/assets/face-search/face_detection_yunet_2023mar.onnx).
The canonical media endpoint was blocked by the Cloud network policy and
GitHub's LFS API refused the connected integration. The model folder links
the author’s training implementation and papers. The pinned folder licence
covers the export. It supplies no training-data rights inventory or
deployment-population coverage. OpenCV framework and other repository file
licences have their own scope.

AuraFace's [publisher record](https://huggingface.co/fal/AuraFace-v1/tree/af6d057c9b0ec4071d4c49c80e3539258798b609)
and [publisher licence](https://huggingface.co/fal/AuraFace-v1/blob/af6d057c9b0ec4071d4c49c80e3539258798b609/LICENSE.md)
returned HTTP 403 from the Cloud environment. The environment's published
configuration also denied adding the host. The owner supplied the expected
SHA-256. The independently recorded [public artifact contract](https://github.com/OpenProofingFoundation/openproofing-sdks/blob/1bd3ac0a4df248697ffac5cae199011c86f07fea/contracts/auraface-artifact-v1.json)
matches the revision, file, byte count and hash. The downloaded [irlume release copy](https://github.com/archledger/irlume/releases/download/models-v1/glintr100.onnx)
matched this exact hash and size. The [redistributor’s weight-specific copyright record](https://github.com/archledger/irlume/blob/b9227d1555d7460c69b74d1cdb5c8671c23aaeb1/packaging/ppa/debian/copyright)
identifies fal.ai and Apache-2.0. Apache-2.0 permits commercial redistribution
subject to §4, including providing the licence, retaining applicable notices
and any upstream NOTICE, and marking changes where applicable. Obtain the
pinned publisher licence, card and any applicable notices before a
redistribution decision. Training-data provenance, rights and demographic
coverage remain unverified. The accompanying InsightFace components have
their own terms. The candidate requests only the AuraFace recognizer file.
The Apache grant for that file, once confirmed, has no bearing on the
InsightFace components or on the supporting framework and libraries.

The [preparation tool](../../scripts/prepare_phase2_models.py) downloads just
the two exact publisher revisions, with byte limits and SHA-256 verification
before an atomic rename. An existing verified copy can be used offline.
Models remain in ignored local storage and in the disposable model
authority after operator activation.

## P2.1 · Application integration

The exact YuNet detector digest selects this adapter and requires the exact
AuraFace digest and 512-dimensional vectors. OpenCV's CPU FaceDetectorYN
provides raw BGR preprocessing, right/bottom zero padding to a multiple of 32,
named stride 8/16/32 outputs, the clamped square-root class/object confidence,
box and ordered landmark decoding and NMS at 0.30. The adapter fits the
source image within a 640-pixel longest edge, keeps aspect ratio, leaves
smaller images at their original scale and restores each coordinate axis
before clipping boxes. The detector cutoff is 0.90. The [OpenCV reference](https://github.com/opencv/opencv/blob/9377671a817f85bc1217da0ef66047ede9f47445/modules/objdetect/src/face_detect.cpp)
documents the decoder and landmark order.

AuraFace uses the five-point similarity alignment to the InsightFace
112×112 template, float32 RGB NCHW with `(pixel - 127.5) / 127.5`,
one finite nonzero 512-value output and L2 normalization. Numerical
verification uses OpenCV's reference blob operation and the verified ONNX
output. The existing scoring, eligibility, ranking and review remain in
use. Queue possible-match grouping uses the candidate's calibrated Possible
cutoff. The original queue cutoff stays in the legacy path. The application
uses encrypted storage, normal sign-in, model declarations, explicit
activation and local role checks on the usual browser entry point.

The stored pipeline is `yunet-auraface-cpu-v1`, with embedding-space
fingerprint `fec6404e27f90fe71811fd346cb8eb4cd4b2ade4570240f650d816451d0695a3`.
Existing bindings serialize exactly as before. A populated library with a
different or unknown space cannot activate this pair. The existing encrypted
backup carries the binding and the matching source bundle is still needed on
restore. Backup, historical lineage verification and existing BYOM
workflows retain their existing authority. No migration is included.

## P2.2 · Evaluation and custody

The documented [QA Foundation](../DEVELOPMENT_MODE.md#qa-foundation-17)
reviewed a pair for an earlier macOS VM. This checkout had no reviewed
Marvel portrait manifest or fixture directory, and no authorized local
copy of the P1.5 baseline model quartet from P11-WIN-20261215. Keep the
running P1.5 session untouched. Use the existing
[Commons collector](../../scripts/fetch_marvel_photos.py) and local manifest
for any further fixture preparation. Its downloads are candidates. An image
licence or a reviewed name alone supplies insufficient biometric-use
authority. Verify the scope, data handling, identity and separate capture
before including each image. Preserve the existing QA Foundation journey
for an authorized one-identity operator workflow and use a wider manifest
for accuracy estimates. An exploratory public portrait run made before
this restriction was clarified is excluded from calibration and published
acceptance evidence.

Use the [local benchmark runner](../../qa-evidence/phase2/benchmark.py) with
one controlled manifest and exact local quartet per run. It reports aggregate
outputs only. Keep images, review notes, identities, capture IDs, individual
embeddings, dataset manifest and restricted weight material local. Example
command from the checkout:

```sh
.venv312/bin/python qa-evidence/phase2/benchmark.py \
  /authorized/manifest.json /authorized/model-quartet \
  --scratch /authorized/disposable-directory
```

The manifest needs `biometric_use_authorization` with `reviewed: true` and a
local `reference`. Each entry in `photos` has a relative or local file path,
pinned `sha256`, `reviewed: true`, `split` of `calibration` or `validation`,
a `condition` and `faces`. A face has an opaque identity `id`, a capture
`capture`, a `box` as original-pixel `[x, y, width, height]` and one
`role`: `gallery`, `known`, `unknown`, or `challenge`. Use `challenge`
for detection-only cases or derived variants. Separate identities across
partitions, group duplicates and derivatives by capture, and take gallery
and genuine probes from different captures. Record face size, pose,
light/quality, difficult negatives, and representative group images before
examining scores. Keep unknown identities out of each gallery.

Run the original authorized SCRFD/ArcFace quartet and candidate on the same
machine, manifest, freshness and CPU settings. The runner pairs detector
results with reviewed boxes at IoU ≥ 0.5. Report misses and false detections
by condition, then separate failed vectors and ineligible gallery references
from pair scores and end-to-end rank/rejection. It uses fresh per-partition
libraries, preserves production eligibility and top-k lookup for decisions,
and reuses embeddings for score distributions. Pair rates use each
identity's best gallery reference. Multiple comparisons sharing identities
and photographs are correlated. Keep both acquisition and successful
inference denominators. The synthetic linear-index scale diagnostic
measures raw search only. Synthetic data can exercise inference and app
behavior and cannot establish real-world recognition rates, parity or a
minimum face size.

### Executed engineering smoke

Linux x86-64, Xeon Platinum 8573C, Python 3.12.14, OpenCV 4.11.0,
ONNX Runtime 1.28.0 and NumPy 1.26.4. One thread per model and 16 GiB
container memory limit. The run processed 12 single portraits and two
group scenes from the existing fictional r4 design assets. It matched
18/19 annotated boxes at IoU 0.5, with one miss and one unmatched
detection on the same group image. Four known probes ranked first and
four unknown probes were rejected across disjoint fictional splits.
There were two gallery identities per split. The browser journey used
the same real model bytes with fictional media and checked authenticated
upload, activation, one enrollment, a distinct known probe, an unknown,
three- and four-face images, a review queue, and People after restart.
No outside-browser requests were observed.

| Measured stage | YuNet/AuraFace CPU | Matched SCRFD/ArcFace |
| --- | --- | --- |
| Model load, pinned checks and runtime probe | 2.40 s | Unavailable |
| Detection p50 / p95, 14 inputs | 7.9 / 28.6 ms | Unavailable |
| Alignment and embedding p50 / p95, 18 matched faces | 210 / 215 ms | Unavailable |
| Photograph load, detection, quality and embedding p50 / p95 | 220 / 599 ms | Unavailable |
| Inference throughput | 3.55 photos/s | Unavailable |
| Real app ranking at two references, p50 / p95, eight probes | 3.1 / 4.1 ms | Unavailable |
| Process peak RSS before the synthetic scale test | 639 MiB | Unavailable |

The measurements describe one bounded run with an encrypted scratch
library. The raw linear search medians for 100, 1,000 and 10,000
synthetic references were 2.1, 23.1 and 239 ms over ten queries at each scale. The model files
total 260,926,740 bytes. The benchmark's local runtime report and results
are archived with the [Phase 2 evidence](https://github.com/suraj-singh12/sentri-face-edge/tree/evidence/model-neutrality/evidence/phase-2/p2.0-p2.3).
[P1.1](STATUS.md#partial-baseline) has historical Windows v3.0.0 controls
with different equipment and inputs. Its original results give context
only.

## P2.3 · Calibration

[`phase2-evaluation-v1`](../../models/phase2-evaluation-v1.json) is
pinned to both model hashes and the exact pipeline fingerprint. The
frozen provisional cutoffs are **Possible 0.65, Likely 0.80, Strong 1.00**.
These deliberately conservative settings exercise manual review and limit
strong suggestions while rights and representative scores are pending.
No identity was used to fit the settings. Photo review classifies the
existing ≥0.9999 duplicate tier before Strong. A repeat is a proposal and
the operator must still confirm the identity. Keep fit and held-out
results separate. The synthetic suite cannot calibrate this policy.

For actual calibration, agree to acceptable confident false identification
and review load with the owner, then use calibration identities only to
select tiers. Prefer the upper tail of the hardest-negative and unknown
top-score distributions at the intended gallery sizes. Confirm the
corresponding genuine rejection and ambiguity/review load, including
multiple independent references and low quality. Freeze thresholds,
denominators, data provenance and the pair identity before opening the
held-out scores. Estimate uncertainty by identity/capture clusters. For
scale, zero errors in about 3,000 *independent* trials is only enough for an
approximate one-sided 95% upper bound of 0.1%. Correlated pairs do not
supply that trial count. The immediate missing input is a reviewed,
authorized set of separate calibration and validation identities with
independent gallery/probe captures, held-out unknowns and challenging
lookalikes at meaningful gallery sizes. The matched pose study above
establishes feasibility for that limited population.

## Mac owner acceptance

Use a fresh checkout of the Phase 2 branch on macOS 14 or newer. Put an
existing arm64 Python 3.12 and Git on PATH. From that checkout, run:

```sh
./run-phase2.command
```

The first launch prepares a checkout-local Python virtual environment from
the existing lock and verifies the two publisher model files. It does not
require Node, sudo or a global Python package install. A local Python 3.12
installation is a prerequisite. The application opens at
`http://127.0.0.1:8767` in your browser. An occupied port can be changed
with `--port`. If the publisher hosts are unreachable, place your
directly obtained verified model files in `data/phase2/models/` and
rerun. `--prepare` prepares without starting the server. After preparation,
`./run-phase2.command --offline` verifies the local model files and
prevents pip from reaching an index.

1. Create a fresh local Administrator. In Model Setup choose the legal
   basis covering your intended use. Select
   `data/phase2/models/face_detection_yunet_2023mar.onnx`,
   `data/phase2/models/glintr100.onnx`, and
   `models/phase2-evaluation-v1.json`. Record the licence and confirm
   responsibility and activation. Follow the existing Keychain and Safety
   Copy prompts. This is existing source browser mode. The packaged
   product’s licence enforcement and offline policy remain separate.
2. In **Settings → System details → Face recognition**, verify
   **OpenCV YuNet + fal/AuraFace-v1** and **Evaluation only · phase2-evaluation-v1**.
3. With authorized test images, use **Check a photo** to create one person
   and complete review. Check an independent photo of that person, an
   unknown person, and a multi-face photo. Review proposals and verify an
   unknown is never silently enrolled.
4. Use **Review photos** for a small batch. Verify the expected queue,
   grouping and manual confirmation, then confirm the saved People view.
   Restart offline and check the person and pending review again.
5. Stop with Control-C. For disposal, run `./run-phase2.command --reset`
   and type `RESET-PHASE2`. This removes the checkout's
   `data/phase2/library` and its path-specific Keychain credentials.
   The verified model cache can be kept or removed from that checkout.
   For rollback, launch the original installation from its original
   checkout. Never move the evaluation library into it.

The launcher and normal source browser were exercised on Linux.
Mac instructions are prepared for the M3 test. Mac execution and
resource use are owner checks. The branch ends at P2.3. Reconcile the
official licence and notice custody, verify the owner workflows and
supply authorized evaluation assets before deciding on any further work.

## #197 and #198 · 20 December 2026

The [validation record](VALIDATION.md) reconciles the revised historical results with browser behavior. Check a photo can list Possible without giving it the primary slot. Use the prospective protocol for any new cohort. Commercial adoption remains on hold.

## #197 and #198 · Independent study checkpoint

[Independent follow-up](INDEPENDENT.md) verifies the .80 diagnostic bytes and policy. New photographic evaluation remains blocked. Read the [standalone report and aggregates](https://github.com/suraj-singh12/sentri-face-edge/tree/41bd592934d76278316cb58ae7ffa39fd97fbe3d/evidence/phase-2/p2.2-p2.3/2026-12-20-independent) for limitations and planned measures.

## Phase 2 qualification follow-up · 21 December 2026

[I8](INDEPENDENT.md#i8--qualification-follow-up-21-december-2026) separates enrollment, detection and recognition losses in the archived PICS run and locates the #199 failure at the staged upload hard link. [Standalone report](https://github.com/suraj-singh12/sentri-face-edge/tree/786f002dcbc61cd665a86061af5ee7638ab2ca1e/evidence/phase-2/p2.2-p2.3/2026-12-21-qualification-followups/report.html). Commercial adoption remains on hold.

## Phase 2 Mac preflight · 26 December 2026

[Mac preflight and condition bounds](INDEPENDENT.md#i9--mac-preflight-and-condition-bounds) · The launcher’s owner smoke profile uses 0.65 / 0.80 / 1.00. Record it separately from the research profile at 0.47 / 0.52 / 0.57. Do not start the launcher in a shared credential context or a personal browser. This preflight gives no native acceptance.

## Mac lab and Check score bands · 26 December 2026

[I10](INDEPENDENT.md#i10--mac-lab-and-check-score-bands) · The lab is available but the session cannot enforce its boundary. Check secondary scores below Possible separately from primary prompts. No Mac qualification or change to recognition behavior.

## Phase 2 hosted qualification · 26 December 2026

[I11 handoff](INDEPENDENT.md#i11--hosted-qualification-handoff) · The hosted arm64 job passed synthetic compatibility checks and the browser restart case. Keep the physical owner procedure open. The hosted test uses synthetic dev mode and a test credential backend, with no private models or images.
