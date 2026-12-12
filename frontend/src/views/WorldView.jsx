import { useRankCountry } from "../hooks/useProductProfile.js";
import { SavedLocationFilter } from "../components/SavedLocationInput.jsx";
import { WorldPagerControls } from "../components/WorldPagerControls.jsx";
import { useEffect, useMemo, useState } from "react";
import {
  Alert,
  Avatar,
  Badge,
  Box,
  Button,
  Group,
  Loader,
  MultiSelect,
  NumberInput,
  Paper,
  ScrollArea,
  SegmentedControl,
  Select,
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
} from "@tabler/icons-react";

import { WorldPortrait as WorldPersonAvatar } from "../components/WorldPortrait.jsx";
import { WorldSourceEvents } from "../components/WorldSourceEvents.jsx";
import { formatEventDate } from "../utils.js";
import { EMPTY_WORLD_FILTERS, filtersFromEffective, worldPageFor, worldRetainedHierarchyIsCurrent } from "../utils/world.js";
import { ClusterDrilldownView } from "./ClusterDrilldownView.jsx";
import { WorldPersonDrilldownView } from "./WorldPersonDrilldownView.jsx";
import { WorldEventDrilldownView } from "./WorldEventDrilldownView.jsx";
import { WorldEvidenceDrilldownView } from "./WorldEvidenceDrilldownView.jsx";

import { WorldProofDrawer } from "./WorldProofDrawer.jsx";
import { WorldRelationshipProof } from "./WorldRelationshipProof.jsx";
import { EVIDENCE_LABELS, IDENTITY_LABELS, PERSON_STATUS_LABELS, RECOGNITION_LABELS, evidenceLabel } from "../utils/operatorLanguage.js";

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
  onOpenProfile, proofPeople, proofReturn,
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
  const openSavedEvent = onOpenSavedEvent && ((id, trigger) => onOpenSavedEvent(id, verifyReturn, false, trigger));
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
      onRefresh={onRefreshCluster} onCollection={onClusterCollection} onNextPage={onNextClusterPage} onOpenPerson={onOpenPerson} onOpenRelationship={value => openExtra("relationship", value)}
      onOpenEvidence={item => onOpenEvidence(item, {
        binding: state.cluster.binding || binding, origin: { level: "CLUSTER", clusterId: state.cluster.clusterId, collection: "EVIDENCE" },
      })} onOpenEvent={openSavedEvent} /></>,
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
    add("relationship", "Relationship", closeExtra, <><RelationshipSummary key={local.value.relationship_id} relationship={local.value} people={proofPeople || data.people} minimum={state.filters?.min_relationship_strength} onOpenEvent={openSavedEvent} /><WorldRelationshipProof key={local.value.relationship_id} relationship={local.value} binding={binding}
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
  const drawer = <WorldProofDrawer origin={proofOnly ? "Explore" : "Connections"} levels={levels} active={active} onClose={close} returnRequest={proofReturn} />;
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
  const appliedFilters = filtersFromEffective(data.effective_filters);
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
      {(ranking !== data.ranking || !scopeMatches(draft, appliedFilters)) && <Text size="xs" c="dimmed" role="status">The results still use the last applied filters.</Text>}
      <AppliedScope filters={appliedFilters} ranking={data.ranking} disabled={state.loading} onApply={onApplyScope} />

      <WorldTotals data={data} />

      <Group justify="space-between" align="center" gap="sm" className="world-collection-bar">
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
        <Button size="compact-xs" variant={canApply && !disabled ? "filled" : "default"} onClick={onApply} disabled={disabled || !canApply}>Apply scope</Button>
        <Button size="compact-xs" variant="default" onClick={onReset} disabled={disabled || !canReset}>Reset</Button>
        <Button size="compact-xs" variant="subtle" aria-label="Refresh World" leftSection={<IconRefresh size={13} />} onClick={onRefresh} disabled={disabled}>Refresh</Button>
      </Group>
    </Paper>
    <div id="world-advanced-filters" hidden={!advanced}><WorldAdvancedFilters draft={draft} facets={facets} set={set} /></div>
    </Box>
  );
}

