# R2 — Check a photo and Review photos: which should ask for the Event first?

**Decision proposed (D-CHK-6, needs your approval):** Check a photo becomes *results-first*. Review photos stays *context-first*. No field, rule or permission changes; only the moment at which Check a photo asks for Event details.

## What the product does today

Established from source and confirmed in the running application.

| | Check a photo | Review photos |
|---|---|---|
| Purpose stated in the feature map | One photograph: detect, assess, rank candidates, decide, save | Many photographs: group into Events, decide, save |
| When Event details are asked | Immediately after detection, **before any result can be read**. `RecognizeView.jsx` line 225 opens the dialog whenever faces exist and no Event details are confirmed | After grouping, before the faces of each group |
| Who sees the dialog | **Every role**, including Viewer and Technician, who can never save. Confirmed at runtime as Viewer `priya.nair`: see `current-viewer-blocked-by-event-details.png` | Only roles with `add` (the tab is hidden otherwise) |
| Cancel in the dialog | Discards the photograph | Returns to the queue; the draft is kept |
| Draft persistence | The recognition draft is kept for `add` roles and resumes after sign-out | The session is kept and resumes |
| Finalisation | "Complete Review" — one atomic write | "Complete Review" per group — one atomic write |

The consequence for the quick question *"is this person already known?"*: the operator must type an occasion and a location (both required) before seeing anything. A Viewer must invent them, because nothing they type can be saved.

## Options compared

**A — Context-first for both (today).**
**B — Results-first for Check a photo; context-first for Review photos (proposed).**
**C — Results-first for both.**
**D — Two separate tools: a read-only "Look up" and a saving "Check a photo".**

| Criterion | A | B | C | D |
|---|---|---|---|---|
| Single-photo lookup: steps before a result | Upload, 3 required fields, Confirm | Upload | Upload | Upload |
| Viewer / Technician can look up without inventing data | No | Yes | Yes | Yes |
| Batch review: every photo of a group shares one Event entered once | Yes | Yes | No — faces are decided before the group has a date or place; grouping by Event loses its anchor | Yes |
| Operator knows the Event context while judging identity | Yes | Check: shown as soon as saving starts; the photo itself is the context | Weak for batches | Yes |
| Interruption and resume | Draft keeps Event + decisions | Draft keeps the photo and results from upload; Event details and decisions are added as they are made | Same as B | Lookup has no draft; saving does |
| Unknown identity (no match) | Form first, then "no match" | "Nobody close enough" immediately, then choose New person | Same as B | Same as B, but the operator must restart in the other tool to save |
| Choosing a different existing person | After the form | Before saving; picker available at once | Same as B | Same as B |
| Event creation | Always, even for a lookup that is then cleared | Only when the operator chooses to save | Same as B | Only in the saving tool |
| Role-dependent capability | Same screen, buttons disabled | Same screen; the save path is absent for roles without `add`, with a "View only" line | Same as B | Two tools to explain |
| Safe finalisation (all faces decided, atomic write) | Yes | Yes — "Save Event" needs complete Event details **and** a decision for every face | Yes | Yes |
| Risk: saving with missing Event details | None | None — same validation, checked before the same atomic write | None | None |
| Risk: identity judged without context | Low | Low for one photograph; the Event form is one click away and decisions can be changed until saved | Higher for batches | Low |
| Accidental loss of typed work | Cancel in the dialog discards the photo | Nothing typed can be lost before saving starts; afterwards Discard is confirmed | Same as B | — |
| Things to learn | One pattern | Two sequences, each matching its purpose; the face-decision panel is identical in both | One pattern | Two tools |

## Why B

1. **The two tools answer different questions.** Check a photo answers "who is this?". Review photos answers "record what happened in these photographs". The first question has no Event until the operator decides the answer is worth recording. The second cannot be organised without one.
2. **It removes work that can never be used.** A Viewer today must complete a form whose content is discarded. Under B they see results and a plain "View only" line.
3. **Nothing about saving changes.** The same Event fields, the same per-face fields, the same rule that every face needs a decision, the same single atomic "save". Recognition results remain proposals; nothing is written until the operator saves.
4. **C harms batch review.** Review photos groups photographs by Event; entering the Event first lets every face in the group inherit it, exactly as today.
5. **D adds a tool without adding ability.** B gives the lookup for free inside Check a photo.

## The proposed Check a photo sequence

1. **Add a photograph.** Faces are found and numbered.
2. **Read the results.** For each face: the suggestion (or "Nobody close enough"), a side-by-side comparison, who they are (rank, country, tag, last seen), and "Open profile". Other people can be browsed. This is the end of the task for a lookup — "Check another photo" starts again; nothing is saved and nothing needs discarding.
3. **Choose to save** (roles with `add` only): "Save as an Event…". The panel now asks for the Event details — the same fields as today — and each face asks for its decision and sighting details.
4. **Decide every face.** Yes, this is X · Someone else · New person · Decide later · Not a usable face. Low-quality faces ask the proof-only question.
5. **Save Event.** Enabled when Event details are complete and every face is decided; a summary states what will be written. One atomic write, as today.

Interruption: from step 3 onwards the draft appears in Review photos under "Unfinished", as today. Before step 3 there is nothing to resume except the photograph itself, which is kept until the operator checks another or signs out — the same as the current recognition draft.

## Review photos (unchanged order)

Photos → Events (one or several) → Event details → Faces → Relationships → Finish. The face panel is the same component as in Check a photo, so the two flows differ only where their purpose differs.

## What this is and is not

- A sequence change in one flow. It needs your approval because it alters when required information is requested.
- Not a field change: see the field register, F1 and F2.
- Not a permission change: saving still requires `add`.
- Evidence type: source reading, runtime confirmation of today's behaviour, and structured comparison. **No human usability test was run.** A short test with operators would be the right way to confirm B before implementation.
