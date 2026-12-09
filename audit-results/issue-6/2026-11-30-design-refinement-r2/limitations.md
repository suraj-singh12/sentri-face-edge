# R2 — Remaining limitations

1. **No human usability testing.** All recordings are scripted. Validation is my own review plus scripted checks.
2. **Three operations are not recorded:** CHK-08 (possible existing profile for a proof-only face), CHK-16 as one flow (its two halves are recorded separately), REF-05 (resume a staged reference draft).
3. **Seven operations are recorded on the proposed side only**, because the current state could not be reached in the development runtime: ONB-02, ONB-04, AUT-06, AUT-07, EVT-11, REV-17 (current side stayed Operator), MEN-11. The proposed side of these is a simulation driven from the Prototype menu.
4. **"Both sides recorded" means both sides were operated for that step, not that every nested control was exercised.** Known partial steps:
   - d4 World: on the current side the Patterns list had no measured patterns and one proof "Events" tab could not be clicked; pagination "Next" was absent on both sides with this dataset. Nested Connections drilldowns are therefore shown, not exhaustively traversed.
   - d5 Events: Attach Media was discarded on the current side; completion is in d8. Retry of a failed attachment was not reproduced on either side; the current panel text is quoted in decisions-r2 section C.
   - d6: "Use this window" did not appear on the current side; signing in again took the session over directly. AUT-05 on the proposed side is simulated.
   - d3: the stale review is simulated on the proposed side.
   - d8: toast drag and reset are shown on the proposed side only; the current behaviour is taken from source (coverage/source-facts.md).
   - WLD-16 is recorded in the Person Graph, not in World Explore.
5. **Settings was not re-recorded in r2.** Unchanged operations rely on r1 `c6-settings`, whose right side shows r1 wording. The r2 wording is in the prototype and in coverage/settings-strings.md. Activity log search, level filter and paging are in the prototype and were recorded in r1 only.
6. **The prototype is a simulation.** Recognition, saving, safety copies, licences and model checks are simulated. Nothing is persisted except sidebar state, theme and message position.
7. **Not evaluated:** recognition quality, Windows, a licensed production build, real fault injection, screen readers, graphs larger than the demonstration dataset.
8. **Not a Figcraft file.** The repository charter asks for an editable Figcraft-first proposal; this package is an HTML prototype.
9. **The demonstration database changed during recording** (one photo moved, one Event gained two photos, a person without a photo was created through a mention, one note edited). It is a disposable synthetic database.
10. **A labelling error is baked into d8:** the last banner reads SHL-02; the operation is SHL-03.
