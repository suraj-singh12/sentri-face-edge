import { SavedLocationFilter } from "../components/SavedLocationInput.jsx";
import { WorldPagerControls } from "../components/WorldPagerControls.jsx";
import { useEffect, useMemo, useState } from "react";
import {
  Alert,
  Avatar,
  Badge,
  Box,
  Button,
  Divider,
  Group,
  Loader,
  MultiSelect,
  NumberInput,
  Paper,
  ScrollArea,
  SegmentedControl,
  Select,
  SimpleGrid,
  Stack,
  TagsInput,
  Text,
  TextInput,
  ThemeIcon,
} from "@mantine/core";
import {
  IconAdjustments,
  IconArrowLeft,
  IconInfoCircle,
  IconRefresh,
  IconRoute,
} from "@tabler/icons-react";

import { formatEventDate, mediaUrl } from "../utils.js";
import { EMPTY_WORLD_FILTERS, worldPageFor, worldRetainedHierarchyIsCurrent } from "../utils/world.js";
import { ClusterDrilldownView } from "./ClusterDrilldownView.jsx";
import { WorldPersonDrilldownView } from "./WorldPersonDrilldownView.jsx";
import { WorldEventDrilldownView } from "./WorldEventDrilldownView.jsx";
import { WorldEvidenceDrilldownView } from "./WorldEvidenceDrilldownView.jsx";

import { WorldProofDrawer } from "./WorldProofDrawer.jsx";
import { WorldRelationshipProof } from "./WorldRelationshipProof.jsx";

const COLLECTION_TABS = [
  { label: "Overview", value: "PEOPLE" },
  { label: "Clusters", value: "CLUSTERS" },
  { label: "Relationships", value: "RELATIONSHIPS" },
  { label: "Patterns", value: "PATTERNS" },
];

const scopeMatches = (first, second) => Object.keys(EMPTY_WORLD_FILTERS).every(key =>
  JSON.stringify(first?.[key] ?? EMPTY_WORLD_FILTERS[key]) === JSON.stringify(second?.[key] ?? EMPTY_WORLD_FILTERS[key]));

