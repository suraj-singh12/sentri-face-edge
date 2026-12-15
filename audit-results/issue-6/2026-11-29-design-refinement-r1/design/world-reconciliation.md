# World — reconciliation with current behaviour

The first prototype simplified World further than the current application allows. This pass restores every current capability. Source: `utils/world.js`, `WorldView`, `WorldExploreView` at `868f804`, and the running application. Comparative recording: `video/c5-world.mp4`; canvas controls in `video/c8-shell-lifecycle.mp4`.

| Capability (current) | Current default | First prototype | Refined prototype | Operation |
|---|---|---|---|---|
| Selector Explore / Connections | Explore | Connections was replaced by a summary called "Overview" | Restored: Explore and Connections, same names, same meaning | WLD-01 |
| Collections | Clusters | Partly present | All four: Clusters, Frequent, Multiple places (current: "Multiple locations"), Recently seen | WLD-02 |
| Period 7 / 30 / 90 days | 30 | Applied to everything | Applies to Frequent and Multiple places only. Recently seen and Clusters state that the period does not apply, as today | WLD-03 |
| Evidence selection (three kinds) | Seen together only | All kinds on | Seen together only; multi-select; takes effect with Apply | WLD-04 |
| Minimum strength | 2 | 1 | 2 | WLD-05 |
| Weaker links in view | On | Absent | Present, on by default, with the current explanation | WLD-06 |
| Apply and Reset | Present | Filters applied instantly | Restored; the panel states that changes are not applied yet | WLD-07 |
| Select a person, relationship or cluster; inspector; supporting proof | Present | Present | Present | WLD-08 … WLD-10 |
| Canvas: pan, zoom, fit, reset | Present | Present | Present | WLD-11 |
| Compact panels in a narrow window | Panel switcher | Not defined | Panels stack or dock; all remain reachable (see `responsive/README.md`) | WLD-12 |
| Connections scope | 6 controls in the bar, 11 under More filters | Absent | All 17 present, none added | WLD-13 |
| Connections totals | 5 figures | Absent | Same 5 figures | WLD-13 |
| Connections tabs: Overview, Clusters, Relationships, Patterns; paging | Present | Absent | Same four tabs, same content, paging | WLD-14 |
| Connections drilldown pages (cluster → person → Event → evidence) | Four nested pages | Absent | **Not reproduced as pages.** A details pane leads to Explore, the profile, the Event page and the relationship's evidence list. Needs your decision | WLD-14 |
| Refresh World | Present | Absent | Restored | WLD-15 |
| Archived people in the graph | Shown, inactive, not clickable | Shown | Shown with a dashed ring, inactive, not clickable | WLD-16 |
| Empty collection | "No results in this authoritative collection." | Generic | Same meaning, plain wording | WLD-17 |

### Correction made during this pass

While preparing the comparative recording I found that my own register and prototype were wrong about Connections: they listed 14 controls, two of which ("Sample", "Count evidence from") are not Connections controls in the current application, and omitted Time, Missing location, Identity state, Biometric state, Activity and Pattern type. The prototype also had a "Repeat visits" tab that does not exist today. Both the register and the prototype were corrected from `WorldView.jsx`, and chapter `c5-world.mp4` was re-recorded.

## Separation kept

Discovery (collection and period) answers "who should I look at". Graph criteria (evidence, strength, weaker links) answer "which connections are drawn". They are separate groups in the Discover panel, with separate headings, and changing one does not reset the other. This matches the current application.

## Wording differences (need your decision; stored values unchanged)

- "Multiple places" for "Multiple locations".
- "Seen together", "Mentioned in a note", "Linked by an operator" for the three evidence kinds.
- "Show everyone" for "Reset canvas".
- Connections filters: "Events without a location" (Missing location), "People" (Lifecycle), "Identity" (Identity state), "Recognition photo" (Biometric state), "Tag" (Priority), "Evidence" (Evidence type), "Pattern" (Pattern type); order "Most evidence in scope" (Scope salience).

## Not reproduced

- Backend explanation detail in the Connections inspector (basis, method, threshold, sample, derived factors, limitations). The prototype shows counts and the evidence list only.
- The four nested Connections drilldown pages, as described above.
