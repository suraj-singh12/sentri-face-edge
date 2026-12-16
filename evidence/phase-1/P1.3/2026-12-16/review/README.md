# P1.3 review follow-up and targeted qualification

[Issue #164](https://github.com/suraj-singh12/sentri-face-edge/issues/164) · [PR #166](https://github.com/suraj-singh12/sentri-face-edge/pull/166) · [Original audit](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/INDEX.md). Follow-up source `085f1bf9a7490f1f7187ce9ae6a66dc2f117c8e8`, tree `ffcd005473c4599491aee794c057cb9fc84f1f3c`, from dev `8693894654d2e2a77d7d44a349a2c21b54d63b2a`. Prior [run 49738480138](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49738480138) was cancelled on superseded source after review. The initial SQLite, synthetic and encrypted backup verification is in the [lineage record](../lineage/README.md).

Focused outcomes and skips are in [the captured test results](test-results.txt). Frontend lint and production build completed. The single Python skip is the opt-in native model-backed exercise.

## Review dispositions

- [Installed Windows cannot use the source CLI to bind lineage](https://github.com/suraj-singh12/sentri-face-edge/pull/166#discussion_r4941914607). The installed application's authenticated, loopback-only Model Setup gate now inspects and records lineage under the existing administrator authorization and application lock. The endpoint rechecks model and inventory identity before the write. Unknown origin stays restricted and the verified record does not activate a candidate. Viewer and Technician requests were denied.
- [A mismatched restore hid the controls needed to restore the safety backup](https://github.com/suraj-singh12/sentri-face-edge/pull/166#discussion_r4941914779). Model Setup makes eligible backups accessible to the same existing role and uses the existing typed restore confirmation and authenticated server operation. The Chromium fixture restored an unbound backup, observed a paused engine and empty index, restored the safety backup without changing the active model, then exercised explicit legacy binding. Wrong inventory was safely refused. The saved vector was preserved.
- [Erased faces counted as live model-bound data](https://github.com/suraj-singh12/sentri-face-edge/pull/166#discussion_r4941914927). The presence check and private fingerprint keep pending, archived, proof-only and soft-deleted vectors, with erased vectorless history stubs excluded. The focused test checks both the soft-deleted restriction and the preserved stub after rebinding an empty library.

## Reproduce

From the candidate checkout with the repository's test dependencies. Chromium uses locally generated fixture data and the existing inert model runtime factory. The app UI and backup service run normally. The first browser iterations exposed a stale test list after fixture insertion and an attempt to read a response body after navigation. Both harness issues were corrected before the recorded pass.

```bash
PYTHONPATH=src python -m pytest -q tests/test_{embedding_space,phase1_lifecycle_checks,model_activation,model_onboarding_api,model_setup,onnx_compatibility,cli,issue122_model_errors,backup_api,backup_service}.py
npm --prefix frontend run build
cd frontend && npm run lint && npm test
```

```bash
SENTRIFACE_BROWSER_SMOKE=1 PYTHONPATH=src python -m pytest -q tests/test_browser_operator_flows.py -k 'model_gate_restores_safety_backup_and_records_verified_lineage or use_previous_model_files'
```

The original installed proof and World results are unchanged. This pass makes no claims about recognition parity on real weights, native Windows legacy binding or full installed acceptance. Exact installed candidate replay remains assigned to P1.5.