export function WorldView({
  active = true, proofOnly = false, apiGet, onCloseProof, onSetProofEntry, onValidateRevision, onPrepareReturn, onOpenSavedEvent, onShowInExplore,
  onOpenProfile,
  state,
  onRefresh,
  onApplyScope,
  onCollection,
  onNextPage,
  onPreviousPage,
  onFirstPage,
  onOpenCluster,
  onCloseCluster,
  onRefreshCluster,
  onClusterCollection,
  onNextClusterPage,
  onOpenPerson,
  onClosePerson,
  onRefreshPerson,
  onPersonCollection,
  onNextPersonPage,
  onOpenEvent,
  onCloseEvent,
  onRefreshEvent,
  onEventCollection,
  onNextEventPage,
  onOpenEvidence,
  onCloseEvidence,
  onRefreshEvidence,
  onEvidenceCollection,
  onNextEvidencePage,
  onValidateMediaOrigin,
}) {
  const data = state.data;
  const [draft, setDraft] = useState(() => ({ ...EMPTY_WORLD_FILTERS }));
  const [ranking, setRanking] = useState("SALIENCE");
  const [selected, setSelected] = useState(null);
  const retainedHierarchyCurrent = worldRetainedHierarchyIsCurrent(state, data);

  useEffect(() => {
    setDraft({ ...EMPTY_WORLD_FILTERS, ...(state.filters || {}) });
    setRanking(state.ranking);
  }, [state.filters, state.ranking]);

  useEffect(() => setSelected(null), [data?.graph_revision, data?.as_of, state.collection, state.pageNumber]);

  const binding = useMemo(() => data ? {
    revision: data.graph_revision, asOf: data.as_of, filters: state.filters,
  } : null, [data?.graph_revision, data?.as_of, state.filters]);
  const extra = state.proofEntry;
  const verifyReturn = isCurrent => onPrepareReturn?.(binding.revision, isCurrent);
  const openSavedEvent = onOpenSavedEvent && (id => onOpenSavedEvent(id, verifyReturn));
  const setExtra = onSetProofEntry;
  const local = extra && binding && extra.binding.revision === binding.revision
    && extra.binding.asOf === binding.asOf ? extra : null;
  const levels = [];
  const add = (key, label, back, content, footer) => levels.push({
    key, label, back, content, footer,
    returnTo: async () => {
      if (!onValidateRevision || await onValidateRevision(binding.revision)) {
        if (state.evidence?.active && key !== "evidence") await onCloseEvidence();
        if (state.event?.active && !["event", "evidence"].includes(key)) await onCloseEvent();
        if (!["relationship", "evidence"].includes(key)) setExtra(null);
        if (key === "cluster" && state.person?.active) await onClosePerson();
      }
    },
  });
  const close = () => { setExtra(null); onCloseProof?.(); };
  const closeExtra = async () => {
    if (!onValidateRevision || await onValidateRevision(binding.revision)) {
      setExtra(null);
      if (state.evidence?.active) await onCloseEvidence();
    }
  };
  const openExtra = (type, value) => setExtra({ type, value, binding });
  const inspectScopeRow = (item) => {
    close();
    setSelected(item);
    if (item.type === "person") {
      if (item.value.allowed_actions?.includes("OPEN")) onOpenPerson(item.value);
      else openExtra("person", item.value);
    } else {
      openExtra(item.type, item.value);
    }
  };
  if (retainedHierarchyCurrent && state.cluster?.active && state.cluster.collections) {
    add("cluster", "Cluster", onCloseCluster, <><ClusterDrilldownView cluster={state.cluster} onBack={onCloseCluster}
      onRefresh={onRefreshCluster} onCollection={onClusterCollection} onNextPage={onNextClusterPage} onOpenPerson={onOpenPerson} onOpenRelationship={value => openExtra("relationship", value)} /></>,
      state.cluster.summary && onShowInExplore && <Button size="compact-xs" variant="default" onClick={() => onShowInExplore("cluster", state.cluster.summary)}>Show in Explore</Button>);
  }
  if (retainedHierarchyCurrent && state.person?.active && state.person.collections) {
    add("person", "Person", onClosePerson, <><WorldPersonDrilldownView person={state.person}
      onBack={onClosePerson} onRefresh={onRefreshPerson} onCollection={onPersonCollection}
      onNextPage={onNextPersonPage} onOpenEvent={onOpenEvent} onOpenRelationship={value => openExtra("relationship", value)} /></>,
      state.person.root?.allowed_actions?.includes("OPEN") && <>
        {onShowInExplore && <Button size="compact-xs" variant="default" onClick={() => onShowInExplore("person", state.person.root)}>Show in Explore</Button>}
        {onOpenProfile && <Button size="compact-xs" variant="default" onClick={() => onOpenProfile(state.person.root.canonical_person_id, verifyReturn)}>Open profile</Button>}
      </>);
  }
  if (binding && local?.type === "person") add("person", "Person", closeExtra, <WorldInspector item={local} />);
  if (binding && local?.type === "relationship") {
    add("relationship", "Relationship", closeExtra, <><WorldInspector item={local} people={data.people} minimum={state.filters?.min_relationship_strength} /><WorldRelationshipProof key={local.value.relationship_id} relationship={local.value} binding={binding}
      apiGet={apiGet} onStale={onRefresh} onOpenEvidence={item => onOpenEvidence(item, {
        binding, origin: { level: "RELATIONSHIP", relationshipId: local.value.relationship_id },
      })} /></>, onShowInExplore && <Button size="compact-xs" variant="default" onClick={() => onShowInExplore("relationship", local.value)}>Show in Explore</Button>);
  }
  if (binding && local?.type === "pattern") {
    add("pattern", "Pattern", closeExtra, <WorldInspector item={local} />);
  }
  if (retainedHierarchyCurrent && state.event?.active && state.event.collections) {
    add("event", "Event", onCloseEvent, <WorldEventDrilldownView event={state.event}
      onBack={onCloseEvent} onRefresh={onRefreshEvent} onCollection={onEventCollection} onNextPage={onNextEventPage}
      onOpenEvidence={onOpenEvidence} onValidateMediaOrigin={onValidateMediaOrigin} onOpenSavedEvent={openSavedEvent} />);
  }
  if (retainedHierarchyCurrent && state.evidence?.active) {
    add("evidence", "Evidence", onCloseEvidence, <WorldEvidenceDrilldownView evidence={state.evidence}
      onBack={onCloseEvidence} onRefresh={onRefreshEvidence} onCollection={onEvidenceCollection}
      onNextPage={onNextEvidencePage} onValidateMediaOrigin={onValidateMediaOrigin} onOpenSavedEvent={openSavedEvent} />);
  }
  const drawer = <WorldProofDrawer origin={proofOnly ? "Explore" : "World scope"} levels={levels} active={active} onClose={close} />;
  if (proofOnly) return drawer;

  if (!data && state.loading) {
    return (
      <Stack align="center" justify="center" className="world-initial-loading">
        <Loader color="teal" />
        <Text size="sm" c="dimmed">Loading the authoritative World scope…</Text>
      </Stack>
    );
  }

  if (!data) {
    return (
      <Stack className="world-shell">
        <Alert color="red" title="World could not be loaded">
          {state.error?.message || "The World scope contract is unavailable."}
        </Alert>
        <Button variant="default" leftSection={<IconRefresh size={16} />} onClick={onRefresh}>Try again</Button>
      </Stack>
    );
  }

  const page = worldPageFor(data, state.collection);
  return (
    <div className="world-connections"><Stack gap="sm" className="world-shell" data-contract="sentriface.world-graph-v2">

      {state.error ? (
        <Alert color="yellow" title="The last World request failed">
          The existing snapshot remains visible. {state.error.message}
        </Alert>
      ) : null}

      {state.cluster?.notice ? <Alert role="status" tabIndex={-1} data-world-return-notice color="yellow" title="World refreshed">{state.cluster.notice}</Alert> : null}
      {state.person?.notice ? <Alert color="yellow" title="Person view refreshed">{state.person.notice}</Alert> : null}
      {state.event?.notice ? <Alert color="yellow" title="Event view refreshed">{state.event.notice}</Alert> : null}
      {state.evidence?.notice ? <Alert color="yellow" title="Evidence view refreshed">{state.evidence.notice}</Alert> : null}

      <WorldScopeControls apiGet={apiGet}
        data={data}
        draft={draft}
        ranking={ranking}
        disabled={state.loading}
        canApply={ranking !== state.ranking || !scopeMatches(draft, state.filters)}
        canReset={ranking !== "SALIENCE" || state.ranking !== "SALIENCE" || !scopeMatches(draft, EMPTY_WORLD_FILTERS) || !scopeMatches(state.filters, EMPTY_WORLD_FILTERS)}
        onRefresh={onRefresh}
        onDraft={setDraft}
        onRanking={setRanking}
        onApply={() => onApplyScope(draft, ranking)}
        onReset={() => {
          const filters = { ...EMPTY_WORLD_FILTERS };
          setDraft(filters);
          setRanking("SALIENCE");
          onApplyScope(filters, "SALIENCE");
        }}
      />
      <Group gap={8} className="world-applied-scope">
        <Text size="xs" c="dimmed">Applied scope</Text>
        <Text size="xs" className="world-scope-label" title={`Snapshot ${formatDateTime(data.as_of)}`}>{effectiveScopeLabel(data.effective_filters)}</Text>
      </Group>

      <WorldTotals data={data} />

      <Group justify="space-between" align="center" gap="sm" wrap="nowrap" className="world-collection-bar">
        <SegmentedControl
          size="xs"
          value={state.collection}
          data={COLLECTION_TABS.map(tab => ({ ...tab, label: <>{tab.label} <span aria-hidden="true" className="world-tab-count">{data.pagination[tab.value]?.total_count}</span></> }))}
          onChange={onCollection}
          disabled={state.loading}
          aria-label="World collection"
        />
        <Text size="xs" c="dimmed">
          {page ? `Page ${state.pageNumber} · ${page.returned_count} of ${page.total_count}` : "Bounded collection"}
        </Text>
      </Group>

      <Box className="world-workarea">
        <Box className="world-exploration">
          {state.loading ? <Box className="world-loading-stripe"><Loader size={16} /><Text size="xs">Replacing scope…</Text></Box> : null}
          {page && state.pageNumber > 1 && !page.returned_count ? (
            <WorldPageEmpty total={page.total_count} collection={state.collection} onFirstPage={onFirstPage} disabled={state.loading} />
          ) : (
            <WorldCollection data={data} collection={state.collection} onInspect={inspectScopeRow} onCollection={onCollection} onOpenCluster={cluster => {
              close();
              setSelected({ type: "cluster", value: cluster });
              onOpenCluster(cluster);
            }} selected={selected} />
          )}
          <Box mt="sm">
            <WorldPagerControls size="xs" justify="center" hideWhenEmpty hasPrevious={state.pageNumber > 1} hasNext={Boolean(page?.next_cursor)}
              loading={state.loading} onPage={(previous) => previous ? onPreviousPage() : onNextPage()}
              previousLabel="Previous authoritative page" nextLabel="Next authoritative page" />
          </Box>
        </Box>
      </Box>
    </Stack>{drawer}</div>
  );
}

