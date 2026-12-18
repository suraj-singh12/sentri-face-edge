import { useState } from "react";
import { Button, Group, Modal, Text } from "@mantine/core";
import { IconPhoto, IconUser } from "@tabler/icons-react";
import { formatSimilarityPercent, formatSystemDate, matchDisplay, mediaUrl, plural } from "../utils.js";

/** r4 `band()`: four bars and the similarity words. People chosen by hand show no bars. */
export function SimilarityBand({ match, showPercentage = false }) {
  const display = matchDisplay(match);
  if (!display.band) return <span className="sf-band">{display.badge}</span>;
  const percentage = showPercentage ? formatSimilarityPercent(match) : null;
  return <span className="sf-band" data-band={display.band}>
    {percentage !== null && <span className="sf-band-percent" title="Similarity score, not probability of identity">{percentage}</span>}
    <span className="sf-band-bars" aria-hidden="true"><i /><i /><i /><i /></span>{display.badge}
  </span>;
}

/** Inspecting a candidate changes only the comparison. Acceptance stays with the face workspace. */
// Issue #122 A7: r4 `.suggest` card: band and Suggestion tag, band-specific guidance, the
// person's tag, last sighting and count, then Open profile and Compare photos, and "Other
// possibilities" as portrait rows with their own band.
export function ReviewSuggestion({ match, candidates = [], people, face, onSelect, onOpenProfile, onGallery, onReject, rejectDisabled = false }) {
  const [zoom, setZoom] = useState(null);
  const person = people.find(item => item.person_id === match.person_id);
  const image = match.representative_image || person?.representative_image;
  const display = matchDisplay(match);
  const savedProfile = person && !match.draft && !match.draft_created;
  const importance = person?.metadata?.importance;
  const facts = [person?.last_seen_at && `Last seen ${formatSystemDate(person.last_seen_at)}`,
    person?.sighting_count != null && plural(person.sighting_count, "sighting")].filter(Boolean);
  return <section className="review-suggestion" aria-label="Identity suggestion">
    <div className="review-suggestion-head"><SimilarityBand match={match} /><span className="sf-tag">{match.manual_selection ? "Your selection" : "Suggestion"}</span></div>
    <p>{display.guidance}.{display.band ? " Similarity is a measure of likeness, not a probability." : ""}</p>
    {(importance || facts.length > 0) && <p className="review-suggestion-facts">{importance && <b>{importance}</b>}{importance && facts.length ? " · " : ""}{facts.join(" · ")}</p>}
    <Group gap="xs">
      {savedProfile && <Button size="compact-sm" variant="default" leftSection={<IconUser size={14} />} onClick={() => onOpenProfile(match.person_id)}>Open profile</Button>}
      {image && <Button size="compact-sm" variant="default" leftSection={<IconPhoto size={14} />} onClick={() => setZoom(1)}>Compare photos</Button>}
      {onGallery && savedProfile && <Button size="compact-sm" variant="subtle" onClick={onGallery}>Reference gallery</Button>}
      {onReject && <Button size="compact-sm" variant="subtle" color="gray" disabled={rejectDisabled} onClick={onReject} title="Stops suggesting this person for these faces. No faces or people are deleted.">Not this person</Button>}
    </Group>
    {candidates.length > 1 && <div className="review-alternatives"><h3>Other possibilities</h3>
      {candidates.map(item => {
        const rank = people.find(candidate => candidate.person_id === item.person_id)?.metadata?.rank;
        return <button type="button" key={item.draft_person_key || item.person_id} className="review-candidate"
          aria-pressed={item.person_id === match.person_id} onClick={() => onSelect(item)}>
          {item.representative_image ? <img src={mediaUrl(item.representative_image)} alt="" /> : <span className="review-candidate-blank" aria-hidden="true" />}
          <span className="review-candidate-name"><strong>{item.name}</strong>{rank && <small>{rank}</small>}</span>
          <SimilarityBand match={item} />
        </button>;
      })}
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
