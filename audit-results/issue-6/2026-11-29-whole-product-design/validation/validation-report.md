# D5 — Validation and bounded refinement

**What this is.** A structured expert review of the prototype by one reviewer (the design agent) working through each perspective in turn, plus automated checks. **No human participants were involved. This is not usability testing and must not be read as such.** The first real test of this design is the operator's own review.

## Automated checks (prototype)

| Check | Result |
|---|---|
| 211 route/role/theme/state combinations opened at 1280×800 (5 roles; light and dark for Administrator; 5 People collections and 12 special states per role); toolbar menus opened and closed on each | 0 script errors, 0 horizontal overflow |
| Every person (5 tabs + graph) and every Event opened by script | 0 errors |
| Broken images on People, Events, Review, Check | 0 |
| End-to-end Check a photo: sample → Event details → 2 confirmations + 1 new person → 3 relationships → Finish | Completed; simulated Event and person appear in Events and People |
| Network requests | None: the prototype is opened from `file://` and loads only its own files |

Not automated: screen-reader output, colour-contrast measurement, keyboard-only completion of every flow (spot-checked only: Find, menus, sheets with focus trap, graph nodes and lines are focusable; Y/N/B/S keys in review).

## Journeys walked

| # | Journey | Perspective | Result | Notes |
|---|---|---|---|---|
| J1 | First launch → licence → models → administrator → safety copy → first photo | First-time, non-technical | Pass with note | Four named steps are clear. Model install still needs files someone technical must supply; wording says so. |
| J2 | Check a photo with three faces, one unknown | Operator | Pass | One affirmative action; photo never leaves view. |
| J3 | Same at 1280×800 | Operator | **Failed, then fixed (R1)** | Skip / Not a usable face were below the fold. |
| J4 | Review a batch across two Events, stop, resume | Experienced operator | Pass | Y/N/B/S keys work; batch waits in Review photos. |
| J5 | Find a person, read profile, follow a connection to its Event photo | Viewer | Pass | No edit controls shown; "View only" explanation appears where a save action would be. |
| J6 | Add person without photo, add reference photo later | Operator | Pass with note | Explanation present; reference sheet is simulated. |
| J7 | Archive, restore; delete, restore from Bin; merge duplicate | Custodian | Pass | Each alert states what is kept. Typed confirmation for delete; merge is a two-step sheet without a typed word. |
| J8 | Correct an Event's place; exclude one pair; confirm the other evidence remains | Custodian / domain | Pass | Connection remains when a note mention still supports it. Operators do not see Correct (matches the product). |
| J9 | World: why are these two connected? → evidence → Event → back | Experienced operator | Pass with note → refined (R2, R3) | Graph was small in its canvas; inspector buttons used first names, wrong for descriptive names such as "Man in grey hood". |
| J10 | World: look for someone with only weaker links | First-time | Pass | Hint explains the hidden count; default strength stays 2. |
| J11 | Safety copy now; restore from a copy | Administrator | Pass | Restore is two steps with a typed word. Simulated. |
| J12 | Create account, temporary password, forced change | Administrator / new user | Pass | Rules visible before typing. |
| J13 | Technician: see technical details, cannot edit identity | Technician | Pass | Section list matches the real role (after correction below). |
| J14 | Session ended in another window; access changed; locked | All | Pass | One action each. |
| J15 | Dark theme across People, Event, World | Visual | Pass | Photos keep contrast; status colours subdued. |

## Review by discipline

- **Product / interaction.** The largest risk is D-SHL-1 (sidebar) because it moves every destination; it is listed first under open decisions and everything else can ship without it. Review workspace has five steps for a single photo; for a one-face photo with no pairs the Relationships step is skipped.
- **Visual.** One type scale, one radius scale, one accent. Density is lower than today on Event pages; a 5-person Event still needs scrolling for its 10 pairs.
- **Accessibility.** Focus is visible; overlays trap and restore focus; graph nodes and lines have names and are reachable by Tab; reduced-motion is respected; similarity is never colour-only (bars + words). Not verified: actual screen-reader behaviour, measured contrast ratios, 200% zoom.
- **Domain / security.** Checked against the invariants: suggestions never write; nothing is saved before Finish; pairs need an explicit decision; evidence types are shown separately and removing one leaves the others; archived nodes are inactive; Bin is restore, not erase; merged record resolves to the surviving person; default strength 2; date required; unknown time shown as unknown; role-hidden controls. Two mismatches with the real product were found by the role sweep and corrected in the prototype: Event corrections had been offered to Operators (real product: Custodian and Administrator only), and Licence/Recognition/Integrity sections had been shown to roles that do not have them.
- **QA.** Edge cases exercised: no-photo person, person with only reference photos, merged person opened by old id, Event with archived participant, Event with excluded pairs, empty search, empty Bin (after restore), Viewer on every route.

## The one refinement pass

| ID | Found in | Change | Verified |
|---|---|---|---|
| R1 | J3 | Face comparison images shrink on short windows so all five face decisions stay visible at 1280×800 | `gallery/after-16-check-1280.jpg` |
| R2 | J9 | World graph scales to use its canvas | `gallery/after-07-world.jpg` |
| R3 | J9 | Inspector buttons read "Open <full name>" | `gallery/after-07b-world-evidence.jpg` |
| R4 | J2 | Pair names wrap instead of truncating in the Relationships step | `gallery/after-02-relationships.jpg` |
| — | Role sweep | Corrections limited to Custodian/Administrator; Settings sections matched to real roles | Smoke test re-run: 211 / 0 |

## Known weaknesses left as they are

1. World at "weaker links shown" with 40+ photo nodes is busy; the product will need a node cap or clustering (handoff, package 8).
2. The Relationships step for 5+ people is long even with Include all.
3. Viewer/Operator having a personal Settings page is a new exposure and needs a decision.
4. Fault-recovery states that need real failures are specified in words only.
5. Nothing here has been tried by an actual operator.