function WorldScopeControls({ apiGet, data, draft, ranking, disabled, canApply, canReset, onDraft, onRanking, onApply, onReset, onRefresh }) {
  const [advanced, setAdvanced] = useState(false);
  const set = (field, value) => onDraft((current) => ({ ...current, [field]: value }));
  const facets = data.available_facets || {};
  const locationPage = data.pagination?.LOCATION_FACETS;
  const recent = draft.recent_activity || null;
  return (
    <Box className="world-scope-filters">
    <Paper withBorder radius="md" p="sm" className="world-scope-controls">
      <Box className="world-scope-fields">
        <Select
          label="Time"
          size="xs"
          value={recent}
          clearable
          placeholder="All time"
          data={[
            { value: "LAST_7_DAYS", label: "Last 7 days" },
            { value: "LAST_30_DAYS", label: "Last 30 days" },
            { value: "LAST_90_DAYS", label: "Last 90 days" },
          ]}
          onChange={(value) => onDraft((current) => ({
            ...current,
            recent_activity: value || "",
            date_from: value ? "" : current.date_from,
            date_to: value ? "" : current.date_to,
          }))}
          className="world-filter-time"
        />
        <TextInput label="From" type="date" size="xs" value={draft.date_from || ""} disabled={Boolean(recent)} onChange={(event) => set("date_from", event.currentTarget.value)} className="world-filter-date" />
        <TextInput label="To" type="date" size="xs" value={draft.date_to || ""} disabled={Boolean(recent)} onChange={(event) => set("date_to", event.currentTarget.value)} className="world-filter-date" />
        <SavedLocationFilter apiGet={apiGet}
          label={locationPage?.truncated ? `Location (${locationPage.returned_count} of ${locationPage.total_count})` : "Location"}
          value={draft.locations || []} onChange={value => set("locations", value)} facets={facets.locations || []} />
        <Select
          label="Missing location"
          size="xs"
          value={draft.missing_location || "INCLUDE"}
          data={[
            { value: "INCLUDE", label: "Include" },
            { value: "EXCLUDE", label: "Exclude" },
            { value: "ONLY", label: "Only missing" },
          ]}
          onChange={(value) => set("missing_location", value || "INCLUDE")}
          className="world-filter-missing"
        />
        <Select
          label="Order"
          size="xs"
          value={ranking}
          data={[
            { value: "SALIENCE", label: "Scope salience" },
            { value: "RECENT_ACTIVITY", label: "Recent activity" },
            { value: "EVIDENCE_COUNT", label: "Evidence count" },
            { value: "DISPLAY_NAME", label: "Display name" },
          ]}
          onChange={(value) => onRanking(value || "SALIENCE")}
          className="world-filter-ranking"
        />
      </Box>
      <Group gap={8} mt={8} justify="flex-end">
        <Button size="compact-xs" variant="default" leftSection={<IconAdjustments size={13} />} aria-expanded={advanced} aria-controls="world-advanced-filters" onClick={() => setAdvanced(value => !value)}>
          More filters{advancedFilterCount(draft) ? ` · ${advancedFilterCount(draft)}` : ""}
        </Button>
        <Button size="compact-xs" onClick={onApply} disabled={disabled || !canApply}>Apply scope</Button>
        <Button size="compact-xs" variant="default" onClick={onReset} disabled={disabled || !canReset}>Reset</Button>
        <Button size="compact-xs" variant="subtle" aria-label="Refresh World" leftSection={<IconRefresh size={13} />} onClick={onRefresh} disabled={disabled}>Refresh</Button>
      </Group>
    </Paper>
    <div id="world-advanced-filters" hidden={!advanced}><WorldAdvancedFilters draft={draft} facets={facets} set={set} /></div>
    </Box>
  );
}

