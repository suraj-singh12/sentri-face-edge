import { useLayoutEffect, useMemo, useRef, useState } from "react";
import { Avatar, Badge, Box, Button, Group, Image, Loader, Menu, Select, SimpleGrid, Stack, Text, TextInput, Title, UnstyledButton } from "@mantine/core";
import { IconArrowLeft, IconCalendar, IconChevronRight, IconFilter, IconMapPin, IconPencil, IconPhoto, IconLink, IconSearch, IconUsers } from "@tabler/icons-react";
import { useApiClient } from "../hooks/useApiClient.js";
import { WorldPagerControls } from "../components/WorldPagerControls.jsx";
import { formatEventWhen, mediaUrl } from "../utils.js";

import { AttachMediaButton } from "../components/AttachMediaButton.jsx";
import { EncounterDetailsModal } from "../components/EncounterDetailsModal.jsx";
import { EncounterManagementModal } from "../components/EncounterManagementModal.jsx";
import { EventFacePortrait, EventPhotograph, EventPhotoViewer, eventFaceState } from "../components/EventPhotograph.jsx";
import { PersonChip, PersonFace, lifecycleLabel } from "../components/PersonChip.jsx";
import { SfTag } from "../components/R4Layout.jsx";

const CONTEXT_OPTIONS = [
  { value: "ordinary", label: "Ordinary / small" },
  { value: "public", label: "Public / group" },
  { value: "unknown", label: "Unknown" },
];
const EMPTY_FILTERS = { search: "", date_from: "", date_to: "", location: "", context: "", participant_id: "", mentioned_person_id: "" };
const FILTER_LABELS = { date_from: "From", date_to: "To", context: "Context", participant_id: "Participant", mentioned_person_id: "Mentioned Person" };

