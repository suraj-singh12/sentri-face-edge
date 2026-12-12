# D3–D4 performance and scalability qualification

## Owner decision

Prioritize the complete People read and the World return-focus handoff. Authorize a separate measurement-backed proposal for Review session listing and Person detail if the primary work leaves their larger-library delays materially unchanged. Keep #127 open for review.

The product baseline is commit `82a044b1484bfdbde4b663ccf30fe83f218ba3e7`, tree `b256684d9111113cd2f847e29c67ab3117d877f0` on `v2-hardening-followups`. The benchmark used the tracked frontend assets in a clean detached worktree. Read-only local measurement began after checking the merged tree while the independent Windows package job was still running. The historical comparison with #125 and #128 uses the fixture structure and query counts. Timing comparisons below are within this campaign. [#127](https://github.com/suraj-singh12/sentri-face-edge/issues/127) · [#125 audit](https://github.com/suraj-singh12/sentri-face-edge/blob/8f3e97bf46df5a7d728a1c6af0e2faf6da750875/qa-evidence/issue-125-performance/README.md) · [#128 reconciliation](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/qa-evidence/issue-127-performance/reconciliation/README.md)

## Workloads and environment

Debian 13 Cloud Linux, AMD EPYC 7763, five visible CPUs with a four-CPU cgroup quota, 16 GiB memory cap, overlay storage, Python 3.12.14, headless Chromium 156, SQLCipher 4.12.0 community. The test uses the development entitlement boundary, real local authorization, an in-memory test keyring and disposable encrypted databases. It uses generated color tiles and opaque fixture-only portrait values. The model and biometric inference paths were outside the measurement.

The ladder varies People, Events, journal history, staged review depth and protected media together. It includes ordinary active records plus archived and deleted records. Most Events are single-participant and a small subset supports World visualization. A separate denser World point qualifies a different graph shape. Fixture seed is 125038. Identity names and pixel values are synthetic. Prepared bytes include the database and media. Sample counts below exclude warm-ups and collector-pilot failures. See [reproduction](REPRODUCE.md), [raw rows](raw/), [fixtures](fixtures.csv) and [phase ledger](phase-exits.csv).

| People | Active | Archived | Deleted | Events | Live portraits | Event media | Draft faces | Projected graph edges | Prepared MiB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 250 | 235 | 5 | 10 | 511 | 25 | 5 | 4 | 3 | 5.1 |
| 1000 | 940 | 20 | 40 | 2044 | 100 | 20 | 16 | 12 | 18.6 |
| 5000 | 4700 | 100 | 200 | 10124 | 500 | 100 | 48 | 12 | 90.0 |
| 10000 | 9400 | 200 | 400 | 20224 | 1000 | 200 | 48 | 12 | 178.9 |

## API and usable-screen timings

Milliseconds are shown as p50 / p95 when there are at least 20 successful samples, otherwise p50, followed by the sample count in parentheses. Maximums, failed trials, payload bytes and all samples are in [latency.csv](latency.csv) and [raw data](raw/). A timeout is a censored observation. Upper-volume runs do not establish the maximum supported library size.

