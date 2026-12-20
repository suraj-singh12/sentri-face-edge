# #206 review-fix Edge requalification · 6cb10b209454bb9b05552a66956fd01f9dd9d926

Devin Review findings 2–5 changed Edge startup, readiness and library admission, so the Edge
Commercial BYOM 2.0.0 installer was rebuilt once from PR head `6cb10b20` (tree
`f457ee8579ba541a043df7b4782497b8b10c475b`) on the same Windows Server 2022 host.
Flex keeps its `faf6488f` installed qualification in `../final-206`: the review fixes do not
change its replacement/rollback path, and its source tests passed at `6cb10b20`.

- Installer SHA-256 `65ab2fa42d348b50c4e049694475a3166676fd52e5743cb33f79f0d328cae18b`.
- `inspect.log`, `installed-inspection.json`: clean installed-artifact inspection passed.
- `lifecycle.log`, `lifecycle/`: install, repair, uninstall, populated reinstall and downgrade refusal passed.
  Synthetic fixture-account password hashes are redacted.
- `installed.log`: activation failure/stale plan, rollback and upload refusal, protected activation,
  mismatched repair refusal, renamed repair, restart and same-version repair passed.
- `browser.log`, `screens/`: installed keyboard setup, confirmation, ready Settings, protected repair
  and compact layout passed.
- `installed-first-attempt-missing-onnx.log`: the first run stopped before testing because the
  host Python lacked the test-only `onnx` fixture generator; it was installed and the run repeated.
