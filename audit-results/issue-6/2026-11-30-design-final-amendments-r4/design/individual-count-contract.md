# `individual_count` — implementation contract (r4, adopted)

Status: **adopted by the operator as decision D-R3-1 on 30 Nov 2026; design contract only.** This file supersedes the r3 copy, which is kept unchanged. Nothing in production code, schema or migrations was changed in this pass. The offline prototype follows this contract.

## Operator decision (r3)

- The field "With how many individuals" leaves the operator-facing UI everywhere.
- Its value is set by the application when the review is finally saved.
- Value = the number of **accepted faces in the same photograph**, the person themselves included.
- It is per photograph, not per Event. Excluded, unresolved or merely detected faces do not count.
- Historical values are preserved.

## What exists today (baseline `868f804`)

| Fact | Where |
|---|---|
| `recognition_details.individual_count INTEGER NOT NULL`, one row per accepted face (sighting detail) | `src/sentriface/storage/sqlite_migrations.py` |
| Review finalization writes `detail["individual_count"]` if the client sent one, otherwise `len(participant_ids)` — the count of distinct canonical participants of the **whole Event** | `storage/sqlite_store.py`, review finalization insert |
| Single-face enrollment path writes `int(recognition_detail["individual_count"])` | `storage/sqlite_store.py`, pending-enrollment insert |
| API accepts `individual_count` (`_safe_count`, zero allowed) on person-create and passes it through `_review_detail_payload` | `api_server.py` |
| API returns it in the sighting detail payload | `api_payloads.py` |
| UI asks "With how many individuals" (required, min 0, prefilled 0) | `RecognitionFollowupForm.jsx`, `PeopleView.jsx`; sent by `useRecognizeController.js`, `useQueueController.js`, `usePeopleController.js` |
| The value is stored and returned. No reader was found in World, graph relationships, recurrence, search or filters | source search |

Two consequences of the baseline matter here: operators normally leave the prefilled `0`, and the server fallback counts Event participants rather than faces in the photograph. Neither matches the new meaning.

## Contract

### C1. Definition

For a sighting detail row `d` created from face `f` in source photograph `m` (the registered media item the face was detected in):

`d.individual_count = |{ faces g detected in m : g has a final decision that assigns it to a Person in this finalization }|`

- "Assigns to a Person" means the final decision is an existing Person or a newly created Person, including POOR_ACCEPTED and PROOF_ONLY acceptances. Proof Only is an accepted identity decision; it only restricts later recognition use.
- `f` itself is always counted, so the minimum is 1.
- Faces that were skipped, discarded as unusable, left unresolved, or merely detected are not counted.
- The count is of **faces**, not of distinct canonical people. If two accepted faces in one photograph resolve to the same canonical Person (a reflection, a poster), both faces count. This keeps the value a property of the photograph and independent of later merges. Approved (D-R3-1): values recorded at finalization are preserved and are not rewritten after corrections.

### C2. Where it is computed

- Server-side, inside the existing review-finalization transaction, from the saved operator decisions for that review — never from recognition proposals and never from unsaved UI state.
- Faces are grouped by their own source media (`review_item` / registered media ID). In a multi-photo Event each photograph is counted separately.
- All detail rows written for the same photograph in one finalization receive the same value.
- The write stays in the same transaction and operation-journal entry as the rest of the finalization. No new transaction, table or column is needed.

### C3. API and client

- Clients stop sending `individual_count`. The UI field, its validation and its controller defaults are removed.
- The server ignores a client-supplied `individual_count` on finalization and person-create. For one release it should accept and discard the key so that an older cached client does not fail.
- The response payload keeps `individual_count` for compatibility. The proposed UI does not display it.
- Single-face paths (Check a photo with one face, person-create with an initial observation) use the same rule: count accepted faces in that photograph. A one-face photograph yields 1.

### C4. Attach Media

- New photographs attached to a finalized Event are counted per new photograph at their own finalization.
- Existing rows for photographs already in the Event are not touched.

### C5. Later corrections

The value records what was accepted in the photograph **when it was saved**. It is a provenance fact of that finalization, not a live projection.

| Later operation | Effect on stored `individual_count` |
|---|---|
| Correct identity of a face (A → B) | None. The photograph still has the same number of accepted faces. |
| Remove a participant whose face is in the photograph | The removed face's detail row follows the existing correction rules. Other rows from that photograph are **not** rewritten. |
| Add a participant with no face in the photograph | None. A participant without a face is not a face in the photograph and creates no sighting detail for it. |
| Move a face to another Person, remove/restore a face | None. |
| Merge two Persons | None. Rows keep their raw person reference and value; canonical resolution is unchanged. |
| Archive, delete (tombstone), restore | None. |
| Split/Merge of Encounters (#4, not designed here) | Out of scope. #4 must state its own rule; default: rows keep their stored value because the photograph is unchanged. |

Reason for not rewriting: rewriting sibling rows on every correction would turn a stored fact into an unjournaled derived value, and it would need its own idempotency and failure handling. If a live figure is ever needed it should be derived at read time from current face assignments, not stored. Approved (D-R3-1): values recorded at finalization are preserved and are not rewritten after corrections.

### C6. Reference Only

Reference Only media creates no Event, sighting, relationship or recognition detail. It never has an `individual_count` and never contributes to another photograph's count.

### C7. Historical and ambiguous rows

- No backfill. Existing rows keep their value, including `0` and operator-typed numbers.
- Rows written before the change cannot be told apart from rows written after it by the value alone. If that distinction is needed, use the row's `created_at` against the release that ships the change; do not add a column for it unless a reader appears.
- Rows restored from an older backup keep whatever they contained. Restore must not recompute.
- Legacy rows with no resolvable source media keep their value and are never recomputed.

### C8. Display

- Not shown in forms, Event detail, Person profile, World or exports of the proposed UI.
- If it is shown later, label it "Accepted faces in this photo (when saved)" and never present it as the number of people at the Event.

## Tests the production change needs

1. One photograph, three faces, two accepted and one skipped → both rows store 2.
2. One photograph, one accepted face, two merely detected → 1.
3. Event with two photographs (3 accepted, 1 accepted) → rows store 3 and 1; not 4.
4. Proof Only and poor-quality-accepted faces count.
5. Discarded/unusable and unresolved faces do not count; finalization rules for unresolved faces are unchanged.
6. Client sends `individual_count: 99` → stored value is the computed one.
7. Client omits the key → finalization succeeds.
8. Two accepted faces resolving to one canonical Person → both count.
9. Attach Media → new rows computed per new photograph; pre-existing rows byte-identical.
10. Each correction in C5 → pre-existing rows byte-identical.
11. Migration/upgrade from every supported schema, backup → restore → values unchanged, including `0`.
12. Atomicity: a failure after the detail insert rolls back rows, journal entry and graph evidence together.
13. Reference Only confirm/retire/restore creates no detail row.
14. Frontend: no "With how many individuals" control in Check a photo, Review photos, Attach Media or person-create; forms submit without it.

## Decisions (approved by the operator, D-R3-1)

1. Count accepted **faces** per photograph, including several accepted faces that belong to the same Person.
2. Preserve the value recorded at finalization. Corrections do not rewrite historical values.
3. Keep `individual_count` in API responses for compatibility.

The r3 row about assigning an unassigned face during a participant correction is removed: the correction authority has no such operation (see `../findings.md`, section 2).
