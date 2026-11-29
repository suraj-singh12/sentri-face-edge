# SentriFace Edge — design refinement r1 (Issue #6)

**DESIGN EVIDENCE ONLY — DO NOT MERGE. Not approved for production implementation.**

This directory refines the first package (`../2026-11-29-whole-product-design/`, unchanged). It keeps that design direction and proves, operation by operation, what an authorised operator can still do. Baseline: `v2-hardening-followups` at `868f804`.

## Read in this order

| | Document | What it answers |
|---|---|---|
| 1 | [design/decisions-r1.md](design/decisions-r1.md) | What changed since the first prototype and what needs your decision |
| 2 | [coverage/operation-register.md](coverage/operation-register.md) | R1 — 152 operations: current and proposed sequence, fields, differences, video timestamp, status |
| 3 | [coverage/field-register.md](coverage/field-register.md) | R1 — every form, field by field |
| 4 | [design/check-vs-review.md](design/check-vs-review.md) | R2 — results-first Check a photo against context-first Review photos |
| 5 | [design/mention-audit.md](design/mention-audit.md) | R3 — @Person mentions in every note scope |
| 6 | [design/world-reconciliation.md](design/world-reconciliation.md) | R4 — World against current behaviour |
| 7 | [responsive/README.md](responsive/README.md) | R4 — layout rules from narrow windows to 2560 and wider, with screenshots |
| 8 | [video/INDEX.md](video/INDEX.md) | R5 — eight side-by-side chapters mapped to operation IDs |
| 9 | [validation/validation.md](validation/validation.md) | R6 — what was checked and what was not |

## Prototype

Open `prototype/index.html` in a browser. No server or network is needed. The amber "Prototype" control switches role and special states. Everything is simulated with fictional people.

## Videos

`video/c1` … `c8` (MP4, 2560×800 plus caption bar): Check a photo as Viewer and as Operator, People and profile, Events, World, Settings, Review photos, shell and lifecycle.

## Next step

Operator review. Nothing is implemented until the design, and each decision in `design/decisions-r1.md`, is explicitly approved.