| API | 250 | 1,000 | 5,000 | 10,000 |
| --- | --- | --- | --- | --- |
| Full People collection | 2,285.6 (9) | 15,317.4 (5) | Timed out at 60,000 ms (1) | Timed out at 60,000 ms (1) |
| People count | 8.1 / 9.8 (21) | 9.5 / 13.5 (21) | 17.2 (9) | 30.5 (9) |
| Person detail | 192.9 / 220.7 (21) | 535.0 / 641.0 (21) | 2,517.2 (9) | 4,509.0 (9) |
| Events first page | 17.8 / 22.6 (21) | 28.8 / 39.1 (21) | 79.7 (9) | 138.5 (9) |
| Events filter | 17.4 / 32.4 (21) | 37.5 / 47.6 (21) | 104.0 (9) | 183.3 (9) |
| Event detail | 11.3 / 14.4 (21) | 12.1 / 15.1 (21) | 18.6 (9) | 26.6 (9) |
| Global Find | 11.9 / 13.9 (21) | 24.3 / 47.3 (21) | 93.5 (9) | 151.9 (9) |
| World Explore | 16.6 / 32.4 (21) | 36.6 / 53.8 (21) | 170.7 (9) | 259.3 (9) |
| World Connections | 21.9 / 29.7 (21) | 45.1 / 59.4 (21) | 172.7 (9) | 266.2 (9) |
| Review sessions | 42.0 / 97.5 (21) | 80.0 / 90.5 (21) | 1,014.7 (9) | 2,930.2 (9) |
| Review queue | 10.9 / 14.1 (21) | 22.2 / 25.3 (21) | 228.3 (9) | 514.9 (9) |

| Visible browser result | 250 | 1,000 | 5,000 | 10,000 |
| --- | --- | --- | --- | --- |
| Cold People cards | 2,430.6 (5) | 14,970.0 (4) | Timed out at 35,000 ms (1) | Timed out at 35,000 ms (1) |
| People filter after load | 52.3 (5) | 63.6 (4) | — | — |
| Opened Person profile | 293.8 (5) | 823.5 (4) | — | — |
| First usable Events row | 151.2 (5) | 144.4 (3) | 402.3 (1) | 907.6 (1) |
| Filtered Events row | 75.6 (5) | 76.0 (3) | 309.0 (1) | 841.0 (1) |
| Opened Event detail | 62.9 (5) | 67.3 (3) | 182.1 (1) | 496.2 (1) |
| Find search result | 222.6 (5) | 243.9 (3) | 331.2 (1) | 563.4 (1) |
| World Explore edge | 128.4 (5) | 264.5 (3) | 325.0 (1) | 906.0 (1) |
| World Connections row | 261.8 (5) | 312.6 (3) | 460.1 (1) | 891.3 (1) |
| World zoom applied | 64.2 (5) | 55.9 (3) | 64.8 (1) | 136.6 (1) |
| Review library row | 257.0 (5) | 377.5 (3) | 1,443.6 (1) | 5,028.1 (1) |

![Scale curves with timeouts annotated](scaling.png)

Cold People trials verify that the full request starts on opening People. The separate warm navigation trials begin after other views may have loaded the collection. Browser values use actual visible content and animation-frame sampling, with auth shell timing kept separate. Headless frame visibility is a display proxy. Part of the UI-to-API gap is expected, including Find's 180 ms debounce. At the high volumes, breadth measurements can include application-realistic background People enrichment. The separate direct API trials time one endpoint at a time. [Find controller](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/frontend/src/components/FindPalette.jsx#L42-L55) · [Events and People loading](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/frontend/src/hooks/useAppData.js#L135-L160)

In separate cold Events trials, the named Participant picker waited for the complete People request. Each trial saw an initially disabled picker while the first Event row became visible.

| People | First Event row in ms | Participant picker enabled in ms |
| --- | --- | --- |
| 250 | 124.3 (3, max 199.6) | 2,703.2 (3, max 2,755.2) |
| 1000 | 144.8 (3, max 147.7) | 14,910.9 (3, max 15,385.3) |

## Startup, storage and interaction controls

- Fresh process to usable auth form, new authority 1,350.5 (3, max 1,356.1) ms.
- Fresh process to usable auth form, existing mixed 1,000-People authority 1,342.1 (3, max 1,560.8) ms.
- Post-start sign-in to a usable control on the default view 290.6 (3, max 344.6) ms.
- Review draft resume measured 318.1 (4, max 518.0) ms at 250, 3,869.3 (1, max 3,869.3) ms at 5,000 and 9,074.1 (1, max 9,074.1) ms at 10,000.
- Settings backup button to a new visible backup entry 843.5 (2, max 858.6) ms. Archive verification and migration timings below run in the server or store, outside UI.


