# R4 — Responsive layout rules

Sizes are **application window widths**, not screen sizes. The rules are implemented in the prototype (`prototype/css/app.css`, section "Responsive rules") and the screenshots in this folder were taken from it at each size. No horizontal page scrolling occurred at any size on any of the six screens captured (scripted check).

| Class | Window width | Reference size | Screenshots |
|---|---|---|---|
| Compact | below 1000 | 900×700 | `*-narrow.png` |
| Small | 1000–1279 | — | — |
| Standard (design baseline) | 1280–1679 | 1280×800, 1440×900 | `*-1280.png`, `*-1440.png` |
| Large | 1680–2199 | 1920×1080 | `*-1920.png` |
| Extra large | 2200 and above | 2560×1080 | `*-2560.png` |

Screens captured: `people`, `profile`, `review`, `world`, `events`, `settings`.

## Rules by element

| Element | Compact | Small | Standard | Large | Extra large |
|---|---|---|---|---|---|
| Sidebar | 60 px, icons only; names move to tooltips and accessible names; badges stay | 204 px with labels (up to 1100), then 232 px | 232 px | 248 px | 264 px |
| Page content width | Full width, 16–18 px padding | Full width | Capped at 1500 px (reading pages 920 px) | Capped at 1560 px, centred | Capped at 2040 px, centred; reading pages capped at 1040 px |
| Reading text (notes, explanations) | Capped at 76 characters at every size | same | same | same | same |
| Form inputs outside sheets | Capped at 560 px at every size; inputs in sheets and filter bars fill their container | same | same | same | same |
| People and photo galleries | Tiles fill the row; column count follows the width (4 at 900) | 4–5 columns | 5–6 columns | Tile 184 px; 8 columns at 1920 | Tile 200 px; 10 or more columns. More columns, not larger type |
| Check / Review work area (photo + decision panel) | Stacked: photo above, decision panel below | Two panes, 1.1 : 0.9, panel at least 330 px | Two panes | Photo 1.5 fr, panel 440–560 px | Photo fills, panel fixed at 600 px |
| Review queue and Event grouping | Single column | Single column | Single column list | Same, centred | Same, centred |
| World | Discover, canvas and inspector stack; inspector takes about a third of the height and scrolls | Discover rail 220 px + canvas; inspector docks below the canvas (38% height, scrolls) | Three columns: 232 px, canvas, 288 px up to 1320; then 264 px, canvas, 320 px | 288 px, canvas, 380 px | 320 px, canvas, 440 px |
| World Connections scope form | Fields wrap, 168 px minimum each | same | same | same | 190 px minimum each |
| Profile overview (two columns) | One column below 1180 px | One column below 1180 px | Two columns | 1.6 : 1, 32 px gap | same |
| Profile photo detail | Detail panel moves below the grid below 1100 px | same | Grid + 280 px panel | Grid + 340 px | Grid + 400 px |
| Settings | Section list becomes a horizontal, scrollable row above the content | Section list on the left, 220 px | same | List 248 px | same; content capped for reading |
| Tables (accounts, activity, safety copies) | Table scrolls horizontally inside its own card; the page does not | same | Fits | Fits | Fits; width capped by the page cap |
| Dialogs and sheets | Width min(560 px, window − 24 px); height capped to the window, body scrolls | min(560 px, window − 48 px) | 560 px (alerts 440 px) | same | same — dialogs do not grow with the window |
| Scrolling | One vertical scroll region per pane; toolbar and sidebar never scroll away | same | same | same | same |
| Short windows (height below 860) | Comparison images shrink and suggestion rows tighten so every face decision stays visible without scrolling | same | same | n/a | n/a |

## Pane collapse and resizing

- Panes are not user-resizable in this proposal. Widths are set by the window class above. This is deliberate: the current application has no resizable panes either, and adding them is a new feature rather than a refinement.
- The current application's World "compact panels" selector (Discover / Canvas / Inspector) is the equivalent of the Compact and Small behaviour here. In the prototype the three panels remain visible together and stack or dock instead of being switched; all three stay reachable (WLD-12).

## Large displays

At 1920 and 2560 the extra width is given to the photograph in Check and Review, to the World canvas, and to gallery columns. Type size, control size and dialog size do not change. Pages that are mainly text or forms (Settings, Event details) stay capped and centred rather than stretching.

## Limits of this evidence

- Captured with a scripted headless browser at fixed sizes; continuous resizing was not recorded.
- Operating-system display scaling (125%, 150%) was not tested separately; it is equivalent to a narrower window in CSS pixels.
- Not tested on Windows.
