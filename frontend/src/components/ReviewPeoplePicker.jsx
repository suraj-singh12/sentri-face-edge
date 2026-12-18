import { useRankCountry } from "../hooks/useProductProfile.js";
import { useEffect, useRef, useState } from "react";
import { Button, Group, Modal, SegmentedControl, Text, TextInput } from "@mantine/core";
import { IconSearch } from "@tabler/icons-react";
import { PersonName } from "./Shared.jsx";
import { Portrait } from "./ReviewFaces.jsx";
import { browsePeopleCandidates, inspectionPeople, PROFILE_BROWSE_MODES } from "../utils/profileBrowse.js";
import { formatSystemDate, mediaUrl } from "../utils.js";
import { SimilarityBand } from "./ReviewSuggestion.jsx";

export function ReviewPeoplePicker({ active = true, inspection = false, suggestions = [], face, people, allPeople, mode, onMode,
  loading, query, onQuery, onClose, onNewPerson, onSelect, loadProfile, onOpenProfile }) {
  const rankCountry = useRankCountry();
  const [detail, setDetail] = useState(null);
  const [photo, setPhoto] = useState(0);
  const request = useRef(null);
  // Keyboard return: the list row that opened a profile regains focus on Back, and the profile
  // view starts on its Back action because the opening button has left the dialog.
  const returnTo = useRef(null);
  const backButton = useRef(null);
  const listRef = useRef(null);
  // The picker unmounts when it closes, so it returns focus to its opener itself.
  const opener = useRef(typeof document === "undefined" ? null : document.activeElement);
  const inspecting = detail?.person?.person_id || null;
  useEffect(() => {
    if (inspecting) { backButton.current?.focus(); return; }
    const id = returnTo.current;
    if (!id) return;
    returnTo.current = null;
    [...(listRef.current?.querySelectorAll("[data-inspect-person]") || [])].find(button => button.dataset.inspectPerson === id)?.focus();
  }, [inspecting]);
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
    returnTo.current = person.person_id;
    const token = Symbol();
    request.current = token;
    setPhoto(0);
    setDetail({ person, loading: true });
    try {
      const result = await loadProfile(person.person_id, { inspectOnly: true });
      if (request.current !== token) return;
      const photos = (result?.embeddings || []).map(e => ({ path: e.crop_path || e.source_image, created: e.created_at })).filter(item => item.path);
      setDetail({ person, photos, error: !result });
    } catch {
      if (request.current === token) setDetail({ person, error: true });
    }
  }
  const close = () => {
    returnTo.current = null;
    back();
    const target = opener.current;
    onClose();
    setTimeout(() => { if (target?.isConnected && target !== document.body) target.focus(); }, 0);
  };
  const choice = person => { back(); onSelect(person); };
  const gallery = detail?.photos || [];
  return <Modal opened={active} onClose={detail ? back : close} title={detail ? detail.person.name : "Browse People"} size={860} centered classNames={{ overlay: "review-sheet-overlay", content: "review-sheet" + (detail ? " review-inspect-sheet" : "") }}>
    {detail ? <>
      <Text size="sm" c="dimmed" mb="md">Look at this person’s photos before you decide. Nothing is chosen yet.</Text>
      <div className="review-profile-inspect">
        <figure className="review-inspect-face">{face}<figcaption>Face being decided</figcaption></figure>
        {gallery.length ? <figure className="review-inspect-photo">
          <Portrait path={gallery[photo].path} label={`${detail.person.name} photo`} large />
          <figcaption>{`Photo ${photo + 1} of ${gallery.length}`}{gallery[photo].created ? ` · ${formatSystemDate(gallery[photo].created)}` : ""}</figcaption>
          {gallery.length > 1 && <div className="review-profile-strip" role="group" aria-label={`Photos of ${detail.person.name}`}>{gallery.map((item, i) =>
            <button key={i} type="button" aria-label={`Profile photo ${i + 1}`} aria-pressed={i === photo} onClick={() => setPhoto(i)}>
              <img src={mediaUrl(item.path)} alt="" /></button>)}</div>}</figure>
          : <div className="review-no-portrait review-inspect-blank" role="status">{detail.loading ? "Loading photographs…" : detail.error ? "Could not load profile" : inspection ? "No photos on file." : "No photos on file. Choosing this person makes this their first photo."}</div>}
        <div className="review-profile-facts">
          <div className="review-profile-tags">{detail.person.metadata?.importance && <span className="sf-tag">{detail.person.metadata.importance}</span>}
            <span className="sf-tag">{detail.person.representative_image ? "Biometric available" : "No biometric"}</span></div>
          <dl><dt>ID</dt><dd title={detail.person.person_id}>{String(detail.person.person_id).slice(0, 8).toUpperCase()}</dd>{rankCountry && <><dt>Rank</dt><dd>{detail.person.metadata?.rank || "Not recorded"}</dd>
            <dt>Country</dt><dd>{detail.person.metadata?.country || "Not recorded"}</dd></>}
            {detail.person.sighting_count != null && <><dt>Sightings</dt><dd>{detail.person.sighting_count}</dd></>}
            <dt>Last seen</dt><dd>{detail.person.last_seen_at ? formatSystemDate(detail.person.last_seen_at) : "No sightings yet"}</dd>
            <dt>Similarity</dt><dd>{detail.person.match ? <SimilarityBand match={detail.person.match} /> : detail.person.representative_image ? "Not suggested for this face" : "None — chosen by hand, no score"}</dd>
          </dl>
        </div>
      </div>
      <Group justify="flex-end" gap={8} mt="md" className="review-inspect-actions"><Button ref={backButton} variant="default" onClick={back}>Back to People</Button>
        {onOpenProfile && <Button variant="default" onClick={() => onOpenProfile(detail.person.person_id)}>Open full profile</Button>}
        {detail.error && <Button variant="default" onClick={() => inspect(detail.person)}>Retry</Button>}
        {!inspection && !detail.error && <Button disabled={detail.loading} onClick={() => choice(detail.person)}>Choose this Person</Button>}</Group>
    </> : <>
      <Text size="sm" c="dimmed">{inspection ? "Suggestions for this face appear first, followed by other active People. Open a profile to inspect its photos and details." : "Suggestions for this face appear first. Profiles without an enrolled face can be chosen by hand."} Percentages show similarity, not the chance of an identity match.</Text>
      <div className="review-browse-search">{face}<TextInput autoFocus aria-label="Search people by name or ID" placeholder="Search people by name or ID"
        value={query} onChange={event => onQuery(event.currentTarget.value)} leftSection={<IconSearch size={16} />} /></div>
      <SegmentedControl aria-label="Profile type" value={mode} onChange={onMode} data={PROFILE_BROWSE_MODES} />
      <div className="review-browse-list" aria-busy={loading} ref={listRef}>
        {matches.map(person => <div key={person.person_id} className="review-browse-row"><Portrait path={person.representative_image} />
          <div className="review-browse-name"><PersonName name={person.name} fw={650} size="sm" />{rankCountry && <small>{[person.metadata?.rank || "Rank not recorded", person.metadata?.country || "Country not recorded"].join(" · ")}</small>}</div>
          {/* A below-threshold ("unknown") candidate shows r4's lowest band, Very weak similarity. */}
          {person.match ? <SimilarityBand match={person.match} showPercentage /> : <small>{mode === "no_face" ? "No score — manual choice" : "Not suggested"}</small>}
          {!person.draft && !person.draft_created && <Button variant="default" size="compact-sm" aria-label={`Inspect ${person.name}`} data-inspect-person={person.person_id}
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
