# P1.2 · Legacy-default reselection regression

[PR #163](https://github.com/suraj-singh12/sentri-face-edge/pull/163) · [Review finding](https://github.com/suraj-singh12/sentri-face-edge/pull/163#discussion_r4938618647). Former candidate 1036ec6c8470aeca1b1fa69ab6e334ed682c75f2 was superseded and [its first workflow](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49676582071) cancelled after 2m48s. No completed Windows installer.

Correction 47da68e9fb31bb61f797fd45b9efe1247ee7b9f0 shares tree f50e38e12411c9e6031f8ad23fb028b02b17a99f with tested merge ec8e19a44d865fe3e53a88c95cf477eb495ed547. In a disposable synthetic authority activate A and then historical B. Reselect B with unchanged models and declaration and omit calibration. Require duplicate B, unchanged state and calibration bytes, no new bundle, and rollback to A. Changed declarations and explicitly supplied calibration remain distinct. Only the active verified bundle can be recognized as this specific historical generated default. Normal duplicate identity and immutable fingerprints are preserved. The review thread was resolved after verification.

```bash
python -m pytest -q tests/test_{model_activation,model_bundle_authority,model_onboarding_api,issue122_model_errors}.py
```

38 passed, 3 subtests, 1 authorized-real-model fixture skipped. See focused.txt. Original #160 controlled Windows environment and audit evidence are outside this test.
