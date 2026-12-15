# Refinement r1 — decisions

**Status: proposal. Nothing here is approved.** The first package's `design/decision-register.md` still applies; this file lists what this refinement changed and what needs the operator's decision. Positive feedback on the design language has not been treated as approval of any item.

## A. Reversals of the first prototype (functional equivalence)

Each of these restores something the current application has and the first prototype dropped or altered. They are corrections, not new proposals.

| Operation | Objective | What was wrong in the first prototype and what was done |
|---|---|---|
| ONB-02 | Install recognition models | Presentation only. Every declaration field retained (v1 prototype omitted supplier/licence fields — restored) |
| ONB-04 | Activate or renew an offline licence | Presentation only. v1 prototype lacked Machine ID and paste field — restored |
| REV-07 | Peek at a group without starting its review | Wording (v1 prototype lacked it — added) |
| REV-09 | Compare photos of the same person across the group | Retained (v1 prototype had only single viewer — added) |
| PPL-03 | Filter people | "With Photos" kept as a filter (v1 prototype dropped it — restored) |
| PPL-04 | Group people | v1 prototype had fewer options — all restored |
| PPL-07 | Add a person without a photograph | **v1 prototype reduced this to identity fields — all required fields restored.** Grouping into two labelled sections is presentation only |
| PPL-13 | Copy a person's ID | v1 prototype omitted — restored |
| PRF-02 | Edit identity details | **v1 hid free-form Tags (D-PRF-4) — restored as "Labels"** (name is an operator decision; field unchanged) |
| PRF-04 | Browse a person's photos | v1 lacked filter/sort — restored |
| PRF-06 | Set the profile photo | v1 omitted — added |
| PRF-07 | Move a photo (face) to another person | v1 omitted — added |
| PRF-10 | View the person's Events with filters | **v1 merged Events into Sightings without the Mentioned status — restored as an explicit switch**. Tab count remains an operator decision |
| REF-02 | Add a Reference Only photo | **v1 simplified the acknowledgment and quality choice — restored exactly** |
| EVT-02 | Filter Events | **v1 offered only search, place and "more than one person" — all seven restored** |
| EVT-08 | Correct Event details | **v1 added a "reason" field that does not exist in the product — removed** (no invented fields) |
| WLD-01 | Open World in Explore (default) or Connections | **v1 replaced Connections with a summary named "Overview" — reverted: Connections keeps its current semantics and controls** |
| WLD-02 | Discover people by collection: Frequent, Multiple locations (period-based); Recently seen, Clusters (independent of period) | v1 lacked the collections — added |
| WLD-04 | Choose which kinds of evidence count (default: Seen together only) | v1 defaulted differently and applied instantly — reverted |
| WLD-07 | Apply or Reset graph criteria | **v1 applied changes immediately — reverted to Apply/Reset** (deliberate, bounded queries) |
| WLD-13 | Connections: set scope and filters | **v1 had no scope; the first refinement draft had 12 of the 17 controls and two that do not exist today — corrected: all 17 present, none added.** Display names differ (decision): "Events without a location", "People", "Identity", "Recognition photo", "Tag", "Evidence", "Pattern" |
| SET-04 | Export (download) an encrypted backup | **v1 omitted the passphrase — restored** |
| SET-05 | Import a backup file | v1 lacked passphrase step — restored |
| SET-16 | Read the activity log; search, filter by level, page | **v1 moved levels to an export — level filter and reference restored in-app** |

The wording in the last column is taken from the operation register.

## B. Decisions that need the operator

| ID | Decision | Why it is not presentation-only | My recommendation |
|---|---|---|---|
| D-CHK-6 | **Check a photo shows results first** and asks for Event details only when the operator chooses to save. Review photos keeps Event details first | Changes the moment at which required information is requested. No field, rule or permission changes | Adopt for Check a photo; confirm with a short operator test before implementation. See `check-vs-review.md` |
| D-WLD-5 | **Connections drilldown pages** (cluster → person → Event → evidence) are replaced by a details pane that leads to Explore, the profile and the Event page | The scoped drilldown pages and the backend explanation detail (method, threshold, sample, limitations) are not reproduced | Undecided. If analysts rely on the explanation detail, the drilldowns should stay; I could not establish that from the application alone |
| D-LANG-r1 | Display names: "Labels" (Tags), "Setting" (Context), "With how many others", "Watch" (Suspicious), "Multiple places", "Seen together / Mentioned in a note / Linked by an operator", and the Connections filter names listed in `world-reconciliation.md` | Operators have learned the current words; stored values are unchanged | Decide per word; any can be reverted without layout change |
| D-PPL-1 (carried) | People statistic tiles removed; counts move to the collection list | Removes an at-a-glance figure ("Seen in last 7 days", "Added today") that has no other home in the prototype | Needs your decision; I can restore them as a compact strip |
| D-NAV-1 (carried) | Sidebar instead of top tabs | Largest structural change | Carried from the first package |
| D-ROLE-1 (carried) | Whether Viewer and Operator get a personal Settings page (password, appearance) | Today they have no Settings tab | Carried from the first package |

## C. Left unchanged on purpose

- "Add person without a photograph" requires a Time today, unlike other Events. This looks inconsistent, but changing it is a domain requirement change, so the prototype keeps it.
- Event Note mentions create no evidence. Sighting and Person Note mentions do. The prototype states this instead of changing it.
- People pagination becomes continuous scrolling with a count (PPL-01); this is presentation, but say so if page-size control matters to you.
- No pane resizing, no new filters, no new fields. A "Repeat visits" list that I had added to World was removed because the current application has no such feature.
