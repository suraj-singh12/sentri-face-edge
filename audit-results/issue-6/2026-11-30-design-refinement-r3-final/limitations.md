# R3 — Remaining limitations

1. **No human usability testing.** Every recording is scripted. Validation is my own review plus scripted checks.
2. **The prototype is a simulation.** Recognition, saving, licence activation, folder browsing, safety copies and model checks are simulated. It persists only sidebar state, theme and message position.
3. **Eight operations are recorded on the proposed side only**, because the current state needs a build or fault the development runtime does not provide: ONB-02, ONB-04, AUT-06, AUT-07, EVT-11, REV-17, MEN-11 (from r2) and CHK-08 (r3). The current behaviour is taken from source; no runtime evidence is claimed. List and reasons: `coverage/operation-register-r3.md` section C.
4. **Simulated steps inside otherwise two-sided chapters:** licence activation (e1), safety-copy folder browsing (e1), collapsed sidebar (e1, no current equivalent), adding a participant with a face, changing a face's person and window sizes (e2), stale Attach Media retry (e5), the measured pattern (e4; the current application returned none for this dataset).
5. **Attach Media on the current side** was exercised on the leftover draft panel described in `defects-observed.md`, not on a freshly failed attachment. A failed preparation could not be produced without fault injection.
6. **World pagination** was traversed on the Connections people list only, forward and back. Other paged lists were not paged through.
7. **Archived people in World Explore** are verified by a scripted check and a screenshot, not by a new recording. The existing recording (r2 d8 0:49) is in the Person Graph.
8. **Toast drag and reset** remain filmed on the proposed side only (r2 d8); the current behaviour is from source. r3 added the dialog-layering step on both sides.
9. **The consistency pass was measured, not exhaustive.** Button, field and heading sizes were measured on 16 screens and found uniform; dialogs and less common states were reviewed by eye in the recordings only.
10. **Not evaluated:** recognition quality, Windows, a licensed production build, real fault injection, screen readers, graphs larger than the demonstration dataset.
11. **Not a Figcraft file.** The repository charter asks for an editable Figcraft-first proposal; this package is an HTML prototype.
12. **The demonstration database changed again during r3 recording:** two people without a photo each gained one Reference Only photo, and the leftover Attach Media draft was cancelled. It is a disposable synthetic database.
13. **Earlier recordings are not regenerated.** Where r3 changed a screen, the earlier right-hand side is out of date; `video/INDEX.md` lists what is superseded. The r2 `d8` banner error (SHL-02 for SHL-03) remains.

Decisions still needed: `design/decisions-r3.md` section B.
