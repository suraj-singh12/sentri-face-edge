# Addendum to installed acceptance · 2026-12-20 04:45 UTC

These additional checks use the retained 2.0.0 unsigned installers built at
6af119019b1d330358c9d2c93b9f46113d3b6742 with the installed libraries from final-accept.
They cover two cases omitted by the standard lifecycle harness. The original reports
retain their exclusions. From the combined Windows checkout on a disposable host
with no current registration, run the following with the evidence checkout as a sibling.

```bash
PYTHONPATH=src python ../sf205-proof/evidence/issue-205/interruption.py edge
PYTHONPATH=src python ../sf205-proof/evidence/issue-205/interruption.py flex
```

| Expectation | Edge | Edge Flex |
| --- | --- | --- |
| Stop only the new installer process tree during extraction | 10 entries, incomplete installation, no registration, original database hash | Same |
| Retry from original installer | Exact application SHA-256 and same database bytes | Same |
| Stop on injected v38 allocation failure after v37 schema changes | Native exit 1 with injected error, verified pre-migration backup, v36 retained, no new restore column, person and original policy preserved | Same |
| Remove fixture trigger only, restart and migrate | HTTP 200, v38, Somebody 9 and allocation retained, no foreign key violations, policy unchanged and initial backup still verified | Same |
| Uninstall via Windows registration | Passed removal of application and registration, policy preserved | Same |
| Completely clean directory after interrupted setup and subsequent uninstall | Residual Inno files | Residual Inno files |

The encrypted v36 fixtures have one synthetic person, the policy from their installed
library, an empty allocation table and an aborting fixture trigger. This exercises native
migration handling. A real published installer upgrade and a second host remain open.

Inno registered unins001.exe on retry. The first Edge harness assumed unins000.exe and
exited 1 on that stale copy. Running the registered command succeeded. The initial
inventory also caught an asynchronous deletion and a temporary file. After exit, each
directory contained an empty unins000.dat, the interrupted unins000.exe and one
is-*.tmp. Use Windows Installed apps to select the registered uninstaller. Preserve
unknown files. Clean install inspection must still use a fresh empty target and its exact
inventory checks. Forced interruption during upgrade or later registration was outside this case.

- [Edge results and final inventory](edge/interruption.log)
- [Original Edge harness failure](edge/interruption-uninstaller-failure.log)
- [Registered cleanup and initial residual assertion](edge/registered-uninstall.log)
- [Flex results and inventory](flex/interruption.log)
- [Updated harness](../interruption.py)
