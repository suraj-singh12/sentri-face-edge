# Phase 2 photographic readiness · 26 December 2026

Research branch `feature/issue-200-hosted-qualification` under #177 (#197, #211, #212,
#218). This record covers what can be recovered from earlier photographic work, which
new dataset to obtain, the exact InsightFace baseline inputs and the procedure for the
next private evaluation. **No photographs, identities, model weights or private
declarations were accessed, downloaded or created for this record.** Recognition
thresholds, detector arms and the evaluator gap are unchanged.

## M2 · Recovery of earlier photographic cohorts

The earlier runs used a Windows Server 2022 VM operated for the project by Devin.
That VM was not accessed. Its private folders, as recorded in #211, were
`C:\sfe-priv\raw-muct`, `C:\sfe-priv\cohort-muct`, `C:\sfe-priv\cohort-pics`,
`C:\sfe-priv\scratch-pics`, `C:\sfe-priv\results` and the environment `C:\sfe-trial-venv`.
Whether they still exist is unknown.

| Cohort | Official source | What the repository preserves | What is missing | Recovery verdict |
|---|---|---|---|---|
| MAPIR (historical, 16 people) | [Zenodo 10.5281/zenodo.4311765](https://doi.org/10.5281/zenodo.4311765), CC BY 4.0 | Archive SHA-256 `bd1002f2…eeef`, seed 177, pose targets, spacing and DCT duplicate rule in [`mapir.py`](../../qa-evidence/phase2/mapir.py); 768 RGB entries, 3 invalid boxes, 202 selected, 8 + 8 people ([R2 README](https://github.com/suraj-singh12/sentri-face-edge/blob/e895ae7a866cd6ac2b267407d912be1f54763059/evidence/phase-2/p2.2-p2.3/2026-12-20-r2/README.md)) | The manifest stores absolute file paths, so its digest depends on the private folder | **Reproducible re-derivation** from the public deposit once the archive digest matches. Not verified here: the deposit was not downloaded. Its people already informed the 0.80 arm and are ineligible for independent validation |
| MUCT (172 people qualified) | [github.com/StephenMilborrow/muct](https://github.com/StephenMilborrow/muct), five `muct-*-jpg-v1.tar.gz` plus landmarks. README forbids reproducing images and has no licence file | Counts (1,011 listed from 186 people, 219 near or mirror, 45 insufficient, 747 qualified), split sizes, private manifest digest `dd7712f5…5c1b` (#211), intake and screening code | Which 1,011 of 3,755 images were listed; source archive digests; the ZIP built from the tarballs; `plan.json` (ids, sessions, capture names, boxes, splits, roles, order); the box rule from landmarks; the original lock | **Not recoverable as the same cohort.** The manifest bytes embed unrecorded plan strings, so a rebuild cannot be proven identical. An equivalent cohort can be rebuilt only as a newly registered exploratory cohort |
| PICS Aberdeen + Iranian + Pain (135 people qualified) | [pics.stir.ac.uk 2D face sets](https://pics.stir.ac.uk/2D_face_sets.htm): `Aberdeen.zip`, `Iranian.zip`, `pain.zip`. States "free for research use" only | Counts, merges (`if1a`, `if3a`, `if4a`), exclusion of `clean_adrian1.jpg`, manifest digest `e42b9997…dab0` pinned in [`historical_replay.py`](../../qa-evidence/phase2/historical_replay.py) | Zip digests; the Haar box generator and its 25 centred fallbacks; `plan.json`; label review of Aberdeen `first_last` names (P2Q-04); the original lock | **Not recoverable as the same cohort.** Same reason as MUCT. Validation 77-person unknown results stay quarantined |

Records that exist for all cohorts: the screening contract (exact hash, capture reuse,
DCT near and mirrored match on frames and crops) in [`prepare_independent.py`](../../scripts/prepare_independent.py)
and [`validate.py`](../../qa-evidence/phase2/validate.py), the 20/80 person split rule and
the nested gallery rules in [I0](INDEPENDENT.md#i0--protocol-before-new-inference).
Missing for all cohorts: a first-party owner authorization record, custodian receipt
and prior-participant exclusion record (P2Q-06).

**Only route to the original cohorts.** The owner asks the VM operator whether the
folders above survive. If they do, the operator copies `manifest.json`,
`protocol.lock`, `plan.json`, the photo tree and the result JSON files to an
owner-controlled encrypted machine, never to GitHub, and the replay follows the
[private replay procedure](https://github.com/suraj-singh12/sentri-face-edge/blob/004d1e8a4a0db1bc801525b3a514643e0bb74aec/evidence/phase-2/p2.2-p2.3/2026-12-26-hosted-qualification/README.md#private-exploratory-replay--197-211-218).
The PICS manifest must hash to the pinned digest and the MUCT manifest to `dd7712f5…`.

**Evidence needed for an equivalent exploratory cohort.** Source archive digests,
the exact listing rule, a committed plan generator with its seed, the box rule,
custodian label review, the owner's authorization in the owner's own words, and a
new registration that states the cohort is historical and not independent.

## M3 · Dataset acquisition shortlist

Investigated in this assignment: NIST Color FERET, Notre Dame CVRL FRGC v2.0, Notre
Dame ND-TWINS-2009-2010 and Idiap MOBIO. This environment's direct page fetches
returned HTTP 403, so the findings below come from the publishers' own pages and
licence documents as indexed by search, plus earlier audits I1 and I5. **Read the
full agreement before signing; nothing below is legal advice or a licence grant.**
Earlier rejected sources were not searched again: SCface (single day), CVL (single
session), KDEF (70 people, non-commercial only), AR (certificate expired), Multi-PIE
(host unresolved, historically fee-based), FEI (page removed) and Stirling ESRC.

| Rank | Dataset | Why |
|---|---|---|
| 1 | **Color FERET** (NIST) | Largest free multi-day source with an agreement that names companies as eligible requesters |
| 2 | **FRGC v2.0 stills** (Notre Dame) | Many sessions per person with controlled and uncontrolled lighting; needs an institutional request |
| 3 | **ND-TWINS-2009-2010** (Notre Dame) | Targeted identical-twin negatives, the failure mode seen on MUCT |

### 1 · Color FERET

- **Source:** [NIST Color FERET](https://www.nist.gov/itl/products-and-services/color-feret-database) · [Release agreement](https://www.nist.gov/document/colorferetreleaseagreementpdf)
- **Composition:** 11,338 colour images of 994 people at 512×768, 13 pose categories
  including frontal pairs with different expressions, collected December 1993 to August 1996.
- **Sessions:** a subset of people were photographed again on later days (FERET
  "duplicate" sets), giving true multi-day probes for those people.
- **Permitted use:** released case by case to face-recognition researchers. No further
  distribution, publication or copying, including to other units of the requesting
  university, organisation or company.
- **Access:** email `colorferet@nist.gov` asking for a download account, sign and return
  the release agreement, then download (roughly 8 GB by third-party reports).
- **Approval:** the owner signs for the requesting organisation. No institution letter
  is indicated for this dataset.
- **Private local evaluation:** yes, within the agreement on the requester's machine.
- **Hosted evaluation:** no. A hosted runner is a further copy outside the agreement.
- **Suitability:** high. Over 100 identities with multiple photos, pose and expression
  variation, multi-day probes, and enough people to withhold several hundred unknowns.
  Limits: 1990s film scans, controlled studio lighting, limited demographic balance.
- **Effort:** request turnaround unknown (days to weeks); one plan generator mapping
  FERET ground truth to `plan.json`, about one engineering day; intake and freeze, hours.

### 2 · FRGC v2.0 still images

- **Source:** [Notre Dame CVRL data](https://cvrl.nd.edu/projects/data) · [FRGC v2.0 licence](https://cvrl.nd.edu/media/django-summernote/2018-09-19/c7654649-5277-4d8c-b069-483d8ffa3039.pdf) · [NIST FRGC](https://www.nist.gov/programs-projects/face-recognition-grand-challenge-frgc)
- **Composition (publisher-reported, confirm in the release):** validation partition of
  466 people and 4,007 subject sessions; each session has controlled and uncontrolled
  stills and a 3D scan.
- **Sessions:** many sessions per person across an academic year; uncontrolled stills
  in hallways and outdoors give realistic lighting.
- **Permitted use:** research by the licensee; no redistribution in whole or part.
- **Access:** written request from the researcher's institution to the UND principal
  investigator, signed licence, then electronic delivery.
- **Approval:** institutional signatory required.
- **Private local evaluation:** yes for the licensee. **Hosted:** no.
- **Suitability:** very high for session separation and lighting; large download; images
  may contain one face with background, which the existing importer accepts.
- **Effort:** weeks for institutional signature; one plan generator.

### 3 · ND-TWINS-2009-2010

- **Source:** [Notre Dame CVRL data](https://cvrl.nd.edu/projects/data) · [Licence](https://cvrl.nd.edu/media/django-summernote/2018-09-19/7ffbdf5c-6c44-4df3-b32f-de72deb63c59.pdf) · [NIST catalogue entry](https://tsapps.nist.gov/BDbC/Search/Details/368)
- **Composition:** 24,050 colour photos of 435 attendees of the 2009 and 2010 Twins Days
  festivals, Nikon D90, indoor and outdoor natural light.
- **Sessions:** two festival years; some people attended both.
- **Permitted use, access, approval, hosted:** as for FRGC (Notre Dame and West Virginia
  University copyright, institutional request, no redistribution, no hosted copies).
- **Suitability:** a supplement for twin and lookalike false-match measurement, not the
  primary benchmark.
- **Effort:** as for FRGC; can share one institutional request.

**Not shortlisted:** MOBIO has 150 people and 12 sessions over 18 months, but is video
from phones and laptops. Frame extraction creates derivatives that the single-photo
importer does not accept as originals, and Idiap distributes under an EULA signed by
permanent staff of an institution. Reconsider only if the owner's institution can sign
and the EULA permits frame extraction and identification.

**Preparation in this environment:** none of the three permits download or processing
here. Every dataset needs a signed agreement first.

## M4 · InsightFace baseline checklist (#212)

| Bundle file | Upstream file | Upstream archive | SHA-256 |
|---|---|---|---|
| `detector.onnx` | `det_500m.onnx` (SCRFD-500MF) | InsightFace v0.7 `buffalo_s.zip` | `5e4447f50245bbd7966bd6c0fa52938c61474a04ec7def48753668a9d8b4ea3a` |
| `recognizer.onnx` | `w600k_r50.onnx` (ArcFace R50) | InsightFace v0.7 `buffalo_l.zip` | `4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43` |
| `calibration.json` | `git show HEAD:models/calibration.json` (LF bytes) | this repository | `37e4b50752594e7474db5f6a7de461c2eedfb90c62c9e16a0bd013e22a984dff` |
| `model-usage.json` | the operator's own declaration | written by model setup | fields checked, no fixed digest |

- **Layout:** four flat files in `$PRIVATE/base/`. Expected embedding space
  `077ea1d5b5591fab04394645ff15822f3b98af699403a5b59e22c7d04a5a242b`, pipeline
  `scrfd-arcface-cpu-v1`, detector confidence 0.55 at 640×640, tiers 0.40 / 0.50 / 0.60.
- **Official acquisition:** the InsightFace model zoo release assets for v0.7
  (`buffalo_l.zip`, `buffalo_s.zip`) linked from the
  [InsightFace README](https://github.com/deepinsight/insightface/blob/c183a873e3c9e049d384ecb4c819da0da9b3084b/README.md#license).
- **Use conditions:** the publisher limits the released pretrained weights to
  non-commercial research. Whether a benchmark for a commercial product qualifies is
  the owner's decision, or the owner obtains a commercial licence from InsightFace.
- **Verification commands (offline):**
  `python scripts/verify_baseline_bundle.py "$PRIVATE/base"` then
  `python scripts/verify_baseline_bundle.py "$PRIVATE/base" --engine`. Exit 0 means ready.
  It checks both weights, the LF calibration, the declaration fields, the declared
  hashes and, with `--engine`, the embedding space on a disposable empty library.
  From this revision it also refuses a copy of the tracked development record
  `models/model-usage.json`, which is not an operator declaration.
- **Existing local bundle:** an owner installation activated with these two InsightFace
  files (for example `%LOCALAPPDATA%\SentriFace-Dev\models` or
  `~/Library/Application Support/SentriFace-Dev/models`) can supply byte-identical
  weights. The verifier accepts them only if the hashes match. Its old declaration
  covered product use, not this comparison. Make a new declaration.

**Owner checklist, once:**

1. Decide and record in #212 that this paired comparison is permitted under the
   InsightFace terms, or that a licence covers it. Give a non-sensitive reference.
2. On the private evaluation machine, obtain `buffalo_s.zip` and `buffalo_l.zip` from the
   official release, or copy the two files from an existing owner installation.
3. Write the bundle with the existing model setup, never by hand:
   ```sh
   git show HEAD:models/calibration.json > "$PRIVATE/calibration-src.json"
   PYTHONPATH=src python -m sentriface.model_setup --models-dir "$PRIVATE/base" \
     --detector-source "$PRIVATE/det_500m.onnx" --detector-sha256 5e4447f50245bbd7966bd6c0fa52938c61474a04ec7def48753668a9d8b4ea3a \
     --recognizer-source "$PRIVATE/w600k_r50.onnx" --recognizer-sha256 4c06341c33c2ca1f86781dab0e829f88ad5b64be9fba56e56bc9ebdefc619e43 \
     --calibration-source "$PRIVATE/calibration-src.json" --calibration-sha256 37e4b50752594e7474db5f6a7de461c2eedfb90c62c9e16a0bd013e22a984dff \
     --usage-basis noncommercial-research --authorized-by "OWNER NAME" --accept-model-responsibility
   ```
4. Run both verifier commands and post only `ready: true` or the `missing` list to #212.
5. Never commit, upload or attach the weights, the declaration or local paths.

## M6 · Next private evaluation procedure

One owner-controlled offline machine (Windows x64 or Apple silicon), Python 3.12,
an encrypted owner-only folder outside every Git checkout, one CPU thread. Run every
command from a fresh checkout of this research branch.

**Minimum private inputs:** (a) a signed dataset agreement and the downloaded archive,
(b) a reviewed `plan.json` built from the publisher's ground truth by a committed
generator, (c) a custodian exclusion receipt stating that no MAPIR, MUCT or PICS person
or derivative is included, (d) the candidate weights, (e) for the paired arm, the #212
bundle and declaration.

**Owner actions:** sign the dataset agreement, record authorization in #211 in the
owner's own words, approve targets and policy (#197, #198, [policy package](RECOGNITION_POLICY.md)),
decide the #212 use basis, and run or supervise the private machine.

| Step | Purpose | Command or tool |
|---|---|---|
| 1 | Environment | `python -m venv "$VENV"`, `python -m pip install -c requirements-release.lock ".[test,qa]" requests psutil==7.2.2`, `python -m pip check` |
| 2 | Tool self-test | `python -m pytest -q tests/test_independent_intake.py tests/test_phase2_independent.py tests/test_phase2_validation.py tests/test_phase2_comparison.py tests/test_phase2_funnel.py tests/test_verify_baseline_bundle.py` |
| 3 | Candidate models | `python scripts/prepare_phase2_models.py "$PRIVATE/weights"` once, then `--offline`; Windows: `scripts\prepare_independent.ps1 -PrivateDir … -PrepareModels` |
| 4 | Baseline models | [M4 checklist](#m4--insightface-baseline-checklist-212); skip for candidate-only |
| 5 | Intake, identity and session separation | Stage `plan.json` (and `source.zip`), run `python scripts/prepare_independent.py "$PRIVATE"` ([I4](INDEPENDENT.md#i4--private-intake-for-211-21-december-2026)). It rejects person or session leakage across splits and roles |
| 6 | Duplicate and leakage screening | Same run: exact, capture and DCT near or mirrored matches; review `screening.json` and `exclusions.json` privately |
| 7 | Freeze | `python qa-evidence/phase2/validate.py "$M" "$L" --freeze` before any model loads. Record the manifest digest and allowed gallery sizes privately and post counts only |
| 8 | Historical exploratory replay (optional) | Only with the original MUCT or PICS manifest and lock: `historical_replay.py` per the [private replay procedure](https://github.com/suraj-singh12/sentri-face-edge/blob/004d1e8a4a0db1bc801525b3a514643e0bb74aec/evidence/phase-2/p2.2-p2.3/2026-12-26-hosted-qualification/README.md#private-exploratory-replay--197-211-218). Never counts as independent |
| 9 | Fresh independent validation | [I2 loop](INDEPENDENT.md#resume-commands): calibration split first, then validation, each locked gallery size |
| 10 | Candidate-only or paired | `ARMS="candidate_090 exploratory_080"`, or with #212 ready `ARMS="baseline candidate_090 exploratory_080"` on the same lock |
| 11 | Performance | Recorded per run by `validate.py`: stage times, early exits, peak RSS. Keep one process per arm, split and size |
| 12 | Sanitized report | Review small cells, then archive only aggregate JSON on a new evidence branch with `SHA256SUMS`; never raw results, ids or paths |

Do not tune thresholds after step 7. A policy experiment from the
[decision package](RECOGNITION_POLICY.md) runs on the calibration split or a separately
registered exploratory cohort, never on the validation split that decides adoption.
