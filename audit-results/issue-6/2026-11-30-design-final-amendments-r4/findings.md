# R4 — Findings from the production source

Baseline `v2-hardening-followups` @ `868f8046ad26614b6b7ac6c60009eb2f67cd6d75`. Read from source; the first finding was also seen in the running development application. No production file was changed.

## 1. Profile photograph after Reference Only enrollment

**How the displayed photograph is chosen**

- A Person has no stored "profile photo" column. The displayed image is computed on read by `_representative_image` (`src/sentriface/api_payloads.py:1003`):
  1. the face named by `persons.metadata.representative_embedding_id`, if set;
  2. otherwise the first of the Person's stored faces that has a crop;
  3. otherwise the first that has a source image;
  4. otherwise none.
- The Person's faces come from `list_embeddings_for_person` (`storage/sqlite_store.py:726`), oldest first. World nodes use the same rule (`storage/sqlite_helpers.py:1675`).
- `representative_embedding_id` is written only by the operator action "Set as profile photo" (`update_person_preferences`, `sqlite_store.py:6736`; `PeopleView.jsx:1925`), and as a fallback when a removed face is restored or a face is moved or merged in and the target has none.

**What Reference Only enrollment does**

- Confirming a Reference Only photo (`engine.py:395` → `sqlite_store.py:3223`) stores a face for the Person with its source image and crop, records the reference source, and refreshes biometric status. It does not set `representative_embedding_id`.
- For a Person with no earlier face, that new face is the only one, so rule 2 selects it. The photograph appears on the People card, the profile header, the Photos tab and the World node without a separate step.
- For a Person who already has photographs, nothing changes: an explicit choice wins, and otherwise the oldest face stays first. There is no replacement policy.
- Biometric status (`_refresh_source_biometric_status`, `sqlite_helpers.py:433`): a Good or Poor-accepted reference makes the Person `ENROLLED`. A Proof Only reference does not; the Person stays `NO_FACE` and stays in the "No photos" collection (`frontend/src/utils/profileBrowse.js:9`), although the image is still displayed.

**Seen in the running application:** in the r3 chapter `e3-references-check`, current side at 0:26, Halima Yusuf's header shows the new face with "1 PHOTO", "Photos (1)" and "NO SIGHTINGS".

**Prototype (r4):** the r3 prototype added the reference but left the placeholder. It now follows the rule above.

| Check on the r4 prototype (scripted) | Good reference (Halima Yusuf) | Proof Only reference (Bartosz Wrona) |
|---|---|---|
| People card shows the photograph | yes | yes |
| Profile header shows the photograph | yes | yes |
| Photos tab: 1 photo, marked as profile photo | yes | yes |
| "Recognition cannot suggest this person" note | gone | kept |
| Counted under "No photo" | no | yes |
| No Event, sighting or connection created | yes | yes |

## 2. Participant correction: can an unassigned face be assigned?

**No.** The correction authority does not support it.

- `correct_encounter` (`sqlite_store.py:3743`, journal type `encounter.correct`) accepts a participant correction with exactly `action`, `person_id` and `to_person_id`. Any other field is refused ("Unknown participant correction field"). There is no face, box or media identifier.
- **ADD** records the Person as present. It creates no face assignment and no biometric sample.
- **REMOVE** records the Person as no longer present. It refuses to remove the last participant.
- **REASSIGN** moves every face assignment that Person has in the Event to another active Person, and the presence with it.
- The only other face-level operation is `move_face` (`sqlite_store.py:3065`, `identity.face.move`), which moves an already accepted face to another Person and refuses Reference Only faces. A face that was skipped or discarded at review has no stored sample, so there is nothing for either operation to assign.
- Not verified: I read the code path and did not run a correction against the live application for this finding.

**Consequence:** assigning an unassigned face during correction would be a new mutation. Per D-R3-5 it is not proposed.

**Prototype (r4):** the "Is face N in the photo" choice is removed from Correct › Who is in it. Add, remove and reassign remain. An added participant is recorded as "was there but not in the photo" and gets no face box.

**One r3 presentation detail left in place:** after a participant with a face is removed, the prototype outlines that face as "not assigned to anyone in this Event". Production REMOVE changes presence only; how it presents that face afterwards was not checked. This is a display choice for the implementation review, not a mutation.
