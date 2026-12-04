import { useRef, useState } from "react";
import { Button, Group, Modal, SegmentedControl, Text, TextInput } from "@mantine/core";
import { IconSearch } from "@tabler/icons-react";
import { PersonName } from "./Shared.jsx";
import { Portrait } from "./ReviewFaces.jsx";
import { browsePeopleCandidates, inspectionPeople, PROFILE_BROWSE_MODES } from "../utils/profileBrowse.js";
import { matchDisplay, mediaUrl } from "../utils.js";

export function ReviewPeoplePicker({ active = true, inspection = false, suggestions = [], face, people, allPeople, mode, onMode,
  loading, query, onQuery, onClose, onNewPerson, onSelect, loadProfile, onOpenProfile }) {
  const [detail, setDetail] = useState(null);
  const [photo, setPhoto] = useState(0);
  const request = useRef(null);
  const pool = inspection ? inspectionPeople(allPeople, suggestions) : people;
  const matches = browsePeopleCandidates(pool, allPeople, mode).filter(person =>
    [person.name, person.person_id, person.metadata?.rank].some(value =>
      value?.toLowerCase().includes(query.trim().toLowerCase())));
  function back() {
    request.current = null;
    setDetail(null);
    setPhoto(0);
  }
  async function inspect(person) {
    const token = Symbol();
    request.current = token;
    setPhoto(0);
    setDetail({ person, loading: true });
    try {
      const result = await loadProfile(person.person_id, { inspectOnly: true });
      if (request.current !== token) return;
      const photos = (result?.embeddings || []).map(e => e.crop_path || e.source_image).filter(Boolean);
      setDetail({ person, photos, error: !result });
    } catch {
      if (request.current === token) setDetail({ person, error: true });
    }
  }
  const close = () => { back(); onClose(); };
  const choice = person => { back(); onSelect(person); };
  const gallery = detail?.photos || [];
  return <Modal opened={active} classNames={{ overlay: "review-sheet-overlay", content: "review-sheet" }} onClose={detail ? back : close} title={detail ? detail.person.name : "Browse People"} size={860} centered>
    {detail ? <>
      <Text size="sm" c="dimmed" mb="md">Compare the face with this profile.</Text>
      <div className="review-profile-inspect">
        <figure>{face}<figcaption>This face</figcaption></figure>
        <figure>{gallery.length ? <Portrait path={gallery[photo]} label={detail.person.name} large />
          : <div className="review-no-portrait" role="status">{detail.loading ? "Loading photographs…" : detail.error ? "Could not load profile" : "No photos on file"}</div>}
          <figcaption>{gallery.length ? `Profile photo ${photo + 1} of ${gallery.length}` : detail.person.name}</figcaption>
          {gallery.length > 1 && <Group gap={4} className="review-profile-strip">{gallery.map((path, i) =>
            <button key={i} type="button" aria-label={`Profile photo ${i + 1}`} aria-pressed={i === photo} onClick={() => setPhoto(i)}>
              <img src={mediaUrl(path)} alt="" /></button>)}</Group>}</figure>
        <dl><dt>ID</dt><dd>{detail.person.person_id}</dd><dt>Rank</dt><dd>{detail.person.metadata?.rank || "Not recorded"}</dd>
          <dt>Country</dt><dd>{detail.person.metadata?.country || "Not recorded"}</dd>
          <dt>Last seen</dt><dd>{detail.person.last_seen_at?.slice(0, 10) || "No sightings yet"}</dd>
          {detail.person.sighting_count != null && <><dt>Sightings</dt><dd>{detail.person.sighting_count}</dd></>}
        </dl>
      </div>
      <Group justify="space-between" mt="md"><Button variant="default" onClick={back}>Back to People</Button>
        {onOpenProfile && <Button variant="default" onClick={() => onOpenProfile(detail.person.person_id)}>Open full profile</Button>}
        {detail.error && <Button variant="default" onClick={() => inspect(detail.person)}>Retry</Button>}
        {!inspection && !detail.error && <Button disabled={detail.loading} onClick={() => choice(detail.person)}>Choose this Person</Button>}</Group>
    </> : <>
      <Text size="sm" c="dimmed">{inspection ? "Suggestions for this face appear first, followed by other active People. Open a profile to inspect its photos and details." : "Suggestions for this face appear first. Profiles without an enrolled face can be chosen by hand."}</Text>
      <div className="review-browse-search">{face}<TextInput autoFocus aria-label="Search people by name or ID" placeholder="Search people by name or ID"
        value={query} onChange={event => onQuery(event.currentTarget.value)} leftSection={<IconSearch size={16} />} /></div>
      <SegmentedControl aria-label="Profile type" value={mode} onChange={onMode} data={PROFILE_BROWSE_MODES} />
      <div className="review-browse-list" aria-busy={loading}>
        {matches.map(person => <div key={person.person_id} className="review-browse-row"><Portrait path={person.representative_image} />
          <div className="review-browse-name"><PersonName name={person.name} fw={650} size="sm" /><small>{[person.person_id, person.metadata?.rank, person.metadata?.country].filter(Boolean).join(" · ")}</small></div>
          <small>{person.match ? (person.match.classification === "unknown" ? "Weak match" : matchDisplay(person.match).badge)
            : mode === "no_face" ? "No score" : "Not suggested"}</small>
          {!person.draft && !person.draft_created && <Button variant="default" size="compact-sm" aria-label={`Inspect ${person.name}`}
            onClick={() => inspect(person)}>{person.representative_image ? "View photos" : "View details"}</Button>}
          {!inspection && <Button size="compact-sm" aria-label={`Choose ${person.name}`} onClick={() => choice(person)}>Choose</Button>}
        </div>)}
        {loading ? <p role="status">Ranking People…</p> : !matches.length && <p role="status">No existing people match this search.</p>}
      </div>
      <Group justify="space-between"><Button variant="default" onClick={close}>{inspection ? "Close" : "Cancel"}</Button>
        {!inspection && <Button onClick={onNewPerson}>New person</Button>}</Group>
    </>}
  </Modal>;
}