function WorldAdvancedFilters({ draft, facets, set }) {
  return (
    <Paper withBorder radius="md" p="sm" mt={8}>
        <Box className="world-advanced-fields">
          <FacetSelect label="Lifecycle" value={draft.lifecycle} data={facets.lifecycle} onChange={(value) => set("lifecycle", value)} />
          <FacetSelect label="Identity state" value={draft.identity_state} data={facets.identity_state} onChange={(value) => set("identity_state", value)} />
          <FacetSelect label="Biometric state" value={draft.biometric_state} data={facets.biometric_state} onChange={(value) => set("biometric_state", value)} />
          <FacetSelect label="Country" value={draft.country} data={facets.country} onChange={(value) => set("country", value)} />
          <FacetSelect label="Rank" value={draft.rank} data={facets.rank} onChange={(value) => set("rank", value)} />
          <FacetSelect label="Priority" value={draft.priority} data={facets.priority} onChange={(value) => set("priority", value)} />
          <FacetSelect label="Evidence type" value={draft.evidence_type} data={facets.evidence_type} onChange={(value) => set("evidence_type", value)} />
          <FacetSelect label="Activity" value={draft.activity} data={facets.activity} onChange={(value) => set("activity", value)} />
          <FacetSelect label="Pattern type" value={draft.pattern_type} data={facets.pattern_type} onChange={(value) => set("pattern_type", value)} />
          <TagsInput label="Relationship type" size="xs" value={draft.relationship_type || []} onChange={(value) => set("relationship_type", value)} placeholder="Backend relationship type" />
          <NumberInput label="Minimum evidence strength" size="xs" min={1} allowDecimal={false} value={draft.min_relationship_strength ?? ""} onChange={(value) => set("min_relationship_strength", value === "" ? null : value)} />
        </Box>
        <Text size="xs" c="dimmed" mt="xs">Selections take effect when you apply the scope.</Text>
    </Paper>
  );
}

function FacetSelect({ label, value, data, onChange }) {
  return <MultiSelect label={label} size="xs" searchable clearable value={value || []} data={facetOptions(data)} onChange={onChange} />;
}

function WorldTotals({ data }) {
  const totals = data.scope_totals;
  const facets = data.available_facets;
  const locations = Array.isArray(facets.locations) ? facets.locations : [];
  const missing = locations.find((item) => item.value === "MISSING")?.count;
  const items = [
    { label: "Effective people", value: totals.people },
    { label: "Finalized events", value: totals.finalized_events },
    { label: "Relationships", value: totals.relationships },
    { label: "Evidence clusters", value: totals.clusters },
    { label: "Location facets", value: data.pagination.LOCATION_FACETS.total_count },
    { label: "Missing location", value: missing ?? (data.pagination.LOCATION_FACETS.truncated ? "—" : 0) },
  ];
  return (
    <Box className="world-summary-grid">
      {items.map((item) => <Box key={item.label} p="sm" className="world-summary-item">
        <Text size="lg" fw={650} lh={1}>{item.value}</Text>
        <Text size="xs" c="dimmed" mt={3}>{item.label}</Text>
      </Box>)}
    </Box>
  );
}

