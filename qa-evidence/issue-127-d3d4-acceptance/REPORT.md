# D3–D4 corrective qualification

Issue #127 remains open for independent acceptance. The measured commit is `841e6a76e9f35c69849379e29f0d3ab992f79a4a` with tree `b7ccb052f939159cc92f05ca52f6554c038d256f`. The comparison baseline is `82a044b1484bfdbde4b663ccf30fe83f218ba3e7` with tree `b256684d9111113cd2f847e29c67ab3117d877f0`. The original matched API, payload, archive and Review breadth measurements used revision `76e5834b1c06c019f5f3c6fd00a459151344949d`, tree `a8d3c6b9c7923949c8a7dddb450a58db23b98381`. The subsequent compact focus correction changes frontend source, compiled assets and its browser regressions. The Python backend is byte-identical between the two measured revisions. The final revision repeats the People UI ladder, Participant picker, continued Review, concurrent backup, stale-request and sustained-session workloads, plus the complete World focus matrix. The PR evidence commit adds the published result files after measurement. Its product source and tracked frontend assets have the same tree contents as the measured revision.

[Baseline report and frozen measurements](../issue-127-d3d4-qualification/REPORT.md) · [Reproduction](REPRODUCE.md) · [Raw samples](raw/) · [Machine-readable summary](summary.json)

The matched workload uses the original deterministic fixture generator, about two Events per Person, ten percent live portrait sources, protected Event media and active, archived and deleted records. The environment was Cloud Linux on AMD EPYC 7763 with a four-CPU quota, 16 GiB memory cap and overlay storage. The application used the built frontend, normal local authorization, SQLCipher, generated tiles and disposable data. The OS cache was left under normal control. UI tests provisioned fresh browser contexts for cold People visits. Native installed Windows mixed-library measurements remain pending.

Latency is in milliseconds. Each entry gives the median, then p95 for samples of at least 20, followed by sample count and maximum. Timeout rows retain their right-censoring. The small historical timing samples are reused for comparison and retain their original counts. Fresh baseline payload anchors were also collected.

## People and Events Participant picker

| People | API baseline | API candidate | Usable cards baseline | Usable cards candidate |
| --- | --- | --- | --- | --- |
| 250 | 2,285.6 (n=9, max 2,451.6) | 31.6 / 46.2 (n=21, max 55.6) | 2,430.6 (n=5, max 2,614.7) | 267.2 / 337.7 (n=21, max 397.6) |
| 1,000 | 15,317.4 (n=5, max 16,563.9) | 184.1 / 262.7 (n=21, max 318.4) | 14,970.0 (n=4, max 15,393.0) | 414.8 / 513.4 (n=21, max 561.4) |
| 5,000 | 1 timed out | 2,355.7 (n=7, max 2,637.9) | 1 timed out | 2,671.8 (n=5, max 3,182.9) |
| 10,000 | 1 timed out | 9,404.0 (n=7, max 11,728.8) | 1 timed out | 10,454.4 (n=5, max 12,058.6) |

| People | Metric | p95 target | Measured p95 | Result |
| --- | --- | --- | --- | --- |
| 250 | People API | 500 | 46.2 | Met |
| 250 | Usable People cards | 750 | 337.7 | Met |
| 1,000 | People API | 1,200 | 262.7 | Met |
| 1,000 | Usable People cards | 1,500 | 513.4 | Met |

| People | Participant picker baseline | Participant picker candidate |
| --- | --- | --- |
| 250 | 2,703.2 (n=3, max 2,755.2) | 391.7 (n=3, max 411.0) |
| 1000 | 14,910.9 (n=3, max 15,385.3) | 489.1 (n=3, max 501.6) |

![Matched People scaling curves](scaling.png)

The Picker trial opens Events in a fresh context and separately waits for the named Participant control to enable. This measures the control that depends on the complete People collection after Event rows can already render.

Complete People JSON fingerprint comparison at 250 and 1,000 matched. The digest covers all fields and array order after normalization of the disposable data root. Both revisions served authenticated protected test media and rejected anonymous access. The focused contract test also compares a shared sample with distinct Event and Reference sources, proof-only and retired sources, and archived, binned and merged histories. The snapshot test commits a source change through a second connection and checks the old and next read independently.

## Database and resource measurements