export function EventsView({ active = true, onOpenProfile, page, detail, people = [], archivedPeople = [], peopleReady = true, loadFailed = false, onQuery, onOpen, onClose, onAddPhotos, onCheckPhoto, canAttach = false, canCorrect = false, onCorrect, onNoChanges, attachMedia, navigationContext, restoreContext }) {
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [applied, setApplied] = useState(EMPTY_FILTERS);
  const [pageCursors, setPageCursors] = useState([""]);
  const [advanced, setAdvanced] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const queryRequest = useRef(0);
  const origin = useRef(null);
  const listRef = useRef(null);
  const wasDetail = useRef(false);
  useLayoutEffect(() => {
    if (navigationContext && active) navigationContext.current = { filters, applied, pageCursors };
  }, [active, filters, applied, pageCursors, navigationContext]);
  useLayoutEffect(() => {
    if (!restoreContext) return;
    queryRequest.current++;
    setBusy(false);
    setError("");
    setFilters({ ...EMPTY_FILTERS, ...restoreContext.filters });
    setApplied({ ...EMPTY_FILTERS, ...restoreContext.applied });
    setPageCursors(restoreContext.pageCursors);
  }, [restoreContext]);
  useLayoutEffect(() => {
    if (!active) return;
    if (!detail && wasDetail.current && origin.current) {
      const row = listRef.current?.querySelector(`[data-event-id="${CSS.escape(origin.current.id)}"]`);
      requestAnimationFrame(() => {
        if (row) {
          listRef.current?.closest(".shell-main")?.scrollTo(0, origin.current.scroll);
          row.focus({ preventScroll: true });
          row.scrollIntoView({ block: "nearest" });
        } else listRef.current?.querySelector("h2")?.focus();
      });
    }
    wasDetail.current = Boolean(detail);
  }, [active, detail]);
  const personOptions = useMemo(() => advanced ? people.map(person => ({ value: person.person_id, label: person.name })) : [], [advanced, people]);
  // Historical people keep their portrait in Event rows; filters still offer active people only.
  const peopleById = useMemo(() => new Map([...archivedPeople, ...people].map(person => [person.person_id, person])), [archivedPeople, people]);
  const initialPending = page?.collection_total == null && !error && !loadFailed;
  const peopleStatus = loadFailed ? "People unavailable" : "Loading People…";
  const activeFilters = Object.keys(FILTER_LABELS).filter(key => applied[key]);
  const query = async values => {
    const request = ++queryRequest.current;
    setBusy(true); setError("");
    try { return await onQuery(values); }
    catch (failure) {
      if (request === queryRequest.current) setError(failure.message || "Events could not be loaded. Try again.");
      return null;
    } finally {
      if (request === queryRequest.current) setBusy(false);
    }
  };
  const apply = async (nextFilters) => {
    if (await query(nextFilters)) {
      setApplied(nextFilters);
      setPageCursors([""]);
    }
  };
  const update = (field, value) => setFilters((current) => ({ ...current, [field]: value || "" }));
  // r4 applies a chosen filter at once; typed search applies on Enter (or when cleared).
  const choose = (field, value) => {
    const nextFilters = { ...filters, [field]: value || "" };
    setFilters(nextFilters);
    apply(nextFilters);
  };
  const next = async () => {
    const cursor = page?.next_cursor;
    if (!cursor) return;
    if (await query({ ...applied, cursor })) setPageCursors((current) => [...current, cursor]);
  };
  const previous = async () => {
    if (pageCursors.length < 2) return;
    const remaining = pageCursors.slice(0, -1);
    if (await query({ ...applied, cursor: remaining.at(-1) })) setPageCursors(remaining);
  };
  const browseLocation = async location => {
    const nextFilters = { ...EMPTY_FILTERS, location };
    if (await query(nextFilters)) {
      setFilters(nextFilters);
      setApplied(nextFilters);
      setPageCursors([""]);
      onClose();
    }
  };
  if (detail) return <EncounterDetail key={detail.observation_id} active={active} onOpenProfile={onOpenProfile} detail={detail} people={people} peopleReady={peopleReady} peopleStatus={peopleStatus} onClose={onClose} onLocation={browseLocation} queryError={error} canAttach={canAttach} canCorrect={canCorrect} onCorrect={onCorrect} onNoChanges={onNoChanges} attachMedia={attachMedia} onReload={async () => { const next = await onOpen(detail.observation_id); if (!next?.observation_id) throw new Error("The current Event could not be reloaded. Your unsaved correction is still here."); return next; }} />;
  return (
    <Stack gap="lg" className="events-library" ref={listRef} aria-busy={busy || initialPending}>
      <Group justify="space-between"><Box><Title order={2} tabIndex={-1}>Events</Title><Text size="sm" c="dimmed">Every recorded occasion, newest first. An Event ties people, photos and a place to a date.</Text></Box>{canAttach && <Button variant="default" onClick={onAddPhotos}>Add photos</Button>}</Group>
      <form onSubmit={event => { event.preventDefault(); apply(filters); }}>
        <Group className="events-search" gap="sm" align="end">
          <TextInput className="events-search-input" aria-label="Search Events" placeholder="Search Events, places or people" leftSection={<IconSearch size={14} />} value={filters.search}
            onChange={(event) => { const value = event.currentTarget.value; update("search", value); if (!value && applied.search) apply({ ...filters, search: "" }); }}
            onKeyDown={(event) => { if (event.key === "Enter" && !event.nativeEvent.isComposing) { event.preventDefault(); apply(filters); } }}
            rightSection={busy ? <Loader size={12} /> : null} />
          <Select searchable clearable aria-label="Location" placeholder="All locations" className="events-location" data={page?.locations || []} value={filters.location || null} onChange={value => choose("location", value)} />
          <Button variant="default" leftSection={<IconFilter size={14} />} aria-expanded={advanced} onClick={() => setAdvanced(value => !value)}>Filters{activeFilters.length ? ` · ${activeFilters.length}` : ""}</Button>
          {Object.values(filters).some(Boolean) && <Button variant="subtle" color="gray" className="sf-btn-ghost" disabled={busy} onClick={() => { setFilters(EMPTY_FILTERS); apply(EMPTY_FILTERS); }}>Clear</Button>}
          <Text size="xs" c="dimmed" className="events-result-count" aria-live="polite">{page?.collection_total != null && `${page.matching_total ?? page.events?.length ?? 0}${page.matching_total !== page.collection_total ? ` of ${page.collection_total}` : ""} Events`}</Text>
        </Group>
        {advanced && <SimpleGrid className="events-filter-panel" cols={{ base: 1, sm: 2, lg: 5 }}>
          <TextInput label="From date" type="date" value={filters.date_from} onChange={(event) => choose("date_from", event.currentTarget.value)} />
          <TextInput label="To date" type="date" value={filters.date_to} onChange={(event) => choose("date_to", event.currentTarget.value)} />
          <Select clearable label="Context" data={CONTEXT_OPTIONS} value={filters.context || null} onChange={(value) => choose("context", value)} />
          <Select clearable searchable label="Participant" disabled={!peopleReady} placeholder={!peopleReady ? peopleStatus : undefined} data={personOptions} value={filters.participant_id || null} onChange={(value) => choose("participant_id", value)} />
          <Select clearable searchable label="Mentioned Person" disabled={!peopleReady} placeholder={!peopleReady ? peopleStatus : undefined} data={personOptions} value={filters.mentioned_person_id || null} onChange={(value) => choose("mentioned_person_id", value)} />
        </SimpleGrid>}
        {!!activeFilters.length && <Group gap="xs" mt="xs" aria-label="Applied filters">{activeFilters.map(key => {
          const value = peopleById.get(applied[key])?.name || (key === "context" ? contextLabel(applied[key]) : applied[key]);
          return <Button size="compact-xs" variant="light" key={key} aria-label={`Remove ${FILTER_LABELS[key]} filter`} onClick={() => {
            update(key, "");
            apply({ ...applied, [key]: "" });
          }}>{FILTER_LABELS[key]} · {value} ×</Button>;
        })}</Group>}
      </form>
      {error && <Group><Text c="red" role="alert">{error}</Text><Button variant="subtle" onClick={() => apply(filters)}>Retry search</Button></Group>}
      <div className="events-months">
        {initialPending && <Text role="status" size="sm" c="dimmed">Loading Events…</Text>}
        {Object.entries(Object.groupBy(page?.events || [], event => event.observed_at?.slice(0, 7) || "Unknown")).map(([month, events]) => <section key={month} aria-label={monthLabel(month)}>
          <Group justify="space-between" className="events-month-heading"><Text size="sm" fw={600}>{monthLabel(month)}</Text><Text size="xs" c="dimmed">{page?.month_counts?.[month] ?? events.length} Events</Text></Group>
          <div className="events-rows">{events.map(event => <div className="events-row-wrap" key={event.observation_id}><UnstyledButton data-event-id={event.observation_id} className="events-row" onClick={async () => {
            origin.current = { id: event.observation_id, scroll: document.querySelector(".shell-main")?.scrollTop || 0 };
            setError("");
            try { await onOpen(event.observation_id); } catch (failure) { setError(failure.message); }
          }}>
            <EventCover path={event.cover?.media_path} />
            <div className="events-row-copy"><Group gap="xs"><Text fw={600} truncate>{event.occasion || "Unnamed Event"}</Text>{event.corrected && <Badge variant="light" color="gray" tt="none">Corrected</Badge>}{event.context === "public" && <Badge variant="light" color="gray" tt="none">Public / group</Badge>}</Group>
              <Text size="xs" c="dimmed">{eventDateTime(event)} · {event.location || "Location unknown"}</Text>
            </div>
            <Group className="events-row-people" gap="sm"><Avatar.Group>{event.participants?.slice(0, 5).map(person => {
              const portrait = peopleById.get(person.person_id)?.representative_image;
              return <Avatar key={person.person_id} src={portrait ? mediaUrl(portrait) : null} size={26} name={person.name} color="initials" title={person.name} />;
            })}</Avatar.Group><Text size="xs" c="dimmed">{event.participant_ids?.length || 0} {event.participant_ids?.length === 1 ? "person" : "people"}</Text><IconChevronRight size={14} /></Group>
          </UnstyledButton>{!!event.mentioned_people?.length && <Group gap={4} className="events-row-mentions"><Text size="xs" c="dimmed">Mentioned · </Text>{event.mentioned_people.map(person => <EventPersonLink key={person.person_id} person={person} onOpen={onOpenProfile} />)}</Group>}</div>)}</div>
        </section>)}
      </div>
      {!page?.events?.length && page?.collection_total != null && <div className="events-empty"><IconCalendar size={30} /><Title order={3}>{page.matching_total ? "No more Events on this page" : page.collection_total ? "No Events match" : "No Events yet"}</Title>{page.matching_total ? <Button onClick={() => apply(applied)}>Back to first page</Button> : page.collection_total ? <Button variant="default" onClick={() => { setFilters(EMPTY_FILTERS); apply(EMPTY_FILTERS); }}>Clear filters</Button> : canAttach && <Button onClick={onCheckPhoto}>Check a photo</Button>}</div>}
      <Group justify="space-between" className="events-pagination"><Text size="xs" c="dimmed">{page?.page_count ?? page?.events?.length ?? 0} on this page</Text><Group><Button variant="default" disabled={busy || pageCursors.length < 2} onClick={previous}>Previous</Button><Button variant="default" disabled={busy || !page?.next_cursor} onClick={next}>Next</Button></Group></Group>
    </Stack>
  );
}

