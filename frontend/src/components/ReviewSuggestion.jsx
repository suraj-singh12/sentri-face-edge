import { useState } from "react";
import { Badge, Button, Group, Modal, Text } from "@mantine/core";
import { IconPhoto, IconUser } from "@tabler/icons-react";
import { matchDisplay, mediaUrl, plural } from "../utils.js";

/** Inspecting a candidate changes only the comparison. Acceptance stays with the face workspace. */
export function ReviewSuggestion({ match, candidates = [], people, face, onSelect, onOpenProfile, onGallery }) {
  const [zoom, setZoom] = useState(null);
  const person = people.find(item => item.person_id === match.person_id);
  const image = match.representative_image || person?.representative_image;
  const display = matchDisplay(match);
  const savedProfile = person && !match.draft && !match.draft_created;
  const facts = [person?.metadata?.importance, person?.last_seen_at && `Last seen ${person.last_seen_at.slice(0, 10)}`,
    person?.sighting_count != null && plural(person.sighting_count, "sighting")].filter(Boolean);
  return <section className="review-suggestion" aria-label="Identity suggestion">
    <Group justify="space-between"><Badge color={display.color} variant="light">{display.badge}</Badge><small>{match.manual_selection ? "Your selection" : "Suggestion"}</small></Group>
    <p>{display.guidance}. Compare the faces to check the suggestion.</p>
    {facts.length > 0 && <p>{facts.join(" · ")}</p>}
    <Group gap="xs">
      {savedProfile && <Button size="compact-sm" variant="default" leftSection={<IconUser size={14} />} onClick={() => onOpenProfile(match.person_id)}>Open profile</Button>}
      {image && <Button size="compact-sm" variant="default" leftSection={<IconPhoto size={14} />} onClick={() => setZoom(1)}>Compare photos</Button>}
      {onGallery && savedProfile && <Button size="compact-sm" variant="subtle" onClick={onGallery}>Reference gallery</Button>}
    </Group>
    {candidates.length > 1 && <div className="review-alternatives"><h3>Other possibilities</h3>
      {candidates.map(item => <button type="button" key={item.draft_person_key || item.person_id} className="review-candidate"
        aria-pressed={item.person_id === match.person_id} onClick={() => onSelect(item)}>
        {item.representative_image && <img src={mediaUrl(item.representative_image)} alt="" />}
        <strong>{item.name}</strong><span>{matchDisplay(item).badge}</span>
      </button>)}
    </div>}
    <Modal opened={zoom !== null} centered title="Compare photos" size={820} onClose={() => setZoom(null)}
      classNames={{ overlay: "review-sheet-overlay", content: "review-sheet" }}>
      <Text size="sm" c="dimmed" mb="sm">This face beside {match.name}’s profile photo. Zoom applies to both.</Text>
      <Group gap="xs"><Button variant="default" size="compact-sm" disabled={zoom >= 3} onClick={() => setZoom(value => Math.min(3, value + .5))}>Zoom in</Button>
        <Button variant="default" size="compact-sm" disabled={zoom <= 1} onClick={() => setZoom(value => Math.max(1, value - .5))}>Zoom out</Button>
        <Button variant="default" size="compact-sm" onClick={() => setZoom(1)}>Fit</Button>
        <Text size="xs" role="status">{(zoom ?? 1) * 100}%</Text></Group>
      <div className="review-zoom-pair" style={{ "--review-zoom": zoom ?? 1 }}>
        <figure><div>{face}</div><figcaption>This face</figcaption></figure>
        <figure><div><img src={mediaUrl(image)} alt={match.name} /></div><figcaption>{match.name}</figcaption></figure>
      </div>
      <Group justify="flex-end"><Button onClick={() => setZoom(null)}>Done</Button></Group>
    </Modal>
  </section>;
}