| People | Baseline opens / SQL | Candidate opens / SQL | Process CPU ms before / after | Logical read MiB before / after | Kernel write MiB before / after |
| --- | --- | --- | --- | --- | --- |
| 250 | 754 / 18,161 | 3 / 394 | 2,282.0 / 35.0 | 158.5 / 0.7 | 23.6 / 0.1 |
| 1,000 | 3,004 / 222,566 | 3 / 1,519 | 15,337.4 / 193.9 | 1,554.6 / 1.7 | 93.9 / 0.1 |
| 5,000 | — | 3 / 7,519 | 60,015.0 / 2,421.5 | 8,346.1 / 7.0 | 122.0 / 0.1 |
| 10,000 | — | 3 / 15,019 | 60,028.1 / 9,542.8 | 9,911.9 / 27.9 | 54.7 / 0.1 |

Opens and SQLite statements include the route and authorization tracing. The collection read itself uses one database connection. The high-scale baseline resource counters cover the timed-out intervals. Logical reads can come from the OS cache. Kernel counters reflect process I/O accounting. Physical-device throughput requires separate measurement. The raw rows retain kernel read bytes and response sizes.

## World return focus

| Viewport width px | Held detail, unchanged focus | Held detail, Tab changed focus | Changed graph revision and replaced control |
| --- | --- | --- | --- |
| 1440 | 50/50 (p95 13.5 ms) | 50/50 (p95 14.8 ms) | 50/50 (p95 22.3 ms) |
| 620 | 50/50 (p95 23.2 ms) | 50/50 (p95 17.0 ms) | 50/50 (p95 16.4 ms) |
| 390 | 50/50 (p95 19.3 ms) | 50/50 (p95 15.1 ms) | 50/50 (p95 64.0 ms) |

The source action is captured synchronously and matched to its validated replacement after graph reopen. The safe fallback remains available when there is no visible matching control. The preliminary stress run found one compact graph-revision return that lost focus at 620 px after 227 successful trials. The final handoff also supplies the compact dialog’s autofocus target and confirms the same control once the dialog enters. The benchmark measures the observed delay from proof readiness to focus and checks that focus still holds after a 300 ms transition interval. Deterministic browser regressions failed on the exact baseline for both defects at all three widths and passed on the candidate. Two additional compact cases force an intervening autofocus pass. Both failed on the first corrective revision and passed on the final revision. Existing World proof navigation and evidence return browser cases passed at all three widths.

## Review and Person detail

| People | Person detail baseline | Person detail candidate | Review sessions baseline | Review sessions candidate |
| --- | --- | --- | --- | --- |
| 250 | 192.9 / 220.7 (n=21, max 225.9) | 119.4 / 181.4 (n=21, max 228.1) | 42.0 / 97.5 (n=21, max 155.8) | 47.9 / 62.4 (n=21, max 114.0) |
| 1,000 | 535.0 / 641.0 (n=21, max 686.7) | 276.0 / 351.3 (n=21, max 362.1) | 80.0 / 90.5 (n=21, max 134.4) | 76.9 / 94.6 (n=21, max 165.3) |
| 5,000 | 2,517.2 (n=9, max 2,628.5) | 956.7 / 1,221.8 (n=21, max 1,301.7) | 1,014.7 (n=9, max 1,072.7) | 372.4 / 465.2 (n=21, max 505.1) |
| 10,000 | 4,509.0 (n=9, max 5,034.5) | 1,916.0 (n=7, max 2,108.6) | 2,930.2 (n=9, max 3,219.3) | 714.6 (n=7, max 811.0) |

| People | Person detail baseline opens / SQL | Person detail candidate opens / SQL | Review baseline opens / SQL | Review candidate opens / SQL |
| --- | --- | --- | --- | --- |
| 250 | 29 / 12,088 | 29 / 1,943 | 15 / 93 | 15 / 75 |
| 1,000 | 29 / 47,607 | 29 / 6,746 | 15 / 147 | 15 / 75 |
| 5,000 | — | 29 / 29,402 | 15 / 371 | 15 / 75 |
| 10,000 | — | 29 / 57,686 | 15 / 571 | 15 / 75 |

Review reads session media in one query, aggregates staged faces and uses the earliest finalized Event found by media ID or historical path. Person detail limits detailed participation interpretation to Events where the identity or an alias can be present. The existing effective-participant logic still decides membership, and the media read preserves the established presentation order. The targeted traces and focused tests exercise these two changes while preserving the separate historical and authorization behavior.

