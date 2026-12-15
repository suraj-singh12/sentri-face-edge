import { Button, Group } from "@mantine/core";
import { IconCheck } from "@tabler/icons-react";
import { Portrait } from "./ReviewFaces.jsx";

export function ReviewReceipt({ completion, people, onOpen, onOpenProfile, onContinue, continueLabel }) {
  const participants = new Map(people.map(person => [person.person_id, person]));
  const ids = completion.participantIds;
  return <section className="review-receipt" aria-label="Saved Event">
    <div className="review-receipt-mark" aria-hidden="true"><IconCheck size={26} /></div>
    <div role="status"><h2>Review finished and saved</h2>
    <p>“{completion.title}” was saved with {ids.length} {ids.length === 1 ? "person" : "people"} recorded.</p></div>
    <Group justify="center"><Button onClick={() => onOpen(completion.observationId)}>Open the Event</Button>
      <Button variant="default" onClick={onContinue}>{continueLabel}</Button></Group>
    <div className="review-chips">{ids.map(id => {
      const person = participants.get(id);
      return <button type="button" className="review-chip" key={id} disabled={!person} onClick={() => onOpenProfile(id)}><Portrait path={person?.representative_image} />{person?.name || "Person unavailable"}</button>;
    })}</div>
  </section>;
}
