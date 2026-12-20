# Phase 2 · MAPIR pose comparison · 20 December 2026 · revision 2

[Issue #177](https://github.com/suraj-singh12/sentri-face-edge/issues/177) · [Pre-score protocol](https://github.com/suraj-singh12/sentri-face-edge/issues/177#issuecomment-7877964464) · [Experiment code](https://github.com/suraj-singh12/sentri-face-edge/tree/1b45d28094bcf39405a6b29dea05f5283acd46d3/qa-evidence/phase2) · [Checksums](SHA256SUMS)

**Hold commercial adoption.** In a six-person gallery the pinned YuNet/AuraFace pair missed 21 of 65 held-out known probes under conservative review. InsightFace missed three. Sixteen candidate failures arose before scoring. Conditional ranking was excellent on the faces acquired. The principal risk is missing people in oblique views. Unknown exposure is too small to establish safe association.

Engine source 1591852b0b72a3576ece02ec69e34350cd0793cd, experiment source 1b45d28094bcf39405a6b29dea05f5283acd46d3 (tree 17b8194f1a495ac25dd4db90758eaf8242c1c288). This revision supersedes the [first report](../2026-12-20/README.md) for timing and peak memory. In the first run, construction of each validation engine overlapped the lifetime of its calibration engine. The corrected runner closes the store, releases the engine and collects cycles before the next load. We replayed both pipelines and the 0.80 diagnostic on the same screened manifest. All non-performance fields and every timing sample count matched exactly. The independent detector sweep, application replay and rights text carry over byte-for-byte. [Reason for the repeat](https://github.com/suraj-singh12/sentri-face-edge/issues/177#issuecomment-7878166423)

## Inputs and controls

- [MAPIR Faces Dataset](https://doi.org/10.5281/zenodo.4311765), Samuel-Felipe Baltanas, Jose-Raul Ruiz-Sarmiento and Javier Gonzalez-Jimenez, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Subsampled the original RGB data for the [published pose replication](https://doi.org/10.3390/s21020659). Authority relies on reported informed consent, participant submissions and the authors' proposed recognition replication. Ground truth uses curator participant folders and boxes. No independent relabeling. Marvel and Avengers lack verified biometric permission here. Fictional r4 groups serve workflow checks only.
- 768 RGB entries, three invalid boxes in the source inventory, 202 selected captures. Seed 177, nonoverlapping groups of eight identities. Six enrolled and two unknown in each. Two reference poses, frontal and about −37° yaw. Other captures spaced by at least 16° in yaw/pitch, nearest target within 9°. Exact file hashes and capture reuse checked. Screened face crops and mirrors with low-frequency DCT Hamming distance ≤6. Residual same-session correlation remains. Pose varies, longitudinal aging, independent changes of appearance, expression, illumination, device diversity, verified lookalikes and real group conditions lack controlled coverage.
- [Paired measurements](comparison.json) include exact runtime, hashes, space IDs, histograms and the 201-point inclusive sweep from −1 to 1. Separate encrypted stores per pipeline and split. Confirmed GOOD references only. Same inputs, CPU and thread setting. SCRFD at 0.55, 640×640, five-point LMedS partial affine with crop fallback and RGB (x−127.5)/128. YuNet at 0.90, BGR up to 640 longest edge, NMS 0.30, five-point least-squares similarity and RGB (x−127.5)/127.5. Both 112×112 NCHW, 512-dimensional unit vectors. Compared each probe only to its own model gallery. App search top score checked against maximum reference cosine. Match boxes at IoU ≥0.50. Extra detections reported separately from scored annotated faces.
- InsightFace restricted research files only. YuNet [MIT text](../../p2.0-p2.3/yunet-MIT.txt) verified against OpenCV Zoo 48b10fa505aeb51fbd127fc60a5c660040e823b7. Direct fal [card](https://huggingface.co/fal/AuraFace-v1/blob/af6d057c9b0ec4071d4c49c80e3539258798b609/README.md) and [publisher licence](fal-LICENSE.md) recovered at af6d057c9b0ec4071d4c49c80e3539258798b609. Publisher lists Apache-2.0 and no separate NOTICE in that revision. Retain applicable MIT copyright, Apache §4 terms, attribution, notices and modification records. Training provenance, third-party rights and distribution review remain open under N41.

## Frozen comparison

| Validation metric | InsightFace | YuNet + AuraFace conservative | Difference |
|---|---:|---:|---:|
| Confirmed references | 11/12 | 12/12 | +1 |
| Enrolled people | 6/6 | 6/6 | 0 |
| Faces located | 89/89 | 71/89 | −18 |
| Extra boxes | 1 | 0 | −1 |
| Rank 1 / rank 5, all 65 known | 65 / 65 | 49 / 49 | −16 / −16 |
| Correct suggestions | 62/65 | 44/65 | −18 |
| False negative identification | 4.62% | 32.31% | +27.69 pp |
| False positive identification | 0/24 | 0/24 | 0 pp |
| Pair false matches | 0/860 | 0/754 | 0 pp |
| Pair false nonmatches | 9/119 | 20/98 | +12.85 pp |
| Review prompts | 62/89 | 44/89 | −18 |
| Detection p50 / p95 ms | 18.43 / 22.15 | 19.38 / 24.20 | +0.95 / +2.05 |
| Embedding p50 / p95 ms | 197.78 / 223.07 | 116.30 / 137.31 | −81.48 / −85.76 |
| Search p50 / p95 ms | 3.09 / 4.50 | 3.15 / 4.53 | +0.06 / +0.03 |
| Recognition p50 / p95 ms | 224.29 / 252.18 | 142.51 / 166.89 | −81.77 / −85.29 |
| Peak working set MiB | 412.86 | 577.75 | +164.89 |

Stage deltas use unrounded inputs. Timings cover the engine call, including measurement instrumentation. Stage values are per photo with that stage. Early exits lower candidate total time, and one baseline photo included two faces. Windows Server 2022, Intel family 6 model 207, one inference thread, fresh process per model. Model loading and enrollment timed separately. Candidate recognizer is about 261 MB versus 174 MB, a contributor to investigate in the 40% higher peak. No causal allocation profiling. Confirm on target hardware.

Calibration had 12/12 references for each pair, 63 known and 26 unknown probes. Baseline gave 57 correct, candidate v1 gave 21. Candidate negatives peaked at 0.417628. Round strictly upward to hundredths from the peak and the 95th percentile of each probe's hardest negative. Apply the predeclared Possible rules. Likely adds 0.10, 0.05 or 0.01 to the rounded peak. Strong adds a further 0.05. These are exploratory safety buffers. Margin floors use the next hundredth above the 95th, 75th and 50th percentiles of calibration unknown gaps. Freeze before scoring validation. Below Possible reject, below the gap or absent runner-up abstain for review. Tiers require human confirmation. The application profile sets only the three cuts. Gap abstention runs in the evaluator. The existing duplicate rule precedes Strong.

| Policy | Possible / Likely / Strong | Gap | Correct cal / val | Unknown errors cal / val | Reviews val | Val FNIR |
|---|---|---:|---:|---:|---:|---:|
| Candidate v1 | .65 / .80 / 1.00 | — | 21 / 27 | 0 / 0 | 27 | 58.46% |
| Conservative | .47 / .52 / .57 | .21 | 41 / 44 | 0 / 0 | 44 | 32.31% |
| Balanced | .42 / .47 / .52 | .16 | 42 / 44 | 0 / 0 | 44 | 32.31% |
| Sensitive | .36 / .43 / .48 | .08 | 44 / 47 | 3 / 1 | 48 | 27.69% |

No pinned policy triggered gap abstention or wrong known suggestions. Conservative keeps more distance from the observed negative tail at the same held-out retrieval as Balanced. Sensitive adds three correct prompts and one false prompt. Choose conservative for isolated evaluation. The baseline rejected 24 scored unknowns. The candidate rejected 22 and missed two. The proposal counts above measure threshold review burden, excluding routine face handling. Baseline quality excluded one validation reference. Neither run recorded encoding failures.

Identity bootstrap (2,000 draws, fixed gallery) validation FNIR 95% ranges are 0–11.11% and 16.63–46.88%. Six known and two unknown clusters give unstable intervals. Zero-error bootstrap endpoints collapse mechanically. Even treating 24 probes as independent, the one-sided exact 95% upper bound for zero events is 11.73%. Correlated probes undermine that assumption. For two independent unknown identities the corresponding bound on any error per identity is 77.64%. No zero-risk inference.

[Detector sweep](detector.json) and [candidate-only follow-up](diagnostic-080.json) are exploratory after seeing both partitions. At 0.80 all 89 validation faces were located and 65 known ranked first. Rebuilt the gallery and refitted by the same rule with a separate fingerprint. Conservative produced 52 correct, 13 misses, zero false unknown suggestions. Balanced had one abstention. Fresh subjects are required before using the new detector confidence.

## Reproduction and checks

Use Python 3.12.11 with project test and QA dependencies, NumPy 1.26.4, OpenCV headless 4.11.0.86, ONNX Runtime 1.28.0 and Windows psutil 7.2.2. Use an access-controlled local directory outside git. Set PRIVATE to its absolute path and REVIEW to the local authority and label review reference. Supply authorized flat BYOM bundles in base and candidate, each containing detector.onnx, recognizer.onnx, calibration.json and the matching local model-usage.json. Use the app model_setup CLI with the pinned weight and calibration digests from comparison.json, an authorized local declaration and the applicable usage basis. For exact LF calibration sources use Git blobs.

~~~sh
export PYTHONPATH=src
git show HEAD:models/calibration.json > "$PRIVATE/reference-profile.json"
git show HEAD:models/phase2-evaluation-v1.json > "$PRIVATE/candidate-profile.json"
python -m sentriface.model_setup --help
P=qa-evidence/phase2
python "$P/mapir.py" "$PRIVATE/map.tar.gz" "$PRIVATE/selected" --reviewed-authority-and-labels "$REVIEW"
M="$PRIVATE/selected/manifest.json"
python "$P/compare.py" "$M" "$PRIVATE/base" "$PRIVATE/candidate" --scratch "$PRIVATE" > "$PRIVATE/comparison.json"
python "$P/detector_sweep.py" "$M" "$PRIVATE/candidate/detector.onnx" > "$PRIVATE/detector.json"
python "$P/diagnostic.py" "$M" "$PRIVATE/candidate" --scratch "$PRIVATE" > "$PRIVATE/diagnostic-080.json"
python "$P/review_check.py" "$M" "$PRIVATE/base" "$PRIVATE/candidate" --scratch "$PRIVATE" > "$PRIVATE/review.json"
export SENTRIFACE_PHASE2_MODELS="$PRIVATE/weights"
python scripts/prepare_phase2_models.py "$SENTRIFACE_PHASE2_MODELS" --offline
python -m pytest -q tests/test_phase2_comparison.py tests/test_phase2_models.py tests/test_embedding_space.py tests/test_onnx_compatibility.py tests/test_photo_review_finalization.py tests/test_model_setup.py tests/test_model_activation.py
SENTRIFACE_BROWSER_SMOKE=1 SENTRIFACE_PHASE2_SYNTHETIC="$PRIVATE/r4" SENTRIFACE_QA_CHROMIUM="$BROWSER" python -m pytest -q --basetemp="$FRESH_SHORT_TEST_DIR" tests/test_phase2_browser.py
~~~

- 84 backend tests and 9 subtests passed, then all seven comparison tests passed with the profile and model-lifetime regressions (86 distinct backend tests). Focused Ruff passed. Two Edge browser scenarios passed on short disposable paths, one per profile. Initial default deep temp path produced WinError 3 during photo upload after activation. Deep paths remain unresolved. Use a **new** short pytest temp directory. Pytest clears its basetemp.
- Browser used the r4 fictional image directory at 8bd4c8bcff903d5f40540825d64faa7582e4356a under audit-results/issue-6/2026-11-30-design-final-amendments-r4/prototype/assets/img. Verified activation, known and unknown checks, three-face check, four-face queue and restart. [Engine replay](review.json) verified two references per identity, blur warning, a high-scoring unknown rejected at conservative, skipped and cancelled under sensitive simulation, persistent reference count, no encounter writes and incompatible runtime refusal.
- Proposed owner gates for the next trial are a one-sided 95% upper FPIR bound ≤0.1%, FNIR ≤5%, detection ≥99%, and no automatic association. At least 2,995 independent zero-error unknown searches would be needed even for a simple binomial FPIR bound. Require independent multi-session data, larger operational galleries, difficult negatives, owner Mac acceptance, rights clearance and explicit acceptance of each threshold and review rule. Keep the candidate isolated and discard scratch stores after use.
