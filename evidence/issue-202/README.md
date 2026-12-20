# Issue 202 · Recognition display review

The baseline is dev `cffcfb1f61abae56bf5b5672edf3c7f27daf0dc3`. The cleanup in #193 landed. #194 overlaps the support panel and generated assets. #180 touches generated assets and the review picker. #203 concerns release tooling. The isolated Phase 2 branches have their own qualification.

| Operator surface | Baseline finding | Display boundary |
| --- | --- | --- |
| First run, file selection, replacement | Format, dimensions, raw filenames, sizes and calibration internals | Describe each task and selection, preserve separate choices and licence declaration |
| Preparation, activation, duplicate copy, retry | File previews and server error text | Identify the pair by role, retain expiry and explicit confirmation |
| System details, paused or changed files | Technical terms and dynamic usage fields | Use readiness and recorded purpose, keep administrator controls and restriction |
| Earlier pair and restored library | Raw rollback failures and two verification hashes | Describe both roles, mask the two independent record entries and preserve equality checks |
| Launch, shared errors, activity details and filtered export | Exceptions, dynamic event details, raw records | Show fixed guidance and safe support references, preserve the audit source |
| About, copied summary and downloaded ZIP | Configuration, runtime, event data and identifiers in several sections | Project safe fields before rendering or packaging, preserve archive checksums |
| Check a photo, batch review, face decisions | Weak-match threshold, technical states and unexpected errors | Use task wording and retain operator decisions |
| People, Events, World, backup and licence export | Names, original media, history and required records belong to the operator. Graph thresholds describe relationships. | Preserve these records and controls. Inspect shared failure handling for recognition details. |
| Viewer, Operator, Custodian, Technician, Administrator | Setup, diagnostic and recovery controls already use capability checks | Keep those checks and the research and simulation warnings |

## Running app

[Issue #202](https://github.com/suraj-singh12/sentri-face-edge/issues/202) · Implementation `0a134dbf528d95d30296240e3dbeaeaaedfa3da5`. The baseline build's tree is `beab0850d1744234bba3b0050edc4e952ffcf2b6`. Use the full-size PNGs in [before](before), [after](after) and [comparisons](comparisons). Verify the captures and test output with `shasum -a 256 -c SHA256SUMS` from this directory.

- [setup](comparisons/setup.png) · [After](after/setup.png)
- [compact-setup](comparisons/compact-setup.png) · [After](after/compact-setup.png)
- [confirm](comparisons/confirm.png) · [After](after/confirm.png)
- [ready](comparisons/ready.png) · [After](after/ready.png)
- [compact-ready](comparisons/compact-ready.png) · [After](after/compact-ready.png)
- [restricted](comparisons/restricted.png) · [After](after/restricted.png)
- [replacement](comparisons/replacement.png) · [After](after/replacement.png)
- [rollback](comparisons/rollback.png) · [After](after/rollback.png)
- [support](comparisons/support.png) · [After](after/support.png)
- [activity](comparisons/activity.png) · [After](after/activity.png)
- [missing](comparisons/missing.png) · [After](after/missing.png)
- [unexpected](comparisons/unexpected.png) · [After](after/unexpected.png)
- [verification](comparisons/verification.png) · [After](after/verification.png)

Chrome on macOS, running the rebuilt static app and local test server. The operator and licence fields are synthetic. Files use repeated bytes, with a test runtime and names such as `DummyVendor-secret-202-0.onnx`. The missing-file and verification captures inject status and dummy fingerprints. Unexpected failure injects HTTP 500 and a fictitious path. The separate restoration test restores a test backup and checks wrong and matching codes against the server. The app requires independent evidence to enable the action. The controls use r4 layout, tokens and focus order. Inspection covered desktop 1440×1000, compact Settings 1024×768 and scrolling setup 390×1000. The page width matched the viewport and the measured buttons, rows, cards, captions and tags had no horizontal overflow. Enter opened the picker and confirmations. Escape returned focus from rollback. Visible text, title attributes and accessible snapshots were checked for fixture details.

## Reproduction

Run from the implementation revision with the repository's test and browser dependencies.

```sh
npm --prefix frontend run build
npm --prefix frontend test
npm --prefix frontend run lint
python -m pytest -q -rs tests/test_{issue122_diagnostics,support_package,issue122_model_errors,model_onboarding_api,model_activation,model_bundle_authority,model_setup,auth_api,listener_startup}.py
SENTRIFACE_BROWSER_SMOKE=1 python -m pytest -q tests/test_browser_operator_flows.py -k 'issue202 or model_gate or previous_model or retained_pair or roles_limit'
```

[Local output](checks.txt). 265 frontend tests, 90 Python tests plus 16 subtests and seven browser flows passed. One optional test requires an authorized file pair. Build reported the large chunk warning. ESLint exited successfully with warnings. Ruff reported the same five findings on the affected Python files at the baseline and implementation revisions. An early browser assertion saw an account notification and was scoped to the setup region before the passing run.

The synthetic flow checks first setup, interrupted preparation, retry, manual confirmation, restricted use, replacement, copied report, each ZIP member, activity details, copied reference and filtered JSONL. Other checks exercise retained, unavailable, stale, expired and failed rollback, successful rollback, restored libraries, role access and launch warning arguments. The offline test environment does not exercise an installed Windows dialog, native assistive technology, a production file pair, inference accuracy or every role by layout. People and Events were reviewed for shared displays, operator records and applicable regression coverage. The unmounted developer metrics component belongs to developer tooling.

The native picker, typed licence values, rights declaration, mandatory notices, operator records, source audit records, API fields, archive integrity digests and encrypted backups have distinct purposes and stay intact. Original files and compatible saved faces are still required. The support panel shows the address on this exact dev base. [#194](https://github.com/suraj-singh12/sentri-face-edge/pull/194) carries the address correction independently. For rollback, revert the product PR through dev and rebuild the static UI from its matching source. Retain this evidence. Owner review and hosted qualification follow in the linked issue.
