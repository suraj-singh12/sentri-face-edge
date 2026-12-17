# Original CI audit evidence · 2026-12-17

This dated packet and the audit reports are frozen at the initial commit linked from [#169](https://github.com/suraj-singh12/sentri-face-edge/issues/169). Start at the [baseline and route map](../../../docs/ci-efficiency/BASELINE.md), [findings register](../../../docs/ci-efficiency/findings.json) and [methodology](../../../docs/ci-efficiency/EVIDENCE.md).

| File | Meaning |
| --- | --- |
| [window.json](window.json), [runs.csv](runs.csv) | Source GitHub Actions UTC cohort, workflow identity, source SHA, timestamps, outcome and attempts. Ref names are reduced to the named integration/release refs or a topic/evidence family. |
| [jobs.csv](jobs.csv), [steps.csv](steps.csv) | Assigned flag, job/step timestamps and outcomes, job labels reduced to OS and shell steps reduced to named phases. |
| [artifacts.csv](artifacts.csv) | Targeted artifact sizes and retention dates, with names reduced to broad categories. Artifacts and logs themselves remain with their original custodian. |
| [summary.json](summary.json), [representative.csv](representative.csv) | Platform/job/workflow/step aggregates, simulated compute pricing and sample timings. Representative attempt elapsed uses creation through last assigned job for attempt one and first through last assigned job for later attempts. |
| [accepted-changes.csv](accepted-changes.csv) | Attribution by same source branch and PR open-to-merge interval, exact final source SHA, landed GitHub push target/SHA and known source/landed trees. Run IDs are disjoint across rows. Published pilot tracked separately. |
| [test-inventory.csv](test-inventory.csv), [packaging-replay.csv](packaging-replay.csv) | Static pinned source test/group inventory and frozen planner replay. Test definitions are syntactic counts and include disabled or parametrized cases. GitHub execution has actual event verification beyond the isolated policy replay. |
| [targeted-observations.csv](targeted-observations.csv), [rules-observation.json](rules-observation.json) | Targeted historical job-log observations, effective policy snapshot and access limits. |
| [capacity.json](capacity.json), [capacity.py](capacity.py) | Assumption-based 30-day native and optional M3 sensitivity. |
| [SHA256SUMS](SHA256SUMS) | Digest of original records, code and metrics as they appeared in the initial commit. |

## Method

Paginated `GET /repos/suraj-singh12/sentri-face-edge/actions/runs` by `created` date, filtered exactly by UTC run-created time, then queried `GET /actions/runs/{id}/jobs?per_page=100` for attempt-one runs and `GET /actions/runs/{id}/attempts/{attempt}/jobs?per_page=100` for every attempt on retried runs. All 609 visible distinct runs were represented. Deduplicated job IDs to avoid counting a reused attempt job twice. Treated assigned jobs with terminal timestamps through the cutoff as timed. Excluded never-assigned/skipped and invalid timestamps, and censored unfinished or late attempts. Some short jobs have zero recorded seconds. Actual billing, job provision timing and manual approvals are independently metered. Ran targeted GitHub connector job log reads and selected artifact-metadata queries without downloading archived application bytes or bulk logs. Used the GitHub REST closed PR listing by updated date, exact `head.sha`, ref, merge time and `merge_commit_sha` for the attribution.

P95 is nearest-rank, for groups of 20 or more observations. It measures the historical distribution including cancellations unless explicitly restricted. Different historical job implementations can share a name, so use case-level results for rollout claims. Failure/outcome/attempt splits overlap and remain independent. Rounded private compute assumes standard hosted platform charges and snapshot durations. Artifact metadata covers selected surviving API objects, with exact #150 byte identity inherited from the published reference. Data collection did not access private installer payloads, billing accounts or secrets.

## Reproduce offline

From this directory at the original commit, run `sha256sum -c SHA256SUMS`. Run `python3 measure.py > /tmp/sentriface-ci-summary.json`. Its top-level groups match `summary.json` after removing the detailed `per_run` field. Run `python3 capacity.py` to reproduce `capacity.json`. Run `python3 classify.py /path/to/source-git inventory` and `python3 classify.py /path/to/source-git replay` using a source checkout containing the commits listed in [packaging-replay.csv](packaging-replay.csv). Fetch those immutable refs explicitly if the clone lacks old candidate objects. Source checkout and dependencies are unnecessary for the metrics and capacity recalculations. All tools use the Python standard library and Git only. For additional source corroboration use the exact job IDs in the packet via the GitHub workflow job endpoint or browser run permalink.

File integrity refers to the original pinned audit snapshot. Use that commit or a Git archive to verify the original bytes after living docs move forward.
