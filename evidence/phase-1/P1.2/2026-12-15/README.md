# P1.2 #162 local qualification

Source f9f52050235701cae4d4985ef9131422ed3ea92e, tree 904d63200413486dbd048af446eeb583695d6154, dev base b0d33b2f7d443f5f8152eca40bcd768d35d72dfa. Linux x64, Python 3.12, Node 24.22.3, Chromium. Original audit unchanged. #160 installed baseline reused within D19's scope.

N01–04 and N42: neutral role-based choices; historical POST aliases; default hash and unchanged tiers without inferred provenance; no filename-pair admission; refusal, scoped confirmation and same-file retry in Chromium. N16: optional calibration upload uses the existing checked bundle path. Mismatched JSON digest refused and matching custom bytes preserved unchanged. N17–19: use restriction and declaration attribution, narrow status and diagnostics projection; separately rebuilt tracked asset and browser rendering. N20/N31/N36: local setup CLI and wrapper, neutral guides and opt-in authorized fixture names; preserve actual rights and original historical material. Local set includes bundle, runtime, activation, licensing access, support, onboarding and legacy calibration contract tests.

```bash
npm --prefix frontend ci
npm --prefix frontend run build
npm --prefix frontend test
python -m pytest -q tests/test_{model_setup,model_onboarding_api,model_activation,model_bundle_authority,issue122_model_errors,model_provisioning,auth_api,onnx_compatibility,support_package}.py
SENTRIFACE_BROWSER_SMOKE=1 SENTRIFACE_QA_CHROMIUM=/usr/bin/chromium python -m pytest -q tests/test_browser_operator_flows.py -k 'issue122 and (previous_model or model_gate)'
PYTHONPATH=src python scripts/fetch_models.py --help
```

Chromium 3 passed, frontend 263 passed. Checked bundled entry index-Cng8C7ms.js SHA-256 46b8f851bd4f3f4f6695d643a78ab1356f39e857b5b43115701901d89ecf75be. No stale entry file or branded primary UI hints. Browser fixture is isolated. No opt-in real model fixture in this Linux checkout. Complete candidate installed parity remains assigned to later milestones. CI routing requires the normal public Windows producer at PR and landing. The dual classification does not grant public Research acquisition.