| 5,000-People secondary metric | Proposed p95 | Measured p95 | Result |
| --- | --- | --- | --- |
| Person detail | 750 | 1,221.8 | Unmet |
| Review sessions | 500 | 465.2 | Met |

| People | Review library baseline | Review library candidate | Draft resume baseline | Draft resume candidate |
| --- | --- | --- | --- | --- |
| 250 | 329.4 (n=4, max 466.7) | 190.8 (n=4, max 200.1) | 318.1 (n=4, max 518.0) | 102.7 (n=3, max 154.3, 1 failed) |
| 1,000 | 377.5 (n=3, max 424.6) | 261.0 (n=3, max 302.7) | 391.5 (n=3, max 417.9) | 863.8 (n=1, max 863.8, 2 failed) |
| 5,000 | 1,443.6 (n=1, max 1,443.6) | 575.0 (n=1, max 575.0) | 3,869.3 (n=1, max 3,869.3) | 930.0 (n=1, max 930.0) |
| 10,000 | 5,028.1 (n=1, max 5,028.1) | 1,140.9 (n=1, max 1,140.9) | 9,074.1 (n=1, max 9,074.1) | 47.9 (n=1, max 47.9) |

The 1,000-People explicit reopen from Batches measured 17.6 (n=3, max 19.4) ms. The earlier breadth probe could race automatic review opening and attempt to click Continue after its row left the screen. Those trials remain in the raw evidence. The explicit probe uses the established Batches control before timing Continue.

The 5,000-People secondary tails use the initial seven trials and fourteen additional trials on a freshly prepared instance of the matched workload. The Review UI tests measure the visible library row and the reopened draft separately. A browser window-release request raced synthetic server teardown after the 5,000-People breadth samples.

## Reliability and practical operating range

| Block | Concurrent arm | People reads baseline | People reads candidate | Candidate backup |
| --- | --- | --- | --- | --- |
| 1 | idle | 7,770.0 (n=6, max 8,022.0) | 108.2 (n=6, max 139.4) | — |
| 1 | loaded | 8,991.0 (n=6, max 9,295.4) | 325.1 (n=6, max 733.7) | 532.0 (n=1, max 532.0) |
| 2 | idle | 7,695.5 (n=6, max 7,781.7) | 91.3 (n=6, max 104.4) | — |
| 2 | loaded | 6,817.2 (n=6, max 13,703.6) | 288.2 (n=6, max 520.3) | 494.0 (n=1, max 494.0) |

The delayed stale Events response left the latest result intact in 5/5 trials. Find aborted the held browser request and reopened in 5/5 trials.

The sustained session ran 370 seconds. It recorded 144 visible actions with 0 failures. App RSS was 82,732 to 82,724 KiB and peaked at 82,744 KiB. JS heap was 48,401,720 bytes initially, 24,709,124 after idle and 17,905,956 after explicit end-of-run GC. Managed data was 5,379,374 bytes initially and 5,379,374 at the end. Native long-session retention remains unqualified.

| People | Backup create | Backup verify | Restore | Reconstructed v37→v38 | P11 after restore |
| --- | --- | --- | --- | --- | --- |
| 250 | 860.7 (n=2, max 872.3) | 93.5 (n=2, max 95.2) | 1,130.5 (n=2, max 1,180.9) | 442.7 (n=2, max 472.2) | PASS, PASS |
| 1,000 | 1,718.9 (n=1, max 1,718.9) | 320.4 (n=1, max 320.4) | 2,975.8 (n=1, max 2,975.8) | 1,148.4 (n=1, max 1,148.4) | PASS |

Recovery, backup, crypto, upgrade, authorization and licensing suites passed 98 tests and 78 subtests. The source authority, Event, Review and queue test group passed 159 tests, with two additional targeted storage regressions passing. All 266 frontend tests passed. The check used the pinned frontend lockfile. Lint completed with report-only warnings and zero errors.

The 250 and 1,000 points qualify People responsiveness against the stated targets for this synthetic mixed workload. The 5,000 and 10,000 points show completed requests and visible rendering within the recorded sample bounds where successful. They establish remaining latency at those shapes and leave production capacity open. The hosted CI run and exact published head are recorded in the PR and #127.
