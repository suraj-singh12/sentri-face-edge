# Detection and review validation · 20 December 2026

[Read the standalone report offline](report.html) · [R2 reconciliation](results.json) ·
[Fictional geometry](geometry.json) · [Regression counts](checks.json) ·
[Decision matrix](decisions.md) · [Checksums](SHA256SUMS)

[Source and freeze procedure](https://github.com/suraj-singh12/sentri-face-edge/blob/3188d142386f4a2d7800a8021be9deb892539f01/docs/model-neutrality/VALIDATION.md)
at 3188d142386f4a2d7800a8021be9deb892539f01, tree c858b622ce6b53f4ebe01987107becb65472c3b3.
Isolated follow-up to #195 ec93a0000450244a4503c508d89dc893316d71fc.
Tracking [#177](https://github.com/suraj-singh12/sentri-face-edge/issues/177),
[#197](https://github.com/suraj-singh12/sentri-face-edge/issues/197) and
[#198](https://github.com/suraj-singh12/sentri-face-edge/issues/198). N41 open.

**A · Advance 0.80 only to independent qualification.** Keep the candidate and
research margin isolated. Human confirmation remains mandatory. No production
changes or qualified operating point. Owner targets, representative data,
Mac acceptance, Windows path depth, training provenance and rights remain open.

## What was measured

The Windows rows in results.json are deterministic derivations from
[corrected Revision 2](https://github.com/suraj-singh12/sentri-face-edge/tree/e895ae7a866cd6ac2b267407d912be1f54763059/evidence/phase-2/p2.2-p2.3/2026-12-20-r2).
The reported .80 win is exploratory. All seven checksums matched. No new
photographic trial. MAPIR Faces Dataset, Samuel-Felipe Baltanas, Jose-Raul
Ruiz-Sarmiento and Javier Gonzalez-Jimenez, [deposit](https://doi.org/10.5281/zenodo.4311765),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [reported consent
and pose replication](https://doi.org/10.3390/s21020659). The original
202 captures cover only 16 participants. Same-session correlation and
reuse of both partitions prevent independent inference. No authorization
assumed for other people. The JSON preserves per-reference pair counts,
all-search identification rates, sample counts, pose detection, fingerprints,
identity bootstrap and the unavailable successful-only timing as null.
Zero-error bootstrap endpoints are degenerate. For zero events the one-sided
95% independent binomial upper bound is 1 − 0.05^(1/n). For two people the
event is any error per person, distinct from per-search risk.

Linux checks used existing fictional design assets. The known variant may
be a derivative. These fixtures test wiring only. Both candidate configurations
were exercised in separate processes with one encrypted gallery each.
No authorized local baseline quartet or fresh independent photographic dataset
was supplied. No Linux comparative latency or memory claim. Browser checks
include real model setup and persisted library restart at .90 with both
profiles, plus synthetic scores through the dev server. Queue gates were
traced in source. See decisions.md for exactly which cases were observed.

## Reproduction

Use the source above, Python 3.12, a private empty working area, existing
authorized pinned candidate files and the dependencies in checks.json.
Git objects must include the evidence and design branches. Use existing
local files for model checks. Do not upload weights, media or local output.

~~~sh
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pip install -r requirements-runtime.txt -r requirements-test.txt \
  numpy==1.26.4 opencv-python-headless==4.11.0.86 onnxruntime==1.28.0 \
  playwright==1.66.1 pytest==9.2.0 ruff==0.16.10 cryptography==50.0.2
P=qa-evidence/phase2
mkdir "$PRIVATE/r2" "$PRIVATE/r4"
git archive e895ae7a866cd6ac2b267407d912be1f54763059:evidence/phase-2/p2.2-p2.3/2026-12-20-r2 | tar -xC "$PRIVATE/r2"
(cd "$PRIVATE/r2" && sha256sum -c SHA256SUMS)
python "$P/reconcile.py" "$PRIVATE/r2" > "$PRIVATE/results.json"
git archive 8bd4c8bcff903d5f40540825d64faa7582e4356a:audit-results/issue-6/2026-11-30-design-final-amendments-r4/prototype/assets/img p29.jpg p29v2.jpg u1.jpg scene1.jpg scene2.jpg | tar -xC "$PRIVATE/r4"
export SENTRIFACE_PHASE2_SYNTHETIC="$PRIVATE/r4" SENTRIFACE_PHASE2_MODELS="$PRIVATE/weights"
export SENTRIFACE_BROWSER_SMOKE=1 SENTRIFACE_QA_CHROMIUM="$(command -v chromium)"
python scripts/prepare_phase2_models.py "$PRIVATE/weights" --offline
python "$P/geometry_check.py" "$PRIVATE/weights/face_detection_yunet_2023mar.onnx" "$PRIVATE/r4" > "$PRIVATE/geometry.json"
python -m pytest -q tests/test_phase2_models.py tests/test_embedding_space.py tests/test_onnx_compatibility.py tests/test_photo_review_finalization.py tests/test_model_setup.py tests/test_model_activation.py tests/test_recognition_lifecycle_filter.py tests/test_recognition_references.py tests/test_review_completion_contract.py
python -m pytest -q tests/test_phase2_parity.py tests/test_phase2_comparison.py
python -m pytest -q tests/test_phase2_browser.py
python -m pytest -q tests/test_phase2_validation.py -k 'not fictional'
for config in candidate_090 exploratory_080; do
  PHASE2_FIXTURE_CONFIG="$config" python -m pytest -q tests/test_phase2_validation.py::test_fictional_worker
done
ruff check qa-evidence/phase2 tests/test_phase2*.py
python -m compileall -q qa-evidence/phase2 tests/test_phase2*.py
python -m pip check
~~~

Checks were run incrementally at the linked source milestones. The two
worker invocations exercise one test with different configurations.
An initial synthetic subtraction assertion assumed greater precision than
float32 storage provides. The test uses 1e-7 absolute tolerance for that
stored difference only. Raw threshold comparisons remain exact. The HTML
is a standalone presentation of results.json, geometry.json and checks.json.
Reviewed at 360 and 1280 px in headless Chromium. No external assets.
Rollback is disposal of isolated libraries and return to the original checkout.