function WorldCollection({ data, collection, onInspect, onOpenCluster, onCollection, selected }) {
  if (collection === "PEOPLE") return <WorldOverview data={data} onInspect={onInspect} onOpenCluster={onOpenCluster} onCollection={onCollection} selected={selected} />;
  if (collection === "CLUSTERS") return <ClusterGrid clusters={data.clusters} onOpenCluster={onOpenCluster} selected={selected} />;
  if (collection === "RELATIONSHIPS") return <RelationshipList relationships={data.relationships} onInspect={onInspect} selected={selected} />;
  return <PatternList patterns={data.patterns} onInspect={onInspect} selected={selected} />;
}

function WorldOverview({ data, onInspect, onOpenCluster, onCollection, selected }) {
  return (
    <Box className="world-overview-grid">
      <WorldSection title="Ranked people" subtitle="People in this scope, ranked by evidence" count={data.pagination.PEOPLE?.total_count}>
        <PeopleList people={data.people} onInspect={onInspect} selected={selected} />
      </WorldSection>
      <Stack gap="sm" className="world-overview-secondary">
        <WorldSection title="Evidence-connected clusters" subtitle="Revision-bound summaries, not affiliations" count={data.pagination.CLUSTERS?.total_count}>
          <ClusterGrid clusters={data.clusters} page={data.pagination.CLUSTERS} onOpenCluster={onOpenCluster} onOpenCollection={onCollection} selected={selected} compact />
        </WorldSection>
        <WorldSection title="Measured patterns" subtitle="Deterministic facts returned for this scope" count={data.pagination.PATTERNS?.total_count}>
          <PatternList patterns={data.patterns} page={data.pagination.PATTERNS} onInspect={onInspect} onOpenCollection={onCollection} selected={selected} compact />
        </WorldSection>
      </Stack>
    </Box>
  );
}

function WorldSection({ title, subtitle, count, children }) {
  return (
    <Paper withBorder radius="md" className="world-section">
      <Group justify="space-between" p="xs" className="world-section-header" wrap="nowrap">
        <Box miw={0}><Text size="sm" fw={800}>{title}</Text><Text size="10px" c="dimmed" truncate>{subtitle}</Text></Box>
        {Number.isFinite(Number(count)) ? <Badge size="xs" variant="light" color="gray">{count}</Badge> : null}
      </Group>
      <Divider />
      <ScrollArea.Autosize mah={500}>{children}</ScrollArea.Autosize>
    </Paper>
  );
}

function WorldPersonAvatar({ person, size = 32 }) {
  const portrait = person.display?.portrait;
  return <Avatar
    src={portrait?.availability === "AVAILABLE" && portrait.media_reference ? mediaUrl(portrait.media_reference) : null}
    name={person.display_name}
    color="initials"
    size={size}
    radius="xl"
    data-portrait-state={portrait?.availability || "NO_PORTRAIT"}
  />;
}

function ancillaryEmpty({ page, emptyTitle, emptyDetail, collectionLabel, collection, onOpenCollection }) {
  if (page?.truncation_reason === "collection_not_requested" && page.total_count > 0) {
    return <WorldEmpty
      title={`${page.total_count} ${collectionLabel} in scope`}
      detail="Not loaded on this People page. Open the collection to inspect them without changing graph scope."
      action={<Button size="xs" variant="default" onClick={() => onOpenCollection?.(collection)}>Open {collectionLabel}</Button>}
    />;
  }
  return <WorldEmpty title={emptyTitle} detail={emptyDetail} />;
}

function PeopleList({ people, onInspect, selected }) {
  if (!people.length) return <WorldEmpty title="No people in this scope" detail="No one in this scope has qualifying evidence yet." />;
  return <Stack gap={0}>{people.map((person) => (
    <button key={person.canonical_person_id} type="button" className="world-row world-person-row" data-selected={selected?.type === "person" && selected.value.canonical_person_id === person.canonical_person_id} onClick={() => onInspect({ type: "person", value: person })}>
      <WorldPersonAvatar person={person} size={32} />
      <span className="world-row-main">
        <Text component="span" size="sm" fw={800}>{person.display_name}</Text>
        <Text component="span" size="10px" c="dimmed">{[person.display?.rank, person.display?.country, humanize(person.biometric_state)].filter(Boolean).join(" · ") || "No profile facets"}</Text>
      </span>
      <span className="world-person-metrics">
        {person.analytics_state === "LOADED" ? (
          <>
            <Metric value={person.activity_summary?.finalized_event_count} label="events" />
            <Metric value={person.intelligence_summary?.relationship_count} label="relations" />
            <Metric value={person.intelligence_summary?.relationship_evidence_count} label="evidence" />
          </>
        ) : <Text size="10px" c="dimmed">Analytics not loaded</Text>}
      </span>
      <Badge size="xs" variant="light" color={lifecycleColor(person.lifecycle_state)}>{person.lifecycle_state}</Badge>
    </button>
  ))}</Stack>;
}

