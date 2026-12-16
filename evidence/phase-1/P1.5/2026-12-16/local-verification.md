# Local verification

Accepted dev `d6123faa56532c9d4fd705302fc4bdc5e03f9907`, tree `3e8617e4e918367588c6e642618746a8d9e72b4a`. Linux x86-64, Python 3.12 in an isolated workspace virtual environment using the repository's runtime requirements. The proposed documentation edits do not change the tested application, tests or tools.

```sh
PYTHONPATH=src python -m pytest -q tests/test_phase1_parity.py tests/test_phase1_lifecycle_checks.py tests/test_ci_plan.py tests/test_release_pipeline.py
```

Result: 171 passed, 1 skipped in 6.19 seconds. Covers existing comparator, synthetic fixed-time World and authenticated recovery-proof checks, and CI/release control tests. The first attempt stopped during collection because the new virtual environment lacked the declared cryptography dependency. The result above is from the completed run after provisioning requirements.

Original audit ZIP and all four exact member files verified. The P1.1 reference-source/installed checksum manifests and P1.2–P1.4 landed checksum manifests passed. Independently downloaded both public v3.0.0 installers, both release manifests and both provenance files. Their byte hashes match the respective pins. The other asset digests were verified through listing metadata and the accepted publication readback.