function EventCover({ path }) {
  const [failed, setFailed] = useState(null);
  const src = path ? mediaUrl(path) : null;
  return <div className="events-row-cover" data-empty={!src || failed === src || undefined}>
    {src && failed !== src ? <img src={src} alt="" loading="lazy" onError={() => setFailed(src)} /> : <IconPhoto size={22} aria-hidden="true" />}
  </div>;
}

export function importanceTag(importance) {
  const value = String(importance || "").toLowerCase();
  if (value === "important") return <SfTag tone="info">Important</SfTag>;
  if (value === "suspicious" || value === "watch") return <SfTag tone="warn">Suspicious</SfTag>;
  return null;
}

function monthLabel(month) {
  const date = new Date(`${month}-01T12:00:00`);
  return Number.isNaN(date.getTime()) ? "Date unknown" : date.toLocaleDateString(undefined, { month: "long", year: "numeric" });
}

export function eventDateTime(event) {
  return formatEventWhen({ ...event, date: event.observed_at });
}

function contextLabel(context) {
  return CONTEXT_OPTIONS.find((item) => item.value === context)?.label || "Unknown";
}

const sameEventDetails = (original = {}, next) => Object.entries(next).every(([key, value]) => (
  Array.isArray(value)
    ? [...value].sort().join("|") === [...(original[key] || [])].sort().join("|")
    : String(value ?? "") === String(original[key] ?? "")
));