function ClusterGrid({ clusters, page = null, onOpenCluster, onOpenCollection = null, selected, compact = false }) {
  if (!clusters.length) return ancillaryEmpty({
    page, collection: "CLUSTERS", collectionLabel: "clusters", onOpenCollection,
    emptyTitle: "No evidence-connected clusters",
    emptyDetail: "No group of people is connected by enough evidence in this scope.",
  });
  return <SimpleGrid cols={compact ? 1 : { base: 1, md: 2 }} spacing={0}>{clusters.map((cluster) => (
    <button key={cluster.cluster_id} type="button" className="world-row world-cluster-row" data-selected={selected?.type === "cluster" && selected.value.cluster_id === cluster.cluster_id} onClick={() => onOpenCluster(cluster)}>
      <span className="world-row-main">
        <Group gap="xs" wrap="nowrap"><Text component="span" size="sm" fw={800}>Cluster {cluster.ranking?.rank_position || "—"}</Text><Badge size="xs" variant="outline">{cluster.member_count} members</Badge></Group>
        {cluster.member_preview.length > 0 && <Group gap={6} wrap="wrap">
          <Avatar.Group spacing={8}>{cluster.member_preview.slice(0, 6).map(person => <WorldPersonAvatar key={person.canonical_person_id} person={person} size={22} />)}</Avatar.Group>
          <Text component="span" size="10px" c="dimmed">{cluster.member_count > Math.min(6, cluster.member_preview.length) && `+${cluster.member_count - Math.min(6, cluster.member_preview.length)} more`}</Text>
        </Group>}
        <Text component="span" size="10px">{cluster.evidence_basis?.evidence_count ?? "—"} evidence · {cluster.evidence_basis?.relationship_count ?? "—"} relationships · {cluster.activity_summary?.member_event_contributions ?? "—"} event contributions</Text>
      </span>
      {cluster.member_preview_state?.truncated ? <Badge size="xs" color="yellow" variant="light">Preview limited</Badge> : null}
    </button>
  ))}</SimpleGrid>;
}

function RelationshipList({ relationships, onInspect, selected }) {
  if (!relationships.length) return <WorldEmpty title="No typed relationships" detail="No relationships have been recorded in this scope." />;
  return <Stack gap={0}>{relationships.map((relationship) => (
    <button key={relationship.relationship_id} type="button" className="world-row world-relationship-row" data-selected={selected?.type === "relationship" && selected.value.relationship_id === relationship.relationship_id} onClick={() => onInspect({ type: "relationship", value: relationship })}>
      <ThemeIcon size={30} variant="light" color="blue"><IconRoute size={15} /></ThemeIcon>
      <span className="world-row-main">
        <Text component="span" size="xs" fw={800}>{relationship.source_display_name || shortId(relationship.source_person_id)} <Text span c="dimmed">{relationship.directionality === "UNDIRECTED" ? "↔" : "→"}</Text> {relationship.target_display_name || shortId(relationship.target_person_id)}</Text>
        <Text component="span" size="10px" c="dimmed">{relationship.relationship_types.map(humanize).join(", ") || "Typed relationship"} · {humanize(relationship.directionality)}</Text>
      </span>
      <Metric value={relationship.evidence_count} label="evidence" />
      <Text size="10px" c="dimmed">{formatEventDate(relationship.last_occurrence_at)}</Text>
    </button>
  ))}</Stack>;
}

function PatternList({ patterns, page = null, onInspect, onOpenCollection = null, selected, compact = false }) {
  if (!patterns.length) return ancillaryEmpty({
    page, collection: "PATTERNS", collectionLabel: "patterns", onOpenCollection,
    emptyTitle: "No measured patterns",
    emptyDetail: "SentriFace did not return a supported pattern for this scope.",
  });
  return <Stack gap={compact ? 0 : "xs"}>{patterns.map((pattern) => (
    <button key={pattern.pattern_id} type="button" className="world-row world-pattern-row" data-selected={selected?.type === "pattern" && selected.value.pattern_id === pattern.pattern_id} onClick={() => onInspect({ type: "pattern", value: pattern })}>
      <ThemeIcon size={30} variant="light" color="yellow"><IconInfoCircle size={16} /></ThemeIcon>
      <span className="world-row-main">
        <Text component="span" size="sm" fw={650}>{patternTitle(pattern)}</Text>
        <Text component="span" size="10px" c="dimmed">{pattern.explanation.summary}</Text>
      </span>
    </button>
  ))}</Stack>;
}

