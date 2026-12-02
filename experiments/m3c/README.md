# M3C experiment · resume an unfinished Check a Photo review

The storage transfer is feasible on schema v37. The unchanged Review Photos controller and Check a Photo mutation routes do not yet provide a safe production handoff. The experiment is entirely under this directory and has no application entry point.

## Ownership and transaction

The experiment starts with the existing M3 review ID, one registered photograph, completed Event details, final accepted or excluded decisions and at least one explicitly skipped face. A single immediate transaction checks the M3 revision, creates a deterministic queue session, links the same photographed media, and assigns that session to the original review. The session's cleanup root is private to the session. It never owns the shared upload directory. An existing transfer returns its original session ID even if the review subsequently completed or was cancelled.

The original pending additions retain vectors, boxes, crops, saved proposals, recognition classification, quality reports and timestamps. The original review faces retain identity keys, notes, mention IDs and quality choices. The small resume adapter lists the original pending addition for each unresolved face. The Review Photos read already presents a transferred SKIP as unresolved. Reviewing a face again uses the same face ID. Relationship candidates, Include/Exclude decisions, finalization, graph writes and journal replay use the M3 services.

Cancellation schedules individual media and crop paths with the production cleanup journal before dropping staging through the existing session deletion authority. The normal cleanup service then checks references. Other drafts and finalized Events can continue to own those files.

## Reproduce

From this branch's root, activate the normal backend environment and run:

```sh
PYTHONPATH=src python -m pytest -q experiments/m3c
```

Five cases passed locally with synthetic recognition inputs and real SQLite transactions.

| Executable case | Observed result |
| --- | --- |
| Restart, resume and replay | The complete pending records and original Check review objects matched across restart. The queue listed one existing review. The adapter returned the unresolved face with its original candidate and vector. No detection, embedding or search was needed. The original notes, mention IDs, Event metadata and two poor-quality choices survived. Finalizing through the existing Event service twice yielded the same result, two People including the pre-existing Person, one Event, two recognition details, one saved Sighting Note, one co-observation and valid occurrence-media provenance. |
| Process interruption and SQL rejection | Killing a child process after all transfer writes and immediately before commit left zero sessions and four original pending rows. An aborting SQLite trigger on the ownership update rolled back the earlier inserts. A subsequent transfer succeeded. |
| Cancellation with exclusive files | Cancellation released all four pending rows and removed now-unreferenced source media and crops. Replaying transfer returned the closed session without reopening it. |
| Cancellation with shared files | A second pending addition referring to the same photograph and first crop retained both. Other unreferenced crops were removed. |
| Roles and stock queue behavior | The adapter used the application's add capability and rejected signed-out, Viewer, Technician, disabled and password-change-required callers. Custodian, Operator and Administrator exercised the allowed path. The stock group list and badge had no rows for these pending additions. The stock Check cancellation route's underlying service still accepted the old review ID after transfer. |

## Production decision

Keep Finish later out of the application pending explicit integration approval. The smallest viable follow-up uses the same review and staging ownership demonstrated here, with these additional changes:

1. Add a projection for pending additions to queue group reads, intentional deferral and resume, candidate inspection, and the aggregate count. The stock grouping path expects INIT_FACE rows, uses global initialization-face IDs, and may recalculate proposals on read. Check face IDs such as face-1 are scoped to the review. Map via the original review and pending UUID, keep the saved proposals and revalidate Person eligibility when the operator acts.
2. Every Check-specific mutation and cancellation needs an expected owner checked inside its write transaction. A stale Check tab can currently cancel a queue-owned review. Refresh or invalidate the old Check state on transfer and reload. The experiment explicitly proves this gap against the stock service.
3. Bind any future HTTP entry point to the existing authenticated add and licensing gates, single-window controls and audit actor. The fixture supplies a principal and tests the role decision in process. Authenticated HTTP integration remains outstanding. Save or explicitly select a queue quality filter for subsequent browsing. The original filter is absent from the stored Check review. The experiment's queue session uses the default filter while the adapter reads the original scored candidates and individual quality choices directly.
4. Use the same reference-aware cleanup journal for normal completion as for cancellation to reclaim excluded crops. Test backup/restore path rebinding, actual managed encrypted media, concurrent clients and the installed application before integration. The experiment covers a process crash with synthetic files and a restarted SQLite-backed engine. It does not establish installed-app, model-accuracy or portable-restore acceptance.

The alternative of converting every pending addition to an initialization face requires a stable ID mapping, and the initialization table lacks the saved proposal payload. Retaining both staging representations would introduce two cleanup owners. A separate rescan would lose the frozen recognition result.
