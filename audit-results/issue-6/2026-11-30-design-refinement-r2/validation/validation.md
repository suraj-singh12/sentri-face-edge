# R2 — Validation

What was run, and what it does and does not show.

| Check | Result | What it shows |
|---|---|---|
| `node --check` on all prototype scripts | Pass | Syntax only |
| Prototype smoke: every route × role × theme, clicking through primary controls | 211 states visited, 0 page errors | The prototype does not throw; not that each flow is correct |
| Responsive matrix: 10 views at 900, 1100, 1280, 1440, 1920, 2560 px; dark at 1280 and 1920 | 0 horizontal-overflow or clipped-control issues | Layout holds; screenshots in `../responsive/` |
| World measurements at 1280 px | Rail 264 px, canvas 784 px, inspector 320 px after selection; Escape closes inspector and proof drawer | Canvas priority |
| First-launch path in the prototype | Completes; 0 page errors | — |
| Side-by-side chapters d1–d8 | Each finished with 0 script failures | Both sides could be driven through the scripted steps. Absent or state-dependent controls are listed in `../limitations.md` |
| Fresh current instance (empty data directory) | Owner account, safety copy, recovery code, password change, temporary password, session takeover observed | Current first-launch behaviour for d6 |

Not done: human usability testing; accessibility testing with assistive technology; any test of production code (none was changed).

Errors found in my own earlier work during this pass and corrected: r1 prototype kept the person signed in after a password change; r1 register overstated the first-launch gates in the prototype; r1 said the bell did not exist in the product, then that it did — the source (`SentriFaceApp.jsx` 83–150) is now quoted; the prototype showed Review photos to roles without `add`. Similar errors may remain where a state was not recorded.
