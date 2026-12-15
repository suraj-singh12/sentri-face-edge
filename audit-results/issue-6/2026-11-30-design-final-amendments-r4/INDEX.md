# Issue #6 — Final prototype amendments (r4)

**DESIGN EVIDENCE ONLY — DO NOT MERGE.** No production code, schema, generated asset, merge or release change. The first package, r1, r2 and r3 are unchanged.

| Part | File |
|---|---|
| Final offline prototype | `prototype/index.html` (opens from disk; everything is simulated) |
| Final decision register | [design/decisions-r4.md](design/decisions-r4.md) |
| Findings: reference enrollment and profile photograph; participant face-assignment authority | [findings.md](findings.md) |
| `individual_count` contract as adopted | [design/individual-count-contract.md](design/individual-count-contract.md) |

Videos, registers, closure checklist and limitations: see the r3 package, `../2026-11-30-design-refinement-r3-final/INDEX.md`. No new recording was made for r4, so the r3 chapters still show the earlier wording ("Watch", "Setting"), the Support diagnostics section, the face-assignment choice and the missing profile photograph.

## Checks run on the r4 prototype

- `node --check` on the six JavaScript files: pass.
- Route smoke script: 211 routes, 0 errors.
- Scripted checks of the amendments: Support diagnostics and the four removed items absent for Administrator and Technician; Reference Only enrollment for both people without a photograph (table in `findings.md`); no face-assignment control in Correct › Who is in it.
- Not re-run: the responsive matrix and the consistency measurements from r3.
