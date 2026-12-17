# CI.1 routing and telemetry qualification record

CI.0 was accepted at [86f5212](https://github.com/suraj-singh12/sentri-face-edge/commit/86f52124adf7adc13f1094cd71ce3951d8b38ac5). Original findings CI-002, CI-006 and related CI-009 are in the [pinned register](https://github.com/suraj-singh12/sentri-face-edge/blob/86f52124adf7adc13f1094cd71ce3951d8b38ac5/docs/ci-efficiency/findings.json). Parent [#169](https://github.com/suraj-singh12/sentri-face-edge/issues/169) and bounded [#170](https://github.com/suraj-singh12/sentri-face-edge/issues/170) authorize this milestone.

## Scope before activation

| Existing check | Purpose and failure classes | Candidate protection |
| --- | --- | --- |
| Scope against synthetic merge or push parent | Stale SHA, wrong base, missing tree, ambiguous history, malformed comparison | Original event and parent identity, committed paths and full fallback. A Git/planner failure after diff discovery now fails scope on dev. |
| Markdown workflow | Broken links, missing section, invalid file type, unknown or mixed release-surface changes | Exact named files only, regular files on both sides, rendered link/section validation, full for creation, deletion, executable bits, moves and mixed inputs. |
| Source matrix and installed Windows | Native, build, release and installer defects | Lightweight route covers one existing inert checkpoint JSON input. The underlying test module has a native Windows case and retains the existing applicable full route. Source, dependencies, workflow, approvals, package and distribution changes keep their engineering and package obligations. |
| Release checkpoint and publication | Failed/wrong workflow, stale commit, receipt, early publication, changed approvals | Synthetic checkpoint tests and existing release suite exercise refusal offline. Formal release workflow, environment and publication gates remain in force. |
| First failure, concurrency and investigation | Superseded results, unrelated reruns replacing diagnostics, release interruption | Current event-scoped cancellation remains. Guidance requires first-attempt custody and a supported, justified failed-job retry. Route/QA fields are observational and terminal status is authoritative. |

## Candidate evidence

Base `d6123faa56532c9d4fd705302fc4bdc5e03f9907`, PR head `3261f2a3a8e290e142a0a6c97b7985b75c3388aa`, tree `f037718ca81ae5b36c7e6161d9a0ddf024d12002`. [PR #171](https://github.com/suraj-singh12/sentri-face-edge/pull/171) · [Ordinary qualification](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/49951379968).

Focused source results were 363 pass and one native platform skip before two additional negative planner cases. The final planner and checkpoint suite passed 82. Rendered documentation link and git whitespace checks passed. Local tests covered reviewed files, inert synthetic data, unsafe mixed changes, renames, deletion, executable-bit changes, approval blocking, invalid event identity and exact artifact admission failures.

P1.5 [PR #168](https://github.com/suraj-singh12/sentri-face-edge/pull/168) remains independently owned. The source target and candidate were unchanged at CI.1 submission. This PR edits a tooling step in ordinary CI and general telemetry. The private release workflow, release credentials, P1.5 receipt names and payload outputs are outside the change.

## Status and rollback

**Implemented — validation pending.** The full policy-change PR and independent review were pending at submission. A narrow-lane historical comparison with the 23-second docs and 35-second synthetic tooling runs in [#146](https://github.com/suraj-singh12/sentri-face-edge/issues/146) requires a comparable naturally occurring revision. No savings are charged to the candidate full run. A reviewed dev revert restores previous routes and reporting while preserving historical evidence.
