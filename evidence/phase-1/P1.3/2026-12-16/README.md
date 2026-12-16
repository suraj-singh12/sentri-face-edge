# P1.3 lifecycle checkpoint and P1.4 dependency

[#164](https://github.com/suraj-singh12/sentri-face-edge/issues/164) · [#165](https://github.com/suraj-singh12/sentri-face-edge/issues/165) · [Original audit](https://github.com/suraj-singh12/sentri-face-edge/blob/ab5e8d9cc442bb5edd36439d12713d0e10338178/INDEX.md). Local candidate 67ae6867dfe3e94d6bb4bd585349311057515777, tree 6a9daf986b92157d759ce60e080f86fdf7969b1a from dev 8693894654d2e2a77d7d44a349a2c21b54d63b2a. Neither milestone has an accepted PR or merge here.

## Verified locally

- N09. Before publication, an interrupted intent cannot activate a pair. After publication, the locked server startup checks the exact pointer, candidate fingerprint and terminal receipt. A published transition with a missing receipt can be reconciled using its existing intent. A CLI process encountering a pending intent refuses and leaves reconciliation to locked startup. A corrupted previous bundle is retained, makes rollback unavailable and leaves a valid current bundle operational. A receipt write failure keeps restart evidence.
- N10/N11/N46. The candidate checks the persisted, pending and initial-scan embedding tables before prepare and execute. A populated library may retain its active detector and recognizer bytes through a calibration or usage change. Different bytes and missing authority are refused. Synthetic source entry points refuse active and pending ONNX authorities. This does not authenticate older rows or backups. In particular, model setup on a populated restore with no active authority is refused by the candidate, so the qualified #150 restore-plus-BYOM workflow needs a compatible provenance decision before integration. Direct restore onto an existing active pair still needs an authenticated source-space gate before the database or index can be published. Keep these findings open.
- N13/N43/N44/N47. Added defensive input and vector checks, corrected Linux service arguments, required explicit force to overwrite flat metadata and reported ONNX calibration tiers through the verified reader. Preserve inference math. Linux native service qualification and controlled real-model compatibility remain pending.
- N18/N42. Reused accepted P1.2 role-scoped declaration, private-field and edited-confirmation controls. Focused API tests also ran on the candidate.
- World v2. Pin as_of at request time and compare complete response content except generated_at, with timezone and nested calculation_scope linkage verification. The local test repeats a fixed source query and detects changed counts and linked time. The original exact failure remains recorded. The installed replay needs the corresponding private capture or targeted fixed-query return.
- Recovery proof. The QA check requires an authenticated recovery kit matching the sealed digest, authorized held destination, archive identity and a selected receipt plus artifact digest from the sealed inventory. It accepts a different sealed archive on a copy with its own valid proof. A synthetic exercised check detects wrong sealed inventory, wrong kit and missing proof. This supplements a strict snapshot comparison and never waives other changes. Original Windows failure remains until the private copies or equivalent authenticated results are checked.

## Reproduce

From the exact clean source checkout with existing repository test dependencies:

```bash
PYTHONPATH=src python -m pytest -q tests/test_{phase1_lifecycle_checks,model_activation,model_onboarding_api,model_setup,model_provisioning,onnx_compatibility,cli,listener_startup,recovery_selector,phase1_parity,world_graph_v2_freeze,issue122_model_errors,model_bundle_authority}.py
PYTHONPATH=src python -m pytest -q tests/test_{linux_source_runtime,linux_source_key_custody,linux_source_recovery,macos_source_runtime,source_launcher,windows_source_launcher,backup_api,support_package}.py
```

The second suite was run before the final split that reserves intent reconciliation for locked server startup. The final first suite covers that split. This uses only synthetic or existing repository test inputs. No baseline, full boot or performance series repeated. No workflow dispatch or installer build.

## Decision needed

A current pointer, matching dimensions, backup key and vector bytes cannot establish what produced the historical, staged and restored vectors. Use an owner-authorized evidence-backed lineage record for the supported legacy restore fixture, and agree the behavior for genuinely unknown origin. A possible safe approach is to retain existing data in a restricted state that disables recognition until a verified model binding is available. This changes legacy behavior and needs a product decision plus controlled qualification. Keep the artifact, OS account and key custody of the sealed Windows baseline intact. Return only proof, fixed-query results and authorized lineage attestations through the approved evidence path.

P1.4 is approved and queued after P1.3. A read-only query against the documented private Research repository returned HTTP 404. It did not establish deployment or rights. An owner-reviewed redacted inventory must cover running workflows and refs, permissions, retained artifacts, model rights and active, dormant and multi-user upgrade cases before withdrawal-dependent work. No private workflows were dispatched.