function WorldInspector({ item, people = [], minimum }) {
  const value = item.value;
  const explanation = value.explanation || {};
  const relationship = item.type === "relationship";
  const pattern = item.type === "pattern";
  const measuredLocation = pattern && Number.isInteger(value.metrics?.missing_location_count)
    && Number.isInteger(value.metrics?.finalized_event_count);
  const strength = value.selected_evidence_strength ?? value.evidence_count;
  const endpoints = relationship ? [value.source_person_id, value.target_person_id].map((id, index) =>
    people.find(person => person.canonical_person_id === id) || {
      canonical_person_id: id, display_name: (index === 0 ? value.source_display_name : value.target_display_name) || shortId(id),
    }) : [];
  return (
    <Stack gap="sm" mb="sm">
      <Box>
        <Badge size="sm" variant="default">{relationship ? "Direct relationship" : humanize(item.type)}</Badge>
        <Text component="h2" size="lg" fw={650} mt={4} mb={0}>{itemTitle(item)}</Text>
      </Box>
      {relationship && <Group gap={8} wrap="nowrap"><Avatar.Group spacing={8}>{endpoints.map(person => <WorldPersonAvatar key={person.canonical_person_id} person={person} size={36} />)}</Avatar.Group>
        <Box><Text size="sm" fw={650}>{strength} selected evidence records</Text>{minimum != null && <Badge size="sm" variant="light">{strength >= minimum ? "Qualifies" : "Below minimum"}</Badge>}</Box></Group>}
      <details className="world-proof-facts" open={pattern || undefined}>
      <summary><Text span size="sm" fw={650}>{relationship ? "Why this relationship is listed" : pattern ? "Why this pattern is listed" : "Factual explanation"}</Text></summary>
      <Stack gap={6} mt={8}>
      <Text size="xs">{explanation.summary || "No explanation summary returned."}</Text>
      <InspectorRow label="Basis" value={humanize(explanation.basis_type)} />
      {item.type === "person" ? <InspectorRow label="Canonical identity" value={value.canonical_person_id} /> : null}
      {item.type === "person" ? <InspectorRow label="Lifecycle" value={humanize(value.lifecycle_state)} /> : null}
      {item.type === "person" ? <InspectorRow label="Biometric state" value={humanize(value.biometric_state)} /> : null}
      {item.type === "person" ? <InspectorRow label="Allowed actions" value={(value.allowed_actions || []).map(humanize).join(", ") || "None"} /> : null}
      {relationship && <><InspectorRow label="Strength basis" value={humanize(value.strength_basis)} />
        <InspectorRow label="Directionality" value={humanize(value.directionality)} />
        <InspectorRow label="Evidence types" value={Object.entries(value.evidence_type_counts || {}).map(([type, count]) => `${humanize(type)} ${count}`).join(" · ")} /></>}
      {pattern && !measuredLocation && <InspectorRow label="Measurements" value={formatFactorValue(value.metrics)} />}
      {value.ranking?.rank_position ? <InspectorRow label="Rank" value={value.ranking.rank_position} /> : null}
      {explanation.evidence_count !== null && explanation.evidence_count !== undefined ? <InspectorRow label="Evidence items" value={explanation.evidence_count} /> : null}
      {explanation.first_occurrence_at ? <InspectorRow label="First occurrence" value={formatEventDate(explanation.first_occurrence_at)} /> : null}
      {explanation.last_occurrence_at ? <InspectorRow label="Last occurrence" value={formatEventDate(explanation.last_occurrence_at)} /> : null}
      <ExplanationFactors title="Factual factors" factors={explanation.factual_factors} />
      <ExplanationFactors title="Derived calculation" factors={explanation.derived_factors} />
      {explanation.method ? <InspectorRow label="Method" value={measuredLocation ? "Count finalized Events with no recorded location." : humanize(explanation.method)} /> : null}
      {explanation.threshold && <InspectorRow label="Threshold" value={measuredLocation && explanation.threshold.emit_when_missing_location_count_at_least === 1 ? "At least one Event has no recorded location." : formatFactorValue(explanation.threshold)} />}
      {explanation.sample && <InspectorRow label="Sample" value={measuredLocation ? `${value.metrics.finalized_event_count} finalized Events in scope` : formatFactorValue(explanation.sample)} />}
      {(explanation.limitations || []).length ? (
        <Box className="world-limitations">
          <Text size="xs" fw={700}>Limitations</Text>
          {(explanation.limitations || []).map((limitation) => <Text key={limitation} size="xs" c="dimmed">{limitation}</Text>)}
        </Box>
      ) : null}
      </Stack>
      </details>
      {measuredLocation && <Text size="xs" c="dimmed">This measurement covers the applied scope. Event-level supporting records are unavailable for this pattern.</Text>}
    </Stack>
  );
}

