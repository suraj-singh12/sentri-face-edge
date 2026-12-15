# N45 local qualification · 2026-12-15

[#156](https://github.com/suraj-singh12/sentri-face-edge/issues/156) · [Exact source](https://github.com/suraj-singh12/sentri-face-edge/commit/4219dd7df344a633f8eaceaaa369a6e8b53a8303)

Base `8dcdc817c12b8453e0a162fb95c99a6e61fa797f`. Source `4219dd7df344a633f8eaceaaa369a6e8b53a8303`, tree `3df36df6e395d7ba682eac6b0dc408e06788dd55`. Qualification ran on Linux, CPython 3.12.14, using the repository release constraints for the Python runtime and test dependencies. Actionlint 1.7.7 succeeded for the four workflows; committed whitespace and all nine campaign document paths and their relative link targets checked clean.

## Focused tests

```sh
python -m pytest -q tests/test_ci_plan.py tests/test_ci_packaging_acceptance.py tests/test_ci_reuse.py tests/test_ci_installer.py tests/test_release_pipeline.py tests/test_research_model_acquisition.py tests/test_offline_packaging.py tests/test_release_self_test.py
```

Exact-commit output:

```text
........................................................................ [ 22%]
........................................................................ [ 45%]
........................................................................ [ 67%]
..............................................................s......... [ 90%]
..............................                                           [100%]
317 passed, 1 skipped in 10.93s
```

The single skipped test requires Windows/filesystem semantics. Tests use temporary Git repositories, fake metadata, inert artifact bytes, and synthetic release fixtures. The regression cases verify a valid dev merge and first parent, short/invalid/zero/batched comparison protection, fork and tree mismatches, both acceptance labels, guarded release approvals and fail-closed exact artifact validation. The acquisition tests stub network and cache access.

## Committed workflow matrix

Parsed the baseline and candidate workflow YAML. The branch sets are identical except for dev in the ordinary workflow and the explicit evidence target exclusion in the label workflow. The match table below reports the event branch (the target for a pull request). GitHub is the authority for hosted scheduling; this matrix is an offline check of the committed filter patterns.

```text
push dev: before=False after=True
push fix/issue-156-dev-ci: before=False after=False
push evidence/model-neutrality: before=False after=False
push main: before=True after=True
push v2-hardening-followups: before=True after=True
push release-v2.0.0-hardening: before=True after=True
push release-3.0.0: before=True after=True
pull_request dev: before=False after=True
pull_request fix/issue-156-dev-ci: before=False after=False
pull_request evidence/model-neutrality: before=False after=False
pull_request main: before=True after=True
pull_request v2-hardening-followups: before=True after=True
pull_request release-v2.0.0-hardening: before=True after=True
pull_request release-3.0.0: before=True after=True
Merge queue preserved. Evidence target excluded. Legacy reuse, platform gates, and exact Windows producer unchanged. Numeric formal planner plus push/ref guard; release and manual dispatch workflow unchanged.
```

The live dev rules endpoint returned no effective rules and branch metadata reported protection disabled. A normal dev push cannot start the historical reuse job. A same-repository matching PR tree may share a single live producer under the exact SHA/parent checks. The optimization grants no authority to reuse an earlier run or perform publication. The dev migration must still be observed on hosted PR and landed push events. The evidence branch had zero GitHub Actions runs for the investigation append when checked.
