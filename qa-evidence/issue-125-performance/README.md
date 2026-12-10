# SentriFace Edge performance audit

Issue #125 D3/D4, linked to #6. Hosted Linux source development with SQLCipher, schema v38 and headless Chromium. Measured product commit `cc29518a2e09038d454a91af8946266ee944e98c`, tree `66b8973959ad471a7aa47c2cb68ba7c1085c05b0`. The live M8 branch and PR #120 head pointed to the same commit when verified. The preloaded checkout was older, so the audit fetched the immutable commit into a separate checkout. [#125](https://github.com/suraj-singh12/sentri-face-edge/issues/125) · [#6](https://github.com/suraj-singh12/sentri-face-edge/issues/6) · [PR #120](https://github.com/suraj-singh12/sentri-face-edge/pull/120)

The full People collection was the dominant generic read on this workload. Its API median rose from 268 ms at 40 records to 1,636 ms at 250, 6,721 ms at 1,000 and 17,503 ms at 2,500. The sidebar count stayed near 8 ms, and the first Events page rose from 10 to 19 ms between 80 and 2,000 Events. The ranked proposal starts with the People collection's per-record reads then addresses the Events dependency and the Review Skip transition. [Findings](findings.md) · [Latency matrix](matrix.md)

## Evidence

The independent recheck used the same immutable candidate after the live M8 head advanced. It includes a separate People and Events scaling run, paired SQL tracing, a matched three-reader comparison with and without a managed backup, and additional draft and shell samples. [Independent recheck](recheck/README.md)

| Artifact | Contents |
| --- | --- |
| [Findings and ranked proposals](findings.md) | Attribution, confidence, verification criteria, limitations and the proposed backlog |
| [Latency matrix](matrix.md) and [statistics CSV](latency.csv) | Warm API ladder, individual archive durations, browser and startup comparisons, dispersion and response bytes |
| [Operation and route coverage](coverage.csv) | 92 M8 groups, 6 audit-specific groups, method-specific dispatch inventory, implementation and evidence references |
| [Environment](environment.json) and [fixture counts](fixtures.json) | Product and asset hashes, runtime versions, schema, encryption, counts and bytes |
| [Raw samples](raw/) and [failure ledger](failures.json) | Per-trial results, excluded warm-ups, planned refusal paths and unexpected results. Trace rows include normalized SQL and affected spans |
| [Resource counters](resources.csv), [syscall summary](io-syscalls.json) and [preset limits](limits.md) | Process CPU, RSS and IO counters, workload caps and stopping conditions |
| [Audit runner](audit.py), [additional phases](extra.py), [profiling](profiling.py) | Deterministic fixture shape, isolated loopback runs, browser probes and intrusive attribution |

The ledger has 146 route entries, including dispatch fallbacks, and 98 operator entries. The original raw evidence contains 3,588 rows, including warm-ups, fixture snapshots, trace output and pilot failures. The ledger also uses separately identified recheck samples. A measured route may have exercised a refusal only.

## Product map

| Operator action | React/controller → route → storage or service → usable result |
| --- | --- |
| Open and sign in | Auth gate → `/api/auth/status` and `/api/auth/login` → AuthService, Argon2 verification, encrypted audit/session authorization → authenticated navigation |
| People, Find and Events | `useAppData`, People/Events controllers and Find palette → `/api/persons`, `/api/find`, `/api/encounters` → SQLiteIdentityStore and API payloads → cards, bounded Find results or a cursor page |
| Review metadata and Skip | QueueView and `useQueueController` → `/api/queue-encounter-event` or `/api/queue-skip`, followed by group and Encounter reads → staged review and grouping state → visible next face or restored review pane |
| Backups and restore | Settings and `useAppData` → `/api/backups` management and encrypted transfer routes → BackupService, authenticated manifest/media, staged validation, safety backup and engine reload → management receipt and library refresh |
| Safety Copy | Settings or admission → recovery destinations/configure/code → RecoveryService, custody, retention and independent recovery proof → code response, then background proof readiness |
| Integrity and support | Settings → `/api/integrity/check` or `/api/support-package` → P11 checker or bounded diagnostic collectors → findings or usable ZIP |
| World and Person Graph | World/Profile controllers → graph routes → GraphReadService and underlying authoritative records → read projections. This audit inventories the actions and leaves their identity and relationship workloads outside the timing scope. |

Backend domain services own authority. Recognition proposes decisions. Explicit finalization commits accepted decisions, evidence and the journal together. Profile and World relationships are projections of evidence. Backup retention protects independently proven copies, and the retention ceiling is soft. [Architecture](../../docs/ARCHITECTURE_STATE.md) · [Domain model](../../docs/DOMAIN_MODEL.md) · [Features by tab](../../docs/FEATURES_BY_TAB.md) · [Follow-up ledger](../../FOLLOWUP-EXECUTION-STATE.md)

## Reproduce

Use Python 3.12 on a Linux development host, the pinned production assets tracked by Git, and an installed Chromium binary. The runner uses the repository's test keyring. SQLCipher, authentication, role checks and the application socket guard execute normally. Set `AUDIT_CHROMIUM` to the Chromium binary if required. The audit uses disposable directories and loopback ports selected by the OS. Run the phases sequentially and keep sustained competing work off the measurement host. Use a fresh output directory for every reproduction.

