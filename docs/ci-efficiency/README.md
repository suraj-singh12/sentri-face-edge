# CI efficiency and reliability

Follow the [campaign tracker](https://github.com/suraj-singh12/sentri-face-edge/issues/169), the [original audit](https://github.com/suraj-singh12/sentri-face-edge/blob/86f52124adf7adc13f1094cd71ce3951d8b38ac5/INDEX.md) and the [current implementation record](STATUS.md). The evidence branch preserves the nine original findings and is the permanent home for measured comparisons.

## Development qualification

The original scope gate compares the committed checkout against the event base, checks review-branch identity and validates changes to the approval register. Its full backend, frontend, browser and Windows routes detect implementation changes, unknown inputs, dependency drift and packaged-runtime failures. [Release process](../RELEASE_PROCESS.md#development-qualification-141)

The [planner](../../scripts/ci_plan.py) compares the complete committed trees for every configured pull request, push and merge group. It verifies the event identity, PR parents or push ancestry and uses NUL-delimited Git output with rename detection off. This covers both sides of a move, multi-commit pushes and paths beyond GitHub’s workflow filter limit. Topic pushes outside the existing branch triggers need no runner. The separate label workflow applies the same documentation decision.

A documentation-only diff uses one Linux routing job in ordinary CI. The backend matrix, frontend, browser smoke, packaging and formal release jobs all skip. The existing Windows check remains in the graph. Keep the router active on protected branches so GitHub can report the required check. A workflow-level path filter can omit that context or miss late paths. The router needs Git and Python 3.12 with its standard library. It installs no application or Markdown dependencies.

Documentation includes ordinary Markdown throughout the repository and presentation media in documentation, screenshot, diagram and QA evidence directories. Additions, edits and deletions are eligible when every present side is a regular non-executable file. Product assets, shipped notices, release-note inputs, packaging and compliance inputs, workflow definitions and protected acceptance contracts retain engineering qualification. Review exclusions when introducing a new consumer of documentation files. Keep the tooling route for previously reviewed orchestration and synthetic fixture edits. Unknown paths, mixed implementation changes, unsafe modes and ambiguous comparisons retain engineering checks.

Check Markdown locally with Python 3.12 and cmarkgfm from the [documentation tool versions](../../.github/dev-docs-requirements.txt). From the root of a clean checkout run the following command before submitting documentation.

```sh
python -c "from scripts.ci_plan import git, validate_docs; files = set(git('ls-files', '-z', '*.md').strip(chr(0)).split(chr(0))); validate_docs(files, files, sections=True)"
```

The existing GitHub Actions metadata contains assigned runner, terminal outcome, step timestamps and attempt number. The existing sanitized QA reports include Git tree and, where validated, dependency-cache outcome or candidate archive ID and digest. Use native job metadata and installer log phase markers to measure setup, dependencies, tests, compilation, packaging and upload. A missing cache or artifact field denotes unavailable telemetry.

## Failure and retry

Archive the initial job outcome, exact SHA, attempt, relevant sanitized diagnostics and available artifact identities before considering a retry. Diagnose a failing assertion or a persistent environment error before spending on another attempt. For a transient infrastructure failure, use one justified GitHub failed-job or individual-job retry with the same revision and required dependencies, if all successful evidence remains applicable and retained. Record the classification, reason, scope and every attempt in the issue. A passing retry does not erase the first failure. Superseded PR revisions already cancel independently of release pushes. Preserve fresh qualification for changed inputs, missing evidence, stale artifacts or ambiguous provenance. Follow the release procedure and its separate approval requirements for formal qualification and publication.

## Native platform shadow qualification

The dev backend jobs run the same pytest command and full applicable Linux, Windows and macOS matrix. The shadow plugin records every collected test node and outcome without deselecting tests. It includes test source identities, Git commit/tree, a pinned dependency-lock object, runner image and CPU architecture, and distinguishes declared platform skips from unexplained skips. Parametrized node identities use fingerprints, with argument values and skip text omitted from the artifact.

Only an existing regular-file change confined to frontend source or frontend tests on an eligible verified dev PR/push is nominated for a narrower native lane. The nomination is observational. Any changed test file, new node, unclassified test, sensitive input, unknown path, merge queue, release or packaging obligation keeps the proposed conservative scope. Known native and cross-platform groups, installed and licensing checks, and unresolved contracts remain in the proposal. Chromium-dependent tests also remain required in the proposal because the ordinary Linux backend observation does not execute their opt-in browser paths. Formal release qualification continues the full supported-platform matrix and separate installed test.

The backend QA artifact includes `native-shadow.json` for dev runs. Use `python scripts/compare_native_shadow.py before.json after.json --portable-linux linux.json` after retrieving the exact trusted artifacts. A before-and-after pair needs the same native platform, image, architecture and lock with clean source, and the paired Linux result must have the same after tree and lock. Missing nodes, collection changes, changed outcomes, unexplained skips, and proposed omissions without a Linux pass prevent an equivalence verdict. Prefer naturally occurring qualified events. Require the campaign’s matched shadow sample and explicit archived coverage acceptance before enabling any reductions. For full qualification the existing matrix remains the operational path and rollback reverts the observation code only.