function WorldAdvancedFilters({ draft, facets, set }) {
  const rankCountry = useRankCountry();
  return (
    <Paper withBorder radius="md" p="sm" mt={8}>
        <Box className="world-advanced-fields">
          <FacetSelect label="Profile status" labels={PERSON_STATUS_LABELS} value={draft.lifecycle} data={facets.lifecycle} onChange={(value) => set("lifecycle", value)} />
          <FacetSelect label="Identity" labels={IDENTITY_LABELS} value={draft.identity_state} data={facets.identity_state} onChange={(value) => set("identity_state", value)} />
          <FacetSelect label="Recognition" labels={RECOGNITION_LABELS} value={draft.biometric_state} data={facets.biometric_state} onChange={(value) => set("biometric_state", value)} />
          {rankCountry && <FacetSelect label="Country" value={draft.country} data={facets.country} onChange={(value) => set("country", value)} />}
          {rankCountry && <FacetSelect label="Rank" value={draft.rank} data={facets.rank} onChange={(value) => set("rank", value)} />}
          <FacetSelect label="Priority" value={draft.priority} data={facets.priority} onChange={(value) => set("priority", value)} />
          <FacetSelect label="Evidence type" labels={EVIDENCE_LABELS} value={draft.evidence_type} data={facets.evidence_type} onChange={(value) => set("evidence_type", value)} />
          <FacetSelect label="Activity" labels={SCOPE_VALUE_LABELS.activity} value={draft.activity} data={facets.activity} onChange={(value) => set("activity", value)} />
          <FacetSelect label="Pattern type" labels={SCOPE_VALUE_LABELS.pattern_type} value={draft.pattern_type} data={facets.pattern_type} onChange={(value) => set("pattern_type", value)} />
          <TagsInput label="Relationship type" size="xs" value={draft.relationship_type || []} onChange={(value) => set("relationship_type", value)} placeholder="All types" />
          <NumberInput label="Minimum evidence records" size="xs" min={1} allowDecimal={false} value={draft.min_relationship_strength ?? ""} onChange={(value) => set("min_relationship_strength", value === "" ? null : value)} />
        </Box>
        <Text size="xs" c="dimmed" mt="xs">Selections take effect when you apply the scope.</Text>
    </Paper>
  );
}

function FacetSelect({ label, value, data, labels = {}, onChange }) {
  const options = (Array.isArray(data) ? data : []).map(item => ({ value: String(item.value), label: `${labels[item.value] || humanize(item.value)} (${item.count})` }));
  return <MultiSelect label={label} size="xs" searchable clearable value={value || []} data={options} onChange={onChange} />;
}

const SCOPE_ARRAY_LABELS = {
  locations: "Location", lifecycle: "Status", identity_state: "Identity", biometric_state: "Recognition",
  country: "Country", rank: "Rank", priority: "Priority", activity: "Activity",
  pattern_type: "Pattern", evidence_type: "Evidence", relationship_type: "Relationship",
};
const RANK_LABELS = { RECENT_ACTIVITY: "Recent activity", EVIDENCE_COUNT: "Evidence count", DISPLAY_NAME: "Display name" };
const RECENT_LABELS = { LAST_7_DAYS: "Last 7 days", LAST_30_DAYS: "Last 30 days", LAST_90_DAYS: "Last 90 days" };
const SCOPE_VALUE_LABELS = {
  lifecycle: PERSON_STATUS_LABELS, identity_state: IDENTITY_LABELS, biometric_state: RECOGNITION_LABELS,
  evidence_type: EVIDENCE_LABELS, pattern_type: { DATA_QUALITY: "Data quality" },
  activity: { NONE: "No Events", LOW: "1–2 Events", MEDIUM: "3–9 Events", HIGH: "10 or more Events" },
};

