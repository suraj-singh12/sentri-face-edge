# P1.1 · 2026-12-15 · release identity and source controls

[Issue #160](https://github.com/suraj-singh12/sentri-face-edge/issues/160) follows [the original pilot evidence](../public-reference.md). Read [the audit](../../../phase-1/original-audit/4119870/SENTRIFACE_MODEL_NEUTRALITY_AUDIT.md) §§12–14,19 and N04–15, N24, N28–30, N36–40, N46–47. Source experiments below do not close these findings.

Verified release and source tag 461759dbd62420e599a00ce7f2e028488594ec3f, installer tag 126cd9a7b8565209a0fb5fbe238c36626c356f1b, main 41198707d80dd9c66609b264a49402e012b10446, dev 0f9483db5dec6a110aacc54a2522e1348bb0a7aa. Re-read Actions 49470434833, 49520869323 and 49531133391, each success on first attempt at corresponding exact commit. delta.txt is git diff --name-status between release and dev. Only src change is APP_VERSION from 3.0.0 to 2.0.0. No installer substitution.

In a fresh directory with verify.py, run without Python optimization (uses assertions).

```bash
for r in sentri-face-edge sentriface-edge-installers; do
  gh api repos/suraj-singh12/$r/releases/tags/v3.0.0 > "$r.json"
done
gh release download v3.0.0 -R suraj-singh12/sentri-face-edge -p '*.exe' -p 'release-manifest.json' -p '*provenance.json' -p dependency-inventory.json
python verify.py > identity.json
```

identity.json records four downloaded byte checks, both public metadata inventories matched, and public build provenance. No redistribution of binaries. Builder Windows 2025 differs from the #150 Server 2022 guest. Build session inputs were absent. The later single-face VM acceptance is separate. No live entitlement, authorized pair, corpus, private snapshot or Windows guest supplied here. Real model and installed control gates BLOCKED. Candidate NOT RUN.

From a detached clean release worktree with the repository runtime and test dependencies (versions and host in controls.json), put controls.py outside it, set E to the absolute path of that external directory and run in Bash.

```bash
export PYTHONPATH="$PWD/src"
python -m pytest -q -rs tests/test_{model_activation,model_bundle_authority,model_setup,model_onboarding_api,onnx_compatibility,recognition_references,recognition_lifecycle_filter,identity_lifecycle}.py > "$E/contracts.txt"
python scripts/benchmark_world_v2.py A B > "$E/smoke.json"
PYTHONPATH=src:. python "$E/controls.py" > "$E/controls.json"
PYTHONPATH=src:. taskset -c 2 python "$E/controls.py" > "$E/affinity.json"
```

Debian 13 x64, four CPU quota, affinity initially 0–4 then CPU 2. PASS 87 tests. Generated integer pattern, padded BGR tensor, encoder tensor from a fixed slice, 512-value normalized arithmetic sequence and reversed dot product repeated identically 100 times per run. No model, detector inference, likeness, alignment claim or real library. World smoke A and B use disposable synthetic SQLite, no product media or keys, single fresh/warm reads only. Repeated A uses three independent seeds of the same 100-person / 10,000 observation fixture (generator and benchmark SHA-256 in JSON), five warm-ups then 40 same-connection reads each. p50 median and nearest-rank p95 in ms. Both original and affinity-restricted series exceed 10% block spread relative to median on at least one percentile. Keep both as noisy diagnostics. No installed timing allowance follows. No inference or startup metrics extrapolated. See SHA256SUMS for content checks.
