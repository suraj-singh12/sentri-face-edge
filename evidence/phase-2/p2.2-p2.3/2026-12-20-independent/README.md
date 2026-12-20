# Phase 2 independent trial · access decision and verified controls

20 December 2026 · #177, #197 and #198 · N41 open · **No new photographic trial**

[Offline HTML report](report.html) · [Frozen specification](independent-v1.json) ·
[Historical aggregates and trial status](results.json) · [Test record](checks.json) ·
[SHA-256](SHA256SUMS) · [Protocol, source review and prospective commands](https://github.com/suraj-singh12/sentri-face-edge/blob/8f23ac0cc7665d6de18172b15a455b67bf1c1915/docs/model-neutrality/INDEPENDENT.md)

## Recommendation A · Continue to independent qualification only

The exploratory detector recovered coverage but missed 13 of 65 known searches.
Two unknown participants cannot establish safety. No commercial, deployment,
release, rights or redistribution approval. Keep the 0.21 margin evaluator-only
and require human confirmation. No runtime changes.

The independent trial is blocked. Its results and partitions are null.
[Private cohort custody #211](https://github.com/suraj-singh12/sentri-face-edge/issues/211)
and [baseline use basis #212](https://github.com/suraj-singh12/sentri-face-edge/issues/212)
are distinct dependencies. The candidate files passed offline verification.
No photographic files were acquired. The Cloud proxy denied access to publisher
portals even after retry. No provider refusal inferred. Accessible research
interfaces and Sony's withdrawal guidance do not confer biometric permission.
No authorized independent labels or prior study exclusion receipt were found.

The only photographic numbers come from [corrected R2](https://github.com/suraj-singh12/sentri-face-edge/tree/e895ae7a866cd6ac2b267407d912be1f54763059/evidence/phase-2/p2.2-p2.3/2026-12-20-r2).
MAPIR Faces Dataset by Samuel-Felipe Baltanas, Jose-Raul Ruiz-Sarmiento and
Javier Gonzalez-Jimenez, [source](https://doi.org/10.5281/zenodo.4311765),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [reported consent
and pose experiment](https://doi.org/10.3390/s21020659). The adaptation
regroups aggregate R2 counts and presents distributions and inferred primary
prompts from the [#209 review gates](https://github.com/suraj-singh12/sentri-face-edge/tree/5c4d5d790b5332c25e8fd15c07bac57b3ec43a71/evidence/phase-2/p2.2-p2.3/2026-12-20-validation).
The all-zero FPIR bootstrap in R2 is degenerate. Ignore it as a safety bound.
No new generalization, Linux performance or per-subject claim. R2's diagnostic
calibration is the rebound evaluation profile used to collect scores. The
trial profile encodes its separately verified conservative thresholds.

## Reproduce the checks without participant data

Use source 8f23ac0cc7665d6de18172b15a455b67bf1c1915, tree
8da5a42c82dd15ee4979922d1da51c00000deaed. Parent #209 at
18e37fe8a7924ea053051deb24cd8881d345ccec. Registration
4a8576e91f5dac4d1e173e8576ed4f921c7ac04d and access record
dc9f5d320a97f5d260d92ab0fe2c1dab1b150cc5 precede the checks.
Use Python 3.12 in a local virtual environment, the dependency versions in
checks.json, the two verified existing candidate files, a new private scratch
root and the evidence and design Git objects. The HTML is a standalone
presentation of the aggregate files. Verification used headless Chromium
at widths 360 and 1280 with zero external resource requests.

~~~sh
set -eu
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pip install -r requirements-runtime.txt -r requirements-test.txt \
  numpy==1.26.4 opencv-python-headless==4.11.0.86 onnxruntime==1.28.0 \
  pytest==9.2.0 playwright==1.66.1 ruff==0.16.10
P=qa-evidence/phase2
mkdir "$PRIVATE/r2" "$PRIVATE/r4"
git archive e895ae7a866cd6ac2b267407d912be1f54763059:evidence/phase-2/p2.2-p2.3/2026-12-20-r2 | tar -xC "$PRIVATE/r2"
(cd "$PRIVATE/r2" && sha256sum -c SHA256SUMS)
python "$P/trial_record.py" "$PRIVATE/r2" > "$PRIVATE/results.json"
git archive 8bd4c8bcff903d5f40540825d64faa7582e4356a:audit-results/issue-6/2026-11-30-design-final-amendments-r4/prototype/assets/img p29.jpg p29v2.jpg u1.jpg scene1.jpg scene2.jpg | tar -xC "$PRIVATE/r4"
export SENTRIFACE_PHASE2_MODELS="$PRIVATE/weights" SENTRIFACE_PHASE2_SYNTHETIC="$PRIVATE/r4"
export SENTRIFACE_BROWSER_SMOKE=1 SENTRIFACE_QA_CHROMIUM="$(command -v chromium)"
python scripts/prepare_phase2_models.py "$PRIVATE/weights" --offline
python -m pytest -q tests/test_phase2_independent.py tests/test_phase2_comparison.py
python -m pytest -q tests/test_phase2_parity.py tests/test_phase2_models.py tests/test_embedding_space.py tests/test_model_activation.py tests/test_phase2_validation.py -k 'not fictional'
for config in candidate_090 exploratory_080; do
  PHASE2_FIXTURE_CONFIG="$config" python -m pytest -q tests/test_phase2_validation.py::test_fictional_worker
done
ruff check qa-evidence/phase2 tests/test_phase2*.py
python -m compileall -q qa-evidence/phase2 tests/test_phase2*.py
~~~

Focused tests passed incrementally. Counts exclude repeat executions. Two
separate processes ran the same fictional-worker test at the two candidate
settings. Those controls and injected-score Chromium checks exercise the
evaluator and operator path only. No final scores were available to tune
against. The next step is the private preflight in the linked protocol,
after data authorization. Discard disposable stores to roll back.
