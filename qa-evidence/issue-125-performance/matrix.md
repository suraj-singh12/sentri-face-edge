# Response-time and scaling matrix

API round trips in milliseconds. Cells show p50 / p95 for short cases and observed durations for archive, check and export completions. A dash means the case did not run at that scale. The detailed CSV includes attempts, refusals, minimum, maximum, sample standard deviation, response bytes and feedback observations.

| Operation | Empty | Small | Medium | Large | Stress |
| --- | ---: | ---: | ---: | ---: | ---: |
| People collection | 10.0 / 23.5 | 268.3 / 287.5 | 1,636.3 / 1,750.0 | 6,720.9 / 7,259.7 | 17,502.8 / 18,708.5 |
| People sidebar counts | 8.1 / 10.7 | 7.3 / 8.8 | 7.6 / 14.1 | 8.0 / 8.8 | 10.8 / 14.2 |
| Find selective query | 8.1 / 9.3 | 8.4 / 11.7 | 10.1 / 11.4 | 19.4 / 35.5 | 35.8 / 43.2 |
| Find absent query | 7.8 / 10.8 | 7.9 / 9.4 | 10.0 / 11.2 | 17.2 / 20.1 | 30.9 / 38.5 |
| Events first page | 7.7 / 9.8 | 10.2 / 12.9 | 12.0 / 14.1 | 19.1 / 22.1 | 31.9 / 36.6 |
| Events site filter | 6.9 / 8.4 | 8.4 / 9.6 | 13.2 / 15.7 | 23.9 / 26.6 | 43.0 / 49.6 |
| Events page 4 | — | 9.3 / 15.0 | — | — | — |
| Events page 16 | — | — | 12.3 / 14.0 | 20.4 / 31.9 | 34.6 / 45.7 |
| Event detail | — | 8.6 / 9.9 | 9.6 / 11.6 | 11.8 / 34.0 | 10.1 / 17.7 |
| Record detail | — | 69.8 / 85.9 | 143.6 / 165.0 | 363.4 / 388.7 | 761.3 / 814.9 |
| Draft library | 12.6 (n=11) | 26.7 / 28.4 | 29.8 / 47.2 | 99.1 / 116.8 | 315.4 / 361.7 |
| Draft count | 7.4 (n=11) | 8.4 / 10.2 | 10.1 / 13.9 | 35.4 / 51.7 | 141.3 / 154.2 |
| Draft metadata snapshot | — | 10.4 / 18.0 | 14.6 / 17.9 | 45.0 / 54.4 | 165.0 / 178.3 |
| Save draft Event metadata | — | 12.9 / 15.0 | 12.6 / 14.7 | 16.4 / 24.8 | 21.3 / 37.0 |
| Skip POST (no matching) | — | 31.6 / 45.1 | 32.7 / 43.9 | 49.0 / 89.6 | 59.8 / 70.7 |
| Reload groups (mock candidates) | — | 47.3 (n=5) | 100.6 (n=5) | 270.2 (n=5) | 515.8 (n=5) |
| Read-only integrity | 12.8, 18.1, 13.8 | 17.3, 16.0, 19.1 | 27.5, 28.5, 27.7 | 110.0, 86.5, 83.9 | 207.2, 207.1, 194.1 |
| Diagnostic ZIP | 36.7, 40.0, 33.6 | 45.2, 43.0, 43.9 | 62.7, 83.6, 90.2 | 170.3, 177.7, 202.3 | 269.4, 312.4, 264.4 |
| Managed backup creation | 117.5 | 156.9 | 245.4, 221.8, 226.3 | 985.1 | — |
| Encrypted portable export | 189.6 | 251.5 | 247.0, 284.0, 257.7 | 402.3 | — |
| Encrypted import | 174.2 | 257.5 | 284.0 | 521.9 | — |
| Restore with safety backup | 226.2 | 304.3 | 382.7, 404.7, 383.9 | 1,051.7 | — |

![API latency by scale](request-scaling.png)