function AppliedScope({ filters, ranking, disabled, onApply }) {
  const chips = Object.entries(SCOPE_ARRAY_LABELS).flatMap(([key, title]) =>
    (filters[key] || []).map(value => ({
      key, value, label: `${title} · ${SCOPE_VALUE_LABELS[key]?.[value] || value}`,
      clear: { [key]: filters[key].filter(item => item !== value) },
    })),
  );
  const labels = {
    date_from: filters.date_from && `From ${formatEventDate(filters.date_from)}`,
    date_to: filters.date_to && `To ${formatEventDate(filters.date_to)}`,
    recent_activity: RECENT_LABELS[filters.recent_activity],
    missing_location: { ONLY: "Only Events without a location", EXCLUDE: "Only Events with a location" }[filters.missing_location],
    min_relationship_strength: filters.min_relationship_strength && `Minimum ${filters.min_relationship_strength} evidence records`,
  };
  for (const [key, label] of Object.entries(labels)) {
    if (label) chips.push({ key, label, clear: { [key]: EMPTY_WORLD_FILTERS[key] } });
  }
  if (RANK_LABELS[ranking]) chips.push({ key: "order", label: RANK_LABELS[ranking], ranking: "SALIENCE" });
  return <Group gap={6} className="world-applied-scope" aria-label="Applied scope">
    <Text size="xs" c="dimmed">Applied scope</Text>
    {chips.length === 0 && <Text size="xs" className="world-scope-label">All recorded time · All locations · No other filters</Text>}
    {chips.map(chip => <Button key={`${chip.key}:${chip.value ?? ""}`} size="compact-xs" variant="default"
      aria-label={`Remove filter ${chip.label}`} disabled={disabled} rightSection={<span aria-hidden="true">×</span>}
      onClick={() => onApply({ ...filters, ...chip.clear }, chip.ranking || ranking)}>{chip.label}</Button>)}
    {chips.length > 0 && <Button size="compact-xs" variant="subtle" disabled={disabled}
      onClick={() => onApply({ ...EMPTY_WORLD_FILTERS }, "SALIENCE")}>Clear all</Button>}
  </Group>;
}