| Operation in ms | 250 People | 1,000 People | 5,000 People |
| --- | --- | --- | --- |
| Create backup | 451.7 (2) | 1,649.1 (1) | 6,858.1 (1) |
| Verify backup | 75.8 (2) | 224.1 (1) | 1,273.8 (1) |
| Restore with safety copy | 758.7 (2) | 2,252.2 (1) | — |
| Reconstructed v37→v38 SQLCipher migration | 366.3 (2) | 1,035.6 (1) | — |
| P11 after restore | 35.7 (2) | 113.7 (1) | — |

The migration fixture was made from a verified synthetic snapshot with the v38 allocation table removed and the version set to 37. Normal initialization created and verified its pre-migration checkpoint. The probe checked schema 38 and unchanged Person, Event and evidence counts. Lower-scale restores committed with complete media and independently ran P11 afterward. At 5,000 People, storage qualification includes creation and verification. The largest fixture was kept to mixed-media reads and browser navigation.

Managed storage includes the live library, retained backup sets and restore media. The increase below comes from exercising those operations. The read-only session later in this report repeated navigation without managed storage growth.

| People | Before archive probes in MiB | After archive probes in MiB |
| --- | --- | --- |
| 250 | 5.1 | 33.6 |
| 1000 | 18.6 | 71.9 |

- Rapid Event search, newest response wins 125.5 (5, max 139.0) ms.
- Find close while a search was held 340.5 (5, max 360.3) ms.

- Cancel staged review 21.1 (7, max 29.4) ms.
- Discard one of four groups 51.6 (7, max 68.5) ms.

All five deliberately late Event failures left the newer results visible. All five Find closes aborted the held browser request, then Find reopened successfully. Cancellation of an already-admitted full People read at the server remains unqualified. The 5,000-record pilot's post-timeout scratch-cleanup race is recorded separately from its timed samples.

## Full People collection bottleneck

| Live sources, fixed 250 People / 500 Events | HTTP median ms (n, max) | SQLCipher opens | Traced SQL statements |
| --- | --- | --- | --- |
| 0 | 26.3 (5, max 32.2) | 5 | 29 |
| 1 | 2,093.5 (3, max 2,135.2) | 754 | 6,030 |
| 5 | 2,040.2 (3, max 2,246.6) | 754 | 8,054 |
| 25 | 2,230.3 (5, max 2,234.1) | 754 | 18,174 |

The first live source disables the library-wide no-portrait proof for ordinary active summaries. Each Person then reaches the embedding lookup, which resolves canonical identity, opens a Person lookup and opens a separate embedding read. The embedding read enumerates live rows and derives library-wide source authority before selecting the requested owner's rows. The one- and 25-source controls open the same 754 connections. Moving from one to 25 live sources adds 12,144 statements, or 506 per added source on this fixed-250 fixture. In the 25-source traces, per-Person embedding work accounts for about 2.55 s inclusive, SQL execution about 2.05 s inclusive, and JSON encoding roughly 2 ms. The spans overlap. The earlier #128 sample took 3,215 ms and had the same 754 opens and 18,174 statements as this 25-source control. The repeated counts establish the mechanism across the two campaigns. [People payload](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/src/sentriface/api_payloads.py#L211-L227) · [Engine lookup](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/src/sentriface/engine.py#L493-L509) · [Storage lookup](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/src/sentriface/storage/sqlite_store.py#L828-L888) · [Source authority](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/src/sentriface/storage/sqlite_helpers.py#L372-L413)

| People | Samples | Process CPU ms | Logical read MiB | Kernel read MiB | Kernel write MiB | Traced opens | Traced SQL |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 250 | 9 | 2,282.0 | 158.5 | 0.0 | 23.6 | 754 | 18,161 |
| 1000 | 5 | 15,337.4 | 1,554.6 | 0.0 | 93.9 | 3,004 | 222,566 |
| 5000 | 1 | 60,015.0 | 8,346.1 | 0.0 | 122.0 | — | — |
| 10000 | 1 | 60,028.1 | 9,911.9 | 0.0 | 54.7 | — | — |

