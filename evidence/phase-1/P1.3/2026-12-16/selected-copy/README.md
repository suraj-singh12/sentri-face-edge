# P1.3 original copied model verification

[PR #166 review](https://github.com/suraj-singh12/sentri-face-edge/pull/166#discussion_r4942005030) · [Prior review and local tests](../review/README.md). Source `6b9ba47e24fc071fe625e19cba095785200cea35`, tree `2eed32a1f2d4432f2c32e59133190e73eec2e9c5`. The [superseded run](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49740206811) completed scope classification before cancellation and produced no accepted package.

The lineage verification dialog follows the actual copied pair currently selected by the administrator. The backend's newest-candidate view, bundle selection and normal activation authority retain their roles. The Chromium test reselects an older copied pair while another pair is active, compares its verified space and private inventory, observes that binding leaves the other pair active, then activates the older pair with the normal explicit confirmation. It exercises backup/restore safety, wrong-inventory rejection, exact saved-vector preservation and rollback alongside this path. Fixture model files are inert and the vectors are synthetic. The controlled Windows baseline was not accessed.

Three Chromium tests and four focused frontend tests passed. Scoped frontend lint and the production frontend build passed. See [captured results](test-results.txt).

```bash
npm --prefix frontend run build
SENTRIFACE_BROWSER_SMOKE=1 PYTHONPATH=src python -m pytest -q tests/test_browser_operator_flows.py -k 'model_gate_restores_safety_backup_and_records_verified_lineage or use_previous_model_files'
cd frontend && node --test tests/model-onboarding.test.mjs tests/p12-backup-restore.test.mjs
```