function ExplanationFactors({ title, factors }) {
  if (!Array.isArray(factors) || !factors.length) return null;
  return <Box><Text size="xs" fw={700} mb={3}>{title}</Text>{factors.map((factor, index) => <InspectorRow key={`${factor.factor}-${index}`} label={humanize(factor.factor)} value={formatFactorValue(factor.value)} />)}</Box>;
}

function InspectorRow({ label, value }) {
  return <Group justify="space-between" align="flex-start" gap="sm" wrap="nowrap" className="world-inspector-row"><Text size="xs" c="dimmed">{label}</Text><Text size="xs" fw={700} ta="right">{value ?? "—"}</Text></Group>;
}

function Metric({ value, label }) {
  return <span className="world-metric"><Text component="span" size="xs" fw={800}>{value ?? "—"}</Text><Text component="span" size="9px" c="dimmed">{label}</Text></span>;
}

const WORLD_PAGE_NOUNS = { PEOPLE: "people", CLUSTERS: "clusters", RELATIONSHIPS: "relationships", PATTERNS: "patterns" };

function WorldPageEmpty({ total, collection, onFirstPage, disabled }) {
  const noun = WORLD_PAGE_NOUNS[collection] || "results";
  return (
    <Stack align="center" gap={6} p="xl" ta="center">
      <Text size="sm" fw={700}>No more {noun} here</Text>
      <Text size="xs" c="dimmed">{Number.isFinite(total) ? `All ${total.toLocaleString()} ${noun} are on earlier pages.` : `The ${noun} in this scope are on earlier pages.`}</Text>
      <Button variant="default" size="xs" leftSection={<IconArrowLeft size={14} />} onClick={onFirstPage} disabled={disabled || !onFirstPage}>Back to first page</Button>
    </Stack>
  );
}

function WorldEmpty({ title, detail, action = null }) {
  return <Stack align="center" gap={6} p="xl" ta="center"><Text size="sm" fw={700}>{title}</Text><Text size="xs" c="dimmed">{detail}</Text>{action}</Stack>;
}

function facetOptions(values) {
  return (Array.isArray(values) ? values : []).map((item) => ({ value: String(item.value), label: `${humanize(item.value)} (${item.count})` }));
}

function advancedFilterCount(filters) {
  return ["lifecycle", "identity_state", "biometric_state", "country", "rank", "priority", "evidence_type", "relationship_type", "activity", "pattern_type"]
    .reduce((count, key) => count + (filters[key]?.length || 0), filters.min_relationship_strength ? 1 : 0);
}

function effectiveScopeLabel(filters = {}) {
  const parts = [];
  if (filters.recent_activity) parts.push(humanize(filters.recent_activity));
  else if (filters.date_from || filters.date_to) parts.push(`${(filters.date_from ? formatEventDate(filters.date_from) : "Start")} to ${(filters.date_to ? formatEventDate(filters.date_to) : "Now")}`);
  else parts.push("All recorded time");
  if (filters.locations?.length) parts.push(filters.locations.join(", "));
  parts.push(`${humanize(filters.missing_location || "INCLUDE")} missing locations`);
  const personFilters = [filters.lifecycle, filters.identity_state, filters.biometric_state, filters.country, filters.rank, filters.priority, filters.activity].flat().filter(Boolean);
  if (personFilters.length) parts.push(`${personFilters.length} effective person filter${personFilters.length === 1 ? "" : "s"}`);
  return parts.join(" · ");
}

function itemTitle(item) {
  if (item.type === "person") return item.value.display_name;
  if (item.type === "cluster") return `Cluster ${item.value.ranking?.rank_position || shortId(item.value.cluster_id)}`;
  if (item.type === "relationship") return `${item.value.source_display_name || shortId(item.value.source_person_id)} ${item.value.directionality === "UNDIRECTED" ? "↔" : "→"} ${item.value.target_display_name || shortId(item.value.target_person_id)}`;
  return patternTitle(item.value);
}

function patternTitle(pattern) {
  const count = pattern.metrics?.missing_location_count;
  return Number.isInteger(count)
    ? `${count} ${count === 1 ? "Event has" : "Events have"} no location`
    : humanize(pattern.pattern_type);
}

function formatFactorValue(value) {
  if (value === null || value === undefined || value === "") return "—";
  if (Array.isArray(value)) return value.map((item) => typeof item === "object" ? formatFactorValue(item) : humanize(item)).join(", ") || "—";
  if (typeof value === "object") return Object.entries(value).map(([key, item]) => `${humanize(key)}: ${formatFactorValue(item)}`).join(" · ");
  if (typeof value === "boolean") return value ? "Yes" : "No";
  return humanize(value);
}

function humanize(value) {
  return String(value ?? "").replace(/[_-]+/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function lifecycleColor(value) {
  return { ACTIVE: "teal", ARCHIVED: "yellow", DELETED: "red", MERGED: "violet" }[value] || "gray";
}

function shortId(value) {
  const text = String(value || "");
  return text.length > 16 ? `${text.slice(0, 8)}…${text.slice(-5)}` : text;
}


function formatDateTime(value) {
  if (!value) return "Snapshot time unavailable";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}
