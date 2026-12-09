# World — alternatives considered and the r2 proposal

Status: design evidence only. Not approved for implementation.

The r1 World (three fixed columns in Explore; a details pane replacing the Connections drilldowns) was rejected. This pass redesigns both views. Current behaviour was re-read from `WorldExploreView.jsx`, `WorldView.jsx`, `utils/world.js` at `868f804` and from the running application (`../coverage/facts.md`). Recording: `../video/d4-world.mp4`.

## What must not change

- Selector **Explore | Connections**, Explore first.
- Explore collections: Frequent and Multiple locations (period-based, 7/30/90 days); Recently seen and Clusters (independent of period).
- Graph criteria defaults: Co-observed only, minimum evidence strength 2, weaker links in view on. Evidence kinds and minimum strength are a draft until **Apply**; **Reset** returns to the defaults; the weaker-links switch acts immediately.
- Selection of a person, a cluster or a direct relationship; a finding, metrics, context, recorded locations and source Events; **Focus Person**; **Inspect supporting proof**; navigation into the underlying Event and profile.
- Connections: the scope bar (Time, From, To, Location, Missing location, Order), the eleven controls under More filters, Apply scope / Reset, Refresh World, five totals, the four tabs with paging, and the nested drilldowns with their explanation detail (basis, method, threshold, sample or occurrence, derived factors, limitations).
- World is a read projection. Nothing in it edits identity, evidence or relationships.

## Explore

| | A. Three fixed columns (current, and r1) | B. Top toolbar + full-width canvas, lists in popovers | C. Compact left rail + canvas + contextual inspector (**proposed**) |
|---|---|---|---|
| Canvas width at 1280 px (measured in the prototype for C) | Smallest of three columns | Full content width | 784 px of 1048; a 320 px inspector overlays its right edge while something is selected |
| Collection list visible while reading the graph | Yes | No, hidden in a popover | Yes |
| Empty inspector | Permanent empty column ("Select a Person, cluster or direct relationship.") | None | None; the inspector appears only on selection |
| Criteria | Toolbar above all columns | Toolbar | In the rail, under the list, with a visible "not applied yet" state |
| Narrow window (940 px) | Three-way panel switch; only one panel visible | Works unchanged | Rail moves above the canvas; inspector and proof drawer overlay it |
| Main cost | Graph is the smallest element | Discovery takes two clicks each time; list and graph cannot be compared | Rail is 264 px; long names truncate with a tooltip |

**Proposed: C.** The graph is the subject of the page and gets the space. The rail holds, top to bottom: period, the four collections grouped as today (period-based / independent of period), the result list with paging, then "Evidence shown" (minimum strength stepper, Evidence n/3 popover, Apply, Reset, weaker-links switch). The inspector floats over the right edge of the canvas when something is selected and closes with its own button or Escape. The legend and counts sit under the canvas.

Rejected within C: putting criteria in a second toolbar above the canvas (two control regions to scan), and auto-applying criteria (changes current Apply semantics).

## Supporting proof and Connections drilldowns

| | A. Full-page nested drilldowns (current) | B. Details pane with links out (r1, rejected) | C. One proof drawer with a breadcrumb stack (**proposed**) |
|---|---|---|---|
| Cluster → person → relationship → Event → evidence | Yes, four pages | No, leaves World | Yes, same levels, in the drawer |
| Explanation detail (basis, method, threshold, sample, factors, limitations) | Yes | Missing | Yes, on every level that has it today |
| Keeps the graph or table in view | No | Yes | Yes |
| Return path | "Back to World scope" per level | Browser-style back | Breadcrumb and "Back to …"; Close button or Escape |
| Same component in Explore and Connections | No (dialog in Explore, pages in Connections) | No | Yes |

**Proposed: C.** One drawer serves "Inspect supporting proof" in Explore and row selection in Connections. Each level has the current tabs (Relationships / Finalized events / Clusters / Evidence as applicable), paging, Refresh, "Show in Explore" and "Open profile".

## Connections page

- Scope bar keeps the six current controls; More filters opens the remaining eleven in a panel directly under the bar. Applied filters are listed as chips ("Applied scope"), which the current view shows only as a sentence.
- The five totals stay as a single row and are not buttons.
- Tabs keep their names and counts. Lists use rows with the current figures (events, relationships, evidence) and lifecycle words instead of upper-case codes.
- Selecting a row opens the proof drawer; the r1 right-hand "inspector" column is removed.

## Wording kept or changed

Kept: Explore, Connections, Frequent, Multiple locations, Recently seen, Clusters, Evidence, Apply, Reset, Weaker links in view, Focus Person, Inspect supporting proof, Apply scope, Refresh World. Changed: "Canvas"/"Inspector" panel titles are dropped; enum codes (`CO_OBSERVED`, `ENROLLED`) are shown as words. r1's "Multiple places" is reverted to "Multiple locations".

## Not verified

- Archived people in the graph (WLD-16) are described in the register and present in the prototype data, but are not shown in the recording.
- Graph layout quality with more than about 40 nodes was not evaluated.
- No human usability testing took place.
