# CI efficiency and reliability

Follow the [campaign tracker](https://github.com/suraj-singh12/sentri-face-edge/issues/169), the [original audit](https://github.com/suraj-singh12/sentri-face-edge/blob/86f52124adf7adc13f1094cd71ce3951d8b38ac5/INDEX.md) and the [current implementation record](STATUS.md). The evidence branch preserves the nine original findings and is the permanent home for measured comparisons.

## Development qualification

The original scope gate compares the committed checkout against the event base, checks review-branch identity and validates changes to the approval register. Its routes select checks by affected contract while retaining conservative qualification for unknown inputs, dependency drift and packaged-runtime failures. [Release process](../RELEASE_PROCESS.md#development-qualification-141)

The [planner](../../scripts/ci_plan.py) compares the complete committed trees for every configured pull request, push and merge group. It verifies the event identity, PR parents or push ancestry and uses NUL-delimited Git output with rename detection off. This covers both sides of a move, multi-commit pushes and paths beyond GitHub’s workflow filter limit. Topic pushes outside the existing branch triggers need no runner. The separate label workflow applies the same documentation decision.

A documentation-only diff uses one Linux routing job in ordinary CI. The backend matrix, frontend, browser smoke, packaging and formal release jobs all skip. The existing Windows check remains in the graph. Keep the router active on protected branches so GitHub can report the required check. A workflow-level path filter can omit that context or miss late paths. The router needs Git and Python 3.12 with its standard library. It installs no application or Markdown dependencies.

Documentation includes ordinary Markdown throughout the repository and presentation media in documentation, screenshot, diagram and QA evidence directories. Additions, edits and deletions are eligible when every present side is a regular non-executable file. Product assets, shipped notices, release-note inputs, packaging and compliance inputs, workflow definitions and protected acceptance contracts retain engineering qualification. Review exclusions when introducing a new consumer of documentation files. Keep the existing tooling route for previously reviewed orchestration and synthetic fixture edits. Unknown paths, unsafe modes and ambiguous comparisons retain conservative engineering checks.

Check Markdown locally with Python 3.12 and cmarkgfm from the [documentation tool versions](../../.github/dev-docs-requirements.txt). From the root of a clean checkout run the following command before submitting documentation.

```sh
python -c "from scripts.ci_plan import git, validate_docs; files = set(git('ls-files', '-z', '*.md').strip(chr(0)).split(chr(0))); validate_docs(files, files, sections=True)"
```

### Owner-approved layer routing (#208)

Verified PRs, pushes and merge groups targeting dev or main use the following selection. The router remains the required source of scope evidence.

| Change | Checks | Windows installer |
| --- | --- | --- |
| Documentation | Router only | No |
| UI source, static/generated UI assets, frontend and the existing browser tests | Frontend tests, build/asset drift and browser smoke | No |
| Ordinary backend source and backend tests | Full backend suite on Linux, macOS and Windows | No |
| UI and backend | Both suites | No |
| Owner-side release coordinator and its offline tests | Focused coordinator unittest suite | No |
| Coordinator plus UI/backend | Union of affected suites. The backend suite already collects coordinator tests. | No |
| Actual packaging inputs, dependency/build changes, protected native/runtime or security contracts, CI policy changes, unknown or unsafe scope | Existing conservative full engineering and applicable Windows checks | As required by packaging policy |
| Formal numeric release cut | Full cross-platform backend, frontend and browser qualification | Required formal Windows build and approval gates |

The coordinator route recognizes only `scripts/release_cut.py` and `tests/test_release_cut.py` plus recognized document or application paths. Both coordinator files must exist as regular blobs for a narrowed route. Its isolated test job uses standard-library mocks, has read-only contents access and never runs the release command or receives publication credentials. Failure fails that job without expanding a verified route into an installer build.

Include tests for every affected layer, including cross-layer changes. The planner evaluates both sides of the full committed diff, refusing narrowed routes for unsafe modes, unknown paths or unverifiable event comparisons. Deliberate acceptance labels on non-documentation PRs require both engineering suites regardless of which workflow owns the deduplicated Windows build. Direct packaging and native-runtime contracts remain protected; the shared classifier also explicitly protects secure-file I/O, authentication, encrypted backup and recovery, integrity repair, and database schema/storage modules. Historical hardening and formal release branch routing remains unchanged. No reduction in backend test-node coverage or relaxation of formal release gates is authorized.

The existing GitHub Actions metadata contains assigned runner, terminal outcome, step timestamps and attempt number. The existing sanitized QA reports include Git tree and, where validated, dependency-cache outcome or candidate archive ID and digest. Use native job metadata and installer log phase markers to measure setup, dependencies, tests, compilation, packaging and upload. A missing cache or artifact field denotes unavailable telemetry.

## Failure and retry

Archive the initial job outcome, exact SHA, attempt, relevant sanitized diagnostics and available artifact identities before considering a retry. Diagnose a failing assertion or a persistent environment error before spending on another attempt. For a transient infrastructure failure, use one justified GitHub failed-job or individual-job retry with the same revision and required dependencies, if all successful evidence remains applicable and retained. Record the classification, reason, scope and every attempt in the issue. A passing retry does not erase the first failure. Superseded PR revisions already cancel independently of release pushes. Preserve fresh qualification for changed inputs, missing evidence, stale artifacts or ambiguous provenance. Follow the release procedure and its separate approval requirements for formal qualification and publication.

## Native platform shadow qualification

Whenever the dev backend lane is selected, backend jobs run the same pytest command and full applicable Linux, Windows and macOS matrix. The shadow plugin records every collected test node and outcome without deselecting tests. It includes test source identities, Git commit/tree, a pinned dependency-lock object, runner image and CPU architecture, and distinguishes declared platform skips from unexplained skips. Parametrized node identities use fingerprints, with argument values and skip text omitted from the artifact.

The earlier native shadow campaign nominated existing regular frontend edits for narrower native test selection. This was observational. Under #208 a verified UI-only diff runs the frontend and browser lanes, without allocating the backend matrix. The separate native test-node selection proposal remains observational and is not activated for backend changes. Any changed test file, new node, unclassified test, sensitive input, unknown path, merge queue, release or packaging obligation keeps the proposed conservative scope. Known native and cross-platform groups, installed and licensing checks, and unresolved contracts remain in the proposal. Chromium-dependent tests also remain required in the proposal because the ordinary Linux backend observation does not execute their opt-in browser paths. Formal release qualification continues the full supported-platform matrix and separate installed test.

The backend QA artifact includes `native-shadow.json` for dev runs. Use `python scripts/compare_native_shadow.py before.json after.json --portable-linux linux.json` after retrieving the exact trusted artifacts. A before-and-after pair needs the same native platform, image, architecture and lock with clean source, and the paired Linux result must have the same after tree and lock. Missing nodes, collection changes, changed outcomes, unexplained skips, and proposed omissions without a Linux pass prevent an equivalence verdict. Prefer naturally occurring qualified events. Require the campaign’s matched shadow sample and explicit archived coverage acceptance before enabling any reduction within a selected backend suite. Full formal qualification keeps the existing matrix. Roll back the layer-routing policy by reverting its implementation PR.