Dots show medians. Stems reach p95 where at least 20 trials succeeded.

![Archive completion as protected media grows](archive-media.png)

## Browser, startup and independent workloads

All durations are milliseconds. The feedback median uses only trials where the defined marker was observed. A dash indicates that the case measured only completion or the marker did not appear. See the CSV for response sizes and dispersion.

| Run | Fixture | Case | Valid / attempts | Feedback median | Completion median or individual durations | Max |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| breadth | medium-breadth | background-backup | 1/1 | — | 2,529.9 | 2,529.9 |
| breadth | medium-breadth | people-during-backup | 15/15 | — | 6,334.7 | 9,269.6 |
| breadth | medium-breadth | people-four-clients | 20/20 | — | 8,243.9 | 9,172.6 |
| breadth | medium-breadth | sign-in | 11/11 | — | 79.4 | 112.7 |
| breadth | medium-breadth | viewer-read | 1/1 | — | 11.1 | 11.1 |
| breadth | medium-breadth | viewer-refused | 1/1 | — | 5.6 | 5.6 |
| browser | empty | ui-events | 7/7 | 27.8 | 68.5 | 75.6 |
| browser | empty | ui-people | 7/7 | 57.9 | 58.0 | 97.0 |
| browser | empty | ui-settings | 7/7 | — | 44.2 | 51.4 |
| browser | empty | ui-settings-backups | 7/7 | — | 11.5 | 17.8 |
| browser | empty | ui-sign-in | 7/7 | 8.6 | 240.8 | 290.8 |
| browser | medium | ui-draft-skip | 7/7 | — | 273.3 | 365.5 |
| browser | medium | ui-events | 7/7 | 35.4 | 1,917.7 | 2,722.9 |
| browser | medium | ui-events-next | 7/7 | 20.0 | 120.0 | 184.1 |
| browser | medium | ui-events-search | 7/7 | 28.8 | 62.1 | 224.3 |
| browser | medium | ui-find-search | 7/7 | 11.0 | 213.6 | 222.9 |
| browser | medium | ui-people | 7/7 | 198.9 | 199.0 | 513.6 |
| browser | medium | ui-people-first-open | 7/7 | 68.3 | 1,940.7 | 2,370.1 |
| browser | medium | ui-people-search | 7/7 | — | 52.3 | 82.4 |
| browser | medium | ui-settings | 7/7 | — | 68.8 | 88.3 |
| browser | medium | ui-settings-backups | 7/7 | — | 12.3 | 12.8 |
| browser | medium | ui-sign-in | 7/7 | 8.9 | 261.6 | 290.0 |
| browser | small | ui-backup-create | 1/1 | 33.1 | 227.1 | 227.1 |
| browser | small | ui-diagnostic | 1/1 | 10.2 | 71.2 | 71.2 |
| browser | small | ui-draft-skip | 4/4 | — | 185.3 | 199.0 |
| browser | small | ui-events | 7/7 | 33.1 | 390.3 | 456.9 |
| browser | small | ui-events-next | 7/7 | 24.0 | 110.1 | 134.9 |
| browser | small | ui-events-search | 7/7 | 21.0 | 47.1 | 67.1 |
| browser | small | ui-find-search | 7/7 | 12.5 | 213.1 | 214.0 |
| browser | small | ui-integrity | 1/1 | 22.7 | 54.6 | 54.6 |
| browser | small | ui-people | 7/7 | 177.7 | 177.7 | 202.7 |
| browser | small | ui-people-first-open | 7/7 | 63.3 | 420.8 | 481.3 |
| browser | small | ui-people-search | 7/7 | — | 48.4 | 87.1 |
| browser | small | ui-settings | 7/7 | — | 54.9 | 75.5 |
| browser | small | ui-settings-backups | 7/7 | — | 11.2 | 13.1 |
| browser | small | ui-sign-in | 7/7 | 8.2 | 269.6 | 315.6 |
| safety | same-overlay | proof-poll-observed | 1/1 | — | 957.2 | 957.2 |
| safety | same-overlay | recovery-code-response | 1/1 | — | 237.4 | 237.4 |
| skip-ui | medium | ui-draft-skip | 7/7 | 679.5 | 679.6 | 748.5 |
| skip-ui | small | ui-draft-skip | 7/7 | 254.5 | 254.5 | 258.2 |
| startup | existing-medium | fresh-process-ready | 6/6 | — | 744.3 | 833.2 |
| startup | fresh-authority | fresh-process-ready | 6/6 | — | 886.6 | 994.9 |
| variants | draft-16 | draft-groups-mock | 5/5 | — | 96.4 | 104.0 |
| variants | draft-16 | draft-skip | 11/11 | — | 31.9 | 68.1 |
| variants | draft-16 | draft-snapshot | 11/11 | — | 12.6 | 13.8 |
| variants | draft-4 | draft-groups-mock | 5/5 | — | 42.7 | 47.0 |
| variants | draft-4 | draft-skip | 11/11 | — | 29.4 | 34.7 |
| variants | draft-4 | draft-snapshot | 11/11 | — | 10.5 | 11.9 |
| variants | draft-64 | draft-groups-mock | 5/5 | — | 334.7 | 456.3 |
| variants | draft-64 | draft-skip | 11/11 | — | 55.9 | 79.1 |
| variants | draft-64 | draft-snapshot | 11/11 | — | 28.2 | 40.8 |
| variants | events-fixed | events-first | 5/5 | — | 13.0 | 16.5 |
| variants | events-fixed | people-list | 5/5 | — | 3,443.0 | 3,607.6 |
| variants | history-high | diagnostic | 3/3 | — | 627.6, 636.0, 612.4 | 636.0 |
| variants | history-high | integrity | 3/3 | — | 335.1, 320.9, 319.8 | 335.1 |
| variants | history-low | diagnostic | 3/3 | — | 69.4, 75.8, 88.4 | 88.4 |
| variants | history-low | integrity | 3/3 | — | 29.5, 30.0, 30.7 | 30.7 |
| variants | logs-high | diagnostic | 3/3 | — | 644.7, 592.8, 594.7 | 644.7 |
| variants | logs-high | integrity | 3/3 | — | 39.3, 39.3, 28.3 | 39.3 |
| variants | media-0 | backup-create | 1/1 | — | 285.1 | 285.1 |
| variants | media-0 | backup-export | 1/1 | — | 260.9 | 260.9 |
| variants | media-0 | backup-restore | 1/1 | — | 443.1 | 443.1 |
| variants | media-0 | diagnostic | 3/3 | — | 117.0, 89.6, 81.8 | 117.0 |
| variants | media-0 | integrity | 3/3 | — | 54.4, 41.6, 37.3 | 54.4 |
| variants | media-32 | backup-create | 1/1 | — | 794.2 | 794.2 |
| variants | media-32 | backup-export | 1/1 | — | 1,148.8 | 1,148.8 |
| variants | media-32 | backup-restore | 1/1 | — | 895.4 | 895.4 |
| variants | media-32 | diagnostic | 3/3 | — | 85.0, 111.5, 74.3 | 111.5 |
| variants | media-32 | integrity | 3/3 | — | 43.5, 46.2, 37.9 | 46.2 |
| variants | media-4 | backup-create | 1/1 | — | 277.2 | 277.2 |
| variants | media-4 | backup-export | 1/1 | — | 313.8 | 313.8 |
| variants | media-4 | backup-restore | 1/1 | — | 534.3 | 534.3 |
| variants | media-4 | diagnostic | 3/3 | — | 71.4, 85.7, 71.3 | 85.7 |
| variants | media-4 | integrity | 3/3 | — | 29.5, 29.4, 31.2 | 31.2 |
| variants | records-fixed | events-first | 5/5 | — | 19.4 | 21.4 |
| variants | records-fixed | people-list | 5/5 | — | 1,781.2 | 1,907.3 |
