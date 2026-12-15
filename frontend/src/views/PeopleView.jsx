import { useRankCountry } from "../hooks/useProductProfile.js";
import { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { profileImageRecords, selectedPhotoRecord } from "../peopleMedia.js";
import { MERGE_STRATEGY_LABELS, REFERENCE_QUALITY_LABELS } from "../utils/operatorLanguage.js";
import {
  ActionIcon,
  Alert,
  Badge,
  Box,
  Button,
  Card,
  Collapse,
  Divider,
  Grid,
  Group,
  Image,
  Loader,
  Menu,
  Modal,
  NumberInput,
  Paper,
  Popover,
  ScrollArea,
  SegmentedControl,
  Select,
  SimpleGrid,
  Stack,
  Tabs,
  TagsInput,
  Text,
  TextInput,
  Textarea,
  ThemeIcon,
  Title,
  Tooltip,
  VisuallyHidden,
} from "@mantine/core";
import {
  IconArrowLeft,
  IconAddressBook,
  IconArchive,
  IconCalendar,
  IconChartDots,
  IconChevronDown,
  IconChevronLeft,
  IconChevronRight,
  IconCopy,
  IconDots,
  IconEdit,
  IconFilter,
  IconEye,
  IconFlag,
  IconHistory,
  IconGlobe,
  IconGridDots,
  IconImageInPicture,
  IconLayoutList,
  IconNotes,
  IconPhoto,
  IconPhotoStar,
  IconRefresh,
  IconArrowRight,
  IconSearch,
  IconSortDescending,
  IconStar,
  IconRestore,
  IconFaceIdError,
  IconSwitchHorizontal,
  IconTrash,
  IconShield,
  IconUser,
  IconUserPlus,
  IconUsers,
  IconX,
} from "@tabler/icons-react";

import { EmptyCard, ImageFrame, NAME_TOOLTIP_PROPS, PersonName, SafeImage } from "../components/Shared.jsx";
import { ConfirmDialog, confirmButtonProps } from "../components/ConfirmDialog.jsx";
import { PersonChip, PersonFace } from "../components/PersonChip.jsx";
import { afterMenuReturnsFocus } from "../utils/menuFocus.js";
import { SfNote, SfSheetSub, SfTag } from "../components/R4Layout.jsx";
import { SightingNoteField } from "../components/SightingNoteField.jsx";
import { TemporaryNameDialog } from "../components/TemporaryNameDialog.jsx";
import { useTemporaryName } from "../hooks/useTemporaryName.js";
import { CountrySelect } from "../components/CountrySelect.jsx";
import { SavedLocationInput } from "../components/SavedLocationInput.jsx";
import { NEW_PERSON_IMPORTANCE_OPTIONS } from "../constants.js";
import { usePersistentState } from "../hooks/usePersistentState.js";
import { PersonGraphView } from "./PersonGraphView.jsx";
import { RecognitionReferences } from "./RecognitionReferences.jsx";
import { eventDateTime, SightingMentionLinks } from "./EventsView.jsx";
import {
  currentDateTimeParts,
  detailsForEmbedding,
  formatSeenDateTime,
  formatSystemDate,
  formatSystemTime,
  mediaUrl,
  personProfile,
  personAllows,
  requirePersonContract, plural, requiredFieldErrors, noteMentionIdsForContent } from "../utils.js";

const PEOPLE_BROWSE_BATCH_SIZE = 24;

function photoMovePairs(preview) {
  return preview.affected_events.flatMap((event) => event.unresolved_pairs.map((pair) => ({
    ...pair,
    observation_id: event.observation_id,
    key: [event.observation_id, pair.first_person_id, pair.second_person_id].join(":"),
  })));
}

export function PeopleView({
  active = true,
  profileToolbar,
  peopleToolbar,
  onAddFromPhoto,
  backLabel,
  collection = "all",
  onCollection,
  peopleProfileHistory = [],
  canEdit = false,
  canDestroy = false,
  people,
  archivedPeople,
  peopleReadModel,
  deletedFaces = [],
  peopleGallery,
  peopleGalleryImage,
  personGraph,
  onRefresh,
  onPeopleRefresh,
  onCopyId,
  onOpen,
  onCreateIdentifiedPerson,
  onOpenGraph,
  onOpenGraphNode,
  onRefreshGraph,
  onCloseGraph,
  onImage,
  onBack,
  onSave,
  onSaveNotes,
  onQueryEncounters,
  onOpenEncounter,
  onShowInWorld,
  onCreateAssociation,
  onRetireAssociation,
  referenceActions,
  onFavorite,
  onSetRepresentative,
  onArchive,
  onRestore,
  onDelete,
  onPreviewMerge,
  onMerge,
  onPreviewMovePhoto,
  onMovePhoto,
  onDeletePhoto,
  onRestoreDeletedFace,
  onPermanentlyDeleteFace,
}) {
  const rankCountry = useRankCountry();
  const [query, setQuery] = useState("");
  const [country, setCountry] = useState("");
  const [priority, setPriority] = useState("");
  const [lastSeen, setLastSeen] = useState("");
  const [density, setDensity] = useState("medium");
  const filter = collection;
  const setFilter = onCollection;
  const [binFilter, setBinFilter] = useState("RECOVERABLE");
  const [groupBy, setGroupBy] = useState("none");
  const [savedSort, setSort] = usePersistentState("sentriface.peopleSort", "seen");
  const sort = !rankCountry && ["rank", "country"].includes(savedSort) ? "seen" : savedSort;
  const [viewMode, setViewMode] = useState("grid");
  const [visibleLimit, setVisibleLimit] = useState(PEOPLE_BROWSE_BATCH_SIZE);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [restoreTarget, setRestoreTarget] = useState(null);
  const cardActionTrigger = useRef(null);
  const restoreCardActionFocus = () => {
    const trigger = cardActionTrigger.current;
    cardActionTrigger.current = null;
    if (active) (trigger?.isConnected ? trigger : browseCountRef.current)?.focus({ preventScroll: true });
  };
  const [placeholderOpen, setPlaceholderOpen] = useState(false);
  const placeholderName = useRef(null);
  const placeholderTemporary = useTemporaryName({ enabled: active && placeholderOpen });
  const [placeholderBusy, setPlaceholderBusy] = useState(false);
  const [placeholderValues, setPlaceholderValues] = useState(() => newPlaceholderValues());
  const [placeholderErrorsState, setPlaceholderErrors] = useState({});
  useEffect(() => { if (!placeholderOpen) setPlaceholderErrors({}); }, [placeholderOpen]);
  const resultsRef = useRef(null);
  const browseCountRef = useRef(null);
  const libraryFocusRef = useRef(null);
  const normalizedQuery = query.trim().toLowerCase();
  const collectionKey = filter === "archived" || filter === "bin" ? filter : "active";
  const archivedCollection = useMemo(() => archivedPeople.filter((person) => !isBinned(person)), [archivedPeople]);
  const binCollection = useMemo(() => archivedPeople.filter(isBinned), [archivedPeople]);
  const [, setRecoveryTick] = useState(0);
  const recoveryNow = Date.now();
  const peopleRefreshRef = useRef(onPeopleRefresh);
  useEffect(() => { peopleRefreshRef.current = onPeopleRefresh; }, [onPeopleRefresh]);
  useEffect(() => {
    if (filter === "bin") peopleRefreshRef.current?.();
  }, [filter]);
  useEffect(() => {
    if (filter !== "bin") return undefined;
    let timer = null;
    const schedule = () => {
      const now = Date.now();
      const deadlines = binCollection
        .filter((person) => person.recovery_status === "RECOVERABLE")
        .map((person) => Date.parse(person.restore_until))
        .filter((deadline) => Number.isFinite(deadline) && deadline > now);
      if (!deadlines.length) return;
      const nextDeadline = Math.min(...deadlines);
      const nextMinute = now - (now % 60_000) + 60_000;
      const nextAt = Math.min(nextDeadline, nextMinute);
      timer = window.setTimeout(() => {
        const firedAt = Date.now();
        setRecoveryTick((tick) => tick + 1);
        if (firedAt >= nextDeadline) peopleRefreshRef.current?.();
        schedule();
      }, Math.max(100, nextAt - now + (nextAt === nextDeadline ? 100 : 0)));
    };
    schedule();
    return () => window.clearTimeout(timer);
  }, [binCollection, filter]);
  const effectiveBinCollection = useMemo(
    () => binCollection.map((person) => {
      const deadline = Date.parse(person.restore_until);
      return person.recovery_status === "RECOVERABLE" && Number.isFinite(deadline) && deadline <= recoveryNow
        ? { ...person, recovery_status: "EXPIRED" }
        : person;
    }),
    [binCollection, recoveryNow],
  );
  const selectedBinProfiles = useMemo(
    () => effectiveBinCollection.filter((person) => person.recovery_status === binFilter),
    [effectiveBinCollection, binFilter],
  );
  const collectionStats = filter === "bin" ? {
    people_count: selectedBinProfiles.length,
    embedding_count: selectedBinProfiles.reduce((count, person) => count + Number(person.embedding_count || 0), 0),
  } : peopleReadModel?.statistics?.[collectionKey] || {};
  const visiblePeople = useMemo(() => {
    const collection = filter === "archived" ? archivedCollection : filter === "bin" ? selectedBinProfiles : people;
    const now = Date.now();
    const filtered = collection
      .filter((person) => {
        if (country && person.metadata?.country !== country) return false;
        if (priority && person.presentation?.priority_label !== priority) return false;
        if (lastSeen) {
          const seenAt = person.last_seen_at || "";
          // The People statistics interpret legacy timestamps without an offset as UTC.
          const utcSeenAt = seenAt.length > 10 && !/(?:Z|[+-]\d{2}:?\d{2})$/i.test(seenAt) ? `${seenAt}Z` : seenAt;
          const elapsed = now - Date.parse(utcSeenAt);
          if (!(elapsed >= 0 && elapsed <= Number(lastSeen) * 86_400_000)) return false;
        }
        if (filter === "favorites" && !person.favorite) return false;
        if (filter === "withPhotos" && person.biometric_status !== "ENROLLED") return false;
        if (filter === "withoutPhotos" && person.biometric_status === "ENROLLED") return false;
        if (!normalizedQuery) return true;
        return [
          person.name,
          person.person_id,
          person.created_at,
          person.metadata?.rank,
          person.metadata?.country,
          ...(person.tags || person.metadata?.tags || []),
        ]
          .filter(Boolean)
          .some((value) => String(value).toLowerCase().includes(normalizedQuery));
      });
    const order = peopleReadModel?.sort_orders?.[collectionKey]?.[sort] || [];
    const rank = new Map(order.map((personId, index) => [personId, index]));
    return [...filtered].sort((left, right) => (
      (rank.get(left.person_id) ?? Number.MAX_SAFE_INTEGER)
      - (rank.get(right.person_id) ?? Number.MAX_SAFE_INTEGER)
    ));
  }, [archivedCollection, selectedBinProfiles, collectionKey, filter, country, priority, lastSeen, normalizedQuery, people, peopleReadModel, sort]);
  const shownPeople = visiblePeople.slice(0, visibleLimit);
  const visibleDeletedFaces = useMemo(
    () => deletedFaces.filter((face) => [
      face.person_name,
      face.person_id,
      face.embedding_id,
    ].filter(Boolean).some((value) => String(value).toLowerCase().includes(normalizedQuery))),
    [deletedFaces, normalizedQuery],
  );

  useEffect(() => {
    setVisibleLimit(PEOPLE_BROWSE_BATCH_SIZE);
    resultsRef.current?.scrollTo({ top: 0 });
  }, [filter, binFilter, country, priority, lastSeen, groupBy, normalizedQuery, sort, viewMode]);
  useEffect(() => {
    if (!active || peopleGallery || personGraph?.active) return;
    const target = libraryFocusRef.current;
    libraryFocusRef.current = null;
    if (target?.isConnected) target.focus({ preventScroll: true });
  }, [active, peopleGallery, personGraph?.active]);
  const toggleFavorite = (person) => { if (canEdit) onFavorite(person.person_id, !person.favorite); };

  return (
    <Paper withBorder radius="md" p={personGraph?.active ? 0 : "md"} className="people-workspace" data-density={density}>
      {personGraph?.active && personGraph.personId && (
        <PersonGraphView
          state={personGraph}
          people={[...(people || []), ...(archivedPeople || [])]}
          onBack={onCloseGraph}
          onRefresh={onRefreshGraph}
          onOpenNode={onOpenGraphNode}
          onOpenProfile={async (node) => {
            const personId = node.canonical_person_id || node.person_id;
            // The profile under the graph is already open for its own root; otherwise open the Person.
            if (peopleGallery?.person.person_id !== personId) await onOpen(personId);
            onCloseGraph();
          }}
          onShowInWorld={onShowInWorld}
          onOpenEncounter={onOpenEncounter}
          profileEvidence={peopleGallery ? {
            personId: peopleGallery.person.person_id,
            relationships: peopleGallery.intelligence?.relationships || [],
            sightings: peopleGallery.sightings || [],
            note: peopleGallery.profile_note || null,
          } : null}
        />
      )}
      {peopleGallery && <div className="people-profile-page" hidden={personGraph?.active}>
        {[...peopleProfileHistory, peopleGallery].map(profilePayload => <div key={profilePayload.person.person_id} hidden={profilePayload !== peopleGallery} className="people-profile-page">
        <PeopleGalleryView
          active={active && !personGraph?.active && profilePayload === peopleGallery}
          toolbar={profileToolbar}
          backLabel={backLabel}
          payload={profilePayload}
          mergedSource={profilePayload.requested_person_id !== profilePayload.person.person_id
            ? archivedCollection.find(person => person.person_id === profilePayload.requested_person_id && person.lifecycle_status === "MERGED")
            : null}
          people={people}
          selectedImage={peopleGalleryImage}
          onImage={onImage}
          onOpen={onOpen}
          onBack={onBack}
          onCopyId={onCopyId}
          canEdit={canEdit}
          canDestroy={canDestroy}
          onSave={onSave}
          onSaveNotes={onSaveNotes}
          onQueryEncounters={onQueryEncounters}
          onOpenEncounter={onOpenEncounter}
          onShowInWorld={onShowInWorld}
          onCreateAssociation={onCreateAssociation}
          onRetireAssociation={onRetireAssociation}
          referenceActions={referenceActions}
          onCreateIdentifiedPerson={onCreateIdentifiedPerson}
          onOpenGraph={onOpenGraph}
          onFavorite={onFavorite}
          onSetRepresentative={onSetRepresentative}
          onArchive={onArchive}
          onRestore={onRestore}
          onDelete={onDelete}
          onPreviewMerge={onPreviewMerge}
          onMerge={onMerge}
          onPreviewMovePhoto={onPreviewMovePhoto}
          onMovePhoto={onMovePhoto}
          onDeletePhoto={onDeletePhoto}
        /></div>)}
      </div>}
      {active && peopleToolbar && canEdit && !peopleGallery && !personGraph?.active && ["all", "favorites", "withPhotos", "withoutPhotos"].includes(filter) &&
        createPortal(<Menu position="bottom-end">
          <Menu.Target><Button variant="default" size="xs" leftSection={<IconUserPlus size={15} />} rightSection={<IconChevronDown size={14} />}>Add person</Button></Menu.Target>
          <Menu.Dropdown>
            <Menu.Item onClick={() => { setPlaceholderValues(newPlaceholderValues()); setPlaceholderOpen(true); }}>Add without photo</Menu.Item>
            <Menu.Item onClick={onAddFromPhoto}>From a photo</Menu.Item>
          </Menu.Dropdown>
        </Menu>, peopleToolbar)}
      <div className="people-library-retained" hidden={Boolean(peopleGallery) || personGraph?.active}>
        <Grid gutter="lg" className="people-library-shell">
          <Grid.Col span="auto" className="people-library-main-col">
            <Stack gap="md" className="people-library-main">
              <Group justify="space-between" align="flex-start" gap="md" className="people-library-header">
                <Box>
                  <Title order={3} size="h4">{filter === "deleted" ? "Removed faces" : filter === "bin" ? "Bin" : filter === "archived" ? "Archived" : filter === "favorites" ? "Favorites" : filter === "withoutPhotos" ? "No photo" : filter === "withPhotos" ? "With photos" : "All people"}</Title>
                  <Text size="sm" c="dimmed">
                    {filter === "deleted"
                      ? "Restore faces or permanently delete them before automatic cleanup"
                      : filter === "archived"
                        ? "Restore archived identities or review their history"
                        : filter === "bin"
                          ? "Deleted people keep their photos and history. Restore is available for 30 days."
                          : filter === "withoutPhotos" ? "Profiles without a recognition-eligible photo. A Proof Only portrait may still be displayed." : "Everyone on file."}
                  </Text>
                </Box>
                {filter !== "deleted" && <PeopleStatsStrip statistics={collectionStats} collection={collectionKey} />}
                {filter === "deleted" ? (
                  <Group gap="sm">
                    <TextInput
                      value={query}
                      onChange={(event) => setQuery(event.currentTarget.value)}
                      placeholder="Search deleted faces..."
                      leftSection={<IconSearch size={18} />}
                      className="people-search"
                    />
                    <Button variant="default" leftSection={<IconRefresh size={16} />} onClick={onRefresh}>Refresh</Button>
                  </Group>
                ) : (
                  <Group gap="sm" align="flex-start">
                    {filter === "bin" && (
                      <Select
                        aria-label="Deleted People collection"
                        value={binFilter}
                        onChange={setBinFilter}
                        data={BIN_PROFILE_FILTERS}
                        allowDeselect={false}
                        w={240}
                      />
                    )}
                    <PeopleToolbar
                      query={query}
                      count={visiblePeople.length}
                      country={country}
                      countries={[...new Set([...people, ...archivedPeople].map(person => person.metadata?.country).filter(Boolean))].sort()}
                      onCountry={setCountry}
                      priority={priority}
                      onPriority={setPriority}
                      lastSeen={lastSeen}
                      onLastSeen={setLastSeen}
                      density={density}
                      onDensity={setDensity}
                      filter={filter}
                      groupBy={groupBy}
                      sort={sort}
                      viewMode={viewMode}
                      onQuery={setQuery}
                      onFilter={setFilter}
                      onGroupBy={setGroupBy}
                      onSort={setSort}
                      onViewMode={setViewMode}
                    />
                  </Group>
                )}
              </Group>
              {filter === "deleted" ? (
                <DeletedFacesPanel
                  faces={visibleDeletedFaces}
                  hiddenBySearch={deletedFaces.length > 0 && !visibleDeletedFaces.length}
                  onOpenPerson={onOpen}
                  onRestore={onRestoreDeletedFace}
                  onPurge={onPermanentlyDeleteFace}
                />
              ) : (
                <>

                  <Box ref={resultsRef} className="people-results-scroll">
                    {shownPeople.length ? (
                      <PeopleResults
                        people={shownPeople}
                        groupBy={groupBy}
                        viewMode={viewMode}
                        canEdit={canEdit}
                        canDestroy={canDestroy}
                        now={recoveryNow}
                        onOpen={(...args) => {
                          libraryFocusRef.current = document.activeElement;
                          onOpen(...args);
                        }}
                        onCopyId={onCopyId}
                        onFavorite={toggleFavorite}
                        onDelete={(person, trigger) => { cardActionTrigger.current = trigger; setDeleteTarget(person); }}
                        onRestore={(person, trigger) => { cardActionTrigger.current = trigger; setRestoreTarget(person); }}
                      />
                    ) : (
                      <EmptyCard text={filter === "bin" && !selectedBinProfiles.length
                        ? BIN_EMPTY_MESSAGES[binFilter]
                        : "No people match the current search."} />
                    )}
                    <Group justify="space-between" className="people-browse-footer">
                      <Text size="xs" c="dimmed" ref={browseCountRef} tabIndex={-1} aria-live="polite">Showing {shownPeople.length} of {visiblePeople.length} {visiblePeople.length === 1 ? "person" : "people"}</Text>
                      {shownPeople.length < visiblePeople.length && <Button size="compact-xs" variant="default" onClick={() => {
                          if (visibleLimit + PEOPLE_BROWSE_BATCH_SIZE >= visiblePeople.length) browseCountRef.current?.focus({ preventScroll: true });
                          setVisibleLimit(limit => limit + PEOPLE_BROWSE_BATCH_SIZE);
                      }}>Show more people</Button>}
                    </Group>
                  </Box>
                </>
              )}
            </Stack>
          </Grid.Col>
        </Grid>
      </div>
      <Modal
        opened={active && placeholderOpen}
        onClose={() => !placeholderBusy && setPlaceholderOpen(false)}
        title="Add a person without a photo"
        size={560}
        centered
        classNames={{ content: "review-sheet" }}
      >
        <form noValidate onSubmit={async (event) => {
          event.preventDefault();
          const missing = placeholderErrors(placeholderValues, rankCountry);
          setPlaceholderErrors(missing);
          if (placeholderBusy || Object.keys(missing).length) return;
          setPlaceholderBusy(true);
          try {
            // Issue #122 B1: a blank Name (or a typed Somebody N) asks before using a temporary name.
            const name = await placeholderTemporary.resolveName(placeholderValues.name);
            if (name === null) { placeholderName.current?.focus(); return; }
            setPlaceholderValues((current) => ({ ...current, name }));
            await onCreateIdentifiedPerson({ ...placeholderValues, name });
            placeholderTemporary.reset();
            setPlaceholderValues(newPlaceholderValues());
            setPlaceholderOpen(false);
          } finally {
            setPlaceholderBusy(false);
          }
        }}>
          <Stack>
            <SfSheetSub>For someone you know about but have no picture of. No face data is stored, so recognition cannot suggest them until a face is added.</SfSheetSub>
            <PlaceholderPersonFields values={placeholderValues} onChange={setPlaceholderValues} people={people} errors={placeholderErrorsState}
              namePlaceholder={placeholderTemporary.placeholder} nameRef={placeholderName}
              onFieldChange={(field) => setPlaceholderErrors((current) => ({ ...current, [field]: undefined }))} />
            <Group justify="flex-end">
              <Button type="button" variant="default" disabled={placeholderBusy} onClick={() => setPlaceholderOpen(false)}>Cancel</Button>
              <Button type="submit" loading={placeholderBusy}>Add person</Button>
            </Group>
          </Stack>
        </form>
      </Modal>
      <TemporaryNameDialog {...placeholderTemporary.dialogProps} />
      <ConfirmDialog
        opened={Boolean(deleteTarget)}
        title={`Delete ${deleteTarget?.name || "this person"}?`}
        message={`${deleteTarget?.name || "This person"} ${DELETE_PERSON_MESSAGE}`}
        typed="DELETE"
        actionLabel="Delete person"
        onClose={() => setDeleteTarget(null)}
        onExitTransitionEnd={restoreCardActionFocus}
        onConfirm={async () => {
          await onDelete(deleteTarget.person_id);
          setDeleteTarget(null);
        }}
      />
      <ConfirmDialog
        opened={Boolean(restoreTarget)}
        tone="safe"
        title={`Restore ${restoreTarget?.name || "this person"}?`}
        message={`${restoreTarget?.name || "This person"} ${RESTORE_PERSON_MESSAGE}`}
        actionLabel="Restore person"
        onClose={() => setRestoreTarget(null)}
        onExitTransitionEnd={restoreCardActionFocus}
        onConfirm={async () => {
          await onRestore(restoreTarget.person_id, { openProfile: false });
          setRestoreTarget(null);
        }}
      />
    </Paper>
  );
}

const BIN_PROFILE_FILTERS = [
  { value: "RECOVERABLE", label: "Recoverable Profiles" },
  { value: "EVENT_DELETED", label: "Event Deleted Profiles" },
  { value: "EXPIRED", label: "Permanently Deleted Profiles" },
];
const BIN_EMPTY_MESSAGES = {
  RECOVERABLE: "No recoverable profiles.",
  EVENT_DELETED: "No profiles deleted through an Event.",
  EXPIRED: "No permanently deleted profiles.",
};
const DELETE_PERSON_MESSAGE = "moves to Bin and can be restored for 30 days. Photos and history are kept. Their sightings stay in their Events, marked as a deleted person. A safety backup is made first.";
const RESTORE_PERSON_MESSAGE = "returns to People and recognition, with all photos and history.";

function isBinned(person) {
  return person?.lifecycle_status === "DELETED";
}

function PeopleToolbar({ query, count, country, countries, onCountry, priority, onPriority, lastSeen, onLastSeen, density, onDensity, filter, groupBy, sort, viewMode, onQuery, onFilter, onGroupBy, onSort, onViewMode }) {
  const rankCountry = useRankCountry();
  const activeFilters = [country, priority, lastSeen].filter(Boolean).length;
  const filterLabel = {
    all: "Filter",
    favorites: "Favorites",
    withPhotos: "With Photos",
    withoutPhotos: "No Photos",
    archived: "Archived",
    bin: "Bin",
  }[filter];
  const groupLabel = {
    none: "None",
    country: "Country",
    rank: "Rank",
    priority: "Priority",
    frequency: "Sightings Frequency",
    frequent: "Frequently Seen",
  }[groupBy];
  const sortLabel = {
    recent: "Newest Added",
    name: "Name",
    country: "Country",
    rank: "Rank",
    priority: "Priority",
    sightings: "Most Sightings",
    frequency: "Sightings Frequency",
    seen: "Recently Seen",
    frequent: "Frequently Seen",
  }[sort];
  return (
    <Group gap="sm" className="people-toolbar">
      <TextInput
        value={query}
        onChange={(event) => onQuery(event.currentTarget.value)}
        placeholder={rankCountry ? "Search name, ID, role, country or Labels" : "Search name, ID or labels"}
        leftSection={<IconSearch size={18} />}
        className="people-search"
      />
      <Menu withinPortal position="bottom-start">
        <Menu.Target>
          <Button variant="default" leftSection={<IconFilter size={16} />} rightSection={<IconChevronDown size={15} />}>{filterLabel}{activeFilters ? ` (${activeFilters})` : ""}</Button>
        </Menu.Target>
        <Menu.Dropdown className="people-library-filters">
          <Menu.Item onClick={() => onFilter("all")}>All People</Menu.Item>
          <Menu.Item onClick={() => onFilter("favorites")}>Favorites</Menu.Item>
          <Menu.Item onClick={() => onFilter("withPhotos")}>With Photos</Menu.Item>
          <Menu.Item onClick={() => onFilter("withoutPhotos")}>No Photos</Menu.Item>
          <Menu.Divider />
          <Menu.Label>Priority</Menu.Label>
          <Menu.RadioGroup value={priority} onChange={onPriority}>
            <Menu.RadioItem value="">Any priority</Menu.RadioItem>
            <Menu.RadioItem value="HIGH">Important</Menu.RadioItem>
            <Menu.RadioItem value="WATCH">Suspicious</Menu.RadioItem>
            <Menu.RadioItem value="REGULAR">Regular</Menu.RadioItem>
          </Menu.RadioGroup>
          <Menu.Label>Last seen</Menu.Label>
          <Menu.RadioGroup value={lastSeen} onChange={onLastSeen}>
            <Menu.RadioItem value="">Any time</Menu.RadioItem>
            <Menu.RadioItem value="7">In the last 7 days</Menu.RadioItem>
            <Menu.RadioItem value="30">In the last 30 days</Menu.RadioItem>
          </Menu.RadioGroup>
          {rankCountry && <>
            <Menu.Label>Country</Menu.Label>
            <Menu.RadioGroup value={country} onChange={onCountry}>
              <Menu.RadioItem value="">Any country</Menu.RadioItem>
              {countries.map(value => <Menu.RadioItem key={value} value={value}>{value}</Menu.RadioItem>)}
            </Menu.RadioGroup>
          </>}
        </Menu.Dropdown>
      </Menu>
      <Text className="people-results-count" size="xs" c="dimmed" aria-live="polite">{count} {count === 1 ? "person" : "people"}</Text>
      <Menu withinPortal position="bottom-start">
        <Menu.Target>
          <Button variant="default" rightSection={<IconChevronDown size={15} />}>Group by: {groupLabel}</Button>
        </Menu.Target>
        <Menu.Dropdown>
          <Menu.Item onClick={() => onGroupBy("none")}>None</Menu.Item>
          {rankCountry && <Menu.Item onClick={() => onGroupBy("country")}>Country</Menu.Item>}
          {rankCountry && <Menu.Item onClick={() => onGroupBy("rank")}>Rank</Menu.Item>}
          <Menu.Item onClick={() => onGroupBy("priority")}>Priority</Menu.Item>
          <Menu.Item onClick={() => onGroupBy("frequency")}>Sightings Frequency</Menu.Item>
          <Menu.Item onClick={() => onGroupBy("frequent")}>Frequently Seen</Menu.Item>
        </Menu.Dropdown>
      </Menu>
      <Menu withinPortal position="bottom-start">
        <Menu.Target>
          <Button variant="default" leftSection={<IconSortDescending size={16} />} rightSection={<IconChevronDown size={15} />}>Sort: {sortLabel}</Button>
        </Menu.Target>
        <Menu.Dropdown>
          <Menu.Item onClick={() => onSort("recent")}>Newest Added</Menu.Item>
          <Menu.Item onClick={() => onSort("name")}>Name</Menu.Item>
          {rankCountry && <Menu.Item onClick={() => onSort("country")}>Country</Menu.Item>}
          {rankCountry && <Menu.Item onClick={() => onSort("rank")}>Rank</Menu.Item>}
          <Menu.Item onClick={() => onSort("priority")}>Priority</Menu.Item>
          <Menu.Item onClick={() => onSort("sightings")}>Most Sightings</Menu.Item>
          <Menu.Item onClick={() => onSort("frequency")}>Sightings Frequency</Menu.Item>
          <Menu.Item onClick={() => onSort("seen")}>Recently Seen</Menu.Item>
          <Menu.Item onClick={() => onSort("frequent")}>Frequently Seen</Menu.Item>
        </Menu.Dropdown>
      </Menu>
      <SegmentedControl size="xs" aria-label="Card size" value={density} onChange={onDensity} data={[{ value: "small", label: "S" }, { value: "medium", label: "M" }, { value: "large", label: "L" }]} />
      <Group gap={0} className="people-view-toggle">
        <Tooltip label="Grid view">
          <ActionIcon variant={viewMode === "grid" ? "light" : "default"} onClick={() => onViewMode("grid")} aria-label="Grid view"><IconGridDots size={17} /></ActionIcon>
        </Tooltip>
        <Tooltip label="List view">
          <ActionIcon variant={viewMode === "list" ? "light" : "default"} onClick={() => onViewMode("list")} aria-label="List view"><IconLayoutList size={17} /></ActionIcon>
        </Tooltip>
      </Group>
    </Group>
  );
}

function DeletedFacesPanel({ faces, hiddenBySearch = false, onOpenPerson, onRestore, onPurge }) {
  const [pendingPurge, setPendingPurge] = useState(null);
  const [busyId, setBusyId] = useState("");
  const run = async (face, action, rethrow = false) => {
    setBusyId(face.embedding_id);
    try {
      await action();
      setPendingPurge(null);
    } catch (error) {
      console.error(error);
      if (rethrow) throw error;
    } finally {
      setBusyId("");
    }
  };
  return (
    <>
      <Paper withBorder radius="md" p="md" className="deleted-faces-notice">
        <Group align="flex-start" wrap="nowrap">
          <ThemeIcon color="yellow" variant="light"><IconTrash size={18} /></ThemeIcon>
          <Box>
            <Text fw={800} size="sm">30-day recovery window</Text>
            <Text size="xs" c="dimmed">
              Deleted faces are excluded from recognition immediately. Their linked sightings remain intact until live-library erasure. Safety backups may retain recovery copies.
            </Text>
          </Box>
        </Group>
      </Paper>
      <Box className="people-results-scroll">
        {faces.length ? (
          <SimpleGrid cols={{ base: 1, sm: 2, xl: 3 }} spacing="md">
            {faces.map((face) => {
              const path = face.crop_path || face.source_image;
              const busy = busyId === face.embedding_id;
              return (
                <Card key={face.embedding_id} withBorder radius="md" className="deleted-face-card">
                  <Group align="flex-start" wrap="nowrap">
                    <Image
                      src={path ? mediaUrl(path) : ""}
                      alt={`Deleted face for ${face.person_name}`}
                      w={92}
                      h={92}
                      radius="md"
                      fit="cover"
                    />
                    <Box miw={0} style={{ flex: 1 }}>
                      <Group justify="space-between" gap="xs" wrap="nowrap">
                        <PersonName name={face.person_name} fw={900} />
                        <Badge color={face.days_remaining <= 3 ? "red" : "yellow"} variant="light" style={{ flexShrink: 0 }}>
                          {face.days_remaining} day{face.days_remaining === 1 ? "" : "s"} left
                        </Badge>
                      </Group>
                      <Text size="xs" c="dimmed" mt={4}>Deleted {compactChangeDate(face.deleted_at)}</Text>
                      <Text size="xs" c="dimmed">
                        Scheduled live erasure {compactChangeDate(face.purge_after)}
                      </Text>
                      <Text size="xs" c="dimmed">
                        {face.sighting_count} linked sighting{face.sighting_count === 1 ? "" : "s"} retained
                      </Text>
                    </Box>
                  </Group>
                  {face.person_lifecycle_status !== "ACTIVE" && (
                    <Text size="xs" c="yellow.4" mt="sm">
                      This face belongs to a {String(face.person_lifecycle_status || "historical").toLowerCase()} identity and cannot be restored here.
                    </Text>
                  )}
                  <Group grow mt="md">
                    <Button
                      variant="default"
                      size="xs"
                      disabled={face.person_lifecycle_status !== "ACTIVE"}
                      onClick={() => onOpenPerson(face.person_id, { archived: false })}
                    >
                      View person
                    </Button>
                    <Button
                      variant="light"
                      size="xs"
                      leftSection={<IconRestore size={15} />}
                      disabled={face.person_lifecycle_status !== "ACTIVE"}
                      loading={busy}
                      onClick={() => run(face, () => onRestore(face.embedding_id, face.person_id))}
                    >
                      Restore
                    </Button>
                  </Group>
                  <Button
                    fullWidth
                    mt="xs"
                    color="red"
                    variant="subtle"
                    size="xs"
                    leftSection={<IconTrash size={15} />}
                    disabled={Boolean(busyId)}
                    onClick={() => setPendingPurge(face)}
                  >
                    Erase from live library
                  </Button>
                </Card>
              );
            })}
          </SimpleGrid>
        ) : (
          // Issue #122 A9: the search box is shared with People, so say when the search hides faces.
          <EmptyCard text={hiddenBySearch ? "No removed faces match the current search." : "No deleted faces. Removed faces will remain recoverable here for 30 days."} />
        )}
      </Box>
      <ConfirmDialog
        opened={Boolean(pendingPurge)}
        title="Erase this face?"
        message="This permanently erases the face sample and removes its linked recognition details. Events that retain a record of this face show “Face removed”. Event history and original media are kept. A safety backup is made first."
        note={{ tone: "caution", text: "Older backups may still contain this face." }}
        typed="ERASE"
        actionLabel="Erase face"
        onClose={() => setPendingPurge(null)}
        onConfirm={() => run(pendingPurge, () => onPurge(pendingPurge.embedding_id), true)}
      />
    </>
  );
}

function PeopleStatsStrip({ statistics, collection }) {
  const historical = collection === "archived" || collection === "bin";
  const stats = collection === "bin" ? [
    { label: "Profiles in this view", value: statistics.people_count || 0, icon: IconTrash, color: "gray" },
    { label: "Retained photos", value: Number(statistics.embedding_count || 0).toLocaleString(), icon: IconImageInPicture, color: "violet" },
  ] : historical ? [
    { label: "Archived records", value: statistics.people_count || 0, icon: IconArchive, color: "gray" },
    { label: "Retained photos", value: Number(statistics.embedding_count || 0).toLocaleString(), icon: IconImageInPicture, color: "violet" },
    { label: "Merged records", value: statistics.merged_count || 0, icon: IconSwitchHorizontal, color: "blue" },
    { label: "Archived today", value: statistics.archived_today_count || 0, icon: IconRefresh, color: "green" },
  ] : [
    { label: "Total people", value: statistics.people_count || 0, icon: IconUser, color: "teal" },
    { label: "With photos", value: statistics.with_photos_count || 0, icon: IconImageInPicture, color: "violet" },
    { label: "No photos", value: statistics.without_photos_count || 0, icon: IconUser, color: "indigo" },
    { label: "Favorites", value: statistics.favorite_count || 0, icon: IconStar, color: "yellow" },
    { label: "Seen in last 7 days", value: statistics.seen_last_7_days_count || 0, icon: IconEye, color: "blue" },
    { label: "Added today", value: statistics.added_today_count || 0, icon: IconRefresh, color: "blue" },
  ];
  return (
    <SimpleGrid cols={{ base: 2, sm: 3, lg: historical ? stats.length : 6 }} spacing="sm" className="people-stats-strip">
      {stats.map((item) => {
        const Icon = item.icon;
        return (
          <Paper key={item.label} withBorder radius="md" p="md" className="people-stat-card">
            <Group wrap="nowrap">
              <ThemeIcon size={42} radius="md" color={item.color} variant="light"><Icon size={24} /></ThemeIcon>
              <Box>
                <Text fw={900} size="xl">{item.value}</Text>
                <Text size="xs" c="dimmed">{item.label}</Text>
              </Box>
            </Group>
          </Paper>
        );
      })}
    </SimpleGrid>
  );
}

function PeopleResults({ people, groupBy, viewMode, canEdit, canDestroy, now, onOpen, onCopyId, onFavorite, onDelete, onRestore }) {
  const groups = useMemo(() => groupPeople(people, groupBy), [groupBy, people]);
  const [groupOverrides, setGroupOverrides] = useState(new Map());

  useEffect(() => { setGroupOverrides(new Map()); }, [groupBy]);

  const cards = (items) => (
    <Box className={viewMode === "list" ? "people-card-list" : "people-card-grid"}>
      {items.map((person) => {
        const lifecycleStatus = requirePersonContract(person).lifecycle_status;
        const isHistorical = lifecycleStatus !== "ACTIVE";
        return (
          <PersonCard
            key={person.person_id}
            person={person}
            favorite={Boolean(person.favorite)}
            viewMode={viewMode}
            canEdit={canEdit}
            canDestroy={canDestroy}
            now={now}
            onOpen={() => onOpen(person.person_id, {
              archived: isHistorical && lifecycleStatus !== "MERGED",
              merged: lifecycleStatus === "MERGED",
            })}
            onCopyId={onCopyId}
            onFavorite={() => onFavorite(person)}
            onDelete={(trigger) => onDelete(person, trigger)}
            onRestore={(trigger) => onRestore(person, trigger)}
          />
        );
      })}
    </Box>
  );

  if (groupBy === "none") return cards(people);
  const firstBatchGroups = new Set(people.slice(0, PEOPLE_BROWSE_BATCH_SIZE).map(person => groupLabelForPerson(person, groupBy)));
  const defaultOpenGroup = groups.find(group => firstBatchGroups.has(group.label))?.label;
  return (
    <Stack gap="xs" className="people-group-stack">
      {groups.map(group => {
        const closed = groupOverrides.get(group.label) ?? group.label !== defaultOpenGroup;
        return (
          <Paper key={group.label} withBorder radius="md" className="people-group-section">
            <Box
              component="button"
              type="button"
              className="people-group-header"
              onClick={() => setGroupOverrides(current => new Map(current).set(group.label, !closed))}
              aria-expanded={!closed}
            >
              <Group gap="sm" wrap="nowrap">
                <IconGlobe size={16} />
                <Text fw={900} size="sm">{group.label}</Text>
                <Badge variant="light" color="gray" size="sm">{group.people.length} {group.people.length === 1 ? "person" : "people"}</Badge>
              </Group>
              <IconChevronDown size={18} className={closed ? "" : "people-group-chevron--open"} />
            </Box>
            <Collapse expanded={!closed}>
              <Box className="people-group-content">{cards(group.people)}</Box>
            </Collapse>
          </Paper>
        );
      })}
    </Stack>
  );
}

function PersonCard({ person, favorite, viewMode, canEdit, canDestroy, now, onOpen, onCopyId, onFavorite, onDelete, onRestore }) {
  const moreActionsRef = useRef(null);
  const expired = person.recovery_status === "EXPIRED";
  const cardClass = `people-person-card${viewMode === "list" ? " people-person-card--list" : ""}${expired ? " people-person-card--expired" : ""}`;
  const lifecycleStatus = requirePersonContract(person).lifecycle_status;
  const historical = lifecycleStatus !== "ACTIVE";
  const canOpen = personAllows(person, "OPEN") || personAllows(person, "OPEN_CANONICAL") || (lifecycleStatus === "ARCHIVED" && personAllows(person, "VIEW_HISTORY"));
  const recoverable = person.recovery_status === "RECOVERABLE";
  const restoreFromBin = recoverable && personAllows(person, "RESTORE");
  const remainingHours = recoverable ? Math.ceil((Date.parse(person.restore_until) - (now || Date.now())) / 3_600_000) : 0;
  const openPerson = () => {
    if (canOpen) onOpen(person.person_id);
  };
  const toggleFavorite = (event) => {
    event.stopPropagation();
    onFavorite();
  };
  const sightings = sightingCount(person);
  const rank = profileValue(person, "rank");
  const priority = priorityDetails(person);
  const photoFallback = <span className="people-card-initials" aria-label="No photo on file">
    {person.name.trim().split(/\s+/).slice(0, 2).map(word => Array.from(word)[0]).join("").toLocaleUpperCase()}
  </span>;
  return (
    <Card withBorder radius="md" p="xs" className={cardClass}>
      <Stack gap="xs" align="stretch" className="people-person-card-inner">
        <Tooltip label={person.name} {...NAME_TOOLTIP_PROPS} events={{ hover: false, focus: canOpen, touch: false }}>
        <Box component={canOpen ? "button" : "div"} type={canOpen ? "button" : undefined} className="people-card-main" onClick={canOpen ? openPerson : undefined} aria-label={canOpen ? `${historical ? "Historical identity" : "Open"} ${person.name}` : undefined}>
          <Box className="people-card-image-wrap">
            {priority && <Badge color={priority.color} variant="light" size="xs" className="people-card-priority">{priority.label}</Badge>}
            <ImageFrame variant="peopleCard">
              <SafeImage
                src={person.representative_image ? mediaUrl(person.representative_image) : ""}
                alt={person.name}
                fit="cover"
                h="100%"
                fallback={photoFallback}
              />
            </ImageFrame>
          </Box>
          <Box miw={0} className="people-card-copy">
            <PersonName name={person.name} fw={600} focusable={!canOpen} />
            {historical && <Badge color="gray" variant="light" mt={4} style={{ flexShrink: 0 }}>{lifecycleStatusLabel(lifecycleStatus)}</Badge>}
            <Group gap="xs" mt={4} wrap="wrap">
              <Text size="xs" c="dimmed">{[rank, profileValue(person, "country")].filter(Boolean).join(" · ")}</Text>
            </Group>
            <Text size="xs" c="dimmed">{sightings ? `${plural(sightings, "sighting")} · ${lastSeenLabelForCard(person.last_seen_at, person.sighting_count)}` : "No sightings yet"}</Text>
            {person.representative_image && person.biometric_status !== "ENROLLED" && <Text size="xs" c="dimmed">No recognition-eligible photo</Text>}
            {recoverable && (
              <Text size="xs" c="dimmed" mt={5}>
                {remainingHours >= 24 ? `${plural(Math.ceil(remainingHours / 24), "day")} left`
                  : remainingHours > 1 ? `${plural(remainingHours, "hour")} left` : "Less than an hour left"}
              </Text>
            )}
            {expired && <Text size="xs" mt={5}>Non-recoverable — this profile cannot be restored.</Text>}
          </Box>
        </Box>
        </Tooltip>
        {!isBinned(person) && !historical && (canEdit || favorite) && <ActionIcon
          size="sm"
          radius="xl"
          color={favorite ? "yellow" : "teal"}
          variant="filled"
          className="people-card-star"
          aria-pressed={favorite}
          onClick={toggleFavorite}
          disabled={!canEdit}
          aria-label={favorite ? "Remove favorite" : "Add favorite"}
        >
          {favorite ? <IconStar size={15} fill="currentColor" /> : <IconStar size={15} />}
        </ActionIcon>}
        {!expired && (
          <Group justify="flex-end" wrap="nowrap" className={restoreFromBin ? "people-card-actions" : "people-card-menu"}>
            {restoreFromBin && (
              <Button fullWidth size="compact-xs" variant="subtle" leftSection={<IconRestore size={14} />} disabled={!canDestroy} onClick={(event) => { event.stopPropagation(); onRestore(event.currentTarget); }}>
                Restore
              </Button>
            )}
            <Menu withinPortal position="bottom-end">
              <Menu.Target>
                <ActionIcon ref={moreActionsRef} variant="subtle" onClick={(event) => event.stopPropagation()} aria-label="More actions"><IconDots size={16} /></ActionIcon>
              </Menu.Target>
              <Menu.Dropdown onClick={(event) => event.stopPropagation()}>
                <Menu.Item leftSection={<IconCopy size={14} />} onClick={() => onCopyId(person.person_id)}>
                  Copy ID
                </Menu.Item>
                {personAllows(person, "DELETE") && (
                  <>
                    <Menu.Divider />
                    <Menu.Item color="red" leftSection={<IconTrash size={14} />} disabled={!canDestroy} onClick={() => onDelete(moreActionsRef.current)}>
                      Delete Person…
                    </Menu.Item>
                  </>
                )}
              </Menu.Dropdown>
            </Menu>
          </Group>
        )}
      </Stack>
    </Card>
  );
}

function groupPeople(people, groupBy) {
  if (groupBy === "none") return [{ label: "All People", people }];
  const grouped = new Map();
  people.forEach((person) => {
    const label = groupLabelForPerson(person, groupBy);
    grouped.set(label, [...(grouped.get(label) || []), person]);
  });
  const preferredOrder = {
    priority: ["Important", "Suspicious", "Regular", "Unspecified Priority"],
    frequency: ["Very Frequent", "Frequent", "Occasional", "Rare", "Never Seen"],
    frequent: ["Frequently Seen", "Seen Occasionally", "Not Seen Yet"],
  }[groupBy];
  return [...grouped.entries()]
    .map(([label, groupedPeople]) => ({ label, people: groupedPeople }))
    .sort((left, right) => {
      if (preferredOrder) return preferredOrder.indexOf(left.label) - preferredOrder.indexOf(right.label);
      if (/^(Unknown|Unspecified)/.test(left.label)) return 1;
      if (/^(Unknown|Unspecified)/.test(right.label)) return -1;
      return compareText(left.label, right.label);
    });
}

function groupLabelForPerson(person, groupBy) {
  if (groupBy === "priority") return priorityDetails(person)?.label || (person.presentation?.priority_label === "REGULAR" ? "Regular" : "Unspecified Priority");
  if (groupBy !== "none") return person.presentation?.group_labels?.[groupBy] || "Unspecified";
  return "All People";
}

function profileValue(person, key) {
  return String(person?.metadata?.[key] || "").trim();
}

function compareText(left, right) {
  return String(left || "").localeCompare(String(right || ""), undefined, { sensitivity: "base" });
}

function daysSince(value) {
  const timestamp = new Date(value || 0).getTime();
  if (!timestamp) return Number.POSITIVE_INFINITY;
  return Math.max(0, (Date.now() - timestamp) / 86_400_000);
}

function sightingCount(person) {
  return Number(person?.sighting_count || 0);
}

// Summaries carry the server's priority label; a profile record carries the stored importance.
// The fallback mirrors api_payloads._priority_rank.
function priorityKey(person) {
  if (person.presentation?.priority_label) return person.presentation.priority_label;
  const importance = String(person.metadata?.importance || "").trim().toLowerCase();
  return ["important", "high"].includes(importance) ? "HIGH" : ["suspicious", "watch"].includes(importance) ? "WATCH" : null;
}

function priorityDetails(person) {
  return {
    HIGH: { label: "Important", color: "blue", tone: "info" },
    WATCH: { label: "Suspicious", color: "yellow", tone: "warn" },
  }[priorityKey(person)];
}

function lastSeenLabelForCard(value, sightingCount = 0) {
  if (!value && Number(sightingCount) > 0) return "Seen · date unknown";
  const days = daysSince(value);
  if (!Number.isFinite(days)) return "Never seen";
  if (days < 1) return "Seen today";
  const rounded = Math.floor(days);
  return `Seen ${rounded} day${rounded === 1 ? "" : "s"} ago`;
}

function PeopleGalleryView({
  active = true,
  toolbar,
  backLabel,
  canEdit,
  canDestroy,
  payload,
  mergedSource,
  people,
  selectedImage,
  onImage,
  onOpen,
  onBack,
  onCopyId,
  onSave,
  onSaveNotes,
  onQueryEncounters,
  onOpenEncounter,
  onShowInWorld,
  onCreateAssociation,
  onRetireAssociation,
  referenceActions,
  onCreateIdentifiedPerson,
  onOpenGraph,
  onFavorite,
  onSetRepresentative,
  onArchive,
  onRestore,
  onDelete,
  onPreviewMerge,
  onMerge,
  onPreviewMovePhoto,
  onMovePhoto,
  onDeletePhoto,
}) {
  const rankCountry = useRankCountry();
  const imageRecords = profileImageRecords(payload);
  const [imageSelection, setImageSelection] = useState(selectedImage);
  const [viewer, setViewer] = useState(null);
  const viewerTrigger = useRef(null);
  const [activeTab, setActiveTab] = useState("overview");
  const [selectedConnectionId, setSelectedConnectionId] = useState(null);
  const connectionTrigger = useRef(null);
  const [referenceOpen, setReferenceOpen] = useState(false);
  const [referenceAdding, setReferenceAdding] = useState(false);
  const [personEvents, setPersonEvents] = useState({ events: [], next_cursor: null });
  const sightingFocusAnchor = useRef(null);
  const sightingRowsRef = useRef(null);
  const sightingsTabRef = useRef(null);
  const [sightingFocusRequest, setSightingFocusRequest] = useState(null);
  const [eventsLoading, setEventsLoading] = useState(false);
  const [eventsError, setEventsError] = useState("");
  const [eventsRetry, setEventsRetry] = useState(0);
  const [personEventFilters, setPersonEventFilters] = useState({ search: "", date_from: "", date_to: "", location: "", context: "", person_status: "" });
  const [personEventPageCursors, setPersonEventPageCursors] = useState([""]);
  const [editOpen, setEditOpen] = useState(false);
  const [notesEditOpen, setNotesEditOpen] = useState(false);
  const [managementDialog, setManagementDialog] = useState(null);
  const [mergePreview, setMergePreview] = useState(null);
  const [mergeError, setMergeError] = useState("");
  const moreActionsRef = useRef(null);
  const restoreMoreFocus = () => { if (active) moreActionsRef.current?.focus({ preventScroll: true }); };
  const mergeDisclosureRef = useRef(null);
  // After Review merge, keep the consequences in view right above the final action.
  useEffect(() => {
    if (mergePreview) mergeDisclosureRef.current?.scrollIntoView({ block: "nearest" });
  }, [mergePreview]);
  const [managementSample, setManagementSample] = useState(null);
  const [managementConflict, setManagementConflict] = useState(null);
  const [targetPersonId, setTargetPersonId] = useState("");
  const [mergeQuery, setMergeQuery] = useState("");
  const [movePreview, setMovePreview] = useState(null);
  const [moveChoices, setMoveChoices] = useState({});
  const [moveError, setMoveError] = useState("");
  const moveAttempt = useRef(null);
  const [actionBusy, setActionBusy] = useState(false);
  const normalizedPerson = requirePersonContract(payload.person);
  const profileNote = payload.profile_note || { content: "", mentioned_person_ids: [], mentions: [] };
  const [notesDraft, setNotesDraft] = useState(profileNote.content);
  const [notesBusy, setNotesBusy] = useState(false);
  const [selectedNoteMentionIds, setSelectedNoteMentionIds] = useState(profileNote.mentioned_person_ids || []);
  const [notePlaceholderOpen, setNotePlaceholderOpen] = useState(false);
  const notePlaceholderName = useRef(null);
  const noteTemporary = useTemporaryName({ enabled: active && notePlaceholderOpen });
  const [notePlaceholderBusy, setNotePlaceholderBusy] = useState(false);
  const [notePlaceholderValues, setNotePlaceholderValues] = useState(() => newPlaceholderValues());
  const [notePlaceholderErrors, setNotePlaceholderErrors] = useState({});
  useEffect(() => { if (!notePlaceholderOpen) setNotePlaceholderErrors({}); }, [notePlaceholderOpen]);
  const lifecycleStatus = normalizedPerson.lifecycle_status;
  const archived = lifecycleStatus !== "ACTIVE";
  const canEditNotes = canEdit && personAllows(payload.person, "EDIT_NOTES");
  const canRestore = lifecycleStatus === "ARCHIVED";
  const mergedInto = normalizedPerson.canonical_person_id || "";
  const favorite = Boolean(payload.person.favorite || payload.person.metadata?.favorite);
  const selectedRecord = selectedPhotoRecord(imageRecords, imageSelection);
  const photosByKey = viewer?.keys && new Map(imageRecords.map(record => [record.key, record]));
  const viewerRecords = viewer?.keys
    ? viewer.keys.map(key => photosByKey.get(key)).filter(Boolean)
    : imageRecords;
  const representativePath = payload.person.representative_image;
  const representativeRecord = representativePath
    ? imageRecords.find(record => record.embeddingId === payload.person.metadata?.representative_embedding_id
      && [record.path, record.thumbPath].includes(representativePath)) || selectedPhotoRecord(imageRecords, representativePath)
    : null;
  const summaryProfile = personProfile(payload);
  const latestSightings = payload.sightings || [];
  const recentSightings = latestSightings.slice(0, 3);
  const latestSightingLabel = lastSeenLabel(latestSightings[0]);
  const earliestSighting = latestSightings.slice().reverse().find(sighting => sighting.date);
  const recordedSightings = payload.person.sighting_count ?? latestSightings.length;
  const activity = payload.activity || [];
  const relationships = payload.relationships || [];
  // One row per connected person, as in World: separate evidence relationships (for example a
  // co-observation and a one-way note mention) are shown together with their combined evidence.
  const connections = personConnections(relationships);
  const activeMentionQuery = noteMentionQuery(notesDraft);
  const noteMentionSuggestions = useMemo(() => {
    if (!notesEditOpen || activeMentionQuery.length < 3) return [];
    const normalized = activeMentionQuery.toLocaleLowerCase();
    return people.filter((candidate) => (
      candidate.person_id !== payload.person.person_id
      && personAllows(candidate, "OPEN")
      && [candidate.name, candidate.person_id, candidate.metadata?.rank, candidate.metadata?.country]
        .filter(Boolean)
        .some((value) => String(value).toLocaleLowerCase().includes(normalized))
    )).slice(0, 6);
  }, [activeMentionQuery, notesEditOpen, payload.person.person_id, people]);
  const noteMentionHasExactPerson = activeMentionQuery.length >= 3 && people.some(
    (candidate) => candidate.name.trim().toLocaleLowerCase() === activeMentionQuery.toLocaleLowerCase(),
  );
  const noteMentionCanCreate = notesEditOpen
    && activeMentionQuery.length >= 3
    && !noteMentionHasExactPerson;
  const noteMentionDirectory = useMemo(() => {
    const directory = new Map();
    for (const person of people) directory.set(person.person_id, person);
    for (const mention of profileNote.mentions || []) {
      if (!directory.has(mention.raw_person_id)) {
        directory.set(mention.raw_person_id, mention.person || {
          person_id: mention.raw_person_id,
          name: mention.display_name || mention.raw_person_id,
        });
      }
    }
    return directory;
  }, [people, JSON.stringify(profileNote.mentions || [])]);
  const selectedNoteMentions = useMemo(() => selectedNoteMentionIds
    .map((personId) => noteMentionDirectory.get(personId) || { person_id: personId, name: personId }), [JSON.stringify(selectedNoteMentionIds), noteMentionDirectory]);
  const [editValues, setEditValues] = useState(summaryProfile);
  const [editErrors, setEditErrors] = useState({});
  useEffect(() => { if (!editOpen) setEditErrors({}); }, [editOpen]);

  useEffect(() => {
    setActiveTab("overview");
    setPersonEvents({ events: [], next_cursor: null });
    setPersonEventPageCursors([""]);
    setEditOpen(false);
    setNotesEditOpen(false);
    setNotePlaceholderOpen(false);
    setManagementDialog(null);
    setManagementConflict(null);
    setTargetPersonId("");
    setSelectedNoteMentionIds(profileNote.mentioned_person_ids || []);
  }, [payload.person.person_id]);

  useEffect(() => {
    if (!active || activeTab !== "sightings" || !onQueryEncounters) return;
    let currentRequest = true;
    const focusAnchor = sightingFocusAnchor.current;
    setEventsLoading(true);
    setEventsError("");
    onQueryEncounters({ person_id: payload.person.person_id, ...personEventFilters, cursor: personEventPageCursors.at(-1) })
      .then((page) => { if (currentRequest) setPersonEvents(page); })
      .catch(error => { if (currentRequest) setEventsError(error.message || "Events are unavailable."); })
      .finally(() => {
        if (!currentRequest) return;
        setEventsLoading(false);
        if (focusAnchor && sightingFocusAnchor.current === focusAnchor) {
          sightingFocusAnchor.current = null;
          setSightingFocusRequest(focusAnchor);
        }
      });
    return () => { currentRequest = false; };
  }, [active, activeTab, onQueryEncounters, payload.person.person_id, JSON.stringify(personEventFilters), JSON.stringify(personEventPageCursors), eventsRetry]);

  useEffect(() => {
    if (!active || !sightingFocusRequest) return;
    setSightingFocusRequest(null);
    const { observationId, personId } = sightingFocusRequest;
    const row = sightingRowsRef.current?.querySelector(`[data-sighting-id="${CSS.escape(observationId)}"]`);
    const mention = personId && row?.querySelector(`[data-sighting-mention-id="${CSS.escape(personId)}"]`);
    (mention || row?.querySelector(".people-sighting-row") || sightingsTabRef.current)?.focus();
  }, [active, sightingFocusRequest]);

  const openSightingMention = async (observationId, personId) => {
    if (personId === payload.person.person_id) return;
    const anchor = { observationId, personId };
    sightingFocusAnchor.current = anchor;
    if (!await onOpen?.(personId) && sightingFocusAnchor.current === anchor) {
      sightingFocusAnchor.current = null;
    }
  };

  const changePersonEventFilter = (field, value) => {
    setPersonEventFilters(current => ({ ...current, [field]: value }));
    setPersonEventPageCursors([""]);
  };

  useEffect(() => {
    setNotesDraft(profileNote.content);
    setSelectedNoteMentionIds(profileNote.mentioned_person_ids || []);
  }, [payload.person.person_id, profileNote.content, JSON.stringify(profileNote.mentioned_person_ids || [])]);

  const openProfileEdit = () => {
    setEditValues({ ...summaryProfile, editorName: "" });
    setEditOpen(true);
  };
  const openNotesEdit = () => {
    setNotesDraft(profileNote.content);
    setSelectedNoteMentionIds(profileNote.mentioned_person_ids || []);
    setNotesEditOpen(true);
  };
  const cancelNotesEdit = () => {
    setNotesDraft(profileNote.content);
    setSelectedNoteMentionIds(profileNote.mentioned_person_ids || []);
    setNotesEditOpen(false);
  };
  const openNotePlaceholder = () => {
    setNotePlaceholderValues(newPlaceholderValues(activeMentionQuery));
    setNotePlaceholderOpen(true);
  };

  useEffect(() => {
    setEditValues({ ...summaryProfile, editorName: "" });
  }, [
    payload.person.person_id,
    payload.person.name,
    payload.person.metadata?.rank,
    payload.person.metadata?.country,
    payload.person.metadata?.importance,
    JSON.stringify(payload.person.tags || payload.person.metadata?.tags || []),
  ]);

  const updateEditValue = (field, value) => {
    setEditErrors((current) => ({ ...current, [field]: undefined }));
    setEditValues((current) => ({ ...current, [field]: value }));
  };
  const saveEdit = async (event) => {
    event.preventDefault();
    const required = rankCountry ? [
      ...PROFILE_REQUIRED,
      ...(payload.person.metadata?.rank ? [["rank", "Rank"]] : []),
      ...(payload.person.metadata?.country ? [["country", "Country"]] : []),
    ] : PROFILE_REQUIRED;
    const missing = requiredFieldErrors(editValues, required);
    setEditErrors(missing);
    if (Object.keys(missing).length) return;
    try {
      if (await onSave(editValues)) setEditOpen(false);
    } catch (error) {
      if (error?.reason === "placeholder_name_taken") {
        setEditErrors((current) => ({ ...current, name: `${error.message} Nothing was saved.` }));
        return;
      }
      console.error(error);
    }
  };
  const updateNotesDraft = (value) => {
    setNotesDraft(value);
  };
  const removeNoteMention = (personId) => {
    setSelectedNoteMentionIds((current) => current.filter((item) => item !== personId));
  };
  const saveNotes = async () => {
    if (notesBusy) return false;
    const previousNotes = profileNote.content;
    const previousMentionIds = profileNote.mentioned_person_ids || [];
    const effectiveMentionIds = noteMentionIdsForContent(notesDraft, selectedNoteMentionIds);
    if (notesDraft.trim() === previousNotes && sameIds(effectiveMentionIds, previousMentionIds)) {
      setNotesEditOpen(false);
      return false;
    }
    setNotesBusy(true);
    try {
      const result = await onSaveNotes(
        payload.person.person_id, notesDraft, previousNotes, effectiveMentionIds,
      );
      if (result?.updated) {
        setNotesDraft(result.notes);
        setSelectedNoteMentionIds(result.mentioned_person_ids || []);
        setNotesEditOpen(false);
      }
      return Boolean(result?.updated);
    } finally {
      setNotesBusy(false);
    }
  };
  const selectPhoto = (path) => {
    setImageSelection(path);
    onImage(path);
    setActiveTab("photos");
  };
  const navigateViewer = (record) => {
    if (viewer.keys) selectPhoto(record.key);
    setViewer({ ...viewer, key: record.key });
  };
  const openViewer = (key, trigger, { keys, original = false } = {}) => {
    viewerTrigger.current = trigger;
    setViewer({ key, keys, original });
  };
  const restoreViewerFocus = () => {
    if (viewer) return;
    const trigger = viewerTrigger.current;
    viewerTrigger.current = null;
    if (active && trigger?.isConnected) trigger.focus({ preventScroll: true });
  };
  const selectSightingPhoto = (detail) => {
    const matchingSource = imageRecords.filter(item => [item.path, item.thumbPath].includes(detail.image_path));
    const record = detail.embedding_id
      ? matchingSource.find(item => item.embeddingId === detail.embedding_id) || matchingSource.find(item => !item.embeddingId)
      : matchingSource.length === 1 && matchingSource[0];
    if (record) selectPhoto(record.key);
  };
  const changeTab = value => setActiveTab(value || "overview");
  const openConnection = (id, trigger) => {
    connectionTrigger.current = trigger;
    setSelectedConnectionId(id);
  };
  const closeConnection = () => {
    setSelectedConnectionId(null);
    const trigger = connectionTrigger.current;
    connectionTrigger.current = null;
    requestAnimationFrame(() => trigger?.focus({ preventScroll: true }));
  };
  const targetOptions = people
    .filter((person) => person.person_id !== payload.person.person_id && personAllows(person, "OPEN"))
    .map((person) => ({
      value: person.person_id,
      label: `${person.name} · ${person.embedding_count || 0} photos`,
    }));
  const mergeTarget = people.find((person) => person.person_id === targetPersonId);
  const mergeCandidates = people
    .filter((person) => person.person_id !== payload.person.person_id && personAllows(person, "OPEN")
      && (!mergeQuery.trim() || `${person.name} ${person.metadata?.rank || ""} ${person.metadata?.country || ""}`.toLowerCase().includes(mergeQuery.trim().toLowerCase())))
    .slice(0, 30);
  const runManagement = async (action, rethrow = false) => {
    if (actionBusy) return;
    setManagementConflict(null);
    setActionBusy(true);
    try {
      await action();
      setManagementDialog(null);
      setTargetPersonId("");
    } catch (error) {
      if (error.code === "encounter_relation_conflict" && error.payload?.observation_id) {
        setManagementConflict(error.payload.observation_id);
      }
      console.error(error);
      if (rethrow) throw error;
    } finally {
      setActionBusy(false);
    }
  };

  const resetPhotoMoveReview = () => {
    setMovePreview(null);
    setMoveChoices({});
    moveAttempt.current = null;
  };
  const closePhotoMove = () => {
    resetPhotoMoveReview();
    setMoveError("");
    setTargetPersonId("");
    setManagementDialog(null);
  };
  const submitPhotoMove = async () => {
    if (actionBusy || !targetPersonId || !managementSample?.embeddingId) return;
    setActionBusy(true);
    setMoveError("");
    try {
      if (!moveAttempt.current) {
        const preview = movePreview || await onPreviewMovePhoto(managementSample.embeddingId, targetPersonId);
        const pairs = photoMovePairs(preview);
        if (!movePreview && pairs.length) {
          setMovePreview(preview);
          return;
        }
        if (pairs.some((pair) => !moveChoices[pair.key])) return;
        const decisions = pairs.map((pair) => ({
          observation_id: pair.observation_id,
          first_person_id: pair.first_person_id,
          second_person_id: pair.second_person_id,
          disposition: moveChoices[pair.key],
        }));
        moveAttempt.current = { preview, decisions };
      }
      const { preview, decisions } = moveAttempt.current;
      await onMovePhoto(payload.person.person_id, managementSample.embeddingId, targetPersonId, preview, decisions);
      closePhotoMove();
    } catch (error) {
      if (error.status >= 400 && error.status < 500) resetPhotoMoveReview();
      if (!error.notified) {
        setMoveError(moveAttempt.current
          ? "The result is unknown. Try again to check this same move."
          : error.message);
      }
    } finally {
      setActionBusy(false);
    }
  };

  return (
    <Stack className="people-profile-shell">
      {referenceActions && <RecognitionReferences opened={active && referenceOpen} onClose={() => setReferenceOpen(false)}
        person={payload.person} data={payload.recognition_references} actions={referenceActions}
        canMutate={canEdit && lifecycleStatus === "ACTIVE"} startAdding={referenceAdding} />}
      {active && toolbar && createPortal(<Group justify="space-between" gap="xs" wrap="nowrap" className="people-profile-topbar">
        <Group gap={6}>
          <ActionIcon variant="subtle" onClick={onBack} aria-label={backLabel}><IconArrowLeft size={18} /></ActionIcon>
          <Text size="xs" c="dimmed">People</Text><Text size="xs" c="dimmed">/</Text>
          <Title order={1} className="people-profile-breadcrumb">{payload.person.name}</Title>
        </Group>
          <Group gap="xs">
            {!archived && (canEdit || favorite) && <ActionIcon className="people-profile-favorite" variant="subtle" color={favorite ? "yellow" : "gray"} size="sm"
              onClick={() => onFavorite(payload.person.person_id, !favorite)} disabled={!canEdit}
              aria-label={favorite ? "Remove favorite" : "Add favorite"}>
              <IconStar size={16} fill={favorite ? "currentColor" : "none"} />
            </ActionIcon>}
          {canEdit && personAllows(payload.person, "EDIT") && <Button size="xs" variant="default" leftSection={<IconEdit size={14} />} onClick={openProfileEdit}>Edit</Button>}
          {canRestore && canDestroy && <Button size="xs" onClick={() => setManagementDialog("restore")}>Restore</Button>}
          <Menu withinPortal position="bottom-end" returnFocus>
            <Menu.Target><ActionIcon ref={moreActionsRef} variant="subtle" aria-label="More"><IconDots size={18} /></ActionIcon></Menu.Target>
            <Menu.Dropdown>
              <Menu.Item leftSection={<IconChartDots size={14} />} onClick={() => onOpenGraph(payload.person.person_id)}>Open Person Graph</Menu.Item>
              <Menu.Item leftSection={<IconGlobe size={14} />} disabled={archived} onClick={() => onShowInWorld?.(payload.person)}>Show in World</Menu.Item>
              <Menu.Item leftSection={<IconCopy size={14} />} onClick={() => onCopyId(payload.person.person_id)}>Copy ID</Menu.Item>
              <Menu.Item leftSection={<IconPhoto size={14} />} onClick={() => afterMenuReturnsFocus(() => { setReferenceAdding(false); setReferenceOpen(true); })}>Reference photos…</Menu.Item>
              {canEdit && personAllows(payload.person, "EDIT") && <>
                <Menu.Divider />
                <Menu.Item leftSection={<IconNotes size={14} />} onClick={openNotesEdit}>Edit notes</Menu.Item>
                <Menu.Item leftSection={<IconStar size={14} />} onClick={() => onFavorite(payload.person.person_id, !favorite)}>{favorite ? "Remove favorite" : "Add favorite"}</Menu.Item>
              </>}
              {canDestroy && personAllows(payload.person, "MERGE") && <Menu.Item leftSection={<IconSwitchHorizontal size={14} />} onClick={() => { setTargetPersonId(""); setMergePreview(null); setMergeError(""); setManagementConflict(null); setManagementDialog("merge"); }}>Merge into another person</Menu.Item>}
              {canDestroy && personAllows(payload.person, "ARCHIVE") && <Menu.Item leftSection={<IconArchive size={14} />} onClick={() => setManagementDialog("archive")}>Archive person</Menu.Item>}
              {canDestroy && personAllows(payload.person, "DELETE") && <><Menu.Divider /><Menu.Item color="red" leftSection={<IconTrash size={14} />} onClick={() => setManagementDialog("delete-profile")}>Delete Person…</Menu.Item></>}
            </Menu.Dropdown>
          </Menu>
        </Group>
      </Group>, toolbar)}
      {mergedSource && <Alert role="status" color="blue" icon={<IconSwitchHorizontal size={16} />}>
        {mergedSource.name} was merged into {payload.person.name}.
      </Alert>}
      <Group align="flex-start" wrap="nowrap" className="people-profile-hero">
        <ProfilePhoto path={representativePath} name={payload.person.name} onOpen={representativeRecord
          ? (event) => openViewer(representativeRecord.key, event.currentTarget, {
            original: representativePath === representativeRecord.path,
          })
          : undefined}
          onAdd={!representativePath && canEdit && !archived ? () => { setReferenceAdding(true); setReferenceOpen(true); } : undefined} />
        <Box miw={0} className="people-profile-heading">
          <Group gap="xs" align="center">
            <Title order={2} size="h3" style={{ overflowWrap: "anywhere" }}>{payload.person.name}</Title>
            {priorityDetails(payload.person) && <SfTag tone={priorityDetails(payload.person).tone}>{priorityDetails(payload.person).label}</SfTag>}
            {archived && <SfTag>{lifecycleStatusLabel(lifecycleStatus)}</SfTag>}
          </Group>
          {rankCountry && <Group gap="xs" mt={4}>
            <Text size="sm">{summaryProfile.rank || "Unknown role"}</Text>
            <Text size="sm" c="dimmed">·</Text>
            <Text size="sm">{summaryProfile.country || "Unknown country"}</Text>
          </Group>}
          {(payload.person.tags || payload.person.metadata?.tags || []).length > 0 && (
            <Group gap={5} mt={7}>
              {(payload.person.tags || payload.person.metadata?.tags || []).map((tag) => (
                <Badge key={tag} size="sm" color="gray" variant="light">{tag}</Badge>
              ))}
            </Group>
          )}
          <dl className="people-profile-facts">
            <div><dt>Last seen</dt><dd>{[latestSightingLabel, latestSightings[0]?.place_seen].filter(Boolean).join(" · ")}</dd></div>
            <div><dt>Sightings</dt><dd>{recordedSightings}</dd></div>
            <div><dt>Photos</dt><dd>{imageRecords.length}</dd></div>
            <div><dt>Connections</dt><dd>{connections.length}</dd></div>
            <div><dt>First recorded</dt><dd>{compactChangeDate(earliestSighting ? earliestSighting.date + "T00:00:00" : payload.person.created_at, { dateOnly: true })}</dd></div>
          </dl>
          {payload.person.biometric_status !== "ENROLLED" && <Group className="profile-recognition-note" gap="xs" justify="space-between">
            <Text size="sm">{payload.person.representative_image ? "This portrait is kept as evidence. Recognition needs an eligible photo." : "Without an eligible face, recognition cannot suggest this person."}</Text>
            {representativePath && canEdit && !archived && <Button size="xs" variant="default" onClick={() => { setReferenceAdding(true); setReferenceOpen(true); }}>Add Face</Button>}
          </Group>}
        </Box>
      </Group>

      {!canEdit && !archived && <Text size="xs" c="dimmed">Read-only access: profile editing, notes, face management and relationship changes require the appropriate role.</Text>}
      <Tabs value={activeTab} onChange={changeTab} className="people-profile-tabs" keepMounted={false} keepMountedMode="display-none">
        <Tabs.List>
          <Tabs.Tab value="overview">Overview</Tabs.Tab>
          <Tabs.Tab value="photos" aria-label={`Photos (${imageRecords.length})`}>Photos<span aria-hidden="true" className="people-tab-count">{imageRecords.length}</span></Tabs.Tab>
          <Tabs.Tab ref={sightingsTabRef} value="sightings" aria-label={`Sightings (${recordedSightings})`}>Sightings<span aria-hidden="true" className="people-tab-count">{recordedSightings}</span></Tabs.Tab>
          <Tabs.Tab value="associations" aria-label={`Connections (${connections.length})`}>Connections<span aria-hidden="true" className="people-tab-count">{connections.length}</span></Tabs.Tab>
          <Tabs.Tab value="changes">History</Tabs.Tab>
        </Tabs.List>
        <Box className="people-profile-tab-content">
        <Tabs.Panel value="overview">
          <PeopleProfileOverview
            profile={summaryProfile}
            person={payload.person}
            note={profileNote}
            canEditNotes={canEditNotes}
            onEditNotes={openNotesEdit}
            onOpen={onOpen}
            people={people}
            relationships={connections}
            onOpenGraph={onOpenGraph}
            onOpenConnection={openConnection}
            onPhoto={openViewer}
            onAllPhotos={() => changeTab("photos")}
            onOpenEncounter={onOpenEncounter}
            imageRecords={imageRecords}
            latestSightings={latestSightings}
            recentSightings={recentSightings}
            recentSightingNotes={payload.recent_sighting_notes}
            sightingCount={recordedSightings}
            onSighting={selectSightingPhoto}
            onSightings={() => changeTab("sightings")}
          />
        </Tabs.Panel>
        <Tabs.Panel value="photos" keepMounted>
          <PeopleProfilePhotos
            onOpenViewer={openViewer}
            payload={payload}
            canEdit={canEdit}
            canDestroy={canDestroy}
            records={imageRecords}
            selectedRecord={selectedRecord}
            details={payload.details}
            onImage={selectPhoto}
            onOpenEncounter={onOpenEncounter}
            onReferences={() => { setReferenceAdding(false); setReferenceOpen(true); }}
            people={people}
            archived={archived}
            representativeEmbeddingId={representativeRecord?.embeddingId}
            onSetRepresentative={() => selectedRecord && onSetRepresentative(payload.person.person_id, selectedRecord.embeddingId)}
            onMove={() => { setManagementSample(selectedRecord); setManagementDialog("move-photo"); }}
            onDelete={() => { setManagementSample(selectedRecord); setManagementDialog("delete-photo"); }}
          />
        </Tabs.Panel>
        <Tabs.Panel value="sightings">
          <Stack mt="md" gap="sm">
            <Group justify="space-between" gap="xs">
              <SegmentedControl size="xs" className="people-sighting-status" aria-label="Status" data={[{ value: "ALL", label: "All" }, { value: "PRESENT", label: "Present only" }, { value: "MENTIONED", label: "Mentioned only" }, { value: "BOTH", label: "Present + Mentioned" }]} value={personEventFilters.person_status || "ALL"} onChange={value => changePersonEventFilter("person_status", value === "ALL" ? "" : value)} />
              {!eventsLoading && !eventsError && <Text size="xs" c="dimmed" aria-live="polite">{personEvents.events.length} shown</Text>}
            </Group>
            <div className="people-sighting-filters">
              <TextInput size="xs" label="Event or location" value={personEventFilters.search} onChange={event => changePersonEventFilter("search", event.currentTarget.value)} />
              <TextInput size="xs" type="date" label="From date" value={personEventFilters.date_from} onChange={event => changePersonEventFilter("date_from", event.currentTarget.value)} />
              <TextInput size="xs" type="date" label="To date" value={personEventFilters.date_to} onChange={event => changePersonEventFilter("date_to", event.currentTarget.value)} />
              <TextInput size="xs" label="Location" placeholder="Any place" value={personEventFilters.location} onChange={event => changePersonEventFilter("location", event.currentTarget.value)} />
              <Select size="xs" clearable label="Context" placeholder="Any context" data={[{ value: "ordinary", label: "Ordinary / small" }, { value: "public", label: "Public / group" }, { value: "unknown", label: "Unknown" }]} value={personEventFilters.context || null} onChange={value => changePersonEventFilter("context", value || "")} />
            </div>
            {eventsLoading && <Loader size="sm" aria-label="Loading sightings" />}
            {eventsError && <Alert color="red" role="alert">{eventsError}<Button size="xs" variant="subtle" onClick={() => setEventsRetry(value => value + 1)}>Try again</Button></Alert>}
            {!eventsError && !eventsLoading && personEvents.events.length > 0 && <Paper ref={sightingRowsRef} withBorder className="people-profile-rows">
            {personEvents.events.map(event => {
              const frame = event.person_media?.[0];
              const recordedCount = event.person_media_individual_count;
              return (
                <div key={event.observation_id} className="people-sighting-entry" data-sighting-id={event.observation_id}>
                  <button type="button" className="people-overview-row people-sighting-row" onClick={async () => {
                    const anchor = { observationId: event.observation_id };
                    sightingFocusAnchor.current = anchor;
                    if (!await onOpenEncounter?.(event.observation_id) && sightingFocusAnchor.current === anchor) {
                      sightingFocusAnchor.current = null;
                    }
                  }}>
                    {frame && <SafeImage src={mediaUrl(frame)} alt="Recorded Event source" w={60} h={46} radius="sm" fit="cover" />}
                    <span className="people-sighting-copy">
                      <Text component="span" display="block" size="sm" fw={600}>{event.occasion || "Unnamed Event"}</Text>
                      <Text component="span" display="block" size="xs" c="dimmed">{eventDateTime(event)} · {event.location || "Location unknown"}{event.context !== "unknown" && ` · ${event.context === "public" ? "Public / group" : "Ordinary / small"}`}{recordedCount != null && ` · ${plural(recordedCount, "individual")}`}</Text>
                      {!!event.sighting_notes?.length && <Text component="span" display="block" size="xs">Sighting note · {event.sighting_notes.join(" · ")}</Text>}
                      {event.person_status !== "PRESENT" && event.event_notes && <Text component="span" display="block" size="xs">Event Note · {event.event_notes}</Text>}
                    </span>
                    {event.person_status !== "MENTIONED" && <SightingParticipants
                      ids={event.participant_ids}
                      currentPersonId={payload.person.person_id}
                      people={people}
                    />}
                    <Badge size="xs" className="people-sighting-status-badge" data-status={event.person_status}>
                      {event.person_status === "BOTH" ? "Present + Mentioned" : event.person_status === "PRESENT" ? "Present" : "Mentioned · not present"}
                    </Badge>
                    <IconChevronRight size={14} aria-hidden="true" />
                  </button>
                  <SightingMentionLinks notes={event.sighting_note_details || []} onOpen={personId => openSightingMention(event.observation_id, personId)} />
                </div>
              );
            })}
            </Paper>}
            {!eventsError && !eventsLoading && !personEvents.events?.length && <ProfileEmpty icon={IconCalendar} title={recordedSightings ? "No matching Events" : "No sightings to show"}>Present lists Events where this person was recorded. Mentioned lists Events whose notes name them.</ProfileEmpty>}
            {(personEventPageCursors.length > 1 || personEvents.next_cursor) && <Group>
              <Button size="xs" variant="default" disabled={eventsLoading || personEventPageCursors.length < 2} onClick={() => setPersonEventPageCursors((current) => current.slice(0, -1))}>Previous</Button>
              <Button size="xs" variant="default" disabled={eventsLoading || Boolean(eventsError) || !personEvents.next_cursor} onClick={() => setPersonEventPageCursors((current) => [...current, personEvents.next_cursor])}>Next</Button>
            </Group>}
          </Stack>
        </Tabs.Panel>
        <Tabs.Panel value="associations" keepMounted>
          <PeopleProfileAssociations
            active={active && ["overview", "associations"].includes(activeTab)}
            selectedId={selectedConnectionId}
            onSelect={openConnection}
            onClose={closeConnection}
            person={payload.person}
            people={people}
            canEdit={canEdit && !archived}
            onCreate={onCreateAssociation}
            onRetire={onRetireAssociation}
            associations={connections}
            evidenceRelationships={payload.intelligence?.relationships}
            sightings={latestSightings}
            profileNote={profileNote}
            onOpenEncounter={onOpenEncounter}
            onOpen={onOpen}
            onOpenGraph={onOpenGraph}
          />
        </Tabs.Panel>
        <Tabs.Panel value="changes">
          <PeopleProfileChanges activity={activity} createdAt={payload.person.created_at} sightings={latestSightings} onOpenEncounter={onOpenEncounter} />
        </Tabs.Panel>
        </Box>
      </Tabs>
      <PeoplePhotoViewer
        opened={active && Boolean(viewer)}
        personName={payload.person.name}
        records={viewerRecords}
        selectedKey={viewer?.key}
        showOriginal={viewer?.original}
        onToggleOriginal={() => setViewer({ ...viewer, original: !viewer.original })}
        onNavigate={navigateViewer}
        onOpenEncounter={onOpenEncounter}
        onClose={() => setViewer(null)}
        onExitTransitionEnd={restoreViewerFocus}
      />

      <Modal opened={active && editOpen} onClose={() => setEditOpen(false)} centered size={520} title="Edit details" className="people-edit-sheet">
        <form onSubmit={saveEdit} noValidate>
          <Stack>
            <PeopleEditableFields values={editValues} errors={editErrors} onChange={updateEditValue} />
            <Group justify="flex-end" mt="md">
              <Button variant="default" type="button" onClick={() => setEditOpen(false)}>Cancel</Button>
              <Button type="submit">Save Changes</Button>
            </Group>
          </Stack>
        </form>
      </Modal>

      <Modal opened={active && notesEditOpen} closeOnEscape={!notePlaceholderOpen} trapFocus={!notePlaceholderOpen} onClose={() => !notesBusy && cancelNotesEdit()} centered size={560} title="Edit notes" className="people-edit-sheet">
        <Stack>
          <Textarea
            data-autofocus
            autosize
            minRows={7}
            maxRows={16}
            label="Notes"
            description="Type @ and at least three characters to mention a person"
            value={notesDraft}
            disabled={notesBusy}
            placeholder="Add a short summary or detail about this person"
            onChange={(event) => updateNotesDraft(event.currentTarget.value)}
          />
          {selectedNoteMentions.length > 0 && (
            <Box>
              <Text size="xs" fw={700}>Selected mentions</Text>
              <Group gap={6} mt={4}>
                {selectedNoteMentions.map((person) => (
                  <Button
                    key={person.person_id}
                    type="button"
                    size="compact-xs"
                    variant="light"
                    color="gray"
                    rightSection={<IconX size={12} />}
                    aria-label={`Remove mention ${person.name}`}
                    onClick={() => removeNoteMention(person.person_id)}
                  >
                    @{person.name}
                  </Button>
                ))}
              </Group>
            </Box>
          )}
          {(noteMentionSuggestions.length > 0 || noteMentionCanCreate) && (
            <Stack gap={4} className="people-note-mention-suggestions">
              {noteMentionSuggestions.map((candidate) => (
                <Paper
                  key={candidate.person_id}
                  withBorder
                  radius="md"
                  p="xs"
                  component="button"
                  type="button"
                  className="mantine-click-card"
                  onClick={() => {
                    setNotesDraft((current) => replaceNoteMentionQuery(current, candidate.name));
                    setSelectedNoteMentionIds((current) => current.includes(candidate.person_id)
                      ? current
                      : [...current, candidate.person_id]);
                  }}
                >
                  <AssociationIdentity person={candidate} />
                </Paper>
              ))}
              {noteMentionCanCreate && (
                <Paper withBorder radius="md" p="xs">
                  <Group justify="space-between" gap="md" wrap="nowrap">
                    <Box>
                      <Text size="sm" fw={700}>No exact person named “{activeMentionQuery}”</Text>
                      <Text size="xs" c="dimmed">Create a profile without a photograph, then mention it here.</Text>
                    </Box>
                    <Button
                      type="button"
                      size="xs"
                      variant="default"
                      leftSection={<IconUserPlus size={14} />}
                      onClick={openNotePlaceholder}
                    >
                      Create profile
                    </Button>
                  </Group>
                </Paper>
              )}
            </Stack>
          )}
          <Group justify="flex-end" mt="md">
            <Button variant="default" disabled={notesBusy} onClick={cancelNotesEdit}>Cancel</Button>
            <Button loading={notesBusy} onClick={saveNotes}>Save notes</Button>
          </Group>
        </Stack>
      </Modal>

      <Modal
        opened={active && notePlaceholderOpen}
        onClose={() => !notePlaceholderBusy && setNotePlaceholderOpen(false)}
        returnFocus={false}
        title="Add a person without a photo"
        size={560}
        centered
        classNames={{ content: "review-sheet" }}
      >
        <form noValidate onSubmit={async (event) => {
          event.preventDefault();
          const missing = placeholderErrors(notePlaceholderValues, rankCountry);
          setNotePlaceholderErrors(missing);
          if (notePlaceholderBusy || Object.keys(missing).length) return;
          setNotePlaceholderBusy(true);
          try {
            const name = await noteTemporary.resolveName(notePlaceholderValues.name);
            if (name === null) { notePlaceholderName.current?.focus(); return; }
            setNotePlaceholderValues((current) => ({ ...current, name }));
            const createdPerson = await onCreateIdentifiedPerson({ ...notePlaceholderValues, name });
            noteTemporary.reset();
            setNotesDraft((current) => replaceNoteMentionQuery(current, createdPerson.name));
            setSelectedNoteMentionIds((current) => current.includes(createdPerson.person_id)
              ? current
              : [...current, createdPerson.person_id]);
            setNotePlaceholderOpen(false);
          } finally {
            setNotePlaceholderBusy(false);
          }
        }}>
          <Stack>
            <SfSheetSub>For someone you know about but have no picture of. No face data is stored, so recognition cannot suggest them until a face is added. They are mentioned in your note once added.</SfSheetSub>
            <PlaceholderPersonFields values={notePlaceholderValues} onChange={setNotePlaceholderValues} people={people} errors={notePlaceholderErrors}
              namePlaceholder={noteTemporary.placeholder} nameRef={notePlaceholderName}
              onFieldChange={(field) => setNotePlaceholderErrors((current) => ({ ...current, [field]: undefined }))} />
            <Group justify="flex-end">
              <Button type="button" variant="default" disabled={notePlaceholderBusy} onClick={() => setNotePlaceholderOpen(false)}>Cancel</Button>
              <Button type="submit" loading={notePlaceholderBusy}>Add person</Button>
            </Group>
          </Stack>
        </form>
      </Modal>
      <TemporaryNameDialog {...noteTemporary.dialogProps} />

      <ConfirmDialog
        opened={active && managementDialog === "archive"}
        tone="caution"
        icon={IconArchive}
        title={`Archive ${payload.person.name}?`}
        message="They will no longer be suggested by recognition and will be shown as inactive in World. All photos, sightings and connections are kept. An authorized user can restore them at any time."
        actionLabel="Archive person"
        onClose={() => setManagementDialog(null)}
        onExitTransitionEnd={restoreMoreFocus}
        onConfirm={() => runManagement(() => onArchive(payload.person.person_id), true)}
      />

      <ConfirmDialog
        opened={active && managementDialog === "restore"}
        tone="safe"
        title={`Restore ${payload.person.name}?`}
        message={`${payload.person.name} ${RESTORE_PERSON_MESSAGE}`}
        actionLabel="Restore person"
        onClose={() => setManagementDialog(null)}
        onConfirm={() => runManagement(() => onRestore(payload.person.person_id), true)}
      />

      <ConfirmDialog
        opened={active && managementDialog === "delete-profile"}
        title={`Delete ${payload.person.name}?`}
        message={`${payload.person.name} ${DELETE_PERSON_MESSAGE}`}
        typed="DELETE"
        actionLabel="Delete person"
        onClose={() => setManagementDialog(null)}
        onExitTransitionEnd={restoreMoreFocus}
        onConfirm={() => runManagement(() => onDelete(payload.person.person_id), true)}
      />

      <Modal
        opened={active && managementDialog === "merge"}
        onClose={() => !actionBusy && setManagementDialog(null)}
        onExitTransitionEnd={restoreMoreFocus}
        title="Merge with another person"
        size={560}
        closeOnClickOutside={false}
        closeButtonProps={{ disabled: actionBusy }}
        classNames={{ content: "people-merge-dialog", body: "people-merge-dialog-body" }}
        centered
      >
        <Stack className="people-merge-layout" gap={10}>
          <SfSheetSub>Use this when {payload.person.name} and someone else are the same person. Choose the record to keep.</SfSheetSub>
          {managementConflict && <SfNote tone="crit" role="alert">
            This merge would combine contradictory Event Relations. Correct the affected Event before retrying.
            <Button mt={6} size="xs" variant="default" onClick={() => { setManagementDialog(null); onOpenEncounter?.(managementConflict); }}>Open conflicting Event</Button>
          </SfNote>}
          <TextInput
            aria-label="Search for the person to keep"
            placeholder="Search for the person to keep"
            leftSection={<IconSearch size={14} />}
            value={mergeQuery}
            disabled={actionBusy}
            data-autofocus
            onChange={(event) => setMergeQuery(event.currentTarget.value)}
          />
          <div className="people-merge-candidates" role="listbox" aria-label="Person to keep">
            {mergeCandidates.map((person) => (
              <button key={person.person_id} type="button" role="option" className="sf-cand" aria-selected={person.person_id === targetPersonId}
                disabled={actionBusy}
                onClick={() => { setTargetPersonId(person.person_id); setMergePreview(null); setMergeError(""); setManagementConflict(null); }}>
                <PersonFace name={person.name} size={28} src={person.representative_image ? mediaUrl(person.representative_image) : null} />
                <span className="sf-cand-copy"><b>{person.name}</b><span className="sf-cap">{[person.metadata?.rank, plural(person.embedding_count || 0, "photo")].filter(Boolean).join(" · ")}</span></span>
              </button>
            ))}
            {!mergeCandidates.length && <Text size="sm" c="dimmed" p={8}>{mergeQuery ? `Nobody active matches “${mergeQuery}”.` : "No other active people"}</Text>}
          </div>
          {mergeTarget && <div role="group" aria-label="Merge identities" className="sf-compare people-merge-identities">
            {[{ person: payload.person, disposition: "Will be folded in" }, { person: mergeTarget, disposition: "Will be kept" }].map(({ person, disposition }, index) => [
              index ? <span key="vs" className="sf-compare-vs" aria-hidden="true"><IconArrowRight size={16} /></span> : null,
              <figure key={person.person_id} className="people-merge-identity">
                <SafeImage src={person.representative_image ? mediaUrl(person.representative_image) : ""} alt={person.name}
                  fit="cover" className="sf-compare-photo" fallback={<span className="sf-compare-blank">No photo on file</span>} />
                <figcaption><b>{person.name}</b><span>{disposition}</span></figcaption>
              </figure>,
            ])}
          </div>}
          {mergeError && <SfNote tone="crit" role="alert">{mergeError}</SfNote>}
          {mergePreview && <div className="sf-rows compact" aria-label="Merge review">
            <div className="sf-r"><b>{plural(mergePreview.affected_item_count, "record")} affected</b></div>
            {mergePreview.conflicts.map(conflict => <div className="sf-r" key={conflict.conflict_id}>
              <span className="sf-r-key">{conflict.field_name === "tags" ? "Labels" : conflict.field_name.replaceAll("_", " ")}</span>
              <span>{MERGE_STRATEGY_LABELS[conflict.strategy]}</span>
            </div>)}
          </div>}
          {mergeTarget && <SfNote tone="info" className="people-merge-disclosure" ref={mergeDisclosureRef}>
            {payload.person.name}’s photos, sightings, notes and connections will appear under {mergeTarget.name}. Both records and the full history are kept, and the merge is listed in Settings › Integrity &amp; recovery.
          </SfNote>}
        </Stack>
        {/* The actions stay outside the scrolling content so short windows never clip them. */}
        <Group justify="flex-end" gap={8} className="people-merge-actions">
            <Button variant="default" onClick={() => setManagementDialog(null)} disabled={actionBusy}>Cancel</Button>
            <Button
              {...confirmButtonProps("caution")}
              loading={actionBusy}
              disabled={!targetPersonId}
              onClick={async () => {
                setActionBusy(true);
                setMergeError("");
                setManagementConflict(null);
                try {
                  const current = await onPreviewMerge(payload.person.person_id, targetPersonId);
                  if (!mergePreview || JSON.stringify(mergePreview) !== JSON.stringify(current)) {
                    if (mergePreview) setMergeError("The merge preview changed. Review it again before merging.");
                    setMergePreview(current);
                    return;
                  }
                  await onMerge(payload.person.person_id, targetPersonId, current);
                  setManagementDialog(null);
                } catch (error) {
                  setMergePreview(null);
                  setMergeError(error.message);
                  if (error.code === "encounter_relation_conflict") setManagementConflict(error.payload?.observation_id);
                } finally {
                  setActionBusy(false);
                }
              }}
            >
              {mergePreview ? "Merge people" : "Review merge"}
            </Button>
        </Group>
      </Modal>

      <Modal
        opened={active && managementDialog === "move-photo"}
        onClose={() => !actionBusy && closePhotoMove()}
        closeOnClickOutside={false}
        withCloseButton={!actionBusy}
        title="Move photo to another person"
        centered
      >
        <Stack>
          <Text size="sm">
            Move this face to the selected person. The original Event records and decisions stay in the history.
          </Text>
          <Select
            label="Move to"
            placeholder="Select the correct identity"
            searchable
            data={targetOptions}
            value={targetPersonId}
            disabled={actionBusy || Boolean(movePreview) || Boolean(moveAttempt.current)}
            onChange={(value) => { setTargetPersonId(value || ""); setMoveError(""); }}
          />
          {movePreview && (
            <Stack gap="sm">
              <Text size="sm" fw={600}>Review Event relations</Text>
              {movePreview.affected_events.map((event) => (
                <Paper key={event.observation_id} withBorder p="sm">
                  <Stack gap="xs">
                    <Text size="sm" fw={600}>{event.event_details.event_occasion || "Event"}</Text>
                    <Text size="xs" c="dimmed">
                      {[formatSeenDateTime(event.event_details), event.event_details.place_seen].filter(Boolean).join(" · ")}
                    </Text>
                    {photoMovePairs({ affected_events: [event] }).map((pair) => (
                      <Select
                        key={pair.key}
                        label={`${pair.first_person_name} and ${pair.second_person_name}`}
                        description={pair.existing_disposition
                          ? `Saved decision: ${pair.existing_disposition.toLowerCase()}. From the previous person: ${pair.inherited_disposition.toLowerCase()}.`
                          : "This pair needs a new decision."}
                        placeholder="Choose a decision"
                        data={[{ value: "INCLUDE", label: "Include" }, { value: "EXCLUDE", label: "Exclude" }]}
                        value={moveChoices[pair.key] || null}
                        disabled={actionBusy || Boolean(moveAttempt.current)}
                        onChange={(choice) => setMoveChoices((current) => ({ ...current, [pair.key]: choice }))}
                      />
                    ))}
                    {event.unresolved_pairs.length === 0 && <Text size="xs">No choices needed for this Event.</Text>}
                  </Stack>
                </Paper>
              ))}
            </Stack>
          )}
          {moveError && <Alert role="alert" color="red">{moveError}</Alert>}
          <Group justify="space-between">
            {movePreview && !moveAttempt.current && (
              <Button variant="default" disabled={actionBusy} onClick={() => { resetPhotoMoveReview(); setMoveError(""); }}>Back</Button>
            )}
            <Group gap="xs" ml="auto">
              <Button variant="default" onClick={closePhotoMove} disabled={actionBusy}>Cancel</Button>
              <Button
                loading={actionBusy}
                disabled={!targetPersonId || !managementSample?.embeddingId || (movePreview && photoMovePairs(movePreview).some((pair) => !moveChoices[pair.key]))}
                leftSection={<IconSwitchHorizontal size={16} />}
                onClick={submitPhotoMove}
              >
                {moveAttempt.current ? "Try again" : "Move photo"}
              </Button>
            </Group>
          </Group>
        </Stack>
      </Modal>

      <ConfirmDialog
        opened={active && managementDialog === "delete-photo"}
        title="Remove this face?"
        message="This face stops being used for recognition. Restore it within 30 days."
        actionLabel="Remove face"
        confirmDisabled={!managementSample?.embeddingId}
        onClose={() => setManagementDialog(null)}
        onConfirm={() => runManagement(() => onDeletePhoto(payload.person.person_id, managementSample.embeddingId), true)}
      />
    </Stack>
  );
}

function SightingParticipants({ ids = [], currentPersonId, people }) {
  const others = ids.filter(id => id !== currentPersonId);
  if (!others.length) return null;
  const participants = others.slice(0, 4).map(id => ({ id, person: people.find(item => item.person_id === id) }));
  return <span className="people-sighting-participants" title={participants.map(({ person }) => person?.name || "Historical person").join(", ")}>
    <VisuallyHidden component="span">{plural(others.length, "other participant")}</VisuallyHidden>
    <span className="people-sighting-portraits" aria-hidden="true">{participants.map(({ id, person }) => person?.representative_image
      ? <SafeImage key={id} src={mediaUrl(person.representative_image)} alt="" h={24} w={24} radius="xl" fallback={<IconUser size={14} aria-hidden="true" />} />
      : <span className="people-participant-placeholder" key={id}><IconUser size={14} aria-hidden="true" /></span>)}</span>
  </span>;
}

function ConnectionWeight({ count }) {
  return <span className="people-connection-weight" title={plural(count, "evidence source")}>
    <VisuallyHidden component="span">{plural(count, "evidence source")}</VisuallyHidden>
    {[0, 1, 2, 3].map(index => <span key={index} data-supported={index < count} aria-hidden="true" />)}
  </span>;
}

function personConnections(relationships) {
  const byPerson = new Map();
  for (const relationship of relationships) {
    const key = relationship.person?.person_id || relationship.person_id || relationship.relationship_id;
    const current = byPerson.get(key);
    if (!current) {
      byPerson.set(key, { ...relationship, members: [relationship], evidence_type_counts: { ...(relationship.evidence_type_counts || {}) } });
      continue;
    }
    current.members.push(relationship);
    current.evidence_count = Number(current.evidence_count || 0) + Number(relationship.evidence_count || 0);
    for (const [type, count] of Object.entries(relationship.evidence_type_counts || {})) {
      current.evidence_type_counts[type] = Number(current.evidence_type_counts[type] || 0) + Number(count || 0);
    }
  }
  return [...byPerson.values()].sort((first, second) => Number(second.evidence_count || 0) - Number(first.evidence_count || 0));
}

function connectionEvidenceLabel({ evidence_type_counts: counts = {}, presentation_label }) {
  const types = [];
  if (counts.CO_OBSERVED) types.push(counts.CO_OBSERVED === 1 ? "Seen together" : `Seen together ${counts.CO_OBSERVED} times`);
  if (counts.NOTE_REFERENCE) types.push("Mentioned in a note");
  if (counts.MANUAL_ASSOCIATION) types.push("Linked by an operator");
  return types.join(" · ") || presentation_label;
}

// Issue #122 A2 (r4 Recent sightings): the Person's own Sighting Note for that Event, quoted under
// the row. Only notes owned by this Person's effective identity arrive here; long notes clamp.
function RecentSightingNote({ notes }) {
  const text = (notes || []).map(item => String(item.content || "").trim()).filter(Boolean).join(" · ");
  return text ? <Text component="span" size="xs" className="people-sighting-note" title={text}>“{text}”</Text> : null;
}

function PeopleProfileOverview({ person, people, note, canEditNotes, onEditNotes, recentSightingNotes, sightingCount, relationships, onOpenGraph, onOpenConnection, onOpen, imageRecords, recentSightings, onSighting, onSightings, onPhoto, onAllPhotos, onOpenEncounter }) {
  return <div className="people-overview-columns">
    <Stack gap="lg">
      <section>
        <Group justify="space-between" mb="xs"><Text fw={600} size="sm">Notes</Text>{canEditNotes && <Button size="compact-xs" variant="default" onClick={onEditNotes}>{note.content.trim() ? "Edit note" : "Add note"}</Button>}</Group>
        <Paper withBorder p="sm" radius="md" className={note.content.trim() ? undefined : "people-profile-notes-empty"}><ProfileNoteSummary note={note} onOpen={onOpen} /></Paper>
      </section>
      <section>
        <Group justify="space-between" mb="xs"><Text fw={600} size="sm">Recent sightings</Text>{recentSightings.length > 0 && <Button size="compact-xs" variant="subtle" onClick={onSightings}>See all {sightingCount}</Button>}</Group>
        <Paper withBorder radius="md" className="people-overview-rows">
          {recentSightings.length ? recentSightings.map(detail => <button type="button" key={detail.detail_id} className="people-overview-row" onClick={() => detail.observation_id ? onOpenEncounter?.(detail.observation_id) : onSighting(detail)}>
            <SightingImage detail={detail} imageRecords={imageRecords} size={44} />
            <span className="people-sighting-copy"><Text component="span" display="block" size="sm" fw={600}>{detail.event_occasion || detail.place_seen || "Sighting"}</Text><Text component="span" display="block" size="xs" c="dimmed">{formatSeenDateTime(detail)} · {detail.place_seen || "Location unknown"}</Text><RecentSightingNote notes={recentSightingNotes?.[detail.observation_id]} /></span>
            <SightingParticipants ids={detail.effective_participant_person_ids} currentPersonId={person.person_id} people={people} />
            <IconChevronRight size={14} aria-hidden="true" />
          </button>) : <Text size="sm" c="dimmed" p="sm">Not seen in any Event yet.</Text>}
        </Paper>
      </section>
    </Stack>
    <Stack gap="lg">
      <section>
        <Group justify="space-between" mb="xs"><Text fw={600} size="sm">Closest connections</Text><Button size="compact-xs" variant="subtle" aria-label="Open Person Graph" onClick={() => onOpenGraph(person.person_id)}>Open graph</Button></Group>
        <Paper withBorder radius="md" className="people-overview-rows">{relationships.length ? relationships.slice(0, 5).map(relationship => <button type="button" className="people-overview-row people-connection-row" key={relationship.relationship_id} onClick={(event) => onOpenConnection(relationship.relationship_id, event.currentTarget)}>
          <AssociationIdentity person={relationship.person} relationship={connectionEvidenceLabel(relationship)} />
          <ConnectionWeight count={relationship.evidence_count} />
          <IconChevronRight size={14} aria-hidden="true" />
        </button>) : <Text size="sm" c="dimmed" p="sm">No connections recorded.</Text>}</Paper>
      </section>
      {!!imageRecords.length && <section>
        <Group justify="space-between" mb="xs"><Text fw={600} size="sm">Photos</Text><Button size="compact-xs" variant="subtle" onClick={onAllPhotos}>See all {imageRecords.length}</Button></Group>
        <div className="people-overview-photos">{imageRecords.slice(0, 4).map(record => <button type="button" key={record.key} aria-label="Open photo" onClick={(event) => onPhoto(record.key, event.currentTarget)}><SafeImage src={mediaUrl(record.thumbPath)} alt={person.name} fit="cover" /></button>)}</div>
      </section>}
    </Stack>
  </div>;
}
function PeopleProfilePhotos({
  onOpenViewer,
  canEdit, canDestroy, payload, records, selectedRecord, details,
  onImage, onOpenEncounter, onReferences, archived, representativeEmbeddingId,
  onSetRepresentative, onMove, onDelete,
}) {
  const rankCountry = useRankCountry();
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const [sort, setSort] = useState("newest");
  const [layout, setLayout] = useState("grid");
  const photoDetailsRef = useRef(null);
  const detailForRecord = record => {
    if (!record?.embeddingId) return {};
    const matches = detailsForEmbedding(details, record.embeddingId)
      .filter(detail => [record.path, record.thumbPath].includes(detail.image_path));
    return matches.length === 1 ? matches[0] : {};
  };
  const visibleRecords = records.map(record => {
    const detail = detailForRecord(record);
    const label = record.event?.event_occasion || detail.event_occasion
      || (record.references?.length ? "Reference Only" : record.observationIds?.length ? "Event" : "Stored face");
    const date = record.event?.date || detail.date || record.createdAt || "";
    return { ...record, detail, label, date };
  }).filter(record => {
    const hasDetails = Boolean(record.event || record.detail.detail_id);
    const text = [record.label, record.date, record.event?.place_seen || record.detail.place_seen, record.detail.notes].join(" ");
    return (filter === "all" || (filter === "with") === hasDetails)
      && text.toLocaleLowerCase().includes(search.trim().toLocaleLowerCase());
  }).sort((first, second) => {
    if (sort === "label") return first.label.localeCompare(second.label);
    return sort === "oldest" ? first.date.localeCompare(second.date) : second.date.localeCompare(first.date);
  });
  const selectedIndex = visibleRecords.findIndex(record => record.key === selectedRecord?.key);
  const openFullSize = (key, trigger) => onOpenViewer(key, trigger, { keys: visibleRecords.map(record => record.key) });
  // The selection belongs to the displayed record. Filters can hide it without transferring actions to another face.
  const detail = visibleRecords[selectedIndex]?.detail || {};
  const event = selectedRecord?.event;
  const origins = selectedRecord?.faceOrigins || [];
  const sourceReferences = selectedRecord?.references || [];
  const reference = sourceReferences.find(item => item.active) || sourceReferences[0];
  const sourceEvents = selectedRecord?.observationIds || [];
  const eventId = detail.observation_id || (sourceEvents.length === 1 ? sourceEvents[0] : null);
  const standalone = Boolean(reference);
  const referenceCount = records.filter(record => record.references?.some(item => item.active)).length;
  const eventCount = records.filter(record => record.observationIds?.length).length;
  const canSetRepresentative = selectedRecord?.sampleMedia && !archived;
  const canManageFace = canSetRepresentative && !origins.some(origin => origin.face_origin === "STANDALONE_ENROLLMENT");
  const navigate = (offset) => {
    const record = visibleRecords[(selectedIndex + offset + visibleRecords.length) % visibleRecords.length];
    if (record) onImage(record.key);
  };
  const recognition = reference
    ? reference.recognition_eligible ? "Eligible" : reference.recognition_conflict ? "Conflicted" : reference.active ? "Excluded from ordinary recognition" : "Retired"
    : selectedRecord?.recognitionState === "PROOF_ONLY" ? "Proof Only" : "See source eligibility";
  const photosFiltered = Boolean(search.trim() || filter !== "all");
  const browseLabel = photosFiltered ? "Browse photos (filtered)" : "Browse photos";
  return <Stack mt="md" gap="sm">
    <Group justify="space-between" gap="xs" className="people-photo-toolbar">
      <Text size="xs" c="dimmed">{eventCount} from Events · {referenceCount} Reference Only</Text>
      <Group gap="xs">
        <Popover position="bottom-end" width={260} trapFocus returnFocus>
          <Popover.Target>
            <ActionIcon size={24} variant={photosFiltered ? "light" : "default"} aria-label={browseLabel} title={browseLabel}>
              <IconFilter size={14} />
            </ActionIcon>
          </Popover.Target>
          <Popover.Dropdown aria-label="Browse photos">
            <Stack gap="xs">
              <TextInput size="xs" label="Search photos" value={search} onChange={event => setSearch(event.currentTarget.value)} />
              <Select size="xs" label="Filter photos" allowDeselect={false} value={filter} onChange={setFilter} comboboxProps={{ withinPortal: false }} data={[{ value: "all", label: "All photos" }, { value: "with", label: "With details" }, { value: "without", label: "Without details" }]} />
              <Select size="xs" label="Sort photos" allowDeselect={false} value={sort} onChange={setSort} comboboxProps={{ withinPortal: false }} data={[{ value: "newest", label: "Newest" }, { value: "oldest", label: "Oldest" }, { value: "label", label: "Label" }]} />
              <SegmentedControl size="xs" aria-label="Photo layout" value={layout} onChange={setLayout} data={[{ value: "grid", label: "Grid" }, { value: "list", label: "List" }]} />
            </Stack>
          </Popover.Dropdown>
        </Popover>
        <Button size="compact-xs" variant="default" leftSection={<IconAddressBook size={13} />} onClick={onReferences}>Reference photos…</Button>
        {selectedIndex >= 0 && <Button size="compact-xs" variant="default" className="people-photo-details-jump" onClick={() => photoDetailsRef.current?.focus()}>Skip to photo details</Button>}
      </Group>
    </Group>
    <div className="people-photo-layout">
      <div className="people-photo-grid" data-layout={layout}>
        {visibleRecords.map((record, index) => <button type="button" key={record.key} className="people-photo-tile" aria-label={`Inspect photo ${index + 1}`} aria-description={record.label} aria-pressed={selectedRecord?.key === record.key} onClick={() => onImage(record.key)} onDoubleClick={(event) => openFullSize(record.key, event.currentTarget)}>
          <SafeImage src={mediaUrl(record.thumbPath)} alt={payload.person.name} fit="cover" h={138} />
          {record.sampleMedia && record.embeddingId === representativeEmbeddingId
            ? <Badge size="xs" className="people-photo-tile-badge" data-profile-photo>Profile photo</Badge>
            : !!record.references?.length && <Badge color="gray" size="xs" className="people-photo-tile-badge">Reference Only</Badge>}
          <span className="people-photo-caption">
            {record.label}
            {record.date ? ` · ${compactChangeDate(record.date.length === 10 ? record.date + "T00:00:00" : record.date, { dateOnly: true })}` : ""}
          </span>
        </button>)}
        {!visibleRecords.length && <ProfileEmpty icon={IconPhoto} title={records.length ? "No matching photos" : "No photos on file"}>{records.length ? "Choose another photo filter." : "Event photographs and reference photos will appear here."}</ProfileEmpty>}
      </div>
      {selectedIndex >= 0 && <Paper component="aside" aria-label="Photo details" tabIndex={-1} ref={photoDetailsRef} withBorder radius="md" p="sm" className="people-photo-inspector">
        <button type="button" className="people-photo-preview" onClick={(event) => openFullSize(selectedRecord.key, event.currentTarget)} aria-label="Open selected photo full size">
          <SafeImage src={mediaUrl(selectedRecord.thumbPath)} alt={payload.person.name} h={190} fit="cover" fallback={<Text size="sm">Photo unavailable. Refresh or restore the source from a safety copy.</Text>} />
        </button>
        <div className="people-photo-inspector-content">
        <Text size="sm" fw={600} mb="xs">Photo details</Text>
        <ProfileInfoRows compact rows={[
          ["Added", selectedRecord.createdAt ? compactChangeDate(selectedRecord.createdAt, { dateOnly: true }) : "Unknown"],
          ["Source", event?.event_occasion || detail.event_occasion || (standalone ? "Reference Only" : sourceEvents.length ? "Event media" : "Stored face source")],
          ["Place", event?.place_seen || detail.place_seen || "Unknown"],
          ["Origin", [...new Set(origins.map(origin => ({ ENCOUNTER: "Added from an Event", STANDALONE_ENROLLMENT: "Reference Only", UNKNOWN_LEGACY: "Legacy origin unknown" })[origin.face_origin]))].join(", ")],
          ["Quality", REFERENCE_QUALITY_LABELS[reference?.recognition_state] || (selectedRecord.qualityScore == null ? "Unknown" : `${Math.round(selectedRecord.qualityScore * 100)}%`)],
          ["Recognition", recognition],
          ...(rankCountry ? [["Role at the time", detail.rank || "Unknown"]] : []),
        ]} />
        {detail.notes && <Text size="sm" mt="xs">{detail.notes}</Text>}
        {!selectedRecord.embeddingId && <Text size="xs" c="dimmed" mt="xs">This retained source has no unambiguous face sample to manage here.</Text>}
        <Stack gap={6} mt="sm">
          <Group grow gap={6}><Button size="compact-xs" variant="default" disabled={visibleRecords.length < 2} onClick={() => navigate(-1)}>Previous photo</Button><Button size="compact-xs" variant="default" disabled={visibleRecords.length < 2} onClick={() => navigate(1)}>Next photo</Button></Group>
          <Button size="compact-xs" variant="default" onClick={(event) => openFullSize(selectedRecord.key, event.currentTarget)}>Open full size</Button>
          {!!eventId && <Button size="compact-xs" variant="default" onClick={() => onOpenEncounter?.(eventId)}>Open Event</Button>}
          {canSetRepresentative && <Button size="compact-xs" variant="default" disabled={!canEdit || selectedRecord.embeddingId === representativeEmbeddingId} onClick={onSetRepresentative}>{selectedRecord.embeddingId === representativeEmbeddingId ? "Current profile photo" : "Set as profile photo"}</Button>}
          {canManageFace && <>
            <Button size="compact-xs" variant="default" disabled={!canDestroy} onClick={onMove}>Move to another person</Button>
            <Button size="compact-xs" color="red" variant="subtle" disabled={!canDestroy} onClick={onDelete}>Move face to Removed faces</Button>
          </>}
        </Stack>
        </div>
      </Paper>}
    </div>
  </Stack>;
}

function PeoplePhotoViewer({ opened, personName, records, selectedKey, showOriginal, onToggleOriginal, onNavigate, onOpenEncounter, onClose, onExitTransitionEnd }) {
  const closeRef = useRef(null);
  const previousRef = useRef(null);
  const nextRef = useRef(null);
  const selectedIndex = records.findIndex(record => record.key === selectedKey);
  const record = records[selectedIndex];
  const event = record?.event;
  const eventId = record?.observationIds?.length === 1 ? record.observationIds[0] : null;
  const navigate = offset => {
    const targetIndex = selectedIndex + offset;
    const next = records[targetIndex];
    if (!record || !next) return;
    const focused = document.activeElement;
    if ((targetIndex === 0 && focused === previousRef.current) ||
        (targetIndex === records.length - 1 && focused === nextRef.current)) {
      closeRef.current?.focus();
    }
    onNavigate(next);
  };
  return (
    <Modal.Root opened={opened} onClose={onClose} onExitTransitionEnd={onExitTransitionEnd} returnFocus={false} fullScreen transitionProps={{ transition: "fade" }}
      classNames={{ content: "people-photo-viewer" }} onKeyDown={event => {
        if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
        event.preventDefault();
        navigate(event.key === "ArrowLeft" ? -1 : 1);
      }}>
      <Modal.Content aria-label="Photograph">
        <Modal.Body className="people-photo-viewer-body">
          <Group gap="xs" className="people-photo-viewer-toolbar">
            <Box flex={1} miw={0}>
              <Text size="sm" fw={600}>{event?.event_occasion || (eventId ? "Event photo" : record?.references?.length ? "Reference Only" : "Photograph")}</Text>
              {event && <Text size="xs" className="people-photo-viewer-secondary">{formatSeenDateTime(event)}{event.place_seen && ` · ${event.place_seen}`}</Text>}
            </Box>
            {record && <Text size="xs" className="people-photo-viewer-secondary" aria-live="polite">{selectedIndex + 1} of {records.length}</Text>}
            {record && record.path !== record.thumbPath && <Button size="compact-xs" variant="default" onClick={onToggleOriginal}>{showOriginal ? "Show face crop" : "Show full original"}</Button>}
            {eventId && onOpenEncounter && <Button size="compact-xs" variant="default" leftSection={<IconCalendar size={14} />} onClick={() => { onClose(); onOpenEncounter(eventId); }}>Open Event</Button>}
            <ActionIcon ref={closeRef} size="md" variant="default" aria-label="Close viewer" data-autofocus onClick={onClose}><IconX size={16} /></ActionIcon>
          </Group>
          <div className="people-photo-viewer-stage">
            <ActionIcon ref={previousRef} variant="default" radius="xl" size={40} className="people-photo-viewer-previous" aria-label="Previous photo" disabled={selectedIndex <= 0} onClick={() => navigate(-1)}><IconChevronLeft size={18} /></ActionIcon>
            {record
              ? <SafeImage src={mediaUrl(showOriginal ? record.path : record.thumbPath)} alt={personName} fit="contain" fallback={<Text>Photograph unavailable</Text>} />
              : <Text>Photograph unavailable</Text>}
            <ActionIcon ref={nextRef} variant="default" radius="xl" size={40} className="people-photo-viewer-next" aria-label="Next photo" disabled={selectedIndex < 0 || selectedIndex >= records.length - 1} onClick={() => navigate(1)}><IconChevronRight size={18} /></ActionIcon>
          </div>
          <Text size="xs" className="people-photo-viewer-caption people-photo-viewer-secondary">
            {eventId ? (showOriginal || !record.embeddingId ? "Photo from this Event" : "Face from this Event") : record?.references?.length ? "Reference Only · not from an Event" : ""}
          </Text>
        </Modal.Body>
      </Modal.Content>
    </Modal.Root>
  );
}
function PeopleProfileAssociations({ active, selectedId, onSelect, onClose, person, people = [], canEdit, associations, evidenceRelationships = [], sightings, profileNote, onOpen, onOpenEncounter, onOpenGraph, onCreate, onRetire }) {
  const [adding, setAdding] = useState(false);
  const [target, setTarget] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const operationRef = useRef({});
  const selected = associations.find(item => item.relationship_id === selectedId);
  const evidence = (selected?.members || (selected ? [selected] : [])).flatMap(member => evidenceRelationships.find(item => item.person_id === member.person_id
    && item.source_person_id === member.source_person_id && item.target_person_id === member.target_person_id
    && item.directionality === member.directionality && item.relationship_type === member.relationship_type)?.evidence || []);
  const create = async () => {
    setBusy(true); setError("");
    const key = `create:${target}`;
    operationRef.current[key] ||= crypto.randomUUID();
    try { await onCreate(person.person_id, target, operationRef.current[key]); setAdding(false); setTarget(null); delete operationRef.current[key]; }
    catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  };
  const retire = async (evidenceId) => {
    setBusy(true); setError("");
    operationRef.current[evidenceId] ||= crypto.randomUUID();
    try { await onRetire(person.person_id, evidenceId, operationRef.current[evidenceId]); delete operationRef.current[evidenceId]; }
    catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  };
  return (
    <Stack mt="md" gap="md" className="people-associations-panel">
      <Box>
        <Group gap="xs" mb="sm">
          <Text size="xs" c="dimmed" style={{ flex: 1 }}>Select a connection to see the Events, notes or manual links behind it.</Text>
          <Button
            size="xs"
            variant="default"
            leftSection={<IconChartDots size={15} />}
            onClick={() => onOpenGraph(person.person_id)}
          >
            Open Person Graph
          </Button>
          {canEdit && <Button size="xs" variant="default" onClick={() => { setError(""); setAdding(true); }}>Link to another person…</Button>}
        </Group>
        {associations.length ? <Paper withBorder className="people-profile-rows">
          {associations.map(association => <Box
            key={association.relationship_id}
            component="button"
            type="button"
            className="people-overview-row people-connection-row"
            onClick={(event) => { setError(""); onSelect(association.relationship_id, event.currentTarget); }}
          >
            <AssociationIdentity person={association.person} relationship={connectionEvidenceLabel(association)} />
            <ConnectionWeight count={association.evidence_count} />
            <IconChevronRight size={14} aria-hidden="true" />
          </Box>)}
        </Paper> : <ProfileEmpty icon={IconChartDots} title="No connections recorded">Shared Events, notes and manual links will appear here when they support a connection.</ProfileEmpty>}
      </Box>
      <Modal opened={active && Boolean(selected)} returnFocus={false} closeButtonProps={{ "aria-label": "Close", "data-autofocus": true }} onClose={() => {
        setError("");
        onClose();
      }} title="Why are they connected?" centered>
        {selected && <Stack>
          <Group justify="space-between">
            <Text fw={600}>{person.name} · {selected.person.name}</Text>
            {personAllows(selected.person, "OPEN") && <Button size="xs" variant="default" onClick={() => onOpen(selected.person.person_id)}>Open profile</Button>}
          </Group>
          {evidence.map(source => {
            const sighting = source.source_entity_type === "OBSERVATION"
              ? sightings.find(item => item.observation_id === source.source_entity_id)
              : null;
            const note = source.source_entity_type === "NOTE" && source.source_entity_id === profileNote.note_id
              ? profileNote.content : null;
            const sourceLabel = {
              CO_OBSERVED: sighting?.event_occasion || "Shared Event",
              NOTE_REFERENCE: "Selected Person mention",
              MANUAL_ASSOCIATION: "Linked by an operator",
            }[source.evidence_type] || "Evidence record";
            return <Paper withBorder p="xs" key={source.evidence_id}>
              <Group justify="space-between" gap="xs">
                <Text size="sm" fw={600}>{sourceLabel}</Text>
                {source.source_entity_type === "OBSERVATION" && <Button size="compact-xs" variant="subtle" onClick={() => onOpenEncounter(source.source_entity_id)}>Open Event</Button>}
                {canEdit && source.evidence_type === "MANUAL_ASSOCIATION" && <Button size="compact-xs" variant="subtle" color="red" disabled={busy} onClick={() => retire(source.evidence_id)}>Remove manual association</Button>}
              </Group>
              <Text size="xs" c="dimmed">{sighting?.date ? formatSeenDateTime(sighting) : compactChangeDate(source.created_at, { dateOnly: true })}{sighting?.place_seen ? ` · ${sighting.place_seen}` : ""}</Text>
              {note && <Text size="sm" lineClamp={3}>{note}</Text>}
            </Paper>;
          })}
          {error && <Text role="alert" c="red">{error}</Text>}
          <Text size="xs" c="dimmed">Each source stands on its own. Removing a manual link preserves Event and note evidence.</Text>
        </Stack>}
      </Modal>
      <Modal opened={active && adding} onClose={() => !busy && setAdding(false)} title="Link to another person" centered>
        <Stack><Text size="sm" c="dimmed">Record an operator assertion. It creates Manual Association evidence independently of Events and selected note mentions.</Text>
          <Select searchable label="Person" value={target} onChange={setTarget} data={people.filter((p) => p.lifecycle_status === "ACTIVE" && p.person_id !== person.person_id).map((p) => ({ value: p.person_id, label: p.name }))} />
          {error && <Text c="red" role="alert">{error}</Text>}
          <Group justify="flex-end"><Button variant="default" disabled={busy} onClick={() => setAdding(false)}>Cancel</Button><Button loading={busy} disabled={!target} onClick={create}>Add Association</Button></Group>
        </Stack>
      </Modal>
    </Stack>
  );
}

function AssociationIdentity({ person, relationship }) {
  return (
    <Group gap="sm" wrap="nowrap" miw={0}>
      {person.representative_image ? (
        <Image src={mediaUrl(person.representative_image)} alt="" h={36} w={36} radius="xl" fit="cover" />
      ) : (
        <ThemeIcon size={36} radius="xl" variant="light" color="gray"><IconUser size={19} /></ThemeIcon>
      )}
      <Box miw={0}>
        <Group gap={6} wrap="nowrap" miw={0}>
          <PersonName name={person.name} fw={600} size="sm" />
          {person.is_placeholder && <SfTag>No photo</SfTag>}
          {requirePersonContract(person).lifecycle_status !== "ACTIVE" && (
            <SfTag>{lifecycleStatusLabel(person.lifecycle_status)}</SfTag>
          )}
        </Group>
        <Text size="xs" c="dimmed" truncate>{relationship}</Text>
      </Box>
    </Group>
  );
}

function PeopleProfileChanges({ activity, createdAt, sightings, onOpenEncounter }) {
  const eventsById = new Map(sightings.filter(sighting => sighting.observation_id).map(sighting => [sighting.observation_id, sighting]));
  const historyCards = [
    ...activity.map(normalizeManagementChange),
    ...Array.from(eventsById.values(), sighting => ({
      id: sighting.observation_id,
      operationType: "review.complete",
      createdAt: sighting.date ? sighting.date + "T00:00:00" : sighting.finalized_at,
      dateRecorded: Boolean(sighting.date),
      title: `Recorded in “${sighting.event_occasion || "Unnamed Event"}”.`,
      detail: sighting.place_seen || "",
      observationId: sighting.observation_id,
    })),
    ...(!activity.some(event => event.operation_type === "identity.create") && createdAt ? [{
      id: "person-created", createdAt, operationType: "identity.create", title: "Profile created.",
    }] : []),
  ].sort((first, second) => (second.createdAt || "").localeCompare(first.createdAt || ""));
  const [historyFilter, setHistoryFilter] = useState("all");
  const filteredHistoryCards = historyCards.filter((change) => historyChangeMatchesFilter(change, historyFilter));
  return (
    <Stack mt="md" gap="sm">
      <Group justify="space-between" gap="xs">
        <Select size="xs" aria-label="Filter profile history" allowDeselect={false} value={historyFilter} onChange={setHistoryFilter}
          data={["all", "identity", "metadata", "photos", "management"].map(value => ({ value, label: historyFilterLabel(value) }))} />
        <Text size="xs" c="dimmed">{filteredHistoryCards.length === historyCards.length ? plural(historyCards.length, "entry") : `${filteredHistoryCards.length} of ${plural(historyCards.length, "entry")}`} · newest first</Text>
      </Group>
      {filteredHistoryCards.length ? <ol className="people-history-list">
        {filteredHistoryCards.map(change => <li key={change.id}>
          <Text size="xs" c="dimmed">{change.dateRecorded === false ? "Event date unknown" : compactChangeDate(change.createdAt, { dateOnly: true })}{change.editor && change.editor !== "System" ? ` · ${change.editor}` : ""}</Text>
          <Group gap="xs">
            <Text size="sm">{change.title}</Text>
            {change.observationId && <Button size="compact-xs" variant="subtle" onClick={() => onOpenEncounter(change.observationId)}>Open Event</Button>}
          </Group>
          {change.detail && change.detail !== change.title ? <Text size="xs" c="dimmed">{change.detail}</Text> : null}
        </li>)}
      </ol> : <ProfileEmpty icon={IconHistory} title="No activity matches this filter">Choose another filter to see earlier profile changes and recorded Events.</ProfileEmpty>}
    </Stack>
  );
}

function ProfileEmpty({ icon: Icon, title, children }) {
  return <Paper withBorder radius="md" className="people-profile-empty">
    <Icon size={23} stroke={1.5} aria-hidden="true" />
    <Text fw={650} size="sm">{title}</Text>
    <Text size="xs" c="dimmed">{children}</Text>
  </Paper>;
}

function ProfilePhoto({ path, name, onOpen, onAdd }) {
  return (
    <Paper component={onOpen ? "button" : "div"} type={onOpen ? "button" : undefined} onClick={onOpen} aria-label={onOpen ? "Open profile photo" : undefined} withBorder radius="md" className="people-profile-avatar" data-missing={!path || undefined}>
      {path ? (
        <img src={mediaUrl(path)} alt={name} className="people-profile-avatar-image" />
      ) : (
        <Stack align="center" gap={5} className="people-profile-no-photo">
          <IconUser size={29} aria-hidden="true" />
          <Text size="xs">No photo on file</Text>
          {onAdd && <Button variant="default" size="compact-xs" onClick={onAdd}>Add Face</Button>}
        </Stack>
      )}
    </Paper>
  );
}

function ProfileNoteSummary({ note, onOpen }) {
  const [expanded, setExpanded] = useState(false);
  const [overflowing, setOverflowing] = useState(false);
  const textRef = useRef(null);
  // The clamp depends on the available width, so measure it instead of guessing from the length.
  useEffect(() => {
    const element = textRef.current;
    if (!element || expanded) return undefined;
    const measure = () => setOverflowing(element.scrollHeight > element.clientHeight + 1);
    measure();
    if (typeof ResizeObserver === "undefined") return undefined;
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, [note.content, expanded]);
  if (!note.content.trim()) return <Text size="sm" c="dimmed">No notes added.</Text>;
  const clipped = expanded || overflowing || note.content.split("\n").length > 2;
  return (
    <Stack gap="xs" className={expanded ? "people-profile-note-summary people-profile-note-expanded" : "people-profile-note-summary"}>
      <Text ref={textRef} size="sm" className="people-profile-note-text">{note.content}</Text>
      {clipped && <Button size="compact-xs" variant="subtle" onClick={() => setExpanded((value) => !value)} aria-expanded={expanded}>{expanded ? "Show less" : "Read full note"}</Button>}
      {!!(note.mentions || []).length && <div className="sf-mentions" role="group" aria-label="Note mentions">
        <span className="sf-cap">Mentions:</span>
        {(note.mentions || []).map((mention) => (
          <PersonChip
            key={mention.occurrence_id}
            small
            size={18}
            person={{ ...mention.person, name: mention.display_name, person_id: mention.effective_person_id, canonical_person_id: mention.effective_person_id }}
            portrait={mention.person?.representative_image || null}
            onOpen={personAllows(mention.person, "OPEN") ? (personId) => onOpen(personId, { archived: false }) : undefined}
          />
        ))}
      </div>}
    </Stack>
  );
}

function noteMentionQuery(notes) {
  const match = String(notes || "").match(/(?:^|\s)@([^@,\n]*)$/);
  return match ? match[1].trim() : "";
}

function replaceNoteMentionQuery(notes, personName) {
  return String(notes || "").replace(/(^|\s)@([^@,\n]*)$/, (_, prefix) => `${prefix}@${personName}, `);
}

function sameIds(left, right) {
  return [...left].sort().join("\u0000") === [...right].sort().join("\u0000");
}

function newPlaceholderValues(name = "") {
  const { date, time } = currentDateTimeParts();
  return {
    name,
    rank: "",
    country: "",
    importance: NEW_PERSON_IMPORTANCE_OPTIONS[1],
    date,
    time,
    placeSeen: "",
    eventOccasion: "",
    addedBy: "",
    notes: "",
    tags: [],
    mentionedPersonIds: [],
  };
}

// Issue #122 B1: Name may be blank; the form then asks to use a temporary name.
const PLACEHOLDER_REQUIRED = [
  ["rank", "Rank"], ["country", "Country"], ["importance", "Tag"], ["date", "Date"], ["time", "Time"],
  ["placeSeen", "Place seen"], ["eventOccasion", "Event or occasion"],
];
const PROFILE_REQUIRED = [["name", "Name"], ["importance", "Tag"]];

export function placeholderErrors(values, rankCountry = true) {
  return requiredFieldErrors(values, rankCountry ? PLACEHOLDER_REQUIRED : PLACEHOLDER_REQUIRED.filter(([key]) => key !== "rank" && key !== "country"));
}

// Issue #122 B1: r4 library.js addNoPhoto. WHO (Name, Rank, Country, Tag), then WHERE THEY WERE
// SEEN (occasion, date, time, place), then optional notes. A blank Name uses a temporary name.
function PlaceholderPersonFields({ values, onChange, people, errors = {}, onFieldChange, namePlaceholder = "", nameRef }) {
  const rankCountry = useRankCountry();
  const update = (field, value) => { onFieldChange?.(field); onChange((current) => ({ ...current, [field]: value })); };
  const wrapper = ["label", "input", "description", "error"];
  return (
    <Stack gap="md" className="people-no-photo-fields">
      <div>
        <div className="sf-label">Who</div>
        <SimpleGrid cols={{ base: 1, sm: 2 }}>
          <TextInput ref={nameRef} data-autofocus label="Name" error={errors.name} value={values.name} placeholder={namePlaceholder}
            description="Leave blank to use a temporary name." inputWrapperOrder={wrapper}
            onChange={(event) => update("name", event.currentTarget.value)} />
          {rankCountry && <TextInput required label="Rank" error={errors.rank} value={values.rank} placeholder="For example: Courier"
            inputWrapperOrder={wrapper} onChange={(event) => update("rank", event.currentTarget.value)} />}
          {rankCountry && <CountrySelect error={errors.country} value={values.country} onChange={(value) => update("country", value)} />}
          <Select required label="Tag" error={errors.importance} data={NEW_PERSON_IMPORTANCE_OPTIONS} value={values.importance}
            inputWrapperOrder={wrapper} onChange={(value) => update("importance", value)} />
        </SimpleGrid>
      </div>
      <div>
        <div className="sf-label">Where they were seen</div>
        <Stack gap="md">
          <TextInput required label="Event or occasion" error={errors.eventOccasion} placeholder="For example: Morning shift arrival"
            value={values.eventOccasion} onChange={(event) => update("eventOccasion", event.currentTarget.value)} />
          <SimpleGrid cols={{ base: 1, sm: 2 }}>
            <TextInput required label="Date" error={errors.date} type="date" value={values.date} onChange={(event) => update("date", event.currentTarget.value)} />
            <TextInput required label="Time" error={errors.time} type="time" value={values.time} onChange={(event) => update("time", event.currentTarget.value)} />
          </SimpleGrid>
          <SavedLocationInput required error={errors.placeSeen} label="Place seen" placeholder="Choose a place or type a new one"
            value={values.placeSeen || ""} onChange={(value) => update("placeSeen", value)} />
        </Stack>
      </div>
      <SightingNoteField label="Notes (optional)" ownerName="this person" people={people.filter((candidate) => personAllows(candidate, "OPEN"))}
        placeholder="What is known about them? Type @ to mention someone on file."
        value={values.notes || ""} mentionIds={values.mentionedPersonIds || []}
        onChange={(text, ids) => onChange((current) => ({ ...current, notes: text, mentionedPersonIds: ids }))} />
    </Stack>
  );
}

function SightingImage({ detail, imageRecords, fallbackPath, size = 56 }) {
  const record = imageRecords.find((item) => item.embeddingId === detail.embedding_id);
  const path = detail.image_path || (!detail.observation_id ? record?.thumbPath || record?.path || fallbackPath : "");
  if (!path) return null;
  return <Image src={mediaUrl(path)} alt={detail.place_seen || "sighting"} h={size} w={size} fit="cover" radius="sm" className="sighting-thumb" />;
}

function ProfileInfoRows({ rows, compact = false }) {
  return (
    <Stack gap={compact ? 0 : "sm"}>
      {rows.map(([label, value]) => (
        <Group key={label} className="people-profile-info-row" justify="space-between" wrap="nowrap">
          <Text size="xs" c="dimmed">{label}</Text>
          <Text size="xs" fw={compact ? 400 : 700} ta={compact ? "left" : "right"}>{value || "-"}</Text>
        </Group>
      ))}
    </Stack>
  );
}

function SightingSummary({ detail }) {
  return (
    <Stack gap="xs">
      <ProfileInfoRows rows={[
        ["Location", detail.place_seen || "-"],
        ["Date & Time", formatSeenDateTime(detail)],
        ["Source", detail.event_occasion || "-"],
        ["Added by", detail.added_by || "System"],
      ]} />
      {detail.notes && <Text size="xs" mt="xs" style={{ whiteSpace: "pre-wrap" }}>{detail.notes}</Text>}
    </Stack>
  );
}

function isSeenDetail(detail) {
  return Boolean(detail?.place_seen || detail?.date || detail?.time || detail?.event_occasion || detail?.added_by);
}

function sightingTimestamp(detail) {
  const date = detail?.seen_date || detail?.date || "";
  const time = detail?.seen_time || detail?.time || "00:00";
  if (!date) return 0;
  const parsed = new Date(`${date}T${time}`);
  return Number.isNaN(parsed.getTime()) ? 0 : parsed.getTime();
}

function lastSeenLabel(detail) {
  if (!detail) return "No sightings";
  const timestamp = sightingTimestamp(detail);
  if (!timestamp) return "Date unknown";
  const seen = new Date(timestamp);
  const today = new Date();
  const startOfToday = new Date(today.getFullYear(), today.getMonth(), today.getDate()).getTime();
  const startOfSeen = new Date(seen.getFullYear(), seen.getMonth(), seen.getDate()).getTime();
  const dayDifference = Math.round((startOfToday - startOfSeen) / 86_400_000);
  if (dayDifference === 0) return "Today";
  if (dayDifference === 1) return "Yesterday";
  // r4 ago(): days, then weeks, then the date.
  if (dayDifference > 1 && dayDifference < 14) return `${dayDifference} days ago`;
  if (dayDifference >= 14 && dayDifference < 60) return `${Math.round(dayDifference / 7)} weeks ago`;
  return formatSystemDate(seen.toISOString());
}

function managementEventLabel(event) {
  if (event.operation_type === "person-preferences" || event.operation_type === "identity.preferences.update") {
    const changed = event.result?.changed_preferences || [];
    if (changed.includes("representative_photo") && changed.includes("favorite")) return "Profile photo and favorite updated";
    if (changed.includes("representative_photo")) return "Profile photo updated";
    if (changed.includes("favorite")) return event.result?.favorite ? "Added to favorites" : "Removed from favorites";
    return "Favorite or profile photo changed";
  }
  return {
    "identity.archive": "Person archived",
    "identity.create": "Profile created",
    "identity.delete": "Person deleted",
    "identity.restore": "Person restored",
    "identity.merge": "People merged",
    "identity.merge.revert": "People merge undone",
    "identity.face.move": "Photo moved",
    "biometric.face.delete": "Photo removed",
    "identity.profile.update": "Profile updated",
    "identity.note.update": "Notes updated",
    "manual_association.create": "Manual association added",
    "manual_association.remove": "Manual association removed",
    "review.complete": "Photo review completed",
    "identity.preferences.update": "Favorite or profile photo changed",
    "identity.observation.correct": "Recognition identity corrected",
    "create-person-association": "Person association added",
    "create-placeholder-association": "Placeholder created and associated",
    "remove-person-association": "Person association removed",
  }[event.operation_type] || "People record updated";
}

function managementEventDetail(event) {
  const result = event.result || {};
  if (event.operation_type === "identity.merge") {
    return `${result.moved_embeddings || 0} photos and ${result.moved_sightings || 0} sightings moved`;
  }
  if (event.operation_type === "identity.merge.revert") {
    return `${result.restored_embeddings || 0} photos and ${result.restored_sightings || 0} sightings restored`;
  }
  if (event.operation_type === "identity.face.move") {
    return `${result.moved_sightings || 0} linked sightings moved with the photo`;
  }
  if (event.operation_type === "biometric.face.delete") {
    return `${result.deleted_sightings || 0} linked sightings removed with the photo`;
  }
  if (event.operation_type === "person-preferences" || event.operation_type === "identity.preferences.update") {
    const changed = result.changed_preferences || [];
    if (changed.includes("representative_photo") && changed.includes("favorite")) return "The representative photo and favorite status were changed";
    if (changed.includes("representative_photo")) return "The representative photo shown for this person was changed";
    if (changed.includes("favorite")) return result.favorite ? "This person was added to Favorites" : "This person was removed from Favorites";
    return "An older audit record changed either the representative photo or favorite status";
  }
  if (event.operation_type === "create-person-association") {
    return "A human-entered association was added between these person records";
  }
  if (event.operation_type === "create-placeholder-association") {
    return "A placeholder person was created and linked from the Associations section";
  }
  if (event.operation_type === "remove-person-association") {
    return "Only the association was removed; both person records were preserved";
  }
  return "Completed successfully";
}

function normalizeManagementChange(event) {
  return {
    id: event.operation_id,
    kind: "management",
    operationType: event.operation_type,
    createdAt: event.created_at,
    editor: typeof event.actor === "string"
      ? event.actor
      : event.actor?.display_name || event.actor?.username || "System",
    title: managementEventLabel(event),
    detail: managementEventDetail(event),
    fields: [],
  };
}

function historyChangeMatchesFilter(change, filter) {
  if (filter === "all") return true;
  if (filter === "identity") return change.operationType?.startsWith("identity.");
  if (filter === "metadata") return ["identity.profile.update", "identity.note.update"].includes(change.operationType);
  if (filter === "photos") return ["identity.preferences.update", "identity.face.move", "biometric.face.delete"].includes(change.operationType);
  if (filter === "management") return ["identity.archive", "identity.restore", "identity.merge", "identity.delete"].includes(change.operationType);
  return true;
}

function historyFilterLabel(filter) {
  return {
    all: "All Changes",
    identity: "Identity Changes",
    metadata: "Metadata Changes",
    photos: "Photo & Favorite Changes",
    management: "Record Management",
  }[filter] || "All Changes";
}

function compactChangeDate(value, { dateOnly = false } = {}) {
  if (!value) return "-";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return String(value).split("T").join(", ").slice(0, 22);
  return dateOnly ? formatSystemDate(value) : `${formatSystemDate(value)} · ${formatSystemTime(value)}`;
}

function PeopleEditableFields({ values, onChange, errors = {} }) {
  const rankCountry = useRankCountry();
  return (
    <SimpleGrid cols={{ base: 1, sm: 2 }}>
      <TextInput required label="Name" error={errors.name} value={values.name} onChange={(event) => onChange("name", event.target.value)} data-autofocus />
      {rankCountry && <TextInput label="Rank" error={errors.rank} value={values.rank} onChange={(event) => onChange("rank", event.target.value)} />}
      {rankCountry && <CountrySelect required={false} error={errors.country} value={values.country} onChange={(value) => onChange("country", value)} />}
      <Select required label="Tag" error={errors.importance} data={NEW_PERSON_IMPORTANCE_OPTIONS} value={values.importance} onChange={(value) => onChange("importance", value)}
        inputWrapperOrder={["label", "input", "description", "error"]}
        description={values.importance === "Suspicious" ? "“Suspicious” marks someone to look out for. It does not change recognition." : undefined} />
      <Box style={{ gridColumn: "1 / -1" }}>
        <TagsInput
          label="Labels (optional)"
          description="Searchable labels for roles, teams or access groups. Up to 20."
          placeholder="Role, team, access group… press Enter to add"
          value={values.tags || []}
          onChange={(value) => onChange("tags", value)}
          maxTags={20}
        />
      </Box>
    </SimpleGrid>
  );
}

function lifecycleStatusLabel(status) {
  return {
    ACTIVE: "Active",
    ARCHIVED: "Archived",
    DELETED: "Deleted",
    MERGED: "Merged",
  }[status] || status;
}
