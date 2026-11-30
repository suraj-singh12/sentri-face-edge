# R2 — Responsive evidence

File names: `<width>-<theme>-<n>-<view>.png`. Widths 900 (narrow window), 1100, 1280, 1440, 1920, 2560. Dark theme at 1280 and 1920. Heights follow 1280×800, 1440×900, 1920×1080.

Rules, as written in `prototype/css`:
- Sidebar: 232 px by default, 204 px at 1100 px and below, 248 px from 1680 px, 264 px from 2200 px. It is 60 px (icons only) when collapsed by the operator, and always below 1000 px.
- Page content is capped at 1560 px from 1680 px wide and 2040 px from 2200 px wide; galleries add columns rather than stretching tiles.
- World Explore: rail 264 px (272 px from 1680 px), canvas takes the rest. The inspector appears only after a selection: it overlays the right 320 px of the canvas area below 1680 px and becomes its own 360 px column from 1680 px. Below 1000 px the rail moves above the canvas.
- Check a photo and Review photos: photo and decision panel side by side; stacked below 1000 px.

The scripted matrix found no horizontal overflow or clipped controls. It does not judge visual quality; that is for your review.