Check out `docs/issue-125-performance` in a disposable clone. From its root, install the published dependency ranges or use the versions in the environment manifest.

```sh
python -m venv /tmp/sf125-venv
/tmp/sf125-venv/bin/pip install -r requirements-runtime.txt pytest playwright matplotlib
audit=qa-evidence/issue-125-performance
scratch=$(mktemp -d /tmp/sf125-scratch.XXXXXX)
results=$(mktemp -d /tmp/sf125-results.XXXXXX)
export OPENBLAS_NUM_THREADS=1
for phase in smoke api browser startup breadth variants profile safety workflow skip-ui; do
  timeout 1150s /tmp/sf125-venv/bin/python "$audit/audit.py" "$phase" \
    --scratch "$scratch" --out "$results" || break
done
/tmp/sf125-venv/bin/python "$audit/coverage.py" "$results" "$results/coverage.csv" --additional-raw "$audit/recheck/raw"
/tmp/sf125-venv/bin/python "$audit/summarize.py" "$results" "$results/summary"
```

The optional Linux syscall probe traces only disposable audit processes. The summary retains file basenames, call counts and byte counts. Keep the host-specific syscall stream local.

```sh
strace -f -qq -s 0 -yy -e trace=openat,unlink,pwrite64 -o "$results/io-local.strace" \
  /tmp/sf125-venv/bin/python "$audit/audit.py" io --scratch "$scratch" --out "$results"
/tmp/sf125-venv/bin/python "$audit/summarize_syscalls.py" "$results/io-local.strace" "$results/io-syscalls.json"
```

The seed uses the normalized-row approach from the historical P10 fixture with current schema checks and journal transitions intact. Rows use opaque IDs. Each synthetic Event has one participant and no relationship edge. Pixel data comes from seed 125038 and represents random color tiles. The protected-media comparison registers those files through the supported retained-session seam and finalizes one-participant Events. Draft Skip uses persisted staged metadata and empty candidate stubs. It never invokes detector, embedder, vector similarity or regrouping work. The archive and diagnostic paths use the actual application implementation and default limits. Historical P10 and B2 numbers do not enter the current latency matrix. [Historical P10 method](../../docs/p10/P10_WORLD_PERFORMANCE.md) · [B2 harness](../../scripts/b2_diagnostics_measure.py)

Warm API requests use a running server with a fresh HTTP connection per trial and the normal opens of encrypted SQLite connections. A warm-up does not force SQLite or OS cache residency. Fresh-process startup measures child spawn to loopback listening, index response and visible auth form on separate Linux development processes. The OS disk cache was left under normal host control. Browser navigation starts in a new 1,440 × 1,000 headless context for each trial. Trusted browser input-to-frame durations use a visible DOM condition observed on an animation frame. This is a paint proxy. CDP script, layout, style and total task time are overlapping diagnostic metrics. Keep them separate. Backend elapsed and thread CPU use monotonic clocks on the request thread. Wall-clock timestamps identify the run only.

Main API trials use the production handlers and no server instrumentation. A separate paired comparison installs request-local Python wrappers, SQLCipher tracing, SQL cursor timing and connection/lock spans. Raw spans overlap. Database lock-entry time includes Python lock bookkeeping and is an estimate of the application lock wait. It does not measure SQLite internal busy-handler waits. JSON encoding excludes payload preparation and some UTF-8 conversion. Diagnostic collector workers and browser child resources are outside the request-thread counters. The existing metrics collector helped identify service labels and lacks cross-request attribution for this audit.

The initial smoke fixture had missing synthetic journal status transitions and the draft update omitted the session/revision fields. Both corrections are in the runner. Initial smoke failures are retained. The first browser pass used the heading to distinguish consecutive faces. A separate picture can repeat the heading, so those early Skip timeouts were collector failures and the rerun observes the selected photo/face control. The focused Skip run observes the text of its own notification. The earlier generic toast selector could see a pre-existing message and its feedback values are excluded from the latency summary. The first Safety Copy probe waited for the ready flag before acknowledging the recovery code. Its timeout is retained. The corrected probe observes finished proof and then checks readiness after acknowledgment. The first draft-plan probe used a valid subset and misclassified it as an invalid input. The corrected probe uses an empty group list. The first API pass also exercised the one-sign-in policy unexpectedly when switching to a Viewer. The follow-up breadth run explicitly chooses the required password and reauthenticates the Administrator before role-dependent and concurrency trials. Inspect `run`, `phase`, `ok` and expected HTTP status before aggregating.

## Qualification boundary

Observed latency applies to the local loopback architecture on the recorded Cloud Linux VM, with synthetic records and the development runtime. Native Windows installation, native macOS, real removable-drive custody and OS policy, production key vault and licensing, production model management, biometric recognition and identity matching, and person-tracking/relationship inference require separate qualification. No installer, release workflow, product code, schema, query, security behavior, diagnostic budget or frozen UI design changed.
