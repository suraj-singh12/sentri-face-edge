import { useState } from "react";
import { Alert, Button, Card, Group, Stack, Text, Title } from "@mantine/core";
import { ReviewSteps } from "./ReviewSteps.jsx";
import { eventContextLabel, formatEventWhen } from "../utils.js";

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
    for (const pair of pairs) await onDecide(pair.first_ref, pair.second_ref, disposition);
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
  return <Stack gap="md" aria-busy={busy}>
    <ReviewSteps labels={steps} current={steps.length - (summary ? 1 : 2)} />
    {error && <Alert color="red" role="alert">{error}</Alert>}
    {review.target_observation_id && <Text fw={700}>Attaching media to {[event.event_occasion || "the selected Event", event.date, event.place_seen].filter(Boolean).join(" · ")}</Text>}
    <Title order={2} size="h3">{summary ? "Check and finish" : "Review Relations"}</Title>
    {summary ? <Card withBorder>
      <Title order={3} size="h4">{event.event_occasion || "Event"}</Title>
      <Text>{[formatEventWhen({ ...event, start_time: event.time }), event.place_seen, eventContextLabel(event.event_context)].filter(Boolean).join(" · ")}</Text>
      {event.event_notes && <Text>{event.event_notes}</Text>}
      {event.event_mentioned_person_ids?.length > 0 && <Text>Event mentions · {event.event_mentioned_person_ids.map(id => peopleById.get(id) || id).join(", ")}</Text>}
      <Text>Existing People · {Array.from(existing, id => peopleById.get(id) || id).join(", ") || "None"}</Text>
      <Text>New People · {Array.from(created.values()).join(", ") || "None"}</Text>
      <Text>{accepted} accepted · {excluded} excluded</Text>
      <details><summary>Face decisions</summary>{review.faces.map((face, index) => <Text key={face.face_id} size="sm">Face {index + 1} · {face.decision === "EXCLUDE" ? "Excluded" : face.new_person_name || peopleById.get(face.person_id) || face.person_id}
        {face.recognition_detail?.embedding_state ? ` · ${face.recognition_detail.embedding_state}` : ""}</Text>)}</details>
      {candidates.map(pair => <Text key={pairKey(pair)}>{pair.first_name} ↔ {pair.second_name} · {decisions.get(pairKey(pair)).disposition === "INCLUDE" ? "Included" : "Excluded"}</Text>)}
      {!candidates.length && <Text>No new relationship pairs.</Text>}
      <Text mt="sm" size="sm" c="dimmed">Completing this review saves the staged changes for this Event together.</Text>
    </Card> : <>
      <Text>{resolved.length} of {candidates.length} pairs decided. Choose which confirmed participant pairs this Event supports.</Text>
      <Text size="sm" c="dimmed">At a public or group Event, appearing together may be incidental. Exclude a pair when the Event does not support a connection.</Text>
      {candidates.length > 1 && <Group><Button variant="light" disabled={busy} onClick={() => decide(candidates, "INCLUDE")}>Include all pairs</Button><Button variant="light" disabled={busy} onClick={() => decide(candidates, "EXCLUDE")}>Exclude all pairs</Button></Group>}
      {candidates.map(pair => <Card withBorder key={pairKey(pair)}><Group justify="space-between">
        <div><Text fw={700}>{pair.first_name} ↔ {pair.second_name}</Text><Text size="xs">{pair.support === "SHARED_FRAME" ? "Shared frame" : "Same Event only"}</Text></div>
        <Group>{["INCLUDE", "EXCLUDE"].map(value => <Button key={value} disabled={busy} aria-pressed={decisions.get(pairKey(pair))?.disposition === value} variant={decisions.get(pairKey(pair))?.disposition === value ? "filled" : "outline"} onClick={() => decide([pair], value)}>{value === "INCLUDE" ? "Include" : "Exclude"}</Button>)}</Group>
      </Group></Card>)}
    </>}
    <Group justify="flex-end">
      {onDiscard && <Button variant="light" color="red" disabled={busy} onClick={onDiscard}>Discard Event</Button>}
      {summary && candidates.length > 0 ? <Button variant="default" disabled={busy} onClick={() => setCheckedRevision(null)}>Back to relationships</Button> : onBack && <Button variant="default" disabled={busy} onClick={() => run(onBack)}>Back to faces</Button>}
      {summary ? <Button disabled={busy} onClick={() => run(onComplete)}>Complete Review</Button> : <Button disabled={busy || !ready} onClick={() => setCheckedRevision(review.revision)}>Check and finish</Button>}
    </Group>
  </Stack>;
}