function EncounterDetail({ active, onOpenProfile, detail, people, peopleReady, peopleStatus, onClose, onLocation, queryError, canAttach, canCorrect, onCorrect, onNoChanges, attachMedia, onReload }) {
  const [mode, setMode] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [values, setValues] = useState(null);
  const [photoIndex, setPhotoIndex] = useState(0);
  const [viewerIndex, setViewerIndex] = useState(null);
  const viewerTrigger = useRef(null);
  const correctTrigger = useRef(null);
  const attachTrigger = useRef(null);
  const [attachmentOpen, setAttachmentOpen] = useState(false);
  const openAttachment = event => {
    attachTrigger.current = event.currentTarget;
    setError("");
    setAttachmentOpen(true);
  };
  const headerRef = useRef(null);
  const previousActive = useRef(false);
  useLayoutEffect(() => {
    if (active && !previousActive.current) headerRef.current?.focus({ preventScroll: true });
    previousActive.current = active;
  }, [active]);
  const operationRef = useRef(null);
  const names = Object.fromEntries([...people, ...(detail.participants || []), ...(detail.mentioned_people || []), ...(detail.historical_people || [])].map((p) => [p.person_id, p.name]));
  const open = (next) => {
    setMode(next); setError(""); operationRef.current = null;
    if (next === "metadata") {
      const event = detail.event_details;
      setValues({ date: event.date, time: event.time, endTime: event.end_time, timePrecision: event.time_precision,
        placeSeen: event.place_seen, eventOccasion: event.event_occasion, eventContext: event.event_context,
        eventNotes: event.event_notes, eventMentionedPersonIds: event.event_mentioned_person_ids });
    }
  };
  const closeCorrection = () => {
    setMode(null);
    requestAnimationFrame(() => correctTrigger.current?.focus({ preventScroll: true }));
  };
  const openViewer = (index, trigger) => { viewerTrigger.current = trigger; setViewerIndex(index); };
  const save = async (changes) => {
    const fingerprint = JSON.stringify(changes);
    if (!operationRef.current || operationRef.current.fingerprint !== fingerprint) operationRef.current = { fingerprint, id: crypto.randomUUID() };
    await onCorrect(detail, { ...changes, operation_id: operationRef.current.id });
  };
  const saveMetadata = async (event) => {
    event.preventDefault();
    const eventDetails = { date: values.date, time: values.timePrecision === "unknown" ? "" : values.time,
      end_time: values.timePrecision === "exact" ? values.endTime : "", time_precision: values.timePrecision,
      place_seen: values.placeSeen, event_occasion: values.eventOccasion, event_context: values.eventContext,
      event_notes: values.eventNotes, event_mentioned_person_ids: values.eventMentionedPersonIds };
    if (sameEventDetails(detail.event_details, eventDetails)) {
      onNoChanges?.();
      closeCorrection();
      return;
    }
    setBusy(true); setError("");
    try {
      await save({ event_details: eventDetails });
      closeCorrection();
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  };
  const reloadCurrentEvent = async () => {
    setBusy(true);
    try {
      await onReload?.();
      closeCorrection();
      setError("");
    } catch (failure) {
      setError(failure.message || "The Event could not be reloaded");
    } finally {
      setBusy(false);
    }
  };
  const media = detail.media || [];
  const faces = detail.faces || [];
  const attributed = faces.filter(face => face.media_id);
  const participants = new Map(detail.participants.map(person => [person.person_id, person]));
  const peopleById = new Map(people.map(person => [person.person_id, person]));
  return <Stack gap="lg" className="encounter-detail events-detail">
    <Group justify="space-between" className="events-detail-toolbar"><Button size="compact-sm" variant="subtle" leftSection={<IconArrowLeft size={16} />} onClick={onClose}>Back to Events</Button><Group gap="xs">
      {canAttach && <AttachMediaButton opened={attachmentOpen} onOpen={openAttachment} onClose={() => setAttachmentOpen(false)} origin={attachTrigger} active={active} detail={detail} disabled={busy} onError={setError} {...attachMedia} />}
      {canCorrect && <Menu position="bottom-end" returnFocus><Menu.Target><Button ref={correctTrigger} variant="default" disabled={!peopleReady} title={!peopleReady ? peopleStatus : undefined} leftSection={<IconPencil size={15} />}>Correct</Button></Menu.Target><Menu.Dropdown>
        <Menu.Item leftSection={<IconCalendar size={14} />} onClick={() => open("metadata")}>Event details…</Menu.Item><Menu.Item leftSection={<IconUsers size={14} />} onClick={() => open("participants")}>Who is in it…</Menu.Item><Menu.Item leftSection={<IconLink size={14} />} onClick={() => open("relations")} disabled={detail.participant_ids.length < 2}>Relationships…</Menu.Item>
      </Menu.Dropdown></Menu>}
    </Group></Group>
    {(error || queryError) && !mode && <Text c="red" role="alert">{error || queryError}</Text>}
    {!canAttach && !canCorrect && <Text size="xs" c="dimmed">Read-only access. Adding photos and correcting Events requires the corresponding permission.</Text>}
    <div className="events-detail-columns">
      <div className="events-photographs">
        {media[photoIndex] ? <div className="event-hero"><EventPhotograph key={media[photoIndex].media_id} item={media[photoIndex]} faces={faces} onPerson={onOpenProfile} onOpen={event => openViewer(photoIndex, event.currentTarget)} /></div> : <div className="event-photo-unavailable"><IconPhoto size={26} aria-hidden="true" />No photograph retained</div>}
        <section className="events-section"><Title order={3}>Photos ({media.length})</Title><div className="events-photo-strip">{media.map((item, index) => <button key={item.media_id} type="button" aria-label={`Open photo ${index + 1}`} data-selected={photoIndex === index} onClick={event => { setPhotoIndex(index); openViewer(index, event.currentTarget); }}>
          <Image src={mediaUrl(item.media_path)} alt="" fit="cover" /></button>)}{canAttach && <button type="button" className="event-attach-tile" disabled={busy} onClick={openAttachment}>+ Add photos</button>}</div></section>
        {attributed.some(face => face.media_id === media[photoIndex]?.media_id) && <details className="events-photo-attribution"><summary>People recorded in photo {photoIndex + 1}</summary>
          {attributed.filter(face => face.media_id === media[photoIndex]?.media_id).map(face => <Text key={face.assignment_id} size="sm">{face.name} · {eventFaceState[face.state]}</Text>)}
        </details>}
        <section className="events-section"><Group justify="space-between"><Title order={3}>Seen together</Title><Text size="xs" c="dimmed">{detail.relations?.filter(relation => relation.disposition === "INCLUDE").length || 0} included · {detail.relations?.filter(relation => relation.disposition === "EXCLUDE").length || 0} excluded</Text></Group>
          {detail.relations?.length ? <div className="events-relations sf-rows">{[...detail.relations].sort((left, right) => (left.disposition === "INCLUDE" ? 0 : 1) - (right.disposition === "INCLUDE" ? 0 : 1)).map(relation => {
            const included = relation.disposition === "INCLUDE";
            const support = relation.support === "SHARED_FRAME" ? "shared the frame" : "same Event only";
            return <div key={`${relation.first_person_id}:${relation.second_person_id}`} className="events-relation sf-pair" data-included={included}>
              {[relation.first_person_id, relation.second_person_id].map((id, index) => {
                const person = participants.get(id) || { person_id: id, name: names[id] || "Historical Person", lifecycle_status: "HISTORICAL" };
                return [index ? <span key="link" className="sf-pair-link" aria-hidden="true" /> : null,
                  <PersonChip key={id} person={person} onOpen={onOpenProfile} portrait={participants.get(id) ? <EventFacePortrait person={person} faces={faces} media={media} size={22} /> : null} />];
              })}
              <span className="sf-grow" />
              <SfTag tone={included ? "accent" : undefined} title={included ? `Included · ${support}` : undefined}>{included ? "Included" : `Excluded — ${support}`}</SfTag>
            </div>;
          })}</div> : <Text size="sm" c="dimmed">No pair decisions recorded.</Text>}
        </section>
      </div>
      <div className="events-facts">
        <section className="events-detail-header">
          <Title ref={headerRef} tabIndex={-1} order={2}>{detail.occasion || "Unnamed Event"}</Title>
          <Stack gap={6} className="events-metadata"><Group gap="xs"><IconCalendar size={16} /><Text size="sm">{eventDateTime(detail)}</Text></Group><Group gap="xs"><IconMapPin size={16} />{detail.location ? <Button variant="subtle" size="compact-sm" aria-label={`Browse Events at ${detail.location}`} onClick={() => onLocation(detail.location)}>{detail.location}</Button> : <Text size="sm">Location unknown</Text>}</Group><Group gap="xs"><IconUsers size={16} aria-hidden="true" /><Text size="sm" c="dimmed">{contextLabel(detail.context)}</Text></Group></Stack>
        </section>
        {(detail.event_notes || detail.mentioned_people?.length > 0) && <section className="events-section"><Title order={3}>Event Note</Title><div className="events-note"><Text size="sm" style={{ whiteSpace: "pre-wrap" }}>{detail.event_notes || "No Event Note text"}</Text>{detail.mentioned_people?.length > 0 && <div className="sf-mentions"><span className="sf-cap">Mentions:</span>{detail.mentioned_people.map(person => <PersonChip key={person.person_id} small size={18} person={person} onOpen={onOpenProfile} portrait={peopleById.get(person.person_id)?.representative_image} />)}</div>}{detail.mentioned_people?.length > 0 && <Text size="xs" c="dimmed" mt="xs">Selected mentions record a reference to a Person. Attendance is listed below.</Text>}</div></section>}
        <section className="events-section"><Title order={3}>People ({detail.participants?.length || 0})</Title><div className="events-participants sf-rows">{(detail.participants || []).map(person => {
          const notes = detail.sighting_notes?.filter(note => note.person_id === person.person_id) || [];
          const record = peopleById.get(person.person_id);
          const mayOpen = person.lifecycle_status === "ACTIVE" && onOpenProfile;
          const state = person.lifecycle_status !== "ACTIVE" ? lifecycleLabel(person.lifecycle_status) : "";
          const tag = importanceTag(record?.metadata?.importance);
          const photographed = faces.some(face => face.person_id === person.person_id && face.media_id);
          const body = <>
            <span className="events-person-portrait"><PersonFace name={person.name} size={44} square><EventFacePortrait person={person} faces={faces} media={media} /></PersonFace></span>
            <span className="events-person-copy" id={`event-person-${person.person_id}`}>
              <span className="events-person-heading"><span className="events-person-name">{person.name}</span>{tag}{state ? <SfTag>{state}</SfTag> : null}</span>
              {record?.metadata?.rank ? <span className="sf-cap">{record.metadata.rank}</span> : null}
              {notes.map((note, index) => <span key={note.note_id || index} className="events-person-note">“{note.content}”</span>)}
              {!photographed ? <span className="sf-cap">Photographic attribution unavailable</span> : null}
            </span>
            {mayOpen ? <IconChevronRight size={12} className="events-person-chevron" aria-hidden="true" /> : null}
          </>;
          return <div key={person.person_id} className="events-person-row">
            {mayOpen
              ? <button type="button" className="events-person" aria-label={person.name} aria-describedby={`event-person-${person.person_id}`} onClick={() => onOpenProfile(person.canonical_person_id || person.person_id)}>{body}</button>
              : <div className="events-person" data-inactive>{body}</div>}
            {notes.some(note => note.mentions?.length) ? <div className="events-person-mentions"><SightingMentionLinks notes={notes} onOpen={onOpenProfile} /></div> : null}
          </div>;
        })}</div></section>
        {attributed.some(face => face.state !== "present") && <section className="events-section"><Title order={3}>Historical faces</Title>{attributed.filter(face => face.state !== "present").map(face => <div key={face.assignment_id} className="events-historical-face"><Text size="sm">{face.name}</Text><Text size="xs" c="dimmed">{eventFaceState[face.state]} · photo {media.findIndex(item => item.media_id === face.media_id) + 1}</Text></div>)}</section>}
        {faces.some(face => !face.geometry) && <Text size="xs" c="dimmed">Face labels are available only for verified, retained geometry. The original photographs and recorded history remain available.</Text>}
        {detail.sighting_notes?.some(note => !detail.participant_ids?.includes(note.person_id)) && <section className="events-section"><Title order={3}>Historical Sighting Notes</Title>{detail.sighting_notes.filter(note => !detail.participant_ids?.includes(note.person_id)).map((note, index) => <div key={note.note_id || index}><Text size="sm">{names[note.person_id] || "Historical Person"} · {note.content}</Text><SightingMentionLinks notes={[note]} onOpen={onOpenProfile} /></div>)}</section>}
        <EventHistory key={`${detail.observation_id}:${detail.revision}`} detail={detail} faces={faces} names={names} />
      </div>
    </div>
    <EventPhotoViewer active={active} detail={detail} selected={viewerIndex} onSelect={setViewerIndex} onClose={() => setViewerIndex(null)} onPerson={onOpenProfile} trigger={viewerTrigger} />
    {mode === "metadata" && <EncounterDetailsModal opened={active} correction values={values} people={[...people, ...(detail.mentioned_people || []).filter((p) => !people.some((candidate) => candidate.person_id === p.person_id))]} busy={busy} error={error} onChange={(field, value) => { setError(""); setValues((old) => ({ ...old, [field]: value })); }} onClose={closeCorrection} onConfirm={saveMetadata} onReload={reloadCurrentEvent} />}
    {active && (mode === "participants" || mode === "relations") && <EncounterManagementModal key={mode} detail={detail} people={people} mode={mode} onClose={closeCorrection} onSave={save} onNoChanges={onNoChanges} onReload={reloadCurrentEvent} reloadBusy={busy} />}
  </Stack>;
}

function EventHistory({ detail, faces, names }) {
  const { apiGet } = useApiClient();
  const [cursors, setCursors] = useState([""]);
  const [page, setPage] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const current = page || detail;
  const changePage = async previous => {
    const next = previous ? cursors.slice(0, -1) : [...cursors, current.history_next_cursor];
    setLoading(true);
    setError("");
    try {
      const cursor = next.at(-1);
      const result = cursor ? await apiGet(`/api/encounter?observation_id=${encodeURIComponent(detail.observation_id)}&history_cursor=${encodeURIComponent(cursor)}`, { silent: true }) : null;
      setPage(result);
      setCursors(next);
    } catch {
      setError("Could not load that history page. Try again.");
    } finally {
      setLoading(false);
    }
  };
  return <details className="events-history">
    <summary>Correction and provenance history</summary>
    <Stack gap="sm" mt="md" aria-busy={loading}>
      {cursors.length === 1 && faces.filter(face => !face.media_id).map(face => <Text size="sm" key={face.assignment_id}>{face.name} · {eventFaceState[face.state]} · Source photograph unverified</Text>)}
      {(current.history || []).map(entry => <div key={entry.operation_id} className="events-history-entry">
        <Text size="xs" c="dimmed">{entry.created_at?.slice(0, 10)} · {entry.actor?.display_name || entry.actor?.username || "Operator"}</Text>
        <Text size="sm">{historyDescription(entry, names)}</Text>
      </div>)}
      {error && <Text role="alert" size="sm" c="red">{error}</Text>}
      {(cursors.length > 1 || current.history_next_cursor) && <Group justify="space-between">
        <Text size="xs" c="dimmed" aria-live="polite">History page {cursors.length}</Text>
        <WorldPagerControls name="history" hasPrevious={cursors.length > 1} hasNext={Boolean(current.history_next_cursor)} loading={loading} onPage={changePage} />
      </Group>}
    </Stack>
  </details>;
}

function EventPersonLink({ person, onOpen, sightingMention = false }) {
  return <PersonChip small size={18} person={person} onOpen={onOpen}
    buttonProps={sightingMention ? { "data-sighting-mention-id": person.person_id } : undefined} />;
}

export function SightingMentionLinks({ notes, onOpen }) {
  const mentions = new Map(notes.flatMap(note => (note.mentions || []).map(person => [person.person_id, person])));
  if (!mentions.size) return null;
  return (
    <div className="sf-mentions" role="group" aria-label="Selected Sighting Note mentions">
      <span className="sf-cap">Mentions:</span>
      {[...mentions.values()].map(person => <EventPersonLink key={person.person_id} person={person} onOpen={onOpen} sightingMention />)}
    </div>
  );
}

function historyDescription(entry, names) {
  const result = entry.result || {};
  if (entry.operation_type === "review.complete") return "Event review completed; media and identity decisions accepted.";
  if (entry.operation_type === "identity.observation.correct") return `Participant corrected: ${names[result.from_person_id] || "Historical Person"} → ${names[result.to_person_id] || "Historical Person"}`;
  if (entry.operation_type !== "encounter.correct") return entry.operation_type.replaceAll(".", " ");
  const before = result.historical_value || {};
  const after = result.effective_value || {};
  const changes = ["occasion", "observed_at", "start_time", "end_time", "time_precision", "location", "context", "event_notes"].filter((field) => before[field] !== after[field]).map((field) => `${({ occasion: "Occasion", observed_at: "Date/time", start_time: "Start time", end_time: "End time", time_precision: "Time precision", location: "Location", context: "Context", event_notes: "Event Note" })[field]}: ${before[field] || "Unknown"} → ${after[field] || "Unknown"}`);
  if (JSON.stringify(before.mentioned_person_ids) !== JSON.stringify(after.mentioned_person_ids)) changes.push("Selected Event Note mentions corrected");
  if (result.participant_correction) {
    const change = result.participant_correction;
    changes.push(`Participant ${change.action.toLowerCase()}: ${names[change.person_id] || "Historical Person"}${change.to_person_id ? ` → ${names[change.to_person_id] || "Historical Person"}` : ""}`);
  }
  for (const relation of result.effective_relations || []) {
    const previous = (result.historical_relations || []).find((r) => r.first_person_id === relation.first_person_id && r.second_person_id === relation.second_person_id);
    if (!previous || previous.disposition !== relation.disposition) changes.push(`${names[relation.first_person_id] || "Person"} · ${names[relation.second_person_id] || "Person"}: ${previous?.disposition || "Undecided"} → ${relation.disposition}`);
  }
  return changes.join("; ") || "Event interpretation reviewed";
}
