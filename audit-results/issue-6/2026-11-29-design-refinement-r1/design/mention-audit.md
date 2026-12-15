# R3 — @Person mention audit

Source of truth: frontend at `868f804` (`EncounterDetailsModal.jsx`, `RecognitionFollowupForm.jsx`, `PeopleView.jsx` Edit Notes and Add-without-photo), the contributor guidance invariants, and the running application with the fictional dataset. Operation IDs refer to `coverage/operation-register.md` (MEN-01 … MEN-12).

## Where mentions exist today, and what each one does

| Context | Who can write | How a mention is made | Stored as | Relationship evidence | World effect |
|---|---|---|---|---|---|
| Event Note (new Event; MEN-01) | `add` | Type `@` and at least three characters, choose from the list | Selected mention IDs on the Event | **None** | **None**. Not attendance |
| Event Note (saved Event; MEN-06) | `destroy`, through Correct Event | "Selected Event Note mentions" in the correction | Same | None | None |
| Sighting Note (MEN-02) | `add` | Same typing rule; list excludes the sighted person and archived people | Selected mention IDs on that sighting | Note-reference evidence between the sighted person and each mentioned person | Yes, as note evidence when that evidence type is selected |
| Person Note (MEN-03) | `add` | Same typing rule; "Selected mentions" chips | Selected mention IDs on the note | Note-reference evidence between the profile owner and each mentioned person | Yes, as above |
| Person notes in "Add person without a photograph" (MEN-04) | `add` | Same | As Person Note for the new person | As Person Note | As Person Note |
| Everything else (MEN-12): search, Event / occasion, Location, names, tags, reasons, account fields | — | Not supported | — | — | — |

## Rules confirmed and how the prototype shows them

| Rule (current behaviour) | Prototype |
|---|---|
| A mention exists only when a person is **chosen from the list**. Typed `@Name` that was not chosen is plain text in every scope (MEN-05) | The text stays plain and a hint under the field says "“@Name” is plain text, not a mention. Choose a person from the list to mention them.". No chip appears, nothing is linked |
| Autocomplete needs `@` plus three characters; it shows name with rank (Event Note) or photo, name, rank and country (Sighting / Person Note); archived people are not offered | Same threshold; one list design with photo, name, rank and country in every scope; archived, Bin and merged-source people are not offered |
| Selected mentions are tracked separately from the note text (MEN-07) | Chips under the field. Deleting the name from the text does not remove the chip; the chip has its own remove control |
| Removing a mention retires only that note's evidence; other evidence for the same pair is unaffected (MEN-06) | Chip remove control ("Remove mention of X") |
| Event Note mentions are not attendance and not evidence | Hint and chip tooltip: "Mentioned — not marked as present, no connection is created"; the Event page lists them under "Mentioned", apart from "People" |
| Sighting / Person Note mentions create note evidence | Stated under the field before saving: "Creates a note connection between A and B" |
| A name with no matching profile can become a profile without a photograph, then be mentioned — Person Note only (MEN-08) | Same offer in the mention list, Person Note only |
| Saved mentions are links to the profile; Events list and profile Events show "Mentioned" (MEN-09) | Chips are links wherever a note is displayed; profile Sightings has Present / Mentioned / Both |
| Note evidence appears in Associations and World with its source note (MEN-10) | Evidence sheet: "Mentioned in a note", with the excerpt and its source |
| Archived: existing mentions remain. Merged: the source resolves to the surviving identity. Deleted: shown historically (MEN-11) | Chip carries the state word (Archived / In the Bin / Merged). Archived and Bin chips open the historical profile for roles that may see it; a merged chip opens the survivor |
| Viewer cannot write notes | Note editors and mention controls are absent for Viewer; mention chips remain readable links |

## What changed and what did not

- Changed: presentation only — one mention list design in all four scopes, visible chips for selected mentions in the Event and Sighting Note editors (today they are visible only in the Person Note editor and in Correct Event), and an explicit "plain text, not a mention" hint.
- Not changed: where mentions are allowed, the typing threshold, who is offered, what each scope stores, and which scopes create evidence.

## Not verified

- The server-side handling of a mention whose target is deleted between selection and saving was read in source, not exercised at runtime.
- Screen-reader announcement of the mention list was not tested.
