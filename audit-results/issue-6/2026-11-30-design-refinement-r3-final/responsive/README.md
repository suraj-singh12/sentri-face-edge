# R3 — Responsive check

Script: 13 screens (Check a photo, Review photos, People, a profile, Events, an Event, World Explore, World Connections, and Settings › System details, Backups & restore, Activity log, About & support, Licence) × 6 window sizes (900×700, 1100×720, 1280×800, 1440×900, 1920×1080, 2560×1440) × light and dark × sidebar expanded and collapsed = 312 states.

For each state the script checks that the page has no horizontal scroll, that no element outside a deliberate scroller extends past the window, and that no script error occurs. Result: 0 issues.

The 100 screenshots here are the five Settings screens: collapsed sidebar for every size in light and dark (60), and expanded sidebar for every size in light plus 1280 and 1920 in dark (40). File names: `width-appearance-sidebar-index-view-section.png`. The r2 screenshots of the other screens remain valid; those screens did not change layout in r3.

The rules are unchanged from r2 (`../../2026-11-30-design-refinement-r2/responsive/README.md`).
