import { useState } from "react";
import { Alert, Button, Card, Group, Stack, Text, Title } from "@mantine/core";
import { ReviewSteps } from "./ReviewSteps.jsx";
import { eventContextLabel, formatEventWhen, mediaUrl } from "../utils.js";
import { faceLabel, faceRef, Portrait } from "./ReviewFaces.jsx";

const pairKey = (pair) => JSON.stringify([pair.first_ref, pair.second_ref]);

export function ReviewFinish({ review, people, steps, onDecide, onComplete, onBack, onDiscard }) {
  const [checkedRevision, setCheckedRevision] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [photoIndex, setPhotoIndex] = useState(0);
  const [failedPath, setFailedPath] = useState(null);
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
  const photos = review.media.length ? review.media.map(m => m.media_path) : [...new Set(review.faces.map(f => f.source_image).filter(Boolean))];
  const photo = photos[photoIndex];
  const included = resolved.filter(p => decisions.get(pairKey(p)).disposition === "INCLUDE").length;
  const pairNames = pair => <div className="review-pair-people">
    <Portrait path={images.get(pair.first_ref)} /><Text size="sm" fw={600}>{pair.first_name}</Text>
    <span aria-hidden="true">↔</span><Portrait path={images.get(pair.second_ref)} /><Text size="sm" fw={600}>{pair.second_name}</Text>
  </div>;
  return <Stack gap="sm" aria-busy={busy} className="review-finish">
    <ReviewSteps labels={steps} current={steps.length - (summary ? 1 : 2)} />
    {error && <Alert color="red" role="alert">{error}</Alert>}
    <div className="review-finish-work">
    <div className="review-evidence">
      <figure>{photo && failedPath !== photo ? <img src={mediaUrl(photo)} alt="Photograph being reviewed" onError={() => setFailedPath(photo)} /> : <Text c="dimmed">Photograph unavailable</Text>}</figure>
      <div className="review-evidence-strip" aria-label="Faces in this Event">{review.faces.map((f, i) => <button type="button" key={f.face_id} title={`Face ${i+1} · ${faceLabel(f, people)}`}
        onClick={() => setPhotoIndex(Math.max(0, photos.indexOf(f.source_image)))}><Portrait path={f.crop_path} label={`Face ${i+1}`} /></button>)}<Text size="xs">{review.identity_resolved} of {review.identity_total} decided</Text></div>
    </div><Stack gap="sm" className="review-finish-panel">
    {review.target_observation_id && <Text fw={700}>Attaching media to {[event.event_occasion || "the selected Event", event.date, event.place_seen].filter(Boolean).join(" · ")}</Text>}
    <Title order={2} size="h3">{summary ? "Check and finish" : "Review Relations"}</Title>
    {summary ? <>
      <Text size="sm" c="dimmed">Completing this review saves the staged changes for this Event together.</Text>
      <Card withBorder>
      <Title order={3} size="h4">{event.event_occasion || "Event"}</Title>
      <Text>{[formatEventWhen({ ...event, start_time: event.time }), event.place_seen, eventContextLabel(event.event_context)].filter(Boolean).join(" · ")}</Text>
      {event.event_notes && <Text>{event.event_notes}</Text>}
      {event.event_mentioned_person_ids?.length > 0 && <Text>Event mentions · {event.event_mentioned_person_ids.map(id => peopleById.get(id) || id).join(", ")}</Text>}
      <div className="review-chips">{Array.from(participants, ([ref, face]) => <span className="review-chip" key={ref}><Portrait path={images.get(ref)} />
        {faceLabel(face, people)}{ref.startsWith("draft:") && <strong>New</strong>}</span>)}</div></Card>
      <dl className="review-totals"><div><dt>People already on file</dt><dd>{existing.size}</dd></div>
        <div><dt>New People</dt><dd>{created.size}</dd></div><div><dt>Relationships included</dt><dd>{included} of {candidates.length}</dd></div></dl>
      <Text>{accepted} accepted · {excluded} excluded</Text>
      <details><summary>Face decisions</summary>{review.faces.map((face, index) => <Text key={face.face_id} size="sm">Face {index + 1} · {face.decision === "EXCLUDE" ? "Excluded" : face.new_person_name || peopleById.get(face.person_id) || face.person_id}
        {face.recognition_detail?.embedding_state ? ` · ${face.recognition_detail.embedding_state}` : ""}</Text>)}</details>
      {candidates.map(pair => <Group justify="space-between" key={pairKey(pair)}>{pairNames(pair)}<Text size="sm">{decisions.get(pairKey(pair)).disposition === "INCLUDE" ? "Included" : "Excluded"}</Text></Group>)}
      {!candidates.length && <Text>No new relationship pairs.</Text>}
    </> : <>
      <Text>{resolved.length} of {candidates.length} pairs decided. Choose which confirmed participant pairs this Event supports.</Text>
      {event.event_context === "public" && <Alert color="blue">This is a Public / group Event. Sharing a crowded frame may be incidental. Exclude pairs the Event does not support.</Alert>}
      {candidates.length > 1 && <Group><Button variant="light" disabled={busy} onClick={() => decide(candidates, "INCLUDE")}>Include all pairs</Button><Button variant="light" disabled={busy} onClick={() => decide(candidates, "EXCLUDE")}>Exclude all pairs</Button></Group>}
      {candidates.map(pair => <Card withBorder key={pairKey(pair)}><Group justify="space-between">
        <div>{pairNames(pair)}<Text size="xs" c="dimmed">{pair.support === "SHARED_FRAME" ? "Shared frame" : "Same Event only"}</Text></div>
        <Group>{["INCLUDE", "EXCLUDE"].map(value => <Button key={value} disabled={busy} aria-pressed={decisions.get(pairKey(pair))?.disposition === value} variant={decisions.get(pairKey(pair))?.disposition === value ? "filled" : "outline"} onClick={() => decide([pair], value)}>{value === "INCLUDE" ? "Include" : "Exclude"}</Button>)}</Group>
      </Group></Card>)}
    </>}
    <Group justify="space-between" className="review-footer">
      {onDiscard && <Button variant="light" color="red" disabled={busy} onClick={onDiscard}>Discard Event</Button>}
      {summary && candidates.length > 0 ? <Button variant="default" disabled={busy} onClick={() => setCheckedRevision(null)}>Back to relationships</Button> : onBack && <Button variant="default" disabled={busy} onClick={() => run(onBack)}>Back to faces</Button>}
      {summary ? <Button disabled={busy} onClick={() => run(onComplete)}>Complete Review</Button> : <Button disabled={busy || !ready} onClick={() => setCheckedRevision(review.revision)}>Check and finish</Button>}
    </Group></Stack></div>
  </Stack>;
}