The largest rows cover the timed-out intervals, not a completed full read. Logical reads include kernel-cached file reads. Linux process accounting includes the serving Python process and lightweight client harness. The counters do not establish physical disk throughput or prove which individual writes came from WAL activity. Existing SQLite durability settings stayed active. The trace count includes setup statements.

The selected 1,000-People profile repeatedly evaluates effective and corrected Event participants while assembling Person sightings and encounter media. The profiling counters sum overlapping calls and can exceed the request wall time. This identifies a place to isolate per-request work before choosing a correction. [Profile and query plan](raw/diagnose.jsonl) · [Sightings queries](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/src/sentriface/storage/sqlite_helpers.py#L2236-L2308) · [Encounter media](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/src/sentriface/storage/sqlite_store.py#L4420-L4450)

Review photos has a separate scaling cost. Session listing reads every included session's media. The media reader issues a finalized-Event lookup and a face-count query per media entry. Here the retained Event-media session grows from five to 200 photos and Review listing rises from 42 ms to 2.93 s median. Other volumes change together, so this comparison does not apportion every millisecond to that loop. [Review session route](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/src/sentriface/api_server.py#L1687-L1713) · [Media lookups](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/src/sentriface/storage/sqlite_store.py#L8084-L8112)

## World focus diagnosis

| Exact Open Event focus after return | 1,440 px | 620 px | 390 px |
| --- | --- | --- | --- |
| natural | 8/8 | 8/8 | 8/8 |
| changed-revision | 0/1 | 0/1 | 0/1 |
| held-detail-no-input | 5/5 | 5/5 | 5/5 |
| focus-moved-during-detail | 0/5 | 0/5 | 0/5 |

Two reproducible conditions explain focus loss on this baseline. With the Event detail response held, keyboard focus can move while the source control is still on screen. The shell first awaits the detail response and then captures `document.activeElement`. The returned proof is correct, but the saved origin can be another control. The held-response control without input separates response latency from moving focus. In the matched hold, all 15 trials without input restored exact focus. All 15 with a Tab during the hold returned focus elsewhere. With a changed graph revision, the verified reopen replaces the source DOM node. The shell's saved element is disconnected and it focuses the proof container even when an equivalent new Open Event control is present. That is a safe focus fallback for a removed target. It also explains why exact focus is lost on a reopened equivalent target. Natural returns in this campaign do not identify the original intermittent #128 trial's unique trigger. [Event handoff](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/frontend/src/SentriFaceApp.jsx#L243-L251) · [Origin capture and restoration](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/frontend/src/SentriFaceApp.jsx#L112-L160) · [Revision check](https://github.com/suraj-singh12/sentri-face-edge/blob/82a044b1484bfdbde4b663ccf30fe83f218ba3e7/frontend/src/hooks/useWorldController.js#L345-L372)

The denser 1,000-People World fixture had 424 evidence rows and 212 persisted edges. The selected canvas displayed 11 edges in each of 3 measured opens. Explore API was 49.4 (11, max 86.4) ms and the visible Explore edge appeared in 147.2 (3, max 156.5) ms. The result characterizes this bounded view of the denser graph. [Raw data](raw/dense-world.jsonl)

## Concurrency and session stability

| Block | Arm | Read successes | First wave median ms | First wave max ms | All-read median ms | Backup ms |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | idle | 6 | 7,995.7 | 8,022.0 | 7,770.0 | — |
| 1 | loaded | 6 | 8,662.5 | 8,702.9 | 8,991.0 | 449.7 |
| 2 | idle | 6 | 7,767.0 | 7,781.7 | 7,695.5 | — |
| 2 | loaded | 6 | 5,279.3 | 13,703.6 | 6,817.2 | 5,765.7 |

The matched arms alternate order. Three readers each issue two full collection requests. In the loaded arm one managed backup starts on their barrier. A small number of shared-scheduler trials does not separate lock wait from I/O and CPU scheduling. No backup gate or lock-order change is justified by these trials alone.

The repeated-navigation session ran 370 s with 144 visible-action samples and 0 failures. App RSS was 84,612 → 84,616 KiB, with a 84,660 KiB peak. Browser-process summed RSS was 835.2 → 827.5 MiB after idle, and 736.2 MiB after explicit end-of-run Chromium garbage collection. That browser sum can count shared pages more than once. JS heap used was 50.4 → 26.9 → 17.1 MiB at the same checkpoints. DOM nodes went from 3198 to 2498 by the last checkpoint. Managed data stayed at 5,379,374 bytes. Multi-hour retention remains unqualified.

## Practical range and corrective acceptance

One full collection read at 250 People with live portraits consumed about 2.3 seconds of CPU on this host. At 1,000, cards appeared around 15 seconds into a cold visit. The first visible feedback arrived at roughly 75 ms. At 5,000 and 10,000 the full collection exceeded the API and browser budgets. The 10,000-People workload still served ordinary Events and Find API reads with medians under 200 ms, while People, Person details and Review limited whole-product use. These are workflow-specific operating observations for the tested library, media and cache shape.

| Order | Minimal proposed correction | Acceptance on the same fixture ladder |
| --- | --- | --- |
| 1 | Reuse the existing display-source computation within a single consistent People read and batch representative presentation metadata. Preserve complete counts, ordering and payload, active/history/source rules and access controls. | Prove equivalent payload and authenticated media access for empty, mixed, proof-only, conflicting, merged, archived and deleted fixtures. Require traces to eliminate per-Person library-wide derivation and report connection and SQL counts. Proposed targets are ≤500 ms p95 at 250 and ≤1.2 s p95 at 1,000 for the API, and ≤750 ms / ≤1.5 s p95 for first usable People cards. Collect at least 20 valid samples per tier once smoke supports it. Assess 5,000 and 10,000 against a documented response budget before claiming support. |
| 2 | Capture the triggering semantic focus target at handoff. Reuse the existing revision checks, then return to that valid control or its matching replacement. Retain the existing safe fallback if the target no longer exists. | Zero wrong targets across 50 trials per relevant condition and viewport, including unchanged, held-with-input and changed-revision. Exact target for retained/reopened valid actions, documented fallback for absent actions. Measure proof-ready-to-focused p95 within 150 ms. |
| 3 | Profile Person-detail authority reads and batch Review's existing per-media metadata assembly if narrower traces confirm the benefit. Preserve finalized Event selection, media source bindings and review state. | At 5,000, propose p95 below 750 ms for Person detail and 500 ms for Review sessions after a focused design review. Keep Event and Find response tails, stale-response behavior, mutation/reload validity, backup proof, lock ordering, session authorization and all D1–D2 recovery cases intact. |

Verify the chosen correction in a native Windows installed build with the same synthetic sizes and pinned assets. Measure warm and fresh-process times, mixed-media and concurrent backup reads, sustained RSS/heap across a longer session, and keyboard return focus at desktop and narrow widths. Recovery qualification on #5 includes the earlier-release upgrade and interruption scenarios. Native installed performance, sudden-power-loss behavior and biometric functionality remain outside this measurement. The production source stayed unchanged.

All seven post-merge CI jobs passed on the pinned baseline, including Windows packaging. #131 closed after the final acceptance record, which preserves Option A custody for historical plaintext archives. #127 remains open for the decisions above. [CI](https://github.com/suraj-singh12/sentri-face-edge/actions/runs/48922175426) · [Job receipt](post-merge-ci.json) · [#131 acceptance](https://github.com/suraj-singh12/sentri-face-edge/issues/131#issuecomment-7643616677) · [#5](https://github.com/suraj-singh12/sentri-face-edge/issues/5)
