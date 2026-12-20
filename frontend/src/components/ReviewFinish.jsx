import { useState } from "react";
import { ActionIcon, Alert, Button, Group, Menu, Stack, Text, Title } from "@mantine/core";
import { IconCalendarEvent, IconDots, IconInfoCircle } from "@tabler/icons-react";
import { ReviewPhoto } from "./ReviewPhoto.jsx";
import { ReviewSteps } from "./ReviewSteps.jsx";
import { eventContextLabel, formatEventWhen } from "../utils.js";
import { REFERENCE_QUALITY_LABELS } from "../utils/operatorLanguage.js";
import { faceLabel, faceRef, Portrait } from "./ReviewFaces.jsx";

const pairKey = (pair) => JSON.stringify([pair.first_ref, pair.second_ref]);

export function ReviewFinish({ review, people, steps, onDecide, onComplete, onBack, onDiscard }) {
  const [checkedRevision, setCheckedRevision] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const candidates = review.relation_candidates;
  const decisions = new Map(review.relations.map(item => [pairKey(item), item]));
  const resolved = candidates.filter(item => decisions.get(pairKey(item))?.support === item.support);
  const ready = resolved.length === candidates.length && resolved.length === decisions.size;
  const summary = ready && (!candidates.length || checkedRevision === review.revision);
  const event = review.event_details;
  const run = async (action) => {
    setBusy(true);
    setError("");
    try { await action(); }
    catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  };
  const decide = (pairs, disposition) => run(async () => {
    for (const pair of pairs) {
      const saved = decisions.get(pairKey(pair));
      if (saved?.disposition !== disposition || saved.support !== pair.support) await onDecide(pair.first_ref, pair.second_ref, disposition);
    }
  });
  const peopleById = new Map(people.map(person => [person.person_id, person.name]));
  const existing = new Set();
  const created = new Map();
  for (const face of review.faces) {
    if (face.decision === "ACCEPT_EXISTING_PERSON") existing.add(face.person_id);
    if (face.decision === "ACCEPT_NEW_PERSON") created.set(face.new_person_key || face.face_id, face.new_person_name);
  }
  const accepted = review.faces.filter(face => face.decision?.startsWith("ACCEPT_")).length;
  const excluded = review.faces.filter(face => face.decision === "EXCLUDE").length;
  const images = new Map(people.map(p => ["person:" + p.person_id, p.representative_image]));
  const participants = new Map();
  for (const face of review.faces.filter(f => f.decision?.startsWith("ACCEPT_"))) {
    const ref = faceRef(face);
    participants.set(ref, face);
    if (!images.get(ref)) images.set(ref, face.crop_path);
  }
  const included = resolved.filter(p => decisions.get(pairKey(p)).disposition === "INCLUDE").length;
  const pairNames = pair => <div className="review-pair-people">
    <Portrait path={images.get(pair.first_ref)} /><Text size="sm" fw={600}>{pair.first_name}</Text>
    <span aria-hidden="true">↔</span><Portrait path={images.get(pair.second_ref)} /><Text size="sm" fw={600}>{pair.second_name}</Text>
  </div>;
  return <Stack gap="sm" aria-busy={busy} className="review-finish">
    <ReviewSteps labels={steps} current={steps.length - (summary ? 1 : 2)} detail={{ Faces: "all decided", Relationships: !candidates.length ? "none" : ready ? "all confirmed" : (candidates.length - resolved.length) + " to confirm" }}>
      {onDiscard && <Menu position="bottom-end" withinPortal>
        <Menu.Target><ActionIcon variant="subtle" color="gray" aria-label="More review actions" disabled={busy}><IconDots size={18} /></ActionIcon></Menu.Target>
        <Menu.Dropdown><Menu.Item color="red" onClick={onDiscard}>{review.target_observation_id ? "Cancel attachment" : "Discard Event"}</Menu.Item></Menu.Dropdown>
      </Menu>}
    </ReviewSteps>
    <div className="review-finish-work">
      <ReviewPhoto review={review} people={people} annotations={!summary} disabled={busy || !onBack} onFace={face => run(() => onBack(face.face_id))} />
      <div className="review-finish-panel"><div className="review-inspector-body">
      {error && <Alert color="red" role="alert">{error}</Alert>}
    {review.target_observation_id && <Text fw={700}>Attaching media to {[event.event_occasion || "the selected Event", event.date, event.place_seen].filter(Boolean).join(" · ")}</Text>}
    <Title order={2} size="h3">{summary ? "Check and finish" : "Were these people together?"}</Title>
    {summary ? <>
      <Text size="sm" c="dimmed">Finishing saves this Event, its People and the relationships you included.</Text>
      <section className="review-event-card">
      <Title order={3} size="h4"><IconCalendarEvent size={18} aria-hidden="true" /> {event.event_occasion || "Event"}</Title>
      <Text>{[formatEventWhen({ ...event, start_time: event.time }), event.place_seen, eventContextLabel(event.event_context)].filter(Boolean).join(" · ")}</Text>
      {event.event_notes && <Text>{event.event_notes}</Text>}
      {event.event_mentioned_person_ids?.length > 0 && <Text>Event mentions · {event.event_mentioned_person_ids.map(id => peopleById.get(id) || id).join(", ")}</Text>}
      <div className="review-chips">{Array.from(participants, ([ref, face]) => <span className="review-chip" key={ref}><Portrait path={images.get(ref)} />
        {faceLabel(face, people)}{ref.startsWith("draft:") && <strong>New</strong>}</span>)}</div></section>
      <dl className="review-totals"><div><dt>People already on file</dt><dd>{existing.size}</dd></div>
        <div><dt>New People</dt><dd>{created.size}</dd></div><div><dt>Relationships included</dt><dd>{included} of {candidates.length}</dd></div></dl>
      <Text>{accepted} accepted · {excluded} excluded</Text>
      <details><summary>Face decisions</summary>{review.faces.map((face, index) => <Text key={face.face_id} size="sm">Face {index + 1} · {face.decision === "EXCLUDE" ? "Excluded" : face.new_person_name || peopleById.get(face.person_id) || face.person_id}
        {Object.hasOwn(REFERENCE_QUALITY_LABELS, face.recognition_detail?.embedding_state)
          ? ` · ${REFERENCE_QUALITY_LABELS[face.recognition_detail.embedding_state]}` : ""}</Text>)}</details>
      {candidates.map(pair => <Group justify="space-between" key={pairKey(pair)}>{pairNames(pair)}<Text size="sm">{decisions.get(pairKey(pair)).disposition === "INCLUDE" ? "Included" : "Excluded"}</Text></Group>)}
      {!candidates.length && <Text>No new relationship pairs.</Text>}
    </> : <>
      <Text className="review-lead">They appear in the same Event. Include a pair if they were genuinely together. Included pairs become “seen together” evidence in World.</Text>
      <div className="review-bulk"><Button variant="default" size="compact-sm" disabled={busy} onClick={() => decide(candidates, "INCLUDE")}>Include all pairs</Button>
        <Button variant="default" size="compact-sm" disabled={busy} onClick={() => decide(candidates, "EXCLUDE")}>Exclude all pairs</Button>
        <span>{resolved.length} of {candidates.length} confirmed</span></div>
      <div className="review-pair-list">{candidates.map(pair => <div className="review-pair-line" key={pairKey(pair)}>
        <div>{pairNames(pair)}<small>{pair.support === "SHARED_FRAME" ? "Shared frame" : "Same Event only"}</small></div>
        <div className="review-segment" role="group" aria-label={`Relationship between ${pair.first_name} and ${pair.second_name}`}>
          {["INCLUDE", "EXCLUDE"].map(value => <button key={value} type="button" disabled={busy} aria-pressed={decisions.get(pairKey(pair))?.disposition === value} onClick={() => decide([pair], value)}>{value === "INCLUDE" ? "Include" : "Exclude"}</button>)}
        </div></div>)}</div>
      {event.event_context === "public" && <div className="review-context"><IconInfoCircle size={17} /><span>This Event is marked Public / group. Sharing a crowded frame is weak evidence. Exclude pairs you are unsure about.</span></div>}
    </>}
    </div>
    <Group justify="space-between" className="review-footer">
      {summary && candidates.length > 0 ? <Button variant="default" disabled={busy} onClick={() => setCheckedRevision(null)}>Back to relationships</Button> : onBack && <Button variant="default" disabled={busy} onClick={() => run(() => onBack())}>Back to faces</Button>}
      {summary ? <Button disabled={busy} onClick={() => run(onComplete)}>Complete Review</Button> : <Button disabled={busy || !ready} onClick={() => setCheckedRevision(review.revision)}>Check and finish</Button>}
    </Group></div></div>
  </Stack>;
}
