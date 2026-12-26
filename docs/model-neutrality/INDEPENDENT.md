# Independent Phase 2 comparison · prospectively specified 20 December 2026

## I0 · Protocol before new inference

Isolated branch `feature/issue-197-independent-trial`, stacked on #209
18e37fe8a7924ea053051deb24cd8881d345ccec. #195 remains at
ec93a0000450244a4503c508d89dc893316d71fc. #177, #197 and #198 are open.
[Previous handoff](VALIDATION.md) and [corrected R2](https://github.com/suraj-singh12/sentri-face-edge/tree/e895ae7a866cd6ac2b267407d912be1f54763059/evidence/phase-2/p2.2-p2.3/2026-12-20-r2)
verified against the live heads and all 13 archived checksums. No new
participant scores accessed. [Frozen inputs](../../qa-evidence/phase2/independent-v1.json)
include every model digest, space, evidence profile and effective trial profile.

The R2 0.80 diagnostic rebound evaluation v1, rebuilt its library and
**separately fit** conservative thresholds. Both calibration and validation
records for that run give .47/.52/.57 and a .21 gap, exactly as for .90.
The diagnostic source profile (3a55225e…) is not the conservative application
profile. #209 encodes the fitted tiers directly into a disposable profile
(e85e4776…) for the .80 space bf3b350b…. Never relabel an existing library.
The .90 space stays fec6404e…. InsightFace keeps its original cuts and no gap.
No fitting, parameter search or adjustment after final access.

### Unit, eligibility and partition

Require documented biometric research permission for this project and
processing environment, local custody, independently reviewed identity, box,
session and capture labels, and documented exclusion of MAPIR participants,
all prior evaluation identities, files and derivatives. No web scraping.
The custodian must check overlaps privately. Distinct dataset names are
insufficient. Use oriented upload-equivalent images and the [M3 screening
contract](VALIDATION.md). Reject hash duplicates and DCT near matches
(including mirrored crops and whole frames), review related files manually.

Partition before scoring. Allocate disjoint people to a calibration dry run
and final validation (target 20/80 by person). Keep all identities from
a group photo together. Use independent capture sessions for enrollment
and probes. Use one frontal and, if available, one oblique GOOD reference
attempt per enrolled person. Keep every failed attempt. Fixed known subjects,
unknown subjects and probes across each split's nested gallery sizes. Include
all known people first and add gallery-only distractors in the custodian's
precommitted order. Aim for 10, 50, 100 and full gallery, omitting impossible
sizes. Full gallery is primary. No relabeling unenrolled knowns as unknowns.
Commit counts, sampling frame and exceptions before any photographic trial.
The private manifest lock binds the exact partition, ordered sources and
machine runtime. No person or image keys in public artifacts.

### Measurement and decision

One process and new encrypted store per engine, split and gallery size on
identical single-thread CPU hardware. Same images, probe order and reference
attempts. Use #209 preprocessing, IoU ≥.50 one-to-one detection, extras,
five unique eligible people ranked by best-reference cosine. Measure all
attempts, successful calls and early exits separately, peak process RSS,
pair distributions and FMR/FNMR per reference, rank 1/5, wrong-person
suggestions, rejection and deferral by capture condition. Count every
known or unknown attempt in FNIR or FPIR respectively. Show scored-only
denominators too. Compare primary Check a photo (Likely), Possible eligibility
before margin and final evaluator separately. Queue eligibility is a proxy
on single probes. Group and draft outcomes can differ. Duplicate ≥.9999
precedes Strong. No automatic association.

Resample connected components of probe identities sharing a capture, keeping
all sessions together, conditional on a fixed gallery. Report cluster counts
and 2,000-draw percentile intervals. Do not use an all-zero bootstrap as
proof of safety. For independent unknowns, a one-sided 95% exact zero-event
bound ≤.001 needs at least 2,995 independent trials. Report independently
sampled index searches separately from clustered all-search rates. If
independence is unverified, withhold the safety conclusion.

Proposed engineering targets, pending owner approval, are detection ≥99%,
FNIR ≤5%, one-sided 95% FPIR upper bound ≤0.1% and mandatory human confirmation.
No commercial adoption, release or redistribution. Baseline authorization
is separate. If infeasible, archive exact blockers and complete independent
engineering checks without substituting fictional results.

## I1 · Data and model access audit

**No admissible cohort.** The Cloud machine has no authorized inventory,
private cross-study exclusion record or participant-level MAPIR crosswalk.
The archived counts cannot verify a person's absence. A new inventory must
come with a custodian's private exclusion check, or independently documented
non-overlap. Do not acquire prior face templates to make this comparison.
No photographic data were downloaded, processed or scored in this follow-up.

| Source reviewed | Research value and actual access finding |
|---|---|
| [Sony FHIBE](https://github.com/SonyResearch/fhibe_evaluation_api/blob/0afa53322f3a6073d166d39015ccce36c5a0eed9/README.md) | Approximately 10,000 one- or two-person images. The authors describe verification and require the latest version because consent can be withdrawn monthly. [Registration](https://fairnessbenchmark.ai.sony/register) blocked. The software licence does not establish permission for this open-set identification task. Recheck version, use scope, independent sessions and withdrawal handling. An aligned derivative is not a second capture. |
| [Idiap MOBIO](https://github.com/bioidiap/bob.db.mobio/blob/9dd6fa0ea3c3e9b7cc52f7297364f967f3d2ca11/doc/guide.rst) | Prioritize session variation. The authors' protocol package directs researchers to [Idiap](https://www.idiap.ch/dataset/mobio) for the original data. No agreement or local copy. Check whether frame extraction and identification are permitted. |
| [Multi-PIE](https://github.com/bioidiap/bob.db.multipie/blob/874b75636f71150b762b5fa0f5c31057900b9d34/doc/guide.rst) and [SCface](https://github.com/bioidiap/bob.db.scface/blob/036167140683fcd5ef10880f365a65bcfbdcb914/doc/guide.rst) | Investigate pose, lighting and camera variation respectively. The protocol packages provide interfaces only. [Multi-PIE](https://www.multipie.org/) and [SCface](https://www.scface.org/) terms and no-cost eligibility could not be established. |
| [Color FERET](https://www.nist.gov/itl/products-and-services/color-feret-database), [AT&T/ORL](https://www.cl.cam.ac.uk/research/dtg/attarchive/facedatabase.html), [FEI](https://www.fei.edu.br/~cet/facedatabase.html) | Publisher documentation unreachable. No verified terms covering this use, session inventory or participant exclusion evidence. Do not rely on repackaged samples. |
| [Human similarity judgments](https://github.com/AliMoharramipour/Human-Face-Similarity-Judgment-Dataset/blob/63ece015cdecf15e20876846baa5c84f23a5cb2d/README.md) | Possible lead for hard negatives only. Repeated sessions refer to raters, not repeat captures of the depicted subjects. Source databases require separate access review. No verified challenging negatives. |

The Cloud CONNECT proxy returned 403 on the listed publisher portals
including on retry. No host grants changed. This describes this environment,
not a publisher refusal. Reproduce with the metadata-only command below
for each linked provider page. No mirrors, participant images, logins,
applications or licence acceptances were used.

~~~sh
curl -sS --max-time 15 -o /dev/null -w '%{http_code}\n' "$PROVIDER_PAGE"
python scripts/prepare_phase2_models.py "$PRIVATE/weights" --offline
~~~

YuNet and AuraFace sizes and hashes passed offline verification. The
[InsightFace licence](https://github.com/deepinsight/insightface/blob/c183a873e3c9e049d384ecb4c819da0da9b3084b/README.md#license)
limits pretrained models to non-commercial research. There is no authorized
local SCRFD-500MF / R50 quartet or operator declaration for this comparison.
A reachable release URL does not establish that this project qualifies.
No baseline weights were fetched or authorization asserted. Reuse an
authorized local bundle in a permitted environment after verification.
No baseline substitution. The candidate-only study also needs data clearance.

Next run evaluator regressions and reconcile prior aggregates only.
Photographic partitions, participant counts and the private lock remain
unset until a reviewed cohort exists. No approval inferred.

## I2 · Evaluator and replay

[Prospective runner](../../qa-evidence/phase2/validate.py) ·
[Statistics](../../qa-evidence/phase2/trial.py) ·
[R2 reconciliation](../../qa-evidence/phase2/trial_record.py) ·
[Data prerequisite #211](https://github.com/suraj-singh12/sentri-face-edge/issues/211) ·
[Baseline prerequisite #212](https://github.com/suraj-singh12/sentri-face-edge/issues/212).

The original bootstrap treated different people from a shared image as
independent clusters. Resample each connected set of people and captures,
including transitive connections across sessions. Chunking the bootstrap
preserves the previous seed and draw order while limiting temporary memory.
Withhold degenerate intervals. This does not address dependence between
otherwise disconnected people, gallery sampling, site effects or biased
sampling. Report the effective cluster count. Do not pool nested galleries.

For the full validation gallery, take the first unknown search in the locked
order per connected component before examining any outcomes. Include misses.
Only set independent_review.independent_index_sampling_verified to true if
a custodian verified an independent sampling design and preregistered order.
Only then report the one-sided 95% Clopper–Pearson bound on that index sample.
It does not apply to the repeated-search population. Unknown acquisition failures
and scored-only rates are separately visible. Summaries are private until
reviewed for small cells. No individual predictions, raw scores or IDs in JSON.

Check primary is independently reconstructed from Likely and cross-checked
against engine decisions and API eligibility. Possible without a gap
estimates threshold eligibility only. Queue group behavior is not replayed.
Evaluator review includes deferrals. Its correct suggestions exclude them.
No new product logic. Forty fixed bins summarize pair scores. Timings separate
no detection, incomplete localization, input errors and all labels scored.
Peak RSS covers the isolated process including preflight and statistics.

### Resume commands

Use a fresh checkout with the approved bundles, private reviewed manifest
and Python dependencies from the [#209 evidence](https://github.com/suraj-singh12/sentri-face-edge/tree/5c4d5d790b5332c25e8fd15c07bac57b3ec43a71/evidence/phase-2/p2.2-p2.3/2026-12-20-validation).
The preflight prints the allowed gallery sizes. Specify exactly those
sizes for the selected split. Use the full gallery as primary. Preserve
the local freeze and all results, including failures. Never mix different
locks or operating systems. Resolve #211 before the candidate arms and
#212 before adding the baseline. Run once per authorized split.

~~~sh
set -euC
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
V=qa-evidence/phase2/validate.py
M="$PRIVATE/manifest.json"
L="$PRIVATE/protocol.lock"
# Once, before any scoring. Record the split sizes and approvals first.
python "$V" "$M" "$L" --freeze
# Set SPLIT and SIZES from the preflight. Run calibration before final validation.
# ARMS="baseline candidate_090 exploratory_080" for the complete comparison.
for size in ${SIZES:?}; do
  for arm in ${ARMS:?}; do
    bundle="$PRIVATE/candidate"
    if [ "$arm" = baseline ]; then bundle="$PRIVATE/base"; fi
    python "$V" "$M" "$L" --config "$arm" --gallery-size "$size" \
      --bundle "$bundle" --scratch "$PRIVATE" --split "${SPLIT:?}" \
      > "$PRIVATE/$SPLIT-$size-$arm.json"
  done
done
~~~

No private lock created in this workspace. Both candidate workers passed
with existing fictional controls in separate Linux processes. The exact
R2 diagnostic calibration digest regenerated from the original evaluation
profile. This verifies the rebound bytes and policy, without claiming new
accuracy. The next action is authorized custody and eligibility screening,
not another replay of the exploratory cohort.

## I3 · Handoff

**A · Candidate warrants further qualification only.** The existing .80
result still falls ten correct prompts short of the proposed FNIR goal on
65 known attempts. The data do not show whether the advantage over .90
generalizes. Do not alter default behavior or promote the candidate.
[Permanent report, machine-readable aggregates and commands](https://github.com/suraj-singh12/sentri-face-edge/tree/41bd592934d76278316cb58ae7ffa39fd97fbe3d/evidence/phase-2/p2.2-p2.3/2026-12-20-independent)
record 76 focused passes and two separate fictional worker configurations
on Linux, including synthetic Chromium. No hosted qualification claimed.

Resume after the [I0 registration](https://github.com/suraj-singh12/sentri-face-edge/commit/4a8576e91f5dac4d1e173e8576ed4f921c7ac04d),
[I1 access audit](https://github.com/suraj-singh12/sentri-face-edge/commit/dc9f5d320a97f5d260d92ab0fe2c1dab1b150cc5)
and [I2 evaluator](https://github.com/suraj-singh12/sentri-face-edge/commit/8f23ac0cc7665d6de18172b15a455b67bf1c1915).
Only tests, research tools and engineering records changed. Product README,
operator guidance, licensing, storage and distribution remain unchanged.
Do not repeat R2 or tune against either historical partition. Obtain the
two private prerequisites, agree targets, document eligible counts and
apply the local freeze before first inference.

## I4 · Private intake for #211 (21 December 2026)

At #213 667d8a642b96b0c560e5188cde1aefcc95985086, five further
metadata checks stopped at CONNECT 403. Zero photographs or identities.
No study lock, independent metrics or model access. Keep #177, #197,
#198, #211 and #212 open. Research-only changes leave product docs,
recognition and the I0 code pins unaffected.

Use [the intake tool](../../scripts/prepare_independent.py) on an approved
private machine. The next input is a custodian-issued package for a consented
cohort or licensed deposit. Require explicit offline 1:N authority for this
project and machine, current version, retention, deletion and withdrawal
rules, and independent exclusion of all prior participants and derivatives.
Do not infer any of these from a licence on code. Keep all files, terminal
output and errors private. Use a new encrypted owner-only directory outside
all repositories, with no symlinks. Recheck authorization before each run.
Remove withdrawn data and invalidate affected locks per the custodial agreement.

Supply private plan.json as a JSON object with these fields. This ordered
index must come from reviewed annotations. No public identity list or automatic
assertion of consent. Only single-person, original oriented photos are supported
by this importer. Use the existing group protocol separately for group images.

* version, custody, exclusion_receipt are nonempty strings identifying the
  deposit and private records. archive_sha256 is the lowercase ZIP digest.
  Provide url (direct HTTPS without redirects or credentials) or stage
  source.zip locally. Only trusted archives are supported.
* biometric_use_authorization contains reviewed (boolean) and reference.
  independent_review contains I0 booleans absent_from_prior_studies,
  labels_verified, sessions_verified, derivatives_excluded and
  genuine_photos_verified. All require affirmative review. Leave
  independent_index_sampling_verified absent unless I2 is satisfied.
* rows is an ordered list, one per photograph. Each has member (ZIP name),
  sha256 (original bytes), id (stable private string), capture (unique
  string), session (string), split (calibration or validation), role
  (gallery, known or unknown), reviewed (boolean), condition (validate.CONDITIONS),
  box (integer x,y,width,height in oriented pixels). Use exclude for a private
  rejection reason, including unusable, manipulated or related captures.
  Review identity, all boxes, quality, session and provenance before intake.
  Preassign people 20/80 across splits with both knowns and unknowns in each.
  Order frontal then optional oblique references, probes and distractors
  prospectively. First occurrence determines person order, then up to two
  references and remaining probes in input order up to ten photos per person.
  Gallery-only distractors do not count toward the 30 known + 20 unknown
  minimum across splits. Keep five or more usable photos per study subject.
  Do not replace failed enrollment attempts after scoring.

~~~sh
# Python 3.12, from the trial branch root
python -m venv /tmp/trial
. /tmp/trial/bin/activate
python -m pip install -r requirements-test.txt onnxruntime requests pynacl argon2-cffi keyring
python -m pytest -q tests/test_independent_intake.py tests/test_phase2_independent.py
# Set PRIVATE to the approved directory containing plan.json
python scripts/prepare_independent.py "${PRIVATE:?}"
~~~

Rerun the last command after interruption (at most twice, never retry 403).
A server ignoring Range restarts at zero. Inspect incorrect partial files
privately. A changed plan requires a fresh directory. provenance.json binds
the plan and archive. inventory.json counts indexed members only, with
split counts and exclusions. exclusions.json records reasons. Inspect
screening.json and review all near matches privately. Ordered filtering
is conservative and may exclude related frames even when a face fails later.
Only manifest.json passing I0 screening and the minimum can proceed. Record
its printed digest privately. Report eligible counts, coverage gaps and
exceptions before I2 freeze. Use I2 commands unchanged, setting
ARMS="candidate_090 exploratory_080" if only candidate access is authorized.
No validation benchmark until the independent review is complete.

## I5 · Windows connectivity and dataset access audit (21 December 2026)

Verified on Windows Server 2022 from `feature/issue-197-independent-trial` at
`d8c5209519fa667b2eb096cd3b40cc4ec4f11dc9`. Unlike the Linux Cloud environment,
Windows has direct outbound connectivity (no CONNECT 403 proxy block). Zero
photographs were downloaded, qualified or scored; no agreement was accepted and
no authorization, custody declaration or prior-study exclusion receipt was
fabricated.

### Initial five leads from #211

| Endpoint | Windows result | Access / eligibility finding |
|---|---|---|
| `https://cswww.essex.ac.uk/mv/allfaces/` | DNS NXDOMAIN (`curl (6)`) | Host does not resolve (retired/unavailable). |
| `https://www.anefian.com/research/face_reco.htm` | HTTP 200 (JS bot challenge) | Returns an automated verification interstitial (`One moment, please...`); not bypassed. |
| `https://www.face-rec.org/databases/PUT/` | HTTP 404 | Host reachable; dataset path not found. |
| `https://pics.stir.ac.uk/2D_face_sets.htm` | HTTP 200 (reachable) | Lists `Aberdeen.zip` (90 subjects, 687 colour images) and `nottingham_originals.zip` (71 subjects, 495 monochrome). Homepage states only "free for research use" with no dataset-wide biometric/1:N consent or licence terms, no withdrawal/deletion rules, no commercial-R&D clearance, no verified multi-session metadata and no MAPIR exclusion evidence. |
| `https://www2.ece.ohio-state.edu/~aleix/ARdatabase.html` | TLS expired (`curl (35)`) | Host reachable; expired server certificate (`SEC_E_CERT_EXPIRED`). |

### Additional publisher and repository checks

| Source | Windows result | Access / eligibility finding |
|---|---|---|
| Sony FHIBE (`https://fairnessbenchmark.ai.sony/register`) | HTTP 200 | Requires account registration and agreement acceptance. |
| Idiap MOBIO (`https://www.idiap.ch/en/dataset/mobio`) | HTTP 200 | Requires institutional EULA / access request. |
| NIST Color FERET (`https://www.nist.gov/itl/products-and-services/color-feret-database`) | HTTP 200 | Requires emailing `colorferet@nist.gov` and accepting the NIST Release Agreement. |
| SCface (`https://www.scface.org/`) | HTTP 200 | Requires formal cover letter and signed Release Agreement. |
| Multi-PIE (`https://www.multipie.org/`) | DNS NXDOMAIN | Host does not resolve. |
| FEI (`https://www.fei.edu.br/~cet/facedatabase.html`) | HTTP 200 redirect | Redirects to `https://portal.fei.edu.br/`; dataset page removed. |
| Stirling ESRC 3D/2D (`https://pics.stir.ac.uk/ESRC/index.htm`) | HTTP 200 | Requires signing, scanning and emailing `license agreement.pdf`. |
| CVL (`http://www.lrv.fri.uni-lj.si/facedb.html`) | HTTP 200 | 114 subjects × 7 images; requires emailing author to sign a licence agreement. |
| KDEF (`https://kdef.se/`) | HTTP 200 | 70 subjects × 2 sessions; requires registration (`/download-2/register`) and limits use to non-commercial scientific research only. |
| MUCT (`https://github.com/StephenMilborrow/muct`) | HTTP 200 (`milbo.org` timed out) | 276 subjects, 3,755 images; no `LICENSE` file in repository, privacy notice only in `README.txt`, single-sitting multi-camera capture (not independent sessions). |
| Zenodo / Harvard Dataverse / Figshare open-access search | HTTP 200 | `ChokePoint` (`zenodo.org/records/815657`) is `cc-by-nc-4.0`, video frames and <50 subjects; `BIF-Face` (`19878174`) and `Chattanooga Faces` (`doi:10.7910/DVN/GZQFEH`) are synthetic; `TriModal` (`7994645`) is detection-only; `Ahmad Ilham` (`7437652`) lacks consent/session provenance. |

### Windows environment, baseline (#212) and reusable entry point

* **Baseline (#212):** Zero `.onnx` files and no local `model-usage.json` or
  operator non-commercial declaration exist on the Windows VM. InsightFace
  remains unavailable; candidate-only execution (`candidate_090 exploratory_080`)
  remains ready once #211 is cleared.
* **Windows entry point:** Added [scripts/prepare_independent.ps1](../../scripts/prepare_independent.ps1)
  to enforce an owner-only private directory outside Git, create/reuse an
  isolated Python 3.12 virtual environment (installing `psutil` for Windows
  peak working-set measurement alongside the I4 dependencies), optionally
  prepare pinned YuNet + AuraFace candidate weights (`-PrepareModels`), and
  invoke `scripts/prepare_independent.py` resumably. Note: the Windows VM
  currently has Python 3.13 preinstalled; install Python 3.12 for
  `requirements-test.txt` (`numpy<2.0`) wheel compatibility.
* **Blocker to clear:** An operator/custodian must select and obtain an
  authorized multi-session photographic cohort (for example by completing a
  required institutional agreement such as Color FERET, MOBIO, SCface, CVL or
  Stirling ESRC, or supplying a consented local cohort), verify prior-study
  non-overlap including MAPIR, stage `plan.json` (and `source.zip` if local)
  in an approved encrypted owner-only directory, and run:

~~~powershell
.\scripts\prepare_independent.ps1 -PrivateDir C:\sfe-private\cohort-01 -PrepareModels
~~~

## I6 · Windows MUCT candidate-only benchmark results (21 December 2026)

Following explicit operator authorization by `suraj-singh12` on 21 December 2026
for private offline candidate-only evaluation on the **MUCT Face Database**
(`github.com/StephenMilborrow/muct`, University of Cape Town, 2008) with
documented single-sitting and license-file caveats, the first Phase 2
independent photographic benchmark was executed on Windows Server 2022 under
Python 3.12.10 (`C:\sfe-trial-venv`, single-thread CPU, isolated encrypted
SQLCipher store per process).

### Cohort intake and freeze

* **Source:** 5 official MUCT JPG tarballs (`muct-a`..`e-jpg-v1.tar.gz`) +
  `muct-landmarks-v1.tar.gz` (76 human-annotated landmarks; mirrored `ir*` files
  excluded before staging). Stored exclusively outside Git in owner-only NTFS
  directories (`C:\sfe-priv\raw-muct`, `C:\sfe-priv\cohort-muct`).
* **Screening (`scripts/prepare_independent.py`):** 1,011 acquired photos
  (186 identities) → 264 excluded (219 DCT near-duplicate/mirror, 45
  insufficient `< 5` usable photos) → **747 qualified photos** across **172
  distinct identities** (calibration: 47 gallery / 84 refs, 11 known / 51
  probes, 2 unknown / 12 probes; validation: 97 gallery / 178 refs, 49 known /
  249 probes, 26 unknown / 173 probes, including verified identical twins 247
  and 248).
* **Manifest & Lock (`qa-evidence/phase2/validate.py --freeze`):** Frozen before
  any model inference. Eligible gallery sizes locked to `[47]` (calibration)
  and `[50, 97]` (validation). Candidate bundle (`YuNet` + `AuraFace-v1`)
  verified against frozen SHA-256 pins (`candidate_090` and `exploratory_080`,
  policy `0.47 / 0.52 / 0.57`, evaluator ambiguity gap `0.21`). InsightFace
  baseline (`#212`) remained unavailable (zero local `.onnx` files).

### Summary results (candidate-only; historical MAPIR kept separate)

| Split · Gallery · Arm | Refs | Detection | Rank-1 | Eval FNIR | Eval FPIR | Check Primary FPIR | Unk Defer | Latency p50 / p95 | Peak Mem |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Calibration · G=47 · `candidate_090` | 84/84 | 63/63 (100.0%) | 51/51 (100.0%) | 0.00% (0/51) | 0.00% (0/12) | 8.33% (1/12) | 2 | 159.8 / 240.1 ms | 569.2 MiB |
| Calibration · G=47 · `exploratory_080` | 84/84 | 63/63 (100.0%) | 51/51 (100.0%) | 0.00% (0/51) | 0.00% (0/12) | 8.33% (1/12) | 2 | 158.6 / 182.3 ms | 569.1 MiB |
| Validation · G=50 · `candidate_090` | 90/91 | 422/422 (100.0%) | 249/249 (100.0%) | 0.00% (0/249) | 3.47% (6/173) | 3.47% (6/173) | 5 | 155.4 / 191.8 ms | 569.6 MiB |
| Validation · G=50 · `exploratory_080` | 90/91 | 422/422 (100.0%) | 249/249 (100.0%) | 0.00% (0/249) | 3.47% (6/173) | 3.47% (6/173) | 5 | 155.3 / 169.8 ms | 569.1 MiB |
| **Validation · G=97 · `candidate_090`** | **176/178** | **422/422 (100.0%)** | **249/249 (100.0%)** | **0.00% (0/249)** | **3.47% (6/173)** | **3.47% (6/173)** | **6** | **160.9 / 174.4 ms** | **569.2 MiB** |
| **Validation · G=97 · `exploratory_080`** | **176/178** | **422/422 (100.0%)** | **249/249 (100.0%)** | **0.00% (0/249)** | **3.47% (6/173)** | **3.47% (6/173)** | **6** | **160.6 / 170.8 ms** | **569.5 MiB** |

### Key findings, caveats, and recommendation

* **Non-twin unknown rejection:** All 6 validation FPIR errors (`6/173 = 3.47%`,
  95% component bootstrap CI `[0.0%, 10.84%]`) occurred exclusively on the
  verified identical twin pair (`lookalike`: `6/6`). Across all **167 non-twin
  unknown probes** (25 distinct non-twin people), evaluator FPIR and Check
  Primary FPIR were both **0.00% (0/167)**, with 6 non-twin probes deferred by
  the `0.21` ambiguity guard. Pairwise validation G=97 rates at `0.47`:
  `FNMR = 0/459 (0.0000%)`, `FMR = 35/73,813 (0.0474%)`.
* **0.90 vs 0.80 parity on MUCT:** Without extreme ±56° profile poses,
  `candidate_090` and `exploratory_080` produced identical accuracy, detection,
  deferral counts, and enrollment results (176/178 refs confirmed).
* **Limitations & recommendation:** **Hold commercial adoption and keep both
  0.90 and 0.80 in Phase 2 qualification.** MUCT is single-sitting multi-camera
  / multi-lighting (not multi-day longitudinal), 26 unknown identities cannot
  establish the 0.1% one-sided 95% FPIR bound (requires `>= 2,995` independent
  unknown trials with zero errors), and the InsightFace baseline (`#212`) was
  not executed. Sanitized aggregate artifacts (`summary.json`, `report.html`,
  `SHA256SUMS`) are archived on `evidence/model-neutrality` under
  `evidence/phase-2/p2.2-p2.3/2026-12-21-windows-muct/`.

## I7 · Windows PICS 2D Colour Cohort, MUCT policy analysis & consolidated recommendation (21 December 2026)

### Second independent cohort: PICS 2D Colour (`Aberdeen` + `Iranian` + `Pain`)

* **Acquisition & screening:** `Aberdeen.zip` alone contained 37 identities with
  `>= 5` photos (vs 50 required by `scripts/prepare_independent.py`, `30` known +
  `20` unknown). It was supplemented with `Iranian.zip` (34 women, 5
  orientations; `if1a`/`if3a`/`if4a` merged into `if1`/`if3`/`if4`) and
  `pain.zip` (23 identities, 6 emotions + pain + 45°/90° poses) from the same
  `pics.stir.ac.uk/2D_face_sets.htm` repository (`clean_adrian1.jpg` excluded).
  Ground-truth boxes were localized independently with OpenCV Haar Cascades
  (`1,237/1,262 = 98.0%`, 25 centered-portrait fallbacks; zero YuNet circularity).
* **Freeze (`manifest SHA-256 e42b9997656d8956a463a7c0fe479d956a06046626d98cd914920114fb55dab0`):**
  `1,262` staged → `584` excluded (`515` near/mirror, `15` cap, `54`
  insufficient) → **`678` qualified photos across `135` distinct identities**
  (`calibration`: 23 enrolled / 9 known [64] / 7 unknown [57], locked G=`[10, 23]`;
  `validation`: 77 enrolled / 36 known [228] / 28 unknown [209], locked G=`[50, 77]`).
* **Candidate-only validation results (frozen policy `0.47 / 0.52 / 0.57`, gap `0.21`):**
  * **Validation G=50 (`0.90` & `0.80`):** Detection `379/437 (86.7%)`, Eval
    FNIR `43.42% (99/228)`, Eval FPIR **`0.48% (1/209)`**, Check Primary FPIR
    **`0.00% (0/209)`**, wrong-known `0`, p50 `157.3 / 159.3 ms`, peak `~569 MiB`.
  * **Validation G=77 (`0.90` & `0.80`):** Enrollment `78/94` refs confirmed
    (`65/77` people enrolled; `15` quality-failed on lower-sharpness video stills
    + `1` localization-failed), Detection `379/437 (86.7%)`, Eval FNIR
    `43.42% (99/228)` (`extreme` 67°–90°: `91.67%`, `expression`: `73.81%`,
    `tilted`: `67.47%`, `moderate`: `1.11%`), Eval FPIR `5.26% (11/209)`, Check
    Primary FPIR `4.78% (10/209)`, wrong-known `0`, p50 `162.8 / 160.0 ms`, peak
    `~570 MiB`. The `+10 Strong` unknown matches between G=50 and G=77 occurred
    exclusively in `moderate` when adding Aberdeen `first_last` distractors
    (filename-label ambiguity caveat).

### Observational MUCT policy analysis (M5)

* All 6 MUCT validation FPIR errors (`lookalike` identical twins) scored
  `Strong` (`>= 0.57`) and cleared the `0.21` margin across all three policies.
* All 6 non-twin unknown deferrals on MUCT validation G=97 landed in `Possible`
  (`[0.47, 0.52)`): without the `0.21` ambiguity guard, Queue/Possible FPIR
  doubled (`3.47%` → `6.94%`, non-twin `0.00%` → `3.59%`), and `Check a photo`
  (Likely `>= 0.52`, no gap) leaked `1/12 (8.33%)` on calibration G=47.
* The `0.21` guard introduced **0 additional missed known suggestions** on MUCT
  (`known_defer = 0` across all 249 validation and 51 calibration known probes).

### InsightFace baseline (`#212`) & consolidated recommendation

* **Baseline (`#212`):** Zero local InsightFace `.onnx` files or operator
  non-commercial declaration exist on the Windows VM; historical MAPIR
  InsightFace results (`2026-12-20-validation/results.json`) remain strictly
  separate.
* **Recommendation:** **A. Continue qualification.** Sanitized consolidated
  report (`report.html`, `summary.json`, `SHA256SUMS`) is archived on
  `evidence/model-neutrality` under
  `evidence/phase-2/p2.2-p2.3/2026-12-21-windows-consolidated/`.



## I8 · Qualification follow-up (21 December 2026)

Branch `feature/phase2-qualification-followups` from #213 head
ad92de732b88e4ee497f2cbb85117b436a826efe. [Evidence, derived audit and
standalone report](https://github.com/suraj-singh12/sentri-face-edge/tree/786f002dcbc61cd665a86061af5ee7638ab2ca1e/evidence/phase-2/p2.2-p2.3/2026-12-21-qualification-followups).
Linux x86-64 with GitHub access only. No package index, so no OpenCV,
NumPy or ONNX Runtime. No Windows host, no Apple silicon, no private
inputs or weights. **No new photographic inference.** Archived results
stay frozen. Corrections below are new records.

### Findings

* **P2Q-01 · #218.** `compare.enroll` cancels every reference not rated
  GOOD, as I0 prescribes. Reference Only in the app confirms WARN as GOOD
  and offers Proof Only or Accept poor quality for BAD. At the 0.90
  detector setting a single quality reason always yields WARN. The 15/94
  PICS count is a protocol outcome, not the app refusing the photo. The
  WARN/BAD split and reasons were not archived and are now recorded.
* **P2Q-02 · #218.** PICS validation G=77: 53–56 detected known searches
  belong to people with no confirmed reference. Unavailable references
  explain 53–89 of 99 misses (23.25–39.04 of 43.42 points), detection
  0–33 and recognition 10–13, without double counting. Detected searches
  of enrolled people: 129 correct of 139–142 (90.85–92.81%). 25–30 of 36
  known people enrolled. Calibration G=23 resolves exactly: 34/41.
* **P2Q-03 · #197.** PICS labels are Haar boxes with 25 centred fallbacks.
  At 0.90, 49 of 58 missed labels coincide with unmatched boxes in the
  same pose group, at least 9 had none. Acquisition lies in
  86.73–97.94%. The frozen 379/437 stands. The box generator is not committed.
* **P2Q-04 · #197, #211.** G=50 to G=77 added 27 gallery-only people, 31
  references and 11,749 pairs. Exactly 10 pairs reached Possible, each a
  Strong false unknown suggestion in the moderate group. No known outcome
  changed. Quarantine: G=50 1/209 is label-robust, G=77 is 11/209
  original or 1/199 with the affected searches excluded, pending custodian
  review of the source records. Scores do not establish identity.
* **P2Q-05 · #211.** The 2026-12-21 Windows MUCT and consolidated
  `SHA256SUMS` match only the CRLF form. LF digests are in the follow-up record.
* **P2Q-06 · #211.** MUCT and PICS authority is recorded only in
  automation-agent comments. No first-party owner record, custodian
  receipt or exclusion record exists. The plan generators are not committed.
* **P2Q-07 · #199, [#220](https://github.com/suraj-singh12/sentri-face-edge/issues/220).**
  The staged upload hard link passes MAX_PATH at a 109-character data
  directory. The pytest browser directory is about 118, giving 269. This is
  application path handling under the default Windows limit, also present
  on `dev`. Not fixed here because the change spans shared upload and
  cleanup code and needs native Windows verification.
* **P2Q-08 · #218, [#221](https://github.com/suraj-singh12/sentri-face-edge/issues/221).**
  Reference Only describes a WARN face as "good quality".

The five-photo rule applies to known and unknown study subjects. Gallery-only
distractors need one reference attempt, as I4 states. On MUCT validation
G=97 the 0.21 gap prevented 6 false suggestions against the Queue proxy and
0 against Check, deferred no correct suggestion and kept 261 reviews.

### Engineering changes

Research tooling and tests only. No product, recognition, threshold,
storage or calibration change.

* `archive_audit.py`, `followup_report.py`: archived-aggregate bounds and
  the standalone report. A randomized simulation checks the bounds.
* `funnel.py` in `validate.measure`: one stage per search (unavailable
  reference, input error, no box, box disagreement, not retrieved, below
  Possible, deferred, wrong person, correct), overlaps, pose groups,
  unknown suggestions by nested gallery and distinct pairs, and the
  secondary box rule's outcome kept apart.
* `compare.enroll`: WARN or BAD status and reason codes. GOOD-only stays.
* `scripts/windows_path_depth_probe.py` and `scripts/verify_baseline_bundle.py`.

The evaluator code digest changed, so the private MUCT and PICS locks no
longer match. A diagnostic replay needs a new lock and is exploratory.

### Acceptance matrix

| Issue | Criterion | State |
|---|---|---|
| #177 | P2.1 integration | VERIFIED (historical) |
| #177 | P2.0 rights, P2.2 paired baseline, P2.3 held-out validation | PARTIAL: N41 open, baseline MAPIR only, custody unverified |
| #197 | Detection misses apart from rejections and false suggestions, early exits | VERIFIED on archived runs, enrollment overlap bounded |
| #197 | Owner targets, frozen candidate, multi-session cohort | BLOCKED on owner and #211 |
| #197 | Rates with denominators and uncertainty, adoption statement | VERIFIED: insufficient for adoption |
| #198 | Synthetic tiers, gap, ties, references, prompts, confirmation | VERIFIED in #209, not re-run |
| #198 | Intended behavior | PENDING owner decision |
| #199 | Operation and lengths, component | PARTIAL: static trace, native run pending |
| #199 | Both profiles at both depths after correction | BLOCKED on #220 and Windows |
| #200 | All | BLOCKED: no Apple silicon |
| #211 | Custodian authority, ground truth, exclusions | PARTIAL / PENDING: P2Q-03, P2Q-04, P2Q-06 |
| #211 | Disjoint splits, nested galleries, locked preflight | PARTIAL: single sitting, no groups, agent-reported locks |
| #212 | All | BLOCKED: no authorized bundle |
| #218 | Sub-check attribution | PARTIAL: traced and instrumented, private replay pending |
| #218 | Desired behavior documented, no threshold change | VERIFIED: P2Q-01, #221 |

### Resume

~~~sh
git fetch origin feature/phase2-qualification-followups evidence/model-neutrality
git switch feature/phase2-qualification-followups
git show 786f002d:evidence/phase-2/p2.2-p2.3/2026-12-21-qualification-followups/README.md
python scripts/verify_baseline_bundle.py "$PRIVATE/base" --engine   # #212, once supplied
python scripts/windows_path_depth_probe.py "$DATA_DIR" --exercise    # #199, Windows
~~~

On the Windows host with the private inputs, run one diagnostic replay per
cohort under a new lock, as in the evidence README, and archive only the
`enrollment` counters and `funnel` block after small-cell review. Then
verify PICS boxes, have the custodian check the Aberdeen labels, and
record owner authority in #211. **A · continue independent qualification.**

## I9 · Mac preflight and condition bounds

[Offline HTML](https://github.com/suraj-singh12/sentri-face-edge/blob/ed7e671b9d55ca993a8f83a57d55b737f38cfa24/evidence/phase-2/p2.2-p2.3/2026-12-26-mac-preflight/report.html) · [Reproduction and hashes](https://github.com/suraj-singh12/sentri-face-edge/tree/ed7e671b9d55ca993a8f83a57d55b737f38cfa24/evidence/phase-2/p2.2-p2.3/2026-12-26-mac-preflight/) · [Research patch](https://github.com/suraj-singh12/sentri-face-edge/commit/f01add544ac6a665421991e8d392bf4de21d6e1d) on #222 at 44c1edeb75758d35f8700ac8c159952a6ef7b29e. Open stack #195 → #209 → #213 → #222. The #222 pull-request workflow was skipped at inspection. No new CI pass is claimed.

### Findings and limits

- **P2Q-09 · #197.** The shared enrollment loop unpacked a single face before excluding probes. A group photo could pass screening but abort measurement. The group test had mocked enrollment. Filter non-gallery probes first, retain the single-face gallery requirement and test both cases.
- **P2Q-10 · #197.** Secondary containment previously let two missed labels reuse one spare box. Assign once, highest confidence first with highest overlap and stable index ties. This is a diagnostic heuristic. Primary IoU ≥ .50 remains unchanged. The legacy funnel’s `no_box` means no contained spare. Use the new role-specific `*_missed_*` counts in total and conditions to separate zero detections, all boxes already assigned, secondary match, competing labels and boxes outside the rule. Neither rule determines whether a human annotation was right.
- **P2Q-11 · #218.** Both PICS validation galleries at both detector settings agree. Of 99 known misses, 33 failed label matching, 9 ranked first below Possible, 1 ranked first but deferred, and 56 were outside the top five. Twelve low genuine pairs minus nine required for the rank-one rejections leave room for at most three enrolled retrieval failures. Thus at least 28 of 31 expression misses, 16 of 19 tilted searches outside the top five and 3 of 6 extreme searches outside the top five lacked a confirmed reference. The three-search allowance is shared. The archive cannot resolve WARN versus BAD or identify an individual cause. The analysis function agreed on all four rows and rejected five altered inputs. No fresh inference.
- **P2Q-12 · #200.** The session reported Darwin arm64 but allowed broad reads. The requested lab was absent and a tighter sandbox was denied. Local project execution stopped before any setup. No local inventory, Keychain access, browser, test run, resource sampling or app measurements. No assertion of native hardware or strict isolation. The launcher normally writes inside the checkout. A dedicated disposable layout and isolated credential context are prerequisites here.

### Verification still required

In a native session with an enforced lab-only read/write boundary, preconfigured private home, caches, temp, runtime, credentials, one CPU thread and disposable profile, use a fresh checkout and an isolated Python 3.12 environment constrained by requirements-release.lock. No personal Keychain or existing library. From the research checkout with that interpreter active:

```sh
python -m pip check
python -m pytest -q tests/test_phase2_validation.py tests/test_phase2_comparison.py tests/test_phase2_funnel.py tests/test_phase2_independent.py tests/test_phase2_archive_audit.py tests/test_verify_baseline_bundle.py
```

Record skips separately, including fixture-dependent workers. Inspect the owner procedure in PHASE2.md before any app run. Bind loopback only, use a fresh offline library and test enrollment, review, confirmation, rejection, cancellation, restart and scoped reset. Record preparation separately. Measure cold and warm time to model readiness, completed p50/p95 with sample counts, empty/partial/error calls separately, peak RSS and retained growth, CPU and pressure for each isolated engine. Confirm shutdown.

Use the evidence README commands to replicate aggregate bounds without private data. For #211 verify the exact cohort, authority, sessions, ground truth and exclusions before any replay. The current independent screen requires verified sessions and absence from prior studies. Do not assert those flags for a historical cohort without evidence. A historical-only protocol must preserve truthful provenance and remain exploratory. For #212 use `python scripts/verify_baseline_bundle.py "$PRIVATE/base" --engine` only with verified permission and the complete quartet. No substitution. The Windows #199/#220 matrix and the #198 policy decision remain separate. Discard this research branch to roll back.

## I10 · Mac lab and Check score bands

26 December 2026 · #200 and #198 under #177 · [Report](https://github.com/suraj-singh12/sentri-face-edge/blob/de8016feaa8c785cf62ab13abce95c44eac4c792/evidence/phase-2/p2.2-p2.3/2026-12-26-mac-policy/report.html) · [Reproduction and controls](https://github.com/suraj-singh12/sentri-face-edge/tree/de8016feaa8c785cf62ab13abce95c44eac4c792/evidence/phase-2/p2.2-p2.3/2026-12-26-mac-policy/) · [Source](https://github.com/suraj-singh12/sentri-face-edge/commit/054564b57baa412de86927d69d5d40ab5900ab73)

The current lab exists, was empty before the report and is owner-writable. The filesystem policy still allows external reads and extra writable roots. macOS denied a stricter sandbox. Darwin arm64 alone cannot verify native execution. No local project code, app, browser, private data, credentials, package install or Python tests. The isolated runtime and I9 test list remain prerequisites. Use a safe denial fixture and a disposable credential context. The launcher hard-codes checkout-local paths and reset checks the exact library and marker. Do not redirect those paths through symlinks. Preserve a separate private layout.

The open stack through #222 continues in #241 at 054564b57baa412de86927d69d5d40ab5900ab73. Its release-validation workflow was skipped. This documentation-only branch adds no evaluator change or new lock requirement. The previous code changes still require fresh exploratory locks and truthful custody checks.

### P2Q-13 · Weak top scores and primary deferrals

At both settings in PICS G=77, 379 matched labels partition into 137 Check primary opportunities, five Possible-only and 237 weaker scores. The last group comprises 172 labeled unknowns and 65 known probes. Only nine of those 65 ranked the labeled person first. G=50 has 127 primary, five Possible-only and 247 weaker. Retain the G=77 quarantine. In MUCT G=97 all 161 weak scores belong to labeled unknowns. These counts describe the top score available for secondary browsing. They cannot establish views, choices or saved identities.

The evaluator's 0.21 gap deferred zero primary opportunities across eight validation rows. All deferrals came from Possible only. MUCT calibration G=47 supplies a counterexample with one primary deferral per arm. Keep splits and nested galleries separate. The in-memory aggregate analysis reconciled 12 rows and rejected seven altered inputs. Node file processing and browser rendering remain unverified. No policy change. In the isolated workflow test weak lists, choices and cancellation separately from primary prompts and confirmation. Continue independent qualification. No commercial, release or issue closure decision.

## I11 · Hosted qualification handoff

26 December 2026 · [Download report](https://github.com/suraj-singh12/sentri-face-edge/raw/004d1e8a4a0db1bc801525b3a514643e0bb74aec/evidence/phase-2/p2.2-p2.3/2026-12-26-hosted-qualification/SentriFace-Phase2-Hosted-Qualification.html) · [Evidence, CI and reproduction](https://github.com/suraj-singh12/sentri-face-edge/tree/004d1e8a4a0db1bc801525b3a514643e0bb74aec/evidence/phase-2/p2.2-p2.3/2026-12-26-hosted-qualification/) · [Workflow](https://github.com/suraj-singh12/sentri-face-edge/blob/ecc289b4a7c9715daad7ab774d2c47be25afd935/.github/workflows/phase2-hosted.yml)

**A · Continue independent qualification.** Research branch `feature/issue-200-hosted-qualification`, stacked above #243 at d946cd94e20086e6c5addfee4b41796ba95878e3. Tested code ecc289b4a7c9715daad7ab774d2c47be25afd935. Dev comparison c00984fead5d4dbcacf1b29b383813fab08b44bc. Separate aggregate archive `evidence/issue-200-hosted-20261226` at 004d1e8a4a0db1bc801525b3a514643e0bb74aec. #213 → #222 → #241 → #243 remain open. No work on desktop, profile selection, product or release branches.

| Run | Revision | Conclusion |
| --- | --- | --- |
| [51849371735](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51849371735) | [f4335534526d764a5e962b09787b0f299196b377](https://github.com/suraj-singh12/sentri-face-edge/commit/f4335534526d764a5e962b09787b0f299196b377) | FAIL · intake collection and Queue fixture |
| [51850217561](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51850217561) | [82af2c515c91309e816dc62fd50767679f73a89a](https://github.com/suraj-singh12/sentri-face-edge/commit/82af2c515c91309e816dc62fd50767679f73a89a) | FAIL · Windows byte pin only |
| [51850557065](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51850557065) | [9b8f1ea73d0274ec92b36b8a41d5fedf561a4820](https://github.com/suraj-singh12/sentri-face-edge/commit/9b8f1ea73d0274ec92b36b8a41d5fedf561a4820) | PASS · Windows checkout and verifier |
| [51850748196](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51850748196) | [ecc289b4a7c9715daad7ab774d2c47be25afd935](https://github.com/suraj-singh12/sentri-face-edge/commit/ecc289b4a7c9715daad7ab774d2c47be25afd935) | PASS · Edge legacy batch |

### What is established

- **P2Q-14 · #197, #212.** The intake module requires requests explicitly under the lock. Windows Git converted the original LF calibration files to CRLF, invalidating the byte pins. Apply LF at checkout for exactly three paths. The previous Git blobs equal the corrected working files and all three hashes match. The verifier suite passed with fixtures only. No baseline bundle was present.
- **P2Q-15 · #198.** The first Check fixture supplied no saved Queue references. Encounter review reranks eligible samples independently. With controlled gallery scores, 0.469 stayed secondary in Check and gave no Queue accept action. At 0.47 Check remained secondary and Queue offered acceptance. Single 0.52, tied 0.57 and 0.9999 against 0.91 offered primary and Queue acceptance while the evaluator deferred. No observation or new vector was saved by viewing. Preserve confirmation and the evaluator-only guard pending owner decision.
- **P2Q-16 · #199, #220.** Chromium passed 16 combinations of synthetic profile, tree and path depth on Windows with long paths enabled. A separate native legacy process at the link boundary reproduced WinError 3 at 260 and 281 characters on the old tree. In Edge the short link worked, the 269-character original link yielded HTTP 400 and both profiles on pinned dev reached grouping at both depths. #227 already handles the extended paths. No registry edit or duplicate product patch. The untouched research tree still has the old staging implementation.
- **P2Q-17 · #200.** ARM64 macOS 15.8.3, Python 3.12.10, ONNX Runtime CPU provider, OpenCV and SQLCipher checked. Three server starts in one measurement worker took 184.59, 131.74 and 237.49 ms to loopback HTTP. Sixty whole-image hash searches took 3.440 ms median and 6.905 ms p95. Sampled peak tree RSS 168.91 MiB. Browser sign-in after restart preserved the fictional profile and pending batch. No external page requests observed in that case. No physical M3, disconnected, Keychain, real inference or owner acceptance.
- **P2Q-18 · #218.** The benchmark confirmed one GOOD and rejected WARN, BAD and one localization mismatch across four fixture identities. Reference Only accepted WARN as GOOD and explicit POOR_ACCEPTED kept enrollment. PROOF_ONLY left no eligible face. Reason counts reflect injected quality reports.

### Acceptance and next work

674 pytest passes and 14 skips after replacing superseded outcomes across the four runs. 221 passes each on Linux and macOS, 232 Windows. The 263 frontend tests passed on Linux. The [exact selection](../../qa-evidence/phase2/hosted_run.py) and evidence record identify each reused suite. Two model-dependent and two obsolete tests skipped per host plus the Windows-only exercise on non-Windows hosts. No claim of a full single-revision pass.

1. Keep #177 on hold. Resolve first-party rights and notices, #211 approval, participant exclusions, label review and original locks. Preserve separate sources. Use the [historical-only tool](../../qa-evidence/phase2/historical_replay.py) exactly as documented in the evidence README. It refuses CI and requires a new output directory. No historical result qualifies as independent.
2. Verify the authorized #212 quartet and its operator declaration with `python scripts/verify_baseline_bundle.py "$PRIVATE/base" --engine` offline. Approve targets and policy choices before new held-out work. Do not tune thresholds.
3. Complete #200 on the physical isolated M3 with genuinely offline model startup, private disposable credentials, owner flows, scoped reset and real resource measurements. Verify model-backed Windows cases separately. Keep every issue open.

Rollback by discarding this research branch. No schema, release, default policy or shipped workflow change.

## I12 · Engineering closure and photographic readiness

26 December 2026 · #177 with #197, #198, #199, #200, #211, #212 and #218 ·
[Download report](https://github.com/suraj-singh12/sentri-face-edge/raw/4d9611ad266b9fb4c8e715a11dd1f27774c1f21f/evidence/phase-2/p2.2-p2.3/2026-12-26-engineering-closure/SentriFace-Phase2-Engineering-Closure.html) ·
[Evidence and checksums](https://github.com/suraj-singh12/sentri-face-edge/tree/4d9611ad266b9fb4c8e715a11dd1f27774c1f21f/evidence/phase-2/p2.2-p2.3/2026-12-26-engineering-closure/)
on `evidence/issue-200-engineering-closure-20261226`. Same research branch,
continuing #244 above #243. No product behaviour, recognition threshold,
detector arm, evaluator gap, calibration byte or release change. No photographs,
weights or private declarations were used.

### M1 · Consolidated full matrix

The I11 totals were assembled from four partial runs. The full scope of
[the workflow](../../.github/workflows/phase2-hosted.yml) now runs, on each host in
one job: the complete default pytest collection (every `tests/test_*.py`, a superset
of the earlier research and storage selections), the opt-in browser cases (on Linux
the same two browser files as dev CI), the synthetic behavior and lifecycle cases, and
on Windows the native legacy link, the browser path matrix on both trees, the dev
regression, both Edge legacy batches and the original-byte checkout comparison against
82af2c515c91309e816dc62fd50767679f73a89a. Linux also checks that a rebuilt UI bundle
matches the committed assets. [`hosted_run.py`](../../qa-evidence/phase2/hosted_run.py)
writes one `consolidated.json` per host and fails if any expected lane is missing.

| Run | Revision | Linux x64 | macOS 15 ARM64 | Windows x64 |
|---|---|---|---|---|
| [51877355204](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51877355204) | cefcc29e7478362adf881f015a999226529834a7 | PASS · 1,976 passed, 232 skipped, 263 Node | PASS · 1,804 passed, 264 skipped | PASS · 1,817 passed, 258 skipped |
| **[51880615247](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/51880615247) · final** | **66d978ffa35f788e80082d692979389ae5f15e7a** | **PASS · 1,977 passed, 232 skipped, 263 Node, UI bundle matches** | **PASS · 1,805 passed, 264 skipped** | **PASS · 1,818 passed, 258 skipped** |

The final run tested the research code as it stands; later commits change documentation only. The one extra case per host in the final run is the P2Q-20 regression test. Skips are opt-in browser cases outside the browser lane, platform-specific tests and
the model-dependent workers that need private weights. Per-module counts are in the
aggregate artifacts and the evidence summary.

- **P2Q-19 · #177 (fixed).** The first complete collection exposed a latent candidate-line
  regression from 1591852b: the Phase 2 reset change reworded the default
  source-development refusal and broke `test_linux_reset_refuses_custom_authority` on
  Linux. It reproduced locally on the research tree and not on dev 3c5f5216. The default
  refusal text is restored, the Phase 2 path has its own message and
  `tests/test_phase2_reset.py` covers both. The test expectation is unchanged.
- **P2Q-20 · #212 (fixed).** `verify_baseline_bundle.py` accepted the tracked development
  record `models/model-usage.json` as an operator declaration, because it only checked
  that fields were present. It now refuses that exact record. It still cannot
  authenticate a declaration.

### M2–M6

[Photographic readiness](PHOTOGRAPHIC_READINESS.md) records the cohort recovery status
(MAPIR re-derivable from its pinned public deposit; MUCT and PICS not recoverable as
the same cohorts), the ranked acquisition shortlist (Color FERET, FRGC v2.0 stills,
ND-TWINS-2009-2010), the exact InsightFace quartet and owner checklist, and the private
evaluation procedure. [Recognition policy](RECOGNITION_POLICY.md) is the owner decision
package. Both are proposals and procedures only.

### Acceptance and next work

Keep every issue open. #199 now has hosted evidence for all three criteria at the
link boundary (reproduction, component, both profiles at both depths on dev); the
model-backed owner workflow stays unverified and closure is the owner's decision. #200 still needs the physical
isolated Apple silicon owner run. #211 needs a signed dataset agreement, owner
authorization in the owner's words and a custodian exclusion receipt. #212 needs the
owner's use decision and the private quartet. #198 and #197 need the owner's policy and
target decisions. #218 needs a paired private run. Next executable assignment: after
the owner signs the Color FERET agreement and records authorization, commit a FERET
plan generator with tests, then run the M6 procedure candidate-only on the owner's
private machine.
