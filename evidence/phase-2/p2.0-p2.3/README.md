# P2.0–P2.3 source candidate evidence

[Issue #177](https://github.com/suraj-singh12/sentri-face-edge/issues/177) · [Engineering record](https://github.com/suraj-singh12/sentri-face-edge/blob/1591852b0b72a3576ece02ec69e34350cd0793cd/docs/model-neutrality/PHASE2.md) · [Exact review](https://github.com/suraj-singh12/sentri-face-edge/compare/3c5f521664fdd1db2ffc3bba73785528b6564de8...1591852b0b72a3576ece02ec69e34350cd0793cd)

Source `1591852b0b72a3576ece02ec69e34350cd0793cd`, tree `009cbfbf1066304b752e255a883c234da4d4c8e2`.
Base dev `3c5f521664fdd1db2ffc3bba73785528b6564de8`, tree `c62c252b68c0ed4f831d0c5e36ddbe0b69f78384`.
[#168](https://github.com/suraj-singh12/sentri-face-edge/pull/168) remained open at `01aee24e87ab4a760c8904519ad6609855ae51cd` during the foundation review. The new code uses Phase 1's landed BYOM, secure storage and embedding-space protection. The [P1.5 return](https://github.com/suraj-singh12/sentri-face-edge/blob/6f0ba27cd45df5ce7c0ab6274373b78d3cd5c590/evidence/phase-1/P1.5/2026-12-18/README.md) remains separately scoped.

## Model inventory

- YuNet `face_detection_yunet_2023mar.onnx`, OpenCV Zoo `48b10fa505aeb51fbd127fc60a5c660040e823b7`, 232,589 bytes, SHA-256 `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4`. The pinned publisher LFS pointer verified the independently retrieved copy. The [publisher's MIT licence](yunet-MIT.txt) applies to the model directory and includes Shiqi Yu's copyright. Retain the full text with redistribution. The official media domain returned 403 and GitHub LFS refused the active integration.
- fal/AuraFace-v1 `glintr100.onnx`, published revision `af6d057c9b0ec4071d4c49c80e3539258798b609`, 260,694,151 bytes, SHA-256 `a7933ea5330113b01c9b60351d8f4c33003f145d8470ac5f0e52ee2effe25c60`. Independently downloaded public release copy matched owner-supplied SHA-256 and the corroborating [artifact contract](https://github.com/OpenProofingFoundation/openproofing-sdks/blob/1bd3ac0a4df248697ffac5cae199011c86f07fea/contracts/auraface-artifact-v1.json). The [redistributor's exact-file Apache-2.0 declaration](https://github.com/archledger/irlume/blob/b9227d1555d7460c69b74d1cdb5c8671c23aaeb1/packaging/ppa/debian/copyright) is supporting evidence. Direct official URL and licence access returned HTTP 403. The managed environment rejected the host grant. Publisher licence, any NOTICE, and training provenance remain open. No other AuraFace repository model was obtained.
- Calibration `phase2-evaluation-v1`, SHA-256 `a817aff8c1beb3d20fd8e9a9fd12165c486dd9c471e6611d0367afe91a08a9e7`. Possible / Likely / Strong 0.65 / 0.80 / 1.00. The model-specific profile has no fitted or validated thresholds. Existing duplicate treatment precedes Strong in photo review. The persisted embedding space is `fec6404e27f90fe71811fd346cb8eb4cd4b2ade4570240f650d816451d0695a3`.

## Verification

From the committed checkout, with an existing isolated Python 3.12 environment and the exact local weights:

```sh
SENTRIFACE_PHASE2_MODELS=/controlled/weights .venv312/bin/python -m pytest -q \
  tests/test_phase2_models.py tests/test_embedding_space.py tests/test_model_activation.py \
  tests/test_model_setup.py tests/test_model_bundle_authority.py tests/test_model_onboarding_api.py \
  tests/test_issue122_model_errors.py tests/test_model_provisioning.py tests/test_api_security.py \
  tests/test_queue_regrouping.py tests/test_photo_review_finalization.py tests/test_marvel_photo_fetcher.py
.venv312/bin/python -m pytest -q tests/test_onnx_compatibility.py tests/test_p14_licensing.py tests/test_qa_journey.py -rs
npm --prefix frontend ci
npm --prefix frontend run build
npm --prefix frontend test
SENTRIFACE_BROWSER_SMOKE=1 SENTRIFACE_QA_CHROMIUM=/usr/bin/chromium \
  SENTRIFACE_PHASE2_MODELS=/controlled/weights SENTRIFACE_PHASE2_SYNTHETIC=/controlled/r4/assets/img \
  .venv312/bin/python -m pytest -q tests/test_phase2_browser.py
.venv312/bin/python qa-evidence/phase2/benchmark.py /controlled/synthetic-manifest.json /controlled/quartet --scratch /controlled/scratch
```

- 135 passed, one skipped and eight subtests passed in the first backend group. The second had 43 passed, two browser opt-in skips and four subtests passed. The real-pair browser test passed in 26.95 seconds. Frontend 263 passed. Frontend build, 12 rendered documentation checks, dependency consistency and whitespace checks passed.
- Legacy API file has an existing Ruff F811 duplicate `log_message` at the verified base as well as candidate. CI's existing non-blocking lint configuration was left in place. No hosted workflow or installer run was requested.
- The browser uploaded the exact pair and calibration after genuine local account creation, prepared and activated through the normal UI, checked the active status, enrolled a fictional identity and saw its separately rendered probe suggested. Another fictional identity was rejected. The browser saw three faces in one check, four groups in a separate queue run, the saved Person after restart, and no requests outside loopback. Early browser verification discovered preparation's strict runtime-facts contract. The candidate supplies the existing fact keys and a distinct name for the two CPU runtimes. The rerun exercised activation and restart.
- The isolated launcher verified the cached files with `--offline --prepare`, started the real source UI on loopback, and returned the expected HTML. SIGINT stopped it. `--reset` removed its test library with the model cache intact. Executed on Linux. macOS 14+ arm64 wheels for the pinned ORT, OpenCV, SQLCipher and NumPy versions were found. Mac launch, Keychain and actual M3 resource behavior remain owner checks.

## Benchmark scope and resources

The [sanitized benchmark](benchmark-synthetic.json) uses 12 portraits and two group scenes from the existing r4 design prototype, whose portraits are documented as invented. It uses an encrypted disposable library and synthetic-only materials. It counts 19 manual face annotations, 18 IoU matches and one unmatched detection. Four fictional gallery identities were split across two partitions, with four known probes and four unknown probes in total. All four known ranked first and all four unknowns were rejected. Maximum impostor score was 0.3592 across 12 dependent comparisons. These scores exercise engineering contracts only. Real accuracy, confidence and equivalence remain open.

Intel Xeon Platinum 8573C, Linux x86-64, 16 GiB memory ceiling and four CPU quota, one inference thread. The process peaked at 638.6 MiB RSS before the synthetic linear scale test. Startup 2.40 seconds, detection 7.9/28.6 ms p50/p95, embedding including alignment 210/215 ms, photograph load/detect/quality/encode 220/599 ms, and search with two references 3.1/4.1 ms. The end-to-end browser test covers the workflow rather than establishing a browser latency budget. The model bytes total 260,926,740 bytes. Local CPU and disk only, zero hosted qualification runs and zero paid services.

The documented Marvel QA collector and reviewed-fixture procedure were inspected. This workspace lacked the existing reviewed local manifest/photos and the authorized P11-WIN-20261215 baseline quartet. Other images present in the design scratch tree were used only where explicitly documented as fictional. An earlier trial with public portraits is excluded from the archive and from threshold decisions after the owner clarified biometric-use authority and existing-fixture reuse. No photographic collection tooling was added. The matched baseline and real photographic evaluation require authorized local inputs and frozen disjoint identities. [Original v3.0.0 controls](https://github.com/suraj-singh12/sentri-face-edge/blob/5140d2d1a46530146f545baba982ac89464354bc/evidence/baseline-v3.0.0/2026-12-15/public-reference.md)