function WorldTotals({ data }) {
  const totals = data.scope_totals;
  const facets = data.available_facets;
  const locations = Array.isArray(facets.locations) ? facets.locations : [];
  const missing = locations.find((item) => item.value === "MISSING")?.count;
  const items = [
    { label: "People in scope", value: totals.people },
    { label: "Saved Events", value: totals.finalized_events },
    { label: "Relationships", value: totals.relationships },
    { label: "Clusters", value: totals.clusters },
    { label: "Locations", value: data.pagination.LOCATION_FACETS.total_count },
    { label: "Events without a location", value: missing ?? (data.pagination.LOCATION_FACETS.truncated ? "—" : 0) },
  ];
  return (
    <Box className="world-summary-grid">
      {items.map((item) => <Box key={item.label} p="sm" className="world-summary-item">
        <Text size="md" fw={600} lh={1.25}>{item.value}</Text>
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
        <WorldSection title="Clusters" subtitle="Groups connected by evidence" count={data.pagination.CLUSTERS?.total_count}>
          <ClusterGrid clusters={data.clusters} page={data.pagination.CLUSTERS} onOpenCluster={onOpenCluster} onOpenCollection={onCollection} selected={selected} compact />
        </WorldSection>
        <WorldSection title="Patterns" subtitle="Measured facts about this scope" count={data.pagination.PATTERNS?.total_count}>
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
        <Box miw={0}><Text component="h2" size="sm" fw={600}>{title}</Text><Text size="xs" c="dimmed">{subtitle}</Text></Box>
        {Number.isFinite(count) ? <Text component="span" size="sm" className="world-section-count">{count}</Text> : null}
      </Group>
      <ScrollArea.Autosize mah={460}>{children}</ScrollArea.Autosize>
    </Paper>
  );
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
  const rankCountry = useRankCountry();
  if (!people.length) return <WorldEmpty title="No people in this scope" detail="No one in this scope has qualifying evidence yet." />;
  return <Stack gap={0}>{people.map((person) => (
    <button key={person.canonical_person_id} type="button" className="world-row world-person-row" data-selected={selected?.type === "person" && selected.value.canonical_person_id === person.canonical_person_id} onClick={() => onInspect({ type: "person", value: person })}>
      <WorldPersonAvatar person={person} size={32} />
      <span className="world-row-main">
        <Text component="span" size="sm" fw={600}>{person.display_name}{person.lifecycle_state !== "ACTIVE" && <Text span size="xs" c="dimmed"> · {humanize(person.lifecycle_state)}</Text>}</Text>
        {rankCountry && <Text component="span" size="xs" c="dimmed">{[person.display?.rank, person.display?.country].filter(Boolean).join(" · ") || "No rank or country recorded"}</Text>}
      </span>
      <span className="world-person-metrics">
        {person.analytics_state === "LOADED" ? (
          <>
            <Metric value={person.activity_summary?.finalized_event_count} label="events" />
            <Metric value={person.intelligence_summary?.relationship_count} label="relationships" />
            <Metric value={person.intelligence_summary?.relationship_evidence_count} label="evidence" />
          </>
        ) : <Text size="xs" c="dimmed">Activity unavailable</Text>}
      </span>
    </button>
  ))}</Stack>;
}

const countLabel = (count, one, many) => `${count} ${count === 1 ? one : many}`;

function ClusterGrid({ clusters, page = null, onOpenCluster, onOpenCollection = null, selected, compact = false }) {
  if (!clusters.length) return ancillaryEmpty({
    page, collection: "CLUSTERS", collectionLabel: "clusters", onOpenCollection,
    emptyTitle: "No evidence-connected clusters",
    emptyDetail: "No group of people is connected by enough evidence in this scope.",
  });
  return <div className="world-cluster-grid" data-compact={compact || undefined}>{clusters.map((cluster) => {
    const portraits = cluster.member_preview.slice(0, 6);
    const relationshipCount = cluster.evidence_basis?.relationship_count;
    const evidenceCount = cluster.evidence_basis?.evidence_count;
    const eventCount = cluster.activity_summary?.member_event_contributions;
    const summary = [countLabel(cluster.member_count, "person", "people"), relationshipCount != null ? countLabel(relationshipCount, "relationship", "relationships") : ""].filter(Boolean).join(" · ");
    const basis = [evidenceCount != null ? `${evidenceCount} evidence` : "", eventCount != null ? countLabel(eventCount, "Event appearance", "Event appearances") : ""].filter(Boolean).join(" · ");
    return <button key={cluster.cluster_id} type="button" className="world-row world-cluster-row"
      aria-label={`Open cluster ${cluster.ranking?.rank_position || ""}: ${summary}`}
      data-selected={selected?.type === "cluster" && selected.value.cluster_id === cluster.cluster_id}
      onClick={() => onOpenCluster(cluster)}>
      <span className="world-row-main">
        <span className="world-cluster-head">
          <span className="world-cluster-title">Cluster {cluster.ranking?.rank_position || ""}</span>
          <span className="world-cluster-summary">{summary}</span>
        </span>
        <span className="world-cluster-portraits">
          {portraits.map(person => <WorldPersonAvatar key={person.canonical_person_id} person={person} size={28} />)}
          {cluster.member_count > portraits.length && <span className="world-cluster-more">+{cluster.member_count - portraits.length} more</span>}
        </span>
        <span className="world-cluster-basis">{basis ? `${basis}. ` : ""}Connected by evidence. Not an affiliation.</span>
      </span>
    </button>;
  })}</div>;
}

function RelationshipList({ relationships, onInspect, selected }) {
  if (!relationships.length) return <WorldEmpty title="No typed relationships" detail="No relationships have been recorded in this scope." />;
  return <Stack gap={0} className="world-connections-rows">{relationships.map((relationship) => (
    <button key={relationship.relationship_id} type="button" className="world-row world-relationship-row" data-selected={selected?.type === "relationship" && selected.value.relationship_id === relationship.relationship_id} onClick={() => onInspect({ type: "relationship", value: relationship })}>
      <Avatar.Group spacing={7}>{relationshipPeople(relationship).map(person => <WorldPersonAvatar key={person.canonical_person_id} person={person} size={27} />)}</Avatar.Group>
      <span className="world-row-main">
        <Text component="span" size="sm" fw={600}>{relationshipNames(relationship)}</Text>
        <Text component="span" size="xs" c="dimmed">{relationshipBreakdown(relationship)}</Text>
      </span>
      <span className="world-relationship-metadata">
        <Metric value={relationship.evidence_count} label="evidence" />
        <Text component="span" size="10px" c="dimmed">{formatEventDate(relationship.last_occurrence_at)}</Text>
      </span>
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

function relationshipPeople(relationship, people = []) {
  return [relationship.source_person_id, relationship.target_person_id].map((id, index) =>
    people.find(person => person.canonical_person_id === id) || {
      canonical_person_id: id, display_name: (index === 0 ? relationship.source_display_name : relationship.target_display_name) || "Name unavailable",
      display: relationship.endpoint_displays?.[id],
    });
}

function relationshipNames(relationship) {
  return relationshipPeople(relationship).map(person => person.display_name).join(" · ");
}

function relationshipBreakdown(relationship) {
  return Object.entries(relationship.evidence_type_counts || {}).map(([type, count]) => `${evidenceLabel(type)} · ${count}`).join("  /  ");
}

function RelationshipSummary({ relationship, people, minimum = 1, onOpenEvent }) {
  const strength = relationship.selected_evidence_strength ?? relationship.evidence_count;
  const below = !relationship.qualifies_for_cluster;
  const events = relationship.evidence_type_counts?.CO_OBSERVED ? relationship.encounter_recurrence : null;
  return <Stack gap="sm" mb="sm" className="world-relationship-summary">
    <Group gap="sm" wrap="nowrap">
      <Avatar.Group spacing={9}>{relationshipPeople(relationship, people).map(person => <WorldPersonAvatar key={person.canonical_person_id} person={person} size={38} />)}</Avatar.Group>
      <Box miw={0}><Text component="h2" className="world-relationship-title">{relationshipNames(relationship)}</Text>
        <Text size="xs" c="dimmed">{strength} supporting {strength === 1 ? "record" : "records"}{below ? " · Below the cluster minimum" : ""}</Text></Box>
    </Group>
    <details className="world-proof-facts" open>
      <summary>Why this relationship is listed</summary>
      <Stack gap={6} mt={8}>
        <Text size="xs">{relationshipBreakdown(relationship)}</Text>
        <Text size="xs">The count includes active evidence within the applied filters. The minimum for a cluster is {minimum || 1}.</Text>
        {relationship.first_occurrence_at && <InspectorRow label="First recorded" value={formatEventDate(relationship.first_occurrence_at)} />}
        {relationship.last_occurrence_at && <InspectorRow label="Last recorded" value={formatEventDate(relationship.last_occurrence_at)} />}
        <Text size="xs" c="dimmed">The number of records does not measure confidence, risk or affiliation.</Text>
      </Stack>
    </details>
    <WorldSourceEvents events={events?.supporting_encounters} total={events?.count} onOpenEvent={onOpenEvent} />
  </Stack>;
}

function WorldInspector({ item }) {
  const value = item.value;
  const explanation = value.explanation || {};
  const pattern = item.type === "pattern";
  const measuredLocation = pattern && Number.isInteger(value.metrics?.missing_location_count)
    && Number.isInteger(value.metrics?.finalized_event_count);
  return (
    <Stack gap="sm" mb="sm">
      <Box>
        <Badge size="sm" variant="default">{humanize(item.type)}</Badge>
        <Text component="h2" size="lg" fw={650} mt={4} mb={0}>{itemTitle(item)}</Text>
      </Box>
      <details className="world-proof-facts" open={pattern || undefined}>
      <summary><Text span size="sm" fw={600}>{pattern ? "Why this pattern is listed" : "What the evidence shows"}</Text></summary>
      <Stack gap={6} mt={8}>
      <Text size="xs">{explanation.summary || "No explanation summary returned."}</Text>
      <InspectorRow label="Basis" value={humanize(explanation.basis_type)} />
      {item.type === "person" ? <InspectorRow label="Canonical identity" value={value.canonical_person_id} /> : null}
      {item.type === "person" ? <InspectorRow label="Lifecycle" value={humanize(value.lifecycle_state)} /> : null}
      {item.type === "person" ? <InspectorRow label="Biometric state" value={humanize(value.biometric_state)} /> : null}
      {item.type === "person" ? <InspectorRow label="Allowed actions" value={(value.allowed_actions || []).map(humanize).join(", ") || "None"} /> : null}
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
  return <Text component="span" className="world-metric" size="xs" c="dimmed">{value ?? "—"} {label}</Text>;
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

function advancedFilterCount(filters) {
  return ["lifecycle", "identity_state", "biometric_state", "country", "rank", "priority", "evidence_type", "relationship_type", "activity", "pattern_type"]
    .reduce((count, key) => count + (filters[key]?.length || 0), filters.min_relationship_strength ? 1 : 0);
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
  return String(value ?? "").replace(/[_-]+/g, " ").toLowerCase().replace(/^\w/, (letter) => letter.toUpperCase());
}

function shortId(value) {
  const text = String(value || "");
  return text.length > 16 ? `${text.slice(0, 8)}…${text.slice(-5)}` : text;
}
